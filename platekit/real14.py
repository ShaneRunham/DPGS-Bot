"""Christmas plates (preview 2026-12-03, not in /plate): Snowfall, Candy Cane, Christmas Jumper."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import real
from real import W, H, u, font, text_mask, name_mask, paint, OPTS, slogan
from real2 import vgrad, tint, header, stamp, OSW
from real11 import fit_line


# --- 1 Snowfall -------------------------------------------------------------------------------------------------
def snow_caps(mask, depth=12, seed=2):
    """Snow resting on every upward-facing edge of a raised shape, lumpy, a touch blue in its shade."""
    rng = np.random.default_rng(seed)
    cap = Image.new("L", (W, H), 0)
    for i in range(1, u(depth)):
        cap = ImageChops.lighter(cap, ImageChops.offset(mask, 0, -i))
    cap = ImageChops.subtract(cap, mask)
    cap = ImageChops.lighter(cap, ImageChops.multiply(mask, ImageChops.offset(cap, 0, u(5))))     # drifts over the edge
    n = np.asarray(Image.fromarray((rng.random((H // 10, W // 10)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    c = np.asarray(cap.filter(ImageFilter.GaussianBlur(u(3))), np.float32) / 255
    c = np.clip((c * (0.6 + 0.8 * n) - 0.35) * 3, 0, 1)
    return Image.fromarray((c * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))


def flakes(n=260, seed=4):
    rng = np.random.default_rng(seed)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for _ in range(n):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.2, 4.5) * W / 1200
        d.ellipse((x - r, y - r, x + r, y + r), fill=int(rng.uniform(90, 230)))
    return m.filter(ImageFilter.GaussianBlur(0.8))


def snowfall(text):
    base = vgrad([(0, (14, 26, 64)), (0.7, (22, 44, 96)), (1, (36, 64, 124))])
    base = tint(base, flakes(), (240, 246, 255), 1.0)
    hd = header("DPGS · XMAS 26", box=(380, 62, 820, 122), track=8)
    base = paint(base, hd, (236, 242, 255))
    def snow(img):
        main = name_mask(text, (140, 178, 1060, 486))
        caps = snow_caps(ImageChops.lighter(main, real.rim_mask(14, 7, 24)), depth=16)
        img = tint(img, caps.filter(ImageFilter.GaussianBlur(u(4))), (10, 20, 50), 0.35)            # soft shadow under the snow
        img = tint(img, caps, (250, 252, 255), 1.0)
        shade = ImageChops.subtract(caps, ImageChops.offset(caps, 0, u(3)))                         # blue-grey on the underside
        return tint(img, shade, (180, 196, 230), 0.6)
    return stamp(base, text, (242, 196, 40), foot_col=(236, 242, 255), rim_col=(220, 228, 245), raised_extra=hd,
                 stickers=(((200, 30, 40), (255, 255, 255)), ((20, 110, 60), (255, 255, 255))), wear=0.06, gloss=0.08,
                 extra_after=snow)


# --- 2 Candy Cane -----------------------------------------------------------------------------------------------
def sewn_label(base, text, colour, cloth=(248, 246, 238), box=(400, 520, 800, 572)):
    """A little woven label stitched on: cloth patch, dashed stitching round it, the slogan in thread colour."""
    x0, y0, x1, y1 = [u(v) for v in box]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((x0 + u(3), y0 + u(4), x1 + u(3), y1 + u(4)), u(6), fill=(0, 0, 0, 90))
    lay = lay.filter(ImageFilter.GaussianBlur(u(3))); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((x0, y0, x1, y1), u(6), fill=cloth + (255,))
    for x in range(x0 + u(8), x1 - u(8), u(14)):                            # stitching along top and bottom
        d.line((x, y0 + u(5), x + u(7), y0 + u(5)), fill=colour + (255,), width=u(2))
        d.line((x, y1 - u(5), x + u(7), y1 - u(5)), fill=colour + (255,), width=u(2))
    base = base.convert("RGBA"); base.alpha_composite(lay)
    t = fit_line(text, font(OSW, 100, 600), (box[0] + 18, box[1] + 14, box[2] - 18, box[3] - 14), track=6)
    return paint(base.convert("RGB"), t, colour)


def candy(text):
    base = Image.new("RGB", (W, H), (250, 248, 244))
    frame = Image.new("L", (W, H), 0); fd = ImageDraw.Draw(frame)
    fd.rounded_rectangle((u(18), u(18), W - u(18), H - u(18)), u(26), outline=255, width=u(34))
    stripes = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(stripes)
    for x in range(-H, W + H, u(44)):
        sd.polygon([(x, 0), (x + u(22), 0), (x + u(22) + H, H), (x + H, H)], fill=255)
    base = paint(base, ImageChops.multiply(frame, stripes), (206, 22, 40))
    base = tint(base, ImageChops.subtract(frame, frame.filter(ImageFilter.MinFilter(9))), (255, 255, 255), 0.25)  # glossy edge
    script = text_mask("Merry Christmas", font("KaushanScript-Regular.ttf", 160), (360, 58, 840, 138), max_stretch=1.0)
    base = paint(base, script, (24, 120, 62))
    base = sewn_label(base, slogan(), (24, 120, 62), box=(390, 516, 810, 574))
    return stamp(base, text, (200, 20, 38), foot=None, raised_extra=script, main_box=(150, 166, 1050, 466),
                 stickers=(((24, 120, 62), (255, 255, 255)), ((206, 22, 40), (255, 255, 255))), wear=0.06, gloss=0.08)


# --- 3 Christmas Jumper -------------------------------------------------------------------------------------------
CW_PX, CH_PX = 16, 19                                       # one stitch, in pixels (100 x 42 stitches on the plate)
CREAM, RED, GREEN, DRED = (250, 242, 224), (184, 24, 36), (22, 96, 52), (112, 12, 22)
TREE = ["....#....", "...###...", "..#####..", "...###...", "..#####..", ".#######.", "#########", "....#....", "....#...."]
FLAKE = ["#...#...#", ".#..#..#.", "..#.#.#..", "...###...", "#########", "...###...", "..#.#.#..", ".#..#..#.", "#...#...#"]
DEER = [".#.#........", "..#.........", ".###........", "..##........", "..#########.", "..##########", "..#########.",
        "..#.#...#.#.", "..#.#...#.#."]


def stitch_tile():
    """One knit V stitch, shaded: two leaning loops lit along their ridge, dark gaps around them, fine yarn fibre."""
    k = 6; w, h = CW_PX * k, CH_PX * k
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    out = np.full((h, w), 0.38, np.float32)
    for side in (-1, 1):                                    # left loop leans right, right loop leans left: a V
        cx = w / 2 + side * w * 0.22
        ang = np.deg2rad(side * -24)
        dx, dy = xx - cx, yy - h * 0.5
        rx, ry = dx * np.cos(ang) + dy * np.sin(ang), -dx * np.sin(ang) + dy * np.cos(ang)
        d = (rx / (w * 0.25)) ** 2 + (ry / (h * 0.56)) ** 2
        loop = np.clip(1 - d, 0, 1)
        ridge = np.clip(1 - np.abs(rx) / (w * 0.2), 0, 1)
        out = np.maximum(out, 0.45 + 0.55 * loop ** 0.6 * (0.7 + 0.3 * ridge) - 0.12 * (yy / h))
    rng = np.random.default_rng(1)                          # yarn fibre: fine strands along each loop
    fib = rng.normal(0, 1, (h, w)).astype(np.float32)
    fib = np.asarray(Image.fromarray(((fib * 30) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((1, 0.3))), np.float32) / 128 - 1
    out = out * (1 + 0.10 * fib)
    t = np.asarray(Image.fromarray((out.clip(0, 1.2) * 200).astype(np.uint8)).resize((CW_PX, CH_PX), Image.LANCZOS), np.float32) / 200
    return t / t.mean() * 1.02                              # average out to the yarn's true colour


def knit_name(text, rows, col0, col1):
    """The name as a stitch grid: the plate font for the classic look (even strokes knit cleanly), else their font."""
    hpx = rows * CH_PX
    box = (col0 * CW_PX / (W / 1200), 0, col1 * CW_PX / (W / 1200), hpx / (W / 1200))
    if OPTS.get("font", "classic") == "classic":
        from real11 import cw_mask
        m = cw_mask(text, box, cap=box[3])
    else:
        m = name_mask(text, box).filter(ImageFilter.MaxFilter(9))   # thicken thin strokes so they survive as stitches
    bb = m.getbbox()
    cells = np.zeros((rows, W // CW_PX), bool)
    if not bb:
        return cells
    m = m.crop((0, 0, W, hpx))
    a = np.asarray(m.resize((W // CW_PX, rows), Image.BOX), np.float32) / 255
    return a > 0.5


def jumper(text):
    """Red jumper knit: ribbed hem top and bottom, zigzag rows, a reindeer / tree / snowflake band, the name knitted in
    cream with a one-stitch shadow, scattered snow stitches, sewn-on buttons and a stitched label for the slogan."""
    cols, rows = W // CW_PX, H // CH_PX + 1
    col = np.zeros((rows, cols, 3), np.float32) + RED
    rib = np.zeros((rows, cols), bool); rib[:3] = True; rib[rows - 4:] = True   # last row is only partly on the plate
    for r in (4, 19, rows - 6):                             # zigzag rows
        for c in range(cols):
            if c % 4 == 2: col[r, c] = CREAM
            if c % 4 in (1, 3): col[r + 1, c] = CREAM
    col[7:18] = CREAM                                       # motif band, a clear row above and below the motifs
    period = [(DEER, RED), (TREE, GREEN), (FLAKE, RED), (TREE, GREEN)]
    gap = 2
    pw = sum(len(m[0]) for m, _ in period) + gap * len(period)
    reps = cols // pw
    x = (cols - (reps * pw - gap)) // 2                     # whole motifs only, centred
    for _ in range(reps):
        for mot, colr in period:
            for yy, line in enumerate(mot):
                for xx, v in enumerate(line):
                    if v == "#":
                        col[8 + yy, x + xx] = colr
            x += len(mot[0]) + gap
    letter_rows = slice(22, 36)
    ink = real.INKS.get(OPTS.get("ink") or "", CREAM)
    name = knit_name(text, 14, 9, cols - 9)
    shadow = np.zeros_like(name); shadow[1:, 1:] = name[:-1, :-1]
    field = col[letter_rows]
    for r in range(22, rows - 7):                           # scattered snow, kept clear of the name
        for c in range(cols):
            if (r * 7 + c * 3) % 11 == 0 and (c + r) % 4 == 0:
                cs = np.where(name.any(axis=0))[0]
                if not (21 <= r < 37 and len(cs) and cs[0] - 2 <= c <= cs[-1] + 2):   # none among the letters
                    col[r, c] = CREAM
    field[shadow & ~name] = DRED
    field[name] = ink
    col[letter_rows] = field
    col[rib] = GREEN
    rng = np.random.default_rng(3)
    col *= (1 + rng.normal(0, 0.035, (rows, cols, 1)))      # each stitch a touch different
    big = np.repeat(np.repeat(col, CH_PX, 0), CW_PX, 1)[:H, :W]
    tile = np.tile(stitch_tile(), (rows, cols))[:H, :W]
    ribmask = np.repeat(np.repeat(rib, CH_PX, 0), CW_PX, 1)[:H, :W]
    colidx = (np.arange(W) // CW_PX)[None, :]
    ribshade = tile * np.where(colidx % 2 == 0, 1.0, 0.55)                           # knit columns up, purl columns sunk
    shade = np.where(ribmask, ribshade, tile)
    rgb = big * shade[..., None]
    face = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    face = knit_wear(face)
    face = sewn_label(face, slogan(), RED, box=(400, 548, 800, 596))
    return knit_finish(face)


def knit_wear(face):
    """Wool wears differently from metal: pilling, then fading and pulled threads."""
    cond = OPTS["condition"]
    if cond == "clean":
        return face
    rng = np.random.default_rng(8)
    a = np.asarray(face, np.float32)
    pills = (rng.random((H, W)) > (0.9985 if cond == "used" else 0.996)).astype(np.uint8) * 255
    pills = np.asarray(Image.fromarray(pills).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    a = a * (1 - pills[..., None] * 0.5) + np.array([236, 228, 214]) * pills[..., None] * 0.5
    if cond == "beat":
        a = a * 0.86 + a.mean(axis=2, keepdims=True) * 0.14 + 6          # faded
        m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
        for _ in range(5):                                   # pulled threads
            x, y = rng.uniform(0.1, 0.9) * W, rng.uniform(0.15, 0.85) * H
            d.line([(x, y), (x + rng.uniform(-60, 60), y + rng.uniform(20, 70))], fill=200, width=3)
        th = np.asarray(m.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
        a = a * (1 - th * 0.6)
        st = np.zeros((H, W), np.float32)                     # a faint mug stain
        yy, xx = np.mgrid[0:H, 0:W]
        rr = np.hypot(xx - W * 0.82, yy - H * 0.3)
        st = np.exp(-((rr - 70) / 6) ** 2) * 0.25 + (rr < 70) * 0.06
        a = a * (1 - st[..., None]) + np.array([120, 80, 40]) * st[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def button(img, cx, cy, r):
    """A red wooden-look button, four holes, sewn on with cream thread."""
    s = 4; R = r * s; size = R * 2 + 12 * s
    lay = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = size / 2
    d.ellipse((c - R + 3 * s, c - R + 5 * s, c + R + 3 * s, c + R + 5 * s), fill=(0, 0, 0, 110))
    lay = lay.filter(ImageFilter.GaussianBlur(3 * s)); d = ImageDraw.Draw(lay)
    d.ellipse((c - R, c - R, c + R, c + R), fill=(30, 74, 44, 255))
    d.ellipse((c - R * 0.82, c - R * 0.82, c + R * 0.82, c + R * 0.82), fill=(40, 98, 58, 255))
    d.arc((c - R * 0.92, c - R * 0.92, c + R * 0.92, c + R * 0.92), 200, 300, fill=(120, 190, 140, 255), width=2 * s)
    hs = R * 0.28
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.ellipse((c + dx * hs - R * 0.1, c + dy * hs - R * 0.1, c + dx * hs + R * 0.1, c + dy * hs + R * 0.1), fill=(16, 40, 24, 255))
    for a, b in (((-1, -1), (1, 1)), ((1, -1), (-1, 1))):    # cross stitch thread
        d.line((c + a[0] * hs, c + a[1] * hs, c + b[0] * hs, c + b[1] * hs), fill=CREAM + (255,), width=int(R * 0.12))
    lay = lay.resize((size // s, size // s), Image.LANCZOS)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def knit_finish(face):
    """Soft fabric edge (a few fibres stray past it), drop shadow, buttons where the bolts would be."""
    rng = np.random.default_rng(6)
    shape = real.plate_shape(30)
    n = np.asarray(Image.fromarray((rng.random((H // 2, W // 2)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    edge = np.asarray(shape.filter(ImageFilter.GaussianBlur(2.5)), np.float32)
    alpha = np.clip((edge - 128) * (1.6 + n / 255 * 1.6) + 128, 0, 255) * (edge > 10)   # solid inside, fuzzy at the edge
    alpha = Image.fromarray(alpha.clip(0, 255).astype(np.uint8))
    face = face.convert("RGBA"); face.putalpha(alpha)
    pad = u(50)
    out = Image.new("RGBA", (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sh.putalpha(alpha.point(lambda v: v * 130 // 255))
    out.alpha_composite(sh, (pad + u(5), pad + u(12)))
    out = out.filter(ImageFilter.GaussianBlur(u(12)))
    out.alpha_composite(face, (pad, pad))
    for bx, by in ((175, 64), (1025, 64), (175, 552), (1025, 552)):
        button(out, pad + u(bx), pad + u(by), u(26))
    return out


NEW = {"snowfall": snowfall, "candy": candy, "jumper": jumper}

if __name__ == "__main__":
    OPTS.update(condition="clean")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else real.HERE / "real14"
    out.mkdir(parents=True, exist_ok=True)
    for n, f in NEW.items():
        f(sys.argv[1] if len(sys.argv) > 1 else "BLACKI").save(out / f"{n}.png"); print("ok", n)
