"""Server milestones (2026-12-10, Shane): a card in #announcements when DPGS reaches 50, 75, 100, then every 50
members (people only, bots not counted), and on the server's birthday (created 6 Sep 2026). Each milestone posts
once: people leaving and rejoining never repeat one. No @everyone ping.

MILESTONES in .env: off (default) / shane (cards go to Shane's DMs instead: preview) / on.
State: milestones.json (gitignored): {"done": highest member milestone posted, "birthday": last year posted}.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo

import discord

import cards

log = logging.getLogger("inspect-bot.milestones")
FILE = Path(__file__).resolve().parent / "milestones.json"
SHANE = 000000000000000000
CHANNEL = "announcements"
BORN = dt.date(2026, 9, 6)
LONDON = ZoneInfo("Europe/London")


def mode() -> str:
    return os.getenv("MILESTONES", "off").strip().lower()


def step_for(n: int) -> int:
    """The highest milestone at or below n members (0 = none yet): 50, 75, 100, 150, 200, ..."""
    if n < 50:
        return 0
    if n < 75:
        return 50
    if n < 100:
        return 75
    return n // 50 * 50


def members_card(n: int) -> discord.Embed:
    return cards.house(cards.PINK, "🎉 MILESTONE", f"🏍️ {n} riders strong",
                       f"DPGS just hit **{n} members**. Thanks to everyone who rides with the crew.\n"
                       "Know someone who should be here? Bring them through. 💯")


def birthday_card(years: int) -> discord.Embed:
    age = "1 year" if years == 1 else f"{years} years"
    return cards.house(cards.PINK, "🎂 DPGS BIRTHDAY", f"DPGS turns {years} today",
                       f"**{age}** since DPGS started on **{BORN:%-d %B %Y}**.\n"
                       "Thanks to everyone who's ridden with us. Here's to the next one 🏍️")


def humans(g) -> int:
    return sum(1 for m in g.members if not m.bot)


class Milestones:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}

    def save(self):
        FILE.write_text(json.dumps(self.st))

    async def post(self, g, embed):
        if mode() == "shane":
            user = self.bot.get_user(SHANE) or await self.bot.fetch_user(SHANE)
            await user.send("**Preview (MILESTONES=shane):** this would go in #announcements", embed=embed)
            return
        ch = next((c for c in g.text_channels if c.name.split("・")[-1] == CHANNEL), None)
        if ch:
            await ch.send(embed=embed)

    def prime(self, g):
        """First run (at start-up): begin from where the server is now, so there's no catch-up post."""
        if "done" not in self.st and g and mode() in ("on", "shane"):
            self.st["done"] = step_for(humans(g))
            self.save()

    async def check(self, g):
        """After a join: post the newest member milestone reached, once."""
        if mode() not in ("on", "shane") or not g:
            return
        self.prime(g)
        step = step_for(humans(g))
        if step > self.st["done"]:
            self.st["done"] = step
            self.save()
            try:
                await self.post(g, members_card(step))
            except discord.HTTPException as e:
                log.warning("milestones: couldn't post %s: %s", step, e)

    async def tick(self, g, today: dt.date | None = None):
        """Every few hours: the birthday card on 6 Sep (London time), once a year."""
        if mode() not in ("on", "shane") or not g:
            return
        today = today or dt.datetime.now(LONDON).date()
        years = today.year - BORN.year
        if (today.month, today.day) == (BORN.month, BORN.day) and years > 0 and self.st.get("birthday") != today.year:
            self.st["birthday"] = today.year
            self.save()
            try:
                await self.post(g, birthday_card(years))
            except discord.HTTPException as e:
                log.warning("milestones: couldn't post birthday: %s", e)
