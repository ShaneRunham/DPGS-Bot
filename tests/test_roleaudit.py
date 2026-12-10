"""Monthly role audit (roleaudit.py): staff changes, permission changes, misfit roles, empty roles, message size."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import crew  # noqa: E402
import roleaudit  # noqa: E402

BAN = discord.Permissions(ban_members=True)
NONE = discord.Permissions.none()


def role(rid, name, perms=NONE, pos=1):
    return NS(id=rid, name=name, permissions=perms, position=pos, managed=False, is_default=lambda: False, members=[])


def member(uid, roles, nick=None):
    m = NS(id=uid, name=f"user{uid}", display_name=nick or f"user{uid}", bot=False, roles=roles)
    for r in roles:
        r.members.append(m)
    return m


def guild(roles, members):
    return NS(roles=roles, members=members, get_member=lambda uid: next((m for m in members if m.id == uid), None))


class Audit(unittest.TestCase):
    def test_changes_in_plain_words(self):
        founder, co, hu = role(1, "Founder", BAN, 9), role(2, "Co-Owner", BAN, 8), role(3, "Higher Ups", pos=7)
        promoted = member(10, [founder, hu], nick="Rider A")
        new = member(11, [hu], nick="ricky")
        dropped = member(12, [], nick="old_staff")
        old = {"members": {"10": {"name": "s", "roles": [2, 3]}, "12": {"name": "o", "roles": [3]},
                           "13": {"name": "gone", "roles": [2]}},
               "roles": {"1": {"permissions": BAN.value}, "2": {"permissions": BAN.value}, "3": {"permissions": 0}}}
        text = "\n".join(roleaudit.changes(guild([founder, co, hu], [promoted, new, dropped]), old))
        self.assertIn("Rider A: Co-Owner → **Founder**", text)
        self.assertIn("ricky: new staff, now **Higher Ups**", text)
        self.assertIn("old\\_staff: no longer staff (was Higher Ups)", text)
        self.assertIn("gone (left the server): no longer staff (was Co-Owner)", text)

    def test_unchanged_says_nothing(self):
        co = role(2, "Co-Owner", BAN, 8)
        m = member(10, [co])
        old = {"members": {"10": {"name": "x", "roles": [2]}}, "roles": {"2": {"permissions": BAN.value}}}
        self.assertEqual(roleaudit.changes(guild([co], [m]), old), ["**🔄 What changed**", "Nothing."])

    def test_staff_now_lists_each_person_once(self):
        co, hu = role(2, "Co-Owner", BAN, 8), role(3, "Higher Ups", pos=7)
        both, only = member(10, [co, hu], nick="A"), member(11, [hu], nick="B")
        lines = roleaudit.staff_now(guild([co, hu], [both, only]))
        self.assertEqual(lines[1:], ["**Co-Owner**: A", "**Higher Ups**: B"])

    def test_permission_changes(self):
        r = role(3, "Supporter", BAN)
        text = "\n".join(roleaudit.changes(guild([r], []), {"members": {}, "roles": {"3": {"permissions": 0}}}))
        self.assertIn("**Supporter** role: can now Ban", text)
        admin = role(3, "Co-Owner", discord.Permissions(administrator=True))
        text = "\n".join(roleaudit.changes(guild([admin], []), {"members": {}, "roles": {"3": {"permissions": BAN.value}}}))
        self.assertIn("can now do everything (Administrator)", text)

    @mock.patch.dict(os.environ, {"LEVELS": "off"})
    def test_misfits(self):
        p, c, new, mon = role(4, crew.PROSPECT), role(5, crew.CERTI), role(6, crew.NEW), role(7, "📅 1 Month")
        fine = member(1, [c, mon])
        two = member(2, [p, c])
        dated = member(3, [mon])
        newbie = member(4, [new, p])
        text = "\n".join(roleaudit.misfits(guild([p, c, new, mon], [fine, two, dated, newbie]), {}, []))
        self.assertNotIn("user1:", text)
        self.assertIn("user2: 2 crew ranks", text)
        self.assertIn("user3: 📅 1 Month but not in the crew", text)
        self.assertIn("user4: 🆕 New Rider and a crew rank", text)

    @mock.patch.dict(os.environ, {"LEVELS": "on"})
    def test_wrong_badge(self):
        b5, b10 = role(20, "🚲 Stabilisers"), role(21, "🔰 L-Plates")
        m = member(1, [b10])   # 0 XP: should have no badge
        text = "\n".join(roleaudit.misfits(guild([b5, b10], [m]), {}, [20, 21] + [0] * 6))
        self.assertIn("wrong level badge", text)

    def test_empty_roles_skip_kept_and_crew(self):
        roles = [role(1, "Old Thing"), role(2, "Miami 3"), role(3, crew.ELITE), role(4, "📅 1 Year"), role(5, "Badge")]
        text = "\n".join(roleaudit.empty_part(guild(roles, []), [5], ["Miami 3"]))
        self.assertIn("Old Thing", text)
        for n in ("Miami 3", crew.ELITE, "📅 1 Year", "Badge"):
            self.assertNotIn(n, text)

    def test_role_only_bots_hold_is_not_empty(self):
        bots = role(9, "Bot")
        bots.members.append(NS(bot=True))
        self.assertNotIn("Bot", "\n".join(roleaudit.empty_part(guild([bots], []), [], [])))

    def test_old_backup_picks_a_month_ago(self):
        with tempfile.TemporaryDirectory() as d:
            for stamp in ("20261101-040000", "20261108-040000", "20261129-040000", "20261206-040000"):
                Path(d, f"auto-{stamp}.json").write_text(json.dumps({"taken": stamp}))
            got = roleaudit.old_backup(dt.datetime(2026, 12, 6, 12), Path(d))
            self.assertEqual(got["taken"], "20261108-040000")
            self.assertEqual(roleaudit.old_backup(dt.datetime(2026, 11, 2), Path(d))["taken"], "20261101-040000")

    @mock.patch.dict(os.environ, {"LEVELS": "off"})
    def test_long_report_is_split(self):
        co = role(1, "Co-Owner", BAN, 5)
        people = [member(i, [co], nick="x" * 30) for i in range(200)]
        msgs = roleaudit.report(guild([co], people), {}, [], None, [], dt.date(2027, 1, 1))
        self.assertGreater(len(msgs), 1)
        self.assertTrue(all(len(m) <= 2000 for m in msgs))


if __name__ == "__main__":
    unittest.main()
