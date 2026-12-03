"""Batch (preview 2026-12-03, not in /plate yet): UK plates, DPGS crew plates, night and neon."""
import math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from real import W, H, u, font, text_mask, name_mask, sheen, finish, paint, rim_mask, HERE, OPTS, slogan, emboss, apply_shade
from real2 import vgrad, tint, header, stamp, OSW
from real4 import metal_on, metal_field

LOGO = HERE.parent / "plate-draft" / "stickers" / "print" / "DPGS-logo-sticker-PRINT.png"
CERTI = (61, 169, 255)          # Certi Rider role colour (#3DA9FF)


# --- 1 UK ---------------------------------------------------------------------------------------------------
def union_flag(w):
    """Union flag at its true 1:2 shape, with the counterchanged red saltire (broad white uppermost at the hoist)."""
    k = 4; FW, FH = w * k, w * k // 2
    yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
    L = math.hypot(FW, FH)
    s1 = (xx * FH - yy * FW) / L                     # > 0 above the hoist-top-to-fly-bottom diagonal
    s2 = (xx * FH + yy * FW - FW * FH) / L           # < 0 above the hoist-bottom-to-fly-top diagonal
    t = FH / 30                                      # flag units: the flag is 30 high
    left = xx < FW / 2
    rgb = np.zeros((FH, FW, 3), np.float32) + (1, 33, 105)
    white = (np.abs(s1) < 3 * t) | (np.abs(s2) < 3 * t)
    red = (np.where(left, (s1 < 0) & (s1 > -2 * t), (s1 > 0) & (s1 < 2 * t)) |
           np.where(left, (s2 > 0) & (s2 < 2 * t), (s2 < 0) & (s2 > -2 * t)))
    rgb[white] = (255, 255, 255); rgb[red] = (200, 16, 46)
    cx, cy = FW / 2, FH / 2
    rgb[(np.abs(xx - cx) < 5 * t) | (np.abs(yy - cy) < 5 * t)] = (255, 255, 255)
    rgb[(np.abs(xx - cx) < 3 * t) | (np.abs(yy - cy) < 3 * t)] = (200, 16, 46)
    return Image.fromarray(rgb.astype(np.uint8)).resize((w, w // 2), Image.LANCZOS)


CW = "CharlesWright-Bold.otf"   # K-Type, free for personal use (not in the public repo: fonts are excluded)


def cw_mask(text, box, track=0.08, cap=250):
    """Name in the UK plate font at its true proportions, fitted into box (design units): never squashed more than
    20 %, so a long name gets shorter rather than much thinner. A member who picked another /plate font gets that font."""
    if OPTS.get("font", "classic") != "classic":   # same height band as the plate font, so nothing crowds the caps
        mid = (box[1] + box[3]) / 2; h = min(cap, box[3] - box[1])
        return name_mask(text, (box[0], mid - h / 2, box[2], mid + h / 2))
    from PIL import ImageFont
    f = ImageFont.truetype(str(HERE / "fonts" / CW), 600); t = text.upper()
    adv = [f.getlength(ch) for ch in t]; gap = 600 * track
    tmp = Image.new("L", (int(sum(adv) + gap * len(t)) + 400, 900), 0); d = ImageDraw.Draw(tmp); x = 200
    for ch, w in zip(t, adv):
        d.text((x, 100), ch, font=f, fill=255); x += w + gap
    g = tmp.crop(tmp.getbbox())
    bw, bh = u(box[2] - box[0]), u(min(cap, box[3] - box[1]))   # one character height for every name, like a real plate
    k = min(bh / g.height, bw / (g.width * 0.80)); sx = min(k, bw / g.width)
    g = g.resize((max(1, int(g.width * sx)), max(1, int(g.height * k))), Image.LANCZOS)
    m = Image.new("L", (W, H), 0)
    m.paste(g, (u(box[0]) + (bw - g.width) // 2, u((box[1] + box[3]) / 2) - g.height // 2)); return m


def fit_line(text, f, box, track=0):
    """A line of small print at its natural shape: full box height unless it's too long, then smaller, never stretched."""
    probe = text_mask(text, f, (0, 0, 2000, box[3] - box[1]), max_stretch=1.0, track=track)
    bb = probe.getbbox(); room = u(box[2] - box[0])
    if bb and bb[2] - bb[0] > room:
        k = room / (bb[2] - bb[0]); h = (box[3] - box[1]) * k
        box = (box[0], box[3] - h, box[2], box[3])   # keep the baseline
    return text_mask(text, f, box, max_stretch=1.0, track=track)


def raised_4d(base, main, plate, face=(14, 14, 16)):
    """4D plate letters: thick acrylic standing off the plate. Soft shadow, visible sides, glossy bevelled face.
    A picked ink too close to the plate colour (gold on yellow, white on white) gets black sides and a thin black
    outline so the name still reads."""
    from real import INKS
    face = INKS.get(OPTS.get("ink") or "", face)
    lum = lambda c: (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
    close = abs(lum(face) - lum(plate)) < 0.42   # light colours on light plates get the dark edge too (2026-12-03)
    side = (22, 22, 24) if close else tuple(int(c * 0.55 + 22) for c in face)
    sh = ImageChops.offset(main, u(12), u(16)).filter(ImageFilter.GaussianBlur(u(9)))
    base = tint(base, sh, (0, 0, 0), 0.5)
    depth = u(9); ext = Image.new("L", (W, H), 0)
    for i in range(1, depth + 1):
        ext = ImageChops.lighter(ext, ImageChops.offset(main, i * 2 // 3, i))
    base = paint(base, ext, side)
    a = np.asarray(base, np.float32)                     # sides darken away from the face
    edge = np.asarray(ImageChops.subtract(ext, main).filter(ImageFilter.GaussianBlur(u(3))), np.float32)[..., None] / 255
    base = Image.fromarray((a * (1 - 0.25 * edge)).clip(0, 255).astype(np.uint8))
    if close:
        base = paint(base, main.filter(ImageFilter.MaxFilter(7)), (18, 18, 20))
    base = paint(base, main, face)
    base = Image.composite(apply_shade(base, emboss(main, 4, 1.4), 190, 150, mask=main), base, main)   # bevel on the face only
    bb = main.getbbox()
    if bb:                                                                        # gloss band across the face
        yy = np.clip((np.arange(H, dtype=np.float32)[:, None] - bb[1]) / max(1, bb[3] - bb[1]), 0, 1)
        g = np.broadcast_to(np.exp(-((yy - 0.22) / 0.10) ** 2) * 34, (H, W))
        m = np.asarray(main, np.float32) / 255
        a = np.asarray(base, np.float32) + (g * m)[..., None]
        base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return base


def screw_cap(img, cx, cy, r, colour):
    """Plastic snap-on cap in the plate's own colour."""
    s = r * 2 + 24; c = s / 2
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); dx, dy = xx - c, yy - c; d = np.hypot(dx, dy)
    sh = np.clip(1 - (np.hypot(dx - 3, dy - 5) - r) / 6, 0, 1) * 0.45
    z = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * 0.6 + 0.3
    L = np.array([-0.5, -0.65, 0.6]); L /= np.linalg.norm(L)
    lam = np.clip((dx / r * L[0] + dy / r * L[1] + z * L[2]) / np.sqrt((dx / r) ** 2 + (dy / r) ** 2 + z ** 2), 0, 1)
    col = np.array(colour, np.float32) * (0.62 + 0.45 * lam[..., None]) + (lam ** 24 * 120)[..., None]
    head = np.clip(r - d, 0, 1)
    rgba = np.dstack([col, np.maximum(head, sh) * 255])
    rgba[..., :3] = np.where(head[..., None] > 0, col, 0)
    img.alpha_composite(Image.fromarray(rgba.clip(0, 255).astype(np.uint8), "RGBA"), (int(cx - c), int(cy - c)))


def uk(text, plate):
    """UK show plate: 4D raised characters in the plate font, blue UK band, thin black border, colour-matched
    screw caps, the slogan as the supplier line and the standards mark in the small print."""
    base = Image.new("RGB", (W, H), plate)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    a = np.asarray(base, np.float32) * (1.02 - 0.05 * yy)[..., None]            # retroreflective sheet: faint falloff
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    bw = u(170); d.rectangle((0, 0, bw, H), fill=(0, 51, 153))
    fl = union_flag(u(108)); base.paste(fl, (u(94) - fl.width // 2, u(214)))
    uk_m = text_mask("UK", font(CW, 200), (44, 300, 144, 410), max_stretch=1.0)
    base = paint(base, uk_m, (255, 255, 255))
    border = rim_mask(12, 6, 24)
    base = paint(base, border, (16, 16, 18))
    main = cw_mask(text, (245, 168, 1130, 452))
    base = raised_4d(base, main, plate)
    small = font(OSW, 100, 500)                      # supplier line: one letter size for every slogan
    base = paint(base, fit_line(f"DPGS PLATES · {slogan()}", small, (300, 534, 980, 556), track=6), (34, 34, 38))
    base = paint(base, fit_line("BS AU 145e", small, (1010, 534, 1150, 556), track=4), (34, 34, 38))
    if OPTS["condition"] == "used":                  # a few light scuffs in the gloss
        from real import scratches
        sc = scratches(25, 31)
        a = np.asarray(base.convert("RGB"), np.float32)
        base = Image.fromarray((a * (1 - sc[..., None] * 0.22) + 255 * sc[..., None] * 0.22).clip(0, 255).astype(np.uint8))
    base = sheen(base, 0.12).convert("RGBA")
    beat = OPTS["condition"] == "beat"
    if beat:                                         # acrylic doesn't rust: scuffs, crazing, chips, grime instead
        base = acrylic_wear(base, main, plate)
        OPTS["condition"] = "used"
    try:
        out = finish(base, "none", bolts=(), wear=0.30 if beat else 0.10, letters=main)
    finally:
        if beat:
            OPTS["condition"] = "beat"
    pad = u(50)
    for x in (400, 970):                             # centred over the characters, clear of the band
        screw_cap(out, pad + u(x), pad + u(66), u(24), plate)
    return out


def acrylic_wear(base, main, plate):
    """Heavy wear for an acrylic plate: scuffs and crazing in the plastic, chipped letter faces showing the plate
    colour, a yellowed fade and road grime low down."""
    from real import scratches, crazing, _noise
    a = np.asarray(base.convert("RGB"), np.float32)
    sc = scratches(90, 21)
    a = a * (1 - sc[..., None] * 0.35) + np.array([255, 255, 255]) * (sc[..., None] * 0.35)
    cr = crazing(23, clusters=10)
    a = a * (1 - cr[..., None] * 0.3) + np.array([120, 110, 96]) * (cr[..., None] * 0.3)
    rimm = np.asarray(ImageChops.subtract(main, main.filter(ImageFilter.MinFilter(9))), np.float32) / 255
    chip = ((_noise(u(3), 24) > 0.82) * rimm).astype(np.float32)
    a = a * (1 - chip[..., None] * 0.8) + np.array(plate, np.float32) * (chip[..., None] * 0.8)
    a = a * (0.92 + 0.08 * _noise(u(40), 25, 6))[..., None] + np.array([6, 4, -8])   # uneven, slightly yellowed
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def uk_rear(text):
    return uk(text, (246, 196, 0))


def uk_front(text):
    return uk(text, (244, 244, 240))


def uk_classic(text):
    """Pre-'73 British: black pressed aluminium, raised silver characters, no band."""
    base = Image.new("RGB", (W, H), (22, 22, 24))
    from real3 import brushed
    br = np.asarray(brushed(0, 600), np.float32)
    base = Image.fromarray((np.asarray(base, np.float32) * 0.85 + (br - br.mean()) * 0.08 + 4).clip(0, 255).astype(np.uint8))
    main = name_mask(text, (140, 160, 1060, 470))
    hd = header("DONTPANICGANGERS", box=(380, 70, 820, 118), track=10)
    base = metal_on(base, main, "silver"); base = metal_on(base, hd, "silver")
    base = Image.composite(metal_field("silver"), base, rim_mask(14, 7, 24))
    return stamp(base, text, None, foot_col=(200, 200, 206), raised_extra=hd, stickers=None, wear=0.12, gloss=0.03)


# --- 2 DPGS crew -------------------------------------------------------------------------------------------
def certi(text):
    """Certi Rider blue, white letters, a faint tyre-tread pattern."""
    hi = tuple(min(255, int(c * 1.15) + 10) for c in CERTI); lo = tuple(int(c * 0.55) for c in CERTI)
    base = vgrad([(0, hi), (0.55, CERTI), (1, lo)])
    tr = Image.new("L", (W, H), 0); d = ImageDraw.Draw(tr)
    for x in range(-H, W + H, u(64)):                                           # chevron tread blocks
        for y in range(0, H, u(64)):
            d.polygon([(x, y), (x + u(26), y + u(32)), (x, y + u(64)), (x + u(14), y + u(64)), (x + u(40), y + u(32)), (x + u(14), y)], fill=255)
    base = tint(base, tr, (255, 255, 255), 0.06)
    hd = header("CERTI RIDER", box=(380, 64, 820, 122), track=14)
    base = paint(base, hd, (255, 255, 255))
    return stamp(base, text, (255, 255, 255), foot_col=(255, 255, 255), rim_col=(255, 255, 255), raised_extra=hd,
                 stickers=(((12, 40, 90), (255, 255, 255)), ((255, 255, 255), (20, 90, 170))), wear=0.10, gloss=0.08)


def logo_sticker(img, cx, cy, r):
    """The DPGS logo sticker: pink logo keyed off its black, on a round holo-silver disc."""
    lg = Image.open(LOGO).convert("RGB").resize((r * 2, r * 2), Image.LANCZOS)
    a = np.asarray(lg, np.float32); k = np.clip((a.max(axis=2) - 30) / 90, 0, 1)
    yy, xx = np.mgrid[0:r * 2, 0:r * 2].astype(np.float32); dd = np.hypot(xx - r, yy - r)
    foil = holo_field(r * 2, r * 2, seed=3) * 0.55 + 90
    rgb = foil * (1 - k[..., None]) + a * k[..., None]
    disc = np.clip(r * 0.86 - dd, 0, 1) * 255
    s = Image.fromarray(np.dstack([rgb, disc]).clip(0, 255).astype(np.uint8), "RGBA")
    ring = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((r * 0.14, r * 0.14, r * 1.86, r * 1.86), outline=(255, 255, 255, 230), width=max(2, r // 18))
    s.alpha_composite(ring)
    img.alpha_composite(s, (cx - r, cy - r))


def holo_field(w, h, seed=1):
    """Light silver holographic foil: pastel rainbow bands on a diagonal, with glitter."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (xx * 0.7 + yy) / (w * 0.55) + 0.08 * np.sin(yy / (w * 0.03) + xx / (w * 0.05))
    hue = (t % 1.0) * 2 * np.pi
    rgb = np.dstack([np.cos(hue), np.cos(hue - 2.09), np.cos(hue + 2.09)]) * 55 + 190
    rng = np.random.default_rng(seed)
    glit = (rng.random((h, w)) > 0.996).astype(np.float32)
    glit = np.asarray(Image.fromarray((glit * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    return np.clip(rgb + glit[..., None] * 70, 0, 255)


def holo_sticker(text):
    """Matches the holographic DPGS sticker: rainbow foil, black letters, the logo as the left sticker."""
    a = holo_field(W, H)
    diag = np.mgrid[0:H, 0:W][1].astype(np.float32) * 0.6 + np.mgrid[0:H, 0:W][0]
    a += (np.exp(-((diag - W * 0.5) / (W * 0.12)) ** 2) * 35)[..., None]       # where the light hits
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, (20, 20, 26))
    out = stamp(base, text, (16, 16, 22), foot_col=(20, 20, 26), rim_col=(30, 30, 36), raised_extra=hd,
                stickers=None, wear=0.05, gloss=0.10)
    logo_sticker(out, u(50) + u(84), u(50) + u(76), u(60))
    return out


# --- 3 night and neon ---------------------------------------------------------------------------------------
def night(text):
    """White reflective plate caught in a headlight at night: hot centre, beads, falling off into the dark."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    hot = np.exp(-(((xx - W * 0.46) / (W * 0.42)) ** 2 + ((yy - H * 0.52) / (H * 0.55)) ** 2))
    v = 28 + 230 * hot ** 0.9
    rgb = np.dstack([v * 0.97, v * 0.99, v * 1.03])
    cell = u(7)                                                                  # retroreflective bead grid
    bead = (np.sin(xx * np.pi / cell) * np.sin((yy + (xx // cell % 2) * cell / 2) * np.pi / cell)) ** 2
    rgb *= (0.94 + 0.08 * bead)[..., None]
    rgb += (np.exp(-(((xx - W * 0.46) / (W * 0.10)) ** 2 + ((yy - H * 0.5) / (H * 0.14)) ** 2)) * 20)[..., None]
    base = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, (20, 26, 60))
    out = stamp(base, text, (14, 18, 40), foot_col=(20, 26, 60), raised_extra=hd,
                stickers=(((40, 120, 220), (255, 255, 255)), ((238, 60, 110), (255, 255, 255))), wear=0.10, gloss=0.02)
    o = np.asarray(out, np.float32); pad = u(50)                                 # dim everything outside the beam
    fall = np.ones(o.shape[:2], np.float32); fall[pad:pad + H, pad:pad + W] = 0.35 + 0.65 * hot ** 0.6
    o[..., :3] *= fall[..., None]
    return Image.fromarray(o.clip(0, 255).astype(np.uint8), "RGBA")


def glow(base, mask, col, core=(255, 255, 255)):
    """Neon tube: soft wide glow, tighter glow, coloured tube, white-hot core."""
    for blur, k in ((u(36), 0.85), (u(14), 0.9), (u(5), 1.0)):
        g = mask.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: min(255, int(v * 2.2 * k)))
        base = ImageChops.add(base, Image.composite(Image.new("RGB", (W, H), col), Image.new("RGB", (W, H)), g))
    base = paint(base, mask, col)
    return paint(base, mask.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1)), core)


def neon(text):
    """Black plate, the name as a pink neon outline, the header in cyan neon."""
    base = vgrad([(0, (16, 12, 22)), (1, (8, 6, 12))])
    main = name_mask(text, (150, 180, 1050, 480))
    tube = ImageChops.subtract(main.filter(ImageFilter.MaxFilter(9)), main.filter(ImageFilter.MinFilter(9)))
    tube = tube.filter(ImageFilter.GaussianBlur(1.2))
    base = tint(base, main, (40, 14, 34), 0.8)                                  # dark glass inside the letters
    hd = header("DONTPANICGANGERS", box=(330, 66, 870, 120), track=8)
    pk = {"pink": (255, 60, 170), "cyan": (40, 214, 240), "lime": (130, 230, 50), "orange": (255, 140, 30),
          "purple": (150, 90, 240), "red": (255, 40, 60), "gold": (255, 200, 60)}.get(OPTS.get("ink") or "", (255, 50, 160))
    base = glow(base, tube, pk)
    base = glow(base, hd, (40, 214, 240))
    foot = text_mask(slogan(), font(OSW, 100, 500), (390, 524, 810, 562), max_stretch=1.5, track=8)
    base = glow(base, foot, (40, 214, 240))
    base = Image.composite(Image.new("RGB", (W, H), (60, 60, 66)), base, rim_mask(14, 5, 24))
    base = sheen(base, 0.03).convert("RGBA")
    return finish(base, "us", bolts=((175, 64), (1025, 64), (175, 536), (1025, 536)), wear=0.05, letters=main)


NEW = {"ukrear": uk_rear, "ukfront": uk_front, "ukclassic": uk_classic, "certi": certi, "holo": holo_sticker,
       "night": night, "neon": neon}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    OPTS.update(condition="clean")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "real11"
    out.mkdir(parents=True, exist_ok=True)
    for n, f in NEW.items():
        f(t).save(out / f"{n}.png"); print("ok", n)
