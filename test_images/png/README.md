# PNG bit-depth fixtures

These 4 x 2 images cover 8-bit and 16-bit grayscale, grayscale with alpha, RGB,
and RGBA. They were generated with Bitmap's libpng writer. Tests load the stored
images so they also work with stb, whose writer only supports 8-bit PNGs.

Each channel contains all eight boundary values, rotated by its channel index.
Pixels, rows, and channels differ so exact comparisons detect precision loss,
channel swaps, and pixel or row reordering.

To regenerate with a libpng-enabled SlangPy build, run from the repository root:

```python
from pathlib import Path
import numpy as np
from slangpy import Bitmap

directory = Path("data/test_images/png")
for bit_depth in (8, 16):
    values = np.array(
        [0, 1, 255, 256, 257, 32768, 65534, 65535]
        if bit_depth == 16
        else [0, 1, 2, 127, 128, 253, 254, 255],
        dtype=f"uint{bit_depth}",
    )
    for channels in (1, 2, 3, 4):
        pixels = np.stack(
            [np.roll(values, channel) for channel in range(channels)], axis=-1
        ).reshape(2, 4, channels)
        Bitmap(pixels).write(directory / f"uint{bit_depth}-{channels}ch.png")
```
