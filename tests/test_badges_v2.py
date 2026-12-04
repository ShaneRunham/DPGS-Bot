"""8-badge ladder switching on at levels.BADGES_AT (Mon 7 Dec 3pm) and the one-off role migration."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import levels  # noqa: E402
import plates  # noqa: E402


class Ladder(unittest.TestCase):
    def test_same_moment_as_the_plate_extras(self):
        self.assertEqual(levels.BADGES_AT, plates.ADD_AT)

    def test_switch(self):
        self.assertEqual(levels.badges(levels.BADGES_AT - 1), levels.BADGES_OLD)
        self.assertEqual(levels.badges(levels.BADGES_AT), levels.BADGES_NEW)

    def test_levels_after(self):
        with mock.patch.object(levels.time, "time", return_value=levels.BADGES_AT + 1):
            got = {lv: levels.badge_for(lv) for lv in (4, 5, 14, 15, 27, 39, 40, 99)}
        names = {lv: (levels.BADGES_NEW[i][1] if i >= 0 else None) for lv, i in got.items()}
        self.assertEqual(names, {4: None, 5: "🚲 Stabilisers", 14: "🔰 L-Plates", 15: "📢 Rev Bomber",
                                 27: "🚓 Fed Dodger", 39: "🕛 12 O'Clock Club", 40: "😈 Absolute Menace",
                                 99: "🐐 Bike Life GOAT"})

    def test_old_holders_keep_their_rank(self):
        for i, j in levels.OLD_TO_NEW.items():
            self.assertEqual(levels.BADGES_OLD[i][0], levels.BADGES_NEW[j][0])   # same level, new name


class Migrate(unittest.IsolatedAsyncioTestCase):
    async def test_renames_creates_orders(self):
        old = []
        for k, (_, name) in enumerate(levels.BADGES_OLD):
            r = mock.MagicMock(); r.id = 100 + k; r.name = name; r.position = 4 + k; r.edit = mock.AsyncMock()
            old.append(r)
        made = []

        async def create_role(name, **kw):
            r = mock.MagicMock(); r.id = 200 + len(made); r.name = name; r.position = 1; made.append(r)
            return r
        g = mock.MagicMock()
        g.get_role.side_effect = lambda i: next((r for r in old + made if r.id == i), None)
        g.roles = list(old)
        g.create_role = create_role
        g.edit_role_positions = mock.AsyncMock()
        box = levels.Levels.__new__(levels.Levels)
        box.st = {"badge_roles": [r.id for r in old], "badges_synced": True}
        box.dirty = False
        await box.migrate_badges(g)
        renamed = [c.kwargs["name"] for r in old for c in r.edit.call_args_list]
        self.assertEqual(renamed, ["🚲 Stabilisers", "🔰 L-Plates", "💨 Wheelie Merchant", "🕛 12 O'Clock Club"])
        self.assertEqual([r.name for r in made], ["📢 Rev Bomber", "🚓 Fed Dodger", "😈 Absolute Menace", "🐐 Bike Life GOAT"])
        order = g.edit_role_positions.call_args.args[0]
        ids_low_to_high = [r.id for r, _ in sorted(order.items(), key=lambda kv: kv[1])]
        self.assertEqual(ids_low_to_high, box.st["badge_roles"])
        self.assertEqual(box.st["badge_roles"][:2], [100, 101])          # Stabilisers, L-Plates are the old roles
        self.assertTrue(box.st["badges_v2"])
        self.assertFalse(box.st["badges_synced"])


if __name__ == "__main__":
    unittest.main()
