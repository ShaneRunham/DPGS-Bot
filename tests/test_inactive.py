"""💤 Inactive role (inactive.py): who gets it (30+ quiet days, never-seen counted from tracking start or join),
staff/bots/alt never, off again when they're back, preview mode changes nothing."""
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import inactive  # noqa: E402

UTC = dt.timezone.utc
NOW = dt.datetime(2027, 1, 10, 12, tzinfo=UTC)
SINCE = dt.datetime(2026, 11, 26, tzinfo=UTC)
STAFF = {9}


def member(uid, joined_days=200, bot=False, roles=()):
    m = mock.MagicMock()
    m.id, m.bot, m.display_name = uid, bot, f"user{uid}"
    m.joined_at = NOW - dt.timedelta(days=joined_days)
    m.roles = list(roles)
    m.add_roles, m.remove_roles = mock.AsyncMock(), mock.AsyncMock()
    return m


def guild(members, role=None):
    g = mock.MagicMock()
    g.members = members
    g.roles = [role] if role else []
    g.create_role = mock.AsyncMock(return_value=NS(name=inactive.NAME, members=[]))
    return g


def watcher(seen):
    w = inactive.Inactive.__new__(inactive.Inactive)
    w.bot = NS(seen=seen, since=SINCE)
    w.st = {}
    w.preview = mock.AsyncMock()
    return w


@mock.patch("inactive.crew.is_staff", lambda m: m.id in STAFF)
@mock.patch("inactive.FILE", NS(write_text=lambda t: None))
class Who(unittest.IsolatedAsyncioTestCase):
    def test_who(self):
        quiet, active, never, newbie = member(1), member(2), member(3), member(4, joined_days=10)
        staff, robot, alt = member(9), member(5, bot=True), member(inactive.ALT)
        seen = {1: NOW - dt.timedelta(days=31), 2: NOW - dt.timedelta(days=2), 9: NOW - dt.timedelta(days=90),
                5: NOW - dt.timedelta(days=90), inactive.ALT: NOW - dt.timedelta(days=90)}
        got = inactive.who(guild([quiet, active, never, newbie, staff, robot, alt]), seen, SINCE, NOW)
        # never seen: counted from tracking start (45 days); the newbie only joined 10 days ago
        self.assertEqual([(m.id, d) for m, d in got], [(3, 45), (1, 31)])

    async def test_preview_touches_nothing(self):
        quiet = member(1)
        g = guild([quiet])
        w = watcher({1: NOW - dt.timedelta(days=40)})
        with mock.patch.dict(os.environ, {"INACTIVE": "shane"}):
            await w.tick(g, NOW)
            await w.tick(g, NOW)   # same list: no second DM
        w.preview.assert_awaited_once()
        g.create_role.assert_not_called()
        quiet.add_roles.assert_not_called()

    async def test_on_gives_and_takes(self):
        role = NS(name=inactive.NAME)
        quiet, back = member(1), member(2, roles=[role])
        role.members = [back]
        g = guild([quiet, back], role)
        w = watcher({1: NOW - dt.timedelta(days=40), 2: NOW - dt.timedelta(hours=1)})
        with mock.patch.dict(os.environ, {"INACTIVE": "on"}):
            await w.tick(g, NOW)
            await w.active(back)
        quiet.add_roles.assert_awaited_once()
        back.add_roles.assert_not_called()
        self.assertGreaterEqual(back.remove_roles.await_count, 1)

    async def test_off_does_nothing(self):
        g = guild([member(1)])
        w = watcher({})
        with mock.patch.dict(os.environ, {"INACTIVE": "off"}):   # other tests load the live .env
            await w.tick(g, NOW)
        g.create_role.assert_not_called()
        w.preview.assert_not_called()


if __name__ == "__main__":
    unittest.main()
