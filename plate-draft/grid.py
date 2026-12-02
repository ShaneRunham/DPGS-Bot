"""Render styles x conditions into one sheet: python grid.py out.jpg SLOGAN style [style ...]"""
import sys
from PIL import Image, ImageDraw, ImageFont
import real
from real import OPTS
import real3, real4, real5, real6, real7, real8
STYLES = {"classic": lambda t: real.us_classic(t), "navy": lambda t: real.us_classic(t, plate=(22, 36, 84), ink=(246, 200, 60)),
          "dontpanic": real.us_modern, "sunset": real.us_sunset, "racing": real3.racing, "carbon": real3.carbon, "city": real4.city,
          "staff": real4.staff, "impound": real4.impound, "burgundy": real5.burgundy, "racinggreen": real5.racing_green,
          "blackout": real5.blackout, "pink": real5.pink, "steel": real5.steel, "temptag": real5.temp_tag, "gold": real5.gold,
          "blackgold": real5.black_gold, "enforcement": real5.enforcement, "storm": real6.storm, "aurora": real6.aurora,
          "yankton": real7.heartland, "oilslick": real8.holo}
CONDS = ("clean", "used", "beat")
if __name__ == "__main__":
    out, slog, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    OPTS["slogan"] = slog
    TW, TH, G, M = 640, 350, 24, 40
    f = ImageFont.truetype("fonts/Oswald[wght].ttf", 34); f.set_variation_by_axes([600])
    sheet = Image.new("RGB", (M * 2 + 160 + 3 * TW + 2 * G, M + 60 + len(names) * (TH + G)), (24, 22, 30)); d = ImageDraw.Draw(sheet)
    for c, cond in enumerate(CONDS):
        d.text((M + 160 + c * (TW + G) + TW / 2, M + 20), cond.upper(), font=f, fill=(255, 255, 255), anchor="mm")
    for r, n in enumerate(names):
        d.text((M, M + 60 + r * (TH + G) + TH / 2), n, font=f, fill=(220, 216, 230), anchor="lm")
        for c, cond in enumerate(CONDS):
            OPTS["condition"] = cond
            im = STYLES[n]("BLACKI")
            s = min(TW / im.width, TH / im.height); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            sheet.paste(im, (M + 160 + c * (TW + G), M + 60 + r * (TH + G)), im)
    sheet.save(out, quality=90); print("ok", sheet.size)
