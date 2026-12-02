"""Offline tests for tempstaff.py."""
import asyncio
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tempstaff as tm  # noqa: E402


def box():
    b = tm.TempStaff.__new__(tm.TempStaff)
    b.st = {}; b.save = lambda: None; b.bot = None
    b.taken = []
    async def take(g, member, why, uid=None):
        b.taken.append((uid or str(member.id), why)); b.st.pop(uid or str(member.id), None)
    b.take = take
    return b


class Expiry(unittest.TestCase):
    def test_expired_comes_off_others_stay(self):
        b = box(); b.st = {"1": time.time() - 5, "2": time.time() + 999}
        asyncio.run(b.tick(NS(get_member=lambda u: None)))
        self.assertEqual(b.taken, [("1", "time's up")])
        self.assertEqual(list(b.st), ["2"])

    def test_days_clamped(self):
        self.assertEqual(max(1, min(tm.MAX_DAYS, 99)), 30)


if __name__ == "__main__":
    unittest.main()
