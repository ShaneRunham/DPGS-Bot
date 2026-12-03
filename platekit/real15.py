"""Plate add-ons (built 2026-12-03 from the previews Shane approved; open to members at plates.ADD_AT, Mon 7 Dec 3pm).
Letter finishes (chrome, neon tubes, two-tone, glow in the dark with lights on/off), frames, stickers, and the Camo and
Diamond Plate designs. render.py captures the name's mask while a plate draws, then calls apply() on the finished plate,
so every finish works on every design. Preview code + sheets: plate-draft/ideas-2026-12-03/."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
import real
from real import W, H, u, font, text_mask, name_mask, paint, emboss, apply_shade, sheen, sticker, rim_mask, OPTS  # noqa

PK = Path(__file__).resolve().parent
OSW = "Oswald[wght].ttf"
EMO = str(PK / "fonts/NotoEmoji-Regular.ttf")

FRAMES = {
    "chrome": [(0, (238, 244, 252)), (0.30, (170, 184, 204)), (0.48, (60, 64, 76)), (0.52, (220, 226, 236)),
               (0.75, (130, 136, 148)), (1, (220, 224, 230))],
    "gold": [(0, (255, 240, 180)), (0.30, (226, 176, 70)), (0.48, (120, 74, 14)), (0.52, (255, 226, 140)),
             (0.75, (196, 138, 40)), (1, (250, 220, 140))],
    "black": [(0, (64, 64, 70)), (0.10, (34, 34, 38)), (1, (12, 12, 14))],
    "pink": [(0, (255, 140, 200)), (0.12, (238, 52, 130)), (1, (150, 14, 72))],
}


def padded(mask):
    m = Image.new("L", (W + 2 * u(50), H + 2 * u(50)), 0); m.paste(mask, (u(50), u(50))); return m


def glow_dark(img, main, raised, col=(150, 255, 120)):
    """Lights off. The plate falls into near-black (keeping its own light/dark so the design is still faintly there),
    the phosphor letters glow unevenly and throw light onto the plate face, bolts and rim; header/slogan glow faintly."""
    col = np.array(col, np.float32)
    main = padded(main)
    rest = Image.new("L", main.size, 0)
    for r in raised:
        rest = ImageChops.lighter(rest, padded(r))
    rest = ImageChops.subtract(rest, main.filter(ImageFilter.MaxFilter(9)))
    a = np.asarray(img, np.float32).copy(); rgb = a[..., :3]; alpha = a[..., 3:] / 255
    albedo = (rgb.mean(axis=2, keepdims=True) / 255) ** 1.1
    dark = albedo * np.array([10, 12, 18]) + 3
    m = blur(main, 0)[..., None]
    spill = (blur(main, u(10)) * 0.55 + blur(main, u(34)) * 0.55 + blur(main, u(110)) * 0.45)[..., None]
    spill_r = (blur(rest, u(8)) * 0.35 + blur(rest, u(30)) * 0.25)[..., None]
    lit = dark + col * albedo * (spill * 1.25 + spill_r) * 0.85
    core = blur(main.filter(ImageFilter.MinFilter(int(u(9)) | 1)), u(6))[..., None]
    grain = fbm(main.size[::-1], 3, cells=(40, 9, 3), w=(0.45, 0.35, 0.2))[..., None]
    relief = np.asarray(emboss(main, 6, 1.6), np.float32)[..., None] / 255
    phos = col * (0.66 + 0.26 * core + 0.16 * (grain - 0.5)) + np.array([255, 255, 255]) * 0.20 * core ** 2
    phos = phos * (0.82 + 0.36 * relief)
    r_ = blur(rest, 0)[..., None]
    phos_r = col * (0.30 + 0.10 * (grain - 0.5))
    out = lit * (1 - m) + phos * m
    out = out * (1 - r_) + (out * 0.3 + phos_r) * r_
    edge = np.asarray(img.getchannel("A"), np.float32) / 255
    inner = np.asarray(img.getchannel("A").filter(ImageFilter.MinFilter(int(u(7)) | 1)).filter(ImageFilter.GaussianBlur(u(3))), np.float32) / 255
    yy = np.linspace(1.0, 0.35, edge.shape[0], dtype=np.float32)[:, None]
    out = out + (np.clip(edge - inner, 0, 1) * yy)[..., None] * np.array([70, 86, 120])
    halo = (blur(main, u(26)) * 0.35)[..., None]
    a[..., :3] = np.clip(out, 0, 255)
    a[..., 3:] = np.maximum(alpha, np.clip(halo * 0.7, 0, 1)) * 255
    a[..., :3] = np.where(alpha > 0.02, a[..., :3], col * 0.9)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def vgrad(bb, stops):
    y = np.clip((np.arange(H, dtype=np.float32)[:, None] - bb[1]) / max(1, bb[3] - bb[1]), 0, 1)
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    return Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8))


def outline(base, main, col=(16, 16, 20), r=15):
    return paint(base, main.filter(ImageFilter.MaxFilter(r)), col)


def emoji_art(ch, col, size=400):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((size / 2, size / 2), ch, font=ImageFont.truetype(EMO, int(size * 0.8)), fill=col, anchor="mm")
    return im.crop(im.getbbox())


def logo_art():
    im = Image.open(PK.parent / "assets/server_icon.png").convert("RGBA").resize((400, 400), Image.LANCZOS)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 399, 399), fill=255); im.putalpha(m); return im


def flag_art():
    import real11
    f = real11.union_flag(300).convert("RGBA"); return f


def textured(text, base, ink, head_ink=None, foot_ink=None, rim_col=None, raised=True):
    """us_classic layout on any background."""
    rim = rim_mask(14, 8, 24)
    head = text_mask("DONTPANICGANGERS", font(OSW, 120, 600), (300, 62, 900, 128), max_stretch=1.3, track=6)
    main = name_mask(text, (140, 178, 1060, 500))
    footm = text_mask(real.slogan(), font(OSW, 100, 500), (390, 522, 810, 560), max_stretch=1.4, track=8)
    hf = ImageChops.lighter(head, footm); hc = head_ink or ink
    base = outline(base, hf, (16, 16, 20) if sum(hc) / 3 > 110 else (238, 236, 226), 9)
    base = paint(base, hf, hc)
    base = paint(base, rim, rim_col or ink)
    if OPTS.get("ink") in real.INKS:     # the member's letter colour (same rules and outline as every other plate)
        base = real.ink_name(base, main, ink)
    else:
        base = outline(base, main, (16, 16, 20) if sum(ink) / 3 > 110 else (238, 236, 226), 13)
        base = paint(base, main, ink)
    allr = ImageChops.lighter(ImageChops.lighter(head, main), ImageChops.lighter(rim, footm))
    if raised:
        base = apply_shade(base, emboss(allr, 10, 2.2), 140, 150, mask=allr)
    base = sheen(base, 0.05).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (40, 120, 220), (255, 255, 255), OPTS["month"], "DPGS")
    sticker(base, 1082, 36, 84, 66, (238, 60, 110), (255, 255, 255), OPTS["year"], "0069")
    return real.finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.2, letters=main)


def blur(m, r):
    return np.asarray(m.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


def fbm(shape, seed, cells=(64, 24, 8), w=(0.5, 0.3, 0.2)):
    rng = np.random.default_rng(seed); out = np.zeros(shape, np.float32)
    for c, k in zip(cells, w):
        n = Image.fromarray((rng.random((shape[0] // c + 2, shape[1] // c + 2)) * 255).astype(np.uint8))
        out += np.asarray(n.resize((shape[1] + 2 * c, shape[0] + 2 * c), Image.BICUBIC).crop((c, c, c + shape[1], c + shape[0])), np.float32) / 255 * k
    return out


def chrome(base, main):
    """Mirror chrome: reflects sky above a dark horizon and bright ground below, bevelled edges catch the light."""
    bb = main.getbbox()
    base = outline(base, main, (12, 12, 16), 13)
    stops = [(0, (250, 253, 255)), (0.20, (214, 228, 246)), (0.46, (150, 170, 198)), (0.50, (40, 42, 52)),
             (0.535, (120, 108, 96)), (0.68, (214, 206, 194)), (0.86, (255, 252, 246)), (1, (190, 186, 180))]
    env = np.asarray(vgrad(bb, stops), np.float32)
    sh = np.asarray(emboss(main, 7, 1.4, light=(-0.5, -0.8, 0.45)), np.float32)[..., None] / 255   # bevel
    env = env * (0.82 + 0.45 * sh) + 160 * np.clip(sh - 0.70, 0, 1) * 3                          # hot edge glints
    m = np.asarray(main, np.float32)[..., None] / 255
    b = np.asarray(base.convert("RGB"), np.float32)
    out = Image.fromarray((b * (1 - m) + env.clip(0, 255) * m).astype(np.uint8))
    return glints(out, main, sh[..., 0])


def glints(img, main, sh, n=2):
    """Two small four-point star glints on the brightest letter edges."""
    mk = np.asarray(main) > 128
    ys, xs = np.where((sh > np.percentile(sh[mk], 99.5)) & mk)
    if len(xs) == 0:
        return img
    order = np.argsort(xs); picks = [order[int(len(order) * f)] for f in (0.18, 0.72)][:n]
    lay = Image.new("L", img.size, 0); d = ImageDraw.Draw(lay)
    for i in picks:
        x, y = int(xs[i]), int(ys[i]); r = u(26)
        d.polygon([(x - r, y), (x - 3, y - 3), (x, y - r), (x + 3, y - 3), (x + r, y), (x + 3, y + 3), (x, y + r), (x - 3, y + 3)], fill=255)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=255)
    lay = lay.filter(ImageFilter.GaussianBlur(1.4))
    return Image.composite(Image.new("RGB", img.size, (255, 255, 255)), img, lay)


def clear_letters(base, main, grow=11):
    """Paint the plate back over the letters (filled from the surrounding plate), for finishes that only draw a tube."""
    hole = main.filter(ImageFilter.MaxFilter(grow))
    keep = np.asarray(ImageChops.invert(hole), np.float32)[..., None] / 255
    b = np.asarray(base.convert("RGB"), np.float32)
    acc, wsum = np.zeros_like(b), np.zeros_like(keep)
    for r in (u(8), u(24), u(60)):
        num = np.dstack([np.asarray(Image.fromarray((b[..., i] * keep[..., 0]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) for i in range(3)])
        den = np.asarray(Image.fromarray((keep[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)[..., None] / 255
        ok = den > 0.15
        acc = np.where(ok & (wsum == 0), num / np.maximum(den, 1e-3), acc); wsum = np.where(ok, 1, wsum)
    h = blur(hole, 2)[..., None]
    return Image.fromarray((b * (1 - h) + acc * h).clip(0, 255).astype(np.uint8))


def letter_spans(mask):
    cols = np.asarray(mask, np.uint8).max(axis=0) > 60
    spans, x = [], 0
    while x < len(cols):
        if cols[x]:
            s = x
            while x < len(cols) and cols[x]: x += 1
            spans.append((s, x))
        x += 1
    return spans


def neon_tubes(col, dark=True):
    """Outline neon: a glass tube traced round each letter, white-hot core, a break where each tube's electrode
    goes into the backing, light thrown onto the plate."""
    def f(base, main):
        c = np.array(col, np.float32)
        w = int(u(16)) | 1
        ring = ImageChops.subtract(main, main.filter(ImageFilter.MinFilter(w)))
        ring = ring.filter(ImageFilter.GaussianBlur(1.2))
        bb = main.getbbox(); cut = Image.new("L", (W, H), 255); d = ImageDraw.Draw(cut)
        for s, e in letter_spans(main):                                              # electrode gap, bottom of each letter
            x = s + (e - s) * 0.22; d.rectangle((x, bb[3] - u(40), x + u(14), bb[3] + 4), fill=0)
        ring = ImageChops.multiply(ring, cut)
        base = clear_letters(base, main)
        a = np.asarray(base.convert("RGB"), np.float32) * (0.55 if dark else 0.92)   # dim dark plates; light ones stay light
        for r, k in ((u(60), 0.35), (u(22), 0.55), (u(7), 0.6)):
            g = blur(ring, r)[..., None]
            a = a + (c - a * 0.4) * np.clip(g * k * 2.0, 0, 1) * 0.85
        rr = blur(ring, 0)[..., None]
        core = blur(ring.filter(ImageFilter.MinFilter(int(u(7)) | 1)), 2)[..., None]
        tube = c * 0.9 + 255 * 0.1
        a = a * (1 - rr) + tube * rr
        a = a * (1 - core) + np.array([255, 252, 255]) * core
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return f


def twotone(c0, c1, edge=None):
    def f(base, main):
        bb = main.getbbox()
        L = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
        ring = np.asarray(ImageChops.subtract(main.filter(ImageFilter.MaxFilter(25)), main)) > 128
        plate = float(np.asarray(base.convert("L"), np.float32)[ring].mean()) if ring.any() else 128
        if edge:
            base = outline(base, main, edge, 13)
        elif plate < 120 and min(L(c0), L(c1)) < 120:      # dark plate, a dark end: light outline keeps it readable
            base = outline(base, main, (246, 246, 244), 13)
        elif plate >= 120 and max(L(c0), L(c1)) > 140:     # light plate, a light end: dark outline
            base = outline(base, main, (16, 16, 20), 13)
        g = vgrad(bb, [(0, c0), (0.12, c0), (0.88, c1), (1, c1)])
        sh = np.asarray(emboss(main, 8, 2.0), np.float32)[..., None] / 255
        g = np.asarray(g, np.float32) * (0.8 + 0.4 * sh)
        m = np.asarray(main, np.float32)[..., None] / 255
        b = np.asarray(base.convert("RGB"), np.float32)
        return Image.fromarray((b * (1 - m) + g.clip(0, 255) * m).astype(np.uint8))
    return f


def glow_day(img, main, col=(150, 255, 120)):
    """Lights on: glow paint is a pale, slightly milky version of its colour."""
    main = padded(main); a = np.asarray(img, np.float32).copy()
    ring = np.asarray(ImageChops.subtract(main.filter(ImageFilter.MaxFilter(31)), main.filter(ImageFilter.MaxFilter(13)))) > 128
    light = ring.any() and a[..., :3][ring].mean() > 140
    mix = 0.78 if light else 0.35                    # pale glow paint reads on dark plates; light plates need more colour
    m = blur(main, 0)[..., None]; pale = np.array(col) * mix + np.array([228, 232, 214]) * (1 - mix)
    a[..., :3] = a[..., :3] * (1 - m) + (a[..., :3] * 0.25 + pale * 0.75) * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def split(day, night):
    """One picture showing both: lit on the left, dark on the right, soft diagonal seam."""
    w, h = day.size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    m = np.clip((xx - (w * 0.40 + (h - yy) * 0.35)) / u(40), 0, 1)
    mm = Image.fromarray((m * 255).astype(np.uint8))
    return Image.composite(night, day, mm)


def frame(img, kind, text="EARN YOUR SPOT · DPGS", strip=False):
    """Dealer frame fitted to the plate's own outline (works for car, UK and bike plates), slogan on the bottom bar,
    chrome screw caps over the plate's top holes."""
    a = img.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    bx = a.getbbox(); pw, ph = bx[2] - bx[0], bx[3] - bx[1]
    side, top, bot = u(30), u(32), (u(100) if strip else u(86))
    Wf, Hf = pw + 2 * side, ph + top + bot
    pad = u(60)
    out = Image.new("RGBA", (Wf + 2 * pad, Hf + 2 * pad), (0, 0, 0, 0))
    shape = Image.new("L", (Wf, Hf), 0); d = ImageDraw.Draw(shape)
    d.rounded_rectangle((0, 0, Wf - 1, Hf - 1), u(50), fill=255)
    win = Image.new("L", (Wf, Hf), 0); ImageDraw.Draw(win).rounded_rectangle((side + u(6), top + u(6), side + pw - u(6), top + ph - u(6)), u(26), fill=255)
    ring = ImageChops.subtract(shape, win)
    y = np.linspace(0, 1, Hf, dtype=np.float32)[:, None]
    stops = FRAMES[kind]; col = np.zeros((Hf, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    face = np.broadcast_to(col, (Hf, Wf, 3)).copy()
    metal = kind in ("chrome", "gold")
    hgt = np.asarray(ring.filter(ImageFilter.GaussianBlur(u(9))), np.float32) / 255     # rounded bar profile
    gy, gx = np.gradient(hgt)
    k = 1.0 / max(1e-6, np.abs(gy).max())
    sh = np.clip(0.55 - (gy * 0.85 + gx * 0.35) * k * 0.9, 0, 1)[..., None]               # lit from above-left
    if metal:   # polished tube: dark-to-bright by the curve of the bar, with a hard specular line
        lo, hi = {"chrome": ((58, 64, 78), (252, 253, 255)), "gold": ((104, 62, 10), (255, 232, 150))}[kind]
        lo, hi = np.array(lo, np.float32), np.array(hi, np.float32)
        face = 0.35 * face + 0.65 * (lo + (hi - lo) * np.clip(sh * 1.15, 0, 1) ** 1.4)
        face += 255 * np.clip(sh - 0.78, 0, 1) * 2.5
    else:
        topw = np.clip(1.2 - np.linspace(0, 1, Hf, dtype=np.float32)[:, None, None] * 1.6, 0, 1)
        face = face * (0.6 + 0.6 * sh) + 255 * np.clip(sh - 0.72, 0, 1) * 1.4 * topw   # glossy highlight, top edge only
    face = Image.fromarray(face.clip(0, 255).astype(np.uint8)).convert("RGBA")
    td = ImageDraw.Draw(face)
    tcol = {"chrome": (24, 26, 32), "gold": (60, 34, 6), "black": (236, 236, 240), "pink": (255, 255, 255)}[kind]
    tf = ImageFont.truetype(str(PK / "fonts" / OSW), u(50)); tf.set_variation_by_axes([600])
    by = top + ph + bot / 2
    if strip:      # classic dealer frame: black inset strip with raised chrome letters
        sx0, sy0, sx1, sy1 = side + u(70), top + ph + u(22), Wf - side - u(70), Hf - u(20)
        td.rounded_rectangle((sx0, sy0, sx1, sy1), u(12), fill=(14, 14, 16))
        td.rounded_rectangle((sx0, sy0, sx1, sy0 + u(4)), u(2), fill=(4, 4, 6))
        lm = Image.new("L", face.size, 0); ImageDraw.Draw(lm).text((Wf / 2, by), text, font=tf, fill=255, anchor="mm")
        ch = np.asarray(vgrad_h(face.size, lm.getbbox(), [(0, (255, 255, 255)), (0.45, (190, 198, 212)), (0.5, (90, 96, 110)), (0.56, (235, 238, 244)), (1, (160, 166, 178))]))
        face.paste(Image.fromarray(ch).convert("RGBA"), (0, 0), lm)
    else:
        if metal:      # letters stamped into metal: dark fill with a light lower lip
            td.text((Wf / 2, by + 2), text, font=tf, fill=(255, 255, 255, 120), anchor="mm")
        td.text((Wf / 2, by), text, font=tf, fill=tcol, anchor="mm")
    tf2 = ImageFont.truetype(str(PK / "fonts" / OSW), u(26)); tf2.set_variation_by_axes([600])
    td.text((Wf / 2, top / 2 + 1), "DONTPANICGANGERS", font=tf2, fill=(120, 12, 56) if kind == "pink" else tcol, anchor="mm")
    face.putalpha(ring)
    s = Image.new("RGBA", (Wf, Hf), (0, 0, 0, 170)); s.putalpha(shape.point(lambda v: v * 170 // 255))
    out.alpha_composite(s, (pad + u(6), pad + u(16))); out = out.filter(ImageFilter.GaussianBlur(u(14)))
    pl = img.crop(bx); plm = pl.getchannel("A")
    inner_sh = Image.new("RGBA", (Wf, Hf), (0, 0, 0, 0))                                  # frame casts a shadow inward
    sm = ImageChops.subtract(shape, win.filter(ImageFilter.MinFilter(int(u(14)) | 1))).filter(ImageFilter.GaussianBlur(u(8)))
    inner_sh.putalpha(ImageChops.multiply(sm.point(lambda v: v * 130 // 255), win))
    out.alpha_composite(pl, (pad + side, pad + top))
    out.alpha_composite(inner_sh, (pad, pad))
    out.alpha_composite(face, (pad, pad))
    # screw caps over the top holes, if the plate has bolts there (car plates)
    return out


def vgrad_h(size, bb, stops):
    w, h = size
    y = np.clip((np.arange(h, dtype=np.float32)[:, None] - bb[1]) / max(1, bb[3] - bb[1]), 0, 1)
    col = np.zeros((h, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    return np.broadcast_to(col, (h, w, 3)).astype(np.uint8)


def screw_caps(img, pts, r):
    for (x, y) in pts:
        s = 4; R = r * s
        cap = Image.new("RGBA", (2 * R, 2 * R), (0, 0, 0, 0)); yy, xx = np.mgrid[0:2 * R, 0:2 * R].astype(np.float32)
        dd = np.hypot(xx - R, yy - R) / R; ins = dd < 1
        sh = np.clip(1 - np.hypot(xx - R * 0.65, yy - R * 0.6) / (R * 1.4), 0, 1)
        v = 60 + 190 * sh ** 1.5 + 40 * (dd > 0.85)
        rgba = np.dstack([v, v, v * 1.04, ins * 255.0]).clip(0, 255).astype(np.uint8)
        cap = Image.fromarray(rgba, "RGBA").resize((2 * r, 2 * r), Image.LANCZOS)
        shd = Image.new("RGBA", cap.size, (0, 0, 0, 0)); shd.putalpha(cap.getchannel("A").point(lambda q: q // 2))
        img.alpha_composite(shd.filter(ImageFilter.GaussianBlur(3)), (int(x - r + 3), int(y - r + 5)))
        img.alpha_composite(cap, (int(x - r), int(y - r)))
    return img


def flame_art2(size=420):
    """Proper flame sticker: three tongues, red-orange-yellow bands."""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def tongue(cx, w, h, colr):
        pts = []
        for t in np.linspace(0, 1, 40):
            y = size - t * h; x = cx + w * (1 - t) ** 0.8 * np.sin(np.pi * (1 - t) ** 0.6) * 0.9 + w * 0.25 * np.sin(t * 7) * t
            pts.append((x, y))
        for t in np.linspace(1, 0, 40):
            y = size - t * h; x = cx - w * (1 - t) ** 0.8 * np.sin(np.pi * (1 - t) ** 0.6) * 0.9 + w * 0.15 * np.sin(t * 5) * t
            pts.append((x, y))
        d.polygon(pts, fill=colr)
    tongue(size * 0.5, size * 0.75, size * 0.98, (226, 40, 24))
    tongue(size * 0.5, size * 0.52, size * 0.72, (255, 130, 20))
    tongue(size * 0.5, size * 0.30, size * 0.44, (255, 222, 60))
    return im.crop(im.getbbox())


def text_sticker(txt, bg, fg, w=520, h=150, font_file=OSW, wt=700):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=bg)
    size = 110
    while True:
        f = ImageFont.truetype(str(PK / "fonts" / font_file), size)
        try: f.set_variation_by_axes([wt])
        except Exception: pass
        if d.textlength(txt, font=f) <= w - 50 or size < 40: break
        size -= 4
    d.text((w / 2, h / 2 + 4), txt, font=f, fill=fg, anchor="mm")
    return im


def checker_art(n=6, s=60):
    im = Image.new("RGBA", (n * s, n * s // 1.5 if False else int(n * s * 0.66)), (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    for i in range(n):
        for j in range(int(n * 0.66) + 1):
            if (i + j) % 2: d.rectangle((i * s, j * s, i * s + s, j * s + s), fill=(16, 16, 18))
    return im


def vinyl2(art, size, rot=-8, peel=False, worn=0.0, seed=1):
    """Die-cut vinyl: white border, gloss streak, optional lifted corner, optional scuffs (beat-up plates)."""
    k = size / max(art.size); art = art.resize((max(1, int(art.width * k)), max(1, int(art.height * k))), Image.LANCZOS)
    b = u(9); c = Image.new("RGBA", (art.width + 2 * b, art.height + 2 * b), (0, 0, 0, 0)); c.alpha_composite(art, (b, b))
    a = c.getchannel("A").point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(2 * b + 1)).filter(ImageFilter.GaussianBlur(1.0))
    base = Image.new("RGBA", c.size, (250, 250, 247, 255)); base.putalpha(a); base.alpha_composite(c)
    g = Image.new("L", c.size, 0); ImageDraw.Draw(g).polygon([(0, c.height * 0.5), (c.width * 0.5, 0), (c.width * 0.68, 0), (0, c.height * 0.75)], fill=52)
    base.alpha_composite(Image.merge("RGBA", (*[Image.new("L", c.size, 255)] * 3, ImageChops.multiply(g, a))))
    if worn:
        rng = np.random.default_rng(seed)
        n = fbm((c.height, c.width), seed, cells=(max(2, c.width // 6), max(2, c.width // 20), 2), w=(0.5, 0.3, 0.2))
        scuff = np.clip((n - (0.62 - worn * 0.2)) * 6, 0, 1)
        arr = np.asarray(base, np.float32).copy()
        arr[..., :3] = arr[..., :3] * (1 - scuff[..., None] * 0.55) + np.array([235, 232, 225]) * scuff[..., None] * 0.55
        arr[..., 3] *= 1 - np.clip((n - 0.78) * 8, 0, 1) * worn          # a few bits worn right through
        base = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    if peel:       # top-right corner lifting: cut the corner, fold it back as grey backing with a shadow under it
        w, h = base.size; cnr = int(min(w, h) * 0.32)
        cut = Image.new("L", base.size, 255); ImageDraw.Draw(cut).polygon([(w - cnr, 0), (w, 0), (w, cnr)], fill=0)
        base.putalpha(ImageChops.multiply(base.getchannel("A"), cut))
        flap = Image.new("RGBA", base.size, (0, 0, 0, 0)); fd = ImageDraw.Draw(flap)
        fd.polygon([(w - cnr, 0), (w, cnr), (w - cnr * 0.92, cnr * 0.92)], fill=(214, 212, 206, 255))
        fsh = Image.new("RGBA", base.size, (0, 0, 0, 0)); ImageDraw.Draw(fsh).polygon([(w - cnr, 0), (w, cnr), (w - cnr * 0.8, cnr * 1.05)], fill=(0, 0, 0, 90))
        base.alpha_composite(fsh.filter(ImageFilter.GaussianBlur(2))); base.alpha_composite(flap)
    return base.rotate(rot, Image.BICUBIC, expand=True)


def camo2(cols, seed=3, stretch=1.8, scale=1.0):
    """Layered organic camo: each colour is its own blob layer, stretched sideways like printed woodland."""
    a = np.zeros((H, W, 3), np.float32) + np.array(cols[0], np.float32)
    for i, c in enumerate(cols[1:]):
        rng_seed = seed + i * 11
        n = fbm((H, int(W / stretch)), rng_seed, cells=(int(u(80) * scale), int(u(30) * scale), int(u(10) * scale)), w=(0.6, 0.28, 0.12))
        n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        thr = [0.55, 0.57, 0.60][min(i, 2)]
        m = Image.fromarray(((n > thr) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))
        mm = np.asarray(m, np.float32)[..., None] / 255
        a = a * (1 - mm) + np.array(c, np.float32) * mm
    return Image.fromarray(a.astype(np.uint8))


def digital(cols, seed=8, px=None):
    """Digital (pixel) camo."""
    px = px or u(14)
    h, w = H // px + 1, W // px + 1
    a = np.zeros((h, w, 3), np.float32) + np.array(cols[0], np.float32)
    for i, c in enumerate(cols[1:]):
        n = fbm((h * 4, w * 4), seed + i * 5, cells=(14, 6, 2), w=(0.55, 0.3, 0.15))[::4, ::4]
        a[n > [0.55, 0.57, 0.60][min(i, 2)]] = c
    im = Image.fromarray(a.astype(np.uint8)).resize((w * px, h * px), Image.NEAREST).crop((0, 0, W, H))
    return im


def bands(base, dark=True):
    """Two soft printed bands behind the header and slogan so they read on any pattern."""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.rectangle((0, u(50), W, u(140)), fill=170); d.rectangle((0, u(510), W, u(572)), fill=170)
    m = m.filter(ImageFilter.GaussianBlur(u(10)))
    return Image.composite(Image.new("RGB", (W, H), (14, 16, 14) if dark else (236, 232, 220)), base, m)


def diamond2(tint=(0, 2, 8)):
    """Aluminium tread plate: brick-offset rows of lugs alternating 45/-45, brushed grain, smooth top and bottom
    strips for the header and slogan."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    p = u(58)
    row = np.floor(yy / p)
    xo = xx + (row % 2) * p / 2
    gx = np.floor(xo / p)
    lx, ly = (xo % p) / p - 0.5, (yy % p) / p - 0.5
    flip = np.where((gx + row) % 2 == 0, 1.0, -1.0)
    ang = np.radians(45) * flip
    rx = lx * np.cos(ang) + ly * np.sin(ang); ry = -lx * np.sin(ang) + ly * np.cos(ang)
    lens = ((rx / 0.38) ** 2 + (ry / 0.13) ** 2) < 1
    cy = (row + 0.5) * p
    zone = (cy > u(150) + p * 0.5) & (cy < u(500) - p * 0.5)
    lm = Image.fromarray((lens * zone * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    rng = np.random.default_rng(4)
    br = np.asarray(Image.fromarray((rng.random((H, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    br2 = np.asarray(Image.fromarray((rng.random((H // 3, W // 40)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    base = np.full((H, W, 3), 176, np.float32) + (br[..., None] - 0.5) * 20 + (br2[..., None] - 0.5) * 16 + np.array(tint)
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8))
    img = apply_shade(img, emboss(lm, 8, 1.4, light=(-0.6, -0.7, 0.55)), 245, 110, mask=lm)
    # seam lines where the smooth strips meet the tread
    d = ImageDraw.Draw(img)
    for y in (u(150), u(500)):
        d.line((0, y, W, y), fill=(120, 122, 128), width=2); d.line((0, y + 2, W, y + 2), fill=(222, 224, 228), width=1)
    return sheen(img, 0.16)


def on_texture(text, base, ink, head_ink=None, rim_col=None, dark_band=True):
    return textured(text, bands(base, dark_band), ink, head_ink=head_ink, rim_col=rim_col)


# --- designs ---------------------------------------------------------------------------------------------------
def camo_wood(text):
    return on_texture(text, camo2([(92, 98, 60), (128, 108, 72), (48, 66, 40), (24, 24, 20)], seed=3), (236, 226, 190))


def camo_urban(text):
    return on_texture(text, digital([(136, 140, 140), (92, 96, 100), (190, 192, 190), (46, 48, 52)], seed=8), (20, 20, 24),
                      head_ink=(236, 236, 236))


def camo_desert(text):
    return on_texture(text, camo2([(198, 172, 126), (164, 128, 88), (216, 198, 158), (118, 90, 60)], seed=12, stretch=2.2),
                      (58, 42, 26), head_ink=(58, 42, 26), dark_band=False)


def diamond(text):
    return textured(text, diamond2(), (18, 18, 22))


DESIGNS = {"camowood": camo_wood, "camourban": camo_urban, "camodesert": camo_desert, "diamond": diamond}

# --- finishes, frames, stickers ----------------------------------------------------------------------------------
NEON = {"pink": (255, 50, 160), "cyan": (40, 220, 255), "red": (255, 50, 50), "lime": (150, 255, 60), "purple": (170, 90, 255)}
TWO = {"pinkpurple": ((255, 80, 170), (130, 70, 240)), "goldorange": ((255, 214, 60), (255, 100, 20)),
       "cyanblue": ((60, 230, 255), (40, 90, 240)), "redorange": ((240, 40, 60), (255, 140, 20)),
       "limeteal": ((170, 255, 80), (30, 200, 200)), "blackred": ((40, 40, 50), (200, 20, 40)),
       "whitesilver": ((255, 255, 255), (150, 170, 200)), "sunset": ((255, 220, 80), (255, 60, 150))}
GLOW = {"green": (150, 255, 120), "aqua": (80, 255, 215), "blue": (90, 200, 255), "orange": (255, 170, 60),
        "pink": (255, 110, 200), "violet": (175, 135, 255)}
NO_FINISH = {"jumper", "impound"}          # knitted letters / the impound tag: finishes don't apply
NO_NEON = {"ukrear", "ukfront", "ukbike", "trade"}   # 4D letters: their shadow is in the plate, it shows through the tubes
FRAME_KINDS = {"chrome": ("chrome", False), "black": ("black", False), "gold": ("gold", False), "pink": ("pink", False),
               "dealerchrome": ("chrome", True), "dealergold": ("gold", True)}
BOLTED = {"classic", "navy", "dontpanic", "burgundy", "racinggreen", "blackout", "pink", "steel", "carbon", "storm", "aurora",
          "oilslick", "gold", "blackgold", "enforcement", "city", "racing", "camowood", "camourban", "camodesert", "diamond"}
# plates whose slogan sits in the plate's own small print: keep it there, the frame gets DONTPANICGANGERS instead
KEEP_SLOGAN = {"ukrear", "ukfront", "ukbike", "trade", "usbike", "jumper", "temptag", "impound", "kosmodo", "racing", "enforcement"}
SIDE = {"dontpanic": "R", "racing": "R", "kosmodo": "R", "sunset": "R", "ukrear": "TR", "ukfront": "TR", "trade": "TR"}
WIDE = {"bikelife", "nobrakes", "wheelie"}


# plates narrower than the canvas (bike plates): their own spots, plate units (compact, wide)
SLOTS = {"ukbike": ((266, 104), (644, 40)), "usbike": ((178, 528), (300, 528))}


def slot(style, wide):
    if style in SLOTS:
        x, y = SLOTS[style][1 if wide else 0]
        return (50 + x, 50 + y)
    s = SIDE.get(style, "L")
    if s == "TR":
        return (50 + 1080, 50 + 118)
    x = (96 if not wide else 290) if s == "L" else (1104 if not wide else 910)
    return (50 + x, 50 + (536 if not wide else 549))


def sticker_art(key):
    return {"logo": lambda: (logo_art(), 96), "flame": lambda: (flame_art2(), 96), "skull": lambda: (emoji_art("💀", (18, 18, 20)), 96),
            "flag": lambda: (flag_art(), 100), "cheq": lambda: (checker_art(), 96),
            "bikelife": lambda: (text_sticker("BIKE LIFE", (236, 40, 120), (255, 255, 255)), 148),
            "nobrakes": lambda: (text_sticker("NO BRAKES", (16, 16, 18), (255, 214, 40)), 148),
            "wheelie": lambda: (text_sticker("WHEELIE ZONE", (255, 214, 40), (16, 16, 18)), 148)}[key]()


def stick2(img, art, x, y, size, rot=-6, peel=False, worn=0.0):
    v = vinyl2(art, u(size), rot, peel, worn)
    sh = Image.new("RGBA", v.size, (0, 0, 0, 0)); sh.putalpha(v.getchannel("A").point(lambda q: q * 110 // 255))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(u(2))), (u(x) - v.width // 2 + u(2), u(y) - v.height // 2 + u(4)))
    img.alpha_composite(v, (u(x) - v.width // 2, u(y) - v.height // 2))
    return img


def redraw(img, main, fn):
    """Redraw the name on a finished plate with fn(rgb, main)."""
    pad = u(50); box = (pad, pad, pad + W, pad + H)
    crop = img.crop(box); al = crop.getchannel("A")
    rgb = fn(crop.convert("RGB"), main).convert("RGBA"); rgb.putalpha(al)
    img = img.copy(); img.paste(rgb, box)
    return img


def keep_shade(orig_img, new_img, main):
    pad = u(50); box = (pad, pad, pad + W, pad + H)
    o = np.asarray(orig_img.crop(box).convert("L"), np.float32)[..., None]
    m = np.asarray(main, np.float32)[..., None] / 255
    mean = (o * m).sum() / max(1, m.sum()); sh = np.clip(o / max(1, mean), 0.55, 1.35)
    n = np.asarray(new_img.crop(box), np.float32)
    n[..., :3] = n[..., :3] * (1 - m) + np.clip(n[..., :3] * sh, 0, 255) * m
    out = new_img.copy(); out.paste(Image.fromarray(n.astype(np.uint8), "RGBA"), box); return out


def gpaint(col):
    def f(b, mm):
        ring = ImageChops.subtract(mm.filter(ImageFilter.MaxFilter(11)), mm)
        sel = np.asarray(ring) > 128
        if sel.any() and np.asarray(b.convert("L"), np.float32)[sel].mean() > 120:
            b = paint(b, ring, (28, 30, 34))
        return paint(b, mm, col)
    return f


def apply(img, spec, main, raised):
    """Finish, sticker, frame on a finished plate (padded RGBA canvas from real.finish & co)."""
    style = spec["style"]
    fin = spec.get("finish") or ""
    if main is not None and main.getbbox() and style not in NO_FINISH and fin:
        kind, _, what = fin.partition("-")
        if kind == "chrome":
            img = redraw(img, main, chrome)
        elif kind == "neon" and what in NEON and style not in NO_NEON:
            a = np.asarray(img, np.float32); vis = a[..., 3] > 200                       # the plate itself, not the margin
            img = redraw(img, main, neon_tubes(NEON[what], a[..., :3][vis].mean() < 110))
        elif kind == "two" and what in TWO:
            img = redraw(img, main, twotone(*TWO[what]))
        elif kind == "glow" and what in GLOW:
            col = GLOW[what]
            painted = redraw(img, main, gpaint(col))
            img = glow_dark(painted, main, raised, col) if spec.get("lights", "off") == "off" else glow_day(keep_shade(img, painted, main), main, col)
    st = spec.get("sticker")
    if st and style != "impound":
        art, size = sticker_art(st)
        x, y = slot(style, st in WIDE)
        worn = {"clean": 0.0, "used": 0.55, "beat": 1.0}.get(spec.get("condition", "clean"), 0.0)
        if style == "ukbike":
            size = 78 if st not in WIDE else 120
        img = stick2(img, art, x, y, size, rot=-5 if x < 650 else 4, peel=st in WIDE, worn=worn)
    fr = spec.get("frame")
    if fr in FRAME_KINDS and style != "impound":
        kind, strip = FRAME_KINDS[fr]
        keep = style in KEEP_SLOGAN or style.startswith("role:")
        text = "DONTPANICGANGERS" if keep else (spec.get("slogan") or "EARN YOUR SPOT")
        bare = img
        img = frame(bare, kind, text, strip)
        if style in BOLTED:
            a = bare.getchannel("A").point(lambda v: 255 if v > 200 else 0); bx = a.getbbox()
            ox, oy = u(60) + u(30) - bx[0], u(60) + u(32) - bx[1]
            screw_caps(img, [(u(50) + u(x) + ox, u(50) + u(y) + oy) for x, y in ((175, 64), (1025, 64), (175, 536), (1025, 536))], u(22))
    return img
