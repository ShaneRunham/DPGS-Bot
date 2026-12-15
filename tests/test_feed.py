import json, tempfile, unittest
from pathlib import Path
from unittest import mock

import feed

# Discovery imports every test module before any test runs, so this keeps the whole suite (crew, plates,
# levels tests call the real hooks) away from the live feed.json.
_RUN_DIR = tempfile.TemporaryDirectory()
feed.FILE = Path(_RUN_DIR.name) / "feed.json"


class FeedTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(feed, "FILE", Path(self.d.name) / "feed.json")
        self.p.start()

    def tearDown(self):
        self.p.stop(); self.d.cleanup()

    def test_add_and_keep(self):
        with mock.patch.object(feed, "KEEP", 3):
            for i in range(5):
                feed.add("level", 42, level=i)
        ev = feed.load()
        self.assertEqual([e["level"] for e in ev], [2, 3, 4])
        self.assertEqual(ev[0]["uid"], "42")

    def test_broken_file_never_raises(self):
        feed.FILE.write_text("{nope")
        feed.add("plate", 1, text="X", new=True)
        self.assertEqual(len(feed.load()), 1)

    def test_plate_hook(self):
        import plates
        pl = plates.Plates.__new__(plates.Plates)
        pl.st = {"plates": {}}; pl.save = lambda: None
        m = mock.Mock(id=7)
        r = pl.set_text(m, None, "DPGS 1")
        pl.set_text(m, r, "DPGS 1")          # same text: no event
        pl.set_text(m, r, "DPGS 2")
        self.assertEqual([(e["text"], e["new"]) for e in feed.load()], [("DPGS 1", True), ("DPGS 2", False)])


class ActivityTest(unittest.TestCase):
    """hqv2.activity: what Home's crew activity shows."""
    def test_level_ups_collapse_and_leavers_skipped(self):
        import types, hqv2
        from unittest import mock
        def member(i):
            m = mock.MagicMock(); m.id = i; m.bot = False; return m
        here = {1: member(1), 2: member(2)}
        g = types.SimpleNamespace(get_member=lambda i: here.get(i))
        hq = mock.MagicMock()
        events = [{"t": 1000, "kind": "level", "uid": "1", "level": 5},
                  {"t": 2000, "kind": "level", "uid": "1", "level": 6},     # same rider within 12h: only the newest
                  {"t": 3000, "kind": "level", "uid": "3", "level": 9},     # left the server: skipped
                  {"t": 4000, "kind": "rank", "uid": "2", "rank": None, "joined": True}]
        with mock.patch.object(feed, "load", return_value=events), \
             mock.patch.object(hqv2, "person", lambda hq, m, size=128: {"id": str(m.id)}):
            out = hqv2.activity(hq, g)
        self.assertEqual([(o["kind"], o["who"]["id"]) for o in out], [("rank", "2"), ("level", "1")])
        self.assertEqual(out[1]["level"], 6)
        self.assertTrue(out[0]["joined"])


class ResetTest(unittest.TestCase):
    def test_next_reset_is_sunday_7pm(self):
        import datetime as dt, hqv2, levels
        sat = dt.datetime(2026, 12, 19, 12, 0, tzinfo=levels.UK)
        at = dt.datetime.fromtimestamp(hqv2.next_reset(sat), levels.UK)
        self.assertEqual((at.weekday(), at.hour, at.day), (6, 19, 20))
        after = dt.datetime(2026, 12, 20, 19, 30, tzinfo=levels.UK)   # just after the reset: next week's
        self.assertEqual(dt.datetime.fromtimestamp(hqv2.next_reset(after), levels.UK).day, 27)


class NameTest(unittest.TestCase):
    def test_emoji_only_nick_falls_back(self):
        import types, hqv2
        m = types.SimpleNamespace(nick="❄️", global_name="SNOW", name="73snow", display_name="❄️")
        self.assertEqual(hqv2.name_of(m), "SNOW")
        m = types.SimpleNamespace(nick="❄️", global_name=None, name="73snow", display_name="❄️")
        self.assertEqual(hqv2.name_of(m), "73snow")
        m = types.SimpleNamespace(nick="Bear777 (@bear)", global_name="x", name="b", display_name="Bear777 (@bear)")
        self.assertEqual(hqv2.name_of(m), "Bear777")


class NewsHtmlTest(unittest.TestCase):
    """#announcements text in the app: Discord markdown becomes HTML, and nothing in a post can inject its own tags."""
    class G:
        def get_member(self, i): return None
        def get_role(self, i): return None
        def get_channel(self, i): return None

    def html(self, text):
        import hqv2
        return hqv2.discord_html(text, self.G())

    def test_escapes_tags(self):
        out = self.html('hi <script>alert(1)</script> <img src=x onerror=alert(1)>')
        self.assertNotIn("<script", out)
        self.assertNotIn("<img src=x", out)

    def test_markdown(self):
        out = self.html("# Big\n- **one**\n- two\n-# small")
        self.assertIn("<h3>Big</h3>", out)
        self.assertIn("<ul><li><b>one</b></li><li>two</li></ul>", out)
        self.assertIn('<p class="small">small</p>', out)

    def test_only_https_links(self):
        out = self.html("[x](javascript:alert(1)) [y](https://ok.example)")
        self.assertNotIn('href="javascript', out)
        self.assertIn('href="https://ok.example"', out)

    def test_ping_line_dropped(self):
        self.assertEqual(self.html("[@everyone]\nHello"), "<p>Hello</p>")


class AnniversaryTest(unittest.TestCase):
    """Crew anniversaries fire only for riders who just reached a 📅 step, not ones who've had it for weeks."""
    def test_just_crossed(self):
        import crew
        self.assertTrue(crew.just_crossed(30.5, crew.tenure_role(30.5)))
        self.assertTrue(crew.just_crossed(365, crew.tenure_role(365)))
        self.assertFalse(crew.just_crossed(40, crew.tenure_role(40)))
        self.assertFalse(crew.just_crossed(20, crew.tenure_role(20)))
