"""Draw the plate maker's thumbnails once (hq/swatch/*.webp, ~360 px wide): every design, font, frame and wear on a
plain "DPGS" plate. Rerun after adding a design, font or frame:
  ~/.local/share/homelab-bot-venv/bin/python tools/plate_swatches.py"""
import io
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import plates                       # noqa: E402
from platekit import render         # noqa: E402
from PIL import Image               # noqa: E402

OUT = HERE / "hq" / "swatch"
BASE = {"text": "DPGS", "style": "classic", "font": "classic", "slogan": None, "condition": "clean", "month": "DEC",
        "year": "26", "ink": None, "rank": None, "finish": None, "lights": None, "frame": None, "sticker": None}


def save(name: str, **spec):
    png = render.render({**BASE, **spec}, width=1200)
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    im = im.resize((360, round(im.height * 360 / im.width)), Image.LANCZOS)
    im.save(OUT / f"{name}.webp", "WEBP", quality=82)
    print(name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    styles = [k for k, _ in plates.MEMBER_STYLES + plates.NEW_STYLES + plates.ADD_STYLES + plates.STAFF_STYLES]
    styles += ["sunset", "bandana", "kosmodo"] + [f"role:{k}" for k in plates.ROLE_LABEL]
    jobs = ([(f"style-{k.replace(':', '_')}", {"style": k}) for k in styles]
            + [(f"font-{k}", {"font": k}) for k, _ in plates.FONTS + plates.ADD_FONTS]
            + [(f"frame-{k}", {"frame": None if k == "none" else k}) for k, _, _ in plates.FRAMES]
            + [(f"condition-{k}", {"condition": k}) for k, _ in plates.CONDITIONS])
    for name, spec in jobs:
        if not only or name in only:
            try:
                save(name, **spec)
            except Exception as e:
                print("FAILED", name, e)
