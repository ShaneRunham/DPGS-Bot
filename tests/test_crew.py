"""Crew ranks (crew.py): pass → Prospect, rank picker, crew count, time-in-crew roles, New Rider on verify."""
import asyncio
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import crew  # noqa: E402

DAY = 86400
NOW = 1_800_000_000.0


class Member:
    def __init__(self, *names, mid=5, joined=NOW - 400 * DAY, roles=None):
        self.id, self.bot, self.mention = mid, False, f"<@{mid}>"
        self.roles = [roles[n] for n in names] if roles else [NS(name=n) for n in names]
        self.joined_at = dt.datetime.fromtimestamp(joined, dt.timezone.utc)
        self.send = mock.AsyncMock()

    async def add_roles(self, *rs, reason=None):
        self.roles += [r for r in rs if r not in self.roles]

    async def remove_roles(self, *rs, reason=None):
        self.roles = [r for r in self.roles if r not in rs]


def guild():
    names = list(crew.RANKS) + [crew.NEW] + [n for _, n in crew.TENURE] + ["Verified"]
    roles = {n: NS(name=n, mention=f"<@&{n}>") for n in names}
    return NS(roles=list(roles.values()), text_channels=[], members=[]), roles


def box(**st):
    b = crew.Crew.__new__(crew.Crew)
    b.st = {"since": {}, "known": [], "opened_at": NOW - 10 * DAY, "count": None, "warned": 0, **st}
    b.save = lambda: None
    return b


@mock.patch.dict(os.environ, {"CREW": "on"})
class Ranks(unittest.IsolatedAsyncioTestCase):
    async def test_pass_makes_prospect(self):
        g, R = guild()
        m = Member(crew.NEW, "Verified", roles=R, joined=NOW)
        b = box(count=38)
        with mock.patch.object(crew.time, "time", return_value=NOW):
            await b.set_rank(g, m, crew.PROSPECT, "staff")
        names = {r.name for r in m.roles}
        self.assertIn(crew.PROSPECT, names)
        self.assertNotIn(crew.NEW, names)                  # not "untried" any more
        self.assertEqual(b.st["count"], 39)
        self.assertEqual(b.st["since"]["5"], NOW)
        self.assertFalse(any(n.startswith("📅") for n in names))   # day one: no time role yet
        self.assertIn("Prospect", m.send.call_args[0][0])

    async def test_promote_keeps_count_and_one_rank(self):
        g, R = guild()
        m = Member(crew.PROSPECT, roles=R)
        b = box(count=39)
        await b.set_rank(g, m, crew.CERTI, "staff")
        names = [r.name for r in m.roles]
        self.assertEqual([n for n in names if n in crew.RANKS], [crew.CERTI])
        self.assertEqual(b.st["count"], 39)
        self.assertIn("Certi Rider", m.send.call_args[0][0])

    async def test_demote_sends_no_dm(self):
        g, R = guild()
        m = Member(crew.ELITE, roles=R)
        await box().set_rank(g, m, crew.CERTI, "staff")
        m.send.assert_not_called()

    async def test_out_of_crew(self):
        g, R = guild()
        m = Member(crew.CERTI, "📅 1 Year", roles=R)
        b = box(count=40, since={"5": NOW - 500 * DAY})
        await b.set_rank(g, m, None, "staff")
        self.assertEqual([r.name for r in m.roles], [])
        self.assertEqual(b.st["count"], 39)
        self.assertNotIn("5", b.st["since"])

    async def test_warns_at_45(self):
        g, R = guild()
        ch = NS(name="📣・staff-announcements", send=mock.AsyncMock())
        g.text_channels = [ch]
        b = box(count=44)
        await b.set_rank(g, Member(roles=R), crew.PROSPECT, "staff")
        self.assertIn("45/50", ch.send.call_args[0][0])
        await b.set_rank(g, Member(mid=6, roles=R), crew.PROSPECT, "staff")
        self.assertEqual(ch.send.call_count, 1)            # once per level


@mock.patch.dict(os.environ, {"CREW": "on"})
class RenamedRoles(unittest.IsolatedAsyncioTestCase):
    """2026-12-09: "Certi Rider" became "💯 Certi Rider" and the bot stopped seeing every Certi."""
    def test_emoji_on_a_rank_still_counts(self):
        self.assertEqual(crew.rank_of(Member("💯 Certi Rider")), crew.CERTI)
        self.assertEqual(crew.base("💯 Certi Rider"), "Certi Rider")

    async def test_renamed_rank_keeps_time_role_and_can_be_given(self):
        certi, month = NS(name="💯 Certi Rider"), NS(name="📅 1 Month")
        g = NS(roles=[certi, month, NS(name=crew.PROSPECT), NS(name=crew.ELITE), NS(name=crew.NEW)],
               text_channels=[], members=[])
        m = Member(roles={"c": certi, "m": month}, *("c", "m"), joined=NOW - 40 * DAY)
        with mock.patch.object(crew.time, "time", return_value=NOW):
            await box().tenure(g, m, now=NOW)
        self.assertIn(month, m.roles)                         # not stripped as "not in the crew"
        self.assertIs(crew.find_role(g, crew.CERTI), certi)


class Tenure(unittest.IsolatedAsyncioTestCase):
    def test_tiers(self):
        self.assertIsNone(crew.tenure_role(29))
        self.assertEqual(crew.tenure_role(30), "📅 1 Month")
        self.assertEqual(crew.tenure_role(100), "📅 3 Months")
        self.assertEqual(crew.tenure_role(200), "📅 6 Months")
        self.assertEqual(crew.tenure_role(400), "📅 1 Year")

    async def test_one_role_swapped_up(self):
        g, R = guild()
        m = Member(crew.CERTI, "📅 1 Month", roles=R)
        b = box(since={"5": NOW - 95 * DAY})
        self.assertEqual(await b.tenure(g, m, now=NOW), "📅 3 Months")
        self.assertEqual(sorted(r.name for r in m.roles), sorted([crew.CERTI, "📅 3 Months"]))

    async def test_old_riders_use_join_date(self):
        g, R = guild()
        m = Member(crew.CERTI, roles=R, joined=NOW - 200 * DAY)
        self.assertEqual(await box().tenure(g, m, now=NOW), "📅 6 Months")

    async def test_non_crew_lose_it(self):
        g, R = guild()
        m = Member("📅 3 Months", roles=R)
        self.assertIsNone(await box().tenure(g, m, now=NOW))
        self.assertEqual(m.roles, [])


@mock.patch.dict(os.environ, {"CREW": "on"})
class Verify(unittest.IsolatedAsyncioTestCase):
    async def test_new_member_gets_new_rider(self):
        g, R = guild()
        m = Member("Verified", roles=R, joined=NOW)
        m.guild = g
        await box().on_verified(m)
        self.assertIn(crew.NEW, [r.name for r in m.roles])

    async def test_old_and_known_and_crew_dont(self):
        g, R = guild()
        for m in (Member("Verified", roles=R, joined=NOW - 30 * DAY),          # here before tryouts opened
                  Member("Verified", mid=7, roles=R, joined=NOW),              # left and came back
                  Member("Verified", crew.CERTI, mid=8, roles=R, joined=NOW)):  # already crew
            m.guild = g
            await box(known=["7"]).on_verified(m)
            self.assertNotIn(crew.NEW, [r.name for r in m.roles])

    def test_staff(self):
        self.assertTrue(crew.is_staff(NS(roles=[NS(name="Higher Ups")], guild_permissions=NS(administrator=False))))


if __name__ == "__main__":
    unittest.main()
