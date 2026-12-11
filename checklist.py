"""🏍️ New rider checklist (2026-12-10, Shane): when someone verifies, the bot DMs them 3 steps that tick themselves:
  🪪 make your plate (/plate), 👋 say hi in #main-chat, 🎙️ hop in a voice channel.
Each step gives STEP_XP, all three a BONUS_XP on top; the DM card is edited as steps get done. "Join a ride" was the
first idea, but rides were almost never started (1 in two weeks), so voice it is. Tracking stops after DAYS days.
Only for people who verify from now on. CHECKLIST in .env: off (default) / shane (only Shane gets one, as a live
preview: `python checklist.py`) / on. State: checklist.json (gitignored): {member id: {ch, msg, done, at}}.
"""
from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path

import discord

import cards

log = logging.getLogger("inspect-bot.checklist")
FILE = Path(__file__).resolve().parent / "checklist.json"
SHANE = 000000000000000000
STEP_XP, BONUS_XP, DAYS = 50, 100, 14
STEPS = (("plate", "🏁", "Pass your tryout", "hop in 🎙️ Main VC and ask staff, passing unlocks your plate"),   # was "Make your plate" (plates are earned, 2026-12-11)
         ("hi", "👋", "Say hi in #main-chat", "introduce yourself to the crew"),
         ("voice", "🎙️", "Hop in a voice channel", "the crew hangs out in 🎙️ Main VC"))
MAIN = "main-chat"


def mode() -> str:
    return os.getenv("CHECKLIST", "off").strip().lower()


def card(done: list[str], expired: bool = False) -> discord.Embed:
    lines = []
    for key, emoji, title, how in STEPS:
        if key in done:
            lines.append(f"✅ ~~{title}~~ · +{STEP_XP} XP")
        else:
            lines.append(f"⬜ {emoji} **{title}**: {how}")
    if len(done) == len(STEPS):
        text = "\n".join(lines) + f"\n\n🎉 **All done, +{BONUS_XP} XP bonus.** Welcome to the crew, rider. 🏍️"
    else:
        text = (f"Three quick things to get you started. Each one ticks itself and gives you **+{STEP_XP} XP**, "
                f"and finishing all three gets a **+{BONUS_XP} XP** bonus.\n\n" + "\n".join(lines))
        if expired:
            text += "\n\n-# This checklist has ended, but you can still do all of these any time."
    return cards.house(cards.PINK, "🏍️ NEW RIDER CHECKLIST", "Get started in DPGS", text,
                       footer=f"Ticks itself as you go · {len(done)}/{len(STEPS)} done")


class Checklist:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}

    def save(self):
        FILE.write_text(json.dumps(self.st))

    def wanted(self, member) -> bool:
        m = mode()
        return m == "on" or (m == "shane" and member.id == SHANE)

    async def start(self, member):
        """Just verified: send the card (once per person, ever)."""
        if not self.wanted(member) or member.bot or str(member.id) in self.st:
            return
        try:
            msg = await member.send(embed=card([]))
        except discord.HTTPException:
            return   # DMs closed
        self.st[str(member.id)] = {"ch": msg.channel.id, "msg": msg.id, "done": [], "at": time.time()}
        self.save()
        await self.check_plate(member)

    def open(self, uid: int) -> dict | None:
        rec = self.st.get(str(uid))
        return rec if rec and not rec.get("closed") else None

    async def tick_off(self, member, key: str):
        rec = self.open(member.id)
        if not rec or key in rec["done"]:
            return
        rec["done"].append(key)
        finished = len(rec["done"]) == len(STEPS)
        if finished:
            rec["closed"] = True
        self.save()
        levels = getattr(self.bot, "levels", None)
        if levels is not None:
            try:
                await levels.add(member, STEP_XP + (BONUS_XP if finished else 0), f"checklist: {key}")
            except Exception as e:   # XP is a bonus: never let it stop the tick
                log.warning("checklist: XP for %s failed: %s", member, e)
        await self.redraw(rec)

    async def redraw(self, rec, expired: bool = False):
        try:
            ch = self.bot.get_partial_messageable(rec["ch"])
            await ch.get_partial_message(rec["msg"]).edit(embed=card(rec["done"], expired))
        except discord.HTTPException as e:
            log.warning("checklist: couldn't update a card: %s", e)

    # --- the three steps -----------------------------------------------------------------------------
    async def check_plate(self, member):
        plates = getattr(self.bot, "plates", None)
        import crew
        if (plates is not None and plates.rec(member.id)) or crew.rank_of(member) is not None:   # passed the tryout (or had a plate before)
            await self.tick_off(member, "plate")

    async def on_message(self, message: discord.Message):
        if (message.guild and isinstance(message.author, discord.Member) and not message.author.bot
                and message.channel.name.split("・")[-1] == MAIN and self.open(message.author.id)):
            await self.tick_off(message.author, "hi")

    async def on_voice(self, member, after):
        if after.channel and self.open(member.id):
            await self.tick_off(member, "voice")

    async def tick(self, g, now: float | None = None):
        """Every minute: plates made since, and close cards older than DAYS."""
        now = time.time() if now is None else now
        for uid, rec in list(self.st.items()):
            if rec.get("closed"):
                continue
            if now - rec["at"] > DAYS * 86400:
                rec["closed"] = True
                self.save()
                await self.redraw(rec, expired=True)
                continue
            m = g.get_member(int(uid)) if g else None
            if m:
                await self.check_plate(m)


if __name__ == "__main__":   # CHECKLIST=shane preview: start Shane's own card through the running bot's state file
    import asyncio
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")

    async def main():
        i = discord.Intents.none()
        i.guilds = i.members = True
        c = discord.Client(intents=i)

        @c.event
        async def on_ready():
            try:
                g = c.get_guild(int(os.environ["GUILD_ID"]))
                me = g.get_member(SHANE) or await g.fetch_member(SHANE)
                box = Checklist(c)
                box.st.pop(str(SHANE), None)
                os.environ["CHECKLIST"] = "shane"
                await box.start(me)
                print("sent", box.st.get(str(SHANE)))
            finally:
                await c.close()
        await c.start(os.environ["INSPECT_BOT_TOKEN"])
    asyncio.run(main())
