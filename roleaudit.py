"""Monthly role audit (2026-12-10, Shane): on the 1st of each month at 12:00 UK the bot DMs Shane:
  🔄 what changed since about a month ago (from snapshot.py's backups), one plain line each: whose top staff role
     changed ("Rider A: Co-Owner → Founder"), and roles whose dangerous permissions changed;
  👥 the staff now, each person once, under their highest staff role (Shane found per-role lists confusing);
  ⚠️ members holding roles that don't fit together (crew ranks, 📅 time-in-crew, level badges, Verified/Unverified);
  🗑️ roles nobody holds (KEEP_EMPTY_ROLES, badges, crew ranks and 📅 roles are left out: empty on purpose).
Report only: it changes nothing. ROLE_AUDIT in .env: off (default) / on. `python roleaudit.py` DMs one now (preview).
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path

import discord

import checks
import crew
import levels
import snapshot

SHANE = 000000000000000000
MONTH_DAYS = 25   # compare with the newest backup at least this old
LIMIT = 1900      # characters per DM (Discord allows 2000)


def enabled() -> bool:
    return os.getenv("ROLE_AUDIT", "off").strip().lower() == "on"


def old_backup(now: dt.datetime | None = None, folder: Path | None = None) -> dict | None:
    """The newest auto backup at least MONTH_DAYS old (else the oldest there is)."""
    files = sorted((folder or snapshot.BACKUPS).glob("auto-*.json"))
    if not files:
        return None
    cutoff = f"auto-{(now or dt.datetime.now()) - dt.timedelta(days=MONTH_DAYS):%Y%m%d-%H%M%S}.json"
    older = [f for f in files if f.name <= cutoff]
    try:
        return json.loads((older[-1] if older else files[0]).read_text())
    except (OSError, ValueError):
        return None


def is_staff_role(role) -> bool:
    return checks.is_staff_role(role) or role.name == "Higher Ups"


def name(m) -> str:
    """Display name, with _ * ~ escaped so names like rider_99_ don't turn the text italic."""
    return discord.utils.escape_markdown(m.display_name)


def top_staff(role_ids, staff) -> object | None:
    """The highest staff role among these role ids, or None."""
    return max((r for r in staff if r.id in role_ids), key=lambda r: r.position, default=None)


def staff_now(g) -> list[str]:
    """Each person once, under their highest staff role."""
    staff = sorted((r for r in g.roles if is_staff_role(r)), key=lambda r: -r.position)
    out = ["**👥 Staff now**"]
    for role in staff:
        people = [name(m) for m in g.members if not m.bot and top_staff({r.id for r in m.roles}, staff) == role]
        out.append(f"**{role.name}**: {', '.join(people) or 'nobody'}")
    return out


def changes(g, old) -> list[str]:
    """One plain line per person whose staff role changed, then roles whose powers changed."""
    if old is None:
        return []
    staff = [r for r in g.roles if is_staff_role(r)]
    out = []
    ids = {str(m.id) for m in g.members if not m.bot} | set(old.get("members", {}))
    for uid in ids:
        m = g.get_member(int(uid))
        o = old["members"].get(uid)
        was = top_staff(set(o["roles"]), staff) if o else None
        now = top_staff({r.id for r in m.roles}, staff) if m else None
        if was == now:
            continue
        who = name(m) if m else f"{discord.utils.escape_markdown(o['name'])} (left the server)"
        if was and now:
            text = f"{who}: {was.name} → **{now.name}**"
        elif now:
            text = f"{who}: new staff, now **{now.name}**"
        else:
            text = f"{who}: no longer staff (was {was.name})"
        out.append((-(now or was).position, text))
    lines = [t for _, t in sorted(out)]
    for role in sorted(g.roles, key=lambda r: -r.position):
        if role.managed:
            continue
        o = old["roles"].get(str(role.id))
        was_p = set(checks.perm_names(discord.Permissions(o["permissions"]))) if o else set()
        now_p = set(checks.perm_names(role.permissions))
        if was_p == now_p:
            continue
        label = f"New role **{role.name}**" if not o else f"**{role.name}** role"
        if "Administrator" in now_p:
            lines.append(f"{label} can now do everything (Administrator)")
        else:
            got, lost = sorted(now_p - was_p), sorted(was_p - now_p)
            lines.append(f"{label}: " + "; ".join(([f"can now {', '.join(got)}"] if got else [])
                                                 + ([f"can no longer {', '.join(lost)}"] if lost else [])))
    return ["**🔄 What changed**"] + ([f"• {l}" for l in lines] or ["Nothing."])


def misfits(g, xp: dict, badge_ids: list[int]) -> list[str]:
    tenure = {n for _, n in crew.TENURE}
    out = []
    for m in sorted((m for m in g.members if not m.bot), key=lambda m: m.display_name.lower()):
        names = [crew.base(r.name) for r in m.roles]
        ranks = [n for n in crew.RANKS if crew.base(n) in names]
        dated = [r.name for r in m.roles if crew.base(r.name) in {crew.base(t) for t in tenure}]
        bad = []
        if len(ranks) > 1:
            bad.append(f"{len(ranks)} crew ranks ({', '.join(ranks)})")
        if ranks and crew.base(crew.NEW) in names:
            bad.append(f"{crew.NEW} and a crew rank")
        if len(dated) > 1:
            bad.append(f"{len(dated)} 📅 roles")
        if dated and not ranks:
            bad.append(f"{dated[0]} but not in the crew")
        if "Verified" in names and "Unverified" in names:
            bad.append("Verified and Unverified")
        if badge_ids and levels.mode() == "on":
            have = [r for r in m.roles if r.id in badge_ids]
            want = levels.badge_for(levels.level_of(int(xp.get(str(m.id), 0)))[0])
            target = badge_ids[want] if want >= 0 else None
            if [r.id for r in have] != ([target] if target else []):
                bad.append("wrong level badge")
        if bad:
            out.append(f"{name(m)}: {'; '.join(bad)}")
    return ["**⚠️ Problems**"] + (out or ["✅ None: everyone's roles add up."])


def empty_part(g, badge_ids: list[int], keep: list[str]) -> list[str]:
    skip = set(keep) | set(crew.RANKS) | {crew.NEW} | {n for _, n in crew.TENURE}
    empty = [r.name for r in sorted(g.roles, key=lambda r: -r.position)
             if not r.managed and not r.is_default() and r.id not in badge_ids and r.name not in skip
             and not r.members]   # a role only bots hold ("Bot") isn't unused: deleting it cut the bots off, 2026-12-10
    return ["**🗑️ Roles nobody has**"] + ([", ".join(empty) + "\n-# Delete any you don't need."] if empty else ["None."])


def report(g, xp: dict, badge_ids: list[int], old: dict | None, keep: list[str], today: dt.date) -> list[str]:
    """The DM as messages of at most 2000 characters."""
    since = f"Compared with {dt.date.fromisoformat(old['taken'][:10]):%-d %b}." if old else "Nothing older to compare with yet."
    head = f"🧾 **DPGS role audit · {today:%B %Y}**\n-# {since} Just a report: the bot changed nothing."
    parts = [head]
    for block in (changes(g, old), staff_now(g), misfits(g, xp, badge_ids), empty_part(g, badge_ids, keep)):
        if block:
            parts.append("\n".join(block))
    lines = []
    for line in "\n\n".join(parts).split("\n"):
        while len(line) > LIMIT:   # one very long line (a big staff role): break it at a comma
            cut = line.rfind(", ", 0, LIMIT) + 1 or LIMIT
            lines.append(line[:cut])
            line = "  " + line[cut:].lstrip()
        lines.append(line)
    msgs, cur = [], ""
    for line in lines:
        if cur and len(cur) + 1 + len(line) > LIMIT:
            msgs.append(cur)
            cur = line
        else:
            cur = f"{cur}\n{line}" if cur else line
    return msgs + ([cur] if cur.strip() else [])


async def send(bot_or_client, g, xp: dict, badge_ids: list[int], keep: list[str], today: dt.date | None = None):
    user = bot_or_client.get_user(SHANE) or await bot_or_client.fetch_user(SHANE)
    for text in report(g, xp, badge_ids, old_backup(), keep, today or dt.date.today()):
        await user.send(text)


if __name__ == "__main__":   # preview: DM Shane one now
    import asyncio
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
    st = json.loads(levels.FILE.read_text()) if levels.FILE.exists() else {}
    keep = [n.strip() for n in os.environ.get("KEEP_EMPTY_ROLES", "").split(",") if n.strip()]
    intents = discord.Intents.none()
    intents.guilds = intents.members = True
    client = discord.Client(intents=intents)

    @client.event
    async def on_ready():
        try:
            g = client.get_guild(int(os.environ["GUILD_ID"]))
            if not g.chunked:
                await g.chunk()
            await send(client, g, st.get("xp", {}), st.get("badge_roles", []), keep)
            print("sent")
        finally:
            await client.close()

    asyncio.run(client.start(os.environ["INSPECT_BOT_TOKEN"]))
