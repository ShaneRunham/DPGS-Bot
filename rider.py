"""/rider [member] (2026-12-01; moved out of garage.py when the garage was cut, 2026-12-10): a licence-style card
(ridercard.py) with their /plate, level, server rank, XP, crew rank, time in the crew and level badge. Answers
privately; your own card has a Share button. Buttons: "rp:share:<uid>".
"""
from __future__ import annotations

import asyncio
import io

import discord

import crew
import levels as lvmod

INK, DIM, PINK, AMBER, GREEN = (240, 232, 238), (150, 135, 150), (255, 40, 110), (255, 176, 60), (60, 220, 140)
CREW_SHORT = {crew.PROSPECT: "PROSPECT", crew.CERTI: "CERTI", crew.ELITE: "ELITE"}


def stats(level: int, rank: int, xp: int, crew_rank: str | None, tenure: str | None) -> list:
    return [("LEVEL", str(level), PINK), ("SERVER RANK", f"#{rank}", INK), ("XP", lvmod.short(xp), INK),
            ("CREW", CREW_SHORT.get(crew_rank, "—"), AMBER),
            ("IN CREW", tenure.replace("📅", "").strip().upper() if tenure else ("< 1 MONTH" if crew_rank else "—"), GREEN)]


class Rider:
    def __init__(self, bot):
        self.bot = bot

    async def card(self, member: discord.Member) -> bytes:
        bot, g = self.bot, member.guild
        lv = getattr(bot, "levels", None)
        xp = lv.xp(member.id) if lv else 0
        level = lvmod.level_of(xp)[0]
        rank = lv.position(g, member.id)[0] if lv else 0
        badge = next((r.name for r in reversed(lv.badge_roles(g)) if r and r in member.roles), None) if lv else None
        tenure = next((r.name for r in member.roles if r.name.startswith("📅")), None)
        avatar = await member.display_avatar.replace(size=512, format="png").read()
        from ridercard import rider_card
        since = member.joined_at.strftime("%b %Y").upper() if member.joined_at else "?"
        pl = getattr(bot, "plates", None)
        path = pl.cached(member.id) if pl else None             # their latest /plate image (plates.py)
        plate = path.read_bytes() if path else (await pl.blank_plate() if pl else None)   # none yet: blank Temp Tag
        row = [lvmod.bare(badge).upper()] if badge else ["NONE YET · LEVEL 5 GETS THE FIRST"]
        # drawing takes about a second: do it off the event loop so the bot (and the HQ website) never stall on it
        import licence
        name = lvmod.plain(member.display_name)
        if licence.clean(name) == "New rider":   # a display name with no letters ("❄️"): use their username
            name = member.name
        return await asyncio.to_thread(rider_card, avatar, name,
                                       stats(level, rank, xp, crew.rank_of(member), tenure), row, since, plate)

    async def rider(self, interaction, member=None):
        member = member or interaction.user
        await interaction.response.defer(ephemeral=True, thinking=True)
        png = await self.card(member)
        v = None
        if member.id == interaction.user.id:
            v = discord.ui.View()
            v.add_item(discord.ui.Button(label="Share", emoji="📣", custom_id=f"rp:share:{member.id}"))
        kw = {"view": v} if v else {}   # no Share button on someone else's card (None isn't allowed)
        await interaction.followup.send(file=discord.File(io.BytesIO(png), "rider.png"), ephemeral=True, **kw)

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "") if interaction.type == discord.InteractionType.component else ""
        if not cid.startswith("rp:share:"):
            return False
        if str(interaction.user.id) != cid.split(":")[2]:
            await interaction.response.send_message("That's someone else's profile.", ephemeral=True)
            return True
        await interaction.response.defer()
        png = await self.card(interaction.user)
        await interaction.channel.send(f"{lvmod.plain(interaction.user.display_name)}'s rider profile:",
                                       file=discord.File(io.BytesIO(png), "rider.png"),
                                       allowed_mentions=discord.AllowedMentions.none())
        return True
