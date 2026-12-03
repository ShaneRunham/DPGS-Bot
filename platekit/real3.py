"""Refined Carbon, Racing and City Night (2026-12-02)."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from real import W, H, u, font, text_mask, emboss, apply_shade, rim_mask, sticker, finish, paint, sheen, HERE
from real2 import vgrad, tint, header, stamp, OSW, BOLTS


# --- Carbon: 2x2 twill with anisotropic sheen and a clear coat ------------------------------------------
def carbon_weave(c=None, seed=2):
    """2x2 twill under a deep clear coat. Big diagonal patches flip which tows catch the light (the carbon shimmer)."""
    c = c or u(11)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    i, j = (xx // c).astype(int), (yy // c).astype(int)
    fx, fy = (xx % c) / c, (yy % c) / c
    horiz = ((i - j) % 4) < 2
    across = np.where(horiz, fy, fx)
    profile = np.sin(np.pi * across) ** 1.4
    rng = np.random.default_rng(seed)
    streak = np.convolve(rng.normal(0, 1, (W + H,)).astype(np.float32), np.ones(3) / 3, "same")
    fib = streak[(np.where(horiz, yy * 7 + i * 13, xx * 7 + j * 13).astype(int)) % (W + H)]
    # large-scale shimmer: a slow diagonal wave decides whether horizontal or vertical tows are lit
    t = (xx * 0.8 + yy * 1.0) / (W * 0.55)
    wave = 0.5 + 0.5 * np.sin(t * np.pi * 2 + 0.6)
    lit = np.where(horiz, 0.18 + 0.82 * wave, 0.18 + 0.82 * (1 - wave))
    v = 10 + 58 * profile * lit + 1.5 * fib * profile * lit
    v *= 1 - 0.18 * ((across < 0.04) | (across > 0.96))             # dark gaps between tows
    rgb = np.dstack([v, v * 1.0, v * 1.06])
    # clear coat: soft-box reflection across the upper part, a crisp edge to it, and darker edges (depth)
    box = np.exp(-(((yy - H * 0.17) / (H * 0.16)) ** 2)) * np.exp(-((xx - W * 0.5) / (W * 0.62)) ** 6) * 48
    edge = np.exp(-(((yy - H * 0.3) / (H * 0.012)) ** 2)) * 7 * np.exp(-((xx - W * 0.5) / (W * 0.6)) ** 6)
    vig = 1 - 0.35 * (np.clip(np.hypot((xx - W / 2) / (W * 0.6), (yy - H / 2) / (H * 0.75)), 0, 1) ** 2.5)
    rgb = rgb * vig[..., None] + (box + edge)[..., None]
    return Image.fromarray(rgb.clip(0, 255).astype(np.uint8))


def brushed(mask_box_top, mask_box_bot):
    """Brushed aluminium colour field for the letters: horizontal grain and a top-to-bottom gradient."""
    rng = np.random.default_rng(4)
    g = rng.normal(0, 1, (H, W // 60)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    tt = np.clip((y - u(mask_box_top) / H) / ((u(mask_box_bot) - u(mask_box_top)) / H), 0, 1)
    v = 236 - 70 * tt + 30 * np.exp(-((tt - 0.18) / 0.08) ** 2) + g * 0.6
    v = np.broadcast_to(v, (H, W))
    return Image.fromarray(np.dstack([v, v, v + 4]).clip(0, 255).astype(np.uint8))


def chrome_field():
    """Polished chrome: horizon-style reflection (light sky above, dark ground below) for rims and letter edges."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    v = np.where(y < 0.5, 250 - 120 * y, 120 - 80 * (y - 0.5)) + 40 * np.exp(-((y - 0.52) / 0.02) ** 2)
    v = np.broadcast_to(v, (H, W))
    return Image.fromarray(np.dstack([v, v, v + 6]).clip(0, 255).astype(np.uint8))


def carbon(text):
    base = carbon_weave()
    d = ImageDraw.Draw(base)
    d.rectangle((0, u(510), W, u(514)), fill=(214, 26, 46))
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = tint(base, hd.filter(ImageFilter.GaussianBlur(u(4))).point(lambda v: min(255, v * 2)), (4, 4, 6), 0.7)
    base = paint(base, hd, (255, 70, 86))   # brighter so it reads on the carbon weave (2026-12-03)
    from real import name_mask
    main = name_mask(text, (140, 178, 1060, 486))
    # letters: brushed aluminium faces with a polished chrome bevel round each edge
    bevel = ImageChops.subtract(main.filter(ImageFilter.MaxFilter(5)), main.filter(ImageFilter.MinFilter(7)))
    base = Image.composite(brushed(178, 486), base, main)
    base = Image.composite(chrome_field(), base, ImageChops.multiply(bevel, main))
    rim = rim_mask(14, 7, 24)
    base = Image.composite(chrome_field(), base, rim)
    return stamp(base, text, None, foot_col=(236, 236, 240),
                 stickers=(((214, 26, 46), (255, 255, 255)), ((236, 236, 236), (20, 20, 20))), wear=0.04, gloss=0.03)



def slogan_pill(base, bg, fg, y0=522, y1=568, border=None):
    """Slogan on a rounded pill sized to the text, for plates whose bottom edge is busy (checker bands)."""
    from real import slogan, font, text_mask, u, W, paint
    from PIL import ImageDraw
    m = text_mask(slogan(), font("Oswald[wght].ttf", 100, 600), (150, y0 + 10, 1050, y1 - 10), max_stretch=1.15, track=8)
    bb = m.getbbox() or (W // 2 - u(100), 0, W // 2 + u(100), 0)
    box = (bb[0] - u(28), u(y0), bb[2] + u(28), u(y1))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle(box, u(20), fill=bg)
    if border:
        d.rounded_rectangle(box, u(20), outline=border, width=u(3))
    return paint(base, m, fg)


# --- Racing: solid livery stripes with a pinstripe, bordered checker band -----------------------------------
def racing(text):
    base = Image.new("RGB", (W, H), (247, 247, 245))
    def band(x0, width):  # a stripe from bottom-left up to the top, clipped to the plate
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon([(u(x0), H), (u(x0 + 330), 0), (u(x0 + 330 + width), 0), (u(x0 + width), H)], fill=255)
        return m
    red, gap, blk = band(-150, 58), band(-92, 10), band(-82, 30)
    base = tint(base, red, (206, 18, 36)); base = tint(base, blk, (22, 22, 26))
    # checker band inside the rim, with thin border lines
    top = u(530); sq = u(15); d = ImageDraw.Draw(base)
    ch = Image.new("L", (W, H), 0); cd = ImageDraw.Draw(ch)
    for i in range(W // sq + 2):
        for jrow in range(2):
            if (i + jrow) % 2 == 0:
                cd.rectangle((i * sq, top + jrow * sq, i * sq + sq - 1, top + jrow * sq + sq - 1), fill=255)
    base = tint(base, ch, (22, 22, 26))
    d.rectangle((0, top - u(5), W, top - u(2)), fill=(22, 22, 26)); d.rectangle((0, top + 2 * sq + u(2), W, top + 2 * sq + u(5)), fill=(22, 22, 26))
    hd = header("DPGS Racing", f="KaushanScript-Regular.ttf", size=130, weight=None, box=(430, 30, 790, 118), stretch=1.2, track=0)
    base = paint(base, hd, (206, 18, 36))
    base = slogan_pill(base, (22, 22, 26), (255, 255, 255), 520, 572)
    return stamp(base, text, (18, 18, 22), foot=None, main_box=(212, 160, 1072, 490),
                 stickers=(((250, 200, 40), (30, 30, 30)), ((206, 18, 36), (255, 255, 255))), wear=0.1, gloss=0.1)


# --- City Night: sky glow, stars, two skyline layers, varied windows ---------------------------------------
def city(text):
    base = Image.new("RGB", (W, H), (245, 245, 242))
    band_h = u(176)
    sky = vgrad([(0, (8, 10, 34)), (0.08, (24, 22, 72)), (0.15, (96, 40, 108)), (0.22, (236, 96, 130)), (1, (236, 96, 130))])
    bm = Image.new("L", (W, H), 0); ImageDraw.Draw(bm).rectangle((0, 0, W, band_h), fill=255)
    base = Image.composite(sky, base, bm)
    r = random.Random(3); d = ImageDraw.Draw(base)
    for _ in range(70):  # stars in the upper sky
        x, y = r.randrange(W), r.randrange(int(band_h * 0.45)); b = r.randint(140, 255)
        d.point((x, y), fill=(b, b, b));
    def layer(seed, hmin, hmax, wmin, wmax, colour, lit, win_p):
        rr = random.Random(seed); m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m)
        wn = Image.new("L", (W, H), 0); wd = ImageDraw.Draw(wn); x = -u(10)
        while x < W:
            w = rr.randint(u(wmin), u(wmax)); h = rr.randint(u(hmin), u(hmax)); top = band_h - h
            md.rectangle((x, top, x + w, band_h), fill=255)
            if rr.random() < 0.35:
                md.rectangle((x + w * 0.25, top - h * 0.12, x + w * 0.75, top), fill=255);
            if rr.random() < 0.25:
                md.rectangle((x + w / 2 - 1, top - u(26), x + w / 2 + 1, top), fill=255)
            for wy in range(top + u(9), band_h - u(8), u(11)):
                for wx in range(x + u(6), x + w - u(7), u(10)):
                    if rr.random() < win_p:
                        wd.rectangle((wx, wy, wx + u(4), wy + u(5)), fill=rr.choice((255, 200, 150)))
            x += w + rr.randint(0, u(3))
        return m, wn
    far, farw = layer(11, 50, 110, 40, 90, None, None, 0.10)
    near, nearw = layer(3, 24, 80, 34, 80, None, None, 0.22)
    base = tint(base, far, (44, 34, 88), 1.0); base = tint(base, farw, (255, 196, 140), 0.55)
    base = tint(base, near, (10, 12, 30), 1.0); base = tint(base, nearw.filter(ImageFilter.GaussianBlur(0.5)), (255, 214, 120), 0.95)
    d = ImageDraw.Draw(base)
    d.rectangle((0, band_h, W, band_h + u(5)), fill=(238, 60, 110))
    d.rectangle((0, u(522), W, H), fill=(24, 28, 72)); d.rectangle((0, u(518), W, u(522)), fill=(238, 60, 110))
    hd = header("DONTPANICGANGERS", box=(330, 26, 870, 80), track=8)
    sh = hd.filter(ImageFilter.GaussianBlur(u(3)))
    base = tint(base, sh, (0, 0, 0), 0.6); base = paint(base, hd, (255, 255, 255))
    return stamp(base, text, (24, 28, 72), main_box=(140, 200, 1060, 494), foot_col=(255, 255, 255),
                 stickers=(((250, 200, 40), (30, 30, 30)), ((238, 60, 110), (255, 255, 255))), wear=0.1, gloss=0.1)


NEW = {"carbon": carbon, "racing": racing, "city": city}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    only = sys.argv[2:] or list(NEW)
    out = HERE / "real3"; out.mkdir(exist_ok=True)
    for n in only:
        NEW[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in NEW if (out / f"{n}.png").exists()]
    w, h = ims[0].size
    s = Image.new("RGB", (w, h * len(ims)), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, (0, i * h), im)
    s.resize((w * 2 // 3, h * len(ims) * 2 // 3), Image.LANCZOS).save(out / "sheet.png")
    print("ok", len(ims))
