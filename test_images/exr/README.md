# EXR fixtures

These images test the OpenEXR reader in `tests/sgl/core/test_bitmap.cpp` with
layouts that `Bitmap::write_exr` cannot produce: every compression, tiled
images, data windows that do not start at the origin, `UINT` channels, and
channels of different types.

Every channel holds a deterministic pattern of 9-bit values (see `pattern()` in
`generate.py`), stored exactly as half, float or uint. The test recomputes the
pattern to check lossless files exactly.

| Files | Contents |
|-------|----------|
| `scanline-{none,rle,zips,zip,piz}.exr` | RGBA half, 123 x 75, data window origin (-13, 7) |
| `scanline-{pxr24,b44,b44a,dwaa,dwab}.exr` | Same, with lossy compression |
| `scanline-*-ref.exr` | The lossy files decoded by OpenEXR, stored with ZIP compression |
| `float-rgb.exr`, `uint-rgb.exr` | RGB float / uint, 123 x 75, ZIP |
| `uint-y.exr` | Y uint, 123 x 75, ZIP |
| `mixed-types.exr` | A half, B, G, R float, 123 x 75, ZIP |
| `luminance-chroma.exr` | Full-resolution Y, RY, BY float encoding RGB = pattern + 0.25 (Rec. 709 weights), 123 x 75, ZIP |
| `luminance-chroma-alpha.exr` | Same, with an A float channel holding the pattern |
| `tiled-zip.exr` | RGB half, 16 x 16 tiles, data window origin (5, -3), ZIP |
| `tiled-piz.exr` | RGBA half, 16 x 16 tiles, data window origin (5, -3), PIZ |
| `large-scanline.exr` | RGB half, 1100 x 1001, ZIP: more than one decode task |
| `large-tiled.exr` | RGB half, 1100 x 1001, 128 x 128 tiles, origin (-13, 7), ZIP |

To regenerate, run from the repository root:

```bash
pip install openexr numpy
python data/test_images/exr/generate.py
```

The OpenEXR Python package writes only the first level of mipmapped images, so
there is no mipmapped fixture. The reader selects level 0 through OpenEXRCore.
