"""💤 Inactive role (2026-12-16, Shane, from CLNR on his bot ideas list): members with no message and no voice for DAYS
days get the 💤 Inactive role, so staff can see the dead weight at a glance. It comes off the moment they post or
join voice. Never kicks, never DMs the member. Staff (crew.is_staff), bots and Shane's alt never get it.
Uses the bot's activity tracking (bot.seen, activity.json): someone never seen counts from when tracking began
(bot.since) or when they joined, whichever is later, like /inspect's quiet list.
INACTIVE in .env: off (default) / shane (no roles touched: DMs Shane the list that WOULD get it, when it changes) / on.
The role is made by the bot (grey, no permissions, not shown separately). State: inactive.json (gitignored).
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
from pathlib import Path

import discord

import crew

DAYS = 30
NAME = "💤 Inactive"
COLOUR = discord.Colour(0x747F8D)
SHANE = 000000000000000000
ALT = 000000000000000000   # shanerunhamalt, Shane's test account
FILE = Path(__file__).resolve().parent / "inactive.json"
log = logging.getLogger("inspect-bot.inactive")


def mode() -> str:
    return os.getenv("INACTIVE", "off").strip().lower()


def days_quiet(m, seen: dict, since: dt.datetime, now: dt.datetime) -> int:
    last = seen.get(m.id) or max(since, m.joined_at or since)
    return (now - last).days


def ranked(g, seen: dict, since: dt.datetime, now: dt.datetime) -> list:
    """(member, days quiet) for everyone the role can apply to, quietest first."""
    out = [(m, days_quiet(m, seen, since, now)) for m in g.members
           if not m.bot and m.id != ALT and not crew.is_staff(m)]
    return sorted(out, key=lambda x: -x[1])


def who(g, seen: dict, since: dt.datetime, now: dt.datetime) -> list:
    """(member, days) for everyone who should have the role, quietest first."""
    return [x for x in ranked(g, seen, since, now) if x[1] >= DAYS]


def role(g):
    return discord.utils.get(g.roles, name=NAME)


class Inactive:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}

    async def tick(self, g, now: dt.datetime | None = None):
        """Every minute (cheap: API calls only when someone changes)."""
        if mode() not in ("shane", "on"):
            return
        now = now or discord.utils.utcnow()
        quiet = who(g, self.bot.seen, self.bot.since, now)
        if mode() == "shane":
            sig = sorted(m.id for m, _ in quiet)
            if sig != self.st.get("previewed"):
                await self.preview(quiet, ranked(g, self.bot.seen, self.bot.since, now), now)
                self.st["previewed"] = sig
                FILE.write_text(json.dumps(self.st))
            return
        r = role(g)
        if r is None:
            r = await g.create_role(name=NAME, colour=COLOUR, permissions=discord.Permissions.none(),
                                    reason=f"💤 Inactive: {DAYS}+ days with no messages or voice (inactive.py)")
        should = {m.id for m, _ in quiet}
        for m, d in quiet:
            if r not in m.roles:
                await m.add_roles(r, reason=f"💤 {d} days with no messages or voice")
                log.info("inactive: gave %s (%d days)", m, d)
        for m in list(r.members):
            if m.id not in should:
                await m.remove_roles(r, reason="💤 Active again")
                log.info("inactive: took off %s", m)

    async def active(self, member):
        """They just posted or joined voice: take the role off straight away."""
        if mode() != "on":
            return
        r = role(member.guild)
        if r and r in getattr(member, "roles", []):
            try:
                await member.remove_roles(r, reason="💤 Active again")
            except discord.HTTPException as e:
                log.warning("inactive: couldn't take the role off %s: %s", member, e)

    async def preview(self, quiet: list, everyone: list, now: dt.datetime):
        name = lambda m: discord.utils.escape_markdown(m.display_name)
        head = (f"💤 **Inactive role preview** (nothing changed): {len(quiet)} member{'s' if len(quiet) != 1 else ''} "
                f"would get **{NAME}** now ({DAYS}+ days, no messages or voice).")
        body = "\n".join(f"• {name(m)}: {d} days" for m, d in quiet) or \
            f"Nobody yet: tracking began {self.bot.since:%d %b}, so the first can come {self.bot.since + dt.timedelta(days=DAYS):%a %d %b}."
        nxt = [(m, d) for m, d in everyone if d < DAYS][:12]
        due = lambda m: (self.bot.seen.get(m.id) or max(self.bot.since, m.joined_at or self.bot.since)) + dt.timedelta(days=DAYS)
        if nxt:
            body += "\n\n**Next up** (if they stay quiet):\n" + "\n".join(
                f"• {name(m)}: {d} days, gets it <t:{int(due(m).timestamp())}:d>" for m, d in nxt)
        try:
            user = self.bot.get_user(SHANE) or await self.bot.fetch_user(SHANE)
            await user.send((head + "\n" + body)[:2000], allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as e:
            log.warning("inactive: couldn't DM Shane: %s", e)
