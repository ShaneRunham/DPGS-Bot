"""Kosmodo (2026-12-02): Wheelie bandit's own plate. Black JDM-style plate, cyan letters and rim, kanji region line,
kana, and a dragon head. From his reference photo; region text and dragon redrawn here."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageChops, ImageFont
import real
from real import W, H, u, text_mask, rim_mask, paint, emboss, apply_shade, sheen, finish, name_mask, ink_name

FD = Path(__file__).resolve().parent / "fonts"
CYAN = (40, 226, 214)
PLATE = (10, 10, 12)


def cjk(size, weight=600):
    f = ImageFont.truetype(str(FD / "NotoSansCJK-VF.ttc"), real.u(size))
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def kosmodo(text, region="東京都", number="69", kana="あ"):
    base = Image.new("RGB", (W, H), PLATE)
    a = np.asarray(base, np.float32) + np.random.default_rng(3).normal(0, 2.5, (H, W, 1))
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    rim = rim_mask(16, 12, 24)
    reg = text_mask(region, cjk(150, 800), (300, 76, 640, 172), max_stretch=1.0)
    num = text_mask(number, real.font("Oswald[wght].ttf", 200, 600), (680, 62, 820, 182), max_stretch=1.0)
    kn = text_mask(kana, cjk(150, 800), (66, 302, 176, 412), max_stretch=1.0)
    dragon = text_mask("🐲", ImageFont.truetype(str(FD / "NotoEmoji-Regular.ttf"), u(300)), (996, 262, 1150, 452), max_stretch=1.0)
    dragon = dragon.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 110 else 0)
    dragon = dragon.filter(ImageFilter.GaussianBlur(0.8))   # bolder, then re-smoothed so the edge is clean
    main = name_mask(text, (212, 214, 956, 500))   # clear of the kana and the dragon (2026-12-03)
    deco = ImageChops.lighter(ImageChops.lighter(reg, num), ImageChops.lighter(kn, dragon))
    # a faint cyan glow under everything raised, then the cyan paint
    glow = ImageChops.lighter(ImageChops.lighter(deco, main), rim).filter(ImageFilter.GaussianBlur(u(10)))
    base = Image.composite(Image.new("RGB", (W, H), tuple(int(c * 0.35) for c in CYAN)), base, glow.point(lambda v: v // 3))
    base = paint(base, ImageChops.lighter(deco, rim), CYAN)
    base = ink_name(base, main, CYAN)
    hot = ImageChops.subtract(ImageChops.lighter(main, deco), ImageChops.lighter(main, deco).filter(ImageFilter.MinFilter(5)))
    base = Image.composite(Image.new("RGB", (W, H), (200, 255, 250)), base, hot.point(lambda v: v // 3))  # neon edge
    from real import slogan
    sl = text_mask(slogan(), real.font("Oswald[wght].ttf", 100, 600), (420, 528, 780, 566), max_stretch=1.5, track=10)
    base = paint(base, sl, tuple(int(c * 0.8) for c in CYAN))
    raised = ImageChops.lighter(ImageChops.lighter(main, rim), deco)
    base = apply_shade(base, emboss(raised, 10, 2.2), 110, 150, mask=raised)
    base = sheen(base, 0.06).convert("RGBA")
    return finish(base, "slots", bolts=(), wear=0.04, letters=main)


def ImageOps_mirror(m):
    """The dragon faces left in the font; flip it so it faces the name like the reference."""
    bb = m.getbbox()
    if not bb:
        return m
    crop = m.crop(bb).transpose(Image.FLIP_LEFT_RIGHT)
    out = Image.new("L", m.size, 0); out.paste(crop, bb[:2]); return out


if __name__ == "__main__":
    real.OPTS.update(condition="clean", font=sys.argv[2] if len(sys.argv) > 2 else "classic")
    kosmodo(sys.argv[1] if len(sys.argv) > 1 else "BANDIT").save(sys.argv[3] if len(sys.argv) > 3 else "/tmp/k.png")
