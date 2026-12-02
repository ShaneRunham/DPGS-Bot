"""One-off: plates launch (Shane, 2026-12-02 15:00). Run by a transient systemd timer; safe to run once."""
import json, subprocess, sys, time, urllib.request, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards

HERE = Path(__file__).resolve().parent
env = dict(l.strip().split("=", 1) for l in open(HERE / ".env") if "=" in l and not l.startswith("#"))
TOKEN, G = env["INSPECT_BOT_TOKEN"].strip('"'), env["GUILD_ID"].strip('"')
SHANE, WALL, VERIFIED = "000000000000000000", "000000000000000000", "000000000000000000"
ANN, HOOK_ID = "000000000000000000", "000000000000000000"
MAP_CH, MAP_MSG = "000000000000000000", "000000000000000000"
H = {"Authorization": "Bot " + TOKEN, "User-Agent": "DiscordBot (dpgs, 1)"}
report = []


def api(m, p, body=None, ctype="application/json", auth=True, data=None):
    hd = dict(H) if auth else {"User-Agent": "DiscordBot (dpgs, 1)"}
    hd["Content-Type"] = ctype
    r = urllib.request.Request("https://discord.com/api/v10" + p, method=m, headers=hd,
                               data=data if data is not None else (json.dumps(body).encode() if body is not None else None))
    out = urllib.request.urlopen(r).read()
    return json.loads(out) if out else None


def step(name, fn):
    try:
        fn(); report.append(f"✅ {name}")
    except Exception as e:
        report.append(f"❌ {name}: {e}")


def open_plates():
    subprocess.run(["systemctl", "--user", "stop", "inspect-bot"], check=True)
    f = HERE / "plates.json"; d = json.loads(f.read_text()); d["access"] = "everyone"; f.write_text(json.dumps(d, indent=1))
    subprocess.run(["systemctl", "--user", "start", "inspect-bot"], check=True)
    time.sleep(12)


def show_wall():
    deny = 2048 | 64 | 34359738368 | 68719476736 | 274877906944
    api("PUT", f"/channels/{WALL}/permissions/{VERIFIED}", {"type": 0, "allow": str(1024 | 65536), "deny": str(deny)})


def announce():
    m = api("GET", f"/guilds/{G}/members/{SHANE}")
    u = m["user"]
    name = (m.get("nick") or u.get("global_name") or u["username"])[:80]
    av = (f"https://cdn.discordapp.com/guilds/{G}/users/{SHANE}/avatars/{m['avatar']}.png?size=256" if m.get("avatar")
          else f"https://cdn.discordapp.com/avatars/{SHANE}/{u['avatar']}.png?size=256")
    hook = next(w for w in api("GET", f"/channels/{ANN}/webhooks") if w["id"] == HOOK_ID)
    payload = {"content": (HERE / "plates-launch-texts.md").read_text().strip(), "username": name, "avatar_url": av,
               "allowed_mentions": {"parse": ["everyone"]}, "attachments": [{"id": 0, "filename": "plates.jpg"}]}
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\nContent-Type: application/json\r\n\r\n".encode()
            + json.dumps(payload).encode() + b"\r\n"
            + f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"plates.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode()
            + (HERE / "assets" / "plates-announce.jpg").read_bytes() + f"\r\n--{b}--\r\n".encode())
    msg = api("POST", f"/webhooks/{HOOK_ID}/{hook['token']}?wait=true", ctype=f"multipart/form-data; boundary={b}", auth=False, data=body)
    report.append(f"   https://discord.com/channels/{G}/{ANN}/{msg['id']}")


def server_map():
    chs = api("GET", f"/guilds/{G}/channels")
    key = lambda c: c["name"].split("・")[-1].lower()
    fields = []
    loose = [c for c in sorted(chs, key=lambda c: c["position"]) if c["type"] == 0 and not c.get("parent_id") and key(c) in cards.MAP]
    if loose:
        fields.append(("Keep out", "\n".join(f"<#{c['id']}> {cards.MAP[key(c)]}" for c in loose), False))
    for cat in sorted([c for c in chs if c["type"] == 4], key=lambda c: c["position"]):
        kids = sorted([c for c in chs if c.get("parent_id") == cat["id"]], key=lambda c: (c["type"] == 2, c["position"]))
        rows = [f"<#{c['id']}> {cards.MAP[key(c)]}" for c in kids if key(c) in cards.MAP]
        if rows:
            fields.append((cat["name"].strip("━ ").title().replace("Dpgs Hq", "DPGS HQ"), "\n".join(rows), False))
    e = cards.house(cards.PINK, "🗺️ SERVER MAP", "Where everything is", "New here, or lost? Tap any channel to jump to it.",
                    fields, footer="DPGS · Staff channels are private").to_dict()
    old = api("GET", f"/channels/{MAP_CH}/messages/{MAP_MSG}")
    embeds = [e if (x.get("author") or {}).get("name", "").endswith("SERVER MAP") else x for x in old["embeds"]]
    api("PATCH", f"/channels/{MAP_CH}/messages/{MAP_MSG}", {"embeds": embeds})


if __name__ == "__main__":
    step("Plates open to everyone", open_plates)
    step("Plate wall visible to members", show_wall)
    step("Announcement posted (as you, @everyone)", announce)
    step("Server map updated", server_map)
    dm = api("POST", "/users/@me/channels", {"recipient_id": SHANE})
    api("POST", f"/channels/{dm['id']}/messages", {"content": "🚀 **Plates launch report**\n" + "\n".join(report), "allowed_mentions": {"parse": []}})
    (HERE / "plates_launch.done").write_text("\n".join(report))
    print("\n".join(report))
