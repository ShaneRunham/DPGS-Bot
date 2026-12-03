"""Scheduled announcements go out as one message: Discord rejects content over 2000 characters, and the timer
would then post nothing (2026-12-03: adding the help desk line pushed Saturday's post to 2056)."""
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


class Length(unittest.TestCase):
    def test_scheduled_posts_fit_one_message(self):
        for md in ("missed-announce.md", "extras-announce.md", "staff-extras-heads-up.md"):
            p = HERE / md
            if p.exists():
                text = p.read_text().strip().replace("{PLATES}", "999")
                self.assertLessEqual(len(text), 2000, md)


if __name__ == "__main__":
    unittest.main()
