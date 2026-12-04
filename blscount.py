"""Live BLS player count (2026-12-03, Shane picked option A): a locked voice channel at the top of the server, right
under #🪤・trap and above START HERE, named "🏍️・BLS · 241 riding". The number is BikeLife Society's player count from
Roblox's public games API (not BLS's own site). Rounded to the nearest 10 and renamed at most every 30 minutes (each rename is an audit-log entry; Shane
2026-12-04), and only when the rounded number changed. Nobody can join it: Connect is denied for everyone.
Off unless BLS_COUNT=on in .env. If the channel is deleted, the bot makes it again (copying the trap channel's view
permissions, so the same people see it).

BLS update cards (2026-12-04, Shane): the devs put the current update in the game's title ("[👕HELMETS + MORE!] BikeLife
Society"). When that tag changes, one card goes in #📰・bike-life-news: the update name, the "NEW:" line from the game
description, players riding now and a Play button. No ping. Hotfixes don't change the title, so they don't post. The
first tag seen is only remembered (no post); a tag posted before never posts again; at most one card per 6 hours.
Off unless BLS_NEWS=on (shane = preview: the card goes to Shane's DMs instead). State: blsnews.json (gitignored).
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path

import aiohttp
import discord

import cards

UNIVERSE = 10509890970          # BikeLife Society (root place 114502773150473)
API = f"https://games.roblox.com/v1/games?universeIds={UNIVERSE}"
PREFIX = "🏍️・BLS"
PLAY = "https://www.roblox.com/games/114502773150473"
NEWS_CH = "bike-life-news"
NEWS_FILE = Path(__file__).resolve().parent / "blsnews.json"
SHANE = 000000000000000000
GAP = 6 * 3600
RENAME_EVERY = 30 * 60   # each rename is an audit-log entry (Shane 2026-12-04): at most one per 30 min, count rounded to 10
log = logging.getLogger("inspect-bot.blscount")


def update_tag(name: str) -> str | None:
    """"[👕HELMETS + MORE!] BikeLife Society" -> "👕HELMETS + MORE!"; None if the title has no [tag]."""
    m = re.match(r"\s*\[([^\]]+)\]", name or "")
    return m.group(1).strip() if m else None


def pretty(tag: str) -> str:
    """"👕HELMETS + MORE!" -> "👕 Helmets + More!" (space after a leading emoji, Title Case words)."""
    m = re.match(r"^([^\w\s]+)\s*(.*)$", tag)
    lead, rest = (m.group(1) + " ", m.group(2)) if m else ("", tag)
    words = [w[:1].upper() + w[1:] for w in rest.lower().split()]
    return (lead + " ".join(words)).strip()


def whats_new(desc: str) -> str | None:
    """The first "NEW: ..." line of the game description, without the label and emoji, or None."""
    for line in (desc or "").splitlines():
        m = re.search(r"\bNEW\b\s*[:\-]\s*(.+)", line, re.I)
        if m:
            return m.group(1).strip()[:300]
    return None


def news_card(g, tag: str, desc: str, playing: int | None) -> tuple[discord.Embed, discord.ui.View]:
    new = whats_new(desc)
    text = "Bike Life Society just updated." + (f"\n**What's new:** {new}" if new else "") + \
           (f"\n\n🏍️ **{playing:,}** riding right now" if playing is not None else "")
    e = cards.house(cards.PURPLE, "🛠️ BLS UPDATE", pretty(tag), text, footer="DPGS · Spotted automatically")
    v = discord.ui.View()
    v.add_item(discord.ui.Button(label="Play BLS", emoji="▶️", url=PLAY))
    return e, v


def should_post(st: dict, tag: str | None, now: float) -> bool:
    """Post only for a tag never seen before, not on the very first look, and not twice inside GAP."""
    if not tag or tag in st.get("seen", []):
        return False
    return bool(st.get("seen")) and now - st.get("last_post", 0) >= GAP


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

    @staticmethod
    def news_mode() -> str:
        return os.environ.get("BLS_NEWS", "off")

    async def news(self, g: discord.Guild, game: dict):
        """A BLS update card in #bike-life-news when the game's title tag changes (BLS_NEWS=on, or shane = to Shane's DMs)."""
        mode = self.news_mode()
        if mode not in ("on", "shane"):
            return
        st = json.loads(NEWS_FILE.read_text()) if NEWS_FILE.exists() else {}
        tag, now = update_tag(game.get("name", "")), time.time()
        post = should_post(st, tag, now)
        if tag and tag not in st.get("seen", []):
            st["seen"] = (st.get("seen", []) + [tag])[-20:]
        if post:
            e, v = news_card(g, tag, game.get("description", ""), game.get("playing"))
            try:
                if mode == "on":
                    ch = next((c for c in g.text_channels if c.name.split("・")[-1] == NEWS_CH), None)
                    if ch:
                        await ch.send(embed=e, view=v)
                else:
                    await (await self.bot.fetch_user(SHANE)).send("BLS update spotted (preview, not posted):", embed=e, view=v)
                st["last_post"] = now
                log.info("blscount: BLS update card for %s", tag)
            except discord.HTTPException as ex:
                log.warning("blscount: couldn't post the update card: %s", ex)
        NEWS_FILE.write_text(json.dumps(st, ensure_ascii=False))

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
        if not self.on() and self.news_mode() == "off":
            return
        game = await self.game()
        if game:
            await self.news(g, game)
        if not self.on():
            return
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
