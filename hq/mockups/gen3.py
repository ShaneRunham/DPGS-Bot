"""B + E + F (Shane's taste test, 16 Dec): Rich (imagery, plate up front) + Soft (tonal rounded, Material You) + Glass (frosted over one backdrop).
Home and Ranks with v2's real content."""
import json, html
H = json.load(open("home.json")); R = json.load(open("ranks.json"))
you = H["you"]; vc = H["voice"][0]["people"]; feed = H["feed"][:3]; rows = R["rows"]
E = html.escape
from gen import ic
def nm(p): return E(p["name"])
def k(x): return f"{x/1000:.1f}k"
frac = you["into"] / you["need"]

CSS = """
@font-face { font-family:Inter; src:url(Inter-latin.woff2) format('woff2'); font-weight:100 900; }
* { box-sizing:border-box; margin:0; padding:0; } ::-webkit-scrollbar { display:none; }
:root { --tonal:rgba(59,42,50,.62); --tonal2:rgba(255,217,226,.08); --on:#ffd9e2; --soft:#d6b8c2; --pink:#ff2d6f; --bar:#ffb1c8; }
html, body { width:412px; min-height:915px; color:#fff; font-family:Inter, system-ui; -webkit-font-smoothing:antialiased; } html { background:#0b080a; } body { background:transparent; position:relative; z-index:0; }
.num { font-variant-numeric:tabular-nums; } img.av { border-radius:50%; object-fit:cover; display:block; background:#2a2026; }
.bg { position:fixed; inset:-50px; background:url(street.jpg) center 30%/cover; filter:blur(20px) saturate(1.45) brightness(.72); z-index:-2; }
.bg2 { position:fixed; inset:0; background:linear-gradient(180deg, rgba(11,8,10,0), rgba(11,8,10,.4) 55%, rgba(11,8,10,.75)); z-index:-1; }
.wrap { padding:0 14px 120px; }
.top { display:flex; align-items:center; justify-content:space-between; padding:16px 4px 6px; font-weight:700; font-size:15px; }
.top .l { display:flex; align-items:center; gap:8px; } .top .l img { width:26px; height:26px; border-radius:50%; } .top .l b { color:var(--on); font-weight:700; }
.g { background:rgba(40,30,35,.42); -webkit-backdrop-filter:blur(28px) saturate(1.6); backdrop-filter:blur(28px) saturate(1.6);
  border:1px solid rgba(255,255,255,.1); box-shadow:inset 0 1px 0 rgba(255,255,255,.12); border-radius:28px; }
.lbl { font-size:13px; font-weight:600; color:var(--soft); }
.h2 { display:flex; align-items:baseline; justify-content:space-between; margin:22px 6px 10px; } .h2 b { font-size:18px; font-weight:650; letter-spacing:-.01em; } .h2 a { font-size:13.5px; color:var(--soft); font-weight:600; }
.hi { padding:10px 6px 14px; } .hi h1 { font-size:30px; font-weight:650; letter-spacing:-.03em; line-height:1.1; } .hi p { margin-top:6px; font-size:14.5px; color:var(--soft); display:flex; align-items:center; gap:8px; }
.hi p i { width:8px; height:8px; border-radius:50%; background:#7ee2a8; }
/* B: plate hero */
.hero { padding:18px; position:relative; overflow:hidden; }
.hero::before { content:""; position:absolute; left:50%; top:20px; width:300px; height:150px; transform:translateX(-50%); background:url(plate2.png) center/contain no-repeat; filter:blur(34px) saturate(2); opacity:1; }
.hero > * { position:relative; } .hero .pl { width:270px; margin:4px auto 0; filter:drop-shadow(0 16px 26px rgba(0,0,0,.55)); } .hero .pl img { width:100%; display:block; border-radius:9px; }
.hero .row { display:flex; align-items:flex-end; justify-content:space-between; margin-top:18px; }
.hero .n { font-size:40px; font-weight:500; letter-spacing:-.03em; line-height:1; color:var(--on); } .hero .n small { font-size:14px; color:var(--soft); font-weight:600; margin-right:6px; letter-spacing:0; }
.hero .rk { text-align:right; font-size:13px; color:var(--soft); font-weight:600; line-height:1.4; } .hero .rk b { color:#fff; font-size:16px; }
.bar { height:12px; border-radius:6px; background:var(--tonal); margin-top:12px; overflow:hidden; } .bar i { display:block; height:100%; border-radius:6px; background:var(--bar); }
.hero .s { margin-top:7px; font-size:12.5px; color:var(--soft); display:flex; justify-content:space-between; }
/* voice */
.vc { padding:16px; } .vc .ppl { display:flex; gap:8px; margin-top:12px; flex-wrap:wrap; }
.chipp { display:flex; align-items:center; gap:8px; padding:5px 12px 5px 5px; border-radius:99px; background:var(--tonal); font-size:13.5px; font-weight:600; }
.chipp img { width:28px; height:28px; } .chipp.talk img { box-shadow:0 0 0 2px #7ee2a8; }
.btns { display:flex; gap:8px; margin-top:14px; } .pb { flex:1.25; height:46px; border-radius:99px; background:var(--pink); display:flex; align-items:center; justify-content:center; gap:8px; font-weight:650; font-size:15px; }
.tb2 { flex:1; height:46px; border-radius:99px; background:var(--tonal); color:var(--on); display:flex; align-items:center; justify-content:center; gap:8px; font-weight:650; font-size:15px; }
.quiet { margin-top:12px; font-size:13px; color:var(--soft); display:flex; align-items:center; gap:8px; }
/* E: pill rows */
.list { padding:10px; } .pr { display:flex; align-items:center; gap:12px; padding:8px 14px 8px 8px; border-radius:99px; background:var(--tonal2); font-size:14.5px; font-weight:600; }
.pr + .pr { margin-top:6px; } .pr .o { width:26px; height:26px; border-radius:50%; background:var(--tonal); color:var(--on); display:grid; place-items:center; font-size:12.5px; font-weight:700; flex:none; }
.pr img { width:32px; height:32px; flex:none; } .pr .t { flex:1; min-width:0; } .pr .t span { display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .pr .t small { display:block; font-size:12px; color:var(--soft); font-weight:500; }
.pr b { color:var(--on); font-weight:650; } .pr.me { background:rgba(255,45,111,.16); } .pr.me .o { background:var(--pink); color:#fff; }
.props { padding:5px 11px; border-radius:99px; background:var(--tonal); color:var(--on); font-size:12.5px; font-weight:700; }
/* B: imagery */
.news { padding:14px; } .news .by { display:flex; align-items:center; gap:10px; font-size:14px; font-weight:650; } .news .by span { margin-left:auto; font-size:12px; color:var(--soft); font-weight:500; }
.news .pic { margin-top:12px; height:170px; border-radius:20px; background:url(news.jpg) center 22%/cover; } .news p { margin-top:10px; font-size:14.5px; }
.rail { display:flex; gap:10px; margin-right:-14px; overflow:hidden; } .clip { width:140px; flex:none; } .clip .m { height:180px; border-radius:24px; background-size:cover; background-position:center; box-shadow:inset 0 0 0 1px rgba(255,255,255,.1); }
.clip .by { margin-top:7px; font-size:12.5px; color:var(--soft); padding-left:4px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.two { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-top:12px; } .tile { padding:16px; } .tile .v { margin-top:22px; font-size:16px; font-weight:650; } .tile .a { margin-top:4px; font-size:13px; color:var(--on); font-weight:600; }
/* F: floating glass tab bar, E: tonal active pill */
nav { position:fixed; left:14px; right:14px; bottom:14px; height:68px; display:flex; justify-content:space-around; align-items:center; border-radius:34px;
  background:rgba(30,22,26,.55); -webkit-backdrop-filter:blur(28px) saturate(1.8); backdrop-filter:blur(28px) saturate(1.8); border:1px solid rgba(255,255,255,.12);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.14), 0 14px 40px rgba(0,0,0,.5); }
nav a { display:flex; flex-direction:column; align-items:center; gap:3px; font-size:11px; font-weight:600; color:var(--soft); width:62px; }
nav a .p { width:56px; height:30px; border-radius:99px; display:grid; place-items:center; } nav a.on { color:var(--on); } nav a.on .p { background:var(--tonal); }
/* Ranks */
.ph { padding:14px 6px 16px; } .ph .lbl { display:inline-flex; align-items:center; gap:7px; padding:6px 12px; border-radius:99px; background:var(--tonal); color:var(--on); }
.ph h1 { margin-top:14px; font-size:34px; font-weight:650; letter-spacing:-.035em; } .ph p { margin-top:6px; font-size:14px; color:var(--soft); }
.seg { display:flex; padding:4px; border-radius:99px; } .seg a { flex:1; height:40px; border-radius:99px; display:flex; align-items:center; justify-content:center; gap:6px; font-size:14.5px; font-weight:600; color:var(--soft); }
.seg a.on { background:var(--tonal); color:var(--on); }
.pod { display:grid; grid-template-columns:1fr 1.12fr 1fr; gap:8px; align-items:end; margin-top:12px; }
.pc { padding:16px 8px 14px; display:flex; flex-direction:column; align-items:center; text-align:center; position:relative; overflow:hidden; }
.pc::before { content:""; position:absolute; left:50%; top:6px; width:90px; height:90px; transform:translateX(-50%); border-radius:50%; background:var(--glow); filter:blur(30px); opacity:.5; }
.pc > * { position:relative; } .pc .md { width:24px; height:24px; border-radius:50%; display:grid; place-items:center; font-size:12px; font-weight:800; color:#1a1316; margin-top:-12px; }
.pc .nm { margin-top:8px; font-size:13.5px; font-weight:650; max-width:100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .pc .x { margin-top:4px; font-size:19px; font-weight:600; color:var(--on); } .pc .x small { font-size:11px; color:var(--soft); font-weight:600; }
.pc.first { padding-top:22px; padding-bottom:18px; } .pc.first .x { font-size:22px; }
"""
TABS = [("home", "Home"), ("film", "Clips"), ("trophy", "Ranks"), ("users", "Crew"), ("user", "Me")]
def nav(on): return "<nav>" + "".join(f'<a class="{"on" if l == on else ""}"><span class="p">{ic(t, 22)}</span>{l}</a>' for t, l in TABS) + "</nav>"
def doc(body, on): return f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>{CSS}</style></head><body><div class='bg'></div><div class='bg2'></div><div class='wrap'>{body}</div>{nav(on)}</body></html>"
TOP = f'<div class="top"><div class="l"><img src="logo.png">DPGS <b>HQ</b></div><img class="av" src="{you["av"]}" width="34" height="34"></div>'

def home():
    ppl = "".join(f'<div class="chipp{" talk" if i == 1 else ""}"><img class="av" src="{p["av"]}">{nm(p)}</div>' for i, p in enumerate(vc[:4]))
    lead = "".join(f'<div class="pr{" me" if r["id"] == you["id"] else ""}"><span class="o">{i+1}</span><img class="av" src="{r["av"]}"><span class="t"><span>{nm(r)}</span></span><b class="num">{k(r["xp"])}</b></div>' for i, r in enumerate(rows[:3]))
    act = "".join(f'<div class="pr"><img class="av" src="{f["who"]["av"]}"><span class="t"><span>{nm(f["who"])} hit level {f["level"]}</span><small>{f["ago"]} ago</small></span><span class="props">🔥 {c}</span></div>' for f, c in zip(feed, (12, 7, 4)))
    clips = "".join(f'<div class="clip"><div class="m" style="background-image:url({img})"></div><div class="by">{E(w)}</div></div>' for img, w in [("clip13.jpg", "Kingpin"), ("clip06.jpg", "BandoWit223s"), ("clip11.jpg", "Drjonhi")])
    nw = H["news"][0]
    body = f"""{TOP}
<div class="hi"><h1>Good evening, {E(you['name'])}</h1><p><i></i>{len(vc)} in Main VC · {H['bls']} riding BLS</p></div>
<div class="g hero"><div class="pl"><img src="plate2.png"></div>
<div class="row"><div class="n num"><small>Level</small>{you['level']}</div><div class="rk"><b>#{you['weekPos']}</b> this week<br>#{you['allPos']} all time</div></div>
<div class="bar"><i style="width:{frac*100:.0f}%"></i></div><div class="s"><span>{you['into']:,} / {you['need']:,} XP</span><span>Next badge at {you['next']['level']}</span></div></div>
<div class="h2"><b>In voice</b><a>Main VC</a></div>
<div class="g vc"><div class="lbl">{len(vc)} hanging out now</div><div class="ppl">{ppl}</div>
<div class="btns"><span class="pb">{ic('mic',17)} Join VC</span><span class="tb2">{ic('play',15)} Play BLS</span></div><div class="quiet">{ic('mic',14)} Rideout VC is empty</div></div>
<div class="h2"><b>Top this week</b><a>Leaderboard</a></div><div class="g list">{lead}</div>
<div class="h2"><b>Announcements</b><a>All news</a></div>
<div class="g news"><div class="by"><img class="av" src="{nw['by']['av']}" width="30" height="30">{nm(nw['by'])}<span>{E(nw['when'])}</span></div><div class="pic"></div><p>New plate styles are in. Make yours. 👀</p></div>
<div class="h2"><b>Latest clips</b><a>All clips</a></div><div class="rail">{clips}</div>
<div class="two"><div class="g tile"><div class="lbl">Next rideout</div><div class="v">None planned</div><div class="a">Get pinged</div></div><div class="g tile"><div class="lbl">Music</div><div class="v">Flavibot</div><div class="a">Open player</div></div></div>
<div class="h2"><b>Crew activity</b><a>All</a></div><div class="g list">{act}</div>"""
    return doc(body, "Home")

def ranks():
    cols = {0: "#f5c84c", 1: "#cfd3da", 2: "#d7955b"}
    def pc(r, i, cls=""):
        s = 66 if i == 0 else 54
        return f'<div class="g pc {cls}" style="--glow:{cols[i]}"><img class="av" src="{r["av"]}" width="{s}" height="{s}"><div class="md" style="background:{cols[i]}">{i+1}</div><div class="nm">{nm(r)}</div><div class="x num">{k(r["xp"])} <small>XP</small></div></div>'
    lst = "".join(f'<div class="pr{" me" if r["id"] == you["id"] else ""}"><span class="o">{i+4}</span><img class="av" src="{r["av"]}"><span class="t"><span>{nm(r)}</span><small>Level {r["level"]} · {E(r.get("badge") or "")}</small></span><b class="num">{k(r["xp"])}</b></div>' for i, r in enumerate(rows[3:10]))
    body = f"""{TOP}
<div class="ph"><span class="lbl">{ic('clock',14)} Resets in 4d 16h</span><h1>Top riders</h1><p>Chat, voice and clips in #media all earn XP.</p></div>
<div class="g seg"><a class="on">This week</a><a>All time</a></div>
<div class="pod">{pc(rows[1],1)}{pc(rows[0],0,"first")}{pc(rows[2],2)}</div>
<div class="g list" style="margin-top:10px">{lst}</div>"""
    return doc(body, "Ranks")

open("y-home.html", "w").write(home()); open("y-ranks.html", "w").write(ranks()); print("ok")
