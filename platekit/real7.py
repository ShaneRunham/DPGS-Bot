"""Heartland (2026-12-02): worn enamel plate, red band, boxed month, italic header, Rushmore stamp. Original artwork."""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from real import W, H, u, font, text_mask, emboss, apply_shade, rim_mask, sticker, finish, paint, sheen, grain, HERE
from real2 import tint, stamp, OSW

NOTO_BLACK = str(Path(__file__).resolve().parent / "fonts" / "NotoSans-Black.ttf")
RED = (172, 20, 26)


def noise(cell, seed, blur=0):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((max(1, H // cell), max(1, W // cell))) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.asarray(n.filter(ImageFilter.GaussianBlur(blur)) if blur else n, np.float32) / 255


def italic(mask, slant=0.22):
    """Shear a text mask to the right, like a bold italic, pivoting on the text's own middle."""
    bb = mask.getbbox(); cy = (bb[1] + bb[3]) / 2 if bb else H / 2
    return mask.transform(mask.size, Image.AFFINE, (1, slant, -slant * cy, 0, 1, 0), Image.BICUBIC)


def bold_text(txt, box, size=200):
    f = ImageFont.truetype(NOTO_BLACK, u(size))
    return text_mask(txt, f, box, max_stretch=1.15)


RUSHMORE = Path(__file__).resolve().parent / "assets" / "rushmore_nps_public_domain.jpg"


def rushmore(w=240, h=112, seed=3):
    """The real monument from a public-domain NPS photo: sky cut away, contrast pushed, returned as 0..1 'ink' (L)."""
    im = Image.open(RUSHMORE).convert("L")
    im = im.crop((60, 236, 1846, 1090))                      # the four faces and the rock round them
    a = np.asarray(im, np.float32)
    sky = np.median(a[:40, im.width // 2:])                    # flat grey sky at the top right
    diff = np.abs(np.asarray(im.filter(ImageFilter.GaussianBlur(6)), np.float32) - sky) > 34
    mask = np.zeros_like(a)
    for x in range(a.shape[1]):                                # everything below the first non-sky pixel in each column
        col = np.nonzero(diff[:, x])[0]
        if len(col):
            mask[col[0]:, x] = 1
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    v = np.clip((a - 40) / 190, 0, 1) ** 0.9                   # stone brightness
    yy = np.linspace(0, 1, a.shape[0], dtype=np.float32)[:, None]
    fade = np.clip((0.98 - yy) / 0.3, 0, 1)                    # print fades out toward the bottom like the original
    xs = np.linspace(0, 1, a.shape[1], dtype=np.float32)[None, :]
    out = v * mask * fade * np.clip(xs / 0.12, 0, 1) * np.clip((1 - xs) / 0.08, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8)).resize((u(w), u(h)), Image.LANCZOS)


def noise_at(shape, cell, seed):
    rng = np.random.default_rng(seed)
    n = Image.fromarray((rng.random((max(1, shape[0] // cell), max(1, shape[1] // cell))) * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.BICUBIC)
    return np.asarray(n, np.float32) / 255


def ridge_cracks(seed, cell, width=0.010):
    """Fine crack web: thin lines where smooth noise crosses its middle value."""
    n = noise(cell, seed, 1)
    return np.clip(1 - np.abs(n - 0.5) / width, 0, 1)


def heartland(text, header="YANKTON", month=None):
    from real import OPTS, slogan
    month = month or OPTS["month"]
    cond = OPTS["condition"]; age_k = {"clean": 0.0, "used": 0.55, "beat": 1.0}[cond]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # 1. enamel: off-white, soft grey mottling, slight yellowing toward the edges
    a = np.ones((H, W, 3), np.float32) * np.array([236, 233, 224], np.float32)
    mott = noise(u(70), 1, 10) * 0.6 + noise(u(16), 2, 2) * 0.4
    a *= (1 - 0.05 * age_k + 0.07 * age_k * mott)[..., None]
    dist_edge = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]) / u(80)
    yellow = np.clip(1 - dist_edge, 0, 1) ** 2 * 0.5 * age_k
    a = a * (1 - yellow[..., None] * 0.18) + np.array([200, 176, 130]) * (yellow[..., None] * 0.18)
    # 2. red band: mottled ink, fine chips and scratches showing the white under it
    band = (yy >= u(44)) & (yy <= u(196))
    red = np.array(RED, np.float32) * (0.94 + 0.1 * noise(u(40), 3, 6))[..., None]
    chips = (noise(u(2), 4) > 0.965).astype(np.float32)
    chips = np.asarray(Image.fromarray((chips * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
    sc = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(sc); r = random.Random(21)
    for _ in range(60):
        x, y = r.randrange(W), r.randrange(u(44), u(196)); L = r.randrange(u(6), u(40)); ang = r.uniform(-0.5, 0.5)
        sd.line((x, y, x + L * math.cos(ang), y + L * math.sin(ang)), fill=r.randrange(120, 230), width=1)
    scratches = np.asarray(sc, np.float32) / 255
    worn = np.clip(chips + scratches * 0.8, 0, 1)[..., None] * (0.25 + 0.75 * age_k)
    red = red * (1 - worn) + np.array([228, 214, 204]) * worn
    a = np.where(band[..., None], red, a)
    stripe = ((yy >= u(58)) & (yy <= u(63))) | ((yy >= u(177)) & (yy <= u(182)))
    a = np.where(stripe[..., None], np.array([236, 230, 222], np.float32) * (0.96 + 0.05 * mott)[..., None], a)
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    # 3. month box, header, Rushmore
    d = ImageDraw.Draw(base)
    d.rectangle((u(34), u(82), u(204), u(160)), fill=(234, 229, 220))
    base = paint(base, italic(bold_text(month, (58, 94, 172, 148), 120)), RED)
    hd = italic(bold_text(header, (270, 80, 860, 162), 200), 0.2)
    base = paint(base, hd, (244, 240, 232))
    hd_wear = Image.fromarray(((chips > 0.5) * 255).astype(np.uint8))           # chips go through the header paint too
    base = Image.composite(Image.new("RGB", (W, H), (200, 70, 70)), base, ImageChops.multiply(hd, hd_wear))
    rm = rushmore()
    rmask = Image.new("L", (W, H), 0); rmask.paste(rm, (u(925), u(68)))
    v = np.asarray(rmask, np.float32) / 255
    dark, light = np.array([110, 8, 14], np.float32), np.array([252, 132, 116], np.float32)
    col = dark + (light - dark) * np.clip((v - 0.05) / 0.8, 0, 1)[..., None]
    alpha = np.clip(v * 12, 0, 1) * np.clip(noise(u(4), 5) * 0.45 + 0.6, 0, 1)
    a = np.asarray(base, np.float32); a = a * (1 - alpha[..., None] * 0.9) + col * (alpha[..., None] * 0.9)
    # 4. rust: brown, heaviest in the corners and round the holes, ragged inner edge, runs below holes
    rn = noise(u(10), 6, 2); patchy = noise(u(30), 9, 4)
    band_e = np.clip(1 - dist_edge * 80 / 22, 0, 1)                         # within ~22 design px of the edge
    corners = np.zeros((H, W), np.float32)
    for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
        corners = np.maximum(corners, np.exp(-np.hypot(xx - cx, yy - cy) / u(120)))
    holes_ = np.zeros((H, W), np.float32)
    for hx, hy in ((175, 64), (1025, 64), (175, 536), (1025, 536)):
        holes_ = np.maximum(holes_, np.exp(-np.hypot(xx - u(hx), yy - u(hy)) / u(24)))
        run = np.exp(-((xx - u(hx)) / u(7)) ** 2) * np.clip(1 - (yy - u(hy)) / u(120), 0, 1) * (yy > u(hy))
        holes_ = np.maximum(holes_, run * 0.55 * (0.5 + rn))
    field = np.maximum.reduce([band_e * (0.4 + 0.9 * patchy), corners * 1.1, holes_])
    rust = np.clip((field * (0.55 + 0.6 * rn) - 0.30) * 2.0, 0, 0.92) * age_k
    rim_dark = np.clip(rust * 3 - 1.8, 0, 1) * (rust < 0.9)                  # darker ring at the rust's inner edge
    rcol = np.dstack([118 + 42 * rn, 70 + 22 * rn, 36 + 10 * rn]) * (1 - 0.25 * rim_dark)[..., None]
    a = a * (1 - rust[..., None]) + rcol * rust[..., None]
    # 5. hairline crack web in the enamel, patchy
    cr = Image.new("L", (W, H), 0); cd = ImageDraw.Draw(cr); r = random.Random(14)
    def crack(x, y, ang, length, depth):
        pts = [(x, y)]
        for _ in range(int(length / 6)):
            ang += r.uniform(-0.5, 0.5); x += 6 * math.cos(ang); y += 6 * math.sin(ang); pts.append((x, y))
            if depth < 3 and r.random() < 0.08:
                crack(x, y, ang + r.choice((-1, 1)) * r.uniform(0.6, 1.3), length * 0.45, depth + 1)
        cd.line(pts, fill=max(70, 200 - depth * 45), width=1)
    for _ in range(18):  # crazing clusters, more toward the edges and lower half
        x = r.choice((r.uniform(0, W * 0.25), r.uniform(W * 0.75, W), r.uniform(0, W)))
        y = r.uniform(H * 0.35, H * 0.95)
        for _ in range(r.randint(2, 4)):
            crack(x, y, r.uniform(0, math.tau), r.uniform(u(40), u(120)), 0)
    cracks = np.asarray(cr.filter(ImageFilter.GaussianBlur(0.4)), np.float32) / 255
    cracks = cracks * age_k
    a = a * (1 - cracks[..., None] * 0.45) + np.array([96, 84, 70]) * (cracks[..., None] * 0.45)
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))

    from real import name_mask
    nm = name_mask(text, (150, 230, 1050, 498))
    def age(img):  # chipped paint on the raised letters (bare metal shows), then fade
        a = np.asarray(img, np.float32)
        m = np.asarray(nm, np.float32) / 255
        rim_ = np.asarray(ImageChops.subtract(nm, nm.filter(ImageFilter.MinFilter(9))), np.float32) / 255
        chip = ((noise(u(3), 41) > 0.82) * np.maximum(rim_, (noise(u(12), 42, 2) > 0.8) * m)).astype(np.float32)
        chip = np.asarray(Image.fromarray((chip * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32) / 255
        chip = chip * age_k
        a = a * (1 - chip[..., None] * 0.85) + np.array([168, 166, 160]) * (chip[..., None] * 0.85)
        a = a * (0.97 + 0.06 * noise(u(20), 8, 3))[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    sl = text_mask(slogan(), font(OSW, 100, 700), (380, 540, 820, 578), max_stretch=1.5, track=10)
    base = paint(base, sl, RED)
    OPTS["condition"] = "clean" if cond == "clean" else "used"   # its own wear is above; don't double it
    try:
        out = stamp(base, text, (30, 32, 46), foot=None, main_box=(150, 230, 1050, 498), rim_col=(196, 192, 184),
                    stickers=None, wear=0.16 * age_k, gloss=0.03, extra_after=age, bolts=((175, 64), (1025, 64)))
    finally:
        OPTS["condition"] = cond
    if age_k < 0.5:
        return out
    # 6. grimy bolts: dull them and add rust-brown dirt in the recesses
    pad = u(50); o = np.asarray(out, np.float32).copy()
    for bx, by in ((175, 64), (1025, 64)):
        cx, cy, rr = pad + u(bx), pad + u(by), u(32)
        sl = (slice(cy - rr, cy + rr), slice(cx - rr, cx + rr))
        y_, x_ = np.mgrid[-rr:rr, -rr:rr]; disk = (np.hypot(x_, y_) < rr * 0.92).astype(np.float32)
        dirt = noise(u(3), 50 + bx, 1)[:2 * rr, :2 * rr]
        k = disk * (0.35 + 0.35 * dirt)
        o[sl][..., :3] = o[sl][..., :3] * (1 - k[..., None] * 0.6) + np.array([112, 86, 60]) * (k[..., None] * 0.6)
    return Image.fromarray(o.clip(0, 255).astype(np.uint8), "RGBA")


if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    out = HERE / "real7"; out.mkdir(exist_ok=True)
    heartland(t).save(out / "heartland.png")
    im = Image.open(out / "heartland.png"); bg = Image.new("RGB", im.size, (49, 51, 56)); bg.paste(im, (0, 0), im)
    bg.save(out / "v_heartland.png"); print("ok")
