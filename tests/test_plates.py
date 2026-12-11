"""Offline tests for plates.py (and a few real renders through platekit)."""
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import plates as pm  # noqa: E402


def setUpModule():   # these tests describe the menus before the 4 Dec launch; pin the launch times into the future
    pm.NEW_AT = pm.ADD_AT = time.time() + 10 * 365 * 86400


def role(name, pos):
    return NS(name=name, position=pos)


class FakeGuild:
    def __init__(self, owner_id=1, members=()):
        self.owner_id, self.members = owner_id, list(members)
        self.roles = []  # no staff floor role: staff = the administrator flag


def member(uid, name="rider", roles=(), staff=False, guild=None):
    g = guild or FakeGuild()
    m = NS(id=uid, display_name=name, name=name.lower(), bot=False, roles=list(roles), guild=g,
           guild_permissions=NS(administrator=staff), top_role=role("x", 0))
    return m


def box():
    b = pm.Plates.__new__(pm.Plates)
    b.st = {"plates": {}, "impound": {}}
    b.save = lambda: None
    b.busy = set()
    b.showing, b.showing_ink, b.showing_ext = {}, {}, {}
    return b


class Text(unittest.TestCase):
    def test_clean_and_rules(self):
        self.assertEqual(pm.clean_text("  blacki  69 "), "BLACKI 69")
        self.assertEqual(pm.clean_text("José"), "JOSE")
        self.assertIsNone(pm.text_problem("BLACKI"))
        self.assertIn("8", pm.text_problem("TOOLONGNAME"))
        self.assertIn("Letters", pm.text_problem("HI!"))
        self.assertIsNotNone(pm.text_problem(""))

    def test_filter_catches_lookalikes(self):
        for bad in ("SH1T", "FUCK", "N1GG4", "D I C K"):
            self.assertIsNotNone(pm.text_problem(pm.clean_text(bad)), bad)
        self.assertIsNone(pm.text_problem("KINGPIN"))
        for ok in ("GRAPE", "ESSEX", "CANAL", "SPICY", "COCOON", "RACCOON", "PEACOCK", "SCUMBAG"):
            self.assertIsNone(pm.text_problem(ok), ok)
        self.assertIsNotNone(pm.text_problem("SEXY"))
        self.assertIsNotNone(pm.text_problem("GRAPECUM"))


class Access(unittest.TestCase):
    def test_role_key_picks_highest(self):
        m = member(5, roles=[role("Staff", 3), role("Owner 🌐", 9), role("Co-Owner", 8)])
        self.assertEqual(pm.role_key(m), "owner")
        self.assertEqual(pm.role_key(member(6, roles=[role("Co-Owner", 8)])), "coowner")
        self.assertIsNone(pm.role_key(member(7, roles=[role("Certi Rider", 2)])))

    def test_styles_by_person(self):
        b = box()
        plain = [k for k, _ in b.styles_for(member(9))]
        self.assertEqual(len(plain), 11)
        self.assertNotIn("carbon", plain)
        staff = [k for k, _ in b.styles_for(member(9, roles=[role("Staff", 3)], staff=True))]
        self.assertIn("carbon", staff); self.assertIn("role:staff", staff); self.assertNotIn("sunset", staff)
        self.assertIn("sunset", [k for k, _ in b.styles_for(member(pm.SHANE, staff=True))])
        self.assertIn("bandana", [k for k, _ in b.styles_for(member(pm.KINGPIN))])
        self.assertNotIn("bandana", [k for k, _ in b.styles_for(member(1, guild=FakeGuild(owner_id=1)))])
        self.assertNotIn("impound", staff)
        self.assertIn("kosmodo", [k for k, _ in b.styles_for(member(pm.RACER))])
        self.assertNotIn("kosmodo", plain)

    def test_ink_rules(self):
        self.assertNotIn("white", [k for k, _ in pm.inks_for("dontpanic")])
        self.assertNotIn("black", [k for k, _ in pm.inks_for("classic")])
        self.assertEqual(pm.inks_for("impound"), [("default", "Default")])
        self.assertIsNone(pm.Plates.ink("dontpanic", {"ink": "white"}))      # hidden colour falls back to the style's own
        self.assertEqual(pm.Plates.ink("classic", {"ink": "cyan"}), "cyan")

    def test_spec_condition_only_for_member_styles(self):
        b = box(); m = member(9, roles=[role("Staff", 3)], staff=True)
        r = {"text": "BLACKI", "style": "carbon", "condition": "beat"}
        self.assertEqual(b.spec(m, r)["condition"], "beat")             # staff plates take a condition too now
        r["style"] = "classic"
        self.assertEqual(b.spec(m, r)["condition"], "beat")

    def test_lost_staff_falls_back(self):
        b = box()
        self.assertEqual(b.spec(member(9), {"text": "A", "style": "gold"})["style"], "classic")


class Ownership(unittest.TestCase):
    def test_unique_and_name_clash(self):
        b = box(); b.st["plates"]["2"] = {"text": "BLACKI", "style": "classic"}
        self.assertEqual(b.taken_by("BLACKI"), 2)
        self.assertIsNone(b.taken_by("JAY"))
        g = FakeGuild(members=[member(3, "Rapids")])
        self.assertTrue(b.name_clash(member(4, "me", guild=g), "RAPIDS"))
        self.assertFalse(b.name_clash(member(3, "Rapids", guild=g), "RAPIDS"))

    def test_impound_and_expiry(self):
        import asyncio
        b = box(); b.st["impound"]["5"] = {"until": time.time() + 60, "by": 1}
        self.assertTrue(b.impounded(5))
        self.assertEqual(b.spec(member(5), {"text": "A", "style": "classic"})["style"], "impound")
        b.st["impound"]["5"]["until"] = time.time() - 1
        self.assertFalse(b.impounded(5))
        asyncio.run(b.tick(NS(get_member=lambda u: None)))
        self.assertEqual(b.st["impound"], {})


class Launch(unittest.TestCase):
    def test_closed_until_plates_on(self):
        import asyncio, os
        b = box(); said = []
        async def send(msg, **k): said.append(msg)
        it = NS(user=member(5), channel=NS(name="bot-cmds"), response=NS(send_message=send))
        os.environ["PLATES"] = "off"
        asyncio.run(b.command(it, "TEST"))
        self.assertIn("aren't open", said[0])
        self.assertEqual(b.st["plates"], {})
        b.st["access"] = "staff"                      # staff-only stage: a member is still turned away
        asyncio.run(b.command(it, "TEST"))
        self.assertIn("aren't open", said[1])
        self.assertEqual(b.access(), "staff")


class Wall(unittest.TestCase):
    def test_staff_first_in_role_order_riders_after(self):
        import tempfile
        b = box()
        tmp = Path(tempfile.mkdtemp())
        ms = {1: member(1, "Rider", roles=[role("Verified", 1)]),
              2: member(2, "Shane", roles=[role("Staff", 3)], staff=True),
              3: member(3, "Show", roles=[role("Founder 👑", 9)], staff=True)}
        g = NS(get_member=lambda u: ms.get(u))
        for u in ms:
            b.st["plates"][str(u)] = {"text": f"P{u}", "style": "classic"}
            (tmp / f"{u}.png").write_bytes(b"x")
        old = pm.CACHE; pm.CACHE = tmp
        try:
            staff, riders = b.wall_items(g)
        finally:
            pm.CACHE = old
        self.assertEqual([s[1] for s in staff], ["Show", "Shane"])
        self.assertEqual([s[2] for s in staff], ["FOUNDER", "STAFF"])
        self.assertEqual([r[1] for r in riders], ["Rider"])
        self.assertEqual(len(b.wall_looks["staff"]), 2)       # looks recorded for the redraw-only-on-change check

    def test_wall_image_renders(self):
        import json, subprocess, sys as _s
        p = Path(__file__).resolve().parent.parent
        b = box(); m = member(424243)
        import asyncio
        b.gate = asyncio.Semaphore(2)
        asyncio.run(b.render(m, {"text": "WALL", "style": "navy"}))
        spec = {"title": "RIDERS", "sub": "1 PLATE", "accent": "riders", "updated": "now",
                "items": [[str(pm.CACHE / "424243.png"), "Wall", None]]}
        out = subprocess.run([_s.executable, "-m", "platekit.wall"], input=json.dumps(spec).encode(), cwd=p, capture_output=True)
        (pm.CACHE / "424243.png").unlink()
        self.assertTrue(out.stdout[:2] == b"\xff\xd8", out.stderr[-300:])
        empty = subprocess.run([_s.executable, "-m", "platekit.wall"], input=json.dumps({**spec, "items": []}).encode(), cwd=p,
                               capture_output=True)
        self.assertTrue(empty.stdout[:2] == b"\xff\xd8", empty.stderr[-300:])


class Earned(unittest.TestCase):
    def test_only_crew_or_staff_can_make_one(self):
        import plates, crew
        rider = NS(id=7, roles=[], guild=None)
        with mock.patch.object(plates.Plates, "is_staff", staticmethod(lambda m: False)):
            with mock.patch.object(crew, "rank_of", lambda m: None):
                self.assertFalse(plates.Plates.earned(rider))      # just joined and verified: no plate yet
            with mock.patch.object(crew, "rank_of", lambda m: crew.PROSPECT):
                self.assertTrue(plates.Plates.earned(rider))       # passed the tryout


class Reset(unittest.TestCase):
    def test_reset_frees_text_keeps_look_waives_limit(self):
        import asyncio
        b = box(); b.schedule_wall = lambda g: None; b.bot = None
        b.earned = lambda m: True   # a crew member (plates are earned since 2026-12-11)
        b.st["plates"]["5"] = {"text": "RAPIDS", "style": "pink", "font": "slab", "ink": "white", "changed": time.time()}
        said = []
        async def edit(content=None, view=None): said.append(content)
        it = NS(user=member(1, staff=True), guild=NS(get_member=lambda u: None, text_channels=[]),
                response=NS(edit_message=edit, send_message=edit))
        asyncio.run(b.apply_reset(it, 5, True))
        self.assertIsNone(b.taken_by("RAPIDS"))
        self.assertIn("free again", said[0])
        self.assertEqual(b.st["kept"]["5"]["style"], "pink")
        # their next /plate: new text straight away, same look
        async def send(msg, **k): said.append(msg)
        async def defer(**k): pass
        got = []
        async def render(m, r): got.append(dict(r)); return NS()
        b.render = render; b.view = lambda m, r: None
        it2 = NS(user=member(5, "Jay"), channel=NS(name="bot-cmds"), guild=FakeGuild(),
                 response=NS(send_message=send, defer=defer), followup=NS(send=lambda *a, **k: asyncio.sleep(0)))
        b.st["access"] = "everyone"
        asyncio.run(b.command(it2, "JAYJAY"))
        self.assertEqual(b.rec(5)["text"], "JAYJAY")
        self.assertEqual(b.rec(5)["style"], "pink")
        self.assertNotIn("5", b.st["kept"])

    def test_members_cannot_reset(self):
        import asyncio
        b = box(); said = []
        async def send(msg, **k): said.append(msg)
        asyncio.run(b.reset_menu(NS(user=member(2), response=NS(send_message=send)), member(5)))
        self.assertIn("Only staff", said[0])


class Leaving(unittest.TestCase):
    def test_leaver_frees_text(self):
        b = box(); b.st["plates"]["7"] = {"text": "JAY", "style": "classic"}; b.st["impound"]["7"] = {"until": time.time() + 99}
        b.schedule_wall = lambda g: None
        b.on_member_left(NS(id=7, guild=None))
        self.assertIsNone(b.taken_by("JAY")); self.assertEqual(b.st["impound"], {})


class Render(unittest.TestCase):
    def test_render_through_the_bot_path(self):
        import asyncio
        b = box(); b.gate = asyncio.Semaphore(2)
        m = member(424242)
        f = asyncio.run(b.render(m, {"text": "TEST", "style": "navy", "font": "slab"}))
        self.assertEqual(f.filename, "plate.png")
        (pm.CACHE / "424242.png").unlink()

    def test_real_renders(self):
        from platekit import render
        for spec in ({"text": "KINGPIN", "style": "classic", "condition": "beat", "font": "western", "slogan": "RIDE OR DIE"},
                     {"text": "JAY", "style": "yankton", "condition": "used", "font": "oldenglish"},
                     {"text": "BOSS", "style": "role:owner"},
                     {"text": "RACER", "style": "kosmodo", "ink": "pink"},
                     {"text": "JAY", "style": "carbon", "ink": "gold", "slogan": "DON'T PANIC • JUST RIDE"}):
            png = render.render(spec, width=400)
            self.assertTrue(png.startswith(b"\x89PNG"), spec["style"])


class ClearMenus(unittest.TestCase):
    """PLATE_CLEAR (2026-12-03): plainer wording, same values and order as the old menus."""
    def views(self, m, r, mode):
        import os
        old = os.environ.get("PLATE_CLEAR"); os.environ["PLATE_CLEAR"] = mode
        try:
            b = box(); b.showing = {}
            return b.view(m, dict(r))
        finally:
            os.environ.pop("PLATE_CLEAR") if old is None else os.environ.__setitem__("PLATE_CLEAR", old)

    def test_same_values_new_words(self):
        import os
        os.environ.setdefault("PLATE_GROUPS", "everyone")
        m = member(7, "Jay")
        r = {"text": "JAY", "style": "classic", "font": "slab", "slogan": "FULL SEND", "condition": "used", "ink": "red"}
        old, new = self.views(m, r, "off"), self.views(m, r, "everyone")
        self.assertEqual(len(old.children), len(new.children))
        for a, b in zip(old.children, new.children):
            self.assertEqual(a.custom_id, b.custom_id)
            self.assertEqual([o.value for o in a.options], [o.value for o in b.options])
            self.assertLessEqual(len(b.options), 25)
            picked = [o for o in b.options if o.default]
            self.assertEqual(len(picked), 1)
            self.assertIn(": ", picked[0].label)                       # "Font: Slab"
            self.assertTrue(all(o.emoji for o in b.options))
        labels = {c.custom_id.split(":")[1]: [o.label for o in c.options if o.default][0] for c in new.children}
        self.assertEqual(labels["font"], "Font: Slab")
        self.assertEqual(labels["slogan"], "Slogan: FULL SEND")
        self.assertEqual(labels["ink"], "Letters: Red")
        self.assertEqual(labels["cond"], "Wear: Used")
        self.assertTrue(labels["style"].startswith("Design: "))
        self.assertTrue(any(o.label.startswith("Show more designs: ") for o in new.children[0].options))

    def test_only_shane_in_preview(self):
        r = {"text": "JAY", "style": "classic", "font": "classic", "slogan": None, "condition": "clean"}
        rider = self.views(member(7, "Jay"), r, "shane")
        shane = self.views(member(pm.SHANE, "Shane", staff=True), r, "shane")
        self.assertFalse(any(": " in o.label for c in rider.children for o in c.options if o.default))
        self.assertTrue(all(": " in [o for o in c.options if o.default][0].label for c in shane.children))

    def test_role_plate_and_kosmodo(self):
        m = member(9, "Boss", staff=True)
        for style in ("kosmodo", "sunset"):
            v = self.views(m, {"text": "BOSS", "style": style, "font": "classic", "slogan": None, "condition": "clean"}, "everyone")
            for c in v.children:
                self.assertEqual(sum(o.default for o in c.options), 1, (style, c.custom_id))


class AddOns(unittest.TestCase):
    """Add-ons (ADD_AT, Mon 7 Dec 3pm): Shane early, everyone after; only with the clearer menus."""
    def setUp(self):
        import os
        self.env = {k: os.environ.get(k) for k in ("PLATE_CLEAR", "PLATE_GROUPS")}
        os.environ["PLATE_CLEAR"] = "everyone"; os.environ["PLATE_GROUPS"] = "everyone"
        self.at = pm.ADD_AT

    def tearDown(self):
        import os
        for k, v in self.env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        pm.ADD_AT = self.at

    R = {"text": "JAY", "style": "classic", "font": "graffiti", "slogan": "FULL SEND", "condition": "used", "ink": "red",
         "finish": "glow-green", "lights": "on", "frame": "dealerchrome", "sticker": "logo"}

    def test_closed_before_monday_except_shane(self):
        pm.ADD_AT = time.time() + 3600
        b, rider, shane = box(), member(7, "Jay"), member(pm.SHANE, "Shane", staff=True)
        sp = b.spec(rider, dict(self.R))
        self.assertEqual((sp["font"], sp["finish"], sp["frame"], sp["sticker"], sp["lights"]), ("classic", None, None, None, None))
        self.assertNotIn("camowood", [k for k, _ in b.styles_for(rider)])
        sp = b.spec(shane, dict(self.R))
        self.assertEqual((sp["font"], sp["finish"], sp["lights"], sp["frame"], sp["sticker"]), ("graffiti", "glow-green", "on", "dealerchrome", "logo"))
        self.assertIn("camowood", [k for k, _ in b.styles_for(shane)])

    def test_open_after_monday(self):
        pm.ADD_AT = time.time() - 1
        b, rider = box(), member(7, "Jay")
        v = b.view(rider, dict(self.R))
        ids = {c.custom_id.split(":")[1]: c for c in v.children}
        self.assertEqual(len(v.children), 5)
        for c in v.children:
            self.assertLessEqual(len(c.options), 25)
            self.assertLessEqual(sum(o.default for o in c.options), 1)
        self.assertIn("graffiti", [o.value for o in ids["font"].options])
        self.assertEqual([o.label for o in ids["cond"].options if o.default], ["Wear: Used · lights on"])
        self.assertEqual(len(ids["cond"].options), 6)
        self.assertEqual([o.label for o in ids["ink"].options if o.default], ["Letters: Glow Green"])
        self.assertTrue(any(o.value == "group:plain" for o in ids["ink"].options))
        self.assertTrue(any(o.value == "group:frame" for o in ids["slogan"].options))

    def test_no_neon_on_4d_plates_and_no_finish_on_jumper(self):
        pm.ADD_AT = time.time() - 1
        new_at, pm.NEW_AT = pm.NEW_AT, time.time() - 1
        self.addCleanup(setattr, pm, "NEW_AT", new_at)
        b, rider = box(), member(7, "Jay")
        self.assertFalse(any(k.startswith("neon-") for k, _, _ in b.finishes_for(rider, "ukrear")["finish"]))
        self.assertEqual(b.finishes_for(rider, "jumper"), {})
        self.assertIsNone(b.spec(rider, {**self.R, "style": "ukrear", "finish": "neon-pink"})["finish"])

    def test_role_plate_extras_have_no_slogan(self):
        pm.ADD_AT = time.time() - 1
        b = box(); boss = member(9, "Boss", staff=True)
        o = lambda prefix, emoji, lab, k, cur, desc=None: pm.discord.SelectOption(label=lab, value=k, default=k == cur)
        menu = b.extras_menu(boss, {**self.R, "style": "role:staff"}, o, role=True)
        self.assertFalse(any(x.value.isdigit() for x in menu.options))
        self.assertTrue(any(x.value == "f:dealerchrome" and x.default for x in menu.options))

    def test_renders_with_everything(self):
        pm.ADD_AT = time.time() - 1
        import json, subprocess
        sp = box().spec(member(pm.SHANE, "Shane", staff=True), {**self.R, "style": "camowood"})
        out = subprocess.run([sys.executable, "-m", "platekit.render"], cwd=Path(pm.__file__).parent,
                             input=json.dumps(sp).encode(), capture_output=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])
        self.assertTrue(out.stdout.startswith(b"\x89PNG"))


if __name__ == "__main__":
    unittest.main()
