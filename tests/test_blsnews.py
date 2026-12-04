"""BLS update cards (blscount.py): reading the update tag and deciding when to post."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import blscount as b  # noqa: E402


class Parse(unittest.TestCase):
    def test_tag(self):
        self.assertEqual(b.update_tag("[👕HELMETS + MORE!] BikeLife Society"), "👕HELMETS + MORE!")
        self.assertIsNone(b.update_tag("BikeLife Society"))
        self.assertEqual(b.pretty("👕HELMETS + MORE!"), "👕 Helmets + More!")
        self.assertEqual(b.pretty("XMAS UPDATE"), "Xmas Update")

    def test_whats_new(self):
        self.assertEqual(b.whats_new("Intro\n🏙️ NEW: Baltimore map + new bike physics\nMore"), "Baltimore map + new bike physics")
        self.assertIsNone(b.whats_new("nothing here"))


class Decide(unittest.TestCase):
    def test_first_look_only_remembers(self):
        self.assertFalse(b.should_post({}, "A", 1e9))

    def test_new_tag_posts(self):
        self.assertTrue(b.should_post({"seen": ["A"]}, "B", 1e9))

    def test_seen_tag_or_no_tag_never_posts(self):
        self.assertFalse(b.should_post({"seen": ["A", "B"]}, "A", 1e9))
        self.assertFalse(b.should_post({"seen": ["A"]}, None, 1e9))

    def test_not_twice_in_six_hours(self):
        self.assertFalse(b.should_post({"seen": ["A"], "last_post": 1e9 - 3600}, "B", 1e9))
        self.assertTrue(b.should_post({"seen": ["A"], "last_post": 1e9 - 7 * 3600}, "B", 1e9))


class Rename(unittest.IsolatedAsyncioTestCase):
    async def test_rounds_and_waits_30_min(self):
        import os, time
        from unittest import mock
        box = b.BLSCount(mock.MagicMock())
        ch = mock.MagicMock(); ch.name = b.label(170); ch.edit = mock.AsyncMock()
        box.ensure = mock.AsyncMock(return_value=ch)
        box.game = mock.AsyncMock(return_value={"playing": 167, "name": "BLS", "description": ""})
        with mock.patch.dict(os.environ, {"BLS_COUNT": "on", "BLS_NEWS": "off"}):
            await box.tick(mock.MagicMock())                 # 167 rounds to 170 = same name: no rename
            ch.edit.assert_not_called()
            box.game.return_value = {"playing": 186, "name": "BLS", "description": ""}
            await box.tick(mock.MagicMock())                 # 190: renames
            self.assertEqual(ch.edit.call_args.kwargs["name"], b.label(190))
            ch.name = b.label(190)
            box.game.return_value = {"playing": 214, "name": "BLS", "description": ""}
            await box.tick(mock.MagicMock())                 # 210, but only minutes later: waits
            self.assertEqual(ch.edit.call_count, 1)
            box.renamed_at = time.time() - 31 * 60
            await box.tick(mock.MagicMock())                 # 31 min later: renames
            self.assertEqual(ch.edit.call_count, 2)
        self.assertEqual(box.last, 214)                     # the status keeps the exact number


if __name__ == "__main__":
    unittest.main()
