"""Plate wall image (2026-12-02, design approved by Shane in previews). plates.py runs it as its own program:
`python -m platekit.wall` with JSON on stdin {title, sub, accent: "staff"|"riders", updated, items: [[png path, name,
role or null], ...]} and a JPEG on stdout."""
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FD = str(Path(__file__).resolve().parent / "fonts") + "/"
ICON = str(Path(__file__).resolve().parent.parent / "assets" / "server_icon.png")

PINK, GOLD = (255, 40, 110), (246, 200, 70)
ROLE_COL = {"IMPOUNDED": (230, 50, 50), "FOUNDER": (255, 30, 84), "OWNER": (62, 230, 224), "CO-OWNER": (255, 194, 61), "STAFF": (139, 92, 246), "HIGHER UPS": (74, 222, 128)}
def F(sz, wt=600):
    f = ImageFont.truetype(FD + "Oswald[wght].ttf", sz); f.set_variation_by_axes([wt]); return f

def background(W, H, accent):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((xx / W) * 0.4 + (yy / H) * 0.6, 0, 1)
    rgb = np.array([40, 14, 36], np.float32) + (np.array([14, 6, 14], np.float32) - np.array([40, 14, 36], np.float32)) * t[..., None]
    rgb += np.exp(-(((xx - W * 0.5) / (W * 0.6)) ** 2 + ((yy - 90) / 260) ** 2))[..., None] * np.array([30, 8, 20])
    rgb += np.random.default_rng(3).normal(0, 2, (H, W, 1))
    im = Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).convert("RGBA")
    waves = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(waves)
    for k in range(int(H / 34)):
        d.line([(x, 160 + k * 34 + 22 * math.sin(x / 80 + k * 0.5)) for x in range(0, W + 8, 8)], fill=accent + (12,), width=2)
    return Image.alpha_composite(im, waves)

def glass(s, box, r, fill, outline, width=2):
    """A rounded shape with a see-through fill, blended properly onto s."""
    lay = Image.new("RGBA", s.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle(box, r, fill=fill, outline=outline, width=width)
    return Image.alpha_composite(s, lay)


def crop_plate(f, w):
    im = Image.open(f).convert("RGBA"); a = im.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    im = im.crop(a.getbbox()); return im.resize((w, w * im.height // im.width), Image.LANCZOS)


def wall(title, sub, accent, items, updated, cols=3):
    tw, g, pad = 520, 26, 40
    ph = (tw - 36) // 2                     # one box for every plate (car plates are 2:1), whatever is first
    tile_h = 18 + ph + 74
    rows = max(1, (len(items) + cols - 1) // cols)
    W = cols * tw + (cols - 1) * g + 2 * pad; H = 150 + rows * (tile_h + g) + pad - g + 50
    s = background(W, H, accent); d = ImageDraw.Draw(s)
    # header band
    d.rectangle((0, 0, W, 8), fill=accent + (255,))
    ic = Image.open(ICON).convert("RGBA").resize((84, 84), Image.LANCZOS)
    m = Image.new("L", (84, 84), 0); ImageDraw.Draw(m).ellipse((0, 0, 83, 83), fill=255); ic.putalpha(m)
    s.alpha_composite(ic, (pad, 36))
    d.text((pad + 104, 58), "DONTPANICGANGERS · PLATE WALL", font=F(26, 500), fill=(200, 190, 205), anchor="lm")
    d.text((pad + 102, 98), title, font=F(54, 700), fill=accent, anchor="lm")
    d.line((pad, 138, W - pad, 138), fill=accent + (90,), width=2)
    pill = sub; pw = d.textlength(pill, font=F(28, 600)) + 44
    s = glass(s, (W - pad - pw, 56, W - pad, 100), 22, accent + (40,), accent + (200,)); d = ImageDraw.Draw(s)
    d.text((W - pad - pw / 2, 78), pill, font=F(28, 600), fill=(245, 240, 248), anchor="mm")
    for i, (f, who, role) in enumerate(items):
        row_n = min(cols, len(items) - (i // cols) * cols)            # tiles in this row: centre a short last row
        x = pad + (W - 2 * pad - (row_n * tw + (row_n - 1) * g)) // 2 + (i % cols) * (tw + g)
        y = 150 + (i // cols) * (tile_h + g)
        rc = ROLE_COL.get(role) if role else None
        s = glass(s, (x, y, x + tw - 1, y + tile_h - 1), 24, (255, 255, 255, 12), (rc + (140,)) if rc else (255, 255, 255, 34))
        im = crop_plate(f, tw - 36)
        if im.height > ph:                                    # taller (Impound's tag, bike plates, clips): fit the same box
            im = im.resize((im.width * ph // im.height, ph), Image.LANCZOS)
        ox, oy = (tw - 36 - im.width) // 2, (ph - im.height) // 2   # centred in the box
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").point(lambda v: v * 140 // 255))
        lay = Image.new("RGBA", s.size, (0, 0, 0, 0)); lay.alpha_composite(sh, (x + 22 + ox, y + 26 + oy)); s = Image.alpha_composite(s, lay.filter(ImageFilter.GaussianBlur(10)))
        s.alpha_composite(im, (x + 18 + ox, y + 18 + oy)); d = ImageDraw.Draw(s)
        ny = y + 18 + ph + 34
        nf = F(38, 600)
        name = who
        while d.textlength(name, font=nf) > tw - 40 and len(name) > 3: name = name[:-2] + "…"
        if role:
            col = ROLE_COL.get(role, accent)
            rw = d.textlength(role, font=F(20, 600)) + 26
            nw = d.textlength(name, font=nf)
            total = nw + 14 + rw; sx = x + (tw - total) / 2
            d.text((sx, ny), name, font=nf, fill=(240, 236, 245), anchor="lm")
            cx = sx + nw + 14
            s = glass(s, (cx, ny - 16, cx + rw, ny + 16), 16, col + (50,), col + (230,)); d = ImageDraw.Draw(s)
            d.text((cx + rw / 2, ny), role, font=F(20, 600), fill=col, anchor="mm")
        else:
            d.text((x + tw / 2, ny), name, font=nf, fill=(240, 236, 245), anchor="mm")
    if not items:   # empty state
        s = glass(s, (pad, 150, W - pad, 150 + tile_h), 24, (255, 255, 255, 10), (255, 255, 255, 40)); d = ImageDraw.Draw(s)
        d.text((W / 2, 150 + tile_h / 2 - 22), "No plates yet", font=F(52, 700), fill=(235, 230, 242), anchor="mm")
        d.text((W / 2, 150 + tile_h / 2 + 34), "Be the first: /plate in #bot-cmds", font=F(32, 500), fill=accent, anchor="mm")
    d.text((pad, H - 30), "Get yours: tap Make my plate at the bottom of this channel", font=F(24, 500), fill=(160, 150, 170), anchor="lm")
    d.text((W - pad, H - 30), f"Updated {updated}", font=F(24, 500), fill=(130, 120, 140), anchor="rm")
    buf = io.BytesIO(); s.convert("RGB").save(buf, "JPEG", quality=88); return buf.getvalue()


if __name__ == "__main__":
    spec = json.load(sys.stdin)
    accent = GOLD if spec["accent"] == "staff" else PINK
    sys.stdout.buffer.write(wall(spec["title"], spec["sub"], accent, [tuple(i) for i in spec["items"]], spec["updated"]))
