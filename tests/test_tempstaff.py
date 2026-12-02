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


class CountsAsStaff(unittest.TestCase):
    def member(self, *names):
        floor = NS(name="Staff", position=40)
        roles = [NS(name=n, position=1) for n in names]
        g = NS(roles=[floor] + roles)
        return NS(guild=g, roles=roles, top_role=NS(position=1, __ge__=None),
                  guild_permissions=NS(administrator=False))

    def test_temp_staff_counts_as_staff(self):
        import suggestions
        class Top:
            def __ge__(self, other): return False
        m = self.member(tm.ROLE); m.top_role = Top()
        self.assertTrue(suggestions.Suggestions.is_staff(None, m))
        m2 = self.member("Verified"); m2.top_role = Top()
        self.assertFalse(suggestions.Suggestions.is_staff(None, m2))


if __name__ == "__main__":
    unittest.main()
