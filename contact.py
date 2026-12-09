"""🆘 Contact staff (2026-12-09, Shane): a button on the help-desk card opens a short form; the bot opens a private
thread in #❓・help-desk with the member and pings Co-Owner and up there (Shane: not in staff-talk). Staff (or the
member) press Close: the thread is archived and the member gets a DM.

CONTACT in .env: off (default) / shane (only Shane can use it, nobody is pinged: for testing) / on.
One open request per member, and a cooldown between new ones. Buttons: "cs:open", "cs:close:<user id>";
the form is "cs:form". State: contact.json (gitignored): {"open": {user id: thread id}, "last": {user id: time}}.
"""
from __future__ import annotations

import json
import logging
import os
import time
from pathlib import Path

import discord

import cards

log = logging.getLogger("inspect-bot.contact")
SHANE = 000000000000000000
CHANNEL = "help-desk"
FILE = Path(__file__).resolve().parent / "contact.json"
STAFF = ("Co-Owner", "Owner 🌐", "Founder 👑")   # pinged and allowed to close (Shane 2026-12-09: Co-Owner and up)
COOLDOWN = 10 * 60                                 # seconds between new requests from one member
TOPICS = "Report someone · Appeal · Problem or question · Other"


def mode() -> str:
    return os.getenv("CONTACT", "off").strip().lower()


def live() -> bool:
    return mode() == "on"


def is_staff(member) -> bool:
    return bool(getattr(member, "guild_permissions", None) and member.guild_permissions.administrator) or \
        any(r.name in STAFF for r in getattr(member, "roles", []))


def button() -> discord.ui.Button:
    return discord.ui.Button(custom_id="cs:open", label="Contact staff", emoji="🆘", style=discord.ButtonStyle.danger)


def close_view(uid: int) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Button(custom_id=f"cs:close:{uid}", label="Close", emoji="✅",
                                 style=discord.ButtonStyle.secondary))
    return v


class Form(discord.ui.Modal, title="🆘 Contact staff"):
    """Answered by Contact.handle from its custom_id, so it still works if the bot restarted while it was open."""
    about = discord.ui.TextInput(label="What's it about?", placeholder=TOPICS, max_length=60, custom_id="cs:about")
    details = discord.ui.TextInput(label="Tell us what happened", style=discord.TextStyle.paragraph,
                                   min_length=10, max_length=1000, custom_id="cs:details",
                                   placeholder="Who, what, when. Add screenshots in the thread after.")

    def __init__(self):
        super().__init__(custom_id="cs:form")


def form_values(data: dict) -> dict:
    out = {}
    for row in data.get("components", []):
        for c in row.get("components", []) or ([row["component"]] if row.get("component") else []):
            out[c.get("custom_id")] = (c.get("value") or "").strip()
    return out


class Contact:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}
        self.st.setdefault("open", {})
        self.st.setdefault("last", {})

    def save(self):
        FILE.write_text(json.dumps(self.st))

    def allowed(self, user) -> bool:
        return live() or (mode() == "shane" and user.id == SHANE)

    def wait(self, uid: int, now: float | None = None) -> int:
        """Seconds left before this member can open another request (0 = now)."""
        now = time.time() if now is None else now
        return max(0, int(self.st["last"].get(str(uid), 0) + COOLDOWN - now))

    async def still_open(self, g, uid: int):
        """Their open thread, or None (and forgotten) if it was closed, archived or deleted."""
        tid = self.st["open"].get(str(uid))
        if not tid:
            return None
        t = g.get_thread(tid) if g else None
        if t is None and g:
            try:
                t = await g.fetch_channel(tid)
            except discord.HTTPException:
                t = None
        if t is None or getattr(t, "archived", False):
            self.st["open"].pop(str(uid), None)
            self.save()
            return None
        return t

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("cs:"):
            return False
        try:
            if cid == "cs:open":
                await self.open_form(interaction)
            elif cid == "cs:form":
                await self.create(interaction, form_values(interaction.data))
            elif cid.startswith("cs:close:"):
                await self.close(interaction, int(cid.split(":")[2]))
        except discord.HTTPException as e:
            log.warning("contact: %s failed: %s", cid, e)
            if not interaction.response.is_done():
                await interaction.response.send_message("Something went wrong. Try again in a minute.", ephemeral=True)
        return True

    async def open_form(self, interaction):
        u = interaction.user
        if not self.allowed(u):
            return await interaction.response.send_message("This isn't open yet.", ephemeral=True)
        t = await self.still_open(interaction.guild or self.bot.guild(), u.id)
        if t:
            return await interaction.response.send_message(f"You already have a request open: {t.mention}", ephemeral=True)
        if self.wait(u.id) and not (mode() == "shane"):
            return await interaction.response.send_message(
                f"You can open another request <t:{int(time.time()) + self.wait(u.id)}:R>.", ephemeral=True)
        await interaction.response.send_modal(Form())

    async def create(self, interaction, values: dict):
        g, u = interaction.guild or self.bot.guild(), interaction.user
        if not self.allowed(u) or not g:
            return await interaction.response.send_message("This isn't open yet.", ephemeral=True)
        if await self.still_open(g, u.id) or (self.wait(u.id) and mode() != "shane"):
            return await interaction.response.send_message("You already have a request open.", ephemeral=True)
        ch = next((c for c in g.text_channels if c.name.split("・")[-1] == CHANNEL), None)
        if not ch:
            return await interaction.response.send_message("Can't find the help desk. Message a staff member.",
                                                           ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        about = values.get("cs:about") or "Other"
        details = values.get("cs:details") or "-"
        # reserve the slot before any await that could let a second press through
        self.st["last"][str(u.id)] = time.time()
        self.save()
        t = await ch.create_thread(name=f"🆘 {u.display_name}"[:90], type=discord.ChannelType.private_thread,
                                   invitable=False, auto_archive_duration=10080, reason=f"Contact staff: {u}")
        self.st["open"][str(u.id)] = t.id
        self.save()
        roles = [r for r in g.roles if r.name in STAFF] if live() else []
        e = cards.house(cards.RED, "🆘 CONTACT STAFF", about[:240], details,
                        footer="DPGS · Only you and staff can see this thread")
        await t.send(" ".join([u.mention] + [r.mention for r in roles]), embed=e, view=close_view(u.id),
                     allowed_mentions=discord.AllowedMentions(users=[u], roles=roles, everyone=False))
        await t.send(f"{u.mention} staff will reply here. Add screenshots or anything else below.",
                     allowed_mentions=discord.AllowedMentions.none())
        await interaction.followup.send(f"✅ Sent. Your private thread with staff: {t.mention}", ephemeral=True)

    async def close(self, interaction, uid: int):
        u = interaction.user
        if not (is_staff(u) or u.id == uid):
            return await interaction.response.send_message("Only staff or the person who opened this can close it.",
                                                           ephemeral=True)
        t = interaction.channel
        await interaction.response.edit_message(view=None)
        await t.send(f"✅ Closed by {u.mention}.", allowed_mentions=discord.AllowedMentions.none())
        if self.st["open"].get(str(uid)) == getattr(t, "id", None):
            self.st["open"].pop(str(uid), None)
            self.save()
        if u.id != uid:
            m = interaction.guild.get_member(uid) if interaction.guild else None
            if m:
                try:
                    await m.send("✅ Your **Contact staff** request in DPGS has been closed. Need anything else? "
                                 "Press 🆘 Contact staff in ❓・help-desk again.")
                except discord.HTTPException:
                    pass
        try:
            await t.edit(name=("✅ " + t.name.removeprefix("🆘 "))[:90], archived=True)
        except discord.HTTPException as e:
            log.warning("contact: couldn't archive %s: %s", t, e)
