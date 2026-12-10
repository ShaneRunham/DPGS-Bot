"""platekit/fastrank.py: the quick Max/Min filter must give exactly Pillow's pixels (plates must not change)."""
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "platekit"))
import fastrank  # noqa: E402


class Same(unittest.TestCase):
    def test_matches_pillow(self):
        rng = np.random.default_rng(7)
        for size in (3, 5, 9, 15):
            a = (rng.random((61, 89)) * 255).astype(np.uint8)
            a[a < 180] = 0
            im = Image.fromarray(a, "L")
            for F, op in ((ImageFilter.MaxFilter, np.maximum), (ImageFilter.MinFilter, np.minimum)):
                self.assertTrue(np.array_equal(np.asarray(fastrank._original(im, F(size))), np.asarray(fastrank.rank(im, size, op))),
                                (F.__name__, size))

    def test_other_filters_untouched(self):
        im = Image.new("RGB", (20, 20), (10, 20, 30))
        self.assertEqual(fastrank._filter(im, ImageFilter.MaxFilter(3)).tobytes(), fastrank._original(im, ImageFilter.MaxFilter(3)).tobytes())


if __name__ == "__main__":
    unittest.main()
