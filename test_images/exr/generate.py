# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception

"""
Generate the EXR fixtures in this directory. See README.md.

Requires the OpenEXR Python package (``pip install openexr numpy``).
"""

from pathlib import Path
from typing import Any

import numpy as np
import OpenEXR

DIRECTORY = Path(__file__).parent

# Pattern index per channel, shared with tests/sgl/core/test_bitmap.cpp.
CHANNEL_INDEX = {"R": 0, "G": 1, "B": 2, "A": 3, "Y": 0}

SMALL = (123, 75)
# Larger than one decode task (about 1M pixels): 63 chunks of 16 scanlines (59 per task), or 72 tiles of
# 128 x 128 (64 per task), with partial chunks and tiles at the edges.
LARGE = (1100, 1001)


def pattern(width: int, height: int, channel: str, dtype: Any) -> np.ndarray:
    """
    Deterministic pattern with a 9-bit value per pixel. Each row is a ramp with a hashed shift, so rows and chunks
    differ while the data still compresses well. Values are exact in half, float and uint.

    :param width: Image width.
    :param height: Image height.
    :param channel: Channel name.
    :param dtype: numpy dtype of the channel (float16, float32 or uint32).
    :return: Array of shape (height, width).
    """
    x = np.arange(width, dtype=np.uint32)[None, :]
    y = np.arange(height, dtype=np.uint32)[:, None]
    row_hash = (y * np.uint32(2654435761)) >> np.uint32(23)
    v = (x + row_hash + np.uint32(CHANNEL_INDEX[channel] * 31)) & np.uint32(511)
    if dtype == np.uint32:
        return v * np.uint32(65537)
    return (v.astype(np.float32) / 128.0).astype(dtype)


def write(
    name: str,
    channels: dict[str, Any],
    compression: Any,
    size: tuple[int, int] = SMALL,
    origin: tuple[int, int] = (0, 0),
    tile_size: int = 0,
) -> None:
    """
    Write a single-part EXR fixture.

    :param name: File name.
    :param channels: Channel name to numpy dtype.
    :param compression: OpenEXR compression.
    :param size: Data window size.
    :param origin: Data window origin.
    :param tile_size: Tile size, or 0 for scanline images.
    """
    width, height = size
    window = (origin, (origin[0] + width - 1, origin[1] + height - 1))
    header: dict[str, Any] = {
        "compression": compression,
        "dataWindow": window,
        "displayWindow": window,
        "type": OpenEXR.scanlineimage,
    }
    if tile_size:
        tiles = OpenEXR.TileDescription()
        tiles.xSize = tile_size
        tiles.ySize = tile_size
        tiles.mode = OpenEXR.ONE_LEVEL
        header["type"] = OpenEXR.tiledimage
        header["tiles"] = tiles
    pixels = {c: pattern(width, height, c, dtype) for c, dtype in channels.items()}
    OpenEXR.File(header, pixels).write(str(DIRECTORY / name))


def write_reference(name: str) -> None:
    """
    Decode a lossy fixture with OpenEXR and store the result losslessly, as ``<name>-ref.exr``.

    :param name: File name of the lossy fixture.
    """
    with OpenEXR.File(str(DIRECTORY / name)) as file:
        window = file.header()["dataWindow"]
        header = {
            "compression": OpenEXR.ZIP_COMPRESSION,
            "dataWindow": window,
            "displayWindow": window,
            "type": OpenEXR.scanlineimage,
        }
        pixels = {c: ch.pixels for c, ch in file.channels().items()}
    OpenEXR.File(header, pixels).write(
        str(DIRECTORY / name.replace(".exr", "-ref.exr"))
    )


def rec709_luminance_weights() -> np.ndarray:
    """
    Luminance weights of the default (Rec. 709) chromaticities, like Imf::RgbaYca::computeYw.

    :return: Weights of R, G and B.
    """
    primaries = np.array([[0.64, 0.33], [0.30, 0.60], [0.15, 0.06]])
    white = np.array([0.3127, 0.3290])
    xyz = np.array([[x / y, 1.0, (1.0 - x - y) / y] for x, y in primaries]).T
    white_xyz = np.array(
        [white[0] / white[1], 1.0, (1.0 - white[0] - white[1]) / white[1]]
    )
    weights = np.linalg.solve(xyz, white_xyz)
    return weights / weights.sum()


def write_luminance_chroma(name: str, alpha: bool = False) -> None:
    """
    Write full-resolution Y, RY and BY float channels that encode RGB = pattern / 128 + 0.25.

    :param name: File name.
    :param alpha: Also write an A channel holding the pattern.
    """
    width, height = SMALL
    rgb = [
        pattern(width, height, c, np.float32).astype(np.float64) + 0.25 for c in "RGB"
    ]
    weights = rec709_luminance_weights()
    y = weights[0] * rgb[0] + weights[1] * rgb[1] + weights[2] * rgb[2]
    window = ((0, 0), (width - 1, height - 1))
    header = {
        "compression": OpenEXR.ZIP_COMPRESSION,
        "dataWindow": window,
        "displayWindow": window,
        "type": OpenEXR.scanlineimage,
    }
    pixels = {
        "Y": y.astype(np.float32),
        "RY": ((rgb[0] - y) / y).astype(np.float32),
        "BY": ((rgb[2] - y) / y).astype(np.float32),
    }
    if alpha:
        pixels["A"] = pattern(width, height, "A", np.float32)
    OpenEXR.File(header, pixels).write(str(DIRECTORY / name))


def main() -> None:
    half_rgba = {c: np.float16 for c in "RGBA"}
    lossless = {
        "none": OpenEXR.NO_COMPRESSION,
        "rle": OpenEXR.RLE_COMPRESSION,
        "zips": OpenEXR.ZIPS_COMPRESSION,
        "zip": OpenEXR.ZIP_COMPRESSION,
        "piz": OpenEXR.PIZ_COMPRESSION,
    }
    lossy = {
        "pxr24": OpenEXR.PXR24_COMPRESSION,
        "b44": OpenEXR.B44_COMPRESSION,
        "b44a": OpenEXR.B44A_COMPRESSION,
        "dwaa": OpenEXR.DWAA_COMPRESSION,
        "dwab": OpenEXR.DWAB_COMPRESSION,
    }
    for name, compression in lossless.items():
        write(f"scanline-{name}.exr", half_rgba, compression, origin=(-13, 7))
    for name, compression in lossy.items():
        write(f"scanline-{name}.exr", half_rgba, compression, origin=(-13, 7))
        write_reference(f"scanline-{name}.exr")

    write("float-rgb.exr", {c: np.float32 for c in "RGB"}, OpenEXR.ZIP_COMPRESSION)
    write("uint-rgb.exr", {c: np.uint32 for c in "RGB"}, OpenEXR.ZIP_COMPRESSION)
    write("uint-y.exr", {"Y": np.uint32}, OpenEXR.ZIP_COMPRESSION)
    # The first channel (A) is half, the others are converted to half when read.
    write(
        "mixed-types.exr",
        {"A": np.float16, "B": np.float32, "G": np.float32, "R": np.float32},
        OpenEXR.ZIP_COMPRESSION,
    )
    write_luminance_chroma("luminance-chroma.exr")
    write_luminance_chroma("luminance-chroma-alpha.exr", alpha=True)
    write(
        "tiled-zip.exr",
        {c: np.float16 for c in "RGB"},
        OpenEXR.ZIP_COMPRESSION,
        origin=(5, -3),
        tile_size=16,
    )
    write(
        "tiled-piz.exr",
        {c: np.float16 for c in "RGBA"},
        OpenEXR.PIZ_COMPRESSION,
        origin=(5, -3),
        tile_size=16,
    )

    write(
        "large-scanline.exr",
        {c: np.float16 for c in "RGB"},
        OpenEXR.ZIP_COMPRESSION,
        size=LARGE,
    )
    write(
        "large-tiled.exr",
        {c: np.float16 for c in "RGB"},
        OpenEXR.ZIP_COMPRESSION,
        size=LARGE,
        origin=(-13, 7),
        tile_size=128,
    )


if __name__ == "__main__":
    main()
