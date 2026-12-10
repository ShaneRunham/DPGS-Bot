"""🌙 Night watch (2026-12-10, Shane): the bot moderates while no staff are around, and tells Shane in his DMs.

"Staff around" = a staff member (crew.is_staff: Co-Owner and up, Higher Ups, Temp Staff) is in a voice channel or has
posted / joined voice in the last QUIET_MIN minutes. When nobody is, the watch is on:
  • Spam bot: the same link (or @everyone/@here) posted in DUP_CH+ channels within DUP_S s → softban like #trap
    (ban with the last hour of messages wiped, unban straight away) → DM.
  • Flood: FLOOD_N+ messages within FLOOD_S s → those messages deleted, FLOOD_TIMEOUT timeout → DM.
  • New account link: an account under NEW_DAYS days old posts a link → message deleted, 1 h timeout → DM with buttons.
  • /report (any verified member): every report is DMed to Shane with Ban / Kick / Time out / Let off buttons. While the
    watch is on, REPORTS_N different members reporting the same person within REPORTS_MIN min → 1 h timeout.
  • Raid: RAID_N+ joins within RAID_S s → DM straight away; while the watch is on, chat channels get RAID_SLOW s slowmode
    for RAID_MIN min (old values restored afterwards, also after a restart).
Always (staff around or not): anyone who isn't the bot deleting channels or roles, or banning/kicking, NUKE_N+ times in
NUKE_MIN min → DM straight away (the bot can't stop an Administrator, so it only warns).
09:00 UK: one DM with everything the watch did since the last one (nothing if nothing happened).
Kicks and bans of real members are never automatic: Shane's buttons do those (Shane 2026-12-10: clear-cut cases on
their own, everything else asks him). Staff and bots are never acted on.
NIGHT_WATCH in .env: off (default) / shane (dry run: watches for real, DMs what it WOULD do, does nothing) / on.
State: nightwatch.json (gitignored): the log for the morning DM and raid slowmode to restore.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from zoneinfo import ZoneInfo

import discord

import crew

log = logging.getLogger("inspect-bot.nightwatch")
FILE = Path(__file__).resolve().parent / "nightwatch.json"
SHANE = 000000000000000000
UK = ZoneInfo("Europe/London")
QUIET_MIN = 30
DUP_CH, DUP_S = 3, 60
FLOOD_N, FLOOD_S, FLOOD_TIMEOUT = 6, 5, dt.timedelta(minutes=10)
NEW_DAYS, NEW_TIMEOUT = 7, dt.timedelta(hours=1)
REPORTS_N, REPORTS_MIN, REPORT_TIMEOUT = 3, 10, dt.timedelta(hours=1)
RAID_N, RAID_S, RAID_SLOW, RAID_MIN = 5, 60, 10, 15
NUKE_N, NUKE_MIN = 3, 5
WIPE_SECONDS = 3600
LINK = re.compile(r"https?://|discord\.gg/|discord(?:app)?\.com/invite", re.I)
NUKE_ACTIONS = {discord.AuditLogAction.channel_delete: "deleted channels", discord.AuditLogAction.role_delete:
                "deleted roles", discord.AuditLogAction.ban: "banned people", discord.AuditLogAction.kick: "kicked people"}


def mode() -> str:
    return os.getenv("NIGHT_WATCH", "off").strip().lower()


def who(m) -> str:
    return f"{discord.utils.escape_markdown(m.display_name)} (<@{m.id}>)"


def buttons(uid: int) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    for action, label, style in (("ban", "Ban", discord.ButtonStyle.danger), ("kick", "Kick", discord.ButtonStyle.secondary),
                                 ("mute", "Time out 1 day", discord.ButtonStyle.secondary),
                                 ("off", "Let off", discord.ButtonStyle.success)):
        v.add_item(discord.ui.Button(label=label, style=style, custom_id=f"nw:{action}:{uid}"))
    return v


class NightWatch:
    def __init__(self, bot):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}
        self.st.setdefault("log", [])
        self.st.setdefault("slow", {})        # channel id -> slowmode before the raid
        self.st.setdefault("slow_until", 0)
        self.st.setdefault("inbox", [])      # DPGS HQ Staff › Night watch: [{"t", "text", "uid", "done"}], newest last
        self.msgs = defaultdict(deque)        # member id -> (time, channel id, message, key)
        self.joins = deque()
        self.reports = defaultdict(dict)      # target id -> {reporter id: time}
        self.nukes = defaultdict(deque)       # actor id -> times
        self.cool = {}                        # (kind, id) -> time: one action/alert per person per few minutes

    def save(self):
        FILE.write_text(json.dumps(self.st))

    # --- when -------------------------------------------------------------------------------------------
    def staff_around(self, g, now: float | None = None) -> bool:
        now = time.time() if now is None else now
        seen = getattr(self.bot, "seen", {})
        for m in g.members:
            if m.bot or not crew.is_staff(m):
                continue
            if getattr(m, "voice", None) and m.voice.channel:
                return True
            last = seen.get(m.id)
            if last and now - last.timestamp() < QUIET_MIN * 60:
                return True
        return False

    def watching(self, g) -> bool:
        return mode() in ("on", "shane") and g is not None and not self.staff_around(g)

    def cooling(self, kind: str, key: int, seconds: int, now: float) -> bool:
        if now - self.cool.get((kind, key), 0) < seconds:
            return True
        self.cool[(kind, key)] = now
        return False

    # --- telling Shane ----------------------------------------------------------------------------------
    async def dm(self, text: str, view=None, keep=True):
        dry = mode() == "shane"
        if dry:
            text = "🧪 **Dry run, nothing was done.** " + text.replace("**Did:**", "**Would have:**")
        if keep:
            self.st["log"].append([time.time(), text.split("\n")[0][:300]])
            uid = next((int(c.custom_id.split(":")[2]) for c in (view.children if view else [])
                        if getattr(c, "custom_id", "") and c.custom_id.startswith("nw:")), None)
            self.st["inbox"] = (self.st.get("inbox", []) + [{"t": time.time(), "text": text[:1500], "uid": uid, "done": None}])[-100:]
            self.save()
        try:
            user = self.bot.get_user(SHANE) or await self.bot.fetch_user(SHANE)
            await user.send(text[:2000], view=view, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as e:
            log.warning("night watch: couldn't DM Shane: %s", e)

    async def run(self, coro_fn):
        """Do it for real only when NIGHT_WATCH=on."""
        if mode() != "on":
            return True
        try:
            await coro_fn()
            return True
        except discord.HTTPException as e:
            log.warning("night watch: action failed: %s", e)
            return False

    # --- messages ---------------------------------------------------------------------------------------
    async def on_message(self, message: discord.Message, now: float | None = None):
        m, g = message.author, message.guild
        if (g is None or m.bot or message.webhook_id or not isinstance(m, discord.Member) or crew.is_staff(m)
                or not self.watching(g)):
            return
        now = time.time() if now is None else now
        text = message.content or ""
        q = self.msgs[m.id]
        q.append((now, message.channel.id, message, text.strip().lower()))
        while q and now - q[0][0] > DUP_S:
            q.popleft()
        where = f"in {message.channel.mention}"

        # spam bot: the same link / mass ping in several channels
        if text.strip() and (LINK.search(text) or "@everyone" in text or "@here" in text):
            chans = {c for t, c, _, k in q if k == text.strip().lower()}
            if len(chans) >= DUP_CH and not self.cooling("act", m.id, 120, now):
                ok = await self.run(lambda: self.softban(g, m))
                return await self.dm(f"🤖 **Spam bot removed:** {who(m)} posted the same thing in {len(chans)} channels "
                                     f"within a minute.\n**Did:** softban (kicked, last hour of messages wiped, free to "
                                     f"rejoin).{'' if ok else ' ⚠️ It failed: check my permissions.'}\n> {snip(text)}")

        # flood
        burst = [x for x in q if now - x[0] <= FLOOD_S]
        if len(burst) >= FLOOD_N and not self.cooling("act", m.id, 120, now):
            async def stop():
                await m.timeout(FLOOD_TIMEOUT, reason="Night watch: message flood")
                for _, _, msg, _ in burst:
                    try:
                        await msg.delete()
                    except discord.HTTPException:
                        pass
            ok = await self.run(stop)
            return await self.dm(f"🌊 **Flood stopped:** {who(m)} sent {len(burst)} messages in {FLOOD_S} seconds "
                                 f"{where}.\n**Did:** deleted them, 10 min timeout.{'' if ok else ' ⚠️ It failed.'}",
                                 view=buttons(m.id))

        # brand-new account posting a link
        age = (now - m.created_at.timestamp()) / 86400
        if LINK.search(text) and age < NEW_DAYS and not self.cooling("act", m.id, 120, now):
            async def stop():
                await message.delete()
                await m.timeout(NEW_TIMEOUT, reason="Night watch: link from a brand-new account")
            ok = await self.run(stop)
            await self.dm(f"🔗 **Link from a new account:** {who(m)} (account {age:.0f} days old) {where}.\n"
                          f"**Did:** deleted it, 1 h timeout.{'' if ok else ' ⚠️ It failed.'}\n> {snip(text)}",
                          view=buttons(m.id))

    async def softban(self, g, m):
        try:
            await m.send(f"🛑 You were removed from **{g.name}** for spam and your recent messages were deleted. "
                         "If your account was hacked, change your password and turn on 2FA. You can rejoin afterwards.")
        except discord.HTTPException:
            pass
        await g.ban(m, delete_message_seconds=WIPE_SECONDS, reason="Night watch: same link in several channels")
        await g.unban(m, reason="Night watch softban: messages wiped, free to rejoin")

    # --- reports ----------------------------------------------------------------------------------------
    async def report(self, interaction: discord.Interaction, target: discord.Member, reason: str,
                     now: float | None = None):
        now = time.time() if now is None else now
        me = interaction.user
        if not any(r.name == "Verified" for r in getattr(me, "roles", [])):
            return await interaction.response.send_message("Verify first, then you can report.", ephemeral=True)
        if target.id == me.id or target.bot:
            return await interaction.response.send_message("You can't report that one.", ephemeral=True)
        done = self.reports[target.id]
        if now - done.get(me.id, 0) < REPORTS_MIN * 60:
            return await interaction.response.send_message("You've already reported them. Thanks, it's been passed on.",
                                                           ephemeral=True)
        done[me.id] = now
        for uid in [u for u, t in done.items() if now - t > REPORTS_MIN * 60]:
            del done[uid]
        await interaction.response.send_message("🚨 Thanks, your report went to staff. Only you can see this.",
                                                ephemeral=True)
        g = interaction.guild
        where = interaction.channel.mention if interaction.channel else "?"
        text = (f"🚨 **Report:** {who(me)} reported {who(target)} in {where}.\n> {snip(reason)}\n"
                f"-# {len(done)} report{'s' if len(done) != 1 else ''} on them in the last {REPORTS_MIN} min.")
        if (len(done) >= REPORTS_N and not crew.is_staff(target) and self.watching(g)
                and not self.cooling("act", target.id, REPORTS_MIN * 60, now)):
            ok = await self.run(lambda: target.timeout(REPORT_TIMEOUT, reason=f"Night watch: {len(done)} member reports"))
            text += f"\n**Did:** 1 h timeout ({len(done)} different members reported them).{'' if ok else ' ⚠️ It failed.'}"
        await self.dm(text, view=buttons(target.id))

    # --- joins (raids) ----------------------------------------------------------------------------------
    async def on_join(self, member, now: float | None = None):
        g = member.guild
        if mode() not in ("on", "shane") or member.bot:
            return
        now = time.time() if now is None else now
        self.joins.append(now)
        while self.joins and now - self.joins[0] > RAID_S:
            self.joins.popleft()
        if len(self.joins) < RAID_N or self.cooling("raid", 0, RAID_MIN * 60, now):
            return
        did = "Staff are around, so I only warned you."
        if self.watching(g):
            ok = await self.run(lambda: self.slow_down(g, now))
            did = (f"**Did:** {RAID_SLOW} s slowmode on chat channels for {RAID_MIN} min."
                   + ("" if ok else " ⚠️ It failed."))
        await self.dm(f"🚨 **Possible raid:** {len(self.joins)} people joined in the last minute. Bloxlink keeps them "
                      f"out of the chats until they verify.\n{did}")

    async def slow_down(self, g, now: float):
        verified = discord.utils.get(g.roles, name="Verified")
        for ch in g.text_channels:   # only chat channels verified members can post in
            if verified and ch.slowmode_delay < RAID_SLOW and ch.permissions_for(verified).send_messages:
                try:
                    self.st["slow"].setdefault(str(ch.id), ch.slowmode_delay)
                    await ch.edit(slowmode_delay=RAID_SLOW, reason="Night watch: possible raid")
                except discord.HTTPException:
                    self.st["slow"].pop(str(ch.id), None)
        self.st["slow_until"] = now + RAID_MIN * 60
        self.save()

    # --- staff powers (always) --------------------------------------------------------------------------
    async def on_audit(self, entry: discord.AuditLogEntry, now: float | None = None):
        what = NUKE_ACTIONS.get(entry.action)
        actor = entry.user
        if what is None or mode() not in ("on", "shane") or actor is None or actor.bot:
            return
        now = time.time() if now is None else now
        q = self.nukes[actor.id]
        q.append(now)
        while q and now - q[0] > NUKE_MIN * 60:
            q.popleft()
        if len(q) >= NUKE_N and not self.cooling("nuke", actor.id, 10 * 60, now):
            await self.dm(f"⚠️ **Check this now:** {who(actor)} has {what} {len(q)} times in {NUKE_MIN} minutes "
                          "(deleting channels/roles, bans and kicks all count). If that wasn't planned, take their "
                          "staff role off in Server Settings › Roles.")

    # --- every minute / morning -------------------------------------------------------------------------
    async def tick(self, g, now: float | None = None):
        now = time.time() if now is None else now
        if g and self.st["slow"] and now >= self.st["slow_until"]:
            for cid, old in list(self.st["slow"].items()):
                ch = g.get_channel(int(cid))
                try:
                    if ch:
                        await ch.edit(slowmode_delay=old, reason="Night watch: raid slowmode over")
                except discord.HTTPException as e:
                    log.warning("night watch: couldn't restore slowmode in %s: %s", ch, e)
                self.st["slow"].pop(cid, None)
            self.save()

    async def morning(self):
        if mode() not in ("on", "shane") or not self.st["log"]:
            return
        lines = [f"• <t:{int(t)}:t> {text}" for t, text in self.st["log"]]
        self.st["log"] = []
        self.save()
        head = f"🌅 **Night watch report:** {len(lines)} thing{'s' if len(lines) != 1 else ''} since the last one.\n"
        body = "\n".join(lines)
        await self.dm(head + (body if len(head + body) <= 2000 else body[:1950 - len(head)] + "\n…"), keep=False)

    # --- Shane's buttons --------------------------------------------------------------------------------
    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("nw:"):
            return False
        if interaction.user.id != SHANE:
            await interaction.response.send_message("Only Shane can use these.", ephemeral=True)
            return True
        _, action, uid = cid.split(":")
        result = await self.act(action, int(uid))
        await interaction.response.edit_message(content=f"{interaction.message.content}\n**{result}**"[:2000], view=None)
        return True

    async def act(self, action: str, uid: int) -> str:
        """Ban / Kick / Time out / Let off: Shane's buttons in his DMs and in the app (Staff › Night watch)."""
        g = self.bot.guild()
        member = g.get_member(uid) if g else None
        try:
            if action == "ban":
                await g.ban(discord.Object(int(uid)), delete_message_seconds=0, reason="Night watch: Shane's call")
                result = "🔨 Banned."
            elif not member:
                result = "They're not in the server any more."
            elif action == "kick":
                await member.kick(reason="Night watch: Shane's call")
                result = "👢 Kicked."
            elif action == "mute":
                await member.timeout(dt.timedelta(days=1), reason="Night watch: Shane's call")
                result = "🔇 Timed out for 1 day."
            else:
                await member.timeout(None, reason="Night watch: Shane let them off")
                result = "✅ Let off: timeout removed."
        except discord.HTTPException as e:
            return f"⚠️ Couldn't: {e}"
        for it in self.st.setdefault("inbox", []):
            if it.get("uid") == uid and not it.get("done"):
                it["done"] = result
        self.save()
        return result


def snip(text: str) -> str:
    """What they posted, links defused so it can't be clicked through from the DM."""
    t = (text or "(no text)").replace("http", "hxxp").replace("@", "@​").replace("\n", " ")
    return t[:300] + ("…" if len(t) > 300 else "")
