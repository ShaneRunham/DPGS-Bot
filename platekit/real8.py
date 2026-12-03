"""Batch 5 (2026-12-02): new typefaces. Members: Euro, Motor Pool, 70s, Street. Staff: Holo, Cyber, Chrome Script."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from real import W, H, u, text_mask, rim_mask, paint, grain, sheen, HERE, FD
from real2 import vgrad, tint, header, stamp, OSW
from real4 import metal_on, metal_field

def ff(name, size, axes=None):
    f = ImageFont.truetype(str(FD / name), u(size))
    if axes:
        try: f.set_variation_by_axes(axes)
        except Exception: pass
    return f

SAIRA = lambda wd=75, wt=700: ff("Saira[wdth,wght].ttf", 400, [wt, wd])
BEBAS = lambda: ff("BebasNeue-Regular.ttf", 400)
STENCIL = lambda: ff("BlackOpsOne-Regular.ttf", 400)
RUSSO = lambda: ff("RussoOne-Regular.ttf", 400)
ORBIT = lambda wt=800: ff("Orbitron[wght].ttf", 400, [wt])


def hdr(txt, f, box=(330, 64, 870, 122), stretch=1.3, track=8):
    return text_mask(txt, f, box, max_stretch=stretch, track=track)


# --- members ---------------------------------------------------------------------------------------------
def euro(text):
    """White reflective plate, blue band on the left with a ring of stars and DPGS, narrow DIN-style letters."""
    base = Image.new("RGB", (W, H), (246, 246, 242))
    d = ImageDraw.Draw(base); bw = u(150)
    d.rectangle((0, 0, bw, H), fill=(18, 54, 150))
    cx, cy, R = bw / 2, u(200), u(52)
    for i in range(12):
        a = i / 12 * math.tau - math.pi / 2; x, y = cx + R * math.cos(a), cy + R * math.sin(a); r = u(9)
        pts = [(x + r * math.cos(math.pi / 2 + k * math.pi * 0.8) , y - r * math.sin(math.pi / 2 + k * math.pi * 0.8)) for k in range(5)]
        d.polygon(pts, fill=(250, 204, 30))
    lab = text_mask("DPGS", ff("Saira[wdth,wght].ttf", 120, [800, 100]), (16, 330, 134, 400), max_stretch=1.0)
    base = paint(base, lab, (255, 255, 255))
    return stamp(base, text, (16, 16, 18), foot=None, main_box=(200, 150, 1130, 470), main_font=SAIRA(70, 640), track=24,
                 stickers=None, wear=0.06, gloss=0.1)


def motor_pool(text):
    """Olive drab, stencil letters, stencilled unit markings."""
    base = Image.new("RGB", (W, H), (78, 86, 52))
    rng = np.random.default_rng(3)
    n = np.asarray(Image.fromarray((rng.random((H // 30, W // 30)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    a = np.asarray(base, np.float32) * (0.9 + 0.16 * n)[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hd = hdr("DPGS MOTOR POOL", ff("BlackOpsOne-Regular.ttf", 120), (330, 66, 870, 120))
    base = paint(base, hd, (236, 226, 180))
    ft = hdr("UNIT 69 · EARN YOUR SPOT", ff("BlackOpsOne-Regular.ttf", 100), (360, 534, 840, 572), stretch=1.5, track=6)
    base = paint(base, ft, (236, 226, 180))
    def chip(img):
        n2 = np.asarray(Image.fromarray((rng.random((H // 3, W // 3)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        m = (n2 > 0.86).astype(np.float32)[..., None] * 0.6
        a = np.asarray(img, np.float32); a = a * (1 - m) + np.array([60, 64, 40]) * m
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return stamp(base, text, (236, 226, 180), foot=None, main_font=STENCIL(), track=20, rim_col=(52, 58, 34),
                 stickers=(((236, 226, 180), (52, 58, 34)), ((190, 40, 30), (255, 255, 255))), wear=0.25, gloss=0.03, extra_after=chip)


def seventies(text):
    """Cream plate with a 70s stripe band (orange, rust, mustard), tall Bebas letters in brown."""
    base = Image.new("RGB", (W, H), (244, 232, 204))
    d = ImageDraw.Draw(base)
    for i, c in enumerate(((236, 160, 40), (220, 104, 36), (168, 60, 34), (90, 50, 30))):
        y0 = u(150) + i * u(14); d.rectangle((0, y0, W, y0 + u(10)), fill=c)
        y1 = u(508) + i * u(14); d.rectangle((0, y1, W, y1 + u(10)), fill=c)
    hd = hdr("Dont Panic", ff("Yellowtail-Regular.ttf", 160), (390, 36, 810, 140), stretch=1.2, track=0)
    base = paint(base, hd, (168, 60, 34))
    return stamp(base, text, (80, 44, 26), foot=None, main_box=(170, 212, 1030, 496), main_font=BEBAS(), track=30,
                 stickers=(((236, 160, 40), (60, 30, 10)), ((90, 50, 30), (255, 240, 210))), wear=0.14, gloss=0.06)


def street(text):
    """Asphalt grey with chunky Russo letters in hi-vis yellow and a hazard-stripe foot."""
    base = Image.new("RGB", (W, H), (52, 54, 58))
    rng = np.random.default_rng(8)
    a = np.asarray(base, np.float32) + (rng.normal(0, 7, (H, W, 1)))
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hz = Image.new("L", (W, H), 0); hd_ = ImageDraw.Draw(hz)
    for x in range(-H, W + H, u(60)):
        hd_.polygon([(x, H), (x + u(30), H), (x + u(30) + u(80), H - u(80)), (x + u(80), H - u(80))], fill=255)
    band = Image.new("L", (W, H), 0); ImageDraw.Draw(band).rectangle((0, H - u(78), W, H), fill=255)
    base = Image.composite(Image.new("RGB", (W, H), (18, 18, 20)), base, band)
    base = tint(base, ImageChops.multiply(hz, band), (250, 206, 20))
    hd = hdr("DONTPANICGANGERS", ff("RussoOne-Regular.ttf", 120), (330, 64, 870, 120), track=6)
    base = paint(base, hd, (250, 206, 20))
    return stamp(base, text, (250, 206, 20), foot=None, main_box=(150, 170, 1050, 480), main_font=RUSSO(), track=22, rim_col=(250, 206, 20),
                 stickers=(((250, 206, 20), (20, 20, 20)), ((240, 240, 240), (20, 20, 20))), wear=0.12, gloss=0.05)


# --- staff ------------------------------------------------------------------------------------------------
def holo(text):
    """Oil-slick chrome: dark gunmetal with an iridescent purple / teal / gold shift where the light falls,
    brushed grain, chrome letters."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rng = np.random.default_rng(4)
    grain_ = np.asarray(Image.fromarray(((rng.normal(0, 1, (H, W // 50)) * 20) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) - 128
    metal = 34 + 26 * (1 - yy / H) + grain_ * 0.35
    rgb = np.dstack([metal, metal, metal * 1.06])
    diag = xx * 0.6 + yy
    light = np.exp(-((diag - W * 0.45) / (W * 0.22)) ** 2) * 0.9 + np.exp(-((diag - W * 1.05) / (W * 0.15)) ** 2) * 0.45
    # thin-film colours: a slow cycle through deep purple, teal, gold, back to purple
    t = (diag / (W * 0.7) + 0.1 * np.sin(xx / u(110)) + 0.06 * np.sin(yy / u(45))) % 1.0
    stops = np.array([(92, 40, 160), (24, 120, 150), (40, 150, 110), (190, 150, 60), (150, 50, 110), (92, 40, 160)], np.float32)
    pos = t * (len(stops) - 1); i = pos.astype(int); f = (pos - i)[..., None]
    film = stops[i] * (1 - f) + stops[np.minimum(i + 1, len(stops) - 1)] * f
    k = (0.04 + 0.96 * light ** 1.6)[..., None]
    rgb = rgb * (1 - k * 0.65) + film * (0.45 + 0.55 * light[..., None]) * (k * 0.65)
    rgb += (np.exp(-((diag - W * 0.45) / (W * 0.03)) ** 2) * 45)[..., None]        # crisp highlight line
    base = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    top = hdr("DPGS STAFF", ff("RussoOne-Regular.ttf", 120), (420, 62, 780, 122), track=12)
    from real import slogan, font
    sl = text_mask(slogan(), font(OSW, 100, 600), (400, 532, 800, 574), max_stretch=1.5, track=10)
    hd = ImageChops.lighter(top, sl)
    from real import name_mask
    nm = name_mask(text, (140, 178, 1060, 486))
    base = tint(base, ImageChops.lighter(nm, sl).filter(ImageFilter.GaussianBlur(u(10))).point(lambda v: min(255, v * 2)), (0, 0, 0), 0.55)
    for m in (top, sl, nm):   # each its own reflection: sharing one with the header left the slogan dark (2026-12-03)
        base = metal_on(base, m, "silver")
    base = tint(base, sl, (255, 255, 255), 0.35)   # small text: polished brighter so it reads on the wall
    base = Image.composite(metal_field("silver"), base, rim_mask(14, 7, 24))
    return stamp(base, text, None, foot=None, raised_extra=hd,
                 stickers=(((24, 24, 28), (210, 210, 220)), ((92, 40, 160), (255, 255, 255))), wear=0.03, gloss=0.05)


def font_oswald():
    from real import font
    return font(OSW, 400, 600)


def cyber(text):
    """Deep navy with a perspective grid, glowing cyan Orbitron letters."""
    base = vgrad([(0, (8, 10, 30)), (1, (18, 8, 44))])
    g = Image.new("L", (W, H), 0); d = ImageDraw.Draw(g); hz = u(330)
    for i in range(-14, 15):
        d.line((W / 2 + i * u(30), hz, W / 2 + i * u(140), H), fill=150, width=1)
    y = hz; k = u(6)
    while y < H:
        d.line((0, y, W, y), fill=150, width=1); y += k; k *= 1.28
    g = ImageChops.multiply(g, Image.linear_gradient("L").resize((W, H)))
    base = tint(base, g.filter(ImageFilter.GaussianBlur(0.6)), (255, 60, 200), 0.6)
    hd = hdr("DPGS // STAFF", ff("Orbitron[wght].ttf", 120, [700]), (360, 64, 840, 118), track=10)
    nm = text_mask(text, ORBIT(), (150, 176, 1050, 470), max_stretch=0.9, track=20)
    for m, c in ((hd, (255, 80, 210)), (nm, (40, 230, 255))):
        base = tint(base, m.filter(ImageFilter.GaussianBlur(u(16))).point(lambda v: min(255, v * 2)), tuple(int(x * 0.6) for x in c))
        base = tint(base, m.filter(ImageFilter.GaussianBlur(u(5))).point(lambda v: min(255, v * 2)), c)
    base = paint(base, hd, (255, 220, 246))
    return stamp(base, text, (220, 252, 255), foot=None, main_box=(150, 176, 1050, 470), main_font=ORBIT(), track=20, rim_col=(40, 230, 255),
                 stickers=(((40, 230, 255), (8, 10, 30)), ((255, 80, 210), (255, 255, 255))), wear=0.02, gloss=0.05)


def chrome_script(text):
    """Gloss black, the name in chrome script like a custom badge, pinstripe swoosh under it."""
    base = vgrad([(0, (28, 28, 32)), (1, (6, 6, 8))])
    sc = ff("KaushanScript-Regular.ttf", 400)
    nm = text_mask(text.title() if text.isupper() else text, sc, (150, 150, 1050, 480), max_stretch=1.1, track=0)
    sw = Image.new("L", (W, H), 0); d = ImageDraw.Draw(sw)
    d.line([(u(170) + i * u(9), u(510) - math.sin(i / 100 * math.pi) * u(22)) for i in range(101)], fill=255, width=u(5))
    base = metal_on(base, sw, "gold")
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(10))).point(lambda v: min(255, v * 2)), (0, 0, 0), 0.7)
    base = metal_on(base, nm, "silver")
    hd = hdr("DPGS STAFF", ff("BebasNeue-Regular.ttf", 120), (440, 62, 760, 126), track=16)
    base = metal_on(base, hd, "gold")
    base = Image.composite(metal_field("gold"), base, rim_mask(14, 7, 24))
    return stamp(base, " ", None, foot=None, raised_extra=ImageChops.lighter(nm, hd),
                 stickers=(((200, 160, 70), (20, 16, 8)), ((24, 22, 20), (230, 190, 90))), wear=0.03, gloss=0.07)


MEMBERS = {"euro": euro, "motor-pool": motor_pool, "seventies": seventies, "street": street}
STAFF = {"holo": holo, "cyber": cyber, "chrome-script": chrome_script}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    allp = {**MEMBERS, **STAFF}; only = sys.argv[2:] or list(allp)
    out = HERE / "real8"; out.mkdir(exist_ok=True)
    for n in only:
        allp[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in allp if (out / f"{n}.png").exists()]
    w = max(i.width for i in ims); h = max(i.height for i in ims); rows = math.ceil(len(ims) / 2)
    s = Image.new("RGB", (w * 2, h * rows), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, ((i % 2) * w, (i // 2) * h), im)
    s.resize((w * 2 // 3, h * rows // 3), Image.LANCZOS).save(out / "sheet.png"); print("ok", len(ims))
