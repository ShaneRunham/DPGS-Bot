"""🔑 Temp Staff (2026-12-02, Shane): moderator powers for a while, then they come back off by themselves.

/tempstaff give <member> <days>, /tempstaff remove <member>, /tempstaff list. Staff and above only (Manage Server).
The role is made by the bot (below its own role); Shane sets its permissions in Server Settings: timeout, kick,
delete messages, manage threads, move/mute in voice, no ban, no @everyone, no admin. Counts as staff to the bot
(staffroles.TEMP_STAFF in every is_staff check), but not for the Apps-menu tools (those need Manage Server).
Expiry is checked hourly (bot.py). Every give/remove/expiry is DMed to the member and logged in the 🛡️ Mod log.
State: tempstaff.json (gitignored): {member id: until (unix time)}.
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import discord

import stafflog

FILE = Path(__file__).resolve().parent / "tempstaff.json"
ROLE = "🔑 Temp Staff"
MAX_DAYS = 30
log = logging.getLogger("inspect-bot.tempstaff")


class TempStaff:
    def __init__(self, bot):
        self.bot = bot
        self.st = json.loads(FILE.read_text()) if FILE.exists() else {}

    def save(self):
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.st))
        tmp.replace(FILE)

    @staticmethod
    def role(g):
        return discord.utils.get(g.roles, name=ROLE)

    async def note(self, g, text: str):
        try:
            ch = await stafflog.target(self.bot, g, "mod")
            if ch:
                await ch.send(text, allowed_mentions=discord.AllowedMentions.none())
        except Exception:
            log.exception("tempstaff: couldn't log")

    async def grant(self, g, member: discord.Member, days: int, by) -> str:
        """Give Temp Staff for `days` (Discord menu and the HQ website share this). Returns the reply text."""
        role = self.role(g)
        if not role:
            return f"There's no **{ROLE}** role yet."
        if member.bot:
            return "Bots can't be temp staff."
        days = max(1, min(MAX_DAYS, days))
        until = time.time() + days * 86400
        try:
            await member.add_roles(role, reason=f"Temp staff for {days} day(s), by {by}")
        except discord.HTTPException as e:
            return f"Couldn't give the role: {e}"
        self.st[str(member.id)] = until
        self.save()
        try:
            await member.send(f"🔑 You've been made **Temp Staff** in DPGS until <t:{int(until)}:f>. "
                              "It comes off by itself after that.")
        except discord.HTTPException:
            pass
        await self.note(g, f"🔑 **Temp staff given** · {member.mention} for {days} day(s), until "
                           f"<t:{int(until)}:f>, by {getattr(by, 'mention', by)}")
        log.info("tempstaff: %s gave %s %s day(s)", by, member, days)
        return f"🔑 **{member.display_name}** is temp staff until <t:{int(until)}:f> (<t:{int(until)}:R>)."

    async def give(self, interaction: discord.Interaction, member: discord.Member, days: int):
        await interaction.response.send_message(await self.grant(interaction.guild, member, days, interaction.user),
                                                ephemeral=True)

    async def remove(self, interaction: discord.Interaction, member: discord.Member):
        role = self.role(interaction.guild)
        had = bool(role and role in member.roles) or str(member.id) in self.st
        if not had:
            return await interaction.response.send_message(f"{member.display_name} isn't temp staff.", ephemeral=True)
        await self.take(interaction.guild, member, f"removed by {interaction.user.mention}")
        await interaction.response.send_message(f"✅ **{member.display_name}** is no longer temp staff.", ephemeral=True)

    async def take(self, g, member: discord.Member | None, why: str, uid: str | None = None):
        uid = uid or str(member.id)
        self.st.pop(uid, None)
        self.save()
        role = self.role(g)
        if member and role and role in member.roles:
            try:
                await member.remove_roles(role, reason=f"Temp staff ended: {why}")
            except discord.HTTPException:
                log.exception("tempstaff: couldn't remove role from %s", member)
        if member:
            try:
                await member.send("🔑 Your **Temp Staff** role in DPGS has ended. Thanks for the help!")
            except discord.HTTPException:
                pass
        await self.note(g, f"🔑 **Temp staff ended** · {member.mention if member else uid} ({why})")
        log.info("tempstaff: %s ended (%s)", member or uid, why)

    async def show(self, interaction: discord.Interaction):
        if not self.st:
            return await interaction.response.send_message("Nobody is temp staff right now.", ephemeral=True)
        lines = []
        for uid, until in sorted(self.st.items(), key=lambda x: x[1]):
            m = interaction.guild.get_member(int(uid))
            lines.append(f"🔑 {m.mention if m else uid} until <t:{int(until)}:f> (<t:{int(until)}:R>)")
        await interaction.response.send_message("\n".join(lines), ephemeral=True,
                                                allowed_mentions=discord.AllowedMentions.none())

    async def tick(self, g: discord.Guild):
        """Hourly: take the role back from anyone whose time is up."""
        for uid, until in list(self.st.items()):
            if until <= time.time():
                await self.take(g, g.get_member(int(uid)), "time's up", uid=uid)
