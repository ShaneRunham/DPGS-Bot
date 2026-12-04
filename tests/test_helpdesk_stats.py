"""Anonymous help desk counter (helpdesk.record / week) and its line in the weekly summary."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import helpdesk  # noqa: E402
import summary  # noqa: E402


def desk():
    with mock.patch.object(helpdesk, "FILE", Path("/nonexistent/h.json")):
        d = helpdesk.HelpDesk(mock.MagicMock())
    d.save = lambda: None
    return d


class Stats(unittest.TestCase):
    def test_counts_without_names(self):
        d = desk()
        now = 1_000_000
        for eid in ("plate", "plate-change", "verify", None):
            d.record(NS(id=42), eid, now)
        d.record(NS(id=helpdesk.SHANE), "plate", now)        # Shane's tests don't count
        d.record(NS(id=42), "plate", now - 8 * 86400)          # older than a week
        self.assertEqual(d.week(now), (4, 1, [("Plates", 2), ("Verify & start", 1)]))
        self.assertTrue(all(set(r) == {"at", "topic"} for r in d.st["stats"]))

    def test_summary_line(self):
        d = desk(); now = 1_000_000
        s = summary.Summary.__new__(summary.Summary); s.bot = NS(helpdesk=d)
        self.assertEqual(s.helpdesk_line(now), "No questions this week")
        d.record(NS(id=1), "plate", now); d.record(NS(id=2), None, now)
        self.assertIn("**2** questions · 1 it couldn't answer", s.helpdesk_line(now))
        self.assertIn("Plates 1", s.helpdesk_line(now))


if __name__ == "__main__":
    unittest.main()
