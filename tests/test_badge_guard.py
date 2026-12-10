"""Badge guard (levels.Levels.guard): hand-given level badges are put back to the one the member's XP earns."""
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import levels  # noqa: E402

ROLES = [NS(id=i, name=n, mention=f"<@&{i}>") for i, (_, n) in enumerate(levels.BADGES_NEW, 1)]
XP7 = sum(levels.need(l) for l in range(7))     # exactly level 7 -> 🚲 Stabilisers (index 0)


def lv(xp):
    b = levels.Levels.__new__(levels.Levels)
    b.st = {"xp": {"5": xp}}
    b.badge_roles = lambda g: ROLES
    b.sync_badge = mock.AsyncMock()
    b.who_changed = mock.AsyncMock(return_value=NS(id=8, mention="<@8>"))
    return b


def member(roles):
    return NS(id=5, roles=roles, guild=NS(), mention="<@5>")


@mock.patch.dict(os.environ, {"BADGE_GUARD": "on", "LEVELS": "on"})
class Guard(unittest.IsolatedAsyncioTestCase):
    async def test_hand_given_badge_is_undone(self):
        b = lv(XP7)
        line = await b.guard(member([ROLES[0]]), member([ROLES[0], ROLES[6]]))
        b.sync_badge.assert_awaited_once()
        self.assertIn("level 7", line)
        self.assertIn("Stabilisers", line)
        self.assertIn("changed by <@8>", line)

    async def test_badge_removed_by_hand_is_undone(self):
        b = lv(XP7)
        self.assertIsNotNone(await b.guard(member([ROLES[0]]), member([])))

    async def test_matching_change_is_left_alone(self):
        b = lv(XP7)   # the bot's own fix (or a level-up) lands on the right badge
        self.assertIsNone(await b.guard(member([ROLES[6]]), member([ROLES[0]])))
        b.sync_badge.assert_not_called()

    async def test_other_roles_ignored(self):
        b = lv(XP7)
        other = NS(id=99, name="Verified")
        self.assertIsNone(await b.guard(member([ROLES[0]]), member([ROLES[0], other])))

    @mock.patch.dict(os.environ, {"BADGE_GUARD": "off"})
    async def test_off(self):
        b = lv(XP7)
        self.assertIsNone(await b.guard(member([ROLES[0]]), member([ROLES[0], ROLES[6]])))


if __name__ == "__main__":
    unittest.main()
