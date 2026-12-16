"""Ranks, Crew, Clips and Me in the locked plate language (16 Dec, hq/DESIGN.md), on the same base as z2-home.
Real crew data from the *.json snapshots; real plates from plates_cache (copied to pl/)."""
import json, html, os, re, datetime
from gen import ic, ICON
E = html.escape
ICON.setdefault("search", '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')
ICON.setdefault("plus", '<path d="M12 5v14M5 12h14"/>')
ICON.setdefault("flame", '<path d="M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 2-4.5.2 1.5 1 2.5 2 3 0-3-.5-5.5 1-8.5Z"/>')
ICON.setdefault("share", '<path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>')
ICON.setdefault("bell", '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/>')
ICON.setdefault("book", '<path d="M4 4h10a4 4 0 0 1 4 4v12H8a4 4 0 0 1-4-4Z"/><path d="M4 16a4 4 0 0 1 4-4h10"/>')
ICON.setdefault("shield", '<path d="M12 3 5 6v6c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6Z"/>')
ICON.setdefault("out", '<path d="M15 4h4v16h-4"/><path d="M10 8l-4 4 4 4"/><path d="M6 12h11"/>')
ICON.setdefault("discord", '<path d="M7 7c3-1.5 7-1.5 10 0l2 9c-2 1.5-4 2-4 2l-1-2M7 7 5 16c2 1.5 4 2 4 2l1-2"/><circle cx="9.5" cy="12.5" r="1"/><circle cx="14.5" cy="12.5" r="1"/>')
def svg(n, s=18): return ic(n, s).replace("<svg", '<svg aria-hidden="true"', 1)
def k(x): return f"{x/1000:.1f}k"
def plate(uid): return f"pl/{uid}.png" if os.path.exists(f"pl/{uid}.png") else None

base = open("z2-home.html").read()
head = base[:base.index("<body")]
head = head.replace("<style>.hero{--tx:-.35;--ty:.1}</style>", "")
R = json.load(open("ranks.json")); C = json.load(open("crew.json")); CL = json.load(open("clips.json")); H = json.load(open("home.json"))
you = H["you"]; YID = you["id"]

PAGE = """
.pt { display:flex; align-items:center; justify-content:space-between; margin-top:var(--s6); }
.pt h1 { font-family:var(--plate); font-weight:600; font-size:30px; letter-spacing:.05em; text-transform:uppercase; }
.sub { margin-top:var(--s1); font-size:13.5px; color:var(--soft); }
.seg { display:inline-flex; padding:3px; border-radius:99px; background:rgba(255,255,255,.06); border:1px solid var(--line); }
.seg a { padding:7px 14px; border-radius:99px; font-size:13.5px; font-weight:600; color:var(--soft); } .seg a.on { background:var(--tonal); color:var(--on); }
.btn { height:40px; padding:0 var(--s4); border-radius:99px; background:var(--pink); display:inline-flex; align-items:center; gap:6px; font-weight:650; font-size:14.5px; }
.tbtn { height:38px; padding:0 var(--s4); border-radius:99px; background:var(--tonal); color:var(--on); display:inline-flex; align-items:center; gap:6px; font-weight:600; font-size:14px; }
/* podium: the top three's own plates */
.pod { display:grid; grid-template-columns:1fr 1.25fr 1fr; gap:var(--s2); align-items:end; margin-top:var(--s6); }
.pod .c { text-align:center; } .pod img.pl { width:100%; display:block; filter:drop-shadow(0 12px 14px rgba(0,0,0,.6)); }
.pod .n { font-family:var(--plate); font-weight:600; font-size:22px; color:var(--soft); margin-bottom:var(--s1); } .pod .c.first .n { color:var(--gold); font-size:28px; }
.pod .who { margin-top:var(--s2); font-size:13.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pod .x { font-family:var(--plate); font-size:17px; color:var(--soft); margin-top:2px; } .pod .c.first .x { color:var(--text); }
.pod .c.me .who, .pod .c.me .x { color:var(--pink-soft); }
.chase { margin-top:var(--s6); padding:var(--s3) var(--s4); border-radius:22px; background:var(--glass); -webkit-backdrop-filter:blur(26px) saturate(1.6); backdrop-filter:blur(26px) saturate(1.6); border:1px solid rgba(255,255,255,.1); }
.chase .t { display:flex; justify-content:space-between; align-items:baseline; font-size:14.5px; font-weight:650; } .chase .t span { font-size:12.5px; color:var(--soft); font-weight:500; }
.chase .bar { margin-top:var(--s2); height:6px; border-radius:3px; background:rgba(255,255,255,.1); } .chase .bar i { display:block; height:100%; border-radius:3px; background:linear-gradient(90deg, var(--pink-soft), var(--pink)); }
.foot { margin-top:var(--s4); font-size:12.5px; color:var(--soft); text-align:center; }
/* crew */
.wall { display:flex; gap:var(--s3); overflow:hidden; margin:var(--s4) -20px 0; padding:0 20px; } .wall img { width:132px; flex:none; filter:drop-shadow(0 8px 10px rgba(0,0,0,.55)); }
.search { margin-top:var(--s6); height:44px; border-radius:99px; background:rgba(255,255,255,.06); border:1px solid var(--line); display:flex; align-items:center; gap:var(--s2); padding:0 var(--s4); color:var(--soft); font-size:14.5px; }
.chips { display:flex; gap:var(--s2); margin-top:var(--s3); } .chips a { padding:7px 14px; border-radius:99px; font-size:13px; font-weight:600; color:var(--soft); border:1px solid var(--line); display:inline-flex; align-items:center; gap:6px; }
.chips a.on { background:var(--tonal); color:var(--on); border-color:transparent; } .chips i { width:7px; height:7px; border-radius:50%; display:inline-block; }
.pr { display:flex; align-items:center; gap:var(--s3); padding:var(--s3) 0; border-bottom:1px solid var(--line); }
.pr .av { width:40px; height:40px; } .pr .a { position:relative; } .pr .a .dot { position:absolute; right:-1px; bottom:-1px; width:11px; height:11px; border-radius:50%; background:var(--talk); border:2px solid var(--page); }
.pr .t { flex:1; min-width:0; font-size:15px; font-weight:600; } .pr .t small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.pr img.mp2 { width:64px; filter:drop-shadow(0 4px 5px rgba(0,0,0,.5)); } .pr .nop { font-size:12px; color:var(--soft); width:64px; text-align:center; }
/* clips */
.tc { margin-top:var(--s5); position:relative; border-radius:22px; overflow:hidden; aspect-ratio:4/5; background:#140f12; }
.tc > img { width:100%; height:100%; object-fit:cover; display:block; } .tc .sh { position:absolute; inset:0; background:linear-gradient(180deg, transparent 50%, rgba(8,6,7,.85)); }
.tc .meta { position:absolute; left:var(--s4); right:var(--s4); bottom:var(--s4); display:flex; align-items:center; gap:var(--s3); }
.tc .meta .t { flex:1; font-size:15px; font-weight:650; } .tc .meta .t small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.tc .tag { position:absolute; left:var(--s4); top:var(--s4); font-family:var(--plate); font-size:13px; letter-spacing:.08em; text-transform:uppercase; color:var(--gold); padding:3px 9px; border-radius:6px; border:1.5px solid rgba(233,196,106,.7); background:rgba(20,14,17,.75); }
.fire { display:inline-flex; align-items:center; gap:4px; font-family:var(--plate); font-size:17px; } .fire svg { color:#ffb36b; }
.grid { display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:var(--s3); margin-top:var(--s4); }
.cl img { width:100%; aspect-ratio:3/4; object-fit:cover; border-radius:16px; display:block; background:#140f12; }
.cl .by { display:flex; align-items:center; gap:var(--s2); margin-top:var(--s2); font-size:13px; font-weight:600; } .cl .by img { width:22px; height:22px; aspect-ratio:auto; border-radius:50%; }
.cl .by span { flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; } .cl .by small { color:var(--soft); font-weight:500; }
/* me */
.id { display:flex; align-items:center; gap:var(--s4); margin-top:var(--s6); } .id img.big { width:64px; height:64px; }
.id .t { flex:1; } .id .t b { display:block; font-size:20px; font-weight:700; } .id .t span { font-size:13.5px; color:var(--soft); }
.mine { margin-top:var(--s6); position:relative; } .mine img { width:100%; display:block; filter:drop-shadow(0 18px 22px rgba(0,0,0,.55)); }
.hint { margin-top:var(--s3); font-size:12.5px; color:var(--soft); text-align:center; }
.mp4 { grid-template-columns:repeat(3, minmax(0,1fr)); }
.badge { display:inline-flex; align-items:center; gap:var(--s2); margin-top:var(--s3); font-size:14px; font-weight:600; }
.badge .bp { font-family:var(--plate); font-size:14px; letter-spacing:.06em; text-transform:uppercase; color:var(--gold); padding:3px 10px; border-radius:6px; border:1.5px solid rgba(233,196,106,.7); background:#140e11; }
.row { display:flex; align-items:center; gap:var(--s3); padding:var(--s3) 0; border-bottom:1px solid var(--line); font-size:15px; font-weight:600; }
.row .i { width:40px; height:40px; border-radius:13px; background:var(--tonal); color:var(--on); display:grid; place-items:center; } .row .t { flex:1; } .row .t small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.row.quiet { color:var(--soft); } .row.quiet .i { background:transparent; border:1px solid var(--line); color:var(--soft); }
"""
TABS = [("home", "Home"), ("film", "Clips"), ("trophy", "Ranks"), ("users", "Crew"), ("user", "Me")]
def nav(on): return '<nav aria-label="Main">' + "".join(f'<a href="#"{" class=on aria-current=page" if l == on else ""}><span class="p">{svg(t, 22)}</span>{l}</a>' for t, l in TABS) + "</nav>"
def top(me=False): return f'<header class="top"><div class="l"><img src="logo.png" alt="">DPGS <b>HQ</b></div>' + ('' if me else f'<img class="av" src="{you["av"]}" width="34" height="34" alt="Your profile">') + '</header>'
def sec(title, link=""): return f'<div class="h"><h2>{title}</h2>{f"<a href=#>{link}</a>" if link else ""}</div>'
def page(name, on, body):
    open(f"{name}.html", "w").write(head.replace("</style>", PAGE + "</style>") + f'<body><div class="bg"></div><div class="bg2"></div><main class="wrap">{top(on == 'Me')}{body}</main>{nav(on)}</body></html>')
    print(name)

# ---------------- Ranks ----------------
rows = R["rows"]
def podc(i, cls):
    r = rows[i]; me = " me" if r["id"] == YID else ""
    return f'<div class="c {cls}{me}"><div class="n">{i+1}</div><img class="pl" src="{plate(r["id"])}" alt=""><div class="who">{E(r["name"])}</div><div class="x num">{k(r["xp"])}</div></div>'
pos = R["you"]["pos"]; ahead = rows[pos - 2]; gap = ahead["xp"] - R["you"]["xp"]
reset = datetime.datetime.fromtimestamp(R["resetAt"]).strftime("%A %-I%p").replace("AM", "am").replace("PM", "pm")
lead = "".join(f'<div class="lr{" me" if r["id"] == YID else ""}"><span class="o">{i+1}</span><img class="av" src="{r["av"]}" alt=""><span class="t">{E(r["name"])}<small>Level {r["level"]}</small></span><span class="x num">{k(r["xp"])}</span></div>' for i, r in enumerate(rows[3:9], 3))
page("p-ranks", "Ranks", f"""
<div class="pt"><h1>Ranks</h1><div class="seg"><a class="on" href="#">This week</a><a href="#">All time</a></div></div>
<div class="pod">{podc(1, "")}{podc(0, "first")}{podc(2, "")}</div>
<div class="chase"><div class="t">You're 3rd this week<span>{k(gap)} XP to pass {E(ahead["name"])}</span></div><div class="bar"><i style="width:{R['you']['xp']/ahead['xp']*100:.0f}%"></i></div></div>
<section class="sec">{sec("The rest")}{lead}</section>
<p class="foot">Resets {reset}</p>""")

# ---------------- Crew ----------------
people = C["people"]
withp = [p for p in people if plate(p["id"])]
wall = "".join(f'<img src="{plate(p["id"])}" alt="">' for p in withp[:6])
ppl = "".join(f'<div class="pr"><span class="a"><img class="av" src="{p["av"]}" alt="">{"<i class=dot></i>" if p.get("on") == "online" else ""}</span><span class="t">{E(p["name"])}<small>{p["rank"]}, level {p["level"]}</small></span>'
              + (f'<img class="mp2" src="{plate(p["id"])}" alt="">' if plate(p["id"]) else '<span class="nop">No plate</span>') + '</div>' for p in people[:7])
chips = '<a class="on" href="#">Everyone</a>' + "".join(f'<a href="#"><i style="background:{r["color"]}"></i>{r["name"]}</a>' for r in C["ranks"])
page("p-crew", "Crew", f"""
<div class="pt"><h1>Crew</h1></div><p class="sub">{len(people)} riders, {C['plates']} plates</p>
<section class="sec">{sec("Plate wall", "See all")}<div class="wall">{wall}</div></section>
<div class="search">{svg('search', 18)}Search the crew</div><div class="chips">{chips}</div>
<div style="margin-top:var(--s2)">{ppl}</div>""")

# ---------------- Clips ----------------
clips = CL["clips"]; thumbs = ["clip-mural.jpg", "clip06.jpg", "clip11.jpg", "clip13.jpg", "clip14.jpg"]
best = max(clips, key=lambda c: c["fires"])
grid = "".join(f'<a class="cl" href="#"><img src="{thumbs[1 + i % 4]}" alt=""><div class="by"><img src="{c["by"]["av"]}" alt=""><span>{E(c["by"]["name"])}</span><small>{c["ago"]}</small></div></a>' for i, c in enumerate([c for c in clips if c is not best][:4]))
page("p-clips", "Clips", f"""
<div class="pt"><h1>Clips</h1><a class="btn" href="#">{svg('plus', 16)} Post a clip</a></div>
<a class="tc" href="#" style="display:block"><img src="{thumbs[0]}" alt=""><div class="sh"></div><span class="tag">Top clip</span>
<div class="meta"><img class="av" src="{best['by']['av']}" width="36" height="36" alt=""><span class="t">{E(best['by']['name'])}<small>{(best['site'] + ', ') if best['site'] else ''}{best['ago']} ago</small></span><span class="fire num">{svg('flame', 18)}{best['fires']}</span></div></a>
<section class="sec">{sec("Latest", "All clips")}<div class="grid">{grid}</div></section>""")

# ---------------- Me ----------------
frac = you["into"] / you["need"]
page("p-me", "Me", f"""
<div class="id"><img class="av big" src="{you['av']}" alt=""><div class="t"><b>{E(you['name'])}</b><span>Elite, staff</span></div><a class="tbtn" href="#">{svg('share', 16)} Share</a></div>
<div class="mine"><img src="plate2.png" alt="Your plate"></div><p class="hint">Hold your plate to edit or share it</p>
<div class="mp mp4">
<div class="st"><div class="mini"><div class="in"><div class="v num">{you['level']}</div></div></div><div class="k">Level</div></div>
<div class="st"><div class="mini"><div class="in"><div class="v num">#{you['weekPos']}</div></div></div><div class="k">This week</div></div>
<div class="st"><div class="mini"><div class="in"><div class="v num">#{you['allPos']}</div></div></div><div class="k">All time</div></div></div>
<div class="xp"><div class="bar"><i style="width:{frac*100:.0f}%"></i></div><div class="s"><span><b class="num">{you['into']:,}</b> / {you['need']:,} XP</span><span>{E(you['next']['badge'])} at {you['next']['level']}</span></div></div>
<div class="badge">Badge <span class="bp">{E(R['you']['badge'])}</span></div>
<section class="sec">
<a class="row" href="#"><span class="i">{svg('discord', 19)}</span><span class="t">Open in Discord</span>{svg('chev', 18)}</a>
<a class="row" href="#"><span class="i">{svg('bell', 19)}</span><span class="t">Notifications</span>{svg('chev', 18)}</a>
<a class="row" href="#"><span class="i">{svg('book', 19)}</span><span class="t">Rules and who to ask</span>{svg('chev', 18)}</a>
<a class="row" href="#"><span class="i">{svg('shield', 19)}</span><span class="t">Staff controls<small>Only staff see this</small></span>{svg('chev', 18)}</a>
<a class="row quiet" href="#"><span class="i">{svg('out', 19)}</span><span class="t">Log out</span></a></section>""")
