"""Live BLS player count (2026-12-03, Shane picked option A): a locked voice channel at the top of the server, right
under #🪤・trap and above START HERE, named "🏍️・BLS · 241 riding". The number is BikeLife Society's player count from
Roblox's public games API (not BLS's own site). Rounded to the nearest 10 and renamed at most every 30 minutes (each rename is an audit-log entry; Shane
2026-12-04), and only when the rounded number changed. Nobody can join it: Connect is denied for everyone.
Off unless BLS_COUNT=on in .env. If the channel is deleted, the bot makes it again (copying the trap channel's view
permissions, so the same people see it).
(BLS update cards were built here 2026-12-04 and cut unused 2026-12-10: see git history.)
"""
from __future__ import annotations

import logging
import os
import time

import aiohttp
import discord


UNIVERSE = 10509890970          # BikeLife Society (root place 114502773150473)
API = f"https://games.roblox.com/v1/games?universeIds={UNIVERSE}"
PREFIX = "🏍️・BLS"
RENAME_EVERY = 30 * 60   # each rename is an audit-log entry (Shane 2026-12-04): at most one per 30 min, count rounded to 10
log = logging.getLogger("inspect-bot.blscount")


def label(n: int | None) -> str:
    return f"{PREFIX} · {n:,} riding" if n is not None else f"{PREFIX} · riding"


class BLSCount:
    def __init__(self, bot):
        self.bot = bot
        self.last: int | None = None   # latest exact BLS player count, shown in the bot's rotating status
        self.renamed_at = 0.0

    @staticmethod
    def on() -> bool:
        return os.environ.get("BLS_COUNT", "off") == "on"

    @staticmethod
    def channel(g: discord.Guild) -> discord.VoiceChannel | None:
        return next((c for c in g.voice_channels if c.name.startswith(PREFIX)), None)

    async def game(self) -> dict | None:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
                async with s.get(API, headers={"User-Agent": "DiscordBot (dpgs, 1)"}) as r:
                    if r.status != 200:
                        return None
                    data = (await r.json()).get("data") or []
                    return data[0] if data else None
        except Exception:
            log.exception("blscount: couldn't read the game")
            return None

    async def playing(self) -> int | None:
        g = await self.game()
        return int(g["playing"]) if g and "playing" in g else None

    async def ensure(self, g: discord.Guild, name: str) -> discord.VoiceChannel | None:
        ch = self.channel(g)
        if ch:
            return ch
        trap = next((c for c in g.text_channels if c.name.endswith("trap") and c.category is None), None)
        over = dict(trap.overwrites) if trap else {}
        base = over.get(g.default_role, discord.PermissionOverwrite())
        base.update(connect=False)
        over[g.default_role] = base
        try:
            ch = await g.create_voice_channel(name, overwrites=over, reason="Live BLS player count (blscount.py)")
        except discord.Forbidden:      # trap's overwrites name a permission the bot doesn't hold: just lock Connect
            ch = await g.create_voice_channel(name, overwrites={g.default_role: discord.PermissionOverwrite(connect=False)},
                                              reason="Live BLS player count (blscount.py)")
        log.info("blscount: made %s", ch.name)
        return ch

    async def tick(self, g: discord.Guild):
        """Every 10 minutes: put the current BLS player count in the channel name (only if it changed)."""
        if not self.on():
            return
        game = await self.game()
        n = int(game["playing"]) if game and "playing" in game else None
        if n is not None:
            self.last = n
        if n is None:
            return                      # keep the last number rather than blanking it
        name = label(int(round(n, -1)))   # nearest 10: small drifts (167 -> 171) don't rename, so fewer audit-log entries
        ch = await self.ensure(g, name)
        if ch and ch.name != name and time.time() - self.renamed_at >= RENAME_EVERY:
            await ch.edit(name=name, reason="BLS player count")
            self.renamed_at = time.time()
