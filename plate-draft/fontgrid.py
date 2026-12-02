"""One sheet per font with every style: python fontgrid.py [font ...]"""
import sys, os
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
import real
from grid import STYLES
STAFF = {"carbon", "city", "staff", "impound", "gold", "blackgold", "enforcement", "storm", "aurora", "oilslick", "sunset"}
ORDER = ["classic", "navy", "dontpanic", "racing", "yankton", "burgundy", "racinggreen", "blackout", "pink", "steel", "temptag",
         "carbon", "city", "storm", "aurora", "staff", "impound", "oilslick", "gold", "blackgold", "enforcement", "sunset"]
TW, TH = 520, 280

def one(job):
    fk, st = job
    real.OPTS.update(font=fk, condition="clean" if st in STAFF else "used", slogan=None)
    im = STYLES[st](os.environ.get("PLATE_NAME", "BLACKI"))
    s = min(TW / im.width, TH / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    os.makedirs("fontgrid", exist_ok=True); p = f"fontgrid/{fk}-{st}.png"; im.save(p); return p

def sheet(fk):
    C, G, M = 4, 16, 30
    rows = (len(ORDER) + C - 1) // C
    f = ImageFont.truetype("fonts/Oswald[wght].ttf", 26); f.set_variation_by_axes([600])
    out = Image.new("RGB", (M * 2 + C * TW + (C - 1) * G, M + 60 + rows * (TH + 34 + G)), (24, 22, 30)); d = ImageDraw.Draw(out)
    t = ImageFont.truetype("fonts/Oswald[wght].ttf", 44); t.set_variation_by_axes([700])
    d.text((M, M + 18), f"FONT: {fk.upper()}", font=t, fill=(255, 255, 255), anchor="lm")
    for i, st in enumerate(ORDER):
        c, r = i % C, i // C; x, y = M + c * (TW + G), M + 60 + r * (TH + 34 + G)
        im = Image.open(f"fontgrid/{fk}-{st}.png"); out.paste(im, (x + (TW - im.width) // 2, y), im)
        d.text((x + TW / 2, y + TH + 16), st + (" (staff)" if st in STAFF else ""), font=f, fill=(200, 196, 210), anchor="mm")
    out.save(f"fontsheet-{fk}.jpg", quality=85)

if __name__ == "__main__":
    fonts = sys.argv[1:] or list(real.FONTS)
    with Pool(max(1, os.cpu_count() - 2)) as pool:
        for p in pool.imap_unordered(one, [(fk, st) for fk in fonts for st in ORDER]):
            pass
    for fk in fonts:
        sheet(fk); print("sheet", fk, flush=True)
