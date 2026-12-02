"""Staff-only plates, refined (2026-12-02): Staff (role colours), Impound, City Night touch-ups. Carbon is in real3."""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont
from real import W, H, u, font, text_mask, emboss, apply_shade, rim_mask, sticker, finish, paint, sheen, grain, HERE
from real2 import vgrad, tint, header, stamp, OSW, BOLTS
import real3

ICON = Path(__file__).resolve().parent.parent / "assets" / "server_icon.png"
ROLES = {  # role: (plate colour, footer). Palette "C" from 2026-11-30.
    "staff": ((139, 92, 246), "STAFF"),
    "founder": ((255, 30, 84), "FOUNDER"),
    "owner": ((62, 230, 224), "OWNER"),
    "coowner": ((255, 194, 61), "CO-OWNER"),
    "higherups": ((74, 222, 128), "HIGHER UPS"),
}


def metal_field(kind="gold", span=(0, None)):
    """Polished metal colour field: a horizon reflection running over rows span[0]..span[1]."""
    y0, y1 = span[0], span[1] if span[1] is not None else H
    y = np.clip((np.arange(H, dtype=np.float32)[:, None] - y0) / max(1, y1 - y0), 0, 1)
    v = np.where(y < 0.5, 1.0 - 0.4 * y, 0.62 - 0.25 * (y - 0.5)) + 0.2 * np.exp(-((y - 0.5) / 0.05) ** 2)
    v = np.broadcast_to(v, (H, W))
    tone = np.array([255, 214, 120]) if kind == "gold" else np.array([236, 238, 244])
    return Image.fromarray((v[..., None] * tone).clip(0, 255).astype(np.uint8))


def metal_on(base, mask, kind):
    bb = mask.getbbox()
    return Image.composite(metal_field(kind, (bb[1], bb[3]) if bb else (0, H)), base, mask)


def guilloche(colour, seed=1):
    """Banknote-style security pattern: interfering sine waves as fine lines."""
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    for k in range(18):
        ph = k * 0.35; amp = u(26) + k * u(1.2); pts = []
        for x in range(0, W + 8, 8):
            y = H / 2 + math.sin(x / u(70) + ph) * amp + math.sin(x / u(23) - ph * 2) * u(10) + (k - 9) * u(26)
            pts.append((x, y))
        d.line(pts, fill=255, width=1)
    return m


def staff(text, role="staff"):
    colour, foot = ROLES[role]
    c = np.array(colour, np.float32)
    lum = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
    deep = 0.30 if lum > 0.6 else 0.42                         # bright roles (cyan, gold, green) go deeper
    base = vgrad([(0, tuple((c * (deep + 0.14)).astype(int))), (0.55, tuple((c * deep).astype(int))), (1, tuple((c * (deep - 0.14)).astype(int)))])
    base = tint(base, guilloche(colour), tuple(int(min(255, v * 0.8 + 60)) for v in colour), 0.16)
    if ICON.exists():  # faint crest behind the name
        ic = Image.open(ICON).convert("L").resize((u(380), u(380)), Image.LANCZOS)
        m = Image.new("L", (W, H), 0); m.paste(ic, ((W - ic.width) // 2, (H - ic.height) // 2 + u(20)))
        base = tint(base, m, (255, 255, 255), 0.07)
    accent = "silver" if role == "coowner" else "gold"         # gold on a gold plate would vanish
    hd = header("DONTPANICGANGERS", box=(330, 64, 870, 122), track=8)
    footm = text_mask(foot, font(OSW, 100, 600), (430, 532, 770, 576), max_stretch=1.6, track=14)
    rim = rim_mask(14, 7, 24)
    for mk in (hd, footm):
        base = metal_on(base, mk, accent)
    base = Image.composite(metal_field(accent), base, rim)
    raised_extra = ImageChops.lighter(hd, footm)
    return stamp(base, text, (250, 250, 252), foot=None, raised_extra=raised_extra,
                 stickers=(((246, 200, 70), (30, 20, 10)) if accent == "gold" else ((230, 232, 238), (30, 30, 40)),
                           ((250, 250, 252), tuple(int(v * 0.35) for v in colour))), wear=0.06, gloss=0.08)


def impound(text):
    base = Image.new("RGB", (W, H), (234, 232, 224))
    hd = header("DONTPANICGANGERS", box=(330, 66, 870, 124), track=8)
    base = paint(base, hd, (44, 44, 48))

    def dirty(img):
        """Road spray: soft streaky grime rising from the bottom, flecks, a water mark."""
        rng = np.random.default_rng(9)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cols = np.asarray(Image.fromarray((rng.random((1, W // 10)) * 255).astype(np.uint8)).resize((W, 1), Image.BICUBIC), np.float32)[0] / 255
        reach = 0.55 + 0.25 * cols                                   # streak height varies across the plate
        g = np.clip((yy / H - (1 - reach * 0.55)) / (reach * 0.55), 0, 1) ** 1.8
        blot = np.asarray(Image.fromarray((rng.random((H // 40, W // 40)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
                          .filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
        g = g * (0.35 + 0.65 * blot) * 0.55
        fleck = (rng.random((H, W)) > 0.9985).astype(np.float32)
        fleck = np.asarray(Image.fromarray((fleck * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
        g = np.clip(g + fleck * 0.5 * (yy / H), 0, 0.8)
        a = np.asarray(img, np.float32); a = a * (1 - g[..., None]) + np.array([92, 78, 60]) * g[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    def stamp_ink(img):
        s = Image.new("L", (u(1300), u(340)), 0); d = ImageDraw.Draw(s)
        d.rounded_rectangle((u(30), u(30), u(1270), u(310)), u(24), outline=255, width=u(16))
        f = font(OSW, 210, 700)
        bb = d.textbbox((0, 0), "IMPOUNDED", font=f)
        d.text(((s.width - (bb[2] - bb[0])) / 2 - bb[0], (s.height - (bb[3] - bb[1])) / 2 - bb[1]), "IMPOUNDED", font=f, fill=255)
        rng = np.random.default_rng(5)
        big = np.asarray(Image.fromarray((rng.random((s.height // 30, s.width // 30)) * 255).astype(np.uint8)).resize(s.size, Image.BICUBIC), np.float32) / 255
        small = rng.random((s.height, s.width)).astype(np.float32)
        ink = np.clip(0.55 + 0.7 * big - 0.25, 0, 1) * (small > 0.12)            # patchy pressure + pinholes
        edge = np.asarray(Image.fromarray(np.asarray(s)).filter(ImageFilter.MinFilter(3)), np.float32)
        a = np.asarray(s, np.float32) * ink * 0.85 + (np.asarray(s, np.float32) - edge) * 0.15 * ink  # ink pools at edges
        st = Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
        st = st.rotate(-4, Image.BICUBIC, expand=True); st = st.resize((int(st.width * 0.52), int(st.height * 0.52)), Image.LANCZOS)
        m = Image.new("L", (W, H), 0); m.paste(st, ((W - st.width) // 2, u(388)))
        return tint(dirty(img), m, (184, 22, 30), 0.92)

    out = stamp(base, text, (42, 42, 46), foot=None, main_box=(180, 164, 1020, 394), wear=0.3, gloss=0.03,
                stickers=(((150, 150, 150), (255, 255, 255)), ((150, 150, 150), (255, 255, 255))), extra_after=stamp_ink)
    # a yellow impound-lot tag cable-tied to the top-right bolt, hanging over the edge
    tag = Image.new("RGBA", (u(170), u(250)), (0, 0, 0, 0)); td = ImageDraw.Draw(tag)
    td.polygon([(u(30), 0), (u(140), 0), (u(170), u(30)), (u(170), u(250)), (0, u(250)), (0, u(30))], fill=(246, 206, 46, 255))
    td.ellipse((u(72), u(14), u(98), u(40)), fill=(0, 0, 0, 0))
    td.ellipse((u(66), u(8), u(104), u(46)), outline=(200, 200, 200, 255), width=u(4))
    tf, sf = font(OSW, 40, 700), font(OSW, 22, 500)
    td.text((u(85), u(78)), "IMPOUND", font=tf, fill=(30, 30, 30), anchor="mm")
    td.text((u(85), u(116)), "DPGS LOT", font=sf, fill=(30, 30, 30), anchor="mm")
    td.line((u(20), u(140), u(150), u(140)), fill=(30, 30, 30), width=2)
    td.text((u(85), u(168)), "No. 0069", font=sf, fill=(30, 30, 30), anchor="mm")
    td.text((u(85), u(206)), "DO NOT", font=sf, fill=(170, 20, 20), anchor="mm")
    td.text((u(85), u(232)), "RELEASE", font=sf, fill=(170, 20, 20), anchor="mm")
    tag = grain(tag, 4, seed=7).rotate(-7, Image.BICUBIC, expand=True)
    sh = Image.new("RGBA", tag.size, (0, 0, 0, 0)); sh.putalpha(tag.getchannel("A").point(lambda v: v // 2))
    pad = u(50)
    big = Image.new("RGBA", (out.width, out.height + u(200)), (0, 0, 0, 0)); big.alpha_composite(out, (0, 0))
    tx, ty = pad + u(1025) - tag.width // 2 + u(6), pad + u(536) - u(24)
    big.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (tx + 8, ty + 12))
    big.alpha_composite(tag, (tx, ty))
    from real import bolt  # re-seat the bolt over the tag's hole so the tag hangs from it
    fake = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bolt(fake, 1025, 536)
    big.alpha_composite(fake, (pad, pad))
    return big


def city(text):
    """City Night plus a crescent moon and soft glow round the lit windows."""
    img = real3.city(text)
    pad = u(50)
    moon = Image.new("RGBA", (u(70), u(70)), (0, 0, 0, 0)); md = ImageDraw.Draw(moon)
    md.ellipse((0, 0, u(46), u(46)), fill=(255, 246, 220, 235)); md.ellipse((u(14), -u(6), u(60), u(40)), fill=(0, 0, 0, 0))
    m2 = Image.new("RGBA", moon.size, (0, 0, 0, 0)); m2.paste(moon, (0, 0))
    c = Image.new("L", moon.size, 0); ImageDraw.Draw(c).ellipse((0, 0, u(46), u(46)), fill=255)
    cut = Image.new("L", moon.size, 0); ImageDraw.Draw(cut).ellipse((u(14), -u(6), u(60), u(40)), fill=255)
    a = ImageChops.subtract(c, cut)
    moon = Image.new("RGBA", moon.size, (255, 244, 214, 255)); moon.putalpha(a)
    glow = moon.filter(ImageFilter.GaussianBlur(8))
    x, y = pad + u(250), pad + u(18)
    img.alpha_composite(glow, (x, y)); img.alpha_composite(moon, (x, y))
    return img


STAFF_SET = {"carbon": real3.carbon, "city": city, "staff": staff, "impound": impound}

if __name__ == "__main__":
    t = sys.argv[1] if len(sys.argv) > 1 else "BLACKI"
    only = sys.argv[2:] or list(STAFF_SET) + ["roles"]
    out = HERE / "real4"; out.mkdir(exist_ok=True)
    for n in only:
        if n == "roles":
            for r in ROLES:
                staff(t, r).save(out / f"role-{r}.png")
        else:
            STAFF_SET[n](t).save(out / f"{n}.png")
    print("ok")
