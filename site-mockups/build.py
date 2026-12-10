"""DPGS HQ website mock-ups v3: professional pass (Inter, line icons, neutral surfaces, pink only for actions,
crew ranks as chips in their real role colours)."""
import json, html, time, datetime as dt, sys
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot")
import levels

D = json.load(open("data.json"))
M = {m["id"]: m for m in D["members"]}
SHANE = "000000000000000000"
ME = M[SHANE]
BOT = "/home/shanerunham/homelab/inspect-bot"
HERE = "/tmp/claude-1000/s/002406404609/scratchpad/site"
ICON = f"file://{BOT}/assets/server_icon.png"
esc = html.escape
week_top = sorted(D["members"], key=lambda m: -m["week"])
all_top = sorted(D["members"], key=lambda m: -m["xp"])
in_vc = [m["id"] for m in week_top[:4]]
now = time.time()
SINCE = dt.date.fromisoformat(json.load(open(f"{BOT}/activity.json"))["since"][:10]).strftime("%-d %b")

# Lucide-style line icons (24 box, stroke)
I = {
 "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
 "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
 "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
 "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
 "play": '<path d="M7 4.5v15l12-7.5z" fill="currentColor"/>',
 "chev": '<path d="m9 18 6-6-6-6"/>',
 "share": '<path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="m16 6-4-4-4 4"/><path d="M12 2v13"/>',
 "cal": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
 "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
 "plate": '<rect width="20" height="12" x="2" y="6" rx="2"/><path d="M6 10h.01"/><path d="M18 10h.01"/><path d="M8 14h8"/>',
 "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
 "bell": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
 "pen": '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/>',
 "back": '<path d="m15 18-6-6 6-6"/>',
 "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
 "key": '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4L19 4"/><path d="m21 2-9.6 9.6"/><circle cx="7.5" cy="15.5" r="5.5"/>',
 "minus": '<path d="M5 12h14"/>', "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
 "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
}
def ic(name, size=20, cls=""):
    return (f'<svg class="i {cls}" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{I[name]}</svg>')

RANK = {"⭐ Elite Rider": ("Elite", "#ff999e"), "Certi Rider": ("Certi", "#3da9ff"), "🌱 Prospect": ("Prospect", "#beff0c")}
def chip(m):
    if m["crew"] in RANK:
        label, col = RANK[m["crew"]]
    elif m["new"]:
        label, col = "New Rider", "#a1a1aa"
    else:
        return '<span class="chip">Member</span>'
    return f'<span class="chip" style="--c:{col}"><i></i>{label}</span>'
def badge_txt(m): return esc(levels.bare(m["badge"])) if m["badge"] else "No badge yet"
def av(m, s=40): return f'<img class="av" style="width:{s}px;height:{s}px" src="{m["avatar"]}">'
def plate(m): return f'<img class="plate" src="file://{BOT}/plates_cache/{m["id"]}.png">' if m["plate"] else '<span class="t3 sm">No plate yet</span>'
def num(n): return f"{n:,}"

CSS = f"""
@font-face {{ font-family: Inter; src: url(file://{HERE}/fonts/InterVariable.ttf); font-weight: 100 900; }}
html {{ zoom:2; }}
body.tall {{ min-height:1500px; }}
:root {{ --bg:#0a0a0d; --s1:#131317; --s2:#1b1b21; --s3:#24242c; --line:rgba(255,255,255,.07);
  --t1:#f4f4f6; --t2:#a1a1aa; --t3:#71717a; --acc:#ff2d6f; --acc-s:rgba(255,45,111,.13); --ok:#34d399; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ background:var(--bg); color:var(--t1); font:500 15px/1.45 Inter, sans-serif; width:448px; min-height:998px;
  padding-bottom:96px; font-feature-settings:"cv11","ss01","tnum"; -webkit-font-smoothing:antialiased; }}
.i {{ flex:none; display:block; }}
.top {{ display:flex; align-items:center; gap:10px; padding:14px 20px 6px; }}
.top .logo {{ width:26px; height:26px; border-radius:50%; }}
.top .brand {{ font-weight:800; font-size:15px; letter-spacing:.02em; }}
.top .brand b {{ color:var(--acc); }}
.top .me {{ margin-left:auto; width:32px; height:32px; border-radius:50%; }}
.title {{ padding:10px 20px 4px; font-size:30px; font-weight:750; letter-spacing:-.025em; }}
.subtitle {{ padding:0 20px 8px; color:var(--t2); font-size:14px; }}
main {{ padding:8px 16px; display:flex; flex-direction:column; gap:24px; }}
section {{ display:flex; flex-direction:column; gap:10px; }}
.sh {{ display:flex; align-items:baseline; justify-content:space-between; padding:0 4px; }}
.sh h3 {{ font-size:13px; font-weight:650; letter-spacing:.06em; text-transform:uppercase; color:var(--t3); }}
.sh a {{ color:var(--acc); font-size:14px; font-weight:600; display:flex; align-items:center; gap:2px; }}
.card {{ background:var(--s1); border:1px solid var(--line); border-radius:16px; }}
.pad {{ padding:16px; }}
.row {{ display:flex; align-items:center; gap:12px; }}
.list .row {{ padding:11px 16px; position:relative; }}
.list .row + .row::before {{ content:""; position:absolute; top:0; left:64px; right:16px; height:1px; background:var(--line); }}
.av {{ border-radius:50%; object-fit:cover; background:var(--s3); flex:none; }}
.nm {{ font-weight:600; font-size:15px; line-height:1.25; }}
.t2 {{ color:var(--t2); }} .t3 {{ color:var(--t3); }} .sm {{ font-size:13px; }}
.meta {{ color:var(--t2); font-size:13px; display:flex; align-items:center; gap:6px; margin-top:2px; }}
.r {{ margin-left:auto; text-align:right; }}
.chip {{ --c:#71717a; display:inline-flex; align-items:center; gap:5px; font-size:12px; font-weight:600; padding:2px 8px 2px 7px;
  border-radius:99px; color:var(--c); background:color-mix(in srgb, var(--c) 14%, transparent); white-space:nowrap; }}
.chip i {{ width:6px; height:6px; border-radius:50%; background:var(--c); }}
.stat {{ font-size:34px; font-weight:750; letter-spacing:-.03em; line-height:1.05; }}
.lbl {{ font-size:13px; color:var(--t2); font-weight:500; }}
.btn {{ display:inline-flex; align-items:center; justify-content:center; gap:7px; height:44px; padding:0 18px; border-radius:12px;
  font-weight:650; font-size:15px; background:var(--acc); color:#fff; }}
.btn.sec {{ background:var(--s3); color:var(--t1); }}
.btn.sm {{ height:36px; padding:0 14px; font-size:14px; border-radius:10px; }}
.live {{ display:inline-flex; align-items:center; gap:6px; color:var(--ok); font-size:13px; font-weight:600; }}
.live i {{ width:7px; height:7px; border-radius:50%; background:var(--ok); box-shadow:0 0 0 3px rgba(52,211,153,.18); }}
.bar {{ height:6px; border-radius:99px; background:var(--s3); overflow:hidden; }}
.bar i {{ display:block; height:100%; border-radius:99px; background:var(--acc); }}
.pos {{ width:20px; text-align:center; font-weight:700; color:var(--t3); font-size:15px; flex:none; }}
.pos.p1 {{ color:#f5c542; }} .pos.p2 {{ color:#c9cbd3; }} .pos.p3 {{ color:#d0905a; }}
.you {{ background:var(--acc-s); }}
.xp {{ font-weight:650; font-size:15px; white-space:nowrap; }}
.xp span {{ color:var(--t3); font-weight:500; font-size:13px; margin-left:3px; }}
.grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
.seg {{ display:flex; background:var(--s1); border:1px solid var(--line); border-radius:12px; padding:3px; }}
.seg span {{ flex:1; text-align:center; height:34px; line-height:34px; border-radius:9px; font-weight:600; color:var(--t2); font-size:14px; }}
.seg span.on {{ background:var(--s3); color:var(--t1); }}
.plate {{ height:32px; border-radius:3px; flex:none; display:block; }}
.empty {{ display:flex; gap:14px; align-items:flex-start; padding:16px; }}
.iconbox {{ width:40px; height:40px; border-radius:12px; background:var(--s3); color:var(--t2); display:grid; place-items:center; flex:none; }}
.more {{ display:flex; justify-content:center; align-items:center; gap:2px; padding:12px; border-top:1px solid var(--line); color:var(--acc); font-weight:600; font-size:14px; }}
.vch {{ display:flex; align-items:center; gap:8px; padding:14px 16px 4px; color:var(--t2); font-size:13px; font-weight:600; }}
.vch .r {{ color:var(--t3); font-weight:500; }}
.pos.p1, .pos.p2, .pos.p3 {{ width:24px; height:24px; line-height:24px; border-radius:50%; font-size:13px; }}
.pos.p1 {{ background:rgba(245,197,66,.16); }} .pos.p2 {{ background:rgba(201,203,211,.14); }} .pos.p3 {{ background:rgba(208,144,90,.16); }}
.upd {{ padding:0 20px; color:var(--t3); font-size:12.5px; display:flex; align-items:center; gap:6px; margin-top:-2px; }}
.ibtn {{ height:32px; padding:0 12px; border-radius:9px; background:var(--s3); color:var(--t1); font-size:13px; font-weight:600; display:inline-flex; align-items:center; gap:6px; }}
.feat {{ display:flex; align-items:center; gap:14px; text-align:left; padding:12px 0; }}
.feat + .feat {{ border-top:1px solid var(--line); }}
.warn {{ --c:#f5a524; }}
.opt {{ display:flex; gap:6px; flex-wrap:wrap; }}
.opt span {{ flex:1; min-width:0; text-align:center; height:38px; line-height:38px; border-radius:10px; background:var(--s2); color:var(--t2); font-weight:600; font-size:13.5px; border:1px solid var(--line); }}
.opt span.on {{ color:var(--c); border-color:var(--c); background:color-mix(in srgb, var(--c) 12%, transparent); }}
.backbar {{ display:flex; align-items:center; gap:4px; padding:14px 16px 0; color:var(--acc); font-weight:600; font-size:15px; }}
nav {{ position:fixed; bottom:0; left:0; width:448px; display:flex; background:#101014; border-top:1px solid var(--line); padding:8px 8px 18px; }}
nav a {{ flex:1; display:flex; flex-direction:column; align-items:center; gap:4px; color:var(--t3); font-size:11.5px; font-weight:600; }}
nav a .pill {{ width:56px; height:30px; border-radius:99px; display:grid; place-items:center; }}
nav a.on {{ color:var(--t1); }}
nav a.on .pill {{ background:var(--acc-s); color:var(--acc); }}
"""

ME_AV = ME['avatar']

def page(tab, title, body, sub="", upd=False, back=None):
    tabs = [("home", "home", "Home"), ("me", "user", "Me"), ("ranks", "trophy", "Ranks"), ("crew", "users", "Crew"), ("staff", "shield", "Staff")]
    nav = "".join(f'<a class="{"on" if k == tab else ""}"><span class="pill">{ic(i, 22)}</span>{l}</a>' for k, i, l in tabs)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
{f'<div class="backbar">{ic("back", 20)}{back}</div>' if back else f'<div class="top"><img class="logo" src="{ICON}"><div class="brand">DPGS <b>HQ</b></div><img class="me" src="{ME_AV}"></div>'}
<div class="title">{title}</div>{f'<div class="subtitle">{sub}</div>' if sub else ''}{f'<div class="upd">{ic("clock", 13)}Updated just now</div>' if upd else ''}
<main>{body}</main><nav>{nav}</nav></body></html>"""

# ---------------- home
_h = dt.datetime.now().hour
greet = 'Good morning' if 5 <= _h < 12 else 'Good afternoon' if _h < 18 else 'Good evening'
vc_rows = "".join(f'<div class="row">{av(M[i], 36)}<div><div class="nm">{esc(M[i]["name"])}</div><div class="meta">{chip(M[i])}<span>Level {M[i]["level"]}</span></div></div></div>' for i in in_vc)
top3 = "".join(f'<div class="row"><span class="pos p{n}">{n}</span>{av(m, 32)}<div class="nm">{esc(m["name"])}</div><div class="r xp">{num(m["week"])}<span>XP</span></div></div>' for n, m in enumerate(week_top[:3], 1))
home = page("home", "Home", f"""
<div class="card pad row">
  <div><div class="lbl">Playing BLS right now</div><div class="stat">80</div></div>
  <a class="btn sm r">{ic("play", 16)}Play BLS</a>
</div>
<section><div class="sh"><h3>In voice</h3><span class="live"><i></i>Live</span></div>
<div class="card list">
  <div class="vch">{ic("mic", 16)}Main VC<span class="r">{len(in_vc)} in</span></div>{vc_rows}
  <div class="vch" style="padding:12px 16px 14px;border-top:1px solid var(--line);margin-top:4px">{ic("mic", 16)}Rideout VC<span class="r">Empty</span></div>
</div></section>
<section><div class="sh"><h3>Next rideout</h3></div>
<div class="card empty"><div class="iconbox">{ic("cal", 20)}</div><div><div class="nm">No rides planned yet</div>
<div class="t2 sm" style="margin-top:2px">Planned rides appear here with a reminder. Turn on Rideouts pings so you never miss one.</div></div></div></section>
<section><div class="sh"><h3>Top this week</h3><a>Leaderboard{ic("chev", 16)}</a></div><div class="card list">{top3}</div></section>
""", sub=f"{greet}, TopDog69", upd=True)

# ---------------- me
lv, into, need = ME["level"], ME["into"], ME["need"]
pct = int(100 * into / need) if need else 0
nxt = next(((l, n) for l, n in levels.BADGES_NEW if l > lv), None)
pos = [m["id"] for m in all_top].index(SHANE) + 1
wpos = [m["id"] for m in week_top].index(SHANE) + 1
me = page("me", "Your profile", f"""
<div class="card" style="overflow:hidden;padding:0;position:relative"><img src="rider_me.png" style="width:100%;display:block"></div>
<div class="grid2"><a class="btn">{ic("share", 18)}Share card</a><a class="btn sec">{ic("pen", 18)}Edit plate</a></div>
<section><div class="sh"><h3>Progress</h3></div>
<div class="card pad">
  <div class="row"><div class="nm">Level {lv}</div><div class="r t2 sm">{num(need - into)} XP to level {lv + 1}</div></div>
  <div class="bar" style="margin:12px 0 16px"><i style="width:{pct}%"></i></div>
  <div class="row"><div class="iconbox" style="font-size:20px">{nxt[1].split(" ")[0] if nxt else "🐐"}</div><div><div class="nm">{esc(levels.bare(nxt[1])) if nxt else "Every badge earned"}</div>
  <div class="t2 sm">{f"Next badge at level {nxt[0]}" if nxt else "Top of the ladder"}</div></div></div>
</div></section>
<div class="grid2">
  <div class="card pad"><div class="lbl">This week</div><div class="stat">{num(ME["week"])}</div><div class="t3 sm">XP · #{wpos} in DPGS</div></div>
  <div class="card pad"><div class="lbl">All time</div><div class="stat">{num(ME["xp"])}</div><div class="t3 sm">XP · #{pos} in DPGS</div></div>
</div>
""", sub=f"Elite Rider · {badge_txt(ME)}")

# ---------------- ranks
rows = "".join(f'<div class="row{" you" if m["id"] == SHANE else ""}"><span class="pos{" p" + str(n) if n <= 3 else ""}">{n}</span>{av(m, 36)}<div><div class="nm">{esc(m["name"])}</div><div class="meta">Level {m["level"]} · {badge_txt(m)}</div></div><div class="r xp">{num(m["week"])}<span>XP</span></div></div>' for n, m in enumerate(week_top[:10], 1))
ranks = page("ranks", "Leaderboard", f"""
<div class="seg"><span class="on">This week</span><span>All time</span></div>
<div class="card list">{rows}</div>
<div class="t3 sm" style="text-align:center">Resets Sundays at 7pm · You're #{wpos} this week</div>
""", sub="Chat, voice and clips in #media all earn XP")

# ---------------- crew
groups = [("Elite Riders", "⭐ Elite Rider"), ("Certi Riders", "Certi Rider"), ("Prospects", "🌱 Prospect")]
crew_html = ""
for title, key in groups:
    ms = sorted([m for m in D["members"] if m["crew"] == key], key=lambda m: -m["xp"])
    col = RANK[key][1]
    rws = "".join(f'<div class="row">{av(m, 36)}<div><div class="nm">{esc(m["name"])}</div><div class="meta">Level {m["level"]}{" · " + esc(m["tenure"].replace("📅", "").strip()) if m["tenure"] else ""}</div></div><div class="r">{plate(m)}</div></div>' for m in ms[:5])
    more = f'<a class="more">Show all {len(ms)}{ic("chev", 16)}</a>' if len(ms) > 5 else ""
    crew_html += f'<section><div class="sh"><h3 style="display:flex;align-items:center;gap:8px"><span style="width:8px;height:8px;border-radius:50%;background:{col}"></span>{title} · {len(ms)}</h3></div><div class="card list">{rws or "<div class=row><span class=t3>Nobody yet</span></div>"}{more}</div></section>'
n_crew = sum(1 for m in D["members"] if m["crew"])
crewp = page("crew", "The crew", f'<div class="seg"><span class="on">Crew</span><span>Everyone</span></div>{crew_html}', sub=f"{n_crew} riders in the crew · {len(D['members'])} in the server")

# ---------------- staff
newr = [m for m in D["members"] if m["new"] and not m["crew"]]
def days(m):
    if not m["seen"]:
        return f"Not since {SINCE}"
    return f'{int((now - dt.datetime.fromisoformat(m["seen"]).timestamp()) // 86400)} days'
quiet = sorted([m for m in D["members"] if not m["seen"] or (now - dt.datetime.fromisoformat(m["seen"]).timestamp()) > 14 * 86400], key=lambda m: m["seen"] or "")
cc = D["crew_count"] or 0
qrows = "".join(f'<div class="row">{av(m, 36)}<div><div class="nm">{esc(m["name"])}</div><div class="meta">{chip(m)}</div></div><div class="r t2 sm">{days(m)}</div></div>' for m in quiet[:5])
never = [m for m in quiet if not m["seen"]]
dated = [m for m in quiet if m["seen"]]
nudge = f'<span class="ibtn r">{ic("send", 14)}Nudge</span>'
qrows = "".join(f'<div class="row">{av(m, 36)}<div><div class="nm">{esc(m["name"])}</div><div class="meta">{chip(m)}{f"<span>{days(m)}</span>" if m["seen"] else ""}</div></div>{nudge}</div>' for m in (dated + never)[:5])
tryouts = "".join(f'<div class="row">{av(m, 36)}<div class="nm">{esc(m["name"])}</div><span class="ibtn r">Crew rank</span></div>' for m in newr[:5])
staff = page("staff", "Staff", f"""
<div class="card pad">
  <div class="row"><div><div class="lbl">In-game crew</div><div class="stat">{cc}<span class="t3" style="font-size:18px;font-weight:600"> / 50</span></div></div>
  <div class="r row" style="gap:8px"><span class="ibtn">{ic("minus", 16)}</span><span class="ibtn">{ic("plus", 16)}</span></div></div>
  <div class="bar" style="margin-top:14px"><i style="width:{cc * 2}%;background:#f5a524"></i></div>
  <div class="t3 sm" style="margin-top:8px">{50 - cc} spots left · goes up by itself when someone passes a tryout</div>
</div>
<section><div class="sh"><h3>Tryouts to do</h3>{f'<span class="chip warn">{len(newr)} waiting</span>' if newr else ''}</div>
<div class="card list">{tryouts or '<div class="row t2 sm">Nobody waiting. New members show up here when they verify.</div>'}</div></section>
<section><div class="sh"><h3>Night watch</h3></div>
<div class="card empty"><div class="iconbox">{ic("moon", 20)}</div><div style="flex:1"><div class="row"><div class="nm">Dry run</div><span class="chip r" style="--c:#ff2d6f">Live Sat 12 Dec</span></div>
<div class="t2 sm" style="margin-top:2px">Nothing caught overnight. Alerts go to Shane's DMs with Ban, Kick, Time out and Let off.</div></div></div></section>
<section><div class="sh"><h3>Quiet members · {len(quiet)}</h3><a>See all{ic("chev", 16)}</a></div>
<div class="t2 sm" style="padding:0 4px">{len(never)} not seen since tracking began on {SINCE}. Nudge sends them a friendly DM.</div>
<div class="card list">{qrows}</div></section>
""", sub="Only staff see this tab", upd=True)

# ---------------- member profile (tap anyone), staff controls at the bottom
P = M[[m["id"] for m in week_top][1]]
ppos = [m["id"] for m in all_top].index(P["id"]) + 1
pw = [m["id"] for m in week_top].index(P["id"]) + 1
cur = P["crew"]
opts = [("Not in crew", None, "#a1a1aa"), ("Prospect", "🌱 Prospect", "#beff0c"), ("Certi", "Certi Rider", "#3da9ff"), ("Elite", "⭐ Elite Rider", "#ff999e")]
optrow = "".join(f'<span class="{"on" if key == cur else ""}" style="--c:{c}">{lab}</span>' for lab, key, c in opts)
profile = page("crew", esc(P["name"]), f"""
<div class="card" style="overflow:hidden;padding:0"><img src="rider_other.png" style="width:100%;display:block"></div>
<div class="grid2">
  <div class="card pad"><div class="lbl">This week</div><div class="stat">{num(P["week"])}</div><div class="t3 sm">XP · #{pw} in DPGS</div></div>
  <div class="card pad"><div class="lbl">All time</div><div class="stat">{num(P["xp"])}</div><div class="t3 sm">XP · #{ppos} in DPGS</div></div>
</div>
<section><div class="sh"><h3>Plate</h3></div><div class="card pad" style="display:flex;justify-content:center">{f'<img src="file://{BOT}/plates_cache/{P["id"]}.png" style="width:100%;border-radius:6px">' if P["plate"] else '<span class="t3">No plate yet</span>'}</div></section>
<section><div class="sh"><h3>Staff controls</h3><span class="t3 sm">Only staff see this</span></div>
<div class="card pad" style="display:flex;flex-direction:column;gap:14px">
  <div><div class="lbl" style="margin-bottom:8px">Crew rank</div><div class="opt">{optrow}</div></div>
  <div class="row"><div><div class="lbl">Time in the crew</div><div class="nm">{esc((P["tenure"] or "").replace("📅", "").strip() or "Under a month")}</div></div><span class="ibtn r">{ic("cal", 14)}Set start date</span></div>
  <div class="row"><div><div class="lbl">Temp Staff</div><div class="nm">Not temp staff</div></div><span class="ibtn r">{ic("key", 14)}Give for…</span></div>
  <div class="t3 sm">Every change is logged in #staff-log with your name, like the Discord menus.</div>
</div></section>
""", sub=f'{chip(P)} <span style="margin-left:6px">Level {P["level"]} · {badge_txt(P)}</span>', back="Crew")

# ---------------- login
login = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}
body {{ display:flex; flex-direction:column; justify-content:flex-end; padding:0 24px 56px; min-height:998px;
  background: radial-gradient(120% 60% at 50% 22%, rgba(255,45,111,.18), transparent 60%), var(--bg); }}
</style></head><body>
<div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:20px;text-align:center">
  <img src="{ICON}" style="width:112px;height:112px;border-radius:50%">
  <div><div style="font-size:34px;font-weight:800;letter-spacing:-.02em">DPGS <span style="color:var(--acc)">HQ</span></div>
  <div class="t2" style="margin-top:8px;font-size:16px;max-width:320px">The DPGS crew hub.</div></div>
  <div class="card" style="width:100%;padding:4px 16px;margin-top:8px">
    <div class="feat"><div class="iconbox">{ic("user", 20)}</div><div><div class="nm">Your rider card</div><div class="t2 sm">Level, badge, crew rank and plate</div></div></div>
    <div class="feat"><div class="iconbox">{ic("trophy", 20)}</div><div><div class="nm">Weekly leaderboard</div><div class="t2 sm">See where you rank this week</div></div></div>
    <div class="feat"><div class="iconbox">{ic("mic", 20)}</div><div><div class="nm">Who's in voice, live</div><div class="t2 sm">Jump in when the crew's on</div></div></div>
  </div>
</div>
<a class="btn" style="width:100%;height:52px;background:#5865f2;font-size:16px">Continue with Discord</a>
<div class="t3 sm" style="text-align:center;margin-top:14px">For verified DPGS members. We only see your Discord name, avatar and roles.</div>
<div class="sm" style="text-align:center;margin-top:18px;color:var(--t2)">Not a member yet? <span style="color:var(--acc);font-weight:600">Join the Discord</span></div>
</body></html>"""

for name, h in [("login", login), ("home", home), ("me", me), ("ranks", ranks), ("crew", crewp), ("profile", profile), ("staff", staff)]:
    open(f"{name}.html", "w").write(h)
print("built v3")
