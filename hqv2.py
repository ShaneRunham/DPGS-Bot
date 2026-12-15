"""The React rebuild of DPGS HQ (HQ-REBUILD-PLAN.md): serves hq/web/dist at /v2/ and its JSON at /api/v2/*.
Shane only until launch. The data comes from the same helpers as today's HTML pages in hqweb.py."""
import asyncio
import datetime as dt
import time
from pathlib import Path

import discord
from aiohttp import web

import crew
import levels

DIST = Path(__file__).resolve().parent / "hq" / "web" / "dist"


def may_see(m) -> bool:
    import hqweb
    return m.id == hqweb.SHANE


def name_of(m) -> str:
    """Like hqweb.clean_name, but a nickname with no letters (e.g. just "❄️") falls back to their Discord display name,
    then username, instead of "❄️ (73snow)" (emoji-only names draw as blank boxes on some phones)."""
    import hqweb
    for n in (m.nick, m.global_name):
        n = levels.bare(levels.plain(n)) if n else ""
        if any(ch.isalnum() for ch in n):
            return n
    return m.name if hqweb.clean_name(m).endswith(f"({m.name})") else hqweb.clean_name(m)


def person(hq, m, size: int = 128) -> dict:
    import hqweb
    r = crew.rank_of(m)
    if r in hqweb.RANK_LOOK:
        chip = list(hqweb.RANK_LOOK[r])
    elif any(crew.base(x.name) == crew.base(crew.NEW) for x in m.roles):
        chip = ["New Rider", "#a1a1aa"]
    else:
        chip = ["Member", None]
    return {"id": str(m.id), "name": name_of(m), "av": m.display_avatar.replace(size=size, format="png").url,
            "chip": chip, "level": levels.level_of(hq.lv().xp(m.id))[0]}


async def page(hq, request):
    """index.html for every /v2/ path (the app does its own routing); built files from dist/assets."""
    if not may_see(request["m"]):
        raise web.HTTPFound("/")
    tail = request.match_info.get("tail", "")
    if tail.startswith("assets/"):
        f = (DIST / tail).resolve()
        if DIST in f.parents and f.is_file():
            return web.FileResponse(f, headers={"Cache-Control": "public, max-age=31536000, immutable"})
        raise web.HTTPNotFound()
    index = DIST / "index.html"
    if not index.exists():
        return web.Response(text="Not built yet: cd hq/web && npm run build", status=503)
    return web.FileResponse(index, headers={"Cache-Control": "no-store"})


async def api(hq, request):
    me = request["m"]
    if not may_see(me):
        raise web.HTTPForbidden()
    what = request.match_info["what"]
    if what == "me":
        import hqweb
        data = {**person(hq, me, 64), "staff": hqweb.app_staff(me)}
    elif what == "home":
        data = await home(hq, me)
    elif what == "rider":
        data = rider(hq, me, request.query.get("id", "me"))
    elif what == "clips":
        data = await clips_list(hq)
    elif what == "crew":
        data = crew_list(hq)
    elif what == "ranks":
        data = ranks(hq, me, request.query.get("all") == "1")
    else:
        raise web.HTTPNotFound()
    return web.json_response(data, headers={"Cache-Control": "no-store"})


def voice_state(m) -> dict:
    v = m.voice
    return {"muted": bool(v and (v.self_mute or v.mute)), "deaf": bool(v and (v.self_deaf or v.deaf)),
            "live": bool(v and (v.self_stream or v.self_video))}


async def home(hq, me) -> dict:
    import hqweb
    g = hq.guild()
    verified = discord.utils.get(g.roles, name="Verified")
    vcs = [v for v in g.voice_channels if not v.name.startswith("🏍️・BLS")
           and (crew.is_staff(me) or (verified and v.permissions_for(verified).view_channel))]
    short = lambda v: v.name.split("・")[-1]
    busy = [(v, [m for m in v.members if not m.bot]) for v in vcs]
    main_vc = next((v for v in vcs if short(v) == "Main VC"), vcs[0] if vcs else None)
    events = sorted([e for e in g.scheduled_events if e.status in (discord.EventStatus.scheduled, discord.EventStatus.active)],
                    key=lambda e: e.start_time)
    ride = None
    if events:
        e = events[0]
        ride = {"name": e.name, "url": f"https://discord.com/events/{g.id}/{e.id}", "interested": e.user_count or 0,
                "when": "Happening now" if e.status == discord.EventStatus.active else hqweb.tlocal(e.start_time)}
    clips = [clip(hq, c) for c in (await hq.clips())[:4]]
    h = dt.datetime.now(levels.UK).hour
    return {
        "greet": "Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 18 else "Good evening",
        "name": name_of(me),
        "bls": hq.bot.blscount.last,
        "voice": [{"name": short(v), "people": [{**person(hq, m), **voice_state(m)} for m in ppl]} for v, ppl in busy if ppl],
        "quiet": [short(v) for v, ppl in busy if not ppl],
        "joinMain": f"https://discord.com/channels/{g.id}/{main_vc.id}" if main_vc else None,
        "ride": ride,
        "clips": clips,
        "top": [{**person(hq, m, 64), "xp": x} for m, x in hq.table("week")[:3]],
        "you": you(hq, me),
        "feed": activity(hq, g),
    }


def activity(hq, g, n: int = 5, uid: str | None = None) -> list[dict]:
    """Newest crew activity (feed.py) for Home: several level-ups by one rider within 12 hours show once, at the highest."""
    import feed
    import hqweb
    out, last_level = [], {}
    for e in reversed(feed.load()):
        if uid and e["uid"] != uid:
            continue
        m = g.get_member(int(e["uid"]))
        if not m or m.bot:
            continue
        if e["kind"] == "level":
            prev = last_level.get(e["uid"])
            if prev is not None and prev - e["t"] < 12 * 3600:
                continue
            last_level[e["uid"]] = e["t"]
        item = {"kind": e["kind"], "who": person(hq, m, 64),
                "ago": hqweb.ago_text(dt.datetime.fromtimestamp(e["t"], dt.timezone.utc))}
        if e["kind"] == "level":
            item.update(level=e["level"], badge=levels.bare(e["badge"]) if e.get("badge") else None)
        elif e["kind"] == "rank":
            item.update(joined=bool(e.get("joined")), rank=hqweb.RANK_LOOK.get(e.get("rank"), (None,))[0])
        elif e["kind"] == "plate":
            if not hq.bot.plates.cached(m.id):
                continue
            item.update(plate=f"/plate/{m.id}.png?w=160", text=e.get("text"))
        out.append(item)
        if len(out) >= n:
            break
    return out


def you(hq, me) -> dict:
    """The rider's own progress for the top of Home."""
    lv, into, need = levels.level_of(hq.lv().xp(me.id))
    nxt = next(((l, n) for l, n in levels.badges() if l > lv), None)
    pos = lambda which: next((k for k, (x, _) in enumerate(hq.table(which), 1) if x.id == me.id), None)
    return {**person(hq, me), "into": into, "need": need, "week": hq.lv().st["week"].get(str(me.id), 0),
            "weekPos": pos("week"), "allPos": pos("xp"),
            "next": {"level": nxt[0], "badge": levels.bare(nxt[1])} if nxt else None}


def next_reset(now: dt.datetime | None = None) -> int:
    """Unix time of the next weekly leaderboard reset (levels.WEEKLY_AT, UK time)."""
    now = now or dt.datetime.now(levels.UK)
    day, hour = levels.WEEKLY_AT
    at = (now + dt.timedelta(days=(day - now.weekday()) % 7)).replace(hour=hour, minute=0, second=0, microsecond=0)
    if at <= now:
        at += dt.timedelta(days=7)
    return int(at.timestamp())


def ranks(hq, me, all_time: bool, n: int = 25) -> dict:
    rows = hq.table("xp" if all_time else "week")
    def row(m, x):
        b = hq.badge(m)
        return {**person(hq, m, 128), "xp": x, "badge": levels.bare(b) if b else None}
    pos = next((k for k, (m, _) in enumerate(rows, 1) if m.id == me.id), None)
    return {"all": all_time, "rows": [row(m, x) for m, x in rows[:n]], "total": len(rows),
            "you": {**row(me, rows[pos - 1][1]), "pos": pos} if pos else None,
            "resetAt": None if all_time else next_reset()}


def crew_list(hq) -> dict:
    """Everyone in the server (humans), with crew rank; the app groups, sorts and searches."""
    import hqweb
    out = [{**person(hq, m, 128), "rank": hqweb.RANK_LOOK[r][0] if (r := crew.rank_of(m)) in hqweb.RANK_LOOK else None,
            "xp": hq.lv().xp(m.id), "username": m.name} for m in hq.humans()]
    return {"people": out, "ranks": [{"name": n, "color": c} for n, c in hqweb.RANK_LOOK.values()]}


def rider(hq, me, uid: str) -> dict:
    """Me and profile pages: the rider card, progress, stats, plate and their own recent activity."""
    import hqweb
    g = hq.guild()
    m = me if uid == "me" else (g.get_member(int(uid)) if uid.isdigit() else None)
    if not m or m.bot:
        raise web.HTTPNotFound()
    hit = hq.cards.get(m.id)   # start drawing their card now, so it's ready (or nearly) when the page asks for it
    if (not hit or time.time() - hit[0] > 600) and m.id not in hq.warming:
        asyncio.create_task(hq.warm_card(m))
    lv, into, need = levels.level_of(hq.lv().xp(m.id))
    nxt = next(((l, n) for l, n in levels.badges() if l > lv), None)
    pos = lambda which: next((k for k, (x, _) in enumerate(hq.table(which), 1) if x.id == m.id), None)
    b = hq.badge(m)
    tenure = next((r.name.replace("📅", "").strip() for r in m.roles if r.name.startswith("📅")), None)
    plate = hq.bot.plates.cached(m.id)
    return {**person(hq, m), "isMe": m.id == me.id, "viewerStaff": hqweb.app_staff(me),
            "badge": levels.bare(b) if b else None, "into": into, "need": need,
            "next": {"level": nxt[0], "badge": levels.bare(nxt[1]), "emoji": nxt[1].split(" ")[0]} if nxt else None,
            "week": hq.lv().st["week"].get(str(m.id), 0), "weekPos": pos("week"),
            "all": hq.lv().xp(m.id), "allPos": pos("xp"), "tenure": tenure, "inCrew": crew.rank_of(m) is not None,
            "card": f"/card/{m.id}.png", "plate": f"/plate/{m.id}.png" if plate else None,
            "hasPlate": bool(hq.bot.plates.rec(m.id)), "discord": f"https://discord.com/users/{m.id}",
            "feed": activity(hq, g, 4, str(m.id))}


def clip(hq, c) -> dict:
    import hqweb
    return {"kind": c["kind"], "src": c["src"], "thumb": c["thumb"], "site": c.get("site"), "jump": c["jump"],
            "cap": c["cap"], "fires": c["fires"], "ago": hqweb.ago_text(c["t"]), "t": int(c["t"].timestamp()),
            "by": person(hq, c["by"], 64)}


async def clips_list(hq) -> dict:
    """Clips page: the newest #media posts (hqweb.clips, cached 3 min) and a link to post in #media."""
    g = hq.guild()
    ch = next((c for c in g.text_channels if c.name.split("・")[-1] == "media"), None)
    return {"clips": [clip(hq, c) for c in await hq.clips()],
            "post": f"https://discord.com/channels/{g.id}/{ch.id}" if ch else None}
