"""One-off (Shane 2026-12-15): fill feed.json with the last DAYS days of real history, so the HQ Home activity feed
isn't empty. Crew joins from crew.json "since", plate changes from plates.json, level-ups from the bot's own
"reached level N" messages in #bot-cmds (matched to members by display name). Merges with what's already recorded,
no duplicates. Run: ~/.local/share/homelab-bot-venv/bin/python tools/feed_backfill.py [--dry]"""
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import feed  # noqa: E402
import levels  # noqa: E402

DAYS = 21
since = time.time() - DAYS * 86400
env = dict(l.split("=", 1) for l in (HERE / ".env").read_text().splitlines() if "=" in l and not l.startswith("#"))
TOKEN, GUILD = env["INSPECT_BOT_TOKEN"].strip(), env["GUILD_ID"].strip()


def api(path):
    req = urllib.request.Request("https://discord.com/api/v10" + path,
                                 headers={"Authorization": f"Bot {TOKEN}", "User-Agent": "DiscordBot (dpgs-hq, 1)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def snowflake_time(i: str) -> float:
    return ((int(i) >> 22) + 1420070400000) / 1000


events = []
crew = json.loads((HERE / "crew.json").read_text())
for uid, t in crew.get("since", {}).items():
    if t >= since:
        events.append({"t": round(t), "kind": "rank", "uid": uid, "rank": None, "joined": True})
plates = json.loads((HERE / "plates.json").read_text()).get("plates", {})
for uid, p in plates.items():
    if (p.get("changed") or 0) >= since:
        events.append({"t": round(p["changed"]), "kind": "plate", "uid": uid, "text": p.get("text"), "new": False})

members = api(f"/guilds/{GUILD}/members?limit=1000")
by_name = {}
for m in members:
    if m["user"].get("bot"):
        continue
    for n in (m.get("nick"), m["user"].get("global_name"), m["user"]["username"]):
        if n:
            by_name.setdefault(levels.plain(n), m["user"]["id"])
ch = next(c for c in api(f"/guilds/{GUILD}/channels") if c["type"] == 0 and c["name"].split("・")[-1] == levels.LEVEL_CH)
before, me = None, api("/users/@me")["id"]
pat = re.compile(r"\*\*(.+?)\*\* reached \*\*level (\d+)\*\*(?: · \*\*(.+?)\*\* unlocked)?")
missed = 0
while True:
    msgs = api(f"/channels/{ch['id']}/messages?limit=100" + (f"&before={before}" if before else ""))
    if not msgs:
        break
    for msg in msgs:
        t = snowflake_time(msg["id"])
        if t < since:
            msgs = []
            break
        hit = pat.search(msg["content"]) if msg["author"]["id"] == me else None
        if hit:
            uid = by_name.get(hit[1])
            if uid:
                events.append({"t": round(t), "kind": "level", "uid": uid, "level": int(hit[2]), "badge": hit[3]})
            else:
                missed += 1
    if not msgs:
        break
    before = msgs[-1]["id"]

have = feed.load()
key = lambda e: (e["kind"], e["uid"], e.get("level"), e["t"] // 60)
seen = {key(e) for e in have}
new = [e for e in events if key(e) not in seen]
merged = sorted(have + new, key=lambda e: e["t"])[-feed.KEEP:]
print(f"{len(new)} new events ({sum(e['kind'] == 'level' for e in new)} level-ups, {sum(e['kind'] == 'rank' for e in new)} crew joins, "
      f"{sum(e['kind'] == 'plate' for e in new)} plates); {missed} level-ups with no matching member")
if "--dry" not in sys.argv:
    tmp = feed.FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(merged))
    tmp.replace(feed.FILE)
    print("written", feed.FILE)
