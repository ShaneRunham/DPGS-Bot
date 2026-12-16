"""🕒 Crew clocks (clocks.py): hour labels across time zones and clock changes, Shane-only preview, renames only on a
new hour, permissions fixed after a mode change."""
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import clocks  # noqa: E402

UTC = dt.timezone.utc


def guild(voice=()):
    g = mock.MagicMock()
    g.default_role = "everyone"
    g.voice_channels = list(voice)
    g.get_member = lambda uid: "shane" if uid == clocks.SHANE else None
    g.me = "bot"
    g.create_voice_channel = mock.AsyncMock()
    return g


def chan(name, over):
    c = mock.MagicMock()
    c.name, c.overwrites, c.position = name, over, 4
    c.edit = mock.AsyncMock()
    return c


class Labels(unittest.TestCase):
    def test_winter(self):   # 16 Dec 19:30 UK: NY -5
        self.assertEqual(clocks.label(dt.datetime(2026, 12, 16, 19, 30, tzinfo=UTC)),
                         "🕖・🇬🇧 7pm・🇺🇸 2pm")

    def test_summer_and_midnight(self):   # July: UK +1, NY -4
        self.assertEqual(clocks.label(dt.datetime(2026, 7, 1, 23, 5, tzinfo=UTC)),
                         "🕛・🇬🇧 12am・🇺🇸 7pm")

    def test_noon(self):
        self.assertEqual(clocks.hour(dt.datetime(2026, 1, 1, 12, 0)), "12pm")


@mock.patch.dict(os.environ, {"CLOCKS": "shane"})
class Tick(unittest.IsolatedAsyncioTestCase):
    async def test_finds_old_and_new_names(self):
        for name in ("🕒・🇬🇧 4am · 🇺🇸 11pm", "🕓・🇬🇧 4am   🇺🇸 11pm"):
            self.assertIsNotNone(clocks.channel(guild([chan(name, {})])))
        self.assertIsNone(clocks.channel(guild([chan("🏍️・BLS · 230 riding", {})])))

    async def test_off_does_nothing(self):
        g = guild()
        with mock.patch.dict(os.environ, {"CLOCKS": "off"}):
            await clocks.tick(g)
        g.create_voice_channel.assert_not_called()

    async def test_makes_shane_only_channel_under_bls(self):
        bls = chan("🏍️・BLS · 230 riding", {"everyone": discord.PermissionOverwrite(connect=False)})
        g = guild([bls])
        await clocks.tick(g, dt.datetime(2026, 12, 16, 19, 0, tzinfo=UTC))
        args, kw = g.create_voice_channel.call_args
        self.assertTrue(args[0].startswith("🕖・🇬🇧 7pm"))
        self.assertEqual(kw["position"], 5)
        self.assertFalse(kw["overwrites"]["everyone"].view_channel)
        self.assertTrue(kw["overwrites"]["shane"].view_channel)
        self.assertTrue(kw["overwrites"]["bot"].view_channel and kw["overwrites"]["bot"].connect)   # else it loses the channel

    async def test_renames_only_on_new_hour(self):
        now = dt.datetime(2026, 12, 16, 19, 10, tzinfo=UTC)
        g = guild()
        c = chan(clocks.label(now), clocks.wanted(g))
        g.voice_channels = [c]
        await clocks.tick(g, now + dt.timedelta(minutes=40))   # 19:50, same hour
        c.edit.assert_not_called()
        await clocks.tick(g, now + dt.timedelta(minutes=55))   # 20:05
        self.assertEqual(c.edit.call_args.kwargs, {"name": clocks.label(now.replace(hour=20)), "reason": "Crew clocks"})

    async def test_going_live_copies_bls_viewers(self):
        now = dt.datetime(2026, 12, 16, 19, 10, tzinfo=UTC)
        bls_over = {"everyone": discord.PermissionOverwrite(view_channel=False, connect=False),
                    "verified": discord.PermissionOverwrite(view_channel=True),
                    "bot": discord.PermissionOverwrite(view_channel=True, manage_channels=True, connect=True)}
        g = guild()
        c = chan(clocks.label(now), clocks.wanted(g))   # made in shane mode
        g.voice_channels = [chan("🏍️・BLS · 230 riding", bls_over), c]
        c.delete = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"CLOCKS": "on"}):
            await clocks.tick(g, now)
        c.delete.assert_awaited_once()   # editing these overwrites is refused by Discord, so it's made again
        self.assertEqual(g.create_voice_channel.call_args.kwargs["overwrites"], bls_over)
        c.edit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
