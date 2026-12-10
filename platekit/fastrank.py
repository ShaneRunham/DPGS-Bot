"""Faster MaxFilter / MinFilter for the plate renderer (2026-12-10). Same pixels, about 10x quicker.

Pillow's rank filter sorts a k x k window for every pixel; a square max (or min) is separable, so it's the max over
k shifted rows and then k shifted columns, done on whole numpy arrays. Edges are padded by repeating the border pixel,
which is what Pillow does (Image.filter expands the image by k//2 with edge copies first). Only plain greyscale (L)
images with Max or Min are swapped; anything else goes to Pillow unchanged. install() is called by render.py, so it
only applies inside the renderer process. tests/test_fastrank.py checks the result is identical to Pillow's.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

_original = Image.Image.filter


def rank(img: Image.Image, size: int, op) -> Image.Image:
    a = np.asarray(img)
    r = size // 2
    p = np.pad(a, r, mode="edge")
    h, w = a.shape
    rows = p[:, 0:w].copy()
    for dx in range(1, size):
        op(rows, p[:, dx:dx + w], out=rows)
    out = rows[0:h].copy()
    for dy in range(1, size):
        op(out, rows[dy:dy + h], out=out)
    return Image.fromarray(out, "L")


def _filter(self, f):
    if isinstance(f, type):
        f = f()
    if self.mode == "L" and isinstance(f, (ImageFilter.MaxFilter, ImageFilter.MinFilter)) and f.size % 2 == 1:
        return rank(self, f.size, np.maximum if isinstance(f, ImageFilter.MaxFilter) else np.minimum)
    return _original(self, f)


def install():
    Image.Image.filter = _filter
