"""Tryouts (2026-12-08, Shane): no application form. New riders sign themselves up with one button, staff run
tryout days as Discord events in 🏁・Tryout VC, and passing gives the crew role.

- Only riders who joined after tryouts opened get 🆕 New Rider on verify (on_verified); only they and staff see
  #🏁・tryouts. Its card has "I want to try out" (custom_id "to:join"): it toggles 🏁 Trialist (press again to drop
  out). Staff see each sign-up in #staff-log › 🏁 Tryouts.
- /tryout when:"sat 7pm" (staff) makes the event in Tryout VC and pings 🏁 Trialist; Trialists get a DM 30 min
  before. At the start time the bot starts the event itself: Tryout VC locks (Verified see it, can't join; Trialists
  and staff can) and anyone else in it is moved out. Ended (by staff, or after 4 h): it unlocks, Trialist comes off,
  and a "Who passed?" card lets staff tick riders: they get Certi Rider (CREW), lose 🆕 New Rider, and a DM.
  Everyone else gets a DM and can sign up again.
TRYOUTS in .env: off (default) / shane (only Shane, in his DMs; no roles, events or locks) / on.
State: tryouts.json (gitignored).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import os
import time
from pathlib import Path

import discord

import announce
import cards
import stafflog
import welcome
from trap import is_staff

SHANE = 000000000000000000
FILE = Path(__file__).resolve().parent / "tryouts.json"
CHANNEL, VC, ROLE = "tryouts", "Tryout VC", "🏁 Trialist"
STAFF_CHANNEL = "staff-talk"
CREW = "Certi Rider"   # the crew role: given automatically when staff mark a rider as passed (Shane 2026-12-08)
NEW = "🆕 New Rider"   # given on verify to people who joined after tryouts opened; only they (and staff) see #tryouts
SPOTS = 1   # 1-on-1 tryouts (Shane 2026-12-08, was 5); staff can change one tryout with /tryout spots:
CREW_MAX, CREW_WARN = 50, 45   # the in-game crew holds 50: warn at 45 and 50 so ShowTime can make a second crew
STAFF_ROLES = ("Higher Ups", "🔑 Temp Staff")   # may always join the locked VC (admins can anyway)
STAFF_PING = ("Co-Owner", "Higher Ups", "🔑 Temp Staff")   # pinged for nudges in the staff thread
OWNER_PING = ("Founder 👑",)   # also pinged for crew-size warnings (ShowTime makes the in-game crews)
HERE = Path(__file__).resolve().parent
CONNECT, VIEW, SPEAK = 1 << 20, 1 << 10, 1 << 21
COOLDOWN = 4   # seconds between presses of the sign-up button, per member
log = logging.getLogger("inspect-bot.tryouts")


def mode() -> str:
    return os.environ.get("TRYOUTS", "off")


def live() -> bool:
    """Roles, events and the VC lock happen for real: "on", or "test" (the private test run: only TRYOUT_TESTERS can
    use it, staff notes go to #bot-testing with no pings, nobody gets New Rider, tryouts don't count as opened)."""
    return mode() in ("on", "test")


def testers() -> set[int]:
    return {int(x) for x in os.environ.get("TRYOUT_TESTERS", str(SHANE)).split(",") if x.strip().isdigit()}


def vc_name() -> str:
    return os.environ.get("TRYOUT_VC", "Tryout VC")   # "test" mode uses a hidden test VC


def load() -> dict:
    return json.loads(FILE.read_text()) if FILE.exists() else {"apps": {}, "events": [], "locked": None}


# --- rules (pure, tested) --------------------------------------------------------
def why_not(st: dict, member, need_new: bool = False) -> str | None:
    """Why this member can't sign up for a tryout, or None. need_new (live): only 🆕 New Rider holders may."""
    already = "You're already part of DPGS, so you don't need a tryout. Tryouts are for new riders 🏁"
    if any(r.name == CREW for r in member.roles):
        return "You're already in the crew, so you don't need a tryout 🏁"
    if need_new and not any(r.name == NEW for r in member.roles):
        return already
    opened, joined = st.get("opened_at"), getattr(member, "joined_at", None)
    if opened and joined and joined.timestamp() < opened:
        return already
    if not welcome.verified(member):
        return "Verify first in ✅・verification (link your Roblox with Bloxlink), then press the button again."
    a = st["apps"].get(str(member.id))
    if a and a["status"] == "passed":
        return "You've already passed your tryout 🏁 Welcome to DPGS."
    return None


def may_stay(member, riders=()) -> bool:
    """Who may be in Tryout VC while a tryout is on: the rider(s) booked for THIS tryout, staff, bots.
    Other Trialists (e.g. someone who moved up mid-tryout) can't: access is per rider, not by role."""
    names = {r.name for r in member.roles}
    return member.bot or is_staff(member) or member.id in riders or bool(names & set(STAFF_ROLES))


def locked_overwrite(ow: discord.PermissionOverwrite) -> discord.PermissionOverwrite:
    """Verified during a tryout: still sees the VC, can't join."""
    o = discord.PermissionOverwrite.from_pair(*ow.pair())
    o.view_channel, o.connect = True, False
    return o


def known_members(g) -> set[str]:
    """Everyone who's been in DPGS: current members plus every member in the weekly backups."""
    ids = {str(m.id) for m in g.members}
    for f in (HERE / "backups").glob("*.json"):
        try:
            d = json.loads(f.read_text())
        except (ValueError, OSError):
            continue
        if isinstance(d, dict) and isinstance(d.get("members"), dict):
            ids |= set(d["members"])
    return ids


# --- cards ---------------------------------------------------------------------------
def panel(next_ts: int | None = None, taken: int = 0, cap: int = SPOTS, waiting: int = 0) -> discord.Embed:
    e = cards.house(cards.AMBER, "🏁 TRYOUTS", "Want to ride with DPGS?",
                       cards.steps(["Press **I want to try out** below. You get **🏁 Trialist**.",
                                    "You get pinged here when the next **tryout day** is set, plus a DM 30 minutes before.",
                                    "Join 🏁・Tryout VC on time and ride for staff.",
                                    f"Pass and you're in the crew as **{CREW}** 🎉"])
                       + "\n\nTryouts are **1-on-1** with staff. If someone's got the next one, you go in the **queue** "
                       "and move up by yourself, with a DM when it's your turn.\n-# Changed your mind? Press the button "
                       "again to drop out.",
                       fields=[("📅 Next tryout", f"<t:{next_ts}:F>\n(<t:{next_ts}:R>)" if next_ts else "Not set yet", True),
                               ("🎟️ Next place", ("Taken" if taken >= cap else "Free") if cap == 1 else f"**{taken}/{cap}** taken", True),
                               ("⏳ In the queue", f"**{waiting}**", True)],
                       footer="DPGS · Earn your spot · Updates by itself")
    return e


def staff_board(next_ts: int | None, signed: list[int], cap: int, wait: list[int], crew: int | None = None) -> discord.Embed:
    """One self-updating card in the staff thread instead of a line per sign-up."""
    who = "\n".join(f"{i}. <@{u}>" for i, u in enumerate(signed, 1)) or "Nobody yet"
    line = "\n".join(f"{i}. <@{u}>" for i, u in enumerate(wait[:15], 1)) + (f"\n…and {len(wait) - 15} more" if len(wait) > 15 else "")
    return cards.house(cards.STAFF, "🏁 TRYOUT BOARD",
                       f"Next tryout: <t:{next_ts}:F>" if next_ts else "No tryout set: `/tryout when: sat 7pm`",
                       "-# Updates by itself as riders sign up or drop out.",
                       fields=[(f"🎟️ Places ({len(signed)}/{cap})", who, True),
                               (f"⏳ Queue ({len(wait)})", line or "Empty", True)]
                       + ([("🏍️ In-game crew", f"**{crew}/{CREW_MAX}**\n-# Goes up by itself when someone passes. "
                                                 "Someone left in-game? `/crew number:`", False)] if crew is not None else []),
                       logo=False)


def panel_view() -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Button(label="I want to try out", custom_id="to:join", emoji="🏁",
                                 style=discord.ButtonStyle.success))
    return v


def results_view(key: str, riders: list) -> discord.ui.View:
    """riders: [(id, name)]. Staff pick who passed; "Nobody passed" closes it too."""
    v = discord.ui.View(timeout=None)
    if riders:
        v.add_item(discord.ui.Select(custom_id=f"to:res:{key}", placeholder="Pick everyone who passed",
                                     min_values=1, max_values=min(len(riders), 25),
                                     options=[discord.SelectOption(label=n[:100], value=str(i)) for i, n in riders[:25]]))
    v.add_item(discord.ui.Button(label="Nobody passed", custom_id=f"to:none:{key}", style=discord.ButtonStyle.secondary))
    return v


# --- the feature ---------------------------------------------------------------------
class Tryouts:
    def __init__(self, bot: discord.Client):
        self.bot = bot
        self.st = load()
        self.busy = asyncio.Lock()   # one sign-up/drop-out/move-up at a time, so two presses can't take one place
        self.pressed: dict[int, float] = {}

    def save(self):
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.st, indent=1, ensure_ascii=False))
        tmp.replace(FILE)

    def guild(self) -> discord.Guild | None:
        return self.bot.guild()

    def allowed(self, user) -> bool:
        return (mode() == "on" or (mode() == "shane" and user.id == SHANE)
                or (mode() == "test" and user.id in testers()))

    @staticmethod
    def find(g, name):
        return next((c for c in g.channels if c.name.split("・")[-1].lower() == name.lower()), None)

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "") if interaction.type == discord.InteractionType.component else ""
        if not cid.startswith("to:"):
            return False
        try:
            parts = cid.split(":")
            g = self.guild()
            if not self.allowed(interaction.user) or not g:
                await interaction.response.send_message("Tryouts aren't open yet.", ephemeral=True)
            elif parts[1] == "join":
                await self.toggle(interaction, g)
            elif not is_staff(g.get_member(interaction.user.id)):
                await interaction.response.send_message("Only staff can do that.", ephemeral=True)
            elif parts[1] in ("res", "none"):
                await self.results(interaction, parts[2], (interaction.data or {}).get("values", []) if parts[1] == "res" else [])
        except Exception:
            log.exception("tryouts: %s failed", cid)
            if not interaction.response.is_done():
                await interaction.response.send_message("Something went wrong. Try again in a minute.", ephemeral=True)
        return True

    async def staff_place(self, g):
        """Where the board, nudges and result cards go: Shane's DMs in preview, else #🗣️・staff-talk (Shane: staff
        don't check staff-log), falling back to #staff-log › 🏁 Tryouts if staff-talk is gone."""
        if mode() == "shane":
            return await (await self.bot.fetch_user(SHANE)).create_dm()
        if mode() == "test":
            return self.find(g, "bot-testing") or await (await self.bot.fetch_user(SHANE)).create_dm()
        return self.find(g, STAFF_CHANNEL) or await stafflog.target(self.bot, g, "tryouts")

    def spots(self) -> int:
        return self.st.get("spots") or SPOTS

    def signed(self, g) -> list[int]:
        """Who has a place for the next tryout (kept in the state, so it's right straight after role changes)."""
        return [int(k) for k, a in self.st["apps"].items() if a.get("status") == "signed"]

    async def promote(self, g):
        """Fill free places from the queue, oldest first, with a DM each."""
        moved = []
        async with self.busy:
            wait = self.st.setdefault("waitlist", [])
            while wait and len(self.signed(g)) < self.spots():
                m = g.get_member(wait.pop(0))
                if not m or why_not(self.st, m, live()):
                    continue
                self.st["apps"][str(m.id)] = {"user": m.id, "status": "signed", "at": time.time()}
                moved.append(m)
            self.save()
        for m in moved:
            if live():
                try:
                    await m.add_roles(discord.utils.get(g.roles, name=ROLE), reason="Moved up from the tryout queue")
                except discord.HTTPException as e:
                    log.warning("tryouts: Trialist for %s: %s", m, e)
            ev = self.next_event(g)
            try:
                await m.send("🏁 **It's your turn: you're in for the next DPGS tryout!**" +
                             (f" Here it is: {ev}" if ev else f" You'll be pinged in {cards.ch(g, CHANNEL)} when it's set."))
            except discord.HTTPException:
                pass
        self.save()
        await self.refresh(g)

    async def toggle(self, interaction, g):
        """'I want to try out': a place (🏁 Trialist) or, when full, the queue. Pressed again: off either one.
        Cooldown per member; answered with defer + followup so slow Discord calls never show 'interaction failed';
        decided under self.busy so two people pressing at once can't both get the one place."""
        now = time.time()
        if now - self.pressed.get(interaction.user.id, 0) < COOLDOWN:
            return await interaction.response.send_message("Easy, one press is enough 🙂 Try again in a few seconds.",
                                                           ephemeral=True)
        self.pressed[interaction.user.id] = now
        await interaction.response.defer(ephemeral=True, thinking=True)
        say = lambda text: interaction.followup.send(text, ephemeral=True)
        member = g.get_member(interaction.user.id)
        if not member:
            return await say("Join DPGS first.")
        real = live()
        role = discord.utils.get(g.roles, name=ROLE)
        async with self.busy:
            wait = self.st.setdefault("waitlist", [])
            if member.id in self.signed(g):
                self.st["apps"].pop(str(member.id), None)
                self.save()
                outcome = "dropped"
            elif member.id in wait:
                wait.remove(member.id)
                self.save()
                outcome = "unqueued"
            elif reason := why_not(self.st, member, real):
                return await say(reason)
            elif len(self.signed(g)) >= self.spots():
                wait.append(member.id)
                self.save()
                outcome, pos = "queued", len(wait)
            else:
                self.st["apps"][str(member.id)] = {"user": member.id, "status": "signed", "at": now}
                self.save()
                outcome = "placed"
        try:
            if outcome == "dropped" and real and role and any(r.name == ROLE for r in member.roles):
                await member.remove_roles(role, reason="Dropped out of the next tryout")
            elif outcome == "placed" and real and role:
                await member.add_roles(role, reason="Signed up for a tryout")
        except discord.HTTPException as e:
            log.warning("tryouts: role change for %s: %s", member, e)
        if outcome == "dropped":
            await say("You're off the tryout list. Press the button again any time.")
            return await self.promote(g)   # also refreshes the boards
        if outcome == "unqueued":
            await say("You're out of the queue. Press the button again any time.")
        elif outcome == "queued":
            cap = self.spots()
            await say(f"⏳ Someone's already got the next tryout. You're **#{pos}** in the queue and move up by "
                      "yourself: you'll get a DM when it's your turn." if cap == 1 else
                      f"⏳ The next tryout is full ({cap}/{cap}). You're **#{pos}** in the queue and move up by "
                      "yourself: you'll get a DM when you're in.")
        else:
            ev = self.next_event(g)
            await say("🏁 **You're in for the next tryout!**" + (f" Here it is: {ev}" if ev else
                      f" You'll be pinged in {cards.ch(g, CHANNEL)} when the next tryout day is set.") +
                      " You'll get a DM 30 minutes before." + ("" if real else f"\n-# Preview: live, you'd get {ROLE} now."))
        await self.refresh(g)

    async def drop(self, g, uid: int, why: str) -> str | None:
        """Take someone off the tryout list or the queue (they left, staff removed them, their role was taken off).
        Returns 'place' / 'queue' / None. Fills a freed place from the queue."""
        async with self.busy:
            if uid in self.signed(g):
                self.st["apps"].pop(str(uid), None)
                where = "place"
            elif uid in self.st.get("waitlist", []):
                self.st["waitlist"].remove(uid)
                where = "queue"
            else:
                return None
            self.save()
        log.info("tryouts: %s off the %s (%s)", uid, where, why)
        if where == "place":
            await self.promote(g)
        else:
            await self.refresh(g)
        return where

    async def on_member_remove(self, member):
        if mode() != "off":
            await self.drop(member.guild, member.id, "left the server")

    async def on_member_update(self, before, after):
        """Staff took 🏁 Trialist off someone by hand: treat it as dropping out so the place isn't stuck."""
        if not live():
            return
        had = any(r.name == ROLE for r in before.roles) and not any(r.name == ROLE for r in after.roles)
        if had and after.id in self.signed(after.guild):
            await self.drop(after.guild, after.id, "Trialist removed by hand")

    async def remove(self, interaction, member):
        """/tryout-remove (staff): off the list or queue, and 🆕 New Rider off so they can't sign up again."""
        g = interaction.guild
        if not self.allowed(interaction.user) or not is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        where = await self.drop(g, member.id, f"removed by {interaction.user}")
        note = []
        if live():
            for name in (ROLE, NEW):
                r = discord.utils.get(g.roles, name=name)
                if r and r in member.roles:
                    try:
                        await member.remove_roles(r, reason=f"Removed from tryouts by {interaction.user}")
                        note.append(name)
                    except discord.HTTPException:
                        pass
        text = (f"{member.mention} is off the tryout {'list' if where == 'place' else 'queue'}" if where
                else f"{member.mention} wasn't on the tryout list or queue")
        text += (f", and lost {' and '.join(note)} so they can't sign up again." if note else ".")
        if NEW in note:
            text += f"\n-# To let them try again later, give them **{NEW}** back."
        await interaction.followup.send(text, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    def booked(self, g) -> list:
        """Our tryout events that are still booked or running, soonest first."""
        evs = [g.get_scheduled_event(e) for e in self.st["events"]]
        return sorted([e for e in evs if e and e.status in (discord.EventStatus.scheduled, discord.EventStatus.active)],
                      key=lambda e: e.start_time)

    def next_ts(self, g) -> int | None:
        b = self.booked(g)
        return int(b[0].start_time.timestamp()) if b else None

    async def refresh(self, g):
        """Redraw the #tryouts card and the staff board; nudge staff when places are full and no tryout is set."""
        nts, signed, cap, wait = self.next_ts(g), self.signed(g), self.spots(), self.st.get("waitlist", [])
        if live():
            ch = self.find(g, CHANNEL)
            if ch and self.st.get("panel"):
                try:
                    msg = ch.get_partial_message(self.st["panel"])
                    await msg.edit(embed=panel(nts, len(signed), cap, len(wait)))
                except discord.NotFound:   # someone deleted the card: put it back
                    self.st["panel"] = None
                    await self.ensure_panel(g)
                except discord.HTTPException as e:
                    log.warning("tryouts: panel refresh: %s", e)
        elif self.st.get("preview_panel"):
            try:
                ch = await (await self.bot.fetch_user(SHANE)).create_dm()
                await ch.get_partial_message(self.st["preview_panel"]).edit(embed=panel(nts, len(signed), cap, len(wait)))
            except discord.HTTPException as e:
                log.warning("tryouts: preview panel refresh: %s", e)
        place = await self.staff_place(g)
        board = staff_board(nts, signed, cap, wait, self.crew_count(g))
        edited = False
        if self.st.get("board"):
            try:
                await place.get_partial_message(self.st["board"]).edit(embed=board)
                edited = True
            except discord.HTTPException:
                pass   # deleted: post a fresh one
        if not edited:
            self.st["board"] = (await place.send(embed=board)).id
            self.save()
        if len(signed) >= cap and not nts:
            if not self.st.get("nudged_full"):
                self.st["nudged_full"] = True
                self.save()
                await self.nudge(g, f"🏁 **{len(signed)} rider{'s' * (len(signed) != 1)} ready for a tryout** and none is booked. "
                                    "Run `/tryout when: …` to book one.")
        elif self.st.get("nudged_full"):
            self.st["nudged_full"] = False
            self.save()

    def crew_count(self, g) -> int | None:
        """The in-game crew size: the number staff set with /crew (plus passes since), else Certi Riders on Discord.
        Shane 2026-12-09: the role count (31) misses riders not on Discord or without the role (real crew: 38)."""
        if self.st.get("crew_count") is not None:
            return self.st["crew_count"]
        role = discord.utils.get(g.roles, name=CREW)
        return len(role.members) if role else None

    async def set_crew(self, interaction, number: int):
        """/crew (staff): set the in-game crew size after someone joins or leaves it in-game."""
        if not self.allowed(interaction.user) or not is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can do that.", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self.busy:
            self.st["crew_count"] = number
            self.save()
            g = interaction.guild
            await self.refresh(g)
            await self.crew_check(g)
        await interaction.followup.send(f"🏍️ In-game crew set to **{number}/{CREW_MAX}**. It goes up by itself when "
                                        "someone passes a tryout.", ephemeral=True)

    async def crew_check(self, g):
        """Warn staff and ShowTime as the in-game crew (max 50) fills up. Tryouts keep running."""
        n = self.crew_count(g)
        if n is None:
            return
        warned = self.st.setdefault("crew_warned", 0)
        level = CREW_MAX if n >= CREW_MAX else CREW_WARN if n >= CREW_WARN else 0
        if level > warned:
            self.st["crew_warned"] = level
            self.save()
            text = (f"🏍️ **The in-game crew is full: {n}/{CREW_MAX}.** A second crew is needed for anyone who "
                    "passes from now on. Tryouts keep running." if level == CREW_MAX else
                    f"🏍️ Heads-up: the in-game crew is at **{n}/{CREW_MAX}**. A second crew will be needed soon.")
            await self.nudge(g, text, owner=True)
        elif level < warned:   # people left: warn again next time it fills
            self.st["crew_warned"] = level
            self.save()

    async def nudge(self, g, text: str, owner: bool = False):
        """A message for staff in their thread, pinging the staff roles (live only); owner=True adds ShowTime's role."""
        place = await self.staff_place(g)
        names = STAFF_PING + (OWNER_PING if owner else ())
        roles = [r for r in (discord.utils.get(g.roles, name=n) for n in names) if r] if mode() == "on" else []
        await place.send(" ".join(r.mention for r in roles) + ("\n" if roles else "") + text,
                         allowed_mentions=discord.AllowedMentions(roles=roles))

    def next_event(self, g) -> str | None:
        b = self.booked(g)
        return b[0].url if b else None

    # --- tryout days -------------------------------------------------------------------
    async def schedule(self, interaction: discord.Interaction, when: str, note: str | None, spots: int | None = None):
        g = interaction.guild
        if not self.allowed(interaction.user) or not is_staff(interaction.user):
            return await interaction.response.send_message("Only staff can set a tryout day.", ephemeral=True)
        now = discord.utils.utcnow()
        ts = announce.parse_when(when, now)
        if not ts or ts < now.timestamp() + 60:
            return await interaction.response.send_message(
                f"I can't read **{when}** as a future time. Try `sat 7pm`, `tomorrow 19:30` or `12 dec 7pm` (UK time).",
                ephemeral=True)
        if self.booked(g):
            b = self.booked(g)[0]
            return await interaction.response.send_message(
                f"A tryout is already booked for <t:{int(b.start_time.timestamp())}:F>: {b.url}\nTryouts are one at a time. "
                "**End** or **cancel** that event first, then book the next one.", ephemeral=True)
        if not self.signed(g):
            return await interaction.response.send_message(
                "Nobody's signed up yet, so there's no rider to book a tryout for. The bot pings you here when someone does.",
                ephemeral=True)
        vc, ch = self.find(g, vc_name()), self.find(g, CHANNEL)
        role = discord.utils.get(g.roles, name=ROLE)
        ping = role.mention if role else f"@{ROLE}"
        desc = ((note + "\n\n") if note else "") + "Signed-up riders only. Join Tryout VC when it starts."
        if mode() == "shane":
            return await interaction.response.send_message(
                f"**Preview** (no event made, nobody pinged). Live, this makes a server event **🏁 DPGS Tryouts** in "
                f"Tryout VC for <t:{ts}:F> with {spots or self.spots()} places and posts in #🏁・tryouts:\n\n> {ping} 🏁 **Tryout day <t:{ts}:F>** "
                f"(<t:{ts}:R>)\n> {desc}\n> [event link]", ephemeral=True)
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            ev = await g.create_scheduled_event(
                name="🏁 DPGS Tryouts", start_time=dt.datetime.fromtimestamp(ts, dt.timezone.utc),
                entity_type=discord.EntityType.voice, channel=vc, privacy_level=discord.PrivacyLevel.guild_only,
                description=desc[:900], reason=f"/tryout by {interaction.user}")
        except discord.HTTPException as e:
            return await interaction.followup.send(f"Discord wouldn't make the event: `{e.text or e.status}`. "
                                                   "DPGS HQ needs **Create Events**.", ephemeral=True)
        self.st["events"].append(ev.id)
        self.save()
        await ch.send(f"{ping} 🏁 **Tryout day <t:{ts}:F>** (<t:{ts}:R>)\n{desc}\n{ev.url}",
                      allowed_mentions=discord.AllowedMentions(roles=[role] if role else []))
        none = "" if role and role.members else ("\n-# Nobody's signed up yet. Anyone who signs up before then gets "
                                                  "the event link straight away.")
        if spots:
            self.st["spots"] = spots
            self.save()
            await self.promote(g)
        await self.refresh(g)
        await interaction.followup.send(f"Done: {ev.url} ({len(self.signed(g))}/{self.spots()} places taken)\n"
                                        f"Trialists get a DM 30 minutes before. At <t:{ts}:t> it starts "
                                        "by itself and Tryout VC locks to the booked rider and staff. When you're finished, "
                                        "**End** the event: the VC opens again and you get a card to pick who passed."
                                        + none, ephemeral=True)

    async def on_event(self, ev):
        """Our tryout event started: lock the VC. Ended, cancelled or deleted: unlock and clear Trialists."""
        if ev.id not in self.st["events"] or not live():
            return
        if ev.status == discord.EventStatus.active:
            await self.lock(ev.guild)
        elif ev.status in (discord.EventStatus.completed, discord.EventStatus.cancelled):
            await self.unlock(ev.guild, ev.status != discord.EventStatus.cancelled)
            self.st["events"].remove(ev.id)
            self.save()

    async def on_event_deleted(self, ev):
        if ev.id in self.st["events"] and live():
            await self.unlock(ev.guild, False)
            self.st["events"].remove(ev.id)
            self.save()

    async def lock(self, g):
        vc, verified = self.find(g, vc_name()), discord.utils.get(g.roles, name="Verified")
        if not vc or not verified or self.st.get("locked"):
            return
        before = vc.overwrites_for(verified)
        riders = self.signed(g)   # exactly who this tryout is for
        self.st["locked"] = {"vc": vc.id, "verified": [before.pair()[0].value, before.pair()[1].value], "at": time.time(),
                             "riders": riders}
        self.st["attended"] = [m.id for m in vc.members if m.id in riders]
        self.save()
        ows = {verified: locked_overwrite(before)}
        trialist = discord.utils.get(g.roles, name=ROLE)
        if trialist and not vc.overwrites_for(trialist).is_empty():
            ows[trialist] = None   # the role grants nothing here: only the booked rider(s) get in
        for uid in riders:
            m = g.get_member(uid)
            if m:
                ows[m] = discord.PermissionOverwrite(view_channel=True, connect=True, speak=True, stream=True)
        for name in STAFF_ROLES:
            r = discord.utils.get(g.roles, name=name)
            if r:
                o = vc.overwrites_for(r)
                o.view_channel = o.connect = o.speak = True
                ows[r] = o
        for target, o in ows.items():
            await vc.set_permissions(target, overwrite=o, reason="Tryout started: Trialists and staff only")
        log.info("tryouts: Tryout VC locked")
        out, stuck = [], []
        for m in list(vc.members):
            if may_stay(m, riders):
                continue
            try:
                await m.move_to(None, reason="Tryout started: Trialists and staff only")
                out.append(m.mention)
            except discord.HTTPException:
                stuck.append(m.mention)
        who = ", ".join(f"<@{u}>" for u in riders) or "nobody booked"
        note = f"🔒 Tryout started: Tryout VC is locked to {who} and staff."
        if out:
            note += f" Moved out: {', '.join(out)}."
        if stuck:
            note += (f"\n⚠️ Couldn't move out {', '.join(stuck)}: DPGS HQ needs **Move Members** on Tryout VC.")
        place = await self.staff_place(g)
        await place.send(note, allowed_mentions=discord.AllowedMentions.none())

    async def unlock(self, g, clear: bool):
        lk = self.st.get("locked")
        vc, verified = self.find(g, vc_name()), discord.utils.get(g.roles, name="Verified")
        if lk and vc and verified:
            allow, deny = lk["verified"]
            await vc.set_permissions(verified, overwrite=discord.PermissionOverwrite.from_pair(
                discord.Permissions(allow), discord.Permissions(deny)), reason="Tryout over: Tryout VC open again")
            for uid in lk.get("riders", []):   # the booked rider's own access ends with their tryout
                m = g.get_member(uid)
                if m:
                    try:
                        await vc.set_permissions(m, overwrite=None, reason="Tryout over")
                    except discord.HTTPException:
                        pass
            log.info("tryouts: Tryout VC unlocked")
        self.st["locked"] = None
        role = discord.utils.get(g.roles, name=ROLE)
        place = await self.staff_place(g)
        if not clear:
            self.save()
            await place.send("🏁 Tryout cancelled: Tryout VC is open again. Trialists keep their places for the next one.")
            return await self.refresh(g)
        came = set(self.st.pop("attended", []))
        riders, missed = [], []
        booked = self.signed(g)
        for uid in booked:   # update the state first, so the role removal below isn't mistaken for a drop-out
            if uid in came:
                self.st["apps"][str(uid)]["status"] = "cleared"
            else:
                self.st["apps"].pop(str(uid), None)
        self.save()
        for uid in booked:
            m = g.get_member(uid)
            if m and role and role in m.roles:
                try:
                    await m.remove_roles(role, reason="Tryout over")
                except discord.HTTPException:
                    pass
            if uid in came:
                riders.append((uid, m.display_name if m else str(uid)))
            elif m:
                missed.append(m)
        wait = self.st.setdefault("waitlist", [])
        for m in missed:   # no-shows go to the back of the queue
            if m.id not in wait:
                wait.append(m.id)
            try:
                await m.send(f"🏁 You missed the DPGS tryout, so you're now **#{len(wait)}** at the back of the queue. "
                             f"You'll get a DM when it's your turn again. Don't want it? Press the button in "
                             f"{cards.ch(g, CHANNEL)} to come off it.")
            except discord.HTTPException:
                pass
        key = str(int(time.time()))
        self.st.setdefault("results", {})[key] = {"ids": [i for i, _ in riders], "at": time.time()}
        self.st["spots"] = None   # back to the default for the next tryout
        self.save()
        await self.promote(g)   # the waiting list fills the next tryout's places (and refreshes the boards)
        no_show = (f"\n-# Didn't turn up (moved to the back of the queue): {', '.join(m.mention for m in missed)}"
                   if missed else "")
        text = (f"Tryout VC is open again. **Pick everyone who passed** below: they get **{CREW}**, a DM welcoming them "
                f"to the crew, and lose {NEW}. Everyone else gets a DM saying they can sign up again." if riders else
                "Tryout VC is open again. Nobody with a place turned up, so there's nothing to mark.") + no_show
        await place.send(embed=cards.house(cards.AMBER, "🏁 TRYOUT OVER", "Who passed?", text, logo=False),
                         view=results_view(key, riders) if riders else None)

    def on_voice(self, member, after):
        """While a tryout is on, note every signed-up rider who joins Tryout VC (attendance)."""
        lk = self.st.get("locked")
        if not lk or not after.channel or after.channel.id != lk.get("vc") or member.id not in self.signed(member.guild):
            return
        came = self.st.setdefault("attended", [])
        if member.id not in came:
            came.append(member.id)
            self.save()

    async def results(self, interaction, key: str, passed_ids: list):
        g = self.guild()
        rec = self.st.get("results", {}).pop(key, None)
        ids = rec["ids"] if isinstance(rec, dict) else rec
        if ids is None:
            return await interaction.response.send_message("Results for that tryout are already saved.", ephemeral=True)
        await interaction.response.defer()
        new, crew = discord.utils.get(g.roles, name=NEW), discord.utils.get(g.roles, name=CREW)
        passed = {int(x) for x in passed_ids}
        for uid in ids:
            m, a = g.get_member(uid), self.st["apps"].get(str(uid))
            ok = uid in passed
            if a:
                a["status"] = "passed" if ok else "cleared"
            if ok and self.st.get("crew_count") is not None:
                self.st["crew_count"] += 1   # they join the in-game crew
            if not m:
                continue
            if ok:
                why = f"Passed tryout (marked by {interaction.user})"
                try:
                    if crew and crew not in m.roles:
                        await m.add_roles(crew, reason=why)
                    if new and new in m.roles:
                        await m.remove_roles(new, reason=why)
                except discord.HTTPException as e:
                    log.warning("tryouts: roles for %s: %s", m, e)
            try:
                await m.send(f"🎉 **You passed your DPGS tryout!** Welcome to the crew 🏍️ You're now a **{CREW}**." if ok else
                             "Thanks for trying out for DPGS. Not this time, but you can sign up again in "
                             "🏁・tryouts for the next one whenever you're ready.")
            except discord.HTTPException:
                pass
        self.save()
        await self.refresh(g)
        await self.crew_check(g)
        yes = ", ".join(f"<@{i}>" for i in ids if i in passed) or "nobody"
        no = ", ".join(f"<@{i}>" for i in ids if i not in passed) or "nobody"
        await interaction.edit_original_response(
            embed=cards.house(cards.GREEN, "🏁 TRYOUT RESULTS", "Saved",
                              f"✅ **Passed:** {yes}\n❌ **Didn't pass:** {no} (can sign up again)\n"
                              f"-# Marked by {interaction.user.mention}. Everyone got a DM.", logo=False), view=None)

    async def tick(self, g):
        """Every minute: DM Trialists 30 min before, start the event on time (locks the VC), end it after 4 hours."""
        if not live():
            return
        now = time.time()
        await self.reconcile(g)
        await self.remind_results(g, now)
        reminded = self.st.setdefault("reminded", [])
        for eid in list(self.st["events"]):
            ev = g.get_scheduled_event(eid)
            if not ev:
                continue
            start = ev.start_time.timestamp()
            if ev.status == discord.EventStatus.scheduled:
                if start - now <= 1800 and eid not in reminded:
                    reminded.append(eid)
                    self.save()
                    await self.nudge(g, f"🏁 Tryout starts <t:{int(start)}:R> with **{len(self.signed(g))}/{self.spots()}** "
                                        "riders. It starts and locks Tryout VC by itself; **End** the event when you're done.")
                    for m in filter(None, map(g.get_member, self.signed(g))):
                        try:
                            await m.send(f"🏁 **Your DPGS tryout starts <t:{int(start)}:R>.** Join "
                                         f"{cards.ch(g, vc_name())} then. Good luck 🤞")
                        except discord.HTTPException:
                            pass
                if start <= now < start + 3600:   # give up after an hour; staff can still press Start
                    try:
                        await ev.start(reason="Tryout time")   # on_event then locks the VC
                    except discord.HTTPException as e:
                        log.warning("tryouts: couldn't start the event: %s", e)
            elif ev.status == discord.EventStatus.active:
                lk = self.st.get("locked") or {}
                if lk.get("at") and now - lk["at"] > 4 * 3600:
                    try:
                        await ev.end(reason="Tryout ran 4 hours")
                    except discord.HTTPException as e:
                        log.warning("tryouts: couldn't end the event: %s", e)

    async def reconcile(self, g):
        """Repairs after the bot was offline: forget events that are gone, and never leave Tryout VC locked when no
        tryout is running (e.g. the event ended while the bot was restarting)."""
        live = [e for e in self.st["events"] if g.get_scheduled_event(e)]
        if live != self.st["events"]:
            self.st["events"] = live
            self.save()
        running = any(e.status == discord.EventStatus.active for e in self.booked(g))
        if self.st.get("locked") and not running:
            log.warning("tryouts: Tryout VC was locked with no tryout running, unlocking")
            await self.unlock(g, True)

    async def remind_results(self, g, now: float):
        for key, rec in self.st.get("results", {}).items():
            if isinstance(rec, dict) and not rec.get("nudged") and now - rec["at"] > 86400:
                rec["nudged"] = True
                self.save()
                await self.nudge(g, f"🏁 Nobody has ticked **who passed** for the tryout on <t:{int(rec['at'])}:D> yet. "
                                    "Scroll up to its **Who passed?** card: riders are waiting to hear.")

    async def on_verified(self, member):
        """Just verified: if they joined after tryouts opened, give 🆕 New Rider so they can see #tryouts."""
        opened = self.st.get("opened_at")
        if mode() != "on" or not opened or not member.joined_at or member.joined_at.timestamp() < opened:
            return
        if str(member.id) in self.st.get("known", []):
            return   # was in DPGS before tryouts opened, left and came back: not a new rider
        if any(r.name == CREW for r in member.roles) or self.st["apps"].get(str(member.id), {}).get("status") == "passed":
            return   # already in the crew (e.g. re-verified after passing)
        role = discord.utils.get(member.guild.roles, name=NEW)
        if role and role not in member.roles:
            try:
                await member.add_roles(role, reason="New member since tryouts opened")
            except discord.HTTPException as e:
                log.warning("tryouts: couldn't give %s to %s: %s", NEW, member, e)

    # --- panels --------------------------------------------------------------------------
    async def send_preview(self):
        if mode() != "shane" or self.st.get("preview_sent"):
            return
        try:
            dm = await (await self.bot.fetch_user(SHANE)).create_dm()
            msg = await dm.send("**Tryouts preview v3** (only you can use it; nothing in the server has changed). "
                          "Press the button to sign up (and again to drop out); the staff note lands here. "
                          "`/tryout` shows a preview too.", embed=panel(), view=panel_view())
            self.st["preview_panel"] = msg.id
            self.st["preview_sent"] = True
            self.save()
        except discord.HTTPException as e:
            log.warning("tryouts: couldn't DM the preview: %s", e)

    async def ensure_panel(self, g):
        ch = self.find(g, CHANNEL)
        if not live() or not ch:
            return
        if mode() == "on" and not self.st.get("opened_at"):   # tryouts open for real now (not on the private test)
            self.st["opened_at"] = time.time()
            self.st["known"] = sorted(known_members(g))
            self.save()
        if self.st.get("panel"):
            try:
                await ch.fetch_message(self.st["panel"])
            except discord.NotFound:
                self.st["panel"] = None
        if not self.st.get("panel"):
            msg = await ch.send(embed=panel(self.next_ts(g), len(self.signed(g)), self.spots(), len(self.st.get("waitlist", []))),
                                view=panel_view())
            self.st["panel"] = msg.id
            self.save()
        if mode() == "on" and not self.st.get("board"):   # going live: the staff board appears in staff-talk at once
            await self.refresh(g)
