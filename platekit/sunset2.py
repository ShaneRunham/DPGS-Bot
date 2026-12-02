"""Sunset v2 (2026-12-02): Shane's plate. Live: variant "a" (golden hour); "b" (dusk) kept as an option."""
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

from real import (W, H, u, font, text_mask, rim_mask, paint, emboss, apply_shade, finish, sticker, name_mask,
                  ink_name, retro_sun, _palm, OPTS, slogan)
from real4 import metal_field


def grad(stops):
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    return np.broadcast_to(col, (H, W, 3)).astype(np.float32).copy()


def tint(a, mask, col, k=1.0):
    m = (np.asarray(mask, np.float32) / 255 * k)[..., None]
    return a * (1 - m) + np.array(col, np.float32) * m


def skyline2(seed, hmin, hmax, step_k=1.0):
    """A skyline layer plus a mask of its lit windows."""
    r = random.Random(seed); m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    win = Image.new("L", (W, H), 0); wd = ImageDraw.Draw(win)
    x = -u(10); ground = H - u(44)
    while x < W:
        w = r.randint(u(34), u(86)); h = r.randint(u(hmin), u(hmax))
        if abs(x + w / 2 - W / 2) < u(180):
            h = int(h * 0.55)
        top = ground - h
        d.rectangle((x, top, x + w, H), fill=255)
        if r.random() < 0.4:
            d.rectangle((x + w * 0.25, top - h * 0.14, x + w * 0.75, top), fill=255)
        if r.random() < 0.3:
            d.rectangle((x + w / 2 - 2, top - u(28), x + w / 2 + 2, top), fill=255)
        for wy in range(top + u(10), ground - u(8), u(12)):
            for wx in range(x + u(6), x + w - u(7), u(10)):
                if r.random() < 0.22:
                    wd.rectangle((wx, wy, wx + u(4), wy + u(5)), fill=r.choice((255, 210, 160)))
        x += w - 2   # buildings overlap slightly: no light gaps between them
    return m, ImageChops.multiply(win, m)


def neon(a, mask, col, core=(255, 240, 250)):
    for rad, k in ((22, 0.55), (8, 0.9)):
        g = mask.filter(ImageFilter.GaussianBlur(u(rad))).point(lambda v: min(255, int(v * 2.2)))
        a = tint(a, g, col, k)
    a = tint(a, mask, col)
    return tint(a, mask.filter(ImageFilter.MinFilter(3)), core, 0.85)


def sunset2(text, variant="a"):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if variant == "a":   # golden hour: cream sky warming to rose, gold sun
        a = grad([(0, (255, 246, 232)), (0.38, (255, 214, 200)), (0.66, (255, 160, 170)), (1, (220, 96, 150))])
        sun_top, sun_bot, sky_col, far_col = (255, 226, 120), (255, 120, 140), (120, 44, 112), (190, 96, 150)
    else:                # dusk: deep violet to magenta, hot sun, stars
        a = grad([(0, (34, 16, 66)), (0.3, (92, 30, 110)), (0.58, (214, 64, 132)), (0.78, (255, 132, 120)), (1, (120, 36, 96))])
        sun_top, sun_bot, sky_col, far_col = (255, 236, 140), (255, 70, 120), (36, 12, 46), (88, 30, 92)
        r = random.Random(2)
        st = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(st)
        for _ in range(110):
            x, y = r.randrange(W), r.randrange(int(H * 0.42)); b = r.randint(120, 255)
            sd.ellipse((x - 1, y - 1, x + 1, y + 1) if r.random() < 0.15 else (x, y, x, y), fill=b)
        a = tint(a, st, (255, 255, 255), 0.9)
    # sun: glow halo, striped disc with a vertical gradient
    cx, cy, R = W / 2, u(452), u(156)
    halo = np.exp(-((np.hypot(xx - cx, yy - cy) - R * 0.6) / (R * 1.1)) ** 2) * 0.55
    a = a * (1 - halo[..., None]) + np.array(sun_top, np.float32) * halo[..., None]
    disc = retro_sun(int(cx), int(cy), int(R)).filter(ImageFilter.GaussianBlur(0.8))
    sg = np.array(sun_top, np.float32) + (np.array(sun_bot, np.float32) - np.array(sun_top, np.float32)) * np.clip((yy - (cy - R)) / (2 * R), 0, 1)[..., None]
    m = (np.asarray(disc, np.float32) / 255 * 0.92)[..., None]
    a = a * (1 - m) + sg * m
    # two skyline layers with lit windows, palms in front
    far, farw = skyline2(11, 70, 150)
    near, nearw = skyline2(5, 40, 110)
    a = tint(a, far, far_col, 0.6); a = tint(a, farw, (255, 210, 150), 0.35)
    a = tint(a, near, sky_col, 0.85); a = tint(a, nearw.filter(ImageFilter.GaussianBlur(0.6)), (255, 214, 140), 0.85)
    k = 2; pm = Image.new("L", (W * k, H * k), 0); pd = ImageDraw.Draw(pm)
    _palm(pd, u(95) * k, H * k + 20, u(340) * k, u(40) * k, k)
    _palm(pd, u(1130) * k, H * k + 20, u(310) * k, -u(36) * k, k)
    _palm(pd, u(1050) * k, H * k + 20, u(220) * k, u(22) * k, k)
    pm = pm.resize((W, H), Image.LANCZOS)
    a = tint(a, pm, (sky_col if variant == "b" else (110, 40, 104)), 0.92)
    # ground haze line: the sun's reflection shimmering across the bottom
    shimmer = np.exp(-((yy - (H - u(44))) / u(6)) ** 2) * np.exp(-((xx - cx) / (R * 1.4)) ** 2) * 0.8
    a = a * (1 - shimmer[..., None]) + np.array((255, 230, 180), np.float32) * shimmer[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    # header: neon "Dont Panic"
    sc = text_mask("Dont Panic", font("Yellowtail-Regular.ttf", 160), (360, 26, 840, 150), max_stretch=1.2)
    b = np.asarray(base, np.float32)
    b = neon(b, sc, (255, 50, 150) if variant == "a" else (255, 70, 170))
    base = Image.fromarray(b.clip(0, 255).astype(np.uint8))
    # name and slogan
    main = name_mask(text, (140, 182, 1060, 488))
    sl = text_mask(slogan(), font("Oswald[wght].ttf", 100, 600), (400, 530, 800, 564), max_stretch=1.5, track=8)
    base = paint(base, sl, (255, 255, 255))
    default_ink = (44, 16, 60) if variant == "a" else (255, 240, 250)
    if OPTS.get("ink"):
        base = ink_name(base, main, default_ink)
    else:
        edge = (255, 236, 246) if variant == "a" else (40, 10, 50)
        base = paint(base, main.filter(ImageFilter.MaxFilter(13)), edge)
        base = paint(base, main, default_ink)
    # pink chrome rim
    rim = rim_mask(14, 8, 24)
    pf = np.asarray(metal_field("silver"), np.float32) * np.array([1.0, 0.72, 0.86])
    base = Image.composite(Image.fromarray(pf.clip(0, 255).astype(np.uint8)), base, rim)
    raised = ImageChops.lighter(main, rim)
    base = apply_shade(base, emboss(raised, 10, 2.2), 110, 160, mask=raised)
    # clear coat
    diag = xx * 0.5 + yy
    refl = np.exp(-((diag - W * 0.34) / (W * 0.16)) ** 2) * 26 + np.exp(-((diag - W * 0.27) / (W * 0.01)) ** 2) * 14
    base = Image.fromarray((np.asarray(base, np.float32) + refl[..., None]).clip(0, 255).astype(np.uint8)).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (40, 200, 214), (20, 20, 30), OPTS["month"], "DPGS")
    sticker(base, 1082, 36, 84, 66, (255, 70, 160), (255, 255, 255), "No.1", "BLACKI", border=(255, 214, 236))
    out = finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.0, letters=main)
    # pink chrome bolts
    o = np.asarray(out, np.float32).copy(); pad = u(50)
    for bx, by in ((175, 64), (1025, 64), (175, 536), (1025, 536)):
        cx2, cy2, R2 = pad + u(bx), pad + u(by), u(30)
        sl2 = o[cy2 - R2:cy2 + R2, cx2 - R2:cx2 + R2]
        y_, x_ = np.mgrid[-R2:R2, -R2:R2]; disk = (np.hypot(x_, y_) < R2 * 0.98)[..., None]
        lum = sl2[..., :3].mean(axis=2, keepdims=True) / 255
        pink = np.concatenate([lum * 255, lum * 170 + 10, lum * 210 + 10], axis=2)
        sl2[..., :3] = np.where(disk & (sl2[..., 3:4] > 200), pink, sl2[..., :3])
    return Image.fromarray(o.clip(0, 255).astype(np.uint8), "RGBA")
