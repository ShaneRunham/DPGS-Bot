import json, html, time, datetime as dt, sys
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot")
import levels
D = json.load(open("data.json"))
M = {m["id"]: m for m in D["members"]}
SHANE = "000000000000000000"
ME = M.get(SHANE)
BOT = "/home/shanerunham/homelab/inspect-bot"
ICON = f"file://{BOT}/assets/server_icon.png"
FONTS = "/usr/share/fonts/google-noto/"
esc = html.escape
week_top = sorted(D["members"], key=lambda m: -m["week"])
all_top = sorted(D["members"], key=lambda m: -m["xp"])
in_vc = [m["id"] for m in week_top[:4]]          # example people in Main VC (everyone was offline)

CSS = f"""
@font-face {{ font-family: Head; src: url(file://{FONTS}NotoSans-ExtraCondensedBlack.ttf); }}
@font-face {{ font-family: Body; src: url(file://{FONTS}NotoSans-Medium.ttf); font-weight: 500; }}
@font-face {{ font-family: Body; src: url(file://{FONTS}NotoSans-Bold.ttf); font-weight: 700; }}
:root {{ --bg:#0d0a10; --s1:#17111c; --s2:#221a29; --line:#2e2436; --ink:#f0e8ee; --dim:#968796; --pink:#ff286e; --amber:#ffb03c; --green:#3cdc8c; }}
html {{ zoom:2; }}
* {{ box-sizing:border-box; margin:0; padding:0; }}
body {{ background:var(--bg); color:var(--ink); font:500 15px/1.4 Body, sans-serif; width:448px; min-height:998px; padding-bottom:84px; }}
header {{ display:flex; align-items:center; gap:10px; padding:14px 16px; border-bottom:1px solid var(--line); position:sticky; top:0; background:rgba(13,10,16,.92); }}
header img.logo {{ width:30px; height:30px; border-radius:50%; }}
header .word {{ font:28px/1 Head; letter-spacing:1px; }}
header .word b {{ color:var(--pink); font-weight:inherit; }}
header .me {{ margin-left:auto; width:32px; height:32px; border-radius:50%; border:2px solid var(--pink); }}
main {{ padding:16px; display:flex; flex-direction:column; gap:14px; }}
h2 {{ font:22px/1 Head; letter-spacing:.5px; text-transform:uppercase; }}
.label {{ color:var(--dim); font-size:12px; font-weight:700; letter-spacing:1.5px; text-transform:uppercase; }}
.card {{ background:var(--s1); border:1px solid var(--line); border-radius:16px; padding:14px; }}
.row {{ display:flex; align-items:center; gap:10px; }}
.av {{ width:36px; height:36px; border-radius:50%; background:var(--s2); flex:none; object-fit:cover; }}
.av.sm {{ width:28px; height:28px; }}
.name {{ font-weight:700; }}
.muted {{ color:var(--dim); font-size:13px; }}
.pill {{ font-size:12px; font-weight:700; padding:3px 9px; border-radius:99px; background:var(--s2); color:var(--dim); white-space:nowrap; }}
.pill.live {{ background:rgba(60,220,140,.14); color:var(--green); }}
.pill.pink {{ background:rgba(255,40,110,.15); color:var(--pink); }}
.big {{ font:44px/1 Head; }}
.btn {{ display:inline-flex; align-items:center; justify-content:center; gap:8px; font-weight:700; border-radius:12px; padding:11px 16px; background:var(--pink); color:#140008; }}
.btn.ghost {{ background:var(--s2); color:var(--ink); }}
.list > .row {{ padding:9px 0; border-top:1px solid var(--line); }}
.list > .row:first-child {{ border-top:0; padding-top:2px; }}
.bar {{ height:8px; border-radius:99px; background:var(--s2); overflow:hidden; }}
.bar i {{ display:block; height:100%; background:var(--pink); border-radius:99px; }}
.rank {{ width:22px; font:20px/1 Head; color:var(--dim); text-align:center; flex:none; }}
.right {{ margin-left:auto; text-align:right; }}
.tiles {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
.tile {{ background:var(--s1); border:1px solid var(--line); border-radius:16px; padding:12px; }}
.tile .big {{ font-size:36px; margin-top:4px; }}
.seg {{ display:flex; background:var(--s1); border:1px solid var(--line); border-radius:12px; padding:3px; }}
.seg span {{ flex:1; text-align:center; padding:8px; border-radius:9px; font-weight:700; color:var(--dim); font-size:14px; }}
.seg span.on {{ background:var(--s2); color:var(--ink); }}
.plate {{ height:30px; border-radius:4px; flex:none; }}
.more {{ display:block; text-align:center; padding:10px 0 2px; color:var(--pink); font-weight:700; font-size:14px; border-top:1px solid var(--line); }}
.noplate {{ color:var(--dim); font-size:12px; }}
.xp {{ font-weight:700; white-space:nowrap; }}
.xp small {{ color:var(--dim); font-weight:500; font-size:12px; margin-left:3px; }}
.btns {{ display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
.rank.g1 {{ color:#ffc83c; }} .rank.g2 {{ color:#c8c8d2; }} .rank.g3 {{ color:#d98c4a; }}
.link {{ color:var(--pink); font-weight:700; font-size:14px; }}
.sub {{ display:flex; align-items:center; gap:10px; padding-top:12px; margin-top:6px; border-top:1px solid var(--line); }}
.you {{ background:rgba(255,40,110,.08); border-radius:10px; margin:0 -8px; padding-left:8px !important; padding-right:8px !important; }}
nav {{ position:fixed; bottom:0; left:0; width:448px; display:flex; background:#17111c; border-top:1px solid var(--line); padding:8px 6px 14px; }}
nav a {{ flex:1; text-align:center; color:var(--dim); font-size:11px; font-weight:700; text-decoration:none; letter-spacing:.3px; }}
nav a .ic {{ display:block; font-size:21px; line-height:28px; filter:grayscale(1); opacity:.7; }}
nav a.on {{ color:var(--pink); }}
nav a.on .ic {{ filter:none; opacity:1; }}
.stack {{ display:flex; }}
.stack img {{ margin-left:-8px; border:2px solid var(--s1); }}
.stack img:first-child {{ margin-left:0; }}
"""

def page(tab, body, staff=True):
    tabs = [("home","🏠","Home"),("me","🪪","Me"),("ranks","🏆","Ranks"),("crew","👥","Crew")] + ([("staff","🛡️","Staff")] if staff else [])
    nav = "".join(f'<a class="{"on" if k==tab else ""}"><span class="ic">{i}</span>{l}</a>' for k,i,l in tabs)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>
<header><img class="logo" src="{ICON}"><div class="word">DPGS <b>HQ</b></div><img class="me" src="{ME['avatar']}"></header>
<main>{body}</main><nav>{nav}</nav></body></html>"""

def av(m, cls="av"): return f'<img class="{cls}" src="{m["avatar"]}">'
def plate(m): return f'<img class="plate" src="file://{BOT}/plates_cache/{m["id"]}.png">' if m["plate"] else '<span class="noplate">No plate</span>'
def crewname(m):
    return {"⭐ Elite Rider":"⭐ Elite","Certi Rider":"💯 Certi","🌱 Prospect":"🌱 Prospect"}.get(m["crew"] or "", "🆕 New Rider" if m["new"] else "Member")

# --- home
vcrows = "".join(f'<div class="row">{av(M[i])}<div><div class="name">{esc(M[i]["name"])}</div><div class="muted">{crewname(M[i])} · Level {M[i]["level"]}</div></div></div>' for i in in_vc)
home = page("home", f"""
<div class="card row" style="gap:14px">
  <div><div class="label">Playing BLS right now</div><div class="big">80</div></div>
  <a class="btn right">▶ Play BLS</a>
</div>
<div class="row" style="justify-content:space-between"><h2>In voice</h2><span class="pill live">● Live</span></div>
<div class="card">
  <div class="row" style="margin-bottom:10px"><div class="name">🎙️ Main VC</div><span class="pill right">{len(in_vc)} in</span></div>
  <div class="list">{vcrows}</div>
  <div class="sub"><div class="name">🏍️ Rideout VC</div><span class="muted right">Empty</span></div>
</div>
<h2>Next rideout</h2>
<div class="card"><div class="name">No rides planned yet</div><div class="muted">Planned rides show up here with a reminder button. Turn on 🏍️ Rideouts pings so you never miss one.</div></div>
<div class="row" style="justify-content:space-between"><h2>Top this week</h2><span class="link">Ranks ›</span></div>
<div class="card list">{"".join(f'<div class="row"><span class="rank{" g"+str(n) if n<=3 else ""}">{n}</span>{av(m,"av sm")}<div class="name">{esc(m["name"])}</div><div class="right xp">{m["week"]:,}<small>XP</small></div></div>' for n,m in enumerate(week_top[:3],1))}</div>
""")

# --- me
pct = int(100 * ME["into"] / ME["need"]) if ME["need"] else 0
badges = levels.BADGES_NEW
nxt = next(((lvl,n) for lvl,n in badges if lvl > ME["level"]), None)
pos = [m["id"] for m in all_top].index(SHANE) + 1
wpos = [m["id"] for m in week_top].index(SHANE) + 1
me = page("me", f"""
<div class="card" style="padding:0;overflow:hidden"><img src="rider_me.png" style="width:100%;display:block"></div>
<div class="btns"><a class="btn">📣 Share card</a><a class="btn ghost">🪪 Change plate</a></div>
<div class="card">
  <div class="row"><div class="label">Level {ME["level"]} → {ME["level"]+1}</div><div class="right muted">{ME["need"]-ME["into"]:,} XP to go</div></div>
  <div class="bar" style="margin:10px 0 12px"><i style="width:{pct}%"></i></div>
  <div class="row"><span style="font-size:22px">{(nxt[1].split(" ")[0]) if nxt else "🐐"}</span><div><div class="name">{(nxt[1].split(" ",1)[1]) if nxt else "Top badge"}</div><div class="muted">{f"Next badge at level {nxt[0]}" if nxt else "You've got every badge"}</div></div></div>
</div>
<div class="tiles">
  <div class="tile"><div class="label">This week</div><div class="big">{ME["week"]:,}</div><div class="muted">XP · #{wpos} in DPGS</div></div>
  <div class="tile"><div class="label">All time</div><div class="big">{ME["xp"]:,}</div><div class="muted">XP · #{pos} in DPGS</div></div>
</div>
<div class="muted" style="text-align:center">Chat, voice and clips in #media all earn XP.</div>
""")

# --- ranks
rk = "".join(f'<div class="row{" you" if m["id"]==SHANE else ""}"><span class="rank{" g"+str(n) if n<=3 else ""}">{n}</span>{av(m)}<div><div class="name">{esc(m["name"])}</div><div class="muted">Level {m["level"]} · {esc(m["badge"] or "No badge")}</div></div><div class="right xp">{m["week"]:,}<small>XP</small></div></div>' for n,m in enumerate(week_top[:10],1))
ranks = page("ranks", f"""<h2>Leaderboard</h2>
<div class="seg"><span class="on">This week</span><span>All time</span></div>
<div class="muted">Resets every Sunday at 7pm. Top 3 get shouted out in #main-chat.</div>
<div class="card list">{rk}</div>
<div class="muted" style="text-align:center">You're <b style="color:var(--ink)">#{week_top.index(ME)+1}</b> this week with {ME["week"]:,} XP</div>""")

# --- crew
groups = [("⭐ Elite Riders", [m for m in D["members"] if m["crew"]=="⭐ Elite Rider"]),
          ("💯 Certi Riders", [m for m in D["members"] if m["crew"]=="Certi Rider"]),
          ("🌱 Prospects", [m for m in D["members"] if m["crew"]=="🌱 Prospect"]),
          ("🆕 New Riders", [m for m in D["members"] if m["new"] and not m["crew"]])]
cr = ""
for title, ms in groups:
    ms = sorted(ms, key=lambda m: -m["xp"])
    rows = "".join(f'<div class="row">{av(m)}<div><div class="name">{esc(m["name"])}</div><div class="muted">Level {m["level"]}{" · "+esc(m["tenure"].replace("📅","").strip()) if m["tenure"] else ""}</div></div><div class="right">{plate(m)}</div></div>' for m in ms[:6])
    more = f'<a class="more">Show all {len(ms)} ›</a>' if len(ms) > 6 else ""
    cr += f'<div class="row" style="justify-content:space-between"><h2>{title}</h2><span class="pill">{len(ms)}</span></div><div class="card list">{rows or "<span class=muted>Nobody yet</span>"}{more}</div>'
crewp = page("crew", f'<div class="seg"><span class="on">Crew</span><span>Everyone</span></div>{cr}')

# --- staff
now = time.time()
newr = [m for m in D["members"] if m["new"] and not m["crew"]]
def days(m):
    if not m["seen"]: return "Not since 26 Nov"
    return f'{int((now - dt.datetime.fromisoformat(m["seen"]).timestamp()) // 86400)} days'
quiet = sorted([m for m in D["members"] if not m["seen"] or (now - dt.datetime.fromisoformat(m["seen"]).timestamp()) > 14*86400], key=lambda m: m["seen"] or "")
cc = D["crew_count"] or 0
staff = page("staff", f"""<h2>Staff</h2>
<div class="card"><div class="row"><div><div class="label">In-game crew</div><div class="big">{cc}<span class="muted" style="font:500 18px Body"> / 50</span></div></div><span class="pill right">{50-cc} spots left</span></div>
<div class="bar" style="margin-top:10px"><i style="width:{cc*2}%;background:var(--amber)"></i></div></div>
<div class="tiles">
  <div class="tile"><div class="label">Waiting for a tryout</div><div class="big">{len(newr)}</div></div>
  <div class="tile"><div class="label">Quiet 2+ weeks</div><div class="big">{len(quiet)}</div></div>
</div>
<div class="row" style="justify-content:space-between"><h2>Tryouts to do</h2><span class="muted">New Riders</span></div>
<div class="card list">{"".join(f'<div class="row">{av(m)}<div class="name">{esc(m["name"])}</div><span class="pill right">Level {m["level"]}</span></div>' for m in newr[:5]) or '<span class="muted">Nobody waiting 🎉</span>'}</div>
<h2>Night watch</h2>
<div class="card"><div class="row"><div class="name">🌙 Dry run</div><span class="pill pink right">Live Sat 12 Dec</span></div>
<div class="muted" style="margin-top:6px">Nothing caught overnight. Reports and alerts go to Shane's DMs with Ban / Kick / Time out / Let off.</div></div>
<div class="row" style="justify-content:space-between"><h2>Quiet members</h2><span class="muted">Not seen 14+ days</span></div>
<div class="card list">{"".join(f'<div class="row">{av(m,"av sm")}<div><div class="name">{esc(m["name"])}</div><div class="muted">{crewname(m)}</div></div><span class="pill right">{days(m)}</span></div>' for m in quiet[:5])}{f'<a class="more">Show all {len(quiet)} ›</a>' if len(quiet)>5 else ""}</div>
""")

# --- login
login = f"""<!doctype html><html><head><meta charset="utf-8"><style>{CSS}
body {{ display:flex; flex-direction:column; align-items:center; justify-content:center; padding:32px; text-align:center; gap:18px; min-height:998px; }}
</style></head><body>
<img src="{ICON}" style="width:120px;height:120px;border-radius:50%;box-shadow:0 0 60px rgba(255,40,110,.35)">
<div style="font:46px/1 Head;letter-spacing:1px">DPGS <span style="color:var(--pink)">HQ</span></div>
<div class="muted" style="font-size:15px;max-width:300px">The crew hub: who's in voice, your rider card, the leaderboard and the crew.</div>
<a class="btn" style="background:#5865f2;color:#fff;width:100%;max-width:320px;padding:14px;margin-top:10px">Log in with Discord</a>
<div class="muted" style="max-width:300px">Not in DPGS yet? <span style="color:var(--pink);font-weight:700">Join the Discord</span><br><br>Members only. You need to be verified in the DPGS Discord. We only see your Discord name, avatar and roles.</div>
</body></html>"""

for name, h in [("login",login),("home",home),("me",me),("ranks",ranks),("crew",crewp),("staff",staff)]:
    open(f"{name}.html","w").write(h)
print("built")
