"""Crew ranks (2026-12-09, Shane): tryouts are done live in Main VC, no sign-up system.

Ladder: 🆕 New Rider (auto on verify for people new since tryouts opened = not tried out yet)
        → 🌱 Prospect → Certi Rider → ⭐ Elite Rider, all from one staff menu: Apps › Crew rank (Discord allows only 5
        member-menu commands, so "Passed tryout" is the Prospect option there).
Time in the crew: one 📅 role at a time (1 Month / 3 Months / 6 Months / 1 Year), checked daily. The clock starts
when someone passes (st["since"]); for riders from before this, their Discord join date, unless staff set it with
/crew-since. In-game crew size: st["count"] (set with /crew, +1 per pass, -1 when staff take someone out of the
crew); warnings at 45/50 and 50/50 ping staff and the Founder in #staff-announcements.
CREW in .env: off / on. State: crew.json (gitignored).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import re
import logging
import os
import time
from pathlib import Path

import discord

from trap import is_staff as _is_staff

log = logging.getLogger("inspect-bot.crew")
FILE = Path(__file__).resolve().parent / "crew.json"
NEW, PROSPECT, CERTI, ELITE = "🆕 New Rider", "🌱 Prospect", "Certi Rider", "⭐ Elite Rider"
RANKS = (PROSPECT, CERTI, ELITE)                    # low → high; holding any of these = in the crew
TENURE = ((365, "📅 1 Year"), (182, "📅 6 Months"), (91, "📅 3 Months"), (30, "📅 1 Month"))
CREW_MAX, CREW_WARN = 50, 45
STAFF_CHANNEL = "staff-announcements"   # was staff-talk; renamed 2026-12-10 (staff chat is in #otr)
PING = ("Co-Owner", "Higher Ups", "🔑 Temp Staff")
OWNER = ("Founder 👑",)
DAY = 86400


def enabled() -> bool:
    return os.getenv("CREW", "off").strip().lower() == "on"


def is_staff(member) -> bool:
    """Who runs tryouts and ranks: Co-Owner and up, Temp Staff (trap.is_staff) and Higher Ups."""
    return _is_staff(member) or any(r.name == "Higher Ups" for r in getattr(member, "roles", []))


def base(name: str) -> str:
    """A role name without its leading emoji: "💯 Certi Rider" -> "Certi Rider". Crew roles are matched on this, so
    changing a role's emoji doesn't break them (Certi Rider got a 💯 on 2026-12-09 and the bot lost all 18 Certis)."""
    return re.sub(r"^[^\w]+", "", name).strip()


def find_role(g, name: str):
    b = base(name)
    return next((r for r in g.roles if base(r.name) == b), None)


def rank_of(member) -> str | None:
    names = {base(r.name) for r in member.roles}
    return next((r for r in reversed(RANKS) if base(r) in names), None)


def tenure_role(days: float) -> str | None:
    return next((name for d, name in TENURE if days >= d), None)


def just_crossed(days: float, want: str | None, within: float = 3) -> bool:
    """Reached this 📅 step in the last few days (not someone who's had it for ages and just got the role back)."""
    d = next((d for d, name in TENURE if name == want), None)
    return d is not None and 0 <= days - d <= within


def find(g, name):
    return next((c for c in g.text_channels if c.name.split("・")[-1] == name), None)


class Crew:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}
        for k, v in (("since", {}), ("known", []), ("opened_at", None), ("count", None), ("warned", 0)):
            self.st.setdefault(k, v)

    def save(self):
        FILE.write_text(json.dumps(self.st))

    # --- new members ---------------------------------------------------------------------------------
    async def on_verified(self, member):
        """Just verified and new since tryouts opened: 🆕 New Rider (not tried out yet)."""
        opened = self.st.get("opened_at")
        if not enabled() or not opened or not member.joined_at or member.joined_at.timestamp() < opened:
            return
        if str(member.id) in self.st["known"] or rank_of(member):
            return   # was here before tryouts, or already in the crew (re-verified)
        role = find_role(member.guild, NEW)
        if role and role not in member.roles:
            try:
                await member.add_roles(role, reason="New member: not tried out yet")
            except discord.HTTPException as e:
                log.warning("crew: couldn't give %s to %s: %s", NEW, member, e)

    # --- staff: pass / rank ----------------------------------------------------------------------------
    async def set_rank(self, g, member, rank: str | None, by) -> str:
        """Give one crew rank (None = out of the crew). Returns what changed, for the staff reply."""
        old = rank_of(member)
        if old == rank:
            return f"{member.mention} is already **{rank or 'not in the crew'}**."
        roles = {n: find_role(g, n) for n in RANKS + (NEW,) + tuple(n for _, n in TENURE)}
        why = f"Crew rank set by {by}"
        add = [roles[rank]] if rank and roles.get(rank) else []
        drop = [r for n, r in roles.items() if r and r in member.roles and n != rank and (n in RANKS or n == NEW)]
        if rank is None:   # out of the crew: the time-in-crew role goes too
            drop += [r for n, r in roles.items() if r and r in member.roles and n.startswith("📅")]
        if drop:
            await member.remove_roles(*drop, reason=why)
        if add:
            await member.add_roles(*add, reason=why)
        if old is None and rank:            # joined the crew
            self.st["since"][str(member.id)] = time.time()
            hq = getattr(getattr(self, "bot", None), "hq", None)
            if hq:   # DPGS HQ notifications (Crew)
                import levels
                asyncio.create_task(hq.notify("crew", "🎉 New rider in the crew", f"{levels.levels_name(member)} passed their tryout. Say welcome!",
                                              f"/u/{member.id}"))
            if self.st["count"] is not None:
                self.st["count"] += 1
        elif old and rank is None:          # left the crew
            self.st["since"].pop(str(member.id), None)
            if self.st["count"]:
                self.st["count"] -= 1
        self.save()
        if rank and RANKS.index(rank) > (RANKS.index(old) if old in RANKS else -1):   # joined or promoted
            import feed
            feed.add("rank", member.id, rank=rank, joined=old is None)
        if rank:
            await self.tenure(g, member)
        msg = {PROSPECT: "🎉 **You passed your DPGS tryout!** Welcome to the crew 🏍️ You're a **🌱 Prospect** for now: "
                         "ride with the crew and staff will promote you to **Certi Rider** when you've proved yourself.",
               CERTI: "🏍️ **You've been promoted to Certi Rider** in DPGS. Earned it. 💯",
               ELITE: "⭐ **You've been made an Elite Rider** in DPGS: one of the crew's best. Respect. 💯"}.get(rank)
        if msg and (old is None or RANKS.index(rank) > RANKS.index(old)):
            try:
                await member.send(msg)
            except discord.HTTPException:
                pass
        await self.crew_check(g)
        return (f"{member.mention}: **{old or 'not in the crew'}** → **{rank or 'not in the crew'}**."
                + (f"\n-# In-game crew now **{self.st['count']}/{CREW_MAX}**." if self.st["count"] is not None and
                   (old is None) != (rank is None) else ""))

    async def open_rank(self, interaction, member):
        """Apps › Crew rank: a private picker."""
        if not self.allowed(interaction):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        now = rank_of(member)
        v = discord.ui.View(timeout=300)
        opts = [discord.SelectOption(label="Passed tryout → 🌱 Prospect" if n == PROSPECT and now is None else n,
                                     value=n, default=n == now) for n in RANKS]
        opts.append(discord.SelectOption(label="Not in the crew", value="none", emoji="🚫", default=now is None))
        v.add_item(discord.ui.Select(custom_id=f"cr:set:{member.id}", placeholder="Pick their crew rank", options=opts))
        await interaction.response.send_message(f"Crew rank for {member.mention} (now **{now or 'not in the crew'}**):",
                                                view=v, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    def allowed(self, interaction) -> bool:
        return enabled() and is_staff(interaction.user)

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("cr:set:"):
            return False
        if not self.allowed(interaction):
            await interaction.response.send_message("Only staff can do that.", ephemeral=True)
            return True
        g = interaction.guild
        member = g.get_member(int(cid.split(":")[2])) if g else None
        if not member:
            await interaction.response.edit_message(content="They're not in the server any more.", view=None)
            return True
        value = ((interaction.data or {}).get("values") or ["none"])[0]
        await interaction.response.defer()
        try:
            text = await self.set_rank(g, member, None if value == "none" else value, interaction.user)
        except discord.HTTPException as e:
            text = f"Couldn't change their roles: {e}"
        await interaction.edit_original_response(content=text, view=None, allowed_mentions=discord.AllowedMentions.none())
        return True

    # --- crew size ---------------------------------------------------------------------------------------
    async def set_count(self, interaction, number: int):
        if not self.allowed(interaction):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        self.st["count"] = number
        self.save()
        await interaction.response.send_message(f"🏍️ In-game crew set to **{number}/{CREW_MAX}**. It goes up by itself "
                                                "when someone passes a tryout.", ephemeral=True)
        await self.crew_check(interaction.guild)

    async def set_since(self, interaction, member, date: str):
        """/crew-since: when someone joined the crew (for their 📅 role)."""
        if not self.allowed(interaction):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        try:
            d = dt.datetime.strptime(date.strip(), "%d/%m/%Y").replace(tzinfo=dt.timezone.utc)
        except ValueError:
            return await interaction.response.send_message("Use day/month/year, e.g. `14/03/2026`.", ephemeral=True)
        if d.timestamp() > time.time():
            return await interaction.response.send_message("That date's in the future.", ephemeral=True)
        self.st["since"][str(member.id)] = d.timestamp()
        self.save()
        await interaction.response.defer(ephemeral=True)
        role = await self.tenure(interaction.guild, member)
        await interaction.followup.send(f"📅 {member.mention} joined the crew on **{d:%-d %b %Y}**"
                                        + (f": they're **{role}** now." if role else ": under a month, so no 📅 role yet."),
                                        ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    async def crew_check(self, g):
        n = self.st.get("count")
        if n is None or not g:
            return
        level = CREW_MAX if n >= CREW_MAX else CREW_WARN if n >= CREW_WARN else 0
        if level > self.st["warned"]:
            self.st["warned"] = level
            self.save()
            text = (f"🏍️ **The in-game crew is full: {n}/{CREW_MAX}.** A second crew is needed for anyone who passes "
                    "from now on." if level == CREW_MAX else
                    f"🏍️ Heads-up: the in-game crew is at **{n}/{CREW_MAX}**. A second crew will be needed soon.")
            ch = find(g, STAFF_CHANNEL)
            roles = [r for r in g.roles if r.name in PING + OWNER]
            if ch:
                await ch.send(" ".join(r.mention for r in roles) + "\n" + text,
                              allowed_mentions=discord.AllowedMentions(roles=roles))
        elif level < self.st["warned"]:
            self.st["warned"] = level
            self.save()

    # --- time in the crew ------------------------------------------------------------------------------
    def days_in(self, member, now: float | None = None) -> float:
        now = time.time() if now is None else now
        since = self.st["since"].get(str(member.id))
        if since is None:
            since = member.joined_at.timestamp() if member.joined_at else now
        return (now - since) / DAY

    async def tenure(self, g, member, now: float | None = None) -> str | None:
        """Give the right 📅 role (and only that one) to a crew member; none for non-crew."""
        want = tenure_role(self.days_in(member, now)) if rank_of(member) else None
        have = [r for r in member.roles if base(r.name) in {base(n) for _, n in TENURE}]
        drop = [r for r in have if not want or base(r.name) != base(want)]
        add = find_role(g, want) if want and not any(base(r.name) == base(want) for r in have) else None
        try:
            if drop:
                await member.remove_roles(*drop, reason="Time in the crew")
            if add:
                await member.add_roles(add, reason="Time in the crew")
        except discord.HTTPException as e:
            log.warning("crew: tenure roles for %s: %s", member, e)
            return want
        if add and just_crossed(self.days_in(member, now), want):
            await self.anniversary(member, want)
        return want

    async def anniversary(self, member, want: str):
        """A rider just reached 1 month / 3 months / 6 months / 1 year in the crew (HQ step 6, idea e): the app's activity
        feed, and (HQ_ANNIV=on, Shane's go) a notification to that rider's own devices."""
        import feed
        label = base(want)
        feed.add("anniv", member.id, label=label)
        hq = getattr(self.bot, "hq", None)
        if os.environ.get("HQ_ANNIV") == "on" and hq is not None:
            try:
                await hq.push.send(None, f"🎉 {label} in DPGS", "Happy crew anniversary! Thanks for riding with us 🏍️", "/me",
                                   only={member.id})
            except Exception:
                log.exception("crew: anniversary push for %s", member)

    async def tick(self, g):
        """Daily: everyone's 📅 role."""
        if not enabled() or not g:
            return
        for m in g.members:
            if not m.bot and (rank_of(m) or any(r.name.startswith("📅") for r in m.roles)):
                await self.tenure(g, m)
