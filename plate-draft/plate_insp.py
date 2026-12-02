"""Full-size inspection pairs: python inspect.py tag style:cond[:font] style:cond ..."""
import sys, os
from multiprocessing import Pool
from PIL import Image
import real
from grid import STYLES
def one(spec):
    parts = spec.split(":"); st, cond = parts[0], parts[1]; fk = parts[2] if len(parts) > 2 else "classic"
    real.OPTS.update(font=fk, condition=cond, slogan=os.environ.get("PLATE_SLOGAN") or None)
    im = STYLES[st](os.environ.get("PLATE_NAME", "BLACKI"))
    bg = Image.new("RGB", im.size, (49, 51, 56)); bg.paste(im, (0, 0), im)
    p = f"insp/{spec.replace(':', '_')}.png"; os.makedirs("insp", exist_ok=True); bg.save(p); return p
if __name__ == "__main__":
    tag, specs = sys.argv[1], sys.argv[2:]
    with Pool(3) as pool:
        paths = pool.map(one, specs)
    for i in range(0, len(paths), 2):
        ims = [Image.open(p) for p in paths[i:i + 2]]
        w = max(im.width for im in ims); s = Image.new("RGB", (w, sum(im.height for im in ims)), (49, 51, 56)); y = 0
        for im in ims: s.paste(im, (0, y)); y += im.height
        s = s.resize((s.width * 7 // 10, s.height * 7 // 10), Image.LANCZOS); s.save(f"insp/{tag}{i // 2}.jpg", quality=88)
    print("ok", len(paths))
