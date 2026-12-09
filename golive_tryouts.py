"""One-off: tryouts launch (Shane, Wed 9 Dec 2026). Run by transient systemd timers; each step is safe to run once.

  golive_tryouts.py switch [--dry-run]   16:00  channel layout, open #tryouts to 🆕 New Rider + staff, TRYOUTS=on,
                                                server map, commands card in #bot-cmds, then a report DM to Shane
  golive_tryouts.py announce [--dry-run] 17:00  the tryouts announcement as Shane (only if switch worked)
  golive_tryouts.py ads [--dry-run]      17:55  both BLS adverts with the invite, DMed to Shane to copy
The staff message + guide were posted by hand the night before.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plates_launch as L  # noqa: E402  (REST helper, server map)
import staffguide  # noqa: E402

HERE = Path(__file__).resolve().parent
FLAG = HERE / "golive_tryouts.ok"
INVITE = "https://discord.gg/Bk5pVtDrnp"
ALT, SHANE = "000000000000000000", str(L.SHANE)
VIEW, SEND, HIST = 1 << 10, 1 << 11, 1 << 16
DRY = "--dry-run" in sys.argv
report = []

# Approved layout (Shane, 2026-12-08). Channels are matched by the name after "・".
LAYOUT = {
    None: ["trap", "BLS"],
    "START HERE": ["rules", "verification", "roles", "help-desk", "arrivals"],
    "DPGS HQ": ["announcements", "bike-life-news", "giveaways", "activity-check", "suggestions"],
    "HANGOUT": ["main-chat", "media", "gta-vi-chat", "wall-of-shame", "bot-cmds", "Main VC"],
    "RIDES": ["tryouts", "rideouts", "battles", "plate-wall", "clothing-templates", "Rideout VC", "Tryout VC"],
}


def step(name, fn):
    try:
        out = fn()
        report.append(f"✅ {name}" + (f": {out}" if out else ""))
        return True
    except Exception as e:
        report.append(f"❌ {name}: {e}")
        return False


def key(c):
    return c["name"].split("・")[-1].strip().lower()


def find(chs, name):
    n = name.lower()
    hits = [c for c in chs if key(c) == n or (n == "bls" and c["type"] == 2 and key(c).startswith("bls"))]   # the player-count VC
    if len(hits) != 1:
        raise RuntimeError(f"expected one channel '{name}', found {len(hits)}")
    return hits[0]


def layout():
    chs = L.api("GET", f"/guilds/{L.G}/channels")
    cats = {c["name"].strip("━ ").split(" ", 1)[-1].strip(): c for c in chs if c["type"] == 4}
    moves, order = [], []
    for cat, names in LAYOUT.items():
        parent = cats[cat]["id"] if cat else None
        for n in names:
            c = find(chs, n)
            if c.get("parent_id") != parent:
                moves.append((c, parent, cat))
            order.append(c)
    if DRY:
        return ("would move " + (", ".join(f"{c['name']} → {cat}" for c, _, cat in moves) or "nothing") +
                "; order " + " · ".join(c["name"] for c in order))
    for c, parent, _ in moves:   # Discord takes one parent change per call
        L.api("PATCH", f"/channels/{c['id']}", {"parent_id": parent, "lock_permissions": False})
    # positions: keep every other channel where it is, just reorder the ones in LAYOUT among themselves
    text = [c for c in order if c["type"] != 2]
    voice = [c for c in order if c["type"] == 2]
    body = []
    for group in (text, voice):
        slots = sorted(c["position"] for c in group)
        body += [{"id": c["id"], "position": p} for c, p in zip(group, slots)]
    L.api("PATCH", f"/guilds/{L.G}/channels", body)
    return f"moved {len(moves)} ({', '.join(c['name'] for c, _, _ in moves) or 'none'}), reordered {len(body)}"


def open_tryouts():
    chs = L.api("GET", f"/guilds/{L.G}/channels")
    ch = find(chs, "tryouts")
    roles = {r["name"]: r["id"] for r in L.api("GET", f"/guilds/{L.G}/roles")}
    plan = [("🆕 New Rider", VIEW | HIST, SEND), ("Higher Ups", VIEW | HIST, 0), ("🔑 Temp Staff", VIEW | HIST, 0)]
    if DRY:
        return f"would let {', '.join(n for n, _, _ in plan)} see {ch['name']} (members can't type) and drop the test overwrites"
    for name, allow, deny in plan:
        L.api("PUT", f"/channels/{ch['id']}/permissions/{roles[name]}", {"type": 0, "allow": str(allow), "deny": str(deny)})
    for uid in (SHANE, ALT):   # test-only access
        try:
            L.api("DELETE", f"/channels/{ch['id']}/permissions/{uid}")
        except Exception:
            pass
    return "New Rider + staff can see it"


def switch_on():
    env = HERE / ".env"
    lines = [l for l in env.read_text().splitlines() if not l.startswith(("TRYOUTS=", "TRYOUT_TESTERS=", "TRYOUT_VC="))]
    st = json.loads((HERE / "tryouts.json").read_text())
    if DRY:
        return "would set TRYOUTS=on, drop the test settings, reset the test state and restart the bot"
    subprocess.run(["systemctl", "--user", "stop", "inspect-bot"], check=True)
    env.write_text("\n".join(lines + ["TRYOUTS=on"]) + "\n")
    keep = {"panel": st.get("panel")}   # the card already in #tryouts
    (HERE / "tryouts.json").write_text(json.dumps({"apps": {}, "events": [], "locked": None, "waitlist": [], **keep}, indent=1))
    subprocess.run(["systemctl", "--user", "start", "inspect-bot"], check=True)
    time.sleep(25)
    st = json.loads((HERE / "tryouts.json").read_text())
    if not st.get("opened_at") or not st.get("board"):
        raise RuntimeError(f"bot didn't open tryouts (opened_at={st.get('opened_at')}, board={st.get('board')})")
    return f"tryouts open; {len(st.get('known', []))} existing members remembered; board posted in staff-talk"


def server_map():
    if DRY:
        return "would redraw the server map in #rules"
    L.server_map()
    return "map redrawn"


def commands_card():
    ch = find(L.api("GET", f"/guilds/{L.G}/channels"), "bot-cmds")
    if DRY:
        return f"would post the commands card in {ch['name']}"
    L.api("POST", f"/channels/{ch['id']}/messages", {"embeds": [staffguide.commands_card().to_dict()]})
    return "posted"


def staff_post():
    """Midnight 8→9 Dec: the staff message (@everyone = everyone who can see staff-talk), then the staff guide."""
    ch = find(L.api("GET", f"/guilds/{L.G}/channels"), "staff-talk")
    text = (HERE / "staff-message-tryouts.md").read_text().strip()
    if DRY:
        return f"would post the staff message with @everyone ({len(text) + 10} chars) and the guide in {ch['name']}"
    L.api("POST", f"/channels/{ch['id']}/messages", {"content": "@everyone\n" + text, "allowed_mentions": {"parse": ["everyone"]}})
    time.sleep(1)
    g = L.api("POST", f"/channels/{ch['id']}/messages", {"embeds": [staffguide.staff_guide().to_dict()]})
    return f"posted; pin the guide: https://discord.com/channels/{L.G}/{ch['id']}/{g['id']}"


def dm_shane(text):
    dm = L.api("POST", "/users/@me/channels", {"recipient_id": SHANE})
    L.api("POST", f"/channels/{dm['id']}/messages", {"content": text[:2000], "allowed_mentions": {"parse": []}})


ANNOUNCE = """## 🏁 Tryouts are open
Know someone who rides? DPGS is recruiting.

- New riders join, verify, and press **I want to try out** in 🏁・tryouts
- Staff run **1-on-1 tryouts** in <#000000000000000000>: pass and you're in the crew as **Certi Rider**
- Bring your mates: share the invite 👉 """ + INVITE + """

-# Already in DPGS? You don't need to try out. Questions? Type /help"""

SPIN = "<a:dpgs_spin:000000000000000000>"
AD_FULL = f"""# {SPIN} DPGS is looking for riders
### UK Bike Life crew · all time zones · all skill levels

**Why ride with us**
🏍️ **Rideouts & battles**, run as real events
🎙️ **Voice chats** with our own music bot
🪪 **Your own number plate**, one of one
📈 **Levels & badges**: Stabilisers → GOAT
🤝 **Safe trading** with ranked traders
🎉 **Giveaways** and a crew that actually talks

**New to bike life?** Everyone starts on 🚲 Stabilisers.
**Already a menace?** Come prove it.

**How to join**
1️⃣ Join the server and verify
2️⃣ Hit **I want to try out** in 🏁・tryouts
3️⃣ Ride **1-on-1** for staff on your tryout day

> Not every rider makes it. Think you've got it? 🏁
{INVITE}"""
AD_SHORT = f"""## {SPIN} DPGS is looking for riders
-# UK Bike Life crew · all time zones · all skill levels

🏍️ **Rideouts & battles** · 🪪 **Your own plate**
📈 **Levels & badges** · 🤝 **Safe trades**

Join, verify, then hit **I want to try out**
for your **1-on-1 tryout** with staff 🏁

> Not every rider makes it. Think you've got it?
{INVITE}"""


def announce(ping_role: str | None):
    if not FLAG.exists() and not DRY:
        raise RuntimeError("the 16:00 switch-on didn't finish, so the announcement is held back")
    m = L.api("GET", f"/guilds/{L.G}/members/{SHANE}")
    u = m["user"]
    name = (m.get("nick") or u.get("global_name") or u["username"])[:80]
    av = (f"https://cdn.discordapp.com/guilds/{L.G}/users/{SHANE}/avatars/{m['avatar']}.png?size=256" if m.get("avatar")
          else f"https://cdn.discordapp.com/avatars/{SHANE}/{u['avatar']}.png?size=256")
    roles = {r["name"]: r["id"] for r in L.api("GET", f"/guilds/{L.G}/roles")}
    everyone = ping_role == "everyone"
    rid = roles.get(ping_role) if ping_role and not everyone else None
    content = ("@everyone\n" if everyone else f"<@&{rid}>\n" if rid else "") + ANNOUNCE
    if DRY:
        return f"would post as {name}" + (f", pinging {ping_role}" if rid or everyone else ", no ping") + f" ({len(content)} chars)"
    hook = next(w for w in L.api("GET", f"/channels/{L.ANN}/webhooks") if w["id"] == L.HOOK_ID)
    msg = L.api("POST", f"/webhooks/{L.HOOK_ID}/{hook['token']}?wait=true",
                {"content": content, "username": name, "avatar_url": av,
                 "allowed_mentions": {"parse": ["everyone"]} if everyone else {"roles": [rid] if rid else []}}, auth=False)
    return f"https://discord.com/channels/{L.G}/{L.ANN}/{msg['id']}"


def ads():
    if DRY:
        return f"would DM you the full ad ({len(AD_FULL)} chars) and the short ad ({len(AD_SHORT)} chars)"
    dm = L.api("POST", "/users/@me/channels", {"recipient_id": SHANE})
    for label, body in [("Full BLS advert (post this one) · copy below this line", AD_FULL),
                        ("Short advert for reposts in a few days · copy below this line", AD_SHORT)]:
        L.api("POST", f"/channels/{dm['id']}/messages", {"content": f"-# ⬇️ {label}", "allowed_mentions": {"parse": []}})
        time.sleep(0.6)
        L.api("POST", f"/channels/{dm['id']}/messages", {"content": body, "allowed_mentions": {"parse": []}})
        time.sleep(0.6)
    return "sent"


if __name__ == "__main__":
    what = sys.argv[1]
    tag = " (dry run: nothing changed)" if DRY else ""
    if what == "staff":
        step("Staff message + guide", staff_post)
        head = "🗣️ **Staff message**" + tag
    elif what == "switch":
        ok = all([step("Channel layout", layout), step("#tryouts opened to new riders", open_tryouts),
                  step("Tryouts switched on", switch_on)])
        step("Server map", server_map)
        step("Commands card", commands_card)
        if ok and not DRY:
            FLAG.write_text(str(time.time()))
        head = "🏁 **Tryouts switch-on**" + tag + (" went through." if ok else ": something failed, the announcement is held back.")
    elif what == "announce":
        step("Announcement", lambda: announce(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None))
        head = "📢 **Tryouts announcement**" + tag
    elif what == "ads":
        step("BLS adverts", ads)
        head = "🏍️ **Your BLS adverts are ready** below" + tag + ". Swap the first emoji for :dpgs_spin: from your picker if it pastes as text."
    print("\n".join(report))
    if not DRY:
        dm_shane(head + "\n" + "\n".join(report))
