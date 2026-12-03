"""Batch (preview 2026-12-03, not in /plate yet): motorbike plates and the trade plate.
Bike plates are squarer than the rest, drawn on the usual W x H canvas with their own outline (the wall crops to the
plate and fits taller plates, like Impound's tag)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import real
from real import W, H, u, font, text_mask, name_mask, ink_name, sheen, paint, emboss, apply_shade, grain, OPTS, slogan, sticker, bolt
from real2 import OSW
from real11 import CW, cw_mask, raised_4d, screw_cap, fit_line, union_flag, acrylic_wear


def shape(box, r=30):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle([u(v) for v in box], u(r), fill=255)
    return m


def outline(box, inset, width, r=22):
    x0, y0, x1, y1 = box
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle([u(x0 + inset), u(y0 + inset), u(x1 - inset), u(y1 - inset)], u(r), outline=255,
                                        width=u(width))
    return m


def finish_shape(face, outline_mask, letters, plate):
    """Like real.finish, for a plate that isn't full-canvas: condition, grain, a light top edge, soft drop shadow."""
    cond = OPTS["condition"]
    if cond == "beat":
        face = acrylic_wear(face, letters, plate)
    elif cond == "used":
        sc = real.scratches(25, 31)
        a = np.asarray(face.convert("RGB"), np.float32)
        face = Image.fromarray((a * (1 - sc[..., None] * 0.22) + 255 * sc[..., None] * 0.22).clip(0, 255).astype(np.uint8))
    else:
        face = sheen(face.convert("RGB"), 0.04)
    face = grain(face.convert("RGBA"), 4)
    bb = outline_mask.getbbox()
    fl = Image.new("L", (W, H), 0)
    ImageDraw.Draw(fl).rounded_rectangle((bb[0] + 1, bb[1] + 1, bb[2] - 2, bb[3] - 2), u(30), outline=255, width=u(3))
    fl = ImageChops.multiply(fl, Image.linear_gradient("L").rotate(180).resize((W, H)))
    face = Image.composite(Image.new("RGBA", (W, H), (255, 255, 255, 255)), face, fl.point(lambda v: v // 3))
    face.putalpha(outline_mask)
    pad = u(50)
    out = Image.new("RGBA", (W + pad * 2, H + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 150)); sh.putalpha(outline_mask.point(lambda v: v * 150 // 255))
    out.alpha_composite(sh, (pad + u(6), pad + u(14)))
    out = out.filter(ImageFilter.GaussianBlur(u(14)))
    out.alpha_composite(face, (pad, pad))
    return out


def two_lines(text):
    t = text.strip()
    if " " in t:
        a, b = t.split(" ", 1)
        return a, b.strip()
    if len(t) <= 3:
        return t, ""
    k = (len(t) + 1) // 2
    return t[:k], t[k:]


# --- 1a UK motorbike plate: yellow, two lines, 4D, UK band ---------------------------------------------------
def uk_bike(text):
    box = (214, 0, 986, 600)                                         # 9 x 7 inch shape
    plate = (246, 196, 0)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    base = Image.fromarray((np.full((H, W, 3), plate, np.float32) * (1.02 - 0.05 * yy)[..., None]).clip(0, 255).astype(np.uint8))
    d = ImageDraw.Draw(base)
    d.rectangle((u(214), 0, u(318), H), fill=(0, 51, 153))
    fl = union_flag(u(72)); base.paste(fl, (u(268) - fl.width // 2, u(214)))
    base = paint(base, text_mask("UK", font(CW, 200), (236, 268, 300, 334), max_stretch=1.0), (255, 255, 255))
    base = paint(base, outline(box, 12, 6), (16, 16, 18))
    a, b = two_lines(text)
    if b:
        main = ImageChops.lighter(cw_mask(a, (356, 86, 930, 266), cap=180), cw_mask(b, (356, 330, 930, 510), cap=180))   # clear of the border
    else:
        main = cw_mask(a, (356, 170, 930, 420), cap=230)
    base = raised_4d(base, main, plate)
    base = paint(base, fit_line(f"DPGS PLATES · {slogan()}", font(OSW, 100, 500), (340, 544, 946, 564), track=5), (34, 34, 38))
    out = finish_shape(base, shape(box), main, plate)
    pad = u(50)
    for x in (352, 936):                                              # top corners, clear of any name
        screw_cap(out, pad + u(x), pad + u(46), u(17), plate)
    return out


# --- 1b US motorcycle plate: small 7 x 4, embossed, black and gold ---------------------------------------------
def us_bike(text):
    box = (110, 20, 1090, 580)
    plate, ink = (18, 18, 20), (242, 196, 40)
    base = Image.new("RGB", (W, H), plate)
    rim = outline(box, 14, 8)
    head = text_mask("MOTORCYCLE", font(OSW, 120, 600), (400, 52, 800, 106), max_stretch=1.4, track=10)
    main = name_mask(text, (170, 132, 1030, 454))
    foot = text_mask(slogan(), font(OSW, 100, 500), (400, 480, 800, 520), max_stretch=1.4, track=8)
    raised = ImageChops.lighter(ImageChops.lighter(head, main), ImageChops.lighter(rim, foot))
    base = paint(base, raised, ink)
    base = ink_name(base, main, ink)
    base = apply_shade(base, emboss(raised, 10, 2.2), 140, 150, mask=raised)
    base = sheen(base, 0.05).convert("RGBA")
    sticker(base, 140, 48, 76, 60, (40, 120, 220), (255, 255, 255), OPTS["month"], "DPGS")
    sticker(base, 984, 48, 76, 60, (238, 60, 110), (255, 255, 255), OPTS["year"], "0069")
    out = finish_shape(base.convert("RGB"), shape(box), main, plate)

    for x in (300, 900):
        bolt(out, 50 + x, 50 + 76)          # design units; the canvas has a 50-unit shadow margin
    return out


# --- 3 Trade plate: UK trade plates are red on white -----------------------------------------------------------
def bulldog_clip(img, cx, top, k=1.0):
    """Black bulldog clip gripping the top edge: curved steel jaw with a lit rolled edge and a hinge line, and its two
    folded wire handles in bright steel."""
    s = 4; w, h = int(u(112) * k) * s, int(u(104) * k) * s
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    body_top, body_bot = h * 0.42, h * 0.98
    inset = (yy - body_top) / (body_bot - body_top) * w * 0.05            # sides taper slightly towards the bite
    inside = (yy >= body_top) & (yy <= body_bot) & (xx >= w * 0.06 + inset) & (xx <= w * 0.94 - inset)
    t = np.clip((yy - body_top) / (body_bot - body_top), 0, 1)
    shade = 18 + 34 * np.exp(-((t - 0.16) / 0.07) ** 2) + 10 * (1 - t)  # rolled edge catching the light near the top
    shade += 10 * np.exp(-((t - 0.62) / 0.03) ** 2)                      # the hinge line
    side = np.clip(1 - np.abs(xx - w / 2) / (w * 0.44), 0, 1) ** 0.4     # curved jaw: darker at the sides
    v = shade * (0.55 + 0.45 * side)
    rgba = np.zeros((h, w, 4), np.float32)
    rgba[..., 0] = v; rgba[..., 1] = v; rgba[..., 2] = v * 1.05; rgba[..., 3] = inside * 255
    lay = Image.fromarray(rgba.clip(0, 255).astype(np.uint8), "RGBA"); d = ImageDraw.Draw(lay)
    for side_ in (-1, 1):                                                 # wire handles, folded up and back
        x0 = w / 2 + side_ * w * 0.30
        pts = [(x0, body_top + 6 * s), (x0 + side_ * w * 0.02, h * 0.06), (w / 2 + side_ * w * 0.06, h * 0.03)]
        d.line(pts, fill=(120, 122, 128, 255), width=7 * s, joint="curve")
        d.line([(p[0] - 2 * s, p[1]) for p in pts], fill=(225, 228, 234, 255), width=3 * s, joint="curve")
    d.line([(w / 2 - w * 0.06, h * 0.03), (w / 2 + w * 0.06, h * 0.03)], fill=(200, 202, 208, 255), width=6 * s)
    lay = lay.resize((w // s, h // s), Image.LANCZOS)
    shd = Image.new("RGBA", lay.size, (0, 0, 0, 0)); shd.putalpha(lay.getchannel("A").point(lambda v: v // 2))
    x, y = int(cx - lay.width / 2), int(top - lay.height * 0.55)
    img.alpha_composite(shd.filter(ImageFilter.GaussianBlur(u(5))), (x + u(5), y + u(9)))
    img.alpha_composite(lay, (x, y))


def trade(text, rank=None):
    plate, red = (246, 246, 242), (196, 18, 32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    base = Image.fromarray((np.full((H, W, 3), plate, np.float32) * (1.02 - 0.05 * yy)[..., None]).clip(0, 255).astype(np.uint8))
    ImageDraw.Draw(base).rectangle((0, 0, u(170), H), fill=red)
    for i, ch in enumerate("TRADE"):                                     # stacked down the band
        y = 92 + i * 86
        base = paint(base, text_mask(ch, font(CW, 200), (55, y, 115, y + 70), max_stretch=1.0), (255, 255, 255))
    base = paint(base, real.rim_mask(12, 6, 24), red)
    main = cw_mask(text, (245, 168, 1130, 452))
    base = raised_4d(base, main, plate, face=red)
    small = font(OSW, 100, 500)
    base = paint(base, fit_line(f"DPGS TRADES · {slogan()}", small, (260, 534, 860, 556), track=6), red)
    base = paint(base, fit_line(rank or "LICENCE No. 0069", small, (880, 534, 1150, 556), track=4), red)
    base = sheen(base, 0.12).convert("RGBA")
    beat = OPTS["condition"] == "beat"
    if beat:                                                               # acrylic, like the UK plates: scuffs, not rust
        base = acrylic_wear(base, main, plate); OPTS["condition"] = "used"
    try:
        out = real.finish(base, "none", bolts=(), wear=0.30 if beat else 0.10, letters=main)
    finally:
        if beat:
            OPTS["condition"] = "beat"
    pad = u(50)
    for x in (400, 970):
        bulldog_clip(out, pad + u(x), pad + u(4), k=0.8)
    return out


NEW = {"ukbike": uk_bike, "usbike": us_bike, "trade": trade}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    OPTS.update(condition="clean")
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else real.HERE / "real12"
    out.mkdir(parents=True, exist_ok=True)
    for n, f in NEW.items():
        f(t).save(out / f"{n}.png"); print("ok", n)
