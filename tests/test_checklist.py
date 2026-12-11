"""🏍️ New rider checklist (checklist.py): one card per person, steps tick once, XP + bonus, expiry, modes."""
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import checklist  # noqa: E402

T0 = 1_800_000_000.0


def member(uid=5):
    m = mock.MagicMock(spec=discord.Member)
    m.id, m.bot = uid, False
    m.send = mock.AsyncMock(return_value=NS(id=99, channel=NS(id=77)))
    return m


def box(plates=None):
    b = checklist.Checklist.__new__(checklist.Checklist)
    b.st, b.save = {}, lambda: None
    b.bot = NS(levels=NS(add=mock.AsyncMock()), plates=NS(rec=lambda uid: (plates or {}).get(uid)))
    b.redraw = mock.AsyncMock()
    return b


@mock.patch.dict(os.environ, {"CHECKLIST": "on"})
class Checklist(unittest.IsolatedAsyncioTestCase):
    async def test_start_once(self):
        b, m = box(), member()
        await b.start(m)
        await b.start(m)
        m.send.assert_awaited_once()
        self.assertEqual(b.st["5"]["done"], [])

    async def test_existing_plate_ticks_at_once(self):
        b, m = box({5: {"text": "RIDER"}}), member()
        await b.start(m)
        self.assertEqual(b.st["5"]["done"], ["plate"])
        b.bot.levels.add.assert_awaited_once_with(m, checklist.STEP_XP, "checklist: plate")

    async def test_steps_tick_once_and_bonus(self):
        b, m = box(), member()
        await b.start(m)
        main = NS(name="💬・main-chat")
        msg = NS(guild=1, author=m, channel=main)
        await b.on_message(msg)
        await b.on_message(msg)
        await b.on_voice(m, NS(channel="Main VC"))
        self.assertEqual(b.bot.levels.add.await_count, 2)
        b.bot.plates = NS(rec=lambda uid: {"text": "X"})
        await b.check_plate(m)
        self.assertEqual(b.bot.levels.add.call_args.args[1], checklist.STEP_XP + checklist.BONUS_XP)
        self.assertTrue(b.st["5"]["closed"])
        await b.on_voice(m, NS(channel="Main VC"))           # closed: nothing more
        self.assertEqual(b.bot.levels.add.await_count, 3)

    async def test_other_channels_dont_count(self):
        b, m = box(), member()
        await b.start(m)
        await b.on_message(NS(guild=1, author=m, channel=NS(name="🎙️・bot-cmds")))
        self.assertEqual(b.st["5"]["done"], [])

    async def test_expires(self):
        b, m = box(), member()
        await b.start(m)
        b.st["5"]["at"] = T0
        g = NS(get_member=lambda uid: m)
        await b.tick(g, now=T0 + checklist.DAYS * 86400 + 1)
        self.assertTrue(b.st["5"]["closed"])
        self.assertTrue(b.redraw.call_args.kwargs.get("expired"))

    async def test_closed_dms(self):
        b, m = box(), member()
        m.send.side_effect = discord.Forbidden(NS(status=403, reason="x"), "closed")
        await b.start(m)
        self.assertEqual(b.st, {})

    @mock.patch.dict(os.environ, {"CHECKLIST": "shane"})
    async def test_shane_mode_only_shane(self):
        b = box()
        await b.start(member(5))
        await b.start(member(checklist.SHANE))
        self.assertEqual(list(b.st), [str(checklist.SHANE)])

    def test_card(self):
        e = checklist.card(["plate"])
        self.assertIn("✅ ~~Pass your tryout~~", e.description)
        self.assertIn("⬜ 👋 **Say hi in #main-chat**", e.description)
        self.assertIn("All done", checklist.card(["plate", "hi", "voice"]).description)


if __name__ == "__main__":
    unittest.main()
