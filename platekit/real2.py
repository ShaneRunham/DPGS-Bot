"""Eight more US-style plates (preview, 2026-12-02), built on real.py's stamped-metal renderer."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from real import (W, H, u, font, text_mask, emboss, apply_shade, rim_mask, sticker, finish, paint, sheen, grain,
                  HERE, STYLES as OLD)

BOLTS = ((175, 64), (1025, 64), (175, 536), (1025, 536))
OSW = "Oswald[wght].ttf"


def vgrad(stops):
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / max(p1 - p0, 1e-6), 0, 1)[..., None]
        sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    return Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8))


def tint(base, mask, colour, alpha=1.0):
    return Image.composite(Image.new("RGB", (W, H), colour), base, mask.point(lambda v: int(v * alpha)))


def header(text, f=OSW, size=120, weight=600, box=(300, 62, 900, 128), stretch=1.3, track=6):
    return text_mask(text, font(f, size, weight), box, max_stretch=stretch, track=track)


def stamp(base, text, ink, foot="EARN YOUR SPOT", foot_col=None, raised_extra=None, stickers=(((40, 120, 220), (255, 255, 255)),
          ((238, 60, 110), (255, 255, 255))), wear=0.15, gloss=0.08, rim_col=None, main_box=(140, 178, 1060, 486),
          foot_raised=False, extra_after=None, bolts=BOLTS, main_font=None, track=34):
    """Shared finishing: main characters, rim, footer, lighting, stickers, holes and bolts."""
    from real import slogan, OPTS
    if foot == "EARN YOUR SPOT":
        foot = slogan()
    rim = rim_mask(14, 7, 24)
    from real import name_mask
    main = text_mask(text, main_font, main_box, max_stretch=0.9, track=track) if main_font else name_mask(text, main_box)
    footm = text_mask(foot, font(OSW, 100, 500), (390, 524, 810, 562), max_stretch=1.5, track=8) if foot else None
    raised = ImageChops.lighter(main, rim)
    if footm is not None:
        if foot_raised:
            raised = ImageChops.lighter(raised, footm)
        base = paint(base, footm, foot_col or ink)
    if raised_extra is not None:
        raised = ImageChops.lighter(raised, raised_extra)
    if rim_col:
        base = paint(base, rim, rim_col)
    from real import ink_name, metal_ink
    if ink is not None:
        base = ink_name(base, main, ink)
    else:  # the caller already made metal letters (Carbon, Oil Slick, Black & Gold): a colour tints the metal
        base = metal_ink(base, main)
    base = apply_shade(base, emboss(raised, 10, 2.2), 120, 155, mask=raised)
    if extra_after:
        base = extra_after(base)
    base = sheen(base, gloss).convert("RGBA")
    if stickers:
        (b1, f1, *k1), (b2, f2, *k2) = stickers
        sticker(base, 34, 36, 84, 66, b1, f1, OPTS["month"], "DPGS", border=(k1 or [(255, 255, 255)])[0])
        sticker(base, 1082, 36, 84, 66, b2, f2, OPTS["year"], "0069", border=(k2 or [(255, 255, 255)])[0])
    return finish(base, "us", bolts=bolts, wear=wear, letters=main)


# --- 1 Desert: sand sky, mesas and saguaros ---------------------------------------------------------
def _saguaro(d, x, ground, h, k=1):
    w = u(28) * k; r = w // 2
    d.rounded_rectangle((x - r, ground - h, x + r, ground + 10), r, fill=255)
    for side, ay, reach, up in ((-1, 0.42, 2.0, 0.30), (1, 0.58, 1.7, 0.24)):
        y0 = ground - h * ay; ax = x + side * w * reach; aw = int(w * 0.8); ar = aw // 2
        d.rounded_rectangle((min(x, ax) - ar, y0 - ar, max(x, ax) + ar, y0 + ar), ar, fill=255)   # elbow out
        d.rounded_rectangle((ax - ar, y0 - h * up, ax + ar, y0 + ar), ar, fill=255)               # arm up


def desert(text):
    base = vgrad([(0, (255, 244, 226)), (0.5, (250, 222, 180)), (1, (232, 176, 118))])
    sun = Image.new("L", (W, H), 0); ImageDraw.Draw(sun).ellipse((u(930), u(140), u(1090), u(300)), fill=255)
    base = tint(base, sun.filter(ImageFilter.GaussianBlur(u(2))), (255, 200, 120), 0.55)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    # mesas: flat tops, steep sides
    for x0, x1, top in ((-20, 330, 420), (260, 560, 470), (720, 1010, 440), (930, 1240, 400)):
        d.polygon([(u(x0), H), (u(x0 + 40), u(top)), (u(x1 - 40), u(top)), (u(x1), H)], fill=255)
    base = tint(base, m.filter(ImageFilter.GaussianBlur(1)), (196, 104, 64), 0.7)
    c = Image.new("L", (W, H), 0); cd = ImageDraw.Draw(c)
    _saguaro(cd, u(70), H, u(300)); _saguaro(cd, u(1132), H, u(250))
    base = tint(base, c, (96, 70, 48), 0.75)
    hd = header("DONTPANICGANGERS")
    base = paint(base, hd, (130, 40, 30))
    return stamp(base, text, (120, 34, 28), foot_col=(255, 246, 230),
                 stickers=(((240, 150, 40), (40, 20, 10)), ((60, 140, 120), (255, 255, 255))), wear=0.2, gloss=0.07)


# --- 2 Mountain: green peaks with snow over white film -------------------------------------------------
def mountain(text):
    base = vgrad([(0, (214, 232, 246)), (0.3, (244, 246, 246)), (1, (246, 246, 242))])
    r = random.Random(8)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); snow = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(snow)
    peaks = [(-40, 200), (110, 112), (240, 170), (360, 92), (520, 182), (640, 118), (780, 176), (900, 86), (1040, 168), (1160, 108), (1260, 200)]
    pts = [(u(x), u(y)) for x, y in peaks]
    d.polygon(pts + [(W, u(215)), (0, u(215))], fill=255)
    for (x0, y0), (x1, y1), (x2, y2) in zip(pts, pts[1:], pts[2:]):
        if y1 < y0 and y1 < y2:  # a peak: snow cap down to ~35% of the drop
            f = 0.42
            sd.polygon([(x1, y1), (x1 + (x0 - x1) * f, y1 + (y0 - y1) * f), (x1 + (x0 - x1) * f * 0.55, y1 + (y0 - y1) * f * 0.8),
                        (x1, y1 + (y0 - y1) * f * 0.95), (x1 + (x2 - x1) * f * 0.6, y1 + (y2 - y1) * f * 0.75),
                        (x1 + (x2 - x1) * f, y1 + (y2 - y1) * f)], fill=255)
    fade = Image.linear_gradient("L").resize((W, H)).point(lambda v: 255 if v < 62 else max(0, 255 - (v - 62) * 7))
    back = m.transform(m.size, Image.AFFINE, (1, 0, u(70), 0, 1, -u(16)))
    base = tint(base, ImageChops.multiply(back, fade), (120, 170, 150), 0.6)
    base = tint(base, ImageChops.multiply(m, fade), (30, 96, 68), 0.95)
    base = tint(base, ImageChops.multiply(snow, fade), (250, 252, 255), 1.0)
    hd = header("Bike Life", f="KaushanScript-Regular.ttf", size=130, weight=None, box=(440, 22, 760, 104), stretch=1.2, track=0)
    glow = hd.filter(ImageFilter.GaussianBlur(u(4))).point(lambda v: min(255, v * 2))
    base = tint(base, glow, (255, 255, 255)); base = paint(base, hd, (24, 78, 52))
    return stamp(base, text, (22, 80, 50), main_box=(140, 222, 1060, 500),
                 stickers=(((40, 120, 220), (255, 255, 255)), ((250, 200, 40), (30, 30, 30))), wear=0.12, gloss=0.1)


# --- 3 City Night: lit skyline band across the top ----------------------------------------------------
def city(text):
    base = Image.new("RGB", (W, H), (245, 245, 242))
    band_h = u(168)
    band = vgrad([(0, (12, 18, 48)), (0.22, (40, 34, 96)), (1, (40, 34, 96))]).crop((0, 0, W, H))
    bm = Image.new("L", (W, H), 0); ImageDraw.Draw(bm).rectangle((0, 0, W, band_h), fill=255)
    base = Image.composite(band, base, bm)
    r = random.Random(3); sk = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sk); win = Image.new("L", (W, H), 0); wd = ImageDraw.Draw(win)
    x = 0
    while x < W:
        w = r.randint(u(30), u(80)); h = r.randint(u(40), u(120)); top = band_h - h
        d.rectangle((x, top, x + w, band_h), fill=255)
        if r.random() < 0.3:
            d.rectangle((x + w / 2 - 2, top - u(22), x + w / 2 + 2, top), fill=255)
        for wy in range(top + u(8), band_h - u(6), u(10)):
            for wx in range(x + u(6), x + w - u(6), u(9)):
                if r.random() < 0.28:
                    wd.rectangle((wx, wy, wx + u(4), wy + u(5)), fill=255)
        x += w + r.randint(0, u(4))
    base = tint(base, sk, (8, 10, 26), 1.0)
    base = tint(base, win.filter(ImageFilter.GaussianBlur(0.6)), (255, 214, 120), 0.9)
    d2 = ImageDraw.Draw(base); d2.rectangle((0, band_h, W, band_h + u(5)), fill=(238, 60, 110))
    d2.rectangle((0, u(522), W, H), fill=(24, 28, 72)); d2.rectangle((0, u(518), W, u(522)), fill=(238, 60, 110))
    hd = header("DONTPANICGANGERS", box=(330, 28, 870, 84), track=8)
    base = paint(base, hd, (255, 255, 255))
    return stamp(base, text, (24, 28, 72), main_box=(140, 196, 1060, 494), foot_col=(255, 255, 255),
                 stickers=(((250, 200, 40), (30, 30, 30)), ((238, 60, 110), (255, 255, 255))), wear=0.1, gloss=0.1)


# --- 4 Vintage: painted orange plate, chipped paint, one corner sticker --------------------------------
def vintage(text):
    base = Image.new("RGB", (W, H), (222, 116, 36))
    def chips(img):
        rng = np.random.default_rng(21)
        n = np.asarray(Image.fromarray((rng.random((H // 3, W // 3)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
                       .filter(ImageFilter.GaussianBlur(2)), np.float32)
        mask = (n > 205).astype(np.float32)[..., None] * 0.85
        a = np.asarray(img, np.float32); a = a * (1 - mask) + np.array([150, 150, 150]) * mask
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hd = header("DONTPANICGANGERS", box=(300, 62, 900, 128))
    base = paint(base, hd, (18, 18, 18))
    return stamp(base, text, (18, 18, 18), foot="19 · DPGS · 69", foot_col=(18, 18, 18), raised_extra=hd, foot_raised=True,
                 rim_col=(18, 18, 18), stickers=None, wear=0.32, gloss=0.04, extra_after=chips)


# --- 5 Racing Stripe: white with speed stripes and a checkered foot ------------------------------------
def racing(text):
    base = Image.new("RGB", (W, H), (246, 246, 244))
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); m2 = Image.new("L", (W, H), 0); d2 = ImageDraw.Draw(m2)
    for off, dd in ((0, d), (u(70), d2), (u(110), d)):
        dd.polygon([(-u(100) + off, H), (u(260) + off, 0), (u(300) + off + (u(24) if dd is d2 else 0), 0), (-u(60) + off + (u(24) if dd is d2 else 0), H)], fill=255)
    base = tint(base, m, (210, 20, 40), 0.9); base = tint(base, m2, (20, 20, 24), 0.9)
    ch = Image.new("L", (W, H), 0); cd = ImageDraw.Draw(ch); sq = u(16)
    for i in range(W // sq + 1):
        for j in range(2):
            if (i + j) % 2 == 0:
                cd.rectangle((i * sq, H - u(66) + j * sq, i * sq + sq, H - u(66) + j * sq + sq), fill=255)
    base = tint(base, ch, (20, 20, 24), 0.85)
    hd = header("DPGS Racing", f="KaushanScript-Regular.ttf", size=130, weight=None, box=(420, 34, 800, 122), stretch=1.2, track=0)
    base = paint(base, hd, (210, 20, 40))
    return stamp(base, text, (18, 18, 22), foot=None, main_box=(200, 180, 1080, 486),
                 stickers=(((250, 200, 40), (30, 30, 30)), ((210, 20, 40), (255, 255, 255))), wear=0.12, gloss=0.1)


# --- 6 Carbon: twill weave with white letters -------------------------------------------------------------
def carbon(text):
    yy, xx = np.mgrid[0:H, 0:W]; c = u(14)
    cell = ((xx // c) + (yy // c)) % 2
    tx = (np.sin((xx % c) / c * np.pi) * 0.5 + 0.5); ty = (np.sin((yy % c) / c * np.pi) * 0.5 + 0.5)
    v = np.where(cell == 0, 30 + 34 * tx, 30 + 34 * ty).astype(np.float32)
    v += (1 - yy / H) * 14
    base = Image.fromarray(np.dstack([v, v, v + 3]).clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base); d.rectangle((0, u(512), W, u(518)), fill=(220, 30, 50))
    hd = header("DONTPANICGANGERS", box=(330, 66, 870, 124), track=8)
    base = paint(base, hd, (220, 30, 50))
    return stamp(base, text, (244, 244, 246), foot_col=(244, 244, 246), rim_col=(170, 170, 176),
                 stickers=(((220, 30, 50), (255, 255, 255)), ((240, 240, 240), (20, 20, 20))), wear=0.1, gloss=0.12)


# --- 7 Staff (staff only): the role colour, gold header and badge --------------------------------------------------
def staff(text, colour=(139, 92, 246), label="DPGS STAFF"):
    c = np.array(colour, np.float32)
    base = vgrad([(0, tuple((c * 0.55).astype(int))), (0.55, tuple((c * 0.38).astype(int))), (1, tuple((c * 0.22).astype(int)))])
    # faint diagonal guilloche lines
    g = Image.new("L", (W, H), 0); gd = ImageDraw.Draw(g)
    for i in range(-H, W, u(18)):
        gd.line((i, H, i + H, 0), fill=255, width=1)
    base = tint(base, g, tuple(int(min(255, v * 0.9 + 40)) for v in colour), 0.12)
    hd = header(label, box=(380, 62, 820, 128), track=10)
    base = paint(base, hd, (246, 200, 70))
    return stamp(base, text, (250, 250, 252), foot_col=(246, 200, 70), raised_extra=hd, rim_col=(246, 200, 70),
                 stickers=(((246, 200, 70), (30, 20, 10)), ((250, 250, 252), (40, 20, 70))), wear=0.08, gloss=0.08)


# --- 8 Impound (staff give it): plain plate, dirty, red rubber stamp across it ------------------------------------------
def impound(text):
    base = Image.new("RGB", (W, H), (236, 234, 226))
    hd = header("DONTPANICGANGERS", box=(330, 66, 870, 124), track=8)
    base = paint(base, hd, (40, 40, 44))
    def stamp_ink(img):
        s = Image.new("L", (u(1300), u(340)), 0); d = ImageDraw.Draw(s)
        d.rounded_rectangle((u(30), u(30), u(1270), u(310)), u(24), outline=255, width=u(16))
        t = text_mask("IMPOUNDED", font(OSW, 300, 700), (0, 0, 1, 1))  # warm the font cache
        f = font(OSW, 210, 700)
        d.text((u(650), u(170)), "IMPOUNDED", font=f, fill=255, anchor="mm")
        rng = np.random.default_rng(5)
        n = np.asarray(Image.fromarray((rng.random((s.height // 2, s.width // 2)) * 255).astype(np.uint8)).resize(s.size, Image.BICUBIC), np.float32)
        a = np.asarray(s, np.float32) * np.clip((n - 40) / 120, 0, 1)
        s = Image.fromarray(a.astype(np.uint8)).rotate(-4, Image.BICUBIC, expand=True); s = s.resize((int(s.width * 0.52), int(s.height * 0.52)), Image.LANCZOS)
        m = Image.new("L", (W, H), 0); m.paste(s, ((W - s.width) // 2, u(388)))
        return tint(img, m, (196, 20, 28), 0.9)
    return stamp(base, text, (40, 40, 44), foot=None, main_box=(170, 150, 1030, 400), wear=0.45, gloss=0.04,
                 stickers=(((150, 150, 150), (255, 255, 255)), ((150, 150, 150), (255, 255, 255))), extra_after=stamp_ink)


NEW = {"desert": desert, "mountain": mountain, "city": city, "vintage": vintage, "racing": racing, "carbon": carbon,
       "staff": staff, "impound": impound}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    only = sys.argv[2:] or list(NEW)
    out = HERE / "real2"; out.mkdir(exist_ok=True)
    for n in only:
        NEW[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in NEW if (out / f"{n}.png").exists()]
    w, h = ims[0].size; rows = math.ceil(len(ims) / 2)
    s = Image.new("RGB", (w * 2, h * rows), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, ((i % 2) * w, (i // 2) * h), im)
    s.resize((w * 2 // 3, h * rows // 3), Image.LANCZOS).save(out / "sheet.png")
    print("ok", len(ims))
