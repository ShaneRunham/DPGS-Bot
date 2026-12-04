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


if __name__ == "__main__":
    unittest.main()
