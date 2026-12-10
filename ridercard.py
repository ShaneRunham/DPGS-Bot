"""/rider card (2026-12-01): the Rider Licence look (licence.py) with the member's DPGS stats and level badge
(the bottom row showed their /garage until the garage was cut, 2026-12-10)."""
import io
import math
from licence import BLACK, BOLD, DIM, F, H, ICON, INK, PINK, W, clean, glow, layer, tracked, tw
from PIL import Image, ImageDraw, ImageFilter
def background(accent):
    """Card body: a diagonal plum gradient with a soft glow behind the name, fine guilloche waves (as on the Rider
    Licence), a one-colour DPGS crest kept clear of the plate corner, film grain, a vignette and a thin inner border."""
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((xx / W) * 0.45 + (yy / H) * 0.55, 0, 1)
    top, bot = np.array([46, 14, 38], np.float32), np.array([14, 6, 14], np.float32)
    rgb = top + (bot - top) * t[..., None]
    glow = np.exp(-(((xx - 900) / 520) ** 2 + ((yy - 300) / 260) ** 2))       # soft light behind the name and stats
    rgb += glow[..., None] * np.array([34, 8, 22], np.float32)
    vig = 1 - 0.32 * np.clip(np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.7)), 0, 1) ** 2.4
    rgb *= vig[..., None]
    rgb += np.random.default_rng(7).normal(0, 2.2, (H, W, 1))                 # film grain
    grad = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("RGBA")
    waves = layer(); wd = ImageDraw.Draw(waves)
    for k in range(16):
        pts = [(x, 250 + k * 30 + 24 * math.sin(x / 74 + k * 0.55)) for x in range(0, W + 10, 8)]
        wd.line(pts, fill=accent + (17,), width=2)
    grad = Image.alpha_composite(grad, waves)
    crest = Image.open(ICON).convert("L").resize((560, 560), Image.LANCZOS)   # one colour, so it reads as a watermark
    tint = Image.new("RGBA", crest.size, accent + (0,)); tint.putalpha(crest.point(lambda v: int(v * 0.10)))
    grad.alpha_composite(tint, (W - 640, 110))
    d = ImageDraw.Draw(grad)
    d.rounded_rectangle((14, 110, W - 15, H - 15), radius=38, outline=accent + (46,), width=2)   # top edge hides under the band
    return grad


def rider_card(avatar, name, stats, bikes, since, plate=None, row="BADGE"):
    """plate: the member's /plate PNG (bytes) or None. With a plate it sits bottom-right, level with GARAGE, and
    the join date moves up into the header ("CREW FILE · SINCE NOV 2026")."""
    name = clean(name).upper(); accent = PINK
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad = background(accent)
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), radius=48, fill=255)
    card.paste(grad, (0, 0), mask)
    band = layer(); bd = ImageDraw.Draw(band)
    bd.rounded_rectangle((0, 0, W - 1, 150), radius=48, fill=accent + (255,)); bd.rectangle((0, 100, W - 1, 150), fill=accent + (255,))
    card = Image.alpha_composite(card, band); d = ImageDraw.Draw(card)
    si = Image.open(ICON).convert("RGBA").resize((104, 104), Image.LANCZOS); m = Image.new("L", (104, 104), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 103, 103), fill=255); si.putalpha(m); card.alpha_composite(si, (44, 23))
    tracked(d, (170, 30), "DONTPANICGANGERS!", F(BLACK, 46), (20, 0, 10), 4)
    tracked(d, (172, 88), "CREW FILE" + (f"  ·  SINCE {since}" if plate is not None else ""), F(BOLD, 30), (20, 0, 10, 200), 3)
    t = "RIDER PROFILE"; tracked(d, (W - 56 - tw(t, F(BLACK, 90), 5), 18), t, F(BLACK, 90), (20, 0, 10), 5)
    av = Image.open(io.BytesIO(avatar)).convert("RGBA").resize((420, 420), Image.LANCZOS)
    pm = Image.new("L", (420, 420), 0); ImageDraw.Draw(pm).rounded_rectangle((0, 0, 419, 419), radius=30, fill=255); av.putalpha(pm)
    frame = layer(); ImageDraw.Draw(frame).rounded_rectangle((52, 186, 480, 614), radius=34, outline=accent + (255,), width=6)
    card = Image.alpha_composite(card, glow(frame, (18, 6), (0.7, 0.9))); card.alpha_composite(av, (56, 190))
    card = Image.alpha_composite(card, frame); d = ImageDraw.Draw(card)
    x = 530; nf = 90
    while nf > 56 and tw(name, F(BLACK, nf), 3) > W - 80 - x: nf -= 2
    tracked(d, (x, 176), "NAME", F(BOLD, 28), DIM, 4); tracked(d, (x, 200), name, F(BLACK, nf), INK, 3)
    for k, (lab, val, col) in enumerate(stats):
        cx, cy = x + (k % 3) * 285, 318 + (k // 3) * 132
        tracked(d, (cx, cy), lab, F(BOLD, 26), DIM, 3); tracked(d, (cx, cy + 28), val, F(BLACK, 60), col, 2)
    tracked(d, (56, 650), row, F(BOLD, 28), DIM, 4)
    text, font = garage_line(bikes, (W - 56 - PLATE_W - 36 if plate is not None else W - 56) - 56)
    tracked(d, (56, 684 + (46 - font.size) // 2), text, font, INK, 2)
    tracked(d, (56, 770), "EARN YOUR SPOT", F(BLACK, 48), accent, 8)
    if plate is None:
        tracked(d, (W - 56 - tw(f"DPGS SINCE {since}", F(BOLD, 34), 3), 780), f"DPGS SINCE {since}", F(BOLD, 34), DIM, 3)
    else:
        card = place_plate(card, plate)
    out = io.BytesIO(); card.save(out, "PNG"); return out.getvalue()


PLATE_W, PLATE_TOP = 344, 640


def garage_line(bikes, maxw):
    """The garage row, kept clear of the plate (2026-12-04: long names ran under it and off the card): as many bikes
    as fit (text may shrink a little first), then "+N MORE"; one very long name ends in "…"."""
    if not bikes:
        return "", F(BLACK, 46)
    for n in range(len(bikes), 0, -1):
        text = "  ·  ".join(bikes[:n]) + (f"  ·  +{len(bikes) - n} MORE" if n < len(bikes) else "")
        for size in (46, 40):
            if tw(text, F(BLACK, size), 2) <= maxw:
                return text, F(BLACK, size)
    font, more = F(BLACK, 40), (f"  ·  +{len(bikes) - 1} MORE" if len(bikes) > 1 else "")
    name = bikes[0]
    while name and tw(name + "…" + more, font, 2) > maxw:
        name = name[:-1]
    return name.rstrip() + "…" + more, font


def place_plate(card, plate_png):
    """The plate, trimmed to its own edges, right-aligned to the card margin, level with the GARAGE row, soft shadow."""
    p = Image.open(io.BytesIO(plate_png)).convert("RGBA")
    a = p.getchannel("A").point(lambda v: 255 if v > 200 else 0)   # the plate itself, not its baked-in shadow
    p = p.crop(a.getbbox())
    p = p.resize((PLATE_W, round(p.height * PLATE_W / p.width)), Image.LANCZOS)
    x, y = W - 56 - PLATE_W, PLATE_TOP
    sh = layer()
    s = Image.new("RGBA", p.size, (0, 0, 0, 0)); s.putalpha(p.getchannel("A").point(lambda v: v * 150 // 255))
    sh.alpha_composite(s, (x + 4, y + 10))
    card = Image.alpha_composite(card, sh.filter(ImageFilter.GaussianBlur(12)))
    halo = layer()  # a faint light edge so dark plates (Blackout, Classic Black) don't sink into the dark card
    e = Image.new("RGBA", p.size, (255, 255, 255, 0)); e.putalpha(p.getchannel("A"))
    halo.alpha_composite(e, (x, y))
    edge = halo.getchannel("A").filter(ImageFilter.MaxFilter(7))
    ring = Image.new("RGBA", card.size, (255, 236, 246, 0)); ring.putalpha(edge.point(lambda v: v * 70 // 255))
    card = Image.alpha_composite(card, ring.filter(ImageFilter.GaussianBlur(3)))
    card.alpha_composite(p, (x, y))
    return card
