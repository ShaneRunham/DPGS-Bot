"""🌙 Night watch (nightwatch.py): only while staff are away, dry run does nothing, each detector, reports, raids,
staff-power alerts, the morning DM, Shane-only buttons."""
import datetime as dt
import os
import sys
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nightwatch as nw  # noqa: E402

NOW = 1_800_000_000.0
STAFF_IDS = {1}


def member(uid=5, days_old=400, staff=False, verified=True, voice=None):
    m = mock.MagicMock(spec=discord.Member)
    m.id, m.bot, m.display_name, m.mention = uid, False, f"user{uid}", f"<@{uid}>"
    m.created_at = dt.datetime.fromtimestamp(NOW - days_old * 86400, dt.timezone.utc)
    m.roles = [NS(name="Verified")] if verified else []
    m.voice = NS(channel=voice) if voice else None
    m.timeout, m.kick, m.send = mock.AsyncMock(), mock.AsyncMock(), mock.AsyncMock()
    if staff:
        STAFF_IDS.add(uid)
    return m


def guild(*members):
    g = mock.MagicMock()
    g.members = list(members)
    g.ban, g.unban = mock.AsyncMock(), mock.AsyncMock()
    g.name = "DPGS"
    return g


def msg(m, g, text, ch=10):
    x = mock.MagicMock()
    x.author, x.guild, x.content, x.webhook_id = m, g, text, None
    x.channel = NS(id=ch, mention=f"<#{ch}>")
    x.delete = mock.AsyncMock()
    return x


def watch(seen=None):
    w = nw.NightWatch.__new__(nw.NightWatch)
    w.bot = NS(seen=seen or {}, guild=lambda: None)
    w.st = {"log": [], "slow": {}, "slow_until": 0}
    w.save = lambda: None
    from collections import defaultdict, deque
    w.msgs, w.joins, w.reports, w.nukes, w.cool = defaultdict(deque), deque(), defaultdict(dict), defaultdict(deque), {}
    w.dm = mock.AsyncMock()
    return w


@mock.patch("nightwatch.crew.is_staff", lambda m: m.id in STAFF_IDS)
@mock.patch.dict(os.environ, {"NIGHT_WATCH": "on"})
class Watch(unittest.IsolatedAsyncioTestCase):
    def test_staff_around(self):
        quiet = guild(member(1, staff=True))
        self.assertFalse(watch().staff_around(quiet, NOW))
        in_vc = guild(member(1, staff=True, voice="Main VC"))
        self.assertTrue(watch().staff_around(in_vc, NOW))
        recent = {1: dt.datetime.fromtimestamp(NOW - 10 * 60, dt.timezone.utc)}
        self.assertTrue(watch(recent).staff_around(quiet, NOW))
        old = {1: dt.datetime.fromtimestamp(NOW - 40 * 60, dt.timezone.utc)}
        self.assertFalse(watch(old).staff_around(quiet, NOW))

    async def test_flood(self):
        m = member()
        g = guild(m)
        w = watch()
        msgs = [msg(m, g, f"spam {i}") for i in range(6)]
        for i, x in enumerate(msgs):
            await w.on_message(x, now=NOW + i * 0.5)
        m.timeout.assert_awaited_once()
        self.assertTrue(all(x.delete.await_count == 1 for x in msgs))
        self.assertIn("Flood stopped", w.dm.call_args.args[0])

    async def test_nothing_while_staff_around(self):
        m = member()
        g = guild(m, member(1, staff=True, voice="Main VC"))
        w = watch()
        for i in range(8):
            await w.on_message(msg(m, g, "spam"), now=NOW + i * 0.2)
        m.timeout.assert_not_awaited()
        w.dm.assert_not_awaited()

    async def test_staff_never_acted_on(self):
        s = member(1, staff=True)
        g = guild(s)
        w = watch()
        for i in range(8):
            await w.on_message(msg(s, g, "spam"), now=NOW + i * 0.2)
        s.timeout.assert_not_awaited()

    async def test_spam_bot_same_link_three_channels(self):
        m = member()
        g = guild(m)
        w = watch()
        for ch in (10, 11, 12):
            await w.on_message(msg(m, g, "FREE nitro https://scam.example", ch), now=NOW + ch)
        g.ban.assert_awaited_once()
        g.unban.assert_awaited_once()
        self.assertIn("Spam bot removed", w.dm.call_args.args[0])

    async def test_same_chat_text_in_three_channels_is_fine(self):
        m = member()
        g = guild(m)
        w = watch()
        for ch in (10, 11, 12):
            await w.on_message(msg(m, g, "anyone riding tonight?", ch), now=NOW + ch * 10)
        g.ban.assert_not_awaited()
        w.dm.assert_not_awaited()

    async def test_new_account_link(self):
        new, old = member(5, days_old=2), member(6, days_old=400)
        g = guild(new, old)
        w = watch()
        a, b = msg(new, g, "look https://x.example"), msg(old, g, "look https://x.example")
        await w.on_message(a, now=NOW)
        await w.on_message(b, now=NOW)
        a.delete.assert_awaited_once()
        new.timeout.assert_awaited_once()
        b.delete.assert_not_awaited()

    @mock.patch.dict(os.environ, {"NIGHT_WATCH": "shane"})
    async def test_dry_run_does_nothing(self):
        m = member(days_old=1)
        g = guild(m)
        w = watch()
        x = msg(m, g, "https://x.example")
        await w.on_message(x, now=NOW)
        x.delete.assert_not_awaited()
        m.timeout.assert_not_awaited()
        w.dm.assert_awaited_once()

    @mock.patch.dict(os.environ, {"NIGHT_WATCH": "shane"})
    async def test_dry_run_dm_wording(self):
        w = watch()
        del w.dm
        user = NS(send=mock.AsyncMock())
        w.bot = NS(get_user=lambda uid: user)
        await nw.NightWatch.dm(w, "🌊 **Flood stopped:** x\n**Did:** deleted them")
        text = user.send.call_args.args[0]
        self.assertTrue(text.startswith("🧪 **Dry run, nothing was done.**"))
        self.assertIn("**Would have:**", text)
        self.assertEqual(len(w.st["log"]), 1)

    async def report(self, w, g, reporter, target, now):
        i = mock.MagicMock()
        i.user, i.guild, i.channel = reporter, g, NS(mention="<#10>")
        i.response.send_message = mock.AsyncMock()
        await w.report(i, target, "being toxic", now=now)
        return i

    async def test_three_reports_time_out(self):
        t = member(9)
        rs = [member(20 + n) for n in range(3)]
        g = guild(t, *rs)
        w = watch()
        await self.report(w, g, rs[0], t, NOW)
        await self.report(w, g, rs[0], t, NOW + 5)        # same person twice: not counted
        await self.report(w, g, rs[1], t, NOW + 10)
        t.timeout.assert_not_awaited()
        await self.report(w, g, rs[2], t, NOW + 20)
        t.timeout.assert_awaited_once()
        self.assertEqual(w.dm.await_count, 3)              # every report reaches Shane
        self.assertIn("**Did:** 1 h timeout", w.dm.call_args.args[0])

    async def test_reports_never_time_out_staff(self):
        t = member(1, staff=True)
        g = guild(t, *[member(30 + n) for n in range(3)])
        w = watch()
        for n in range(3):
            await self.report(w, g, g.members[n + 1], t, NOW + n)
        t.timeout.assert_not_awaited()

    async def test_unverified_cant_report(self):
        w = watch()
        i = await self.report(w, guild(), member(40, verified=False), member(9), NOW)
        self.assertIn("Verify first", i.response.send_message.call_args.args[0])
        w.dm.assert_not_awaited()

    async def test_raid_slowmode_and_restore(self):
        verified = NS(name="Verified")
        ch = NS(id=50, slowmode_delay=0, edit=mock.AsyncMock(),
                permissions_for=lambda r: NS(send_messages=True))
        g = guild()
        g.roles, g.text_channels, g.get_channel = [verified], [ch], lambda cid: ch
        w = watch()
        for n in range(5):
            await w.on_join(NS(guild=g, bot=False), now=NOW + n)
        self.assertEqual(ch.edit.call_args.kwargs["slowmode_delay"], nw.RAID_SLOW)
        self.assertIn("Possible raid", w.dm.call_args.args[0])
        await w.tick(g, now=NOW + 60)
        self.assertEqual(ch.edit.await_count, 1)           # not yet
        await w.tick(g, now=NOW + nw.RAID_MIN * 60 + 10)
        self.assertEqual(ch.edit.call_args.kwargs["slowmode_delay"], 0)
        self.assertEqual(w.st["slow"], {})

    async def test_staff_power_alert(self):
        w = watch()
        human = NS(id=7, bot=False, display_name="someone")
        for n in range(3):
            await w.on_audit(NS(action=discord.AuditLogAction.channel_delete, user=human), now=NOW + n)
        self.assertIn("deleted channels 3 times", w.dm.call_args.args[0])
        w.dm.reset_mock()
        robot = NS(id=8, bot=True, display_name="bot")
        for n in range(5):
            await w.on_audit(NS(action=discord.AuditLogAction.ban, user=robot), now=NOW + n)
        w.dm.assert_not_awaited()

    async def test_morning(self):
        w = watch()
        await w.morning()
        w.dm.assert_not_awaited()                          # quiet night: no DM
        w.st["log"] = [[NOW, "🌊 Flood stopped"], [NOW + 60, "🚨 Report"]]
        await w.morning()
        self.assertIn("2 things", w.dm.call_args.args[0])
        self.assertEqual(w.st["log"], [])

    async def test_buttons_shane_only(self):
        w = watch()
        i = mock.MagicMock()
        i.data, i.user = {"custom_id": "nw:ban:9"}, NS(id=123)
        i.response.send_message = mock.AsyncMock()
        self.assertTrue(await w.handle(i))
        self.assertIn("Only Shane", i.response.send_message.call_args.args[0])

    async def test_let_off_button(self):
        t = member(9)
        g = guild(t)
        g.get_member = lambda uid: t
        w = watch()
        w.bot = NS(guild=lambda: g)
        i = mock.MagicMock()
        i.data, i.user, i.message = {"custom_id": "nw:off:9"}, NS(id=nw.SHANE), NS(content="🚨 Report")
        i.response.edit_message = mock.AsyncMock()
        await w.handle(i)
        t.timeout.assert_awaited_once_with(None, reason="Night watch: Shane let them off")
        self.assertIn("Let off", i.response.edit_message.call_args.kwargs["content"])

    @mock.patch.dict(os.environ, {"NIGHT_WATCH": "off"})
    async def test_off(self):
        m = member(days_old=1)
        g = guild(m)
        w = watch()
        await w.on_message(msg(m, g, "https://x.example"), now=NOW)
        await w.on_audit(NS(action=discord.AuditLogAction.ban, user=NS(id=7, bot=False)), now=NOW)
        w.dm.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
