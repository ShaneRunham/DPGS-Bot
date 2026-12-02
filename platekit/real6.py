"""Staff plates that stand out (2026-12-02): Inferno, Storm, Aurora, Neon."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from real import W, H, u, font, text_mask, rim_mask, paint, grain, HERE
from real2 import vgrad, tint, header, stamp, OSW
from real4 import metal_on, metal_field

MAIN = (140, 178, 1060, 486)


def name_mask(text, box=MAIN):
    from real import name_mask as nm_
    return nm_(text, box)


def glow(base, mask, colour, radius=10, strength=1.6):
    g = mask.filter(ImageFilter.GaussianBlur(u(radius))).point(lambda v: min(255, int(v * strength)))
    return tint(base, g, colour)


def noise(shape, cell, seed, blur=0):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((max(1, shape[0] // cell), max(1, shape[1] // cell))) * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
    if blur:
        n = n.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(n, np.float32) / 255


def fbm(seed, cells=(160, 80, 40, 20), weights=(0.5, 0.25, 0.15, 0.1)):
    return sum(w * noise((H, W), u(c), seed + i) for i, (c, w) in enumerate(zip(cells, weights)))


# --- 1 Inferno: hot-rod flames ---------------------------------------------------------------------------
def _tongue(d, x0, y0, length, rise, width, hook):
    """A hot-rod flame lick: starts wide at (x0, y0), sweeps right and up, tapers to a hooked point."""
    centre = []
    for i in range(61):
        t = i / 60
        cx = x0 + length * t
        cy = (y0 - rise * (t ** 1.25) + math.sin(t * math.pi * 2.3 + 0.4) * width * 0.38 * t
              - rise * 1.8 * max(0, t - 0.72) ** 2)   # S-wave along the lick, then a curl up at the tip
        centre.append((cx, cy))
    top, bot = [], []
    for i, (cx, cy) in enumerate(centre):
        t = i / 60
        nx, ny = (centre[min(i + 1, 60)][0] - centre[max(i - 1, 0)][0]), (centre[min(i + 1, 60)][1] - centre[max(i - 1, 0)][1])
        nl = math.hypot(nx, ny) or 1; px, py = -ny / nl, nx / nl
        w = width * (1 - t) ** 0.75 * (1 + 0.35 * math.sin(t * math.pi))
        top.append((cx + px * w * 0.5, cy + py * w * 0.5)); bot.append((cx - px * w * 0.5, cy - py * w * 0.5))
    d.polygon(top + bot[::-1], fill=255)


def inferno(text):
    base = vgrad([(0, (20, 18, 20)), (1, (6, 6, 8))])
    r = random.Random(7)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    t = np.clip((1 - y) / 0.62, 0, 1)   # colour by height: yellow-white root, orange, deep red tips
    stops = [(0.0, (255, 244, 190)), (0.22, (255, 204, 50)), (0.5, (252, 120, 22)), (0.8, (214, 36, 22)), (1.0, (150, 12, 22))]
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((t - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((t >= p0) & (t <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    fire = Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8))
    allm = Image.new("L", (W, H), 0)
    licks = []
    for k in range(9):  # back to front, so each lick overlaps the one behind with its own pinstripe
        m = Image.new("L", (W, H), 0)
        _tongue(ImageDraw.Draw(m), -u(260) + k * u(165) + r.randint(-u(25), u(25)), H + u(20),
                r.randint(u(420), u(580)), r.randint(u(230), u(340)), r.randint(u(150), u(210)), 1)
        licks.append(m.filter(ImageFilter.GaussianBlur(1)))
        allm = ImageChops.lighter(allm, licks[-1])
    base = glow(base, allm, (255, 70, 20), 16, 0.8)
    for m in licks:
        edge = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(7)), m)
        base = tint(base, edge, (110, 8, 14), 1.0)
        base = Image.composite(fire, base, m)
        inner = ImageChops.subtract(m, m.filter(ImageFilter.MinFilter(9)))   # a thin lighter highlight just inside
        base = tint(base, inner.filter(ImageFilter.GaussianBlur(2)), (255, 250, 220), 0.25)
    hd = header("DPGS STAFF", box=(420, 62, 780, 124), track=14)
    base = metal_on(base, hd, "silver")
    nm = name_mask(text)
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(8))).point(lambda v: min(255, v * 2)), (0, 0, 0), 0.65)
    base = metal_on(base, nm, "silver")
    base = Image.composite(metal_field("silver"), base, rim_mask(14, 7, 24))
    return stamp(base, text, None, foot=None, raised_extra=hd,
                 stickers=(((230, 40, 20), (255, 255, 255)), ((20, 20, 20), (255, 200, 60))), wear=0.04, gloss=0.07)


# --- 2 Storm: clouds and lightning ---------------------------------------------------------------------------
def _bolt(d, x, y, length, ang, width, r, depth=0):
    pts = [(x, y)]
    for _ in range(int(length / u(18))):
        ang += r.uniform(-0.6, 0.6) * 0.5
        x += math.cos(ang) * u(18); y += math.sin(ang) * u(18); pts.append((x, y))
        if depth < 2 and r.random() < 0.12:
            _bolt(d, x, y, length * 0.45, ang + r.choice((-1, 1)) * r.uniform(0.4, 0.9), max(1, width - 2), r, depth + 1)
    d.line(pts, fill=255, width=width, joint="curve")


def storm(text):
    clouds = fbm(31)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    v = np.clip((clouds - 0.25) * 1.8, 0, 1)
    sky = np.dstack([8 + 70 * v, 12 + 82 * v, 32 + 130 * v]) * (1 - 0.3 * y)[..., None]
    base = Image.fromarray(sky.clip(0, 255).astype(np.uint8))
    bm = Image.new("L", (W, H), 0); d = ImageDraw.Draw(bm); r = random.Random(5)
    _bolt(d, u(250), -10, u(620), math.radians(80), u(5), r)
    _bolt(d, u(980), -10, u(560), math.radians(100), u(4), r)
    flash = bm.filter(ImageFilter.GaussianBlur(u(60))).point(lambda v: min(255, v * 4))
    base = tint(base, flash, (120, 170, 255), 0.35)
    base = glow(base, bm, (110, 170, 255), 9, 2.2)
    base = tint(base, bm, (240, 248, 255))
    hd = header("DPGS STAFF", box=(420, 64, 780, 122), track=12)
    base = glow(base, hd, (80, 160, 255), 6, 1.6); base = paint(base, hd, (225, 240, 255))
    nm = name_mask(text)
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(10))).point(lambda v: min(255, v * 2)), (0, 0, 10), 0.6)
    return stamp(base, text, (245, 248, 255), foot_col=(150, 200, 255), rim_col=(170, 190, 220),
                 stickers=(((60, 130, 255), (255, 255, 255)), ((240, 246, 255), (20, 40, 90))), wear=0.04, gloss=0.06)


# --- 3 Aurora: northern lights over mountains --------------------------------------------------------------------
def aurora(text):
    base = vgrad([(0, (4, 10, 22)), (0.6, (8, 26, 40)), (1, (10, 34, 46))])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    acc = np.zeros((H, W, 3), np.float32)
    for k, (yc, amp, col, ph) in enumerate(((0.34, 0.08, (60, 255, 160), 0.0), (0.24, 0.06, (150, 90, 255), 1.7), (0.44, 0.05, (40, 220, 200), 3.1))):
        centre = H * (yc + amp * np.sin(xx / W * math.pi * 2.2 + ph) + 0.03 * np.sin(xx / W * math.pi * 7 + ph))
        dist = (yy - centre) / (H * 0.12)
        band = np.exp(-np.where(dist < 0, dist * dist * 0.5, dist * dist * 5))  # soft fade upward, sharper lower hem  # sharp lower edge, curtains rising
        rays = noise((1, W), u(14), 50 + k)[0][None, :] * 0.6 + noise((1, W), u(50), 60 + k)[0][None, :] * 0.4
        streak = 0.35 + 0.65 * rays
        fold = 0.6 + 0.4 * noise((H, W), u(220), 70 + k, blur=20)
        acc += (band * streak * fold)[..., None] * np.array(col, np.float32) * 0.6
    a = np.asarray(base, np.float32) + acc
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base); r = random.Random(2)
    for _ in range(140):
        x, y = r.randrange(W), r.randrange(int(H * 0.6)); b = r.randint(120, 255)
        d.point((x, y), fill=(b, b, b))
        if r.random() < 0.08:
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(b, b, b))
    mt = Image.new("L", (W, H), 0); md = ImageDraw.Draw(mt)
    pts = [(0, H)]; x = 0
    while x <= W:
        pts.append((x, H - u(r.randint(60, 170)))); x += u(r.randint(60, 130))
    pts.append((W, H)); md.polygon(pts, fill=255)
    base = tint(base, mt.filter(ImageFilter.GaussianBlur(1)), (4, 10, 16), 1.0)
    hd = header("DPGS STAFF", box=(420, 64, 780, 122), track=12)
    base = paint(base, hd, (220, 255, 240))
    return stamp(base, text, (246, 250, 252), foot_col=(140, 255, 200), rim_col=(190, 210, 214),
                 stickers=(((60, 230, 160), (10, 30, 30)), ((150, 100, 255), (255, 255, 255))), wear=0.03, gloss=0.06)


# --- 4 Neon: brick wall with neon-tube signs ------------------------------------------------------------------------
def neon_tube(base, mask, colour):
    """A lit neon tube: wide soft halo, tighter glow, a white-hot core."""
    base = glow(base, mask, tuple(int(c * 0.6) for c in colour), 22, 1.3)
    base = glow(base, mask, colour, 7, 2.0)
    base = tint(base, mask, colour)
    core = mask.filter(ImageFilter.MinFilter(3))
    return tint(base, core, (255, 245, 250), 0.85)


def neon(text):
    r = random.Random(9)
    base = Image.new("RGB", (W, H), (26, 18, 22)); d = ImageDraw.Draw(base)
    bh, bw = u(38), u(110)
    for row in range(H // bh + 1):
        off = (row % 2) * bw // 2
        for col in range(-1, W // bw + 2):
            x0, y0 = col * bw + off, row * bh
            c = r.randint(46, 70); d.rectangle((x0 + 3, y0 + 3, x0 + bw - 3, y0 + bh - 3), fill=(c + 14, c - 8, c - 10))
    base = grain(base.convert("RGBA"), 8).convert("RGB")
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a = np.asarray(base, np.float32) * (0.55 + 0.25 * np.exp(-((y - 0.25) / 0.3) ** 2))[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hd = text_mask("DPGS Staff", font("Yellowtail-Regular.ttf", 160), (360, 26, 840, 150), max_stretch=1.2)
    base = neon_tube(base, hd, (255, 60, 170))
    ft = text_mask("EARN YOUR SPOT", font(OSW, 100, 400), (400, 538, 800, 572), max_stretch=1.5, track=10)
    base = neon_tube(base, ft, (60, 220, 255))
    nm = name_mask(text)
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(10))).point(lambda v: min(255, v * 2)), (0, 0, 0), 0.6)
    base = metal_on(base, nm, "silver")
    base = Image.composite(metal_field("silver"), base, rim_mask(14, 7, 24))
    return stamp(base, text, None, foot=None,
                 stickers=(((255, 60, 170), (255, 255, 255)), ((60, 220, 255), (10, 20, 30))), wear=0.05, gloss=0.04)


STYLES = {"inferno": inferno, "storm": storm, "aurora": aurora, "neon": neon}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    only = sys.argv[2:] or list(STYLES)
    out = HERE / "real6"; out.mkdir(exist_ok=True)
    for n in only:
        STYLES[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in STYLES if (out / f"{n}.png").exists()]
    w, h = ims[0].size
    s = Image.new("RGB", (w * 2, h * 2), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, ((i % 2) * w, (i // 2) * h), im)
    s.resize((w, h), Image.LANCZOS).save(out / "sheet.png")
    print("ok", len(ims))
