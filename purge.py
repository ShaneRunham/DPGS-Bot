"""/purge (2026-12-03, Shane): staff bulk-delete up to 1000 messages in a channel, optionally only one member's.

Co-Owners and up plus Temp Staff (trap.is_staff). Private confirm first ("pg:yes:<token>" / "pg:no:<token>", 2 min),
then the bot walks back through the channel and deletes in batches of 100 (Discord's bulk delete).
Never deletes: pinned messages (the cards), or anything older than 14 days (Discord refuses to bulk-delete those;
it stops there and says so). Logged as one line in #staff-log › 🛡️ Mod log. Bulk deletes don't fire the per-message
delete event, so the mod log isn't flooded; bot.py passes them to trades so purged listings are closed.
PURGE in .env: off (default) / shane (only Shane can run it, for the preview) / on. Needs Manage Messages and
Read Message History for the bot in the channel.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import secrets
import time

import discord

import cards
from trap import is_staff

SHANE = 000000000000000000
MAX, SCAN = 1000, 5000          # most messages one purge deletes / looks through when filtering by member
CONFIRM_S = 120
log = logging.getLogger("inspect-bot.purge")


def mode() -> str:
    return os.environ.get("PURGE", "off")


def can_use(member) -> bool:
    if mode() == "shane":
        return member.id == SHANE
    return mode() == "on" and is_staff(member)


def pick(messages, amount: int, member_id: int | None, now: dt.datetime):
    """From newest-first messages: (to delete, hit the 14-day wall). Skips pinned messages and other members."""
    cut = now - dt.timedelta(days=14) + dt.timedelta(minutes=5)   # a little margin so Discord never refuses a batch
    out, old = [], False
    for m in messages:
        if m.created_at < cut:
            old = True
            break
        if m.pinned or (member_id and m.author.id != member_id):
            continue
        out.append(m)
        if len(out) >= amount:
            break
    return out, old


def confirm_card(ch, amount: int, member) -> discord.Embed:
    who = f" from {member.mention}" if member else ""
    return cards.house(cards.RED, "🧹 PURGE", f"Delete {amount} message{'s' * (amount != 1)}{who}?",
                       f"In {ch.mention}. Pinned messages are kept. Anything older than 14 days can't be bulk-deleted, "
                       "so it stops there.\n**This can't be undone.**", footer="DPGS · Expires in 2 minutes")


class Purge:
    def __init__(self, bot: discord.Client):
        self.bot = bot
        self.pending: dict[str, dict] = {}

    async def start(self, interaction: discord.Interaction, amount: int, member: discord.Member | None):
        if not can_use(interaction.user):
            msg = "/purge isn't open yet." if mode() != "on" else "Only staff can use /purge."
            return await interaction.response.send_message(msg, ephemeral=True)
        ch = interaction.channel
        me = ch.permissions_for(interaction.guild.me)
        if not (me.manage_messages and me.read_message_history):
            return await interaction.response.send_message(
                f"I need **Manage Messages** and **Read Message History** in {ch.mention} to do that.", ephemeral=True)
        now = time.time()
        self.pending = {k: v for k, v in self.pending.items() if now - v["at"] < CONFIRM_S}
        token = secrets.token_hex(6)
        self.pending[token] = {"at": now, "user": interaction.user.id, "ch": ch.id, "n": amount,
                               "member": member.id if member else None}
        v = discord.ui.View(timeout=None)
        v.add_item(discord.ui.Button(custom_id=f"pg:yes:{token}", label=f"Delete {amount}", emoji="🧹",
                                     style=discord.ButtonStyle.danger))
        v.add_item(discord.ui.Button(custom_id=f"pg:no:{token}", label="Cancel", style=discord.ButtonStyle.secondary))
        await interaction.response.send_message(embed=confirm_card(ch, amount, member), view=v, ephemeral=True)

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("pg:"):
            return False
        _, action, token = (cid.split(":") + ["", ""])[:3]
        job = self.pending.pop(token, None)
        if not job or job["user"] != interaction.user.id or time.time() - job["at"] > CONFIRM_S:
            await interaction.response.edit_message(content="That purge has expired. Run `/purge` again.",
                                                    embed=None, view=None)
            return True
        if action != "yes":
            await interaction.response.edit_message(content="Cancelled, nothing deleted.", embed=None, view=None)
            return True
        await interaction.response.edit_message(content="🧹 Deleting…", embed=None, view=None)
        try:
            await self.run(interaction, job)
        except discord.HTTPException as e:
            log.warning("purge failed: %s", e)
            await interaction.edit_original_response(content=f"Stopped: Discord said `{e.text or e.status}`.")
        return True

    async def run(self, interaction: discord.Interaction, job: dict):
        ch = interaction.guild.get_channel_or_thread(job["ch"])
        if ch is None:
            return await interaction.edit_original_response(content="That channel's gone.")
        scan = SCAN if job["member"] else job["n"] + 60   # room for pinned ones in between
        since = discord.Object(discord.utils.time_snowflake(dt.datetime.fromtimestamp(job["at"], dt.timezone.utc)))
        msgs = [m async for m in ch.history(limit=scan, before=since)]   # only what was there when /purge ran
        todo, old = pick(msgs, job["n"], job["member"], discord.utils.utcnow())
        done = 0
        for i in range(0, len(todo), 100):
            batch = todo[i:i + 100]
            await ch.delete_messages(batch, reason=f"/purge by {interaction.user}")
            done += len(batch)
            if len(todo) > 100:
                await interaction.edit_original_response(content=f"🧹 Deleting… {done}/{len(todo)}")
        note = " Stopped at messages older than 14 days, which Discord won't bulk-delete." if old and done < job["n"] else ""
        member = interaction.guild.get_member(job["member"]) if job["member"] else None
        who = f" from {member.mention if member else job['member']}" if job["member"] else ""
        await interaction.edit_original_response(content=f"✅ Deleted **{done}** message{'s' * (done != 1)}{who} in "
                                                         f"{ch.mention}.{note}")
        e = discord.Embed(colour=0xE5484D, title="🧹 Messages purged",
                          description=f"{interaction.user.mention} deleted **{done}** message{'s' * (done != 1)}{who} "
                                      f"in {ch.mention}.{note}")
        try:
            await self.bot.modlog.post(interaction.guild, e)
        except Exception:
            log.exception("purge: couldn't log")
