"""Plate renderer (2026-12-02). plates.py runs it as its own program (`python -m platekit.render`, the spec as JSON on
stdin, PNG bytes on stdout), so the bot never blocks and nothing in the bot is re-imported.
render(spec) -> PNG bytes. spec: text, style, font, slogan, condition, month, year."""
from __future__ import annotations

import functools
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import real  # noqa: E402
import real3, real4, real5, real6, real7, real8, real9, real10, sunset2  # noqa: E402,E401
import real11, real12, real14  # noqa: E402,E401  (UK, bike, trade, Christmas jumper: 2026-12-05)
import real15  # noqa: E402  (add-ons: finishes, frames, stickers, Camo, Diamond Plate: 2026-12-07)
import fastrank  # noqa: E402

fastrank.install()   # same pixels, ~1/3 faster (2026-12-10, every design compared)

# style key -> drawing function. Staff role plates are "role:<key>".
STYLES = {
    "classic": lambda t: real.us_classic(t),
    "navy": lambda t: real.us_classic(t, plate=(22, 36, 84), ink=(246, 200, 60)),
    "dontpanic": real.us_modern, "racing": real3.racing, "yankton": real7.heartland,
    "burgundy": real5.burgundy, "racinggreen": real5.racing_green, "blackout": real5.blackout,
    "pink": real5.pink, "steel": real5.steel, "temptag": real5.temp_tag,
    "carbon": real3.carbon, "city": real4.city, "storm": real6.storm, "aurora": real6.aurora,
    "oilslick": real8.holo, "gold": real5.gold, "blackgold": real5.black_gold, "enforcement": real5.enforcement,
    "impound": real4.impound, "sunset": lambda t: sunset2.sunset2(t, "a"),   # Shane's pick (golden hour)
    "bandana": lambda t: real9.bandana_y(t, header="YANKTON", gold=True, red=True),   # Kingpin's pick (option F)
    "kosmodo": real10.kosmodo,   # Wheelie racer's own
    "ukrear": real11.uk_rear, "ukfront": real11.uk_front, "ukbike": real12.uk_bike, "usbike": real12.us_bike,
    "trade": real12.trade, "jumper": real14.jumper,
    **real15.DESIGNS,
}

# the bandana print never changes: draw it once, keep it in assets/, and load it after that (2026-12-03: Bandana
# went from ~6.5 s to ~2.7 s, same pixels). Delete assets/bandana-print-*.png if real9.field2 or tile2 is ever changed.
_draw_field2 = real9.field2


def _field2_from_disk(seed=5):
    f = Path(__file__).resolve().parent / "assets" / f"bandana-print-{seed}-{real.W}x{real.H}.png"
    try:
        return real.Image.open(f).convert("RGB")
    except OSError:
        im = _draw_field2(seed)
        tmp = f.with_suffix(".tmp.png"); im.save(tmp); tmp.replace(f)
        return im


real9.field2 = functools.lru_cache(maxsize=1)(_field2_from_disk)


def _swap(name, new, old):
    for m in list(sys.modules.values()):
        if getattr(m, name, None) is old:
            setattr(m, name, new)


def draw(spec: dict):
    style, text = spec["style"], spec["text"]
    if style.startswith("role:"):
        return real4.staff(text, style[5:])
    if style == "trade":
        return real12.trade(text, rank=spec.get("rank"))
    return STYLES[style](text)


def render(spec: dict, width: int = 1200, preview: bool = False) -> bytes:
    """preview: a 920-wide WebP for the app's plate maker (no slow PNG squeeze; it's thrown away after showing)."""
    style = spec["style"]
    framed = spec.get("frame") in real15.FRAME_KINDS and style != "impound"
    keep = style in real15.KEEP_SLOGAN or style.startswith("role:")
    real.OPTS.update(font=spec.get("font", "classic"), condition=spec.get("condition", "clean"),
                     slogan=" " if framed and not keep else spec.get("slogan"),   # with a frame the slogan moves onto it
                     month=spec.get("month", "DEC"), year=spec.get("year", "26"), ink=spec.get("ink"))
    if spec.get("finish"):   # catch the name's mask (and the other raised parts) while the plate draws
        cap = {"main": None, "raised": []}
        nm, cw, emb = real.name_mask, real11.cw_mask, real.emboss

        def keep_name(fn):
            def w(*a, **k):
                m = fn(*a, **k)
                cap["main"] = m if cap["main"] is None else real.ImageChops.lighter(cap["main"], m)
                return m
            return w
        knm, kcw = keep_name(nm), keep_name(cw)

        def kemb(mask, *a, **k):
            cap["raised"].append(mask)
            return emb(mask, *a, **k)
        _swap("name_mask", knm, nm); _swap("cw_mask", kcw, cw); _swap("emboss", kemb, emb)
        try:
            im = draw(spec)
        finally:
            _swap("name_mask", nm, knm); _swap("cw_mask", cw, kcw); _swap("emboss", emb, kemb)
        im = real15.apply(im, spec, cap["main"], cap["raised"])
    else:
        im = draw(spec)
        if spec.get("sticker") or framed:
            im = real15.apply(im, spec, None, [])
    if preview:
        width = 920
    im = im.resize((width, int(im.height * width / im.width)), real.Image.LANCZOS)
    buf = io.BytesIO()
    if preview:
        im.save(buf, "WEBP", quality=85)
    else:
        im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


if __name__ == "__main__":
    sys.stdout.buffer.write(render(json.load(sys.stdin), preview="--preview" in sys.argv))
