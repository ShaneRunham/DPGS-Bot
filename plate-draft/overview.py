import os
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
import real, real4
from grid import STYLES
MEMBERS = ["classic", "navy", "dontpanic", "racing", "yankton", "burgundy", "racinggreen", "blackout", "pink", "steel", "temptag"]
STAFF = ["carbon", "city", "storm", "aurora", "oilslick", "gold", "blackgold", "enforcement", "impound"]
ROLES = ["founder", "owner", "coowner", "staff", "higherups"]
NICE = {"classic": "Classic Black", "navy": "Classic Navy", "dontpanic": "Dont Panic", "racing": "Racing", "yankton": "Yankton",
        "burgundy": "Burgundy", "racinggreen": "Racing Green", "blackout": "Blackout", "pink": "DPGS Pink", "steel": "Bare Steel",
        "temptag": "Temp Tag", "carbon": "Carbon", "city": "City Night", "storm": "Storm", "aurora": "Aurora", "oilslick": "Oil Slick",
        "gold": "Gold", "blackgold": "Black & Gold", "enforcement": "Enforcement", "impound": "Impound", "sunset": "Sunset",
        "founder": "Founder", "owner": "Owner", "coowner": "Co-Owner", "staff": "Staff", "higherups": "Higher Ups"}
FONTN = {"classic": "Classic", "oldenglish": "Old English", "slab": "Slab", "varsity": "Varsity", "western": "Western", "hotrod": "Hot Rod",
         "wanted": "Wanted", "woodtype": "Woodtype", "fatface": "Fatface", "comic": "Comic", "sport": "Sport"}
SLOGANS = ["EARN YOUR SPOT", "DONT PANIC", "BIKE LIFE", "RIDE OR DIE", "DPGS FOR LIFE", "NO BRAKES", "FULL SEND"]
TW, TH = 560, 300

def render(job):
    key, kind, st, cond, fk, slog = job
    real.OPTS.update(font=fk, condition=cond, slogan=slog)
    im = real4.staff("BLACKI", st) if kind == "role" else STYLES[st]("BLACKI")
    s = min(TW / im.width, TH / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    os.makedirs("ov", exist_ok=True); im.save(f"ov/{key}.png"); return key

def F(sz, wt):
    f = ImageFont.truetype("fonts/Oswald[wght].ttf", sz); f.set_variation_by_axes([wt]); return f

def sheet(name, title, sub, sections, cols=4, lead=None):
    G, M = 22, 44
    W_ = M * 2 + cols * TW + (cols - 1) * G
    h = M + 130
    for _, _, items in sections:
        h += 80 + ((len(items) + cols - 1) // cols) * (TH + 44 + G)
    out = Image.new("RGB", (W_, h + M), (22, 20, 28)); d = ImageDraw.Draw(out)
    d.text((M, M + 30), title, font=F(64, 700), fill=(255, 255, 255), anchor="lm")
    d.text((M, M + 92), sub, font=F(32, 400), fill=(170, 165, 185), anchor="lm")
    y = M + 130
    for stitle, col, items in sections:
        d.text((M, y + 36), stitle, font=F(42, 700), fill=col, anchor="lm")
        tw = d.textlength(stitle, font=F(42, 700)); d.line((M + tw + 20, y + 38, W_ - M, y + 38), fill=(62, 58, 76), width=2)
        y += 80
        for i, (key, label) in enumerate(items):
            c, r = i % cols, i // cols; x0, y0 = M + c * (TW + G), y + r * (TH + 44 + G)
            im = Image.open(f"ov/{key}.png"); out.paste(im, (x0 + (TW - im.width) // 2, y0 + (TH - im.height) // 2), im)
            d.text((x0 + TW / 2, y0 + TH + 22), label, font=F(30, 500), fill=(222, 218, 232), anchor="mm")
        y += ((len(items) + cols - 1) // cols) * (TH + 44 + G)
    out.save(name, quality=88)

if __name__ == "__main__":
    jobs = []
    for st in MEMBERS: jobs.append((f"s-{st}", "style", st, "clean", "classic", None))
    for st in STAFF: jobs.append((f"s-{st}", "style", st, "clean", "classic", None))
    for r in ROLES: jobs.append((f"r-{r}", "role", r, "clean", "classic", None))
    jobs.append(("s-sunset", "style", "sunset", "clean", "classic", None))
    for st in ("classic", "dontpanic", "yankton", "steel"):
        for c in ("clean", "used", "beat"): jobs.append((f"c-{st}-{c}", "style", st, c, "classic", None))
    for fk in FONTN: jobs.append((f"f-{fk}", "style", "navy", "clean", fk, None))
    for i, sl in enumerate(SLOGANS): jobs.append((f"l-{i}", "style", "racinggreen", "clean", "classic", sl))
    with Pool(3) as p: list(p.imap_unordered(render, jobs))
    sheet("ov1-styles.jpg", "1 · STYLES", "Every plate. Members pick any member style; staff also get the staff ones.", [
        ("MEMBERS (11)", (255, 255, 255), [(f"s-{s}", NICE[s]) for s in MEMBERS]),
        ("STAFF ONLY (9)", (246, 200, 70), [(f"s-{s}", NICE[s] + (" (staff give it)" if s == "impound" else "")) for s in STAFF]),
        ("STAFF PLATE · YOUR OWN ROLE'S COLOUR", (190, 160, 255), [(f"r-{r}", NICE[r]) for r in ROLES]),
        ("YOU ONLY", (255, 79, 163), [("s-sunset", "Sunset")])])
    sheet("ov2-condition.jpg", "2 · CONDITION", "Members only. Works on every member plate; four shown. Staff plates are always Clean.", [
        (NICE[st].upper(), (255, 255, 255), [(f"c-{st}-{c}", c.title() if c != "beat" else "Beat-up") for c in ("clean", "used", "beat")])
        for st in ("classic", "dontpanic", "yankton", "steel")], cols=3)
    sheet("ov3-fonts.jpg", "3 · FONT", "Everyone. Works on every plate; shown on Classic Navy.", [
        ("11 FONTS", (255, 255, 255), [(f"f-{k}", v) for k, v in FONTN.items()])])
    sheet("ov4-slogan.jpg", "4 · SLOGAN", "Everyone. The bottom line on every plate; shown on Racing Green.", [
        ("SLOGANS", (255, 255, 255), [(f"l-{i}", s.title()) for i, s in enumerate(SLOGANS)])])
    print("done")
