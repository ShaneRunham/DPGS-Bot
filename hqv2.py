"""The React rebuild of DPGS HQ (HQ-REBUILD-PLAN.md): serves hq/web/dist at /v2/ and its JSON at /api/v2/*.
Shane only until launch. The data comes from the same helpers as today's HTML pages in hqweb.py."""
import asyncio
import datetime as dt
import os
import time
from pathlib import Path

import discord
from aiohttp import web

import crew
import hqpush
import levels

DIST = Path(__file__).resolve().parent / "hq" / "web" / "dist"
SWATCH = Path(__file__).resolve().parent / "hq" / "swatch"
ALT = 000000000000000000   # shanerunhamalt, Shane's test account: never in the Staff quiet list (Shane 2026-12-15)


def plate_v(hq, uid) -> str:
    """A short tag that changes whenever this plate's look does, so a saved plate isn't shown from the browser's cache."""
    import hashlib, json
    return hashlib.md5(json.dumps(hq.bot.plates.rec(uid) or {}, sort_keys=True, default=str).encode()).hexdigest()[:8]


PUBLIC = ("sw.js", "manifest.webmanifest", "sc-plate.png", "sc-ranks.png", "sc-clips.png")   # no login (hqweb.route lets these through)


def live() -> bool:
    """The rebuilt app is THE app: HQ_PUBLIC=on (set by hq_golive.py at launch, Sat 19 Dec 19:00), and already
    during the tester round (HQ_PUBLIC=staff + HQ_V2_TEST=on): only Shane + testers can sign in then, and all of them
    see /v2, so the old pages just redirect (Shane 16 Dec: "I just want one up")."""
    import hqweb
    a = hqweb.access()
    return a == "on" or (a == "staff" and os.getenv("HQ_V2_TEST", "off").strip().lower() == "on")


OLD_PAGES = ("/", "/me", "/ranks", "/crew", "/clips", "/staff", "/staff/log", "/plate")


def old_to_v2(path: str) -> str | None:
    """Where an old-app page lives in /v2 (None = not an old page). Old installs and old links land in the new app."""
    if path in OLD_PAGES:
        return "/v2" + path
    if path.startswith("/u/") and path[3:].isdigit():
        return "/v2" + path
    return None


def may_see(m) -> bool:
    """Shane; plus hqweb.TESTERS during the tester round (step 7: HQ_V2_TEST=on in .env, needs HQ_PUBLIC=staff)."""
    import hqweb
    if live():   # launched: everyone who may sign in at all (crew + staff, hqweb.allowed) uses this app
        return True
    return m.id == hqweb.SHANE or (os.getenv("HQ_V2_TEST", "off").strip().lower() == "on"
                                   and hqweb.access() == "staff" and m.id in hqweb.TESTERS)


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
            "chip": chip, "level": levels.level_of(hq.lv().xp(m.id))[0],
            **({"on": str(m.status)} if str(m.status) in ("online", "idle", "dnd") else {})}


async def page(hq, request):
    """index.html for every /v2/ path (the app does its own routing); built files from dist/assets."""
    if request.match_info.get("tail", "") not in PUBLIC and not may_see(request["m"]):
        raise web.HTTPFound("/")
    tail = request.match_info.get("tail", "")
    if tail in PUBLIC:   # public (hqweb.route lets these through without a login)
        f = DIST / tail
        if not f.exists():
            raise web.HTTPNotFound()
        kind = {"sw.js": "application/javascript", "manifest.webmanifest": "application/manifest+json"}.get(tail, "image/png")
        return web.FileResponse(f, headers={"Cache-Control": "no-cache", "Content-Type": kind})
    if tail.startswith("sw/"):   # plate maker thumbnails (tools/plate_swatches.py)
        f = (SWATCH / tail[3:]).resolve()
        if SWATCH in f.parents and f.is_file():
            return web.FileResponse(f, headers={"Cache-Control": "public, max-age=86400"})
        raise web.HTTPNotFound()
    if tail.startswith("assets/"):
        f = (DIST / tail).resolve()
        if DIST in f.parents and f.is_file():
            return web.FileResponse(f, headers={"Cache-Control": "public, max-age=31536000, immutable"})
        raise web.HTTPNotFound()
    index = DIST / "index.html"
    if not index.exists():
        return web.Response(text="Not built yet: cd hq/web && npm run build", status=503)
    return web.FileResponse(index, headers={"Cache-Control": "no-store"})


SEEN_FILE = Path(__file__).resolve().parent / "hq_v2_seen.json"   # who has opened /v2: first/last time, opens (gitignored)


def seen(m):
    """Note that this member opened the app (Shane 15 Dec: "check who's opened /v2"). One write per member per 10 min."""
    import json
    try:
        d = json.loads(SEEN_FILE.read_text())
    except (OSError, ValueError):
        d = {}
    now, r = int(time.time()), d.get(str(m.id))
    if r and now - r["last"] < 600:
        return
    d[str(m.id)] = {"name": name_of(m), "first": r["first"] if r else now, "last": now, "opens": (r["opens"] if r else 0) + 1}
    SEEN_FILE.write_text(json.dumps(d))


async def api(hq, request):
    me = request["m"]
    if not may_see(me):
        raise web.HTTPForbidden()
    what = request.match_info["what"]
    import hqweb
    va = os.getenv("HQ_VIEW_AS", "").strip()   # testing: Shane sees the app as that member (only while set in .env; 16 Dec)
    if va.isdigit() and me.id == hqweb.SHANE and (g := hq.guild()) and (other := g.get_member(int(va))):
        me = other
    elif what == "me":
        seen(me)
    if what == "me":
        import hqweb
        data = {**person(hq, me, 64), "staff": hqweb.app_staff(me), "hasPlate": bool(hq.bot.plates.rec(me.id))}
    elif what == "home":
        data = await home(hq, me)
    elif what == "rider":
        data = rider(hq, me, request.query.get("id", "me"))
        if data.get("staff"):   # staff looking at someone else: that member's entries in the Mod log (step 6 idea g)
            rows = [r for r in await hq.cached("modlog2", 60, lambda: modlog(hq)) if data["id"] in r["ids"]]
            counts = {}
            for r in rows:
                counts[r["kind"]] = counts.get(r["kind"], 0) + 1
            data["history"] = {"rows": [{k: v for k, v in r.items() if k != "ids"} for r in rows[:8]], "total": len(rows), "counts": counts}
    elif what in ("staff", "modlog"):
        import hqweb
        if not hqweb.app_staff(me):
            raise web.HTTPForbidden()
        data = staff(hq, me) if what == "staff" else {"rows": [{k: v for k, v in r.items() if k != "ids"}
                                                                for r in await hq.cached("modlog2", 60, lambda: modlog(hq))]}
    elif what == "clips":
        data = await clips_list(hq)
    elif what == "crew":
        data = crew_list(hq)
    elif what == "ranks":
        data = ranks(hq, me, request.query.get("all") == "1")
    elif what == "plate":
        data = plate(hq, me)
    elif what == "plates":
        data = plate_wall(hq)
    elif what == "news":
        data = {"posts": await hq.cached("news2", 120, lambda: news(hq))}
    elif what == "rules":
        data = await hq.cached("rules2", 600, lambda: rules(hq))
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
                "when": "Happening now" if e.status == discord.EventStatus.active else plain_time(hqweb.tlocal(e.start_time))}
    clips = [clip(hq, c) for c in (await hq.clips())[:4]]
    h = dt.datetime.now(levels.UK).hour
    return {
        "greet": "Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 18 else "Good evening",
        "name": name_of(me),
        "bls": hq.bot.blscount.last,
        "voice": [{"name": short(v), "people": [{**person(hq, m), **voice_state(m)} for m in ppl],
                   # Join link (step 6 idea k): opens the channel in the Discord app; not when you're already in it or can't connect
                   "join": f"https://discord.com/channels/{g.id}/{v.id}" if v.permissions_for(me).connect and me not in ppl else None}
                  for v, ppl in busy if ppl],
        "quiet": [short(v) for v, ppl in busy if not ppl],
        "joinMain": f"https://discord.com/channels/{g.id}/{main_vc.id}" if main_vc else None,
        "ride": ride,
        "clips": clips,
        "top": [{**person(hq, m, 64), "xp": x} for m, x in hq.table("week")[:3]],
        "you": you(hq, me),
        "feed": activity(hq, g),
        "news": (await hq.cached("news2", 120, lambda: news(hq)))[:2],
        "chat": await hq.cached("chat2", 20, lambda: chat_peek(hq)),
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
        elif e["kind"] == "anniv":
            item.update(label=e.get("label"))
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
    return {"people": out, "ranks": [{"name": n, "color": c} for n, c in hqweb.RANK_LOOK.values()],
            "plates": sum(1 for uid in hq.bot.plates.st["plates"] if hq.bot.plates.cached(int(uid)))}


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
    want = crew.tenure_role(hq.bot.crew.days_in(m)) if crew.rank_of(m) else None
    anniv = crew.base(want) if want and crew.just_crossed(hq.bot.crew.days_in(m), want) else None
    plate = hq.bot.plates.cached(m.id)
    return {**person(hq, m), "isMe": m.id == me.id, "viewerStaff": hqweb.app_staff(me),
            "badge": levels.bare(b) if b else None, "into": into, "need": need,
            "next": {"level": nxt[0], "badge": levels.bare(nxt[1]), "emoji": nxt[1].split(" ")[0]} if nxt else None,
            "week": hq.lv().st["week"].get(str(m.id), 0), "weekPos": pos("week"),
            "all": hq.lv().xp(m.id), "allPos": pos("xp"), "tenure": tenure, "anniv": anniv, "inCrew": crew.rank_of(m) is not None,
            "card": f"/card/{m.id}.png?v={plate_v(hq, m.id)}", "plate": f"/plate/{m.id}.png?v={plate_v(hq, m.id)}" if plate else None,
            "hasPlate": bool(hq.bot.plates.rec(m.id)), "discord": f"https://discord.com/users/{m.id}",
            "feed": activity(hq, g, 4, str(m.id)),
            "staff": staff_controls(hq, m) if hqweb.app_staff(me) and m.id != me.id else None,
            "push": {"key": hq.push.public, "topics": [{"id": k, "label": v} for k, v in hqpush.TOPICS.items()]} if m.id == me.id else None}


def staff_controls(hq, m) -> dict:
    """What the profile's staff controls show (actions go to today's /api/rank, /api/since, /api/temp)."""
    import hqweb
    cur = crew.rank_of(m)
    since = hq.bot.crew.st["since"].get(str(m.id))
    temp = hq.bot.tempstaff.st.get(str(m.id))
    day = dt.datetime.fromtimestamp(since, levels.UK).date() if since else (m.joined_at.astimezone(levels.UK).date() if m.joined_at else None)
    return {"rank": {None: "none", crew.PROSPECT: "prospect", crew.CERTI: "certi", crew.ELITE: "elite"}.get(cur, "none"),
            "since": str(day) if day else "", "sinceSet": bool(since), "today": str(dt.datetime.now(levels.UK).date()),
            "temp": plain_time(hqweb.tlocal(temp)) if temp else None}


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


def plain_time(html_text: str) -> str:
    """hqweb.tlocal / discord_plain give <time> tags for the old pages' JS; the app wants the plain text inside."""
    import re
    text = re.sub(r"<time[^>]*>([^<]*)</time>", r"\1", html_text)
    return re.sub(r"[ \t\u00a0]{2,}", " ", text)   # gaps left where custom emoji were taken out


def app_users(hq) -> dict:
    """Staff tab: how much of the crew has opened the app (hq_v2_seen.json, kept since 15 Dec), and who hasn't yet."""
    import json
    try:
        opened = set(json.loads(SEEN_FILE.read_text()))
    except (OSError, ValueError):
        opened = set()
    crewm = [m for m in hq.humans() if m.id != ALT and (crew.rank_of(m) is not None or crew.is_staff(m))]
    lv = hq.lv()
    missing = sorted((m for m in crewm if str(m.id) not in opened), key=lambda m: -lv.xp(m.id))
    return {"opened": len(crewm) - len(missing), "crew": len(crewm), "missing": [person(hq, m, 64) for m in missing]}


def staff(hq, me) -> dict:
    """Staff tab: in-game crew count, tryouts waiting, night watch + its inbox, quiet members (same data as hqweb.staff)."""
    import hqweb
    import nightwatch
    g, people, now = hq.guild(), hq.humans(), time.time()
    seen = getattr(hq.bot, "seen", {})
    since = getattr(hq.bot, "since", None)
    newr = [m for m in people if any(crew.base(r.name) == crew.base(crew.NEW) for r in m.roles) and not crew.rank_of(m)]
    quiet = [m for m in people if m.id != ALT and (not seen.get(m.id) or now - seen[m.id].timestamp() > 14 * 86400)]
    dated = sorted([m for m in quiet if seen.get(m.id)], key=lambda m: seen[m.id])
    never = [m for m in quiet if not seen.get(m.id)]
    nw = nightwatch.mode()
    label, color, text = {"on": ("Live", "#34d399", "Watching while no staff are around."),
                          "shane": ("Dry run", "#ff2d6f", "Watching, changing nothing yet.")}.get(nw, ("Off", "#71717a", "Not running."))
    inbox = []
    for it in list(reversed(hq.bot.nightwatch.st.get("inbox", [])))[:15]:
        who = g.get_member(it["uid"]) if it.get("uid") else None
        when = dt.datetime.fromtimestamp(it["t"], levels.UK)
        inbox.append({"who": person(hq, who, 64) if who else None, "uid": str(it.get("uid") or ""),
                      "when": ("Today" if when.date() == dt.datetime.now(levels.UK).date() else f"{when:%a %-d %b}") + f" · {when:%H:%M}",
                      "text": plain_time(hqweb.discord_plain(it["text"], g)), "done": it["done"].replace("**", "") if it.get("done") else None})
    return {"count": hq.bot.crew.st.get("count") or 0, "max": 50,
            "tryouts": [person(hq, m, 64) for m in newr],
            "watch": {"label": label, "color": color, "text": text, "canAct": me.id == hqweb.SHANE}, "inbox": inbox,
            "quiet": [{**person(hq, m, 64), "days": int((now - seen[m.id].timestamp()) // 86400) if seen.get(m.id) else None,
                       "nudged": now - hq.nudged.get(m.id, 0) < hqweb.NUDGE_DAYS * 86400} for m in dated + never],
            "never": len(never), "since": f"{since:%-d %b}" if since else None,
            "notify": notify_info(hq) if me.id == hqweb.SHANE else None, "app": app_users(hq)}


async def modlog(hq) -> list[dict]:
    """The last 200 #staff-log › Mod log entries as data (same reading and clean-up as hqweb._modlog_rows)."""
    import re
    import hqweb
    import stafflog
    g = hq.guild()
    th = await stafflog.target(hq.bot, g, "mod")
    out = []
    if not th:
        return out
    try:
        async for msg in th.history(limit=200):
            text = msg.content or ""
            for e in msg.embeds:
                text += "\n" + "\n".join(x for x in (e.title, e.description) if x)
                text += "".join(f"\n{f.name}: {f.value}" for f in e.fields)
            ids = sorted(set(re.findall(r"\b\d{17,20}\b", text)))   # who the entry is about (mentions + plain ids), for profiles
            text = plain_time(hqweb.discord_plain(text.strip(), g))
            text = re.sub(r"\s*·\s*\d{17,20}\b|\b\d{17,20}\s*·\s*|\(?\b\d{17,20}\b\)?", "", text)
            text = re.sub(r"(^|:\s)\s*>{1,3}\s?", r"\1", text, flags=re.M).strip()
            if not text:
                continue
            head, _, rest = text.partition("\n")
            when = msg.created_at.astimezone(levels.UK)
            low = head.lower()
            kind = ("del" if "deleted" in low else "edit" if "edited" in low else "nick" if "nickname" in low
                    else "join" if any(w in low for w in ("left", "joined", "join", "leave")) else "staff")
            title = (re.match(r"^[^\w\s@#(]+\s*(.*)$", head) or re.match(r"^(.*)$", head)).group(1)
            icon = ("trash" if kind == "del" else "pen" if kind == "edit" else "user" if kind == "nick"
                    else ("out" if any(w in low for w in ("left", "leave")) else "users") if kind == "join" else "shield")
            out.append({"day": "Today" if when.date() == dt.datetime.now(levels.UK).date() else f"{when:%A %-d %b}",
                        "time": f"{when:%H:%M}", "kind": kind, "icon": icon, "title": title, "body": rest,
                        "who": None if msg.author.bot else hqweb.clean_name(msg.author), "ids": ids})
    except discord.HTTPException as e:
        import logging
        logging.getLogger("inspect-bot.hqv2").warning("couldn't read the mod log: %s", e)
    return out


def plate_groups(hq, m, r: dict) -> list:
    """The plate maker's choices as data (same groups, order and wording as hqweb.plate_opts)."""
    o = hq.bot.plates.web_options(m, r)
    tidy = lambda s: s.replace(" (yours only)", "").replace(" (your role)", "")
    item = lambda k, lab, d="": {"k": k, "label": lab, "desc": d or ""}
    def grp(key, title, sections, cur, note=""):
        lab = next((i["label"] for s in sections for i in s["items"] if i["k"] == cur), "")
        kind = "thumb" if key in ("style", "font", "frame", "condition") else "swatch" if key == "letter" else "chip"
        return {"key": key, "title": title, "cur": cur, "curLabel": tidy(lab), "note": note, "sections": sections, "kind": kind}
    out = [grp("style", "Design", [{"name": f"{emo} {name}", "items": [item(*i) for i in items]} for _, emo, name, items in o["styles"]], r["style"]),
           grp("font", "Font", [{"name": "", "items": [item(*i) for i in o["fonts"]]}], r.get("font", "classic")),
           grp("letter", "Letters", [{"name": n if len(o["letters"]) > 1 else "", "items": [item(*i) for i in items]}
                                     for _, n, items in o["letters"]], o["letter"])]
    if o["slogans"]:
        cur = r.get("slogan") or o["slogans"][0]
        g = grp("slogan", "Slogan", [{"name": "", "items": [item(x, x) for x in o["slogans"]]}], cur, "Small print at the bottom")
        out.append({**g, "curLabel": cur.title()})
    if o["frames"]:
        out.append(grp("frame", "Frame", [{"name": "", "items": [item(*i) for i in o["frames"]]}], r.get("frame") or "none"))
    if o["stickers"]:
        out.append(grp("sticker", "Sticker", [{"name": "", "items": [item(k, lab) for k, lab in o["stickers"]]}], r.get("sticker") or "none"))
    out.append(grp("condition", "Wear", [{"name": "", "items": [item(*i) for i in o["conditions"]]}], r.get("condition", "clean")))
    if o["lights"]:
        out.append(grp("lights", "Lights", [{"name": "", "items": [item("on", "Lights on"), item("off", "Lights off")]}], r.get("lights") or "off"))
    return out


def plate_wall(hq) -> dict:
    """/v2/plates: everyone's plate, like #plate-wall. Staff in role order, then riders, newest plate first."""
    import plates as P
    pl, g = hq.bot.plates, hq.guild()
    staff, riders = [], []
    for uid, r in pl.st["plates"].items():
        m = g.get_member(int(uid)) if g else None
        if not m or m.bot or not pl.cached(m.id):
            continue
        rk = P.role_key(m) if pl.is_staff(m) else None
        rk = rk if rk in pl.ROLE_ORDER else None
        it = {"id": str(m.id), "name": name_of(m), "img": f"/plate/{m.id}.png?w=400&v={plate_v(hq, m.id)}",
              "label": "Impounded" if pl.impounded(m.id) else (P.ROLE_LABEL[rk] if rk else None)}
        (staff if rk else riders).append((pl.ROLE_ORDER.index(rk) if rk else 0, it))
    staff.sort(key=lambda t: (t[0], t[1]["name"].lower()))
    return {"staff": [t[1] for t in staff], "riders": [t[1] for t in reversed(riders)]}


def plate(hq, me) -> dict:
    """/v2/plate: whether this member can make a plate now, and everything the maker needs."""
    import hqweb
    pl = hq.bot.plates
    mode = pl.access()
    if me.id != hqweb.SHANE and (mode == "off" or (mode == "staff" and not pl.is_staff(me))):
        return {"state": "closed"}
    if not pl.rec(me.id) and not pl.earned(me):
        return {"state": "unearned"}
    imp = pl.impounded(me.id)
    if imp:
        return {"state": "impounded", "until": dt.datetime.fromtimestamp(imp["until"], levels.UK).strftime("%a %-d %b, %H:%M")}
    r = hq.plate_rec(me)
    have = bool(pl.rec(me.id))
    nxt = r.get("changed", 0) + 7 * 86400
    import plates
    return {"state": "ok", "have": have, "text": r["text"], "maxLen": plates.MAX_LEN,
            "img": f"/plate/{me.id}.png?w=920&v={plate_v(hq, me.id)}" if have and pl.cached(me.id) else None,
            "nextText": dt.datetime.fromtimestamp(nxt, levels.UK).strftime("%a %-d %b") if have and time.time() < nxt else None,
            "groups": plate_groups(hq, me, r)}


# --- notify everyone (Shane only, step 6 idea h, agreed 11 Dec) -----------------------------------------------------
NOTIFY_FILE = Path(__file__).resolve().parent / "hq_notify.json"   # send times, for the daily cap (gitignored)
NOTIFY_MAX = 3                                                     # sends per 24 hours
PAGES = {"/v2/": "Home", "/v2/ranks": "Ranks", "/v2/crew": "Crew", "/v2/clips": "Clips", "/v2/me": "Their own profile", "/v2/plate": "Plate maker"}


def push_reach(hq) -> tuple[set | None, int, int]:
    """Who a send can reach (same rule as hqweb.notify: before launch only people allowed in), devices, people."""
    import hqweb
    g = hq.guild()
    only = None if hqweb.access() == "on" else {m.id for m in (g.members if g else []) if hqweb.allowed(m)} | {hqweb.SHANE}
    subs = [s for s in hq.push.st["subs"].values() if only is None or s["uid"] in only]
    return only, len(subs), len({s["uid"] for s in subs})


def sends_today() -> list[float]:
    import json
    try:
        ts = json.loads(NOTIFY_FILE.read_text())
    except (OSError, ValueError):
        ts = []
    return [t for t in ts if time.time() - t < 86400]


def notify_info(hq) -> dict:
    _, devices, people = push_reach(hq)
    import hqweb
    mine = sum(1 for s in hq.push.st["subs"].values() if s["uid"] == hqweb.SHANE)
    return {"devices": devices, "people": people, "mine": mine, "left": max(0, NOTIFY_MAX - len(sends_today())),
            "pages": [{"url": k, "label": v} for k, v in PAGES.items()]}


async def post(hq, request):
    """POST /api/v2/<what>: actions only the new app has."""
    import json
    import hqweb
    me = request["m"]
    if request.headers.get("X-HQ") != "1" or not may_see(me):
        raise web.HTTPForbidden()
    what = request.match_info["what"]
    try:
        data = await request.json()
    except ValueError:
        data = {}
    if what in ("notify-test", "notify-all"):
        if me.id != hqweb.SHANE:
            raise web.HTTPForbidden()
        title, body, url = str(data.get("title", "")).strip()[:60], str(data.get("body", "")).strip()[:180], str(data.get("url", "/v2/"))
        if not title or not body:
            return web.json_response({"text": "Add a title and a message"}, status=400)
        if url not in PAGES:
            url = "/v2/"
        if what == "notify-test":
            eps = [ep for ep, s in hq.push.st["subs"].items() if s["uid"] == me.id]
            if not eps:
                return web.json_response({"text": "Turn notifications on (Me tab) on this device first"}, status=400)
            ok = sum([await hq.push.test(ep, title, body, url) for ep in eps])
            return web.json_response({"text": f"Test sent to your {ok} device{'s' if ok != 1 else ''}" if ok else "Couldn't reach your devices"},
                                     status=200 if ok else 502)
        done = sends_today()
        if len(done) >= NOTIFY_MAX:
            return web.json_response({"text": f"That's {NOTIFY_MAX} today already. Try again tomorrow."}, status=429)
        only, devices, people = push_reach(hq)
        NOTIFY_FILE.write_text(json.dumps(done + [time.time()]))
        sent = await hq.push.send(None, title, body, url, only=only)
        await hq.logline(hq.guild(), f"📣 {me.mention} sent a notification to everyone with the app ({sent} of {devices} devices, "
                                     f"{people} people): **{title}** · {body} · opens {PAGES[url]}")
        return web.json_response({"text": f"Sent to {sent} device{'s' if sent != 1 else ''}"})
    raise web.HTTPNotFound()


# --- rules + who to ask (step 6 idea f: the #rules card as it is, Shane 11 Dec) ---------------------------------------
RULES_CH, RULES_MSG = 000000000000000000, 000000000000000000
ROLE_ORDER = [("founder", "Founder"), ("owner", "Owner"), ("coowner", "Co-Owner"), ("higherups", "Higher Ups"), ("staff", "Staff")]


async def rules(hq) -> dict:
    """The #rules card (two embeds: server rules, rideout rules) as sections of numbered rules + the punishment ladder,
    and the staff to ask, highest role first."""
    import re
    import hqweb
    import plates
    g = hq.guild()
    sections = []
    try:
        msg = await g.get_channel(RULES_CH).fetch_message(RULES_MSG)
    except (discord.HTTPException, AttributeError):
        msg = None
    for e in (msg.embeds if msg else []):
        items = []
        for line in (e.description or "").splitlines():
            m = re.match(r"\s*(?:<a?:\w+:\d+>\s*)?\*\*(.+?)\*\*\s*(.*)", line)
            if m:
                items.append({"title": m.group(1).strip().rstrip("."), "text": hqweb.discord_plain(m.group(2), g).strip()})
        ladder, note = [], ""
        for f in e.fields:
            lines = f.value.splitlines()
            ladder = [x.strip() for x in lines[0].split("›")] if lines else []
            note = " ".join(hqweb.discord_plain(x.removeprefix("-#").strip(), g) for x in lines[1:])
        sections.append({"title": e.title or "", "rules": items, "ladder": ladder, "note": note,
                         "foot": (e.footer.text or "").split("·")[-1].strip() if e.footer else ""})
    groups = {k: [] for k, _ in ROLE_ORDER}
    for m in hq.humans():
        k = plates.role_key(m)
        if k and m.id != ALT:
            groups[k].append(m)
    staff = [{"role": lab, "people": [person(hq, m, 64) for m in sorted(groups[k], key=lambda m: name_of(m).lower())]}
             for k, lab in ROLE_ORDER if groups[k]]
    return {"sections": sections, "staff": staff}


# --- #announcements in the app (step 6 idea a) ------------------------------------------------------------------------
NEWS_CH = 000000000000000000


def discord_html(text: str, g) -> str:
    """Discord markdown as safe HTML: everything is escaped first, then only our own tags are added back.
    Headings, -# small print, lists, bold/italic/underline/strike/code, links, custom emoji (as images), mentions as names."""
    import html
    import re
    import hqweb

    def emoji(m):
        anim, name, eid = m.group(1), m.group(2), m.group(3)
        return f'<img class="emo" src="https://cdn.discordapp.com/emojis/{eid}.{"gif" if anim else "webp"}?size=48" alt=":{name}:">'

    def user(m):
        mem = g.get_member(int(m.group(1))) if g else None
        return f'<b class="men">@{html.escape(name_of(mem) if mem else "someone")}</b>'

    def role(m):
        r = g.get_role(int(m.group(1))) if g else None
        return f'<b class="men">@{html.escape(crew.base(r.name) if r else "role")}</b>'

    def chan(m):
        c = g.get_channel(int(m.group(1))) if g else None
        return f'<b class="men">#{html.escape(c.name.split("・")[-1] if c else "channel")}</b>'

    def when(m):
        t = dt.datetime.fromtimestamp(int(m.group(1)), levels.UK)
        return f"{t:%a %-d %b, %H:%M}"

    def inline(s: str) -> str:
        s = re.sub(r"&lt;(a?):(\w+):(\d+)&gt;", emoji, s)
        s = re.sub(r"&lt;@!?(\d+)&gt;", user, s)
        s = re.sub(r"&lt;@&amp;(\d+)&gt;", role, s)
        s = re.sub(r"&lt;#(\d+)&gt;", chan, s)
        s = re.sub(r"&lt;t:(\d+)(?::\w)?&gt;", when, s)
        s = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
        s = re.sub(r"(?<![\"'>=])(https://[^\s<]+)", r'<a href="\1" target="_blank" rel="noopener">\1</a>', s)
        s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"__(.+?)__", r"<u>\1</u>", s)
        s = re.sub(r"~~(.+?)~~", r"<s>\1</s>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", s)
        return s

    out, items = [], []
    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>")
            items.clear()
    for raw in html.escape(text or "", quote=True).splitlines():
        line = raw.strip()
        m = re.match(r"^\s*[-*] (.+)", raw)
        if m and not line.startswith("-# "):
            items.append(inline(m.group(1)))
            continue
        flush()
        if not line or line.strip("[]") in ("@everyone", "@here"):   # a ping on its own line means nothing in the app
            continue
        h = re.match(r"^(#{1,3}) (.+)", line)
        if h:
            out.append(f"<h{len(h.group(1)) + 2}>{inline(h.group(2))}</h{len(h.group(1)) + 2}>")
        elif line.startswith("-# "):
            out.append(f'<p class="small">{inline(line[3:])}</p>')
        elif line.startswith("&gt; "):
            out.append(f"<blockquote>{inline(line[5:])}</blockquote>")
        else:
            out.append(f"<p>{inline(line)}</p>")
    flush()
    return "".join(out)


async def news(hq, n: int = 15) -> list[dict]:
    """The newest #announcements posts as cards: text (as safe HTML), first picture, poll results, who and when."""
    g = hq.guild()
    ch = g.get_channel(NEWS_CH) if g else None
    if not ch:
        return []
    out, now = [], dt.datetime.now(levels.UK)
    async for m in ch.history(limit=n):
        body = discord_html(m.content, g)
        img = next((a.url for a in m.attachments if (a.content_type or "").startswith("image/")), None)
        for e in m.embeds:
            if e.title:
                body += f"<h4>{discord_html(e.title, g)[3:-4]}</h4>"
            if e.description:
                body += discord_html(e.description, g)
            img = img or (e.image.url if e.image else None) or (e.thumbnail.url if e.thumbnail else None)
        poll = None
        if m.poll:
            total = m.poll.total_votes or 0
            poll = {"q": m.poll.question if isinstance(m.poll.question, str) else str(m.poll.question),
                    "answers": [{"text": a.text or "", "votes": a.vote_count, "pct": round(100 * a.vote_count / total) if total else 0}
                                for a in m.poll.answers],
                    "total": total, "done": m.poll.is_finalised()}
        if not body and not img and not poll:
            continue
        t = m.created_at.astimezone(levels.UK)
        days = (now.date() - t.date()).days
        when = "Today" if days == 0 else "Yesterday" if days == 1 else f"{t:%a %-d %b}"
        who = m.author if isinstance(m.author, discord.Member) else g.get_member(m.author.id)
        if who and who.bot:   # the bot posts for Shane (announce.py): credit the people, not the bot
            who = None
        out.append({"id": str(m.id), "when": f"{when} · {t:%H:%M}", "t": m.created_at.timestamp(),
                    "by": person(hq, who, 64) if who else None, "html": body, "img": img, "poll": poll,
                    "jump": m.jump_url})
    return out


# --- #main-chat peek on Home (step 6 idea j): read-only, only if Verified can see the channel ---------------------------
CHAT_CH = 000000000000000000


async def chat_peek(hq, n: int = 4) -> dict | None:
    g = hq.guild()
    ch = g.get_channel(CHAT_CH) if g else None
    verified = discord.utils.get(g.roles, name="Verified") if g else None
    if not ch or not verified or not ch.permissions_for(verified).view_channel:
        return None
    rows = []
    async for m in ch.history(limit=30):
        if m.author.bot or m.type not in (discord.MessageType.default, discord.MessageType.reply):
            continue
        who = m.author if isinstance(m.author, discord.Member) else g.get_member(m.author.id)
        if not who:
            continue
        body = discord_html(m.content, g)
        pic = next((a.url for a in m.attachments if (a.content_type or "").startswith("image/")), None)
        gif = next((e for e in m.embeds if e.type in ("gifv", "image") and e.thumbnail and e.thumbnail.url), None)
        if gif and m.content.strip() == (gif.url or "").strip():   # just a GIF link (Tenor, Klipy...): show the GIF's picture
            body, pic = "", pic or gif.thumbnail.proxy_url or gif.thumbnail.url
        if not body and not pic:
            body = '<p class="small">sent a file</p>'  if m.attachments else ('<p class="small">sent a sticker</p>' if m.stickers else "")
        if not body and not pic:
            continue
        t = m.created_at.astimezone(levels.UK)
        rows.append({"id": str(m.id), "by": person(hq, who, 64), "html": body, "img": pic,
                     "when": f"{t:%H:%M}" if t.date() == dt.datetime.now(levels.UK).date() else f"{t:%a %H:%M}"})
        if len(rows) >= n:
            break
    return {"rows": list(reversed(rows)), "url": f"https://discord.com/channels/{g.id}/{ch.id}"}
