"""Staff opt-out of the "(@roblox)" handle (nicknames.PLAIN, 2026-12-03)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nicknames  # noqa: E402


class Plain(unittest.TestCase):
    def test_toggle(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(nicknames, "PLAIN", Path(d) / "p.json"):
            self.assertEqual(nicknames.plain_ids(), set())
            nicknames.set_plain(5, True)
            nicknames.set_plain(7, True)
            self.assertEqual(nicknames.plain_ids(), {"5", "7"})
            nicknames.set_plain(5, False)
            self.assertEqual(nicknames.plain_ids(), {"7"})

    def test_broken_file_means_nobody(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p.json"; p.write_text("{oops")
            with mock.patch.object(nicknames, "PLAIN", p):
                self.assertEqual(nicknames.plain_ids(), set())


if __name__ == "__main__":
    unittest.main()
