"""🕒 Crew clocks (2026-12-16): one locked voice channel under the BLS count showing the hour for the crew's two
main timezones (#main-chat poll): "🕖・🇬🇧 7pm   🇺🇸 2pm" (the clock face shows the UK hour, gaps instead of dots). Hours only, so it renames about once an hour: each rename is an audit-log entry
(Shane's worry with the BLS count, 2026-12-04). Rideout times already show in everyone's own time via <t:...> and
Discord events; this is just "what time is it for them now". Nobody can join it.
CLOCKS in .env: off (default) / shane (channel only Shane can see, for the preview) / on (same viewers as the BLS
count channel). Switching mode fixes the channel's permissions on the next minute tick. Delete the channel and the bot
makes it again.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
from zoneinfo import ZoneInfo

import discord

import blscount

PREFIX = "🕒・"   # old name (option A), still recognised
GAP = "   "
SHANE = 000000000000000000
ZONES = (("🇬🇧", "Europe/London"), ("🇺🇸", "America/New_York"))   # Shane 2026-12-16: just UK/US (Germany and SA dropped)
log = logging.getLogger("inspect-bot.clocks")


def mode() -> str:
    return os.getenv("CLOCKS", "off").strip().lower()


def hour(t: dt.datetime) -> str:
    return f"{t.hour % 12 or 12}{'am' if t.hour < 12 else 'pm'}"


def face(t: dt.datetime) -> str:
    """The clock emoji whose hands show this hour: 🕐 (1) ... 🕛 (12)."""
    return chr(0x1F550 + (t.hour % 12 or 12) - 1)


def label(now: dt.datetime | None = None) -> str:
    """Option B (2026-12-16): live clock face (UK hour), then flag + time pairs with a gap instead of dots."""
    now = now or dt.datetime.now(dt.timezone.utc)
    uk = now.astimezone(ZoneInfo(ZONES[0][1]))
    return face(uk) + "・" + GAP.join(f"{flag} {hour(now.astimezone(ZoneInfo(z)))}" for flag, z in ZONES)


def wanted(g: discord.Guild) -> dict:
    """Permissions for the mode: Shane only, or the BLS count channel's viewers. Connect denied either way."""
    if mode() == "shane":
        me = g.get_member(SHANE)
        over = {g.default_role: discord.PermissionOverwrite(view_channel=False, connect=False)}
        if me:
            over[me] = discord.PermissionOverwrite(view_channel=True)
        if g.me:   # the bot must see its own channel, or it forgets it on restart and makes another (2026-12-16)
            over[g.me] = discord.PermissionOverwrite(view_channel=True)
        return over
    bls = blscount.BLSCount.channel(g)
    if bls:
        return dict(bls.overwrites)
    return {g.default_role: discord.PermissionOverwrite(connect=False)}


def channel(g: discord.Guild) -> discord.VoiceChannel | None:
    """The clock channel: name starts with a clock face (🕐-🕛) and ・ (or the old 🕒・)."""
    return next((c for c in g.voice_channels
                 if c.name.startswith(PREFIX) or (len(c.name) > 1 and 0x1F550 <= ord(c.name[0]) <= 0x1F55B and c.name[1] == "・")), None)


async def tick(g: discord.Guild, now: dt.datetime | None = None):
    """Every minute: make the channel if it's missing, rename it when an hour changes, fix permissions after a mode change."""
    if mode() not in ("shane", "on"):
        return
    name, over = label(now), wanted(g)
    ch = channel(g)
    if ch is None:
        bls = blscount.BLSCount.channel(g)
        kw = {"position": bls.position + 1} if bls else {}
        await g.create_voice_channel(name, overwrites=over, reason="Crew clocks (clocks.py)", **kw)
        log.info("clocks: made %s", name)
        return
    changes = {}
    if ch.name != name:
        changes["name"] = name
    if dict(ch.overwrites) != over:
        changes["overwrites"] = over
    if changes:
        await ch.edit(reason="Crew clocks", **changes)
