"""Batch 3 (2026-12-02): six member plates and three staff plates."""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from real import W, H, u, font, text_mask, emboss, apply_shade, rim_mask, sticker, finish, paint, sheen, grain, plate_shape, us_classic, HERE
from real2 import vgrad, tint, header, stamp, OSW
from real3 import brushed
from real4 import metal_on, metal_field, guilloche, ICON

# --- members ------------------------------------------------------------------------------------------------
def burgundy(text):
    return us_classic(text, plate=(92, 16, 34), ink=(242, 228, 200))


def racing_green(text):
    return us_classic(text, plate=(14, 62, 40), ink=(232, 192, 84))


def blackout(text):
    """Matte black plate, gloss black letters: you read it from the light on the edges."""
    base = Image.new("RGB", (W, H), (44, 44, 47))
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, (84, 84, 90))
    def gloss(img):  # gloss letters: a sky reflection across them and a lit top-left edge, so they read on matte
        y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
        refl = np.broadcast_to(np.exp(-((y - 0.40) / 0.05) ** 2) * 95 + np.exp(-((y - 0.62) / 0.12) ** 2) * 22, (H, W))
        from real import name_mask
        mk = name_mask(text, (140, 178, 1060, 486))
        m = np.asarray(mk, np.float32) / 255
        edge = np.asarray(ImageChops.subtract(mk, ImageChops.offset(mk, u(3), u(4))), np.float32) / 255   # top-left rims
        a = np.asarray(img, np.float32) + (refl * m)[..., None] + (edge * m * 85)[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))
    out = stamp(base, text, (10, 10, 12), foot_col=(84, 84, 90), rim_col=(14, 14, 16),
                stickers=(((34, 34, 38), (150, 150, 156), (60, 60, 66)), ((34, 34, 38), (190, 40, 50), (60, 60, 66))),
                wear=0.05, gloss=0.03, extra_after=gloss)
    return black_bolts(out)


def black_bolts(out):
    """Blacked-out hardware: darken the chrome bolt heads."""
    a = np.asarray(out, np.float32).copy(); pad = u(50)
    for bx, by in ((175, 64), (1025, 64), (175, 536), (1025, 536)):
        cx, cy, R = pad + u(bx), pad + u(by), u(30)
        y_, x_ = np.mgrid[cy - R:cy + R, cx - R:cx + R]
        disk = (np.hypot(x_ - cx, y_ - cy) < R * 0.98)[..., None]
        a[cy - R:cy + R, cx - R:cx + R, :3] = np.where(disk, a[cy - R:cy + R, cx - R:cx + R, :3] * 0.28, a[cy - R:cy + R, cx - R:cx + R, :3])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")


def pink(text):
    base = vgrad([(0, (238, 70, 150)), (0.6, (206, 40, 124)), (1, (170, 24, 104))])
    ch = Image.new("L", (W, H), 0); d = ImageDraw.Draw(ch)
    for i in range(-H, W + H, u(46)):  # faint chevrons
        d.line([(i, H), (i + H // 2, H // 2), (i, 0)], fill=255, width=u(10))
    base = tint(base, ch, (255, 120, 190), 0.10)
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, (255, 255, 255))
    return stamp(base, text, (255, 255, 255), foot_col=(255, 255, 255), rim_col=(255, 255, 255), raised_extra=hd,
                 stickers=(((40, 20, 60), (255, 255, 255)), ((250, 250, 250), (170, 24, 104))), wear=0.08, gloss=0.08)


def steel(text):
    """Bare galvanised steel, black-painted raised letters, scratches."""
    base = brushed(0, 600)
    a = np.asarray(base, np.float32) * 0.70 + 22
    rng = np.random.default_rng(12)
    spang = np.asarray(Image.fromarray((rng.random((H // 26, W // 26)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
                       .filter(ImageFilter.GaussianBlur(6)), np.float32)  # galvanised spangle patches
    a = a + ((spang - 128) / 128 * 10)[..., None]
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    s = Image.new("L", (W, H), 0); sd = ImageDraw.Draw(s); r = random.Random(6)
    for _ in range(40):
        x, y = r.randrange(W), r.randrange(H); L = r.randrange(u(30), u(200)); ang = r.uniform(-0.4, 0.4)
        sd.line((x, y, x + L * math.cos(ang), y + L * math.sin(ang)), fill=r.randrange(90, 200), width=1)
    base = tint(base, s, (250, 250, 252), 0.5)
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    base = paint(base, hd, (20, 20, 22))
    return stamp(base, text, (20, 20, 22), foot_col=(20, 20, 22), raised_extra=hd,
                 stickers=(((240, 120, 30), (20, 20, 20)), ((30, 110, 200), (255, 255, 255))), wear=0.22, gloss=0.05)


def paper_wear(paper):
    """Temp Tag condition: used = a fold and slight fade; beat = creases, coffee ring, water mark, faded ink, dog-ear."""
    from real import OPTS
    cond = OPTS["condition"]
    if cond == "clean":
        return paper
    a = np.asarray(paper, np.float32).copy(); rgb = a[..., :3]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    folds = [(0.5, 0.0, 0.5, 1.0)] if cond == "used" else [(0.5, 0.0, 0.48, 1.0), (0.0, 0.52, 1.0, 0.47), (0.0, 0.15, 0.3, 0.0)]
    for x0, y0, x1, y1 in folds:  # a crease = thin dark line with a lit edge beside it
        X0, Y0, X1, Y1 = x0 * W, y0 * H, x1 * W, y1 * H
        nx, ny = Y1 - Y0, -(X1 - X0); nl = math.hypot(nx, ny); d = ((xx - X0) * nx + (yy - Y0) * ny) / nl
        rgb *= (1 - 0.16 * np.exp(-(d / 1.6) ** 2))[..., None]
        rgb += (14 * np.exp(-((d - 4) / 3) ** 2))[..., None]
    if cond == "beat":
        rng = np.random.default_rng(7)
        cx, cy, R = W * 0.78, H * 0.3, u(105)                      # coffee ring
        r_ = np.hypot(xx - cx, yy - cy) / R
        ring = np.exp(-((r_ - 1) / 0.04) ** 2) * 0.5 + np.clip(1 - r_, 0, 1) * 0.08
        rgb = rgb * (1 - ring[..., None]) + np.array([150, 104, 60]) * ring[..., None]
        n = np.asarray(Image.fromarray((rng.random((H // 40, W // 40)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        tide = np.clip((yy / H - (0.78 + 0.08 * n)) * 6, 0, 1) * 0.22  # water damage along the bottom
        edge = np.exp(-(((yy / H - (0.78 + 0.08 * n)) * 60) ** 2)) * 0.25
        rgb = rgb * (1 - (tide + edge)[..., None]) + np.array([170, 150, 110]) * (tide + edge)[..., None]
        dark = rgb.mean(axis=2) < 120                               # faded ink
        rgb = np.where(dark[..., None], rgb * 0.75 + 255 * 0.25 * (0.6 + 0.4 * n[..., None]), rgb)
        rgb *= np.array([1.0, 0.98, 0.93])                          # yellowed paper
    a[..., :3] = rgb
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8), paper.mode)
    return out


def temp_tag(text):
    """A paper temporary plate taped into the frame: printed, not stamped."""
    paper = vgrad([(0, (250, 249, 244)), (1, (238, 236, 228))])
    d = ImageDraw.Draw(paper)
    d.rectangle((u(26), u(26), W - u(26), H - u(26)), outline=(30, 30, 30), width=u(3))
    d.text((W / 2, u(78)), "TEMPORARY", font=font(OSW, 66, 700), fill=(196, 22, 34), anchor="mm")
    d.text((u(60), u(120)), "DPGS DEALER #0069", font=font(OSW, 26, 500), fill=(40, 40, 40), anchor="lm")
    from real import OPTS
    d.text((W - u(60), u(120)), f"EXPIRES 12/31/{OPTS['year']}", font=font(OSW, 26, 600), fill=(40, 40, 40), anchor="rm")
    from real import name_mask
    main = name_mask(text, (120, 160, 1080, 430), 0.95)
    from real import ink_name
    from real import OPTS as _O
    if _O.get("ink") == "gold":   # printed paper can't be polished gold leaf: flat gold ink instead (2026-12-03)
        _O["ink"] = None; paper = paint(paper, main, (214, 162, 30)); _O["ink"] = "gold"
    else:
        paper = ink_name(paper, main, (24, 24, 26))
    big = text_mask(OPTS["year"], font(OSW, 300, 700), (900, 436, 1080, 540), max_stretch=1.0)  # the big faint year mark
    paper = tint(paper, big, (196, 22, 34), 0.18)
    d = ImageDraw.Draw(paper); r = random.Random(4); x = u(60)
    x = u(96)
    while x < u(560):  # barcode
        w = r.choice((2, 2, 3, 5)); d.rectangle((x, u(462), x + w, u(540)), fill=(24, 24, 24)); x += w + r.choice((2, 3, 4))
    d.text((u(96), u(556)), "DPGS-" + "".join(str(r.randrange(10)) for _ in range(10)), font=font(OSW, 22, 500), fill=(40, 40, 40), anchor="lm")
    d.text((u(620), u(530)), "NOT VALID WITHOUT DEALER STAMP", font=font(OSW, 16, 500), fill=(90, 90, 90), anchor="lm")
    from real import slogan
    paper = paint(paper, text_mask(slogan(), font(OSW, 100, 700), (620, 466, 880, 500), max_stretch=1.2, track=2), (196, 22, 34))
    d = ImageDraw.Draw(paper)
    paper = grain(paper.convert("RGBA"), 3)
    # a gentle curl: a little light and shade across the sheet
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]; x_ = np.linspace(0, 1, W, dtype=np.float32)[None, :]
    curl = 1 + 0.04 * np.sin(x_ * np.pi * 1.3) - 0.05 * y
    a = np.asarray(paper, np.float32); a[..., :3] *= curl[..., None]
    paper = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
    paper = paper_wear(paper)
    # tape at the corners
    for (cx, cy, ang) in ((u(30), u(30), -40), (W - u(30), u(30), 40), (u(30), H - u(30), 40), (W - u(30), H - u(30), -40)):
        t = Image.new("RGBA", (u(150), u(44)), (236, 228, 196, 165))
        td = ImageDraw.Draw(t)
        for i in range(0, t.width, 6):
            td.line((i, 0, i, t.height), fill=(255, 255, 255, 30))
        td.rectangle((0, 0, t.width - 1, t.height - 1), outline=(255, 255, 255, 90), width=2)
        t = t.rotate(ang, Image.BICUBIC, expand=True)
        paper.alpha_composite(t, (int(cx - t.width / 2), int(cy - t.height / 2)))
    pad = u(50)
    out = Image.new("RGBA", (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 120)); out.alpha_composite(sh, (pad + u(5), pad + u(10)))
    out = out.filter(ImageFilter.GaussianBlur(u(12)))
    rp = paper.rotate(-1.2, Image.BICUBIC, expand=True)
    out.alpha_composite(rp, (pad - (rp.width - W) // 2, pad - (rp.height - H) // 2))
    return out


# --- staff ------------------------------------------------------------------------------------------------------
def gold(text):
    """A polished gold plate with black letters."""
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    v = np.broadcast_to(np.where(y < 0.5, 1.02 - 0.5 * y, 0.62 - 0.2 * (y - 0.5)) + 0.22 * np.exp(-((y - 0.5) / 0.035) ** 2)
                        + 0.08 * np.exp(-((y - 0.12) / 0.06) ** 2), (H, W))
    base = Image.fromarray((v[..., None] * np.array([255, 208, 112])).clip(0, 255).astype(np.uint8))
    b = np.asarray(brushed(0, 600), np.float32) / 255
    a = np.asarray(base, np.float32) * (0.82 + 0.18 * b)
    base = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    hd = header("DPGS STAFF", box=(420, 62, 780, 124), track=12)
    base = paint(base, hd, (24, 18, 8))
    return stamp(base, text, (20, 16, 8), foot_col=(24, 18, 8), rim_col=(24, 18, 8), raised_extra=hd,
                 stickers=(((20, 16, 8), (240, 200, 100)), ((250, 250, 250), (20, 16, 8))), wear=0.04, gloss=0.05)


def black_gold(text):
    """Gloss black with a big faint gold crest; gold-leaf letters, header, rim."""
    base = vgrad([(0, (26, 24, 22)), (1, (10, 10, 10))])
    if ICON.exists():
        ic = Image.open(ICON).convert("L").resize((u(520), u(520)), Image.LANCZOS)
        m = Image.new("L", (W, H), 0); m.paste(ic, ((W - ic.width) // 2, (H - ic.height) // 2 + u(10)))
        base = tint(base, m, (200, 160, 70), 0.10)
    from real import slogan
    hd = header("DPGS STAFF", box=(420, 64, 780, 122), track=12)
    footm = text_mask(slogan(), font(OSW, 100, 600), (400, 532, 800, 576), max_stretch=1.6, track=12)
    from real import name_mask
    main = name_mask(text, (140, 178, 1060, 486))
    for mk in (hd, footm, main):
        base = metal_on(base, mk, "gold")
    base = Image.composite(metal_field("gold"), base, rim_mask(14, 7, 24))
    return stamp(base, text, None, foot=None, raised_extra=ImageChops.lighter(hd, footm),
                 stickers=(((200, 160, 70), (20, 16, 8)), ((24, 22, 20), (230, 190, 90))), wear=0.04, gloss=0.07)


def enforcement(text):
    """Police-style: white plate, blue/white checker bands top and bottom."""
    base = Image.new("RGB", (W, H), (246, 246, 244))
    d = ImageDraw.Draw(base); sq = u(22)
    for y0 in (u(140), u(500)):
        for i in range(W // sq + 1):
            for j in range(3):
                if (i + j) % 2 == 0:
                    d.rectangle((i * sq, y0 + j * sq, i * sq + sq - 1, y0 + j * sq + sq - 1), fill=(18, 44, 132))
    d.rectangle((0, 0, W, u(140)), fill=(18, 44, 132))
    hd = header("DPGS ENFORCEMENT", box=(330, 58, 870, 112), track=10)
    base = paint(base, hd, (255, 255, 255))
    from real3 import slogan_pill
    base = slogan_pill(base, (10, 24, 80), (255, 255, 255), 506, 562, border=(255, 255, 255))
    return stamp(base, text, (18, 30, 90), foot=None, main_box=(140, 222, 1060, 486),
                 stickers=(((250, 200, 40), (20, 20, 20)), ((255, 255, 255), (18, 44, 132))), wear=0.08, gloss=0.08)


MEMBERS = {"burgundy": burgundy, "racing-green": racing_green, "blackout": blackout, "pink": pink, "steel": steel, "temp-tag": temp_tag}
STAFF = {"gold": gold, "black-gold": black_gold, "enforcement": enforcement}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    allp = {**MEMBERS, **STAFF}
    only = sys.argv[2:] or list(allp)
    out = HERE / "real5"; out.mkdir(exist_ok=True)
    for n in only:
        allp[n](t).save(out / f"{n}.png")
    ims = [Image.open(out / f"{n}.png") for n in allp if (out / f"{n}.png").exists()]
    w = max(i.width for i in ims); h = max(i.height for i in ims); rows = math.ceil(len(ims) / 2)
    s = Image.new("RGB", (w * 2, h * rows), (49, 51, 56))
    for i, im in enumerate(ims):
        s.paste(im, ((i % 2) * w, (i // 2) * h), im)
    s.resize((w * 2 // 3, h * rows // 3), Image.LANCZOS).save(out / "sheet.png")
    print("ok", len(ims))
