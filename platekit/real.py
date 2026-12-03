"""Realistic stamped number plates (preview, 2026-12-02). Text is raised metal, lit from the top left."""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

HERE = Path(__file__).resolve().parent
FD = HERE / "fonts"
W, H = 1600, 800          # 2:1 like US 12x6" and JP 330x165 mm
S = W / 1200               # design units are on a 1200-wide plate
NOTO_JP = "/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc"


OPTS = {"slogan": None, "condition": "used", "font": "classic", "month": "DEC", "year": "26", "ink": None}
INKS = {"white": (246, 246, 244), "black": (20, 20, 24), "gold": (242, 196, 40), "red": (214, 28, 40),
        "pink": (255, 70, 160), "cyan": (40, 214, 240), "lime": (130, 230, 50), "orange": (255, 140, 30),
        "purple": (150, 90, 240)}


def ink_name(base, main, default):
    """Paint the name: the style's own colour, or OPTS["ink"] with an automatic black/white outline for contrast."""
    key = OPTS.get("ink")
    if not key or key not in INKS:
        return paint(base, main, default)
    col = INKS[key]
    lum = (0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]) / 255
    edge = (16, 16, 20) if lum > 0.45 else (246, 246, 244)
    base = paint(base, main.filter(ImageFilter.MaxFilter(15)), edge)
    if key == "gold":
        return paint_gold(base, main)
    return paint(base, main, col)


def paint_gold(base, main):
    """Polished gold leaf (Shane picked option A, 2026-12-02): a reflection down each letter - bright top, a dark
    band with a sharp shine line in the middle, warm lower half - so it reads as metal, not flat yellow."""
    bb = main.getbbox()
    if not bb:
        return base
    y = np.clip((np.arange(H, dtype=np.float32)[:, None] - bb[1]) / max(1, bb[3] - bb[1]), 0, 1)
    stops = [(0.0, (255, 236, 160)), (0.28, (236, 186, 72)), (0.48, (150, 96, 22)), (0.54, (255, 222, 130)),
             (0.8, (204, 146, 46)), (1.0, (122, 78, 18))]
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0, np.float32) + (np.array(c1, np.float32) - np.array(c0, np.float32)) * f, col)
    gold = Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8))
    return Image.composite(gold, base, main)   # set per render: slogan text, "clean" | "used" | "beat"


FONTS = {  # key: (file, variable axes, letter spacing, case: "upper" or "mixed")
    "classic": ("Oswald[wght].ttf", [600], 34, "upper"), "oldenglish": ("PirataOne-Regular.ttf", None, 6, "mixed"),
    "slab": ("AlfaSlabOne-Regular.ttf", None, 10, "upper"), "varsity": ("Graduate-Regular.ttf", None, 10, "upper"),
    "western": ("Rye-Regular.ttf", None, 8, "upper"), "hotrod": ("Lobster-Regular.ttf", None, 2, "mixed"),
    "wanted": ("Smokum-Regular.ttf", None, 10, "upper"), "woodtype": ("HoltwoodOneSC-Regular.ttf", None, 8, "upper"),
    "fatface": ("AbrilFatface-Regular.ttf", None, 8, "upper"), "comic": ("Bangers-Regular.ttf", None, 14, "upper"),
    "sport": ("RacingSansOne-Regular.ttf", None, 8, "upper"),
    # 2026-12-03 add-ons (open Mon 7 Dec 3pm): Rubik Wet Paint and Saira Stencil are OFL (Google Fonts)
    "graffiti": ("RubikWetPaint-Regular.ttf", None, 4, "upper"), "brush": ("KaushanScript-Regular.ttf", None, 2, "mixed"),
    "stencil": ("SairaStencilOne-Regular.ttf", None, 10, "upper"),
}


def name_mask(text, box, stretch=0.9):
    """The member's name in the chosen font (OPTS["font"]): every plate draws its name through this."""
    file, axes, track, case = FONTS[OPTS["font"]]
    f = ImageFont.truetype(str(FD / file), u(400))
    if axes:
        f.set_variation_by_axes(axes)
    t = text.upper() if case == "upper" else (text.title() if text.isupper() else text)
    # natural shape at full height: if fitting the width would squash it below 72 %, shrink the height instead
    probe = text_mask(t, f, (0, 0, 4000 / S, box[3] - box[1]), max_stretch=1.0, track=track)
    bb = probe.getbbox()
    if bb:
        nat_w = bb[2] - bb[0]; room = u(box[2] - box[0])
        if nat_w * 0.72 > room:
            k = room / (nat_w * 0.72); h = (box[3] - box[1]) * k; mid = (box[1] + box[3]) / 2
            box = (box[0], mid - h / 2, box[2], mid + h / 2)
    return text_mask(t, f, box, max_stretch=stretch, track=track)


def metal_ink(base, main):
    """For metal letters (chrome, brushed, gold leaf): tint the metal with OPTS["ink"], keeping its shine, and add the
    same contrast outline as ink_name."""
    key = OPTS.get("ink")
    if not key or key not in INKS:
        return base
    col = np.array(INKS[key], np.float32)
    lum = (0.3 * col[0] + 0.59 * col[1] + 0.11 * col[2]) / 255
    ring = ImageChops.subtract(main.filter(ImageFilter.MaxFilter(15)), main)
    base = paint(base, ring, (16, 16, 20) if lum > 0.45 else (246, 246, 244))
    a = np.asarray(base, np.float32)
    m = (np.asarray(main, np.float32) / 255)[..., None]
    shade = a.mean(axis=2, keepdims=True) / 255                       # the metal's own light and dark
    tinted = np.clip(col * (0.35 + 0.95 * shade) + 60 * np.clip(shade - 0.8, 0, 1) * 5, 0, 255)  # keep the hot highlights
    a = a * (1 - m) + tinted * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def slogan(default="EARN YOUR SPOT"):
    return OPTS["slogan"] or default


def u(v):
    return int(round(v * S))


def font(name, size, weight=None):
    f = ImageFont.truetype(str(FD / name) if not name.startswith("/") else name, u(size))
    if weight:
        try:
            f.set_variation_by_axes([weight] if "Oswald" in name else [100, weight])
        except Exception:
            pass
    return f


def jp_font(size, weight=800):
    for p in (NOTO_JP, "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc"):
        if Path(p).exists():
            f = ImageFont.truetype(p, u(size))
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
            return f
    return font("MPLUSRounded1c-Black.ttf", size)


def text_mask(text, f, box, max_stretch=1.0, align="c", track=0):
    """Text drawn into box (x0,y0,x1,y1) of a W×H mask: fills the box height, squeezed sideways if too wide."""
    x0, y0, x1, y1 = [u(v) for v in box]
    bw, bh = x1 - x0, y1 - y0
    tmp = Image.new("L", (u(3000), u(600)), 0); d = ImageDraw.Draw(tmp)
    x = u(20)
    for ch in text:
        d.text((x, u(50)), ch, font=f, fill=255); x += d.textlength(ch, font=f) + u(track)
    bb = tmp.getbbox()
    if not bb:
        return Image.new("L", (W, H), 0)
    t = tmp.crop(bb)
    sy = bh / t.height
    sx = min(sy * max_stretch, bw / t.width)
    t = t.resize((max(1, int(t.width * sx)), bh), Image.LANCZOS)
    m = Image.new("L", (W, H), 0)
    px = x0 + (bw - t.width) // 2 if align == "c" else x0 if align == "l" else x1 - t.width
    m.paste(t, (px, y0)); return m


def emboss(mask, height=6.0, soft=3.0, light=(-0.6, -0.7, 0.55)):
    """Lighting from a raised mask: returns shade (-1..1) where >0 is lit, <0 is shadowed."""
    hmap = np.asarray(mask.filter(ImageFilter.GaussianBlur(u(soft))), dtype=np.float32) / 255 * height
    gy, gx = np.gradient(hmap)
    n = np.dstack([-gx, -gy, np.ones_like(hmap)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array(light, dtype=np.float32); L /= np.linalg.norm(L)
    flat = L[2]
    return (n @ L) - flat


def apply_shade(img, shade, hi=210, lo=150, mask=None):
    """Stamped-metal lighting: multiplicative diffuse (dark paint stays dark) plus a thin specular glint.
    Outside the raised parts (the ramp down to the plate) the glint is weaker, so there's no halo."""
    a = np.asarray(img.convert("RGB"), dtype=np.float32)
    s = shade[..., None]
    face = (np.asarray(mask, dtype=np.float32)[..., None] / 255) if mask is not None else 1.0
    diffuse = 1 + np.clip(s * lo / 100, -0.8, 0.45)
    spec = np.clip(s, 0, 1) ** 1.6 * hi / 100 * 255 * 0.45 * (0.15 + 0.85 * face)
    a = a * diffuse + spec
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def plate_shape(r=34):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, W - 1, H - 1), u(r), fill=255); return m


def rim_mask(inset=16, width=7, r=26):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((u(inset), u(inset), W - u(inset), H - u(inset)), u(r), outline=255, width=u(width))
    return m


def holes(style="us"):
    """Mounting holes: US = two slots top, two round bottom; JP = two round top."""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    if style == "us":
        for cx in (u(175), W - u(175)):
            d.rounded_rectangle((cx - u(26), u(52), cx + u(26), u(76)), u(12), fill=255)
            d.ellipse((cx - u(12), H - u(76), cx + u(12), H - u(52)), fill=255)
    elif style == "slots":  # four slots, top and bottom (Kosmodo)
        for cx in (u(175), W - u(175)):
            for cy in (u(64), H - u(64)):
                d.rounded_rectangle((cx - u(30), cy - u(11), cx + u(30), cy + u(11)), u(11), fill=255)
    elif style == "none":  # UK acrylic: the screw caps cover their own holes
        pass
    else:
        for cx in (u(300), W - u(300)):
            d.ellipse((cx - u(13), u(48), cx + u(13), u(74)), fill=255)
    return m


def bolt(img, cx, cy, r=20, seal=False):
    """Chrome bolt with a washer, or the aluminium JP seal cap, rendered with numpy shading."""
    cx, cy, r = u(cx), u(cy), u(r)
    R = int(r * 1.45); size = R * 2 + 40; c = size / 2
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32); dx, dy = xx - c, yy - c; d = np.hypot(dx, dy)
    rgba = np.zeros((size, size, 4), np.float32)
    # contact shadow
    sh = np.clip(1 - (np.hypot(dx - 4, dy - 6) - R) / 8, 0, 1) * 0.55
    rgba[..., 3] = sh * 255
    # washer: flat brushed ring
    ring = (d <= R) & (d > r * 0.98)
    ang = np.arctan2(dy, dx)
    wv = 150 + 40 * np.cos(ang + 2.4) + 10 * np.sin(d * 1.7)
    for k in range(3): rgba[..., k] = np.where(ring, wv, rgba[..., k])
    rgba[..., 3] = np.where(ring, 255, rgba[..., 3])
    # dome head: normal from a sphere cap, lit from the top left
    head = d <= r
    z = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * (0.55 if not seal else 0.25)
    nx, ny, nz = dx / r, dy / r, z + 0.35
    nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2); L = np.array([-0.55, -0.65, 0.55]); L /= np.linalg.norm(L)
    lam = np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / nl, 0, 1)
    base = (185 if seal else 120) + 110 * lam + 120 * lam ** 18
    if not seal:  # phillips recess: dark cross with a lit lower-right edge
        w = max(2, r // 9); arm = r * 0.5
        cross = ((np.abs(dx) < w) & (np.abs(dy) < arm)) | ((np.abs(dy) < w) & (np.abs(dx) < arm))
        edge = (((np.abs(dx - 2) < w) & (np.abs(dy - 2) < arm)) | ((np.abs(dy - 2) < w) & (np.abs(dx - 2) < arm))) & ~cross
        base = np.where(cross, base * 0.45, np.where(edge, np.minimum(255, base + 40), base))
    else:
        pass
    for k in range(3): rgba[..., k] = np.where(head, base + (3 if k == 2 else 0), rgba[..., k])
    rgba[..., 3] = np.where(head, 255, rgba[..., 3])
    # anti-alias the outer edge
    rgba[..., 3] = np.where(d > R - 1, rgba[..., 3] * np.clip(R + 1 - d, 0, 1) + sh * 255 * (d > R), rgba[..., 3])
    b = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
    if seal and Path(NOTO_JP).exists():
        ImageDraw.Draw(b).text((c, c), "封", font=ImageFont.truetype(NOTO_JP, int(r * 0.6)), fill=(120, 120, 126, 255), anchor="mm")
    img.alpha_composite(b, (int(cx - c), int(cy - c)))


def grain(img, amt=6, seed=1):
    rng = np.random.default_rng(seed)
    a = np.asarray(img, dtype=np.int16).copy()
    n = rng.normal(0, amt, (img.height, img.width, 1)).astype(np.int16)
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), img.mode)


def sheen(img, strength=0.10):
    """A soft diagonal reflection band across the reflective film."""
    h, w = img.height, img.width
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    band = np.exp(-(((x * 0.55 + y) - w * 0.42) / (w * 0.20)) ** 2) * strength + (1 - y / h) * strength * 0.35
    a = np.asarray(img, dtype=np.float32).copy()
    a[..., :3] = a[..., :3] + (255 - a[..., :3]) * band[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), img.mode)


def edge_wear(img, amt=0.18, seed=3):
    """Slight darkening and grime toward the edges, like a plate that's been on a bike."""
    d = np.asarray(plate_shape().filter(ImageFilter.GaussianBlur(u(40))), dtype=np.float32) / 255
    rng = np.random.default_rng(seed)
    blot = np.asarray(Image.fromarray((rng.random((H // 16, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), dtype=np.float32) / 255
    k = 1 - amt * (1 - d) * (0.6 + 0.8 * blot)
    a = np.asarray(img, dtype=np.float32).copy(); a[..., :3] *= k[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), img.mode)


def sticker(img, x, y, w, h, bg, fg, big, small, r=5, border=(255, 255, 255)):
    """A matte registration sticker: thin white border, big month/year, fine print, faint security lines."""
    W_, H_ = u(w), u(h)
    st = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), u(r), fill=border)
    d.rounded_rectangle((u(3), u(3), W_ - 1 - u(3), H_ - 1 - u(3)), u(r - 1), fill=bg)
    sec = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); sd = ImageDraw.Draw(sec)
    for i in range(-H_, W_, u(7)):
        sd.line((i, H_, i + H_, 0), fill=(255, 255, 255, 28), width=1)
    st.alpha_composite(sec); d = ImageDraw.Draw(st)
    d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), u(r), outline=border, width=u(3))
    d.text((W_ / 2, H_ * 0.40), big, font=font("Oswald[wght].ttf", h * 0.50, 700), fill=fg, anchor="mm")
    d.text((W_ / 2, H_ * 0.78), small, font=font("Oswald[wght].ttf", h * 0.15, 500), fill=fg, anchor="mm")
    st = grain(st, 3, seed=x)
    sh = Image.new("RGBA", (W_ + 12, H_ + 12), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((6, 7, W_ + 5, H_ + 6), u(r), fill=(0, 0, 0, 55))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)), (u(x) - 6, u(y) - 6))
    img.alpha_composite(st, (u(x), u(y)))


def _noise(cell, seed, blur=0):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((max(1, H // cell), max(1, W // cell))) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.asarray(n.filter(ImageFilter.GaussianBlur(blur)) if blur else n, np.float32) / 255


def scratches(n, seed, area=(0, 0, 1, 1), maxlen=160):
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); r = random.Random(seed)
    for _ in range(n):
        x = r.uniform(area[0], area[2]) * W; y = r.uniform(area[1], area[3]) * H
        L = r.uniform(u(10), u(maxlen)); a = r.uniform(-0.5, 0.5) + (math.pi if r.random() < 0.5 else 0)
        pts = [(x, y)]
        for _ in range(4):
            a += r.uniform(-0.08, 0.08); x += math.cos(a) * L / 4; y += math.sin(a) * L / 4; pts.append((x, y))
        d.line(pts, fill=r.randint(90, 220), width=1)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(0.4)), np.float32) / 255


def crazing(seed, clusters=16):
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m); r = random.Random(seed)
    def crack(x, y, ang, length, depth):
        pts = [(x, y)]
        for _ in range(int(length / 6)):
            ang += r.uniform(-0.5, 0.5); x += 6 * math.cos(ang); y += 6 * math.sin(ang); pts.append((x, y))
            if depth < 3 and r.random() < 0.08:
                crack(x, y, ang + r.choice((-1, 1)) * r.uniform(0.6, 1.3), length * 0.45, depth + 1)
        d.line(pts, fill=max(70, 200 - depth * 45), width=1)
    for _ in range(clusters):
        x = r.choice((r.uniform(0, W * 0.22), r.uniform(W * 0.78, W), r.uniform(0, W))); y = r.uniform(H * 0.3, H * 0.95)
        for _ in range(r.randint(2, 4)):
            crack(x, y, r.uniform(0, math.tau), r.uniform(u(40), u(120)), 0)
    return np.asarray(m.filter(ImageFilter.GaussianBlur(0.4)), np.float32) / 255


HOLE_SPOTS = {"us": ((175, 64), (1025, 64), (175, 536), (1025, 536)), "jp": ((300, 61), (900, 61))}


def beat_up(face, letters, hole_style, seed=5):
    """Heavy wear on any plate: rust from edges/corners/holes with runs, scratches, chipped letter paint, crazing."""
    a = np.asarray(face, np.float32).copy(); rgb = a[..., :3]
    lum = float(rgb.mean()) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rn = _noise(u(10), seed, 2); patchy = _noise(u(30), seed + 1, 4)
    dist = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    edge = np.clip(1 - dist / u(24), 0, 1)
    corners = np.zeros((H, W), np.float32)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        corners = np.maximum(corners, np.exp(-np.hypot(xx - cx, yy - cy) / u(110)))
    holes_ = np.zeros((H, W), np.float32)
    for hx, hy in HOLE_SPOTS.get(hole_style, ()):
        holes_ = np.maximum(holes_, np.exp(-np.hypot(xx - u(hx), yy - u(hy)) / u(22)))
        run = np.exp(-((xx - u(hx) - u(3) * np.sin(yy / u(20))) / u(6)) ** 2) * np.clip(1 - (yy - u(hy)) / u(110), 0, 1) * (yy > u(hy))
        holes_ = np.maximum(holes_, run * 0.6 * (0.5 + rn))
    # ragged corrosion front: how far rust has crept in varies along the edge (slow), wobbles (medium) and frays (fine)
    n_low, n_mid, n_fine = _noise(u(60), seed + 7, 8), _noise(u(14), seed + 8, 2), _noise(u(3), seed + 9)
    depth = u(2) + u(15) * n_low ** 2.4 + u(5) * n_mid + corners * u(30) * (0.4 + n_low)
    front = np.clip((depth - dist) / u(4) + (n_fine - 0.5) * 0.7, 0, 1)
    field = np.maximum(front, holes_)
    rust = np.clip(field * (0.7 + 0.35 * rn), 0, 0.92)
    rim_dark = np.clip(rust * 3 - 1.8, 0, 1) * (rust < 0.9)
    rg = 0.55 * _noise(u(2), seed + 10) + 0.45 * rn                     # fine flaky grain, not camo blobs
    rcol = np.dstack([104 + 60 * rg, 60 + 30 * rg, 30 + 14 * rg]) * (1 - 0.25 * rim_dark)[..., None]
    rgb = rgb * (1 - rust[..., None]) + rcol * rust[..., None]
    # scratches: light on dark plates, dark on light ones
    sc = scratches(70, seed + 2)
    tone = np.array([230, 226, 220]) if lum < 0.45 else np.array([70, 64, 58])
    rgb = rgb * (1 - sc[..., None] * 0.45) + tone * (sc[..., None] * 0.45)
    if lum > 0.45:  # enamel crazing shows on light plates
        cr = crazing(seed + 3)
        rgb = rgb * (1 - cr[..., None] * 0.4) + np.array([96, 84, 70]) * (cr[..., None] * 0.4)
    if letters is not None:  # chipped paint on the raised letters: bare steel shows, mostly at the edges
        m = np.asarray(letters, np.float32) / 255
        rimm = np.asarray(ImageChops.subtract(letters, letters.filter(ImageFilter.MinFilter(9))), np.float32) / 255
        chip = ((_noise(u(3), seed + 4) > 0.8) * np.maximum(rimm, (_noise(u(12), seed + 5, 2) > 0.78) * m)).astype(np.float32)
        chip = np.asarray(Image.fromarray((chip * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
        rgb = rgb * (1 - chip[..., None] * 0.85) + np.array([170, 168, 162]) * (chip[..., None] * 0.85)
    a[..., :3] = rgb * (0.95 + 0.07 * _noise(u(20), seed + 6, 3))[..., None]   # uneven fade
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), face.mode)


def light_wear(face, letters=None, seed=9):
    """Used: a few fine scuffs, faint dirt specks and slightly dulled shine."""
    a = np.asarray(face, np.float32).copy(); rgb = a[..., :3]
    lum = float(rgb.mean()) / 255
    sc = scratches(24, seed, maxlen=90)
    tone = np.array([220, 216, 210]) if lum < 0.45 else np.array([90, 84, 78])
    rgb = rgb * (1 - sc[..., None] * 0.3) + tone * (sc[..., None] * 0.3)
    rng = np.random.default_rng(seed)
    spk = (rng.random((H, W)) > 0.9975).astype(np.float32)
    spk = np.asarray(Image.fromarray((spk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255 * 1.6
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    spk *= (0.3 + 0.7 * yy)
    if letters is not None:  # dirt doesn't sit on the raised, wiped-clean letters
        spk *= 1 - 0.9 * np.asarray(letters, np.float32) / 255
    rgb = rgb * (1 - np.clip(spk, 0, 0.6)[..., None]) + np.array([80, 68, 54]) * np.clip(spk, 0, 0.6)[..., None]
    a[..., :3] = rgb * 0.98
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), face.mode)


def grimy_bolts(face, bolts):
    o = np.asarray(face, np.float32).copy()
    for bx, by in bolts:
        cx, cy, rr = u(bx), u(by), u(32)
        y0, y1, x0, x1 = max(0, cy - rr), min(H, cy + rr), max(0, cx - rr), min(W, cx + rr)
        y_, x_ = np.mgrid[y0 - cy:y1 - cy, x0 - cx:x1 - cx]
        disk = (np.hypot(x_, y_) < rr * 0.92).astype(np.float32)
        dirt = _noise(u(3), 50 + bx, 1)[y0:y1, x0:x1]
        k = disk * (0.35 + 0.35 * dirt)
        o[y0:y1, x0:x1, :3] = o[y0:y1, x0:x1, :3] * (1 - k[..., None] * 0.6) + np.array([112, 86, 60]) * (k[..., None] * 0.6)
    return Image.fromarray(o.clip(0, 255).astype(np.uint8), face.mode)


def finish(face, hole_style, bolts=(), seal_left=False, wear=0.18, letters=None):
    """Cut the shape and holes, add bolts, grain and a soft drop shadow on a transparent canvas.
    OPTS["condition"]: clean = no grime and a little more shine, used = the style's own wear, beat = heavy wear."""
    cond = OPTS["condition"]
    if cond == "clean":
        wear = 0.0
        face = sheen(face.convert("RGB"), 0.04)
    elif cond == "beat":
        wear = max(wear, 0.15) * 2.0
    face = grain(face.convert("RGBA"), 4)
    face = edge_wear(face, wear)
    rng = np.random.default_rng(11)  # road grime: low, faint, speckled
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    spk = np.asarray(Image.fromarray((rng.random((H // 6, W // 6)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    g = np.clip((yy - 0.72) / 0.28, 0, 1) ** 1.5 * (0.10 + 0.12 * spk) * wear / 0.18
    a = np.asarray(face, np.float32).copy(); a[..., :3] = a[..., :3] * (1 - g[..., None]) + np.array([70, 58, 44]) * g[..., None]
    face = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    fl = Image.new("L", (W, H), 0)  # folded edge catching the light along the top
    ImageDraw.Draw(fl).rounded_rectangle((1, 1, W - 2, H - 2), u(34), outline=255, width=u(3))
    fl = ImageChops.multiply(fl, Image.linear_gradient("L").rotate(180).resize((W, H)))
    face = Image.composite(Image.new("RGBA", (W, H), (255, 255, 255, 255)), face, fl.point(lambda v: v // 3))
    hm = holes(hole_style)
    alpha = ImageChops.subtract(plate_shape(), hm)
    face.putalpha(alpha)
    if cond == "beat":
        face = beat_up(face, letters, hole_style)
    elif cond == "used":
        face = light_wear(face, letters)
    face.putalpha(alpha)
    for i, (bx, by) in enumerate(bolts):
        bolt(face, bx, by, seal=seal_left and i == 0)
    if cond == "beat":
        face = grimy_bolts(face, bolts)
    pad = u(50)
    out = Image.new("RGBA", (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 150)); sh.putalpha(alpha.point(lambda v: v * 150 // 255))
    out.alpha_composite(sh, (pad + u(6), pad + u(14)))
    out = out.filter(ImageFilter.GaussianBlur(u(14)))
    out.alpha_composite(face, (pad, pad))
    return out


def paint(base, mask, colour):
    """Fill colour where mask is set (anti-aliased)."""
    layer = Image.new("RGB", (W, H), colour)
    return Image.composite(layer, base, mask)


# --- Japanese ------------------------------------------------------------------------------------
JP = {  # name: (plate, characters)
    "jp-white": ((246, 247, 243), (22, 84, 52)),     # private car
    "jp-yellow": ((246, 204, 38), (20, 20, 20)),     # kei car
    "jp-black": ((22, 22, 24), (246, 204, 38)),      # commercial kei
    "jp-green": ((20, 92, 58), (246, 247, 243)),     # commercial
}


def jp(text, colours, region="東京", cls="69", kana="さ"):
    plate, ink = colours
    base = Image.new("RGB", (W, H), plate)
    rim = rim_mask(16, 6, 26)
    top = text_mask(f"{region} {cls}", jp_font(200, 700), (390, 62, 810, 178), max_stretch=1.25)
    k = text_mask(kana, jp_font(200, 700), (70, 330, 170, 430), max_stretch=1.1)
    main = text_mask(text, font("MPLUSRounded1c-Black.ttf", 400), (190, 205, 1130, 545), max_stretch=0.95)
    raised = ImageChops.lighter(ImageChops.lighter(top, main), ImageChops.lighter(k, rim))
    base = paint(base, raised, ink)
    base = apply_shade(base, emboss(raised, 9, 2.2), 150, 140, mask=raised)
    base = sheen(base, 0.08 if plate[0] > 100 else 0.05)
    return finish(base, "jp", bolts=((300, 61), (900, 61)), seal_left=True)


# --- US ---------------------------------------------------------------------------------------------
def us_classic(text, plate=(18, 18, 20), ink=(242, 196, 40), header="DONTPANICGANGERS", foot=None,
               month=None, year=None):
    foot = foot or slogan()
    month, year = month or OPTS["month"], year or OPTS["year"]
    base = Image.new("RGB", (W, H), plate)
    rim = rim_mask(14, 8, 24)
    head = text_mask(header, font("Oswald[wght].ttf", 120, 600), (300, 62, 900, 128), max_stretch=1.3, track=6)
    main = name_mask(text, (140, 178, 1060, 500))
    footm = text_mask(foot, font("Oswald[wght].ttf", 100, 500), (390, 522, 810, 560), max_stretch=1.4, track=8)
    raised = ImageChops.lighter(ImageChops.lighter(head, main), ImageChops.lighter(rim, footm))
    base = paint(base, raised, ink)
    base = ink_name(base, main, ink)
    base = apply_shade(base, emboss(raised, 10, 2.2), 140, 150, mask=raised)
    base = sheen(base, 0.05).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (40, 120, 220), (255, 255, 255), month, "DPGS")
    sticker(base, 1082, 36, 84, 66, (238, 60, 110), (255, 255, 255), year, "0069")
    return finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.22, letters=main)


def us_modern(text, script="Dont Panic", foot=None, ink=(22, 34, 92), red=(196, 22, 40)):
    foot = foot or slogan("BIKE LIFE · DPGS")
    base = Image.new("RGB", (W, H), (244, 244, 240))
    # faint tint band at the top and a thin red/blue stripe pair near the bottom
    d = ImageDraw.Draw(base)
    for y in range(u(150)):
        t = y / u(150); c = tuple(int(244 - (244 - v) * (1 - t) * 0.35) for v in (210, 224, 244))
        d.line((0, y, W, y), fill=c)
    wm = Image.new("L", (W, H), 0); wd = ImageDraw.Draw(wm); wf = font("Oswald[wght].ttf", 26, 500)
    for row, yy in enumerate(range(u(20), H, u(46))):
        for xx in range(-u(60) + (row % 2) * u(70), W, u(140)):
            wd.text((xx, yy), "DPGS", font=wf, fill=255)
    base = Image.composite(Image.new("RGB", (W, H), (226, 228, 236)), base, wm.point(lambda v: v // 8))
    d = ImageDraw.Draw(base)
    d.rectangle((0, u(508), W, u(514)), fill=red); d.rectangle((0, u(518), W, u(522)), fill=(30, 60, 140))
    sc = text_mask(script, font("Yellowtail-Regular.ttf", 160), (330, 34, 870, 150), max_stretch=1.2)
    base = paint(base, sc, red)
    rim = rim_mask(14, 6, 24)
    main = name_mask(text, (140, 178, 1060, 486))
    footm = text_mask(foot, font("Oswald[wght].ttf", 100, 500), (380, 532, 820, 566), max_stretch=1.5, track=8)
    base = paint(base, footm, red)
    raised = ImageChops.lighter(main, rim)
    base = ink_name(base, main, ink)
    base = apply_shade(base, emboss(raised, 10, 2.2), 110, 160, mask=raised)
    base = sheen(base, 0.10).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (250, 200, 40), (30, 30, 30), OPTS["month"], "DPGS")
    sticker(base, 1082, 36, 84, 66, (238, 60, 110), (255, 255, 255), OPTS["year"], "0069")
    return finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.12, letters=main)


def _palm(d, x, ground, height, lean, k=2):
    """A palm silhouette: tapered, ringed, curving trunk and drooping serrated fronds (drawn at k× scale)."""
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((x + lean * t * t, ground - height * t, (1 - t) * 13 * k + 6 * k))
    for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
        d.polygon([(x0 - w0 / 2, y0), (x0 + w0 / 2, y0), (x1 + w1 / 2, y1), (x1 - w1 / 2, y1)], fill=255)
    cx, cy = pts[-1][0], pts[-1][1]
    for ang, length, droop in ((-172, 1.0, 1.0), (-150, 0.9, 0.8), (-122, 0.75, 0.5), (-95, 0.55, 0.25), (-62, 0.8, 0.55),
                               (-35, 0.95, 0.85), (-8, 1.0, 1.05), (-188, 0.7, 1.2), (12, 0.7, 1.25)):
        a = math.radians(ang); L = 150 * k * length
        spine = []
        for i in range(25):
            t = i / 24
            spine.append((cx + math.cos(a) * L * t, cy + math.sin(a) * L * t + droop * (t ** 2) * 95 * k))
        left, right = [], []
        for i, (sx, sy) in enumerate(spine):
            t = i / 24
            if i < 24:
                nx, ny = spine[i + 1][0] - sx, spine[i + 1][1] - sy
            nl = math.hypot(nx, ny) or 1; px, py = -ny / nl, nx / nl
            w = 20 * k * (math.sin(math.pi * min(t * 1.15, 1)) ** 0.8) * (1.35 if i % 2 else 0.8)
            left.append((sx + px * w, sy + py * w * 0.7 + w * 0.5)); right.append((sx - px * w * 0.35, sy - py * w * 0.35))
        d.polygon(left + right[::-1], fill=255)
    d.ellipse((cx - 12 * k, cy - 8 * k, cx + 12 * k, cy + 12 * k), fill=255)


def skyline_layer(seed=5):
    """Original sunset skyline and palms, drawn procedurally at 2× and scaled down (no real or game city)."""
    k = 2; Wk, Hk = W * k, H * k
    r = random.Random(seed)
    m = Image.new("L", (Wk, Hk), 0); d = ImageDraw.Draw(m)
    x = -10
    while x < Wk:
        w = r.randint(u(38) * k, u(95) * k); h = r.randint(u(55), u(150)) * k
        if abs(x + w / 2 - Wk / 2) < u(170) * k:  # keep the middle low so the sun shows
            h = int(h * 0.45)
        top = Hk - h
        d.rectangle((x, top, x + w, Hk), fill=255)
        if r.random() < 0.45:  # stepped top
            d.rectangle((x + w * 0.2, top - h * 0.18, x + w * 0.8, top), fill=255)
            top -= h * 0.18
        if r.random() < 0.35:  # antenna
            d.rectangle((x + w / 2 - 2 * k, top - u(34) * k, x + w / 2 + 2 * k, top), fill=255)
        x += w
    _palm(d, u(95) * k, Hk + 20, u(330) * k, u(40) * k, k)
    _palm(d, u(1135) * k, Hk + 20, u(300) * k, -u(35) * k, k)
    _palm(d, u(1060) * k, Hk + 20, u(220) * k, u(25) * k, k)
    return m.resize((W, H), Image.LANCZOS)


def retro_sun(cx, cy, r):
    """A sun disc cut by horizontal gaps that get wider toward the bottom."""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    y = cy - r * 0.05; gap = u(4); i = 0
    while y < cy + r:
        d.rectangle((0, y, W, y + gap), fill=0); y += max(u(10), u(24) - i * u(1.5)); gap += u(2); i += 1
    return m


def us_sunset(text, script="Dont Panic", foot=None):
    foot = foot or slogan()
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    stops = [(0, (255, 251, 246)), (0.45, (255, 226, 226)), (0.75, (255, 176, 196)), (1, (236, 120, 176))]
    col = np.zeros((H, 1, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        f = np.clip((y - p0) / (p1 - p0), 0, 1)[..., None]; sel = ((y >= p0) & (y <= p1))[..., None]
        col = np.where(sel, np.array(c0) + (np.array(c1) - np.array(c0)) * f, col)
    base = Image.fromarray(np.broadcast_to(col, (H, W, 3)).astype(np.uint8))
    sun = retro_sun(W // 2, u(455), u(150)).filter(ImageFilter.GaussianBlur(0.8))
    sg = np.array([255, 214, 110]) + (np.array([255, 120, 150]) - np.array([255, 214, 110])) * np.clip((y - 0.6) / 0.4, 0, 1)
    sungrad = Image.fromarray(np.broadcast_to(sg[:, None, :], (H, W, 3)).astype(np.uint8))
    base = Image.composite(sungrad, base, sun.point(lambda v: int(v * 0.75)))
    sky = skyline_layer()
    base = Image.composite(Image.new("RGB", (W, H), (128, 50, 118)), base, sky.point(lambda v: int(v * 0.62)))
    sc = text_mask(script, font("Yellowtail-Regular.ttf", 160), (360, 28, 840, 150), max_stretch=1.2)
    glow = sc.filter(ImageFilter.GaussianBlur(u(5)))
    base = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), base, glow.point(lambda v: min(255, v * 2)))
    base = paint(base, sc, (226, 40, 120))
    rim = rim_mask(14, 6, 24)
    main = name_mask(text, (140, 178, 1060, 486))
    footm = text_mask(foot, font("Oswald[wght].ttf", 100, 500), (400, 530, 800, 564), max_stretch=1.5, track=8)
    base = paint(base, footm, (255, 255, 255))
    raised = ImageChops.lighter(main, rim)
    base = ink_name(base, main, (40, 16, 56))
    base = apply_shade(base, emboss(raised, 10, 2.2), 110, 160, mask=raised)
    base = sheen(base, 0.10).convert("RGBA")
    sticker(base, 34, 36, 84, 66, (60, 200, 210), (20, 20, 30), OPTS["month"], "DPGS")
    sticker(base, 1082, 36, 84, 66, (250, 200, 40), (20, 20, 30), OPTS["year"], "0069")
    return finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.10, letters=main)


STYLES = {
    "jp-white": lambda t: jp(t, JP["jp-white"]),
    "jp-yellow": lambda t: jp(t, JP["jp-yellow"]),
    "jp-black": lambda t: jp(t, JP["jp-black"]),
    "jp-green": lambda t: jp(t, JP["jp-green"]),
    "us-classic": lambda t: us_classic(t),
    "us-navy": lambda t: us_classic(t, plate=(22, 36, 84), ink=(246, 200, 60)),
    "us-modern": us_modern,
    "us-sunset": us_sunset,
}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    only = sys.argv[2:] or list(STYLES)
    out = HERE / "real"; out.mkdir(exist_ok=True)
    for n in only:
        STYLES[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in STYLES if (out / f"{n}.png").exists()]
    w, h = ims[0].size; cols = 2; rows = math.ceil(len(ims) / cols)
    s = Image.new("RGB", (w * cols, h * rows), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, ((i % cols) * w, (i // cols) * h), im)
    s.resize((w * cols // 3, h * rows // 3), Image.LANCZOS).save(out / "sheet.png")
    print("ok", len(ims))
