"""Bandana (2026-12-02): the server owner's own plate. Red paisley bandana patchwork, drawn from scratch."""
import math, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import real
from real import W, H, u, paint, HERE
from real2 import tint, header, stamp

RED, WHITE, BLACK = (192, 20, 30), (250, 246, 240), (20, 14, 14)
K = 3  # supersampling for crisp lines


def _bez(p0, p1, p2, n=24):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]) for t in (i / n for i in range(n + 1))]


def _paisley_pts(cx, cy, r, ang, scale):
    """Classic paisley: a round body with a tail sweeping up and curling over. Local units: body radius 1."""
    pts = [(math.cos(math.radians(a)), math.sin(math.radians(a))) for a in range(-20, 201, 6)]     # upper right, round the bottom, to upper left
    a200 = (math.cos(math.radians(200)), math.sin(math.radians(200))); am20 = (math.cos(math.radians(-20)), math.sin(math.radians(-20)))
    tail = _bez(a200, (-1.35, -1.9), (0.7, -2.3))      # left side sweeps up to the tip, which curls right
    back = _bez((0.7, -2.3), (0.05, -1.15), am20)      # inner edge of the tail back down to the body
    loc = pts + tail[1:] + back[1:-1]
    out = []
    for x, y in loc:
        x, y = x * r * scale, (y + 0.55) * r * scale          # centre the whole drop
        out.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
    return out


def paisley(d, cx, cy, r, ang, white, black, k):
    """White paisley outline, red gap, black inner paisley, white eye, a ring of dots outside."""
    d.polygon(_paisley_pts(cx, cy, r, ang, 1.0), fill=white)
    d.polygon(_paisley_pts(cx, cy, r, ang, 0.84), fill=RED)
    d.polygon(_paisley_pts(cx, cy, r, ang, 0.66), fill=black)
    d.polygon(_paisley_pts(cx, cy, r, ang, 0.46), fill=RED)
    inner = _paisley_pts(cx, cy, r, ang, 0.3)
    ex, ey = sum(p[0] for p in inner[:30]) / 30, sum(p[1] for p in inner[:30]) / 30
    d.ellipse((ex - r * 0.2, ey - r * 0.2, ex + r * 0.2, ey + r * 0.2), fill=white)
    for p in _paisley_pts(cx, cy, r, ang, 1.22)[::4]:
        d.ellipse((p[0] - 1.9 * k, p[1] - 1.9 * k, p[0] + 1.9 * k, p[1] + 1.9 * k), fill=white)


def rosette(d, x, y, R, k):
    for j in range(6):
        a = j * math.pi / 3
        d.ellipse((x + math.cos(a) * R - R * 0.45, y + math.sin(a) * R - R * 0.45, x + math.cos(a) * R + R * 0.45, y + math.sin(a) * R + R * 0.45), fill=WHITE)
    d.ellipse((x - R * 0.5, y - R * 0.5, x + R * 0.5, y + R * 0.5), fill=BLACK)
    d.ellipse((x - R * 0.22, y - R * 0.22, x + R * 0.22, y + R * 0.22), fill=WHITE)


def medallion(d, cx, cy, R, k, seed):
    r = random.Random(seed)
    n = r.choice((8, 12))
    for i in range(n):  # petals
        a = i / n * math.tau
        px, py = cx + math.cos(a) * R * 0.62, cy + math.sin(a) * R * 0.62
        d.ellipse((px - R * 0.2, py - R * 0.2, px + R * 0.2, py + R * 0.2), fill=WHITE)
        d.ellipse((px - R * 0.1, py - R * 0.1, px + R * 0.1, py + R * 0.1), fill=RED)
    d.ellipse((cx - R * 0.38, cy - R * 0.38, cx + R * 0.38, cy + R * 0.38), fill=BLACK)
    d.ellipse((cx - R * 0.26, cy - R * 0.26, cx + R * 0.26, cy + R * 0.26), fill=WHITE)
    d.ellipse((cx - R * 0.13, cy - R * 0.13, cx + R * 0.13, cy + R * 0.13), fill=RED)
    for i in range(n * 2):  # outer dot ring
        a = (i + 0.5) / (n * 2) * math.tau
        px, py = cx + math.cos(a) * R * 0.95, cy + math.sin(a) * R * 0.95
        d.ellipse((px - 2.4 * k, py - 2.4 * k, px + 2.4 * k, py + 2.4 * k), fill=WHITE)


def tile(size, seed):
    """One bandana square: double border, dotted ring, a centre medallion, paisleys and star-flowers round it."""
    k = K; S = size * k; r = random.Random(seed)
    im = Image.new("RGBA", (S, S), RED + (255,)); d = ImageDraw.Draw(im)
    m = S * 0.04
    d.rectangle((m, m, S - m, S - m), outline=WHITE, width=int(2.2 * k))
    d.rectangle((m + 5 * k, m + 5 * k, S - m - 5 * k, S - m - 5 * k), outline=WHITE, width=int(1.2 * k))
    step = 9 * k  # dotted inner border
    for x in np.arange(m + 12 * k, S - m - 12 * k, step):
        for y in (m + 12 * k, S - m - 12 * k):
            d.ellipse((x - 1.6 * k, y - 1.6 * k, x + 1.6 * k, y + 1.6 * k), fill=WHITE)
            d.ellipse((y - 1.6 * k, x - 1.6 * k, y + 1.6 * k, x + 1.6 * k), fill=WHITE)
    c = S / 2
    # diamond frame around the centre
    dr = S * 0.3
    d.polygon([(c, c - dr), (c + dr, c), (c, c + dr), (c - dr, c)], outline=WHITE, width=int(2 * k))
    for i in range(24):
        t = i / 24
        for (x0, y0), (x1, y1) in (((c, c - dr), (c + dr, c)), ((c + dr, c), (c, c + dr)), ((c, c + dr), (c - dr, c)), ((c - dr, c), (c, c - dr))):
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            x += (c - x) * 0.12; y += (c - y) * 0.12
            d.ellipse((x - 1.5 * k, y - 1.5 * k, x + 1.5 * k, y + 1.5 * k), fill=WHITE)
    medallion(d, c, c, S * 0.15, k, seed)
    # paisleys in the four corners, pointing inward, and little star flowers on the edges
    for i, (fx, fy) in enumerate(((0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8))):
        paisley(d, S * fx, S * fy, S * 0.06, math.radians(-45 + 90 * i + r.uniform(-10, 10)), WHITE, BLACK, k)
    for i, (fx, fy) in enumerate(((0.5, 0.14), (0.86, 0.5), (0.5, 0.86), (0.14, 0.5))):
        rosette(d, S * fx, S * fy, S * 0.026, k)
    for fx, fy in ((0.34, 0.12), (0.66, 0.12), (0.88, 0.34), (0.88, 0.66), (0.66, 0.88), (0.34, 0.88), (0.12, 0.66), (0.12, 0.34)):
        x, y = S * fx, S * fy
        d.ellipse((x - 3.2 * k, y - 3.2 * k, x + 3.2 * k, y + 3.2 * k), fill=WHITE)
        d.ellipse((x - 1.4 * k, y - 1.4 * k, x + 1.4 * k, y + 1.4 * k), fill=BLACK)
    for x in np.arange(m + 20 * k, S - m - 14 * k, 14 * k):     # scalloped edge just inside the border
        for (yy, a0) in ((m + 18 * k, 0), (S - m - 18 * k, 180)):
            d.arc((x - 7 * k, yy - 7 * k, x + 7 * k, yy + 7 * k), a0, a0 + 180, fill=WHITE, width=int(1.4 * k))
            d.arc((yy - 7 * k, x - 7 * k, yy + 7 * k, x + 7 * k), a0 + 90, a0 + 270, fill=WHITE, width=int(1.4 * k))
    ring = S * 0.235
    for i in range(36):
        a = i / 36 * math.tau
        x, y = c + math.cos(a) * ring, c + math.sin(a) * ring
        d.ellipse((x - 1.6 * k, y - 1.6 * k, x + 1.6 * k, y + 1.6 * k), fill=WHITE if i % 3 else BLACK)
    return im.resize((size, size), Image.LANCZOS)


def bandana_field(seed=3):
    """Patchwork of bandana squares at different angles, overlapping, like the fabric in the reference."""
    r = random.Random(seed)
    field = Image.new("RGBA", (W, H), RED + (255,))
    size = u(250)
    spots = [(x, y) for y in range(-u(60), H + u(60), u(170)) for x in range(-u(60), W + u(60), u(185))]
    r.shuffle(spots)
    for i, (x, y) in enumerate(spots):
        t = tile(size, seed * 100 + i).rotate(r.choice((0, 45)) + r.uniform(-12, 12), Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", t.size, (0, 0, 0, 0)); sh.putalpha(t.getchannel("A").point(lambda v: v // 4))
        jx, jy = x + r.randint(-u(30), u(30)), y + r.randint(-u(30), u(30))
        field.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4)), (jx - t.width // 2 + 4, jy - t.height // 2 + 6))
        field.alpha_composite(t, (jx - t.width // 2, jy - t.height // 2))
    return field.convert("RGB")


def bandana(text):
    base = bandana_field()
    # soften the pattern a touch so it reads as printed film, not noise
    a = np.asarray(base, np.float32); a = a * 0.9 + np.array(RED, np.float32) * 0.1
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    # black header band with white text, like a bandana's border
    d = ImageDraw.Draw(base)
    d.rectangle((0, u(36), W, u(146)), fill=BLACK)
    d.rectangle((0, u(42), W, u(45)), fill=WHITE); d.rectangle((0, u(137), W, u(140)), fill=WHITE)
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, WHITE)
    d = ImageDraw.Draw(base)
    d.rectangle((0, u(512), W, u(580)), fill=BLACK)
    d.rectangle((0, u(517), W, u(520)), fill=WHITE); d.rectangle((0, u(572), W, u(575)), fill=WHITE)
    # dark glow behind the name so it stays readable on the busy print
    from real import name_mask
    nm = name_mask(text, (140, 178, 1060, 482))
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(14))).point(lambda v: min(255, v * 2)), (20, 6, 6), 0.75)
    base = tint(base, nm.filter(ImageFilter.MaxFilter(9)), BLACK, 1.0)  # black outline round each letter
    return stamp(base, text, WHITE, foot_col=WHITE, rim_col=WHITE, raised_extra=hd, main_box=(140, 178, 1060, 482),
                 stickers=((BLACK, WHITE), (WHITE, RED)), wear=0.04, gloss=0.07)


# ================= v2: the showpiece =================================================================================
from real import font, text_mask, rim_mask, emboss, apply_shade, sheen, finish, sticker, name_mask, FD
from real4 import metal_on, metal_field
from PIL import ImageFont

GOLD_HOT = (255, 214, 120)


def tile2(size, seed):
    """Denser bandana square: v1 tile plus black paisleys, white leaf sprays and dot clusters filling the gaps."""
    im = tile(size, seed)
    k = K; S = size * k; r = random.Random(seed + 7)
    big = im.resize((S, S), Image.LANCZOS); d = ImageDraw.Draw(big)
    for fx, fy, a in ((0.5, 0.29, 90), (0.71, 0.5, 180), (0.5, 0.71, 270), (0.29, 0.5, 0)):   # small paisleys inside the diamond
        paisley(d, S * fx, S * fy, S * 0.032, math.radians(a), WHITE, BLACK, k)
    for fx, fy in ((0.34, 0.25), (0.66, 0.25), (0.75, 0.34), (0.75, 0.66), (0.66, 0.75), (0.34, 0.75), (0.25, 0.66), (0.25, 0.34)):
        x, y = S * fx, S * fy                                                                   # leaf sprays in the gaps
        for j in range(5):
            a = math.radians(-60 + j * 30 + r.uniform(-8, 8)); L = S * 0.03
            ex, ey = x + math.cos(a) * L, y + math.sin(a) * L
            d.line((x, y, ex, ey), fill=WHITE, width=int(1.4 * k))
            d.ellipse((ex - 2.4 * k, ey - 1.4 * k, ex + 2.4 * k, ey + 1.4 * k), fill=WHITE)
    for _ in range(18):                                                                         # scattered dot trios
        x, y = r.uniform(0.1, 0.9) * S, r.uniform(0.1, 0.9) * S
        if abs(x - S / 2) + abs(y - S / 2) < S * 0.34:
            continue
        for j in range(3):
            a = j * math.tau / 3
            d.ellipse((x + math.cos(a) * 3 * k - 1.4 * k, y + math.sin(a) * 3 * k - 1.4 * k, x + math.cos(a) * 3 * k + 1.4 * k, y + math.sin(a) * 3 * k + 1.4 * k), fill=WHITE)
    return big.resize((size, size), Image.LANCZOS)


def field2(seed=5):
    r = random.Random(seed)
    field = Image.new("RGBA", (W, H), RED + (255,))
    size = u(210)
    spots = [(x, y) for y in range(-u(50), H + u(50), u(135)) for x in range(-u(50), W + u(50), u(150))]
    r.shuffle(spots)
    for i, (x, y) in enumerate(spots):
        t = tile2(size, seed * 100 + i).rotate(r.choice((0, 45)) + r.uniform(-14, 14), Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", t.size, (0, 0, 0, 0)); sh.putalpha(t.getchannel("A").point(lambda v: v // 3))
        jx, jy = x + r.randint(-u(25), u(25)), y + r.randint(-u(25), u(25))
        field.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)), (jx - t.width // 2 + 5, jy - t.height // 2 + 7))
        field.alpha_composite(t, (jx - t.width // 2, jy - t.height // 2))
    return field.convert("RGB")


def scroll(d, x0, y0, direction, scale, width):
    """Lowrider pinstripe flourish: an arched sweep that rolls into a tight spiral, a teardrop and a dot."""
    pts = []
    r0 = 0.17
    for i in range(160):
        t = i / 159
        if t < 0.5:
            sx = t / 0.5
            px, py = sx, -math.sin(sx * math.pi) * 0.1
        else:
            sc = (t - 0.5) / 0.5
            ang = math.pi / 2 - sc * math.pi * 1.85
            rad = r0 * (1 - 0.8 * sc)
            px, py = 1.0 + rad * math.cos(ang), -r0 + rad * math.sin(ang)
        pts.append((x0 + direction * px * scale, y0 + py * scale))
    for i in range(len(pts) - 1):
        t = i / (len(pts) - 1)
        w = max(1, int(width * (0.3 + 1.0 * math.sin(math.pi * min(1.0, 0.15 + t * 1.2)) ** 0.7)))
        d.line((pts[i], pts[i + 1]), fill=255, width=w)
        d.ellipse((pts[i][0] - w / 2, pts[i][1] - w / 2, pts[i][0] + w / 2, pts[i][1] + w / 2), fill=255)
    # teardrop and end dot
    tx, ty = x0 + direction * 0.2 * scale, y0 + 0.1 * scale
    d.ellipse((tx - width * 1.6, ty - width, tx + width * 1.6, ty + width), fill=255)
    bx, by = x0 + direction * 1.32 * scale, y0 - 0.17 * scale
    d.ellipse((bx - width * 1.1, by - width * 1.1, bx + width * 1.1, by + width * 1.1), fill=255)


def band_edges(base, y0, y1):
    """Bandana-style border on a black band: white pinstripe, dot row and scallops along both edges."""
    d = ImageDraw.Draw(base)
    d.rectangle((0, u(y0), W, u(y1)), fill=BLACK)
    for yy, sgn in ((y0, 1), (y1, -1)):
        d.rectangle((0, u(yy) + sgn * u(4) - 1, W, u(yy) + sgn * u(4) + 1), fill=WHITE)
        for x in np.arange(u(8), W, u(14)):
            cy = u(yy) + sgn * u(11)
            d.ellipse((x - u(1.8), cy - u(1.8), x + u(1.8), cy + u(1.8)), fill=WHITE)
    return base


def gold_bolts(out):
    """Tint the chrome bolt heads gold."""
    a = np.asarray(out, np.float32).copy(); pad = u(50)
    for bx, by in ((175, 64), (1025, 64), (175, 536), (1025, 536)):
        cx, cy, R = pad + u(bx), pad + u(by), u(30)
        sl = a[cy - R:cy + R, cx - R:cx + R]
        y_, x_ = np.mgrid[-R:R, -R:R]; disk = (np.hypot(x_, y_) < R * 0.98)[..., None]
        lum = sl[..., :3].mean(axis=2, keepdims=True) / 255
        gold = np.concatenate([lum * 255 * 1.05 + 10, lum * 200 + 6, lum * 110], axis=2)
        sl[..., :3] = np.where(disk & (sl[..., 3:4] > 200), gold, sl[..., :3])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def bandana(text):
    base = field2()
    a = np.asarray(base, np.float32); a = a * 0.92 + np.array(RED, np.float32) * 0.08
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    base = band_edges(base, 30, 150)
    base = band_edges(base, 508, 586)
    # header in Old English, gold-leaf metal
    ofont = ImageFont.truetype(str(FD / "PirataOne-Regular.ttf"), u(200))
    hd = text_mask("DontPanicGangers", ofont, (330, 54, 870, 130), max_stretch=1.15, track=2)
    from real import slogan
    ft = text_mask(slogan(), font("Oswald[wght].ttf", 100, 600), (420, 530, 780, 566), max_stretch=1.5, track=10)
    # pinstripe scrolls either side of header and slogan
    pin = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(pin)
    for cx, cy, half, sc, wd in ((600, 104, 280, 92, 5), (600, 560, 192, 120, 5)):
        scroll(pd, u(cx - half), u(cy), -1, u(sc), u(wd))
        scroll(pd, u(cx + half), u(cy), 1, u(sc), u(wd))
    pin = pin.filter(ImageFilter.GaussianBlur(0.6))
    for m in (hd, ft, pin):
        base = metal_on(base, m, "gold")
    # name: dark halo, thick black outline, chrome-bevelled white enamel
    nm = name_mask(text, (150, 182, 1050, 480))
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(16))).point(lambda v: min(255, v * 2)), (16, 4, 4), 0.8)
    base = tint(base, nm.filter(ImageFilter.MaxFilter(11)), BLACK, 1.0)
    base = real.ink_name(base, nm, WHITE)
    bevel = ImageChops.subtract(nm, nm.filter(ImageFilter.MinFilter(9)))
    base = Image.composite(metal_field("silver"), base, bevel)
    base = Image.composite(metal_field("gold"), base, rim_mask(14, 8, 24))
    raised = ImageChops.lighter(ImageChops.lighter(nm, rim_mask(14, 8, 24)), ImageChops.lighter(hd, ft))
    base = apply_shade(base, emboss(raised, 10, 2.2), 120, 155, mask=raised)
    # deep clear coat: broad soft reflection plus a crisp highlight line
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = xx * 0.5 + yy
    refl = np.exp(-((diag - W * 0.36) / (W * 0.16)) ** 2) * 34 + np.exp(-((diag - W * 0.29) / (W * 0.01)) ** 2) * 18
    a = np.asarray(base, np.float32) + refl[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (24, 18, 10), GOLD_HOT, real.OPTS["month"], "DPGS", border=(220, 178, 80))
    sticker(base, 1082, 36, 84, 66, (220, 178, 80), (24, 18, 10), "No.1", "OWNER", border=(255, 226, 150))
    out = finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.0, letters=nm)
    return gold_bolts(out)


def yankton_band(base, header, gold=False, red=False):
    """The Yankton top band in black: white pinstripes, boxed month, big italic header, Rushmore print on the right."""
    import real7
    d = ImageDraw.Draw(base)
    import real7
    band_col = real7.RED if red else BLACK
    d.rectangle((0, u(28), W, u(178)), fill=band_col)
    for y0 in (40, 162):
        d.rectangle((0, u(y0), W, u(y0 + 4)), fill=WHITE)
    if red:  # a black edge so the red band stands apart from the red bandana print
        d.rectangle((0, u(178), W, u(184)), fill=BLACK); d.rectangle((0, u(22), W, u(28)), fill=BLACK)
    d.rectangle((u(34), u(72), u(204), u(146)), fill=WHITE)
    base = paint(base, real7.italic(real7.bold_text(real.OPTS["month"], (58, 84, 172, 136), 120)), band_col)
    hd = real7.italic(real7.bold_text(header, (262, 70, 868, 150), 200), 0.2)
    if gold:
        base = metal_on(base, hd, "gold")
    else:
        base = paint(base, hd, WHITE)
    rm = real7.rushmore()                                     # the monument, printed in greys on the black band
    m = Image.new("L", (W, H), 0); m.paste(rm, (u(925), u(58)))
    v = np.asarray(m, np.float32) / 255
    dark, light = ((np.array([84, 4, 10], np.float32), np.array([255, 170, 150], np.float32)) if red else
                   (np.array([34, 32, 34], np.float32), np.array([226, 222, 214], np.float32)))
    col = dark + (light - dark) * np.clip((v - 0.05) / 0.8, 0, 1)[..., None]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    x0, x1, y0, y1 = u(925), u(925 + 240), u(58), u(58 + 112)
    fade = (np.clip((xx - x0) / u(40), 0, 1) * np.clip((x1 - xx) / u(20), 0, 1)
            * np.clip((yy - y0) / u(14), 0, 1) * np.clip((y1 - yy) / u(30), 0, 1))
    alpha = np.clip(v * 12, 0, 1) * (0.97 if red else 0.88) * fade
    a = np.asarray(base, np.float32); a = a * (1 - alpha[..., None]) + col * alpha[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)), hd


def bandana_y(text, header="YANKTON", gold=False, red=False):
    """Bandana with the Yankton band on top (black) instead of the Old English header band."""
    base = field2()
    a = np.asarray(base, np.float32); a = a * 0.92 + np.array(RED, np.float32) * 0.08
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    base, hd = yankton_band(base, header, gold, red)
    base = band_edges(base, 508, 586)
    from real import slogan
    ft = text_mask(slogan(), font("Oswald[wght].ttf", 100, 600), (420, 530, 780, 566), max_stretch=1.5, track=10)
    pin = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(pin)
    for cx, cy, half, sc, wd in ((600, 560, 192, 120, 5),):
        scroll(pd, u(cx - half), u(cy), -1, u(sc), u(wd))
        scroll(pd, u(cx + half), u(cy), 1, u(sc), u(wd))
    pin = pin.filter(ImageFilter.GaussianBlur(0.6))
    for mk in (ft, pin):
        base = metal_on(base, mk, "gold")
    nm = name_mask(text, (150, 196, 1050, 486))
    base = tint(base, nm.filter(ImageFilter.GaussianBlur(u(16))).point(lambda v: min(255, v * 2)), (16, 4, 4), 0.8)
    base = tint(base, nm.filter(ImageFilter.MaxFilter(11)), BLACK, 1.0)
    base = real.ink_name(base, nm, WHITE)
    bevel = ImageChops.subtract(nm, nm.filter(ImageFilter.MinFilter(9)))
    base = Image.composite(metal_field("silver"), base, bevel)
    base = Image.composite(metal_field("gold"), base, rim_mask(14, 8, 24))
    raised = ImageChops.lighter(ImageChops.lighter(nm, rim_mask(14, 8, 24)), ImageChops.lighter(hd, ft))
    base = apply_shade(base, emboss(raised, 10, 2.2), 120, 155, mask=raised)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    diag = xx * 0.5 + yy
    refl = np.exp(-((diag - W * 0.36) / (W * 0.16)) ** 2) * 34 + np.exp(-((diag - W * 0.29) / (W * 0.01)) ** 2) * 18
    a = np.asarray(base, np.float32) + refl[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    out = finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.0, letters=nm)
    return gold_bolts(out)


if __name__ == "__main__":
    import real
    real.OPTS.update(condition="clean", font=sys.argv[2] if len(sys.argv) > 2 else "classic")
    t = sys.argv[1] if len(sys.argv) > 1 else "BOSS"
    out = HERE / "real9"; out.mkdir(exist_ok=True)
    im = bandana(t); im.save(out / "bandana.png")
    bg = Image.new("RGB", im.size, (49, 51, 56)); bg.paste(im, (0, 0), im); bg.save(out / "v_bandana.png")
    tile(u(500), 1).save(out / "tile.png")
    print("ok")
