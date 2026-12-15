"""/plate: DPGS number plates (2026-12-02, Shane; designs in platekit/, drafts in plate-draft/).

/plate <text> in #🤖・bot-cmds (or bot-testing) posts your plate publicly with dropdowns: Style, Font, Slogan and, for
member styles, Condition (Clean / Used / Beat-up). Only the plate's owner can use its dropdowns.
Rules: letters, numbers and spaces, up to 8; swears/slurs and other members' names refused; every plate text is unique
(first come); the text can change once a week (the rest any time).
Who gets what: 11 member styles for everyone; staff (Higher Ups and up) also get the staff styles and the Staff plate in
their top role's colour; Sunset is Shane's alone, Bandana Kingpin's alone. Every style takes a condition (staff too), except Impound.
Reset: member menu › Apps › Plate tools › Reset text (staff) frees the text (look kept, weekly limit waived).
Impound: member menu › Apps › Plate tools › Impound (staff): 1, 3 or 7 days (or Release); the member can't change their plate
meanwhile and it shows impounded; it goes back by itself (hourly tick in bot.py).
A member who leaves frees their plate text. Impounds DM the member and go in the 🛡️ Mod log.
Who can use /plate: /plateaccess (Shane only) sets off (just Shane) / staff (Higher Ups and up) / everyone; default from
PLATES in .env. Members without a plate get a blank Temp Tag on their /rider card (blank_plate).
Plate wall: #🪪・plate-wall (read-only), one Staff message + Riders message(s) of 24, redrawn a few seconds after any
change; staff-only until /plateaccess Everyone.
Rendering runs as a separate program (platekit/render.py), 2-5 s a plate, two at a time. State: plates.json (gitignored); the latest
image of each plate is kept in plates_cache/ for /rider and the wall.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import io
import json
import logging
import os
import re
import sys
import time
import unicodedata
from pathlib import Path
from zoneinfo import ZoneInfo

import discord

from staffroles import STAFF_FLOOR, TEMP_STAFF

HERE = Path(__file__).resolve().parent
FILE, CACHE = HERE / "plates.json", HERE / "plates_cache"
CHANNELS = ("bot-cmds", "bot-testing")
MAX_LEN, WEEK = 8, 7 * 86400
SHANE = 000000000000000000
RACER = 000000000000000000  # Wheelie racer; Kosmodo is his alone (Shane, 2026-12-02)
KINGPIN = 000000000000000000  # Founder; Bandana is his alone (Shane, 2026-12-02)
UK = ZoneInfo("Europe/London")
log = logging.getLogger("inspect-bot.plates")

MEMBER_STYLES = [("classic", "Classic Black"), ("navy", "Classic Navy"), ("dontpanic", "Dont Panic"), ("racing", "Racing"),
                 ("yankton", "Yankton"), ("burgundy", "Burgundy"), ("racinggreen", "Racing Green"), ("blackout", "Blackout"),
                 ("pink", "DPGS Pink"), ("steel", "Bare Steel"), ("temptag", "Temp Tag")]
# New designs (2026-12-03, Shane): open to everyone at NEW_AT, the moment the "Things You Might've Missed" announcement
# posts (missed-announce.timer). Before that only Shane sees them, as a preview.
NEW_STYLES = [("ukrear", "UK Yellow"), ("ukfront", "UK White"), ("ukbike", "UK Bike"), ("usbike", "US Bike"),
              ("trade", "Trade Plate"), ("jumper", "Christmas Jumper")]
NEW_AT = dt.datetime(2026, 12, 4, 15, 0, tzinfo=ZoneInfo("Europe/London")).timestamp()   # moved from Sat 5 Dec (Shane, 2026-12-04)
# Add-ons (2026-12-03, Shane): open to everyone at ADD_AT (Mon 7 Dec 3pm UK); Shane sees them early. Drawn by
# platekit/real15.py: Camo and Diamond Plate designs, 3 fonts, letter finishes (chrome, neon, two-tone, glow with lights
# on/off), frames and stickers. Only in the clearer menus (PLATE_CLEAR).
ADD_AT = dt.datetime(2026, 12, 4, 15, 0, tzinfo=ZoneInfo("Europe/London")).timestamp()   # moved from Mon 7 Dec (Shane, 2026-12-04)
ADD_STYLES = [("camowood", "Camo · Woodland"), ("camourban", "Camo · Urban"), ("camodesert", "Camo · Desert"),
              ("diamond", "Diamond Plate")]
ADD_FONTS = [("graffiti", "Graffiti"), ("brush", "Brush Script"), ("stencil", "Stencil")]
LETTER_GROUPS = [("plain", "🎨", "Colours"), ("finish", "✨", "Special letters"), ("two", "🌈", "Two-tone"),
                 ("glow", "🌙", "Glow in the dark")]
FINISHES = {
    "finish": [("chrome", "Chrome", "Mirror chrome letters")] + [(f"neon-{k}", f"Neon {k.title()}", "Glowing glass tubes round each letter")
                                                                 for k in ("pink", "cyan", "red", "lime", "purple")],
    "two": [(f"two-{k}", lab, "Fades from top to bottom") for k, lab in (
        ("pinkpurple", "Pink → Purple"), ("goldorange", "Gold → Orange"), ("cyanblue", "Cyan → Blue"), ("redorange", "Red → Orange"),
        ("limeteal", "Lime → Teal"), ("blackred", "Black → Red"), ("whitesilver", "White → Silver"), ("sunset", "Sunset"))],
    "glow": [(f"glow-{k}", f"Glow {k.title()}", "Glow paint · lights on or off in the Wear menu")
             for k in ("green", "aqua", "blue", "orange", "pink", "violet")],
}
FINISH_KEYS = {k for g in FINISHES.values() for k, _, _ in g}
NO_FINISH = {"jumper", "impound"}
NO_NEON = {"ukrear", "ukfront", "ukbike", "trade"}
NEON_TOO = {"kosmodo", "camourban"}          # not in DARK_PLATES but dark enough behind the name for neon
NO_CHROME = {"steel", "diamond"}             # chrome letters on bare metal don't stand out
TWO_COLOURS = {"two-pinkpurple": {"pink", "purple"}, "two-goldorange": {"gold", "orange"}, "two-cyanblue": {"cyan"},
               "two-redorange": {"red", "orange"}, "two-limeteal": {"lime"}, "two-blackred": {"black", "red"},
               "two-whitesilver": {"white"}, "two-sunset": {"gold", "pink"}}
FRAMES = [("none", "No frame", None), ("chrome", "Chrome", "Polished chrome, slogan on the frame"),
          ("black", "Black", "Gloss black, slogan on the frame"), ("gold", "Gold", "Polished gold, slogan on the frame"),
          ("pink", "DPGS Pink", "Pink, slogan on the frame"), ("dealerchrome", "Dealer · Chrome", "Chrome, black strip, chrome letters"),
          ("dealergold", "Dealer · Gold", "Gold, black strip, gold letters")]
STICKERS = [("none", "No sticker"), ("logo", "DPGS logo"), ("flame", "Flame"), ("skull", "Skull"), ("flag", "Union flag"),
            ("cheq", "Chequered flag"), ("bikelife", "BIKE LIFE"), ("nobrakes", "NO BRAKES"), ("wheelie", "WHEELIE ZONE")]
EXTRA_GROUPS = [("slogan", "💬", "Slogan"), ("frame", "🖼️", "Frame"), ("sticker", "🏷️", "Sticker")]
STAFF_STYLES = [("carbon", "Carbon"), ("city", "City Night"), ("storm", "Storm"), ("aurora", "Aurora"),
                ("oilslick", "Oil Slick"), ("gold", "Gold"), ("blackgold", "Black & Gold"), ("enforcement", "Enforcement")]
STYLE_INFO = {  # the line under each option in the Style dropdown
    "classic": "Black plate, gold letters", "navy": "Navy plate, gold letters", "dontpanic": "White plate, red script, navy letters",
    "racing": "White plate, red and black stripes, checker band", "yankton": "Old enamel plate, red band, Rushmore",
    "burgundy": "Burgundy plate, cream letters", "racinggreen": "Dark green plate, gold letters",
    "blackout": "Matte black plate, gloss black letters", "pink": "DPGS pink plate, white letters",
    "steel": "Raw brushed steel, black letters", "temptag": "Paper temporary plate taped in",
    "carbon": "Carbon fibre, brushed metal letters", "city": "Night skyline, navy letters", "storm": "Storm clouds and lightning",
    "aurora": "Northern lights over mountains", "oilslick": "Gunmetal with an oil-slick shimmer", "gold": "Polished gold plate",
    "blackgold": "Gloss black, gold letters, gold crest", "enforcement": "Police-style blue checker bands",
    "sunset": "Pink sunset, palms and skyline", "bandana": "Bandana print, red Yankton band, gold",
    "kosmodo": "Black JDM plate, cyan, dragon",
    "ukrear": "UK rear plate, yellow, 4D letters", "ukfront": "UK front plate, white, 4D letters",
    "ukbike": "UK bike plate, yellow, name on two lines", "usbike": "US motorcycle plate, black and gold",
    "trade": "Red-on-white trade plate with a licence number", "jumper": "Knitted Christmas jumper, reindeer and trees",
    "camowood": "Woodland camo, cream letters", "camourban": "Grey digital camo, black letters",
    "camodesert": "Desert camo, brown letters", "diamond": "Aluminium tread plate, black letters",
}
ROLE_LABEL = {"founder": "Founder", "owner": "Owner", "coowner": "Co-Owner", "staff": "Staff", "higherups": "Higher Ups"}
FONTS = [("classic", "Classic"), ("oldenglish", "Old English"), ("slab", "Slab"), ("varsity", "Varsity"), ("western", "Western"),
         ("hotrod", "Hot Rod"), ("wanted", "Wanted"), ("woodtype", "Woodtype"), ("fatface", "Fatface"), ("comic", "Comic"),
         ("sport", "Sport")]
SLOGANS = ["EARN YOUR SPOT", "DONT PANIC", "BIKE LIFE", "RIDE OR DIE", "DPGS FOR LIFE", "NO BRAKES", "FULL SEND",
           # the owner's list (2026-12-02), exactly as given
           "DON'T PANIC • JUST RIDE", "BUILT DIFFERENT • DPGS", "NO PANIC • ALL THROTTLE", "ONE CREW • ONE LEGACY",
           "GANGERS NEVER FOLD", "NOT A TREND • A LIFESTYLE", "IN REVS WE TRUST", "BORN TO RIDE • DPGS"]
CONDITIONS = [("clean", "Clean"), ("used", "Used"), ("beat", "Beat-up")]
# Clearer menus (2026-12-03, Shane: "a few simpletons in the server"). Same options and order, plainer words: the picked
# option carries its menu's name ("Font: Slab"), every option has its menu's emoji, short descriptions, and a how-to line
# under the plate. PLATE_CLEAR in .env: "shane" = only Shane (preview), "everyone", anything else = the old wording.
FONT_DESC = {"classic": "Tall and clean, like a real plate", "oldenglish": "Gothic, old-school tattoo style", "slab": "Thick and chunky",
             "varsity": "College jacket letters", "western": "Wild West saloon", "hotrod": "Flowing 50s script",
             "wanted": "Wanted-poster letters", "woodtype": "Old printed poster", "fatface": "Fancy and bold", "comic": "Comic book",
             "sport": "Fast and slanted", "graffiti": "Spray paint with drips", "brush": "Hand-painted script",
             "stencil": "Army crate stencil"}
WEAR_DESC = {"clean": "Brand new, shiny", "used": "A few scratches and road dirt", "beat": "Rusty, dented and scuffed"}
# Name colours (platekit real.INKS), live 2026-12-02.
INKS = [("default", "Default"), ("white", "White"), ("black", "Black"), ("gold", "Gold"), ("red", "Red"), ("pink", "Pink"),
        ("cyan", "Cyan"), ("lime", "Lime"), ("orange", "Orange"), ("purple", "Purple")]
LIGHT_PLATES = {"camodesert", "diamond", "ukfront", "trade", "dontpanic", "racing", "yankton", "temptag", "city", "enforcement", "sunset", "steel"}
DARK_PLATES = {"camowood", "usbike", "classic", "navy", "burgundy", "racinggreen", "blackout", "carbon", "storm", "aurora", "oilslick", "blackgold"}
SAME_COLOUR = {"trade": {"red"}, "jumper": {"red"}, "pink": {"pink", "red"}, "gold": {"gold"}, "burgundy": {"red"}, "bandana": {"red"},
               "role:founder": {"red"}, "role:owner": {"cyan"}, "role:coowner": {"gold"}, "role:staff": {"purple"},
               "role:higherups": {"lime"}}


def inks_for(style: str) -> list[tuple[str, str]]:
    """The name colours offered on a style: anything that would make the name hard to read is left out."""
    if style in ("impound",):
        return [("default", "Default")]
    if style == "kosmodo":
        return [(k, lab) for k, lab in INKS if k != "black"]
    block = set(SAME_COLOUR.get(style, ()))
    if style in LIGHT_PLATES:
        block.add("white")
    if style in DARK_PLATES or style.startswith("role:"):
        block.add("black")
    return [(k, lab) for k, lab in INKS if k not in block]
MEMBER_KEYS = {k for k, _ in MEMBER_STYLES + NEW_STYLES + ADD_STYLES}
# Grouped Style menu (2026-12-03, Shane): one menu that shows a group at a time, with jumps to the other groups, so
# there's room for more designs than Discord's 25 options. A style not listed here lands in "designs".
# PLATE_GROUPS in .env: "shane" = only Shane sees it (preview), "everyone", anything else = the old single list.
GROUPS = [("classic", "🎨", "Classic colours", ["classic", "navy", "burgundy", "racinggreen", "blackout", "steel"]),
          ("designs", "🖼️", "Designs", ["dontpanic", "racing", "yankton", "pink", "temptag", "jumper", "camowood", "camourban",
                                        "camodesert", "diamond"]),
          ("uk", "🇬🇧", "UK & Bike", ["ukrear", "ukfront", "ukbike", "usbike", "trade"]),
          ("staff", "⭐", "Staff specials", [k for k, _ in STAFF_STYLES]),
          ("yours", "🔑", "Yours", ["sunset", "bandana", "kosmodo"])]   # + the role plate


def group_of(style: str) -> str:
    if style.startswith("role:"):
        return "yours"
    return next((g for g, _, _, keys in GROUPS if style in keys), "designs")

# Refused anywhere in the text (after undoing look-alike digits and dropping spaces).
BLOCKED = ("fuck", "fuk", "shit", "cunt", "bitch", "nigg", "nigr", "fag", "retard", "whore", "slut", "dick", "cock",
           "pussy", "twat", "wank", "porn", "rape", "nazi", "hitler", "kkk", "paedo", "pedo", "chink", "spic", "kike",
           "tranny", "coon", "penis", "vagina", "anal", "cum", "jizz", "milf", "sex", "nonce", "paki", "gook", "wetback")
LOOKALIKE = str.maketrans("013457@$!", "oieastasi")
# Ordinary words that happen to contain a blocked bit: cut out before checking (GRAPE, ESSEX, COCOON, SCUMBAG…).
ALLOWED_WORDS = ("grape", "drape", "scrape", "essex", "sussex", "wessex", "middlesex", "canal", "analog", "banal", "spicy",
                 "spice", "despicable", "cocoon", "raccoon", "tycoon", "peacock", "cockney", "cockpit", "hancock", "scum",
                 "cucumber", "document", "cumbria", "pakistan", "shitake", "dickens", "sexton", "penistone")


def clean_text(raw: str) -> str:
    """Upper case, single spaces, accents dropped."""
    s = unicodedata.normalize("NFKD", raw or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


def squash(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().translate(LOOKALIKE))


def text_problem(text: str) -> str | None:
    """Why this plate text isn't allowed, or None."""
    if not text:
        return "Type what goes on your plate, e.g. `/plate BLACKI`."
    if len(text) > MAX_LEN:
        return f"Plates fit {MAX_LEN} characters at most (yours is {len(text)})."
    if not re.fullmatch(r"[A-Z0-9 ]+", text):
        return "Letters, numbers and spaces only."
    if not text.replace(" ", ""):
        return "A plate needs at least one letter or number."
    flat = squash(text)
    for w in ALLOWED_WORDS:
        flat = flat.replace(w.replace(" ", ""), "")
    if any(b in flat for b in BLOCKED):
        return "That one's not going on a DPGS plate. Pick something else."
    return None


def role_key(member) -> str | None:
    """The member's highest DPGS staff role as a plate colour key."""
    best = None
    for r in getattr(member, "roles", []):
        n = r.name.lower().strip()
        key = ("founder" if n.startswith("founder") else "coowner" if n.startswith("co-owner") or n.startswith("co owner")
               else "owner" if n.startswith("owner") else "staff" if n == "staff" else "higherups" if n.startswith("higher ups")
               else None)
        if key and (best is None or r.position > best[1]):
            best = (key, r.position)
    return best[0] if best else None


ACCESS = ("off", "staff", "everyone")


def wall_name(m) -> str:
    """A name the wall's font can draw: fancy Unicode letters (𝕶𝖎𝖓𝖌, 𝑨 𝑩) become plain ones, emoji and symbols go."""
    raw = re.sub(r"\s*\(@[^)]*\)\s*$", "", m.display_name)
    s = unicodedata.normalize("NFKC", raw)
    s = "".join(ch for ch in s if ch.isascii() and (ch.isalnum() or ch in " -_.'!&"))
    s = re.sub(r"\s+", " ", s).strip(" -_.'")
    if len(s.replace(" ", "")) < 2:   # nothing readable left: fall back to their username
        s = unicodedata.normalize("NFKC", m.name)
    return s[:24]


def now_month_year() -> tuple[str, str]:
    n = dt.datetime.now(UK)
    return n.strftime("%b").upper(), n.strftime("%y")


def make_view() -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Button(custom_id="pl:make", label="Make my plate", emoji="🪪",
                                 style=discord.ButtonStyle.primary))
    return v


class MakeForm(discord.ui.Modal, title="🪪 Make your plate"):
    """The wall's button: answered by Plates.handle from its custom_id ("pl:makeform"), so restarts don't break it."""
    def __init__(self, current: str | None = None):
        super().__init__(custom_id="pl:makeform")
        self.add_item(discord.ui.TextInput(label="What goes on your plate?", custom_id="pl:text", min_length=1,
                                           max_length=8, default=current,
                                           placeholder="Up to 8 letters, numbers and spaces, e.g. DPGS 1"))


class Plates:
    def __init__(self, bot):
        self.bot = bot
        self.st = json.loads(FILE.read_text()) if FILE.exists() else {}
        self.st.setdefault("plates", {}); self.st.setdefault("impound", {})
        self.gate = asyncio.Semaphore(2)
        self.busy: set[int] = set()   # people whose plate is being drawn right now
        self.showing: dict[int, str] = {}   # grouped Style menu: the group someone jumped to (until they pick a style)
        self.showing_ink: dict[int, str] = {}   # Letters menu group (add-ons)
        self.showing_ext: dict[int, str] = {}   # Slogan, frame & sticker menu group (add-ons)
        CACHE.mkdir(exist_ok=True)

    def save(self):
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.st, indent=1))
        tmp.replace(FILE)

    # --- who gets what ---------------------------------------------------------------------------
    @staticmethod
    def is_staff(member) -> bool:
        floor = discord.utils.get(member.guild.roles, name=STAFF_FLOOR)
        return member.guild_permissions.administrator or bool(floor and member.top_role >= floor) or any(r.name == TEMP_STAFF for r in member.roles)

    @staticmethod
    def adds(member) -> bool:
        """The add-ons (ADD_AT): open to everyone from Mon 7 Dec 3pm, Shane early. Only with the clearer menus."""
        return (time.time() >= ADD_AT or member.id == SHANE) and Plates.clear(member)

    def fonts_for(self, member) -> list[tuple[str, str]]:
        return FONTS + (ADD_FONTS if self.adds(member) else [])

    def finishes_for(self, member, style: str) -> dict[str, list]:
        """Finishes offered on a style. From the full inspection (2026-12-03): neon only on dark plates (it washes out
        on light or busy ones), no chrome on bare metal, and two-tone pairs follow the colour rules (inks_for)."""
        if not self.adds(member) or style in NO_FINISH:
            return {}
        ok_inks = {k for k, _ in inks_for(style)}
        neon_ok = style not in NO_NEON and (style in DARK_PLATES or style in NEON_TOO or style.startswith("role:"))
        def offered(k):
            if k.startswith("neon-"):
                return neon_ok
            if k == "chrome":
                return style not in NO_CHROME
            if k.startswith("two-"):
                return TWO_COLOURS[k] <= ok_inks
            return True
        return {g: [f for f in opts if offered(f[0])] for g, opts in FINISHES.items()}

    def finish(self, member, r: dict) -> str | None:
        f = r.get("finish")
        return f if f and any(f == k for g in self.finishes_for(member, r["style"]).values() for k, _, _ in g) else None

    def styles_for(self, member) -> list[tuple[str, str]]:
        out = list(MEMBER_STYLES)
        if time.time() >= NEW_AT or member.id == SHANE:
            out += NEW_STYLES
        if self.adds(member):
            out += ADD_STYLES
        if self.is_staff(member):
            rk = role_key(member)
            if rk:
                out.append((f"role:{rk}", f"{ROLE_LABEL[rk]} (your role)"))
            out += STAFF_STYLES
        if member.id == SHANE:
            out.append(("sunset", "Sunset (yours only)"))
        if member.id == KINGPIN:
            out.append(("bandana", "Bandana (yours only)"))
        if member.id == RACER:
            out.append(("kosmodo", "Kosmodo (yours only)"))
        return out

    def rec(self, uid: int) -> dict | None:
        return self.st["plates"].get(str(uid))

    def impounded(self, uid: int) -> dict | None:
        i = self.st["impound"].get(str(uid))
        return i if i and i["until"] > time.time() else None

    def taken_by(self, text: str) -> int | None:
        for uid, r in self.st["plates"].items():
            if r["text"] == text:
                return int(uid)
        return None

    def name_clash(self, member, text: str) -> bool:
        """The text is another member's name (display or username)."""
        t = squash(text)
        if len(t) < 3:
            return False
        for m in member.guild.members:
            if m.id != member.id and not m.bot and t in (squash(m.display_name), squash(m.name)):
                return True
        return False

    def spec(self, member, r: dict) -> dict:
        month, year = now_month_year()
        imp = self.impounded(member.id)
        allowed = {k for k, _ in self.styles_for(member)}
        style = "impound" if imp else (r["style"] if r["style"] in allowed else "classic")
        worn = style != "impound"   # every plate can be Clean / Used / Beat-up (staff too, Shane 2026-12-02); Impound has its own look
        font = r.get("font", "classic") if r.get("font", "classic") in {k for k, _ in self.fonts_for(member)} else "classic"
        adds = self.adds(member) and not imp
        fin = self.finish(member, {**r, "style": style}) if adds else None
        return {"text": r["text"], "style": style, "font": font, "slogan": r.get("slogan"),
                "condition": r.get("condition", "clean") if worn else "clean", "month": month, "year": year,
                "ink": self.ink(style, r), "rank": None,   # trader ranks were cut 2026-12-10: the Trade plate shows a licence number
                "finish": fin, "lights": (r.get("lights") or "off") if fin and fin.startswith("glow-") else None,
                "frame": r.get("frame") if adds and r.get("frame") in {k for k, _, _ in FRAMES[1:]} else None,
                "sticker": r.get("sticker") if adds and r.get("sticker") in {k for k, _ in STICKERS[1:]} else None}

    @staticmethod
    def ink(style: str, r: dict) -> str | None:
        """The chosen name colour, if this style still offers it (None = the style's own colour)."""
        k = r.get("ink") or "default"
        return k if k != "default" and k in {c for c, _ in inks_for(style)} else None

    # --- rendering ---------------------------------------------------------------------------------
    async def draw(self, member, r: dict, preview: bool = False) -> bytes:
        """The plate as PNG bytes, nothing saved. preview: a small WebP for the app's live preview."""
        async with self.gate:
            proc = await asyncio.create_subprocess_exec(sys.executable, "-m", "platekit.render", *(["--preview"] if preview else []), cwd=str(HERE),
                                                        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.PIPE)
            png, err = await asyncio.wait_for(proc.communicate(json.dumps(self.spec(member, r)).encode()), 60)
        if proc.returncode or not (png.startswith(b"\x89PNG") or (preview and png[8:12] == b"WEBP")):
            raise RuntimeError(f"plate render failed: {err.decode(errors='replace')[-400:]}")
        return png

    async def render(self, member, r: dict) -> discord.File:
        png = await self.draw(member, r)
        (CACHE / f"{member.id}.png").write_bytes(png)
        return discord.File(io.BytesIO(png), filename="plate.png")

    @staticmethod
    def grouped(member) -> bool:
        mode = os.environ.get("PLATE_GROUPS", "off")
        return mode == "everyone" or (mode == "shane" and member.id == SHANE)

    @staticmethod
    def clear(member) -> bool:
        mode = os.environ.get("PLATE_CLEAR", "off")
        return mode == "everyone" or (mode == "shane" and member.id == SHANE)

    def style_group_menu(self, uid: int, styles: list[tuple[str, str]], current: str, clear: bool = False) -> discord.ui.Select:
        """One group's designs, then a jump to each other group this member has designs in."""
        have = {}
        for k, lab in styles:
            have.setdefault(group_of(k), []).append((k, lab))
        show = self.showing.get(uid) or group_of(current)
        if show not in have:
            show = group_of(current)
        def desc(k):
            return "🔒 Staff only · your role's colour, gold trim" if k.startswith("role:") else STYLE_INFO[k]
        name = next(n for g, _, n, _ in GROUPS if g == show)
        if clear:
            opts = [discord.SelectOption(label=("Design: " if k == current else "") + lab.replace(" (yours only)", ""), value=k,
                                         description=desc(k)[:100], emoji="🏍️", default=k == current) for k, lab in have[show]]
        else:
            opts = [discord.SelectOption(label=lab.replace(" (yours only)", ""), value=k, description=desc(k)[:100],
                                         default=k == current) for k, lab in have[show]]
        for g, emo, n, _ in GROUPS:
            if g != show and g in have:
                if clear:
                    labs = [lab.replace(" (yours only)", "") for _, lab in have[g]]
                    more = ", ".join(labs[:3]) + (f" and {len(labs) - 3} more" if len(labs) > 3 else "")
                    opts.append(discord.SelectOption(label=f"Show more designs: {n}", value=f"group:{g}", emoji="📂",
                                                     description=more[:100]))
                else:
                    opts.append(discord.SelectOption(label=f"➜ {n}", value=f"group:{g}", emoji=emo,
                                                     description=f"{len(have[g])} more designs"))
        ph = f"🏍️ Design · {name}" if clear else f"Style · {name}"
        return discord.ui.Select(custom_id=f"pl:style:{uid}", placeholder=ph, options=opts[:25])

    def view(self, member, r: dict) -> discord.ui.View | None:
        if self.impounded(member.id):
            return None
        uid, v = member.id, discord.ui.View(timeout=None)
        styles = self.styles_for(member)
        if r["style"] not in {k for k, _ in styles}:
            r["style"] = "classic"
        def info(k):
            if k.startswith("role:"):
                return "🔒 Staff only · your role's colour, gold trim"
            if k in ("sunset", "bandana"):
                return "⭐ " + STYLE_INFO[k]
            return ("🔒 Staff only · " if k not in MEMBER_KEYS else "") + STYLE_INFO[k]
        if self.clear(member):
            return self.clear_view(member, r, styles, info)
        if self.grouped(member):
            v.add_item(self.style_group_menu(uid, styles, r["style"]))
        else:
            v.add_item(discord.ui.Select(custom_id=f"pl:style:{uid}", placeholder="Style", options=[
                discord.SelectOption(label=lab, value=k, description=info(k)[:100], default=k == r["style"]) for k, lab in styles]))
        v.add_item(discord.ui.Select(custom_id=f"pl:font:{uid}", placeholder="Font", options=[
            discord.SelectOption(label=lab, value=k, default=k == r.get("font", "classic")) for k, lab in FONTS]))
        if not r["style"].startswith("role:"):   # role plates print the role (STAFF, OWNER...) where the slogan goes
            v.add_item(discord.ui.Select(custom_id=f"pl:slogan:{uid}", placeholder="Slogan", options=[
                discord.SelectOption(label=s, value=str(i), default=s == (r.get("slogan") or SLOGANS[0]))
                for i, s in enumerate(SLOGANS)]))
        inks = inks_for(r["style"])
        if len(inks) > 1:
            cur = self.ink(r["style"], r) or "default"
            v.add_item(discord.ui.Select(custom_id=f"pl:ink:{uid}", placeholder="Colour", options=[
                discord.SelectOption(label=lab, value=k, default=k == cur) for k, lab in inks]))
        if r["style"] != "impound":
            v.add_item(discord.ui.Select(custom_id=f"pl:cond:{uid}", placeholder="Condition", options=[
                discord.SelectOption(label=lab, value=k, default=k == r.get("condition", "clean")) for k, lab in CONDITIONS]))
        return v

    def clear_view(self, member, r: dict, styles, info) -> discord.ui.View:
        """The same five menus with plainer wording (PLATE_CLEAR). Values and order are unchanged, so handle() is too."""
        uid, v = member.id, discord.ui.View(timeout=None)
        def o(prefix, emoji, lab, k, cur, desc=None):
            return discord.SelectOption(label=((prefix + ": ") if k == cur else "") + lab, value=k, emoji=emoji,
                                        description=desc[:100] if desc else None, default=k == cur)
        if self.grouped(member):
            v.add_item(self.style_group_menu(uid, styles, r["style"], clear=True))
        else:
            v.add_item(discord.ui.Select(custom_id=f"pl:style:{uid}", placeholder="🏍️ Design (pick your plate)", options=[
                o("Design", "🏍️", lab, k, r["style"], info(k)) for k, lab in styles][:25]))
        cur = r.get("font", "classic")
        v.add_item(discord.ui.Select(custom_id=f"pl:font:{uid}", placeholder="🔤 Font (letter style)", options=[
            o("Font", "🔤", lab, k, cur, FONT_DESC.get(k)) for k, lab in self.fonts_for(member)]))
        adds = self.adds(member) and r["style"] != "impound"
        role = r["style"].startswith("role:")   # role plates print the role (STAFF, OWNER...) where the slogan goes
        if adds:
            v.add_item(self.extras_menu(member, r, o, role))
        elif not role:
            cur = str(SLOGANS.index(r["slogan"])) if r.get("slogan") in SLOGANS else "0"
            v.add_item(discord.ui.Select(custom_id=f"pl:slogan:{uid}", placeholder="💬 Slogan (small print at the bottom)", options=[
                o("Slogan", "💬", s, str(i), cur) for i, s in enumerate(SLOGANS)]))
        inks = inks_for(r["style"])
        fins = self.finishes_for(member, r["style"])
        fin = self.finish(member, r)
        if fins:
            v.add_item(self.letters_menu(member, r, o, inks, fins, fin))
        elif len(inks) > 1:
            cur = self.ink(r["style"], r) or "default"
            v.add_item(discord.ui.Select(custom_id=f"pl:ink:{uid}", placeholder="🎨 Letters (colour of your name)", options=[
                o("Letters", "🎨", "Plate's own colour" if k == "default" else lab, k, cur,
                  "Whatever colour the design comes with" if k == "default" else None) for k, lab in inks]))
        if r["style"] != "impound":
            cur = r.get("condition", "clean")
            if fin and fin.startswith("glow-"):     # glow plates: wear and lights in one menu (Discord allows 5 menus)
                cur = f"{cur}:{r.get('lights') or 'off'}"
                opts = []
                for k, lab in CONDITIONS:
                    for l, ln, e in (("on", "lights on", "💡"), ("off", "lights off", "🌙")):
                        opts.append(o("Wear", e, f"{lab} · {ln}", f"{k}:{l}", cur, WEAR_DESC.get(k)))
                v.add_item(discord.ui.Select(custom_id=f"pl:cond:{uid}", placeholder="🧽 Wear and lights", options=opts))
            else:
                v.add_item(discord.ui.Select(custom_id=f"pl:cond:{uid}", placeholder="🧽 Wear (how worn it looks)", options=[
                    o("Wear", "🧽", lab, k, cur, WEAR_DESC.get(k)) for k, lab in CONDITIONS]))
        return v

    def letters_menu(self, member, r, o, inks, fins, fin) -> discord.ui.Select:
        """Letters with the add-ons: one group at a time (Colours / Special letters / Two-tone / Glow), jumps to the rest."""
        uid = member.id
        cur_group = next((g for g, opts in fins.items() if any(k == fin for k, _, _ in opts)), "plain")
        show = self.showing_ink.get(uid) if getattr(self, "showing_ink", None) else None
        show = show if show in ("plain", *fins) else cur_group
        cur = fin or (self.ink(r["style"], r) or "default")
        if show == "plain":
            opts = [o("Letters", "🎨", "Plate's own colour" if k == "default" else lab, k, cur,
                      "Whatever colour the design comes with" if k == "default" else None) for k, lab in inks]
        else:
            opts = [o("Letters", "🎨", lab, k, cur, d) for k, lab, d in fins[show]]
        for g, emo, n in LETTER_GROUPS:
            if g != show and (g == "plain" or fins.get(g)):
                opts.append(discord.SelectOption(label=f"Show more: {n}", value=f"group:{g}", emoji="📂",
                                                 description={"plain": "Plain colours", "finish": "Chrome and neon",
                                                              "two": "Two colours, top to bottom", "glow": "Glows in the dark"}[g]))
        name = next(n for g, _, n in LETTER_GROUPS if g == show)
        return discord.ui.Select(custom_id=f"pl:ink:{uid}", placeholder=f"🎨 Letters · {name}", options=opts[:25])

    def extras_menu(self, member, r, o, role: bool) -> discord.ui.Select:
        """Slogan, frame & sticker with the add-ons: one group at a time, jumps to the rest. Role plates: frame and sticker."""
        uid = member.id
        groups = [g for g in EXTRA_GROUPS if not (role and g[0] == "slogan")]
        keys = [g for g, _, _ in groups]
        show = self.showing_ext.get(uid) if getattr(self, "showing_ext", None) else None
        show = show if show in keys else keys[0]
        if show == "slogan":
            cur = str(SLOGANS.index(r["slogan"])) if r.get("slogan") in SLOGANS else "0"
            opts = [o("Slogan", "💬", s, str(i), cur) for i, s in enumerate(SLOGANS)]
        elif show == "frame":
            cur = "f:" + (r.get("frame") or "none")
            opts = [o("Frame", "🖼️", lab, f"f:{k}", cur, d) for k, lab, d in FRAMES]
        else:
            cur = "k:" + (r.get("sticker") or "none")
            opts = [o("Sticker", "🏷️", lab, f"k:{k}", cur) for k, lab in STICKERS]
        for g, emo, n in groups:
            if g != show:
                opts.append(discord.SelectOption(label=f"Show more: {n}", value=f"group:{g}", emoji="📂",
                                                 description={"slogan": "Small print at the bottom", "frame": "A frame round your plate",
                                                              "sticker": "A sticker in the corner"}[g]))
        name = next(n for g, _, n in groups if g == show)
        return discord.ui.Select(custom_id=f"pl:slogan:{uid}", placeholder=f"💬 Slogan, frame & sticker · {name}", options=opts[:25])

    def caption(self, member) -> str:
        imp = self.impounded(member.id)
        if imp:
            return f"🚨 {member.mention}'s plate is **impounded** until <t:{int(imp['until'])}:f>."
        if self.clear(member):
            return (f"🪪 {member.mention}'s plate\n-# Change anything with the menus below and your plate updates straight away. "
                    "Only you can change it.")
        return f"🪪 {member.mention}'s plate"

    def check_text(self, m, r: dict | None, text: str, when=None) -> tuple[str, str | None]:
        """The plate text cleaned up, and why it can't be used (None = fine). /plate and the app's plate maker.
        when: how to show the next-change time (Discord timestamp by default)."""
        t = clean_text(text)
        why = text_problem(t)
        if not why and self.name_clash(m, t):
            why = "That's another member's name. Pick something of your own."
        owner = self.taken_by(t)
        if not why and owner and owner != m.id:
            why = "Someone's already got that plate. Plates are one of a kind, so pick another."
        if not why and self.impounded(m.id):
            why = "Your plate's impounded. You can change it once it's released."
        if not why and r and r["text"] != t and time.time() - r.get("changed", 0) < WEEK:
            nxt = r["changed"] + WEEK
            why = f"You can change your plate text once a week. Next change {when(nxt) if when else f'<t:{int(nxt)}:R>'}."
        return t, why

    def set_text(self, m, r: dict | None, t: str) -> dict:
        if not r or r["text"] != t:   # a new plate or new text: HQ activity feed
            import feed
            feed.add("plate", m.id, text=t, new=not r)
        if not r:
            r = {"text": t, "style": "classic", "font": "classic", "slogan": None, "condition": "clean", "changed": time.time()}
            r.update(self.st.get("kept", {}).pop(str(m.id), {}))   # after a staff reset: same look, new text
        elif r["text"] != t:
            r["text"], r["changed"] = t, time.time()
        self.st["plates"][str(m.id)] = r
        self.save()
        return r

    # --- the DPGS HQ app's plate maker (hqweb /plate, 2026-12-10) ----------------------------------------
    def web_options(self, member, r: dict) -> dict:
        """Every choice this member has for this plate, in the same groups and wording as the Discord menus."""
        styles = self.styles_for(member)
        groups = {g: (emo, name, []) for g, emo, name, _ in GROUPS}
        for k, lab in styles:
            groups[group_of(k)][2].append((k, lab, ("🔒 Staff only · " if k not in MEMBER_KEYS and not k.startswith("role:")
                                                     and k not in ("sunset", "bandana", "kosmodo") else "")
                                           + ("Your role's colour, gold trim" if k.startswith("role:") else STYLE_INFO.get(k, ""))))
        adds = self.adds(member)
        letters = [("plain", "Colours", [(k, "Plate's own colour" if k == "default" else lab, "") for k, lab in inks_for(r["style"])])]
        fins = self.finishes_for(member, r["style"])
        letters += [(g, n, fins[g]) for g, _, n in LETTER_GROUPS if g != "plain" and fins.get(g)]
        fin = self.finish(member, r)
        return {"styles": [(g, emo, name, items) for g, (emo, name, items) in groups.items() if items],
                "fonts": [(k, lab, FONT_DESC.get(k, "")) for k, lab in self.fonts_for(member)],
                "letters": letters, "letter": fin or (self.ink(r["style"], r) or "default"),
                "slogans": [] if r["style"].startswith("role:") else SLOGANS,
                "frames": FRAMES if adds else [], "stickers": STICKERS if adds else [],
                "conditions": [(k, lab, WEAR_DESC.get(k, "")) for k, lab in CONDITIONS],
                "lights": bool(fin and fin.startswith("glow-"))}

    def web_apply(self, member, r: dict, data: dict) -> dict:
        """A copy of the plate with the app's choices applied: anything not offered to this member is ignored."""
        r = dict(r)
        if data.get("style") in {k for k, _ in self.styles_for(member)}:
            r["style"] = data["style"]
        if data.get("font") in {k for k, _ in self.fonts_for(member)}:
            r["font"] = data["font"]
        letter = data.get("letter")
        if letter in {k for k, _ in inks_for(r["style"])}:
            r["ink"], r["finish"] = letter, None
        elif letter and any(letter == k for g in self.finishes_for(member, r["style"]).values() for k, _, _ in g):
            r["finish"] = letter
        if data.get("slogan") in SLOGANS:
            r["slogan"] = data["slogan"]
        if self.adds(member):
            if data.get("frame") in {k for k, _, _ in FRAMES}:
                r["frame"] = None if data["frame"] == "none" else data["frame"]
            if data.get("sticker") in {k for k, _ in STICKERS}:
                r["sticker"] = None if data["sticker"] == "none" else data["sticker"]
        if data.get("condition") in {k for k, _ in CONDITIONS}:
            r["condition"] = data["condition"]
        if data.get("lights") in ("on", "off"):
            r["lights"] = data["lights"]
        return r

    # --- plates live in DPGS HQ once it's open to the crew ----------------------------------------------
    def app_only(self) -> bool:
        """From the HQ launch (HQ_PUBLIC=on, Shane 2026-12-11) plates are made and changed in the app, not in Discord.
        Staff tools (impound, reset) stay here."""
        return os.environ.get("HQ_PUBLIC") == "on" and getattr(self.bot, "hq", None) is not None

    async def to_app(self, interaction: discord.Interaction):
        m = interaction.user
        if not self.rec(m.id) and not self.earned(m):
            return await interaction.response.send_message(self.EARNED_MSG, ephemeral=True)
        v = discord.ui.View()
        v.add_item(discord.ui.Button(label="Open plate maker", emoji="🪪", url=self.bot.hq.link_for(m.id) + "&next=/plate"))
        await interaction.response.send_message(
            "🪪 **Plates are made in DPGS HQ now.** Tap below to design yours: text, design, font, colours, the lot. "
            "It goes on the wall here when you save it.\n-# The button logs you straight in. It works once and runs out in 10 minutes.",
            view=v, ephemeral=True)

    # --- /plate ------------------------------------------------------------------------------------
    async def command(self, interaction: discord.Interaction, text: str | None, post_to=None):
        """/plate, or the wall's 🪪 Make my plate form (post_to = #bot-cmds: the plate goes there, with a link back)."""
        m, ch = interaction.user, (post_to or interaction.channel)
        if self.app_only():
            return await self.to_app(interaction)
        mode = self.access()
        if m.id != SHANE and (mode == "off" or (mode == "staff" and not self.is_staff(m))):
            return await interaction.response.send_message("🪪 Plates aren't open yet. Keep an eye on announcements!",
                                                           ephemeral=True)
        if not any(getattr(ch, "name", "").endswith(c) for c in CHANNELS) and not self.is_staff(m):
            where = next((c.mention for c in interaction.guild.text_channels if c.name.endswith("bot-cmds")), "#bot-cmds")
            return await interaction.response.send_message(f"Plates are made in {where}.", ephemeral=True)
        r = self.rec(m.id)
        if not r and not self.earned(m):
            return await interaction.response.send_message(self.EARNED_MSG, ephemeral=True)
        if text is None:
            if not r:
                return await interaction.response.send_message("You haven't got a plate yet. Make one: `/plate BLACKI`.",
                                                               ephemeral=True)
        else:
            t, why = self.check_text(m, r, text)
            if why:
                return await interaction.response.send_message(why, ephemeral=True)
            r = self.set_text(m, r, t)
        await interaction.response.defer(thinking=True, ephemeral=post_to is not None)
        try:
            f = await self.render(m, r)
            if post_to is not None:
                msg = await post_to.send(self.caption(m), file=f, view=self.view(m, r),
                                         allowed_mentions=discord.AllowedMentions(users=[m]))
                await interaction.followup.send(f"🪪 Your plate is ready in {post_to.mention}: {msg.jump_url}\n"
                                                "Use the menus under it to change the design, font, slogan and colour.",
                                                ephemeral=True)
            else:
                await interaction.followup.send(self.caption(m), file=f, view=self.view(m, r),
                                                allowed_mentions=discord.AllowedMentions.none())
            log.info("plates: %s -> %s", m, r["text"])
        except Exception:
            log.exception("plates: render failed for %s", m)
            await interaction.followup.send("Couldn't draw your plate just now. Try again in a minute.", ephemeral=True)
        self.schedule_wall(interaction.guild)

    # --- dropdowns and impound -------------------------------------------------------------------------
    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if cid in ("pl:make", "pl:makeform") and self.app_only():
            return await self.to_app(interaction) or True
        if cid == "pl:make":                       # 🪪 Make my plate on the wall: ask for the text
            r = self.rec(interaction.user.id)
            if not r and not self.earned(interaction.user):
                return await interaction.response.send_message(self.EARNED_MSG, ephemeral=True) or True
            await interaction.response.send_modal(MakeForm(r["text"] if r else None))
            return True
        if cid == "pl:makeform":
            text = next((c.get("value") for row in interaction.data.get("components", [])
                         for c in (row.get("components") or [row.get("component") or {}])
                         if c.get("custom_id") == "pl:text"), "") or ""
            g = interaction.guild
            cmds = next((c for c in g.text_channels if c.name.endswith("bot-cmds")), None) if g else None
            if not cmds:
                return await interaction.response.send_message("Type `/plate` in #bot-cmds to make yours.",
                                                               ephemeral=True) or True
            await self.command(interaction, text, post_to=cmds)
            return True
        if interaction.type != discord.InteractionType.component:
            return False
        if not cid.startswith("pl:"):
            return False
        _, field, uid = cid.split(":")
        value = ((interaction.data or {}).get("values") or [""])[0]
        if field in ("style", "font", "slogan", "ink", "cond") and self.app_only():
            return await self.to_app(interaction) or True
        try:
            if field in ("toolimp", "toolrst"):
                target = interaction.guild.get_member(int(uid)) if interaction.guild else None
                if not target:
                    return await interaction.response.send_message("They're not in the server any more.",
                                                                   ephemeral=True) or True
                return await (self.impound_menu if field == "toolimp" else self.reset_menu)(interaction, target) or True
            if field == "imp":
                return await self.apply_impound(interaction, int(uid), value) or True
            if field in ("rst", "rstno"):
                return await self.apply_reset(interaction, int(uid), field == "rst") or True
            if interaction.user.id != int(uid):
                return await interaction.response.send_message("That's someone else's plate. Make your own with `/plate`.",
                                                               ephemeral=True) or True
            m, r = interaction.user, self.rec(int(uid))
            if m.id in self.busy:
                return await interaction.response.send_message("Still drawing your last change, give it a second.",
                                                               ephemeral=True) or True
            if not r or self.impounded(m.id):
                return await interaction.response.send_message("You can't change this plate right now.", ephemeral=True) or True
            if value.startswith("group:"):   # grouped menus: just show another group
                {"style": self.showing, "ink": self.showing_ink, "slogan": self.showing_ext}.get(field, {})[m.id] = value[6:]
                return await interaction.response.edit_message(view=self.view(m, r)) or True
            if field == "style" and value in {k for k, _ in self.styles_for(m)}:
                r["style"] = value
                self.showing.pop(m.id, None)
            elif field == "font" and value in {k for k, _ in self.fonts_for(m)}:
                r["font"] = value
            elif field == "slogan" and value.isdigit() and int(value) < len(SLOGANS):
                r["slogan"] = SLOGANS[int(value)]
            elif field == "slogan" and value.startswith("f:") and self.adds(m) and value[2:] in {k for k, _, _ in FRAMES}:
                r["frame"] = None if value[2:] == "none" else value[2:]
            elif field == "slogan" and value.startswith("k:") and self.adds(m) and value[2:] in {k for k, _ in STICKERS}:
                r["sticker"] = None if value[2:] == "none" else value[2:]
            elif field == "ink" and value in {k for k, _ in inks_for(r["style"])}:
                r["ink"] = value
                r["finish"] = None
            elif field == "ink" and any(value == k for g in self.finishes_for(m, r["style"]).values() for k, _, _ in g):
                r["finish"] = value
            elif field == "cond" and value in {k for k, _ in CONDITIONS}:
                r["condition"] = value
            elif field == "cond" and ":" in value and value.split(":")[0] in {k for k, _ in CONDITIONS} and value.split(":")[1] in ("on", "off"):
                r["condition"], r["lights"] = value.split(":")
            else:
                return await interaction.response.send_message("That option isn't available to you.", ephemeral=True) or True
            self.save()
            await interaction.response.defer()
            self.busy.add(m.id)
            try:
                f = await self.render(m, r)
            finally:
                self.busy.discard(m.id)
            try:
                await interaction.edit_original_response(content=self.caption(m), attachments=[f], view=self.view(m, r))
            except discord.NotFound:  # the plate message was deleted while it was drawing: post it fresh
                await interaction.followup.send(self.caption(m), file=await self.render(m, r), view=self.view(m, r),
                                                allowed_mentions=discord.AllowedMentions.none())
            self.schedule_wall(interaction.guild)
        except Exception:
            log.exception("plates: %s failed", cid)
            if not interaction.response.is_done():
                await interaction.response.send_message("Something went wrong. Try again in a minute.", ephemeral=True)
        return True

    async def reset_menu(self, interaction: discord.Interaction, member: discord.Member):
        """Member menu › Apps › Reset plate (staff): free a plate text that copies or impersonates someone."""
        if not self.is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can reset plates.", ephemeral=True)
        r = self.rec(member.id)
        if not r:
            return await interaction.response.send_message(f"{member.display_name} hasn't made a plate yet.", ephemeral=True)
        v = discord.ui.View(timeout=300)
        v.add_item(discord.ui.Button(label="Reset plate", emoji="🔁", style=discord.ButtonStyle.danger, custom_id=f"pl:rst:{member.id}"))
        v.add_item(discord.ui.Button(label="Cancel", custom_id=f"pl:rstno:{member.id}"))
        await interaction.response.send_message(
            f"Reset **{member.display_name}**'s plate **{r['text']}**?\nTheir text is wiped and **{r['text']}** is free for someone "
            "else. They keep their style, font and colours, and can pick new text straight away.", view=v, ephemeral=True)

    async def apply_reset(self, interaction: discord.Interaction, uid: int, confirm: bool):
        if not self.is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can reset plates.", ephemeral=True)
        if not confirm:
            return await interaction.response.edit_message(content="Cancelled. Nothing changed.", view=None)
        r = self.st["plates"].pop(str(uid), None)
        member = interaction.guild.get_member(uid)
        if not r:
            return await interaction.response.edit_message(content="That plate's already gone.", view=None)
        self.st.setdefault("kept", {})[str(uid)] = {k: r[k] for k in ("style", "font", "slogan", "condition", "ink") if k in r}
        self.st["impound"].pop(str(uid), None)
        (CACHE / f"{uid}.png").unlink(missing_ok=True)
        self.save()
        who = member.display_name if member else str(uid)
        await interaction.response.edit_message(content=f"✅ Reset **{who}**'s plate. **{r['text']}** is free again.", view=None)
        log.info("plates: %s reset %s's plate %s", interaction.user, who, r["text"])
        if member:
            bc = next((c.mention for c in interaction.guild.text_channels if c.name.endswith("bot-cmds")), "#bot-cmds")
            try:
                await member.send(f"🔁 **Staff reset your DPGS plate** (it was **{r['text']}**).\nPick a new one with `/plate` "
                                  f"in {bc}. You can do it straight away, the weekly limit doesn't count this time.")
            except discord.HTTPException:
                pass
        try:
            import stafflog
            ch = await stafflog.target(self.bot, interaction.guild, "mod")
            if ch:
                await ch.send(f"🔁 **Plate reset** · {member.mention if member else uid} (`{r['text']}`) by {interaction.user.mention}",
                              allowed_mentions=discord.AllowedMentions.none())
        except Exception:
            log.exception("plates: couldn't log reset")
        self.schedule_wall(interaction.guild)

    async def tools_menu(self, interaction: discord.Interaction, member: discord.Member):
        """Member menu › Apps › Plate tools (staff): Impound or Reset, as buttons (Discord allows only 5 member-menu
        commands, so the two old menu items share one since 2026-12-09)."""
        if not self.is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        if not self.rec(member.id):
            return await interaction.response.send_message(f"{member.display_name} hasn't made a plate yet.", ephemeral=True)
        v = discord.ui.View(timeout=300)
        v.add_item(discord.ui.Button(label="Impound", emoji="🚨", style=discord.ButtonStyle.danger,
                                     custom_id=f"pl:toolimp:{member.id}"))
        v.add_item(discord.ui.Button(label="Reset text", emoji="🔁", style=discord.ButtonStyle.secondary,
                                     custom_id=f"pl:toolrst:{member.id}"))
        await interaction.response.send_message(f"🪪 **{member.display_name}**'s plate: what do you want to do?",
                                                view=v, ephemeral=True)

    async def impound_menu(self, interaction: discord.Interaction, member: discord.Member):
        """Member menu › Apps › Impound plate (staff)."""
        if not self.is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can impound plates.", ephemeral=True)
        if not self.rec(member.id):
            return await interaction.response.send_message(f"{member.display_name} hasn't made a plate yet.", ephemeral=True)
        v = discord.ui.View(timeout=300)
        opts = [discord.SelectOption(label=f"{d} day{'s' if d > 1 else ''}", value=str(d)) for d in (1, 3, 7)]
        if self.impounded(member.id):
            opts.append(discord.SelectOption(label="Release now", value="0"))
        v.add_item(discord.ui.Select(custom_id=f"pl:imp:{member.id}", placeholder="Impound for…", options=opts))
        await interaction.response.send_message(f"Impound **{member.display_name}**'s plate?", view=v, ephemeral=True)

    async def apply_impound(self, interaction: discord.Interaction, uid: int, value: str):
        if not self.is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can impound plates.", ephemeral=True)
        member = interaction.guild.get_member(uid)
        if not member or not self.rec(uid):
            return await interaction.response.edit_message(content="They've no plate (or left).", view=None)
        if value == "0":
            self.st["impound"].pop(str(uid), None)
            msg = f"✅ Released **{member.display_name}**'s plate."
        else:
            until = time.time() + int(value) * 86400
            self.st["impound"][str(uid)] = {"until": until, "by": interaction.user.id}
            msg = f"🚨 Impounded **{member.display_name}**'s plate until <t:{int(until)}:f>."
        self.save()
        await interaction.response.edit_message(content=msg, view=None)
        f = await self.render(member, self.rec(uid))   # also refreshes the cached image for /rider and the wall
        await self.tell_impound(interaction.guild, interaction.user, member, value, f)
        self.schedule_wall(interaction.guild)
        log.info("plates: %s set impound %s on %s", interaction.user, value, member)

    async def tell_impound(self, g, staff, member, value: str, f: discord.File):
        """DM the member and note it in the staff Mod log."""
        released = value == "0"
        until = self.st["impound"].get(str(member.id), {}).get("until", 0)
        try:
            if released:
                await member.send("✅ Your DPGS plate has been released. You can change it again with `/plate`.")
            else:
                await member.send(f"🚨 Your DPGS plate has been **impounded** by staff until <t:{int(until)}:f>. "
                                  "You can't change it until then.", file=f)
        except discord.HTTPException:
            pass  # DMs closed
        try:
            import stafflog
            ch = await stafflog.target(self.bot, g, "mod")
            if ch:
                what = "released" if released else f"impounded for {value} day{'s' if value != '1' else ''}"
                await ch.send(f"🚨 **Plate {what}** · {member.mention} (`{self.rec(member.id)['text']}`) by {staff.mention}",
                              allowed_mentions=discord.AllowedMentions.none())
        except Exception:
            log.exception("plates: couldn't log impound")

    def on_member_left(self, member):
        """A member who leaves gives up their plate text (and any impound)."""
        if self.st["plates"].pop(str(member.id), None) is not None:
            self.st["impound"].pop(str(member.id), None)
            (CACHE / f"{member.id}.png").unlink(missing_ok=True)
            self.save()
            log.info("plates: %s left, plate freed", member)
            self.schedule_wall(member.guild)

    async def tick(self, g: discord.Guild):
        """Hourly: release plates whose impound has run out."""
        gone = [u for u, i in self.st["impound"].items() if i["until"] <= time.time()]
        for u in gone:
            del self.st["impound"][u]
            m = g.get_member(int(u))
            if m and self.rec(int(u)):
                await self.render(m, self.rec(int(u)))
        if gone:
            self.save()
            self.schedule_wall(g)

    @staticmethod
    def earned(member) -> bool:
        """Plates are earned (Shane 2026-12-11): in the crew (passed a tryout) or staff. Plates made before this stay."""
        import crew
        return member.id == SHANE or Plates.is_staff(member) or crew.rank_of(member) is not None

    EARNED_MSG = '🪪 **Plates are earned.** Pass your DPGS tryout to unlock yours: hop in 🎙️ Main VC and ask staff for a tryout.'

    def access(self) -> str:
        """off / staff / everyone. Set with /plateaccess; until then from PLATES in .env (on = everyone)."""
        mode = self.st.get("access") or {"on": "everyone"}.get(os.environ.get("PLATES", "off"), os.environ.get("PLATES", "off"))
        return mode if mode in ACCESS else "off"

    async def set_access(self, interaction: discord.Interaction, mode: str):
        if interaction.user.id != SHANE:
            return await interaction.response.send_message("Only TopDog can change that.", ephemeral=True)
        self.st["access"] = mode
        self.save()
        say = {"off": "🔒 Plates are **closed** (only you can use `/plate`).",
               "staff": "🔓 Plates are open for **staff only** (Higher Ups and up).",
               "everyone": "🟢 Plates are open for **everyone**."}[mode]
        await interaction.response.send_message(say, ephemeral=True)
        log.info("plates: access set to %s", mode)
        await self.wall_visibility(interaction.guild, mode)

    async def blank_plate(self) -> bytes | None:
        """A blank Temp Tag for /rider cards of members with no plate yet (redrawn each month for the expiry year)."""
        month, year = now_month_year()
        p = CACHE / f"_blank-{month}{year}.png"
        if not p.exists():
            try:
                async with self.gate:
                    proc = await asyncio.create_subprocess_exec(sys.executable, "-m", "platekit.render", cwd=str(HERE),
                                                                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                                stderr=asyncio.subprocess.PIPE)
                    spec = {"text": "", "style": "temptag", "condition": "clean", "month": month, "year": year}
                    png, _ = await asyncio.wait_for(proc.communicate(json.dumps(spec).encode()), 60)
                if not png.startswith(b"\x89PNG"):
                    return None
                p.write_bytes(png)
            except Exception:
                log.exception("plates: blank plate failed")
                return None
        return p.read_bytes()

    def cached(self, uid: int) -> Path | None:
        p = CACHE / f"{uid}.png"
        return p if p.exists() else None

    # --- plate wall (2026-12-02; design approved in previews) ------------------------------------------
    WALL_CH = "plate-wall"
    ROLE_ORDER = ["founder", "owner", "coowner", "staff", "higherups"]
    PAGE = 24

    def wall_channel(self, g):
        return next((c for c in getattr(g, "text_channels", []) if c.name.endswith(self.WALL_CH)), None)

    def schedule_wall(self, g):
        """Redraw the wall a few seconds after the last change (a burst of changes = one redraw)."""
        if not g or not self.wall_channel(g):
            return
        self.wall_dirty = True
        if getattr(self, "wall_task", None) and not self.wall_task.done():
            return
        self.wall_task = asyncio.get_running_loop().create_task(self._wall_loop(g))

    async def _wall_loop(self, g):
        try:
            while getattr(self, "wall_dirty", False):
                self.wall_dirty = False
                await asyncio.sleep(15)
                await self.update_wall(g)
        except Exception:
            log.exception("plates: wall update failed")

    def wall_items(self, g):
        """(staff, riders): [png path, name, label] each. Staff in role order, riders in the order plates were made."""
        staff, riders = [], []
        for uid, r in self.st["plates"].items():
            m = g.get_member(int(uid))
            p = self.cached(int(uid))
            if not m or not p:
                continue
            name = wall_name(m)
            rk = role_key(m) if self.is_staff(m) else None
            label = "IMPOUNDED" if self.impounded(m.id) else (ROLE_LABEL[rk].upper() if rk else None)
            look = json.dumps(self.spec(m, r), sort_keys=True)                    # what the plate looks like right now
            (staff if rk else riders).append((self.ROLE_ORDER.index(rk) if rk else 0, str(p), name, label, look))
        staff.sort(key=lambda t: (t[0], t[2].lower()))
        self.wall_looks = {"staff": [t[2:] for t in staff], "riders": [t[2:] for t in riders]}
        return [list(t[1:4]) for t in staff], [list(t[1:4]) for t in riders]

    async def draw_wall(self, spec: dict) -> bytes:
        async with self.gate:
            proc = await asyncio.create_subprocess_exec(sys.executable, "-m", "platekit.wall", cwd=str(HERE),
                                                        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                        stderr=asyncio.subprocess.PIPE)
            img, err = await asyncio.wait_for(proc.communicate(json.dumps(spec).encode()), 90)
        if proc.returncode or not img:
            raise RuntimeError(f"wall render failed: {err.decode(errors='replace')[-400:]}")
        return img

    async def update_wall(self, g):
        ch = self.wall_channel(g)
        if not ch:
            return
        for uid, r in self.st["plates"].items():            # make sure every plate has an image to show
            m = g.get_member(int(uid))
            if m and not self.cached(int(uid)):
                await self.render(m, r)
        staff, riders = self.wall_items(g)
        updated = dt.datetime.now(UK).strftime("%-d %b %Y · %H:%M")
        pages = [riders[i:i + self.PAGE] for i in range(0, len(riders), self.PAGE)] or [[]]
        n = len(pages)
        msgs = [("🔒 **Staff**", {"title": "STAFF", "accent": "staff", "items": staff[:self.PAGE],
                                   "sub": f"{len(staff)} PLATE{'S' if len(staff) != 1 else ''}"})]
        for k, pg in enumerate(pages):
            sub = f"{len(riders)} PLATE{'S' if len(riders) != 1 else ''}" + (f" · PAGE {k + 1} OF {n}" if n > 1 else "")
            msgs.append((f"🏍️ **Riders**{f' · page {k + 1}' if n > 1 else ''}"
                         + (" · want yours on here? Tap **🪪 Make my plate** 👇" if k == n - 1 else ""),
                         {"title": "RIDERS", "accent": "riders", "items": pg, "sub": sub}))
        ids = self.st.get("wall_msgs") if isinstance(self.st.get("wall_msgs"), list) else []
        new_ids = []
        import hashlib
        sigs = self.st.get("wall_sigs") if isinstance(self.st.get("wall_sigs"), list) else []
        new_sigs = []
        for k, (text, spec) in enumerate(msgs):
            # a section is only redrawn when a plate, name or badge on it changed (dropdown spam = one redraw, one section)
            part = self.wall_looks["staff"] if k == 0 else self.wall_looks["riders"][(k - 1) * self.PAGE:k * self.PAGE]
            sig = hashlib.sha1(json.dumps([text, spec["sub"], part]).encode()).hexdigest()
            new_sigs.append(sig)
            if k < len(ids) and k < len(sigs) and sigs[k] == sig:
                new_ids.append(ids[k])
                continue
            img = await self.draw_wall({**spec, "updated": updated})
            f = discord.File(io.BytesIO(img), filename=f"plate-wall-{k}.jpg")
            mid = ids[k] if k < len(ids) else None
            v = make_view() if k == len(msgs) - 1 else None   # the button sits under the last section
            try:
                if mid:
                    await ch.get_partial_message(mid).edit(content=text, attachments=[f], view=v)
                    new_ids.append(mid)
                    continue
            except discord.HTTPException:
                pass
            sent = await ch.send(text, file=f, view=v or discord.utils.MISSING,
                                 allowed_mentions=discord.AllowedMentions.none())
            new_ids.append(sent.id)
        for mid in ids[len(msgs):]:                           # fewer pages than before: remove the spare ones
            try:
                await ch.get_partial_message(mid).delete()
            except discord.HTTPException:
                pass
        self.st["wall_msgs"] = new_ids
        self.st["wall_sigs"] = new_sigs
        self.save()
        changed = sum(1 for k, x in enumerate(new_sigs) if k >= len(sigs) or sigs[k] != x)
        log.info("plates: wall checked (%s staff, %s riders), %s section(s) redrawn", len(staff), len(riders), changed)

    async def wall_visibility(self, g, mode: str):
        """The wall is staff-only until plates open to everyone, then Verified members can see it (still read-only)."""
        ch = self.wall_channel(g)
        verified = discord.utils.get(g.roles, name="Verified")
        if not ch or not verified:
            return
        try:
            if mode == "everyone":
                await ch.set_permissions(verified, view_channel=True, send_messages=False, add_reactions=False,
                                         create_public_threads=False, create_private_threads=False,
                                         send_messages_in_threads=False, reason="Plates open to everyone")
            else:
                await ch.set_permissions(verified, overwrite=None, reason="Plates not open to everyone")
        except discord.HTTPException:
            log.exception("plates: couldn't change plate-wall visibility")
