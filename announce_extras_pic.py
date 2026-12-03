import sys, io; sys.path.insert(0, '.')  # run from platekit/: announce_extras_pic.py OUT.png ["OUT NOW"]
"""Picture for the plate add-ons (Mon 7 Dec 2026): same layout as announce_pic.py, plates drawn through render.py."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import render
def r(**spec):
    base = {"font": "classic", "slogan": None, "condition": "clean", "month": "DEC", "year": "26", "ink": None, "rank": None}
    return Image.open(io.BytesIO(render.render({**base, **spec}, width=1600))).convert("RGBA")
items = [("Chrome Letters", r(text="CHROME", style="classic", finish="chrome")),
         ("Neon", r(text="NEON", style="classic", finish="neon-pink")),
         ("Glow In The Dark", r(text="GLOW", style="classic", finish="glow-green", lights="off")),
         ("Frames & Stickers", r(text="FRAMED", style="navy", frame="dealerchrome", sticker="logo")),
         ("Camo", r(text="CAMO", style="camowood", font="stencil")),
         ("Diamond Plate", r(text="TREAD", style="diamond", font="graffiti"))]
OUT = sys.argv[1]
W, cols, tw, th, rowh = 2400, 3, 720, 380, 440
PINK = (255, 40, 110)
def fit(lab, im):
    im = im.crop(im.getchannel("A").getbbox())
    k = min(tw / im.width, th / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    return im
tiles = [(l, fit(l, i)) for l, i in items]
TOP, LBL, GAPY = 300, 80, 20
H = TOP + 2 * (rowh + LBL) + GAPY + 80
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.dstack([16 + 20 * (yy / H), 9 + 6 * (yy / H), 24 + 28 * (yy / H)])
glow = np.exp(-(((xx - W / 2) / (W * 0.42)) ** 2 + ((yy - 110) / 260) ** 2)) * 60
bg += glow[..., None] * np.array([1.0, 0.16, 0.45])
vig = 1 - 0.35 * np.clip((np.hypot((xx - W / 2) / (W * 0.62), (yy - H / 2) / (H * 0.75)) - 0.55), 0, 1)
bg *= vig[..., None]
s = Image.fromarray(bg.clip(0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(s)
def F(n, w):
    f = ImageFont.truetype("fonts/Oswald[wght].ttf", n); f.set_variation_by_axes([w]); return f
d.rectangle((0, 0, W, 10), fill=PINK); d.rectangle((0, H - 10, W, H), fill=PINK)
title, tf = "NEW PLATE EXTRAS", F(118, 700)
twt = d.textlength(title, font=tf)
logo = Image.open("../assets/server_icon.png").convert("RGBA").resize((156, 156), Image.LANCZOS)
m = Image.new("L", logo.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 155, 155), fill=255)
logo.putalpha(Image.fromarray(np.minimum(np.asarray(logo.getchannel("A")), np.asarray(m))))
gx = int(W / 2 - (twt + 180) / 2)
lg = Image.new("RGBA", s.size, (0, 0, 0, 0)); ImageDraw.Draw(lg).ellipse((gx - 14, 26, gx + 170, 210), fill=PINK + (120,))
s.alpha_composite(lg.filter(ImageFilter.GaussianBlur(22)))
s.alpha_composite(logo, (gx, 40))
d.text((gx + 180, 118), title, font=tf, fill=(255, 255, 255), anchor="lm")
sf = F(50, 500); a_txt = (sys.argv[2] if len(sys.argv) > 2 else "OUT NOW") + "  ·  "; b_txt = "/plate"
wa, wb = d.textlength(a_txt, font=sf), d.textlength(b_txt, font=sf)
x0 = W / 2 - (wa + wb + 40) / 2
d.text((x0, 236), a_txt, font=sf, fill=(255, 140, 185), anchor="lm")
d.rounded_rectangle((x0 + wa - 6, 236 - 34, x0 + wa + wb + 34, 236 + 34), 34, fill=(255, 40, 110, 255))
d.text((x0 + wa + 14, 238), b_txt, font=sf, fill=(255, 255, 255), anchor="lm")
gap = (W - cols * tw) // (cols + 1)
lf = F(42, 600)
for i, (lab, im) in enumerate(tiles):
    x = gap + (i % cols) * (tw + gap); top = TOP + (i // cols) * (rowh + LBL + GAPY)
    y = top + (rowh - im.height) // 2                                    # centred in the row; labels share one line
    s.alpha_composite(im, (x + (tw - im.width) // 2, y))
    d.text((x + tw / 2, top + rowh + 30), lab.upper(), font=lf, fill=(236, 230, 246), anchor="mm")
d.text((W / 2, H - 46), "DONTPANICGANGERS  ·  EARN YOUR SPOT", font=F(30, 500), fill=(160, 120, 170), anchor="mm")
s.convert("RGB").save(OUT, optimize=True)
print(s.size)
