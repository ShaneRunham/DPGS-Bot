"""Plate language (16 Dec): DPGS's own identity instead of a template. Fewer boxes, plate font, stats as mini plates. Keeps B/E/F."""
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
@font-face { font-family:Plate; src:url(oswald.ttf) format('truetype'); font-weight:200 700; }
* { box-sizing:border-box; margin:0; padding:0; } ::-webkit-scrollbar { display:none; }
:root { --on:#ffd9e2; --soft:#cdb5bd; --tonal:rgba(59,42,50,.6); --pink:#ff2d6f; --line:rgba(255,255,255,.09); --gold:#e9c46a; }
html { background:#0b080a; } body { width:412px; min-height:915px; color:#fff; font-family:Inter, system-ui; -webkit-font-smoothing:antialiased; background:transparent; position:relative; z-index:0; }
.num { font-variant-numeric:tabular-nums; } img.av { border-radius:50%; object-fit:cover; display:block; background:#2a2026; }
.bg { position:fixed; inset:-50px; background:url(street.jpg) center 30%/cover; filter:blur(20px) saturate(1.4) brightness(.62); z-index:-2; }
.bg2 { position:fixed; inset:0; background:linear-gradient(180deg, rgba(11,8,10,.05), rgba(11,8,10,.5) 45%, rgba(11,8,10,.88) 75%); z-index:-1; }
.wrap { padding:0 20px 120px; }
.top { display:flex; align-items:center; justify-content:space-between; padding:16px 0 0; }
.top .l { display:flex; align-items:center; gap:9px; font-family:Plate; font-weight:600; font-size:19px; letter-spacing:.04em; } .top .l img { width:28px; height:28px; border-radius:50%; } .top .l b { color:var(--on); font-weight:600; }
.hi { margin-top:22px; font-size:15px; color:var(--soft); } .hi b { color:#fff; font-weight:650; }
.hero { margin:18px -4px 0; position:relative; }
.hero img.p { width:100%; display:block; border-radius:12px; transform:perspective(1000px) rotateX(8deg); box-shadow:0 30px 50px -20px rgba(0,0,0,.8); position:relative; z-index:1; }
.hero .refl { height:46px; margin-top:-4px; background:url(plate2.png) center top/100% auto; transform:scaleY(-1); opacity:.12; filter:blur(2px);
  -webkit-mask-image:linear-gradient(0deg, #000, transparent 80%); mask-image:linear-gradient(0deg, #000, transparent 80%); }
.hero .glow { position:absolute; left:10%; right:10%; top:20%; height:60%; background:url(plate2.png) center/cover; filter:blur(40px) saturate(2); opacity:.55; }
/* mini plates */
.mp { display:flex; gap:10px; margin-top:4px; }
.mini { flex:1; position:relative; border-radius:9px; padding:7px 10px 6px; text-align:center; background:linear-gradient(180deg, #1d1619, #120d10);
  border:1.5px solid rgba(233,196,106,.55); box-shadow:inset 0 0 0 3px #0b080a, inset 0 0 0 4px rgba(233,196,106,.25), 0 8px 18px -8px rgba(0,0,0,.7); }
.mini::before, .mini::after { content:""; position:absolute; top:7px; width:5px; height:5px; border-radius:50%; background:radial-gradient(circle at 35% 35%, #fff, #8a8a8a); opacity:.7; }
.mini::before { left:8px; } .mini::after { right:8px; }
.mini .v { font-family:Plate; font-weight:600; font-size:30px; line-height:1; letter-spacing:.02em; color:var(--gold); } .mini .k { font-family:Plate; font-size:11px; letter-spacing:.18em; color:var(--soft); margin-top:3px; }
.xp { margin-top:14px; } .xp .bar { height:6px; border-radius:3px; background:rgba(255,255,255,.1); } .xp .bar i { display:block; height:100%; border-radius:3px; background:linear-gradient(90deg, #ffb1c8, var(--pink)); }
.xp .s { display:flex; justify-content:space-between; margin-top:7px; font-size:12.5px; color:var(--soft); }
.sec { margin-top:30px; } .sec .h { display:flex; align-items:baseline; justify-content:space-between; padding-bottom:10px; border-bottom:1px solid var(--line); }
.sec .h b { font-family:Plate; font-weight:600; font-size:20px; letter-spacing:.06em; text-transform:uppercase; } .sec .h a { font-size:13.5px; color:var(--soft); font-weight:600; }
.voice { display:flex; align-items:center; gap:12px; padding-top:14px; } .faces { display:flex; } .faces img { width:40px; height:40px; border:2.5px solid #1a1316; margin-left:-12px; } .faces img:first-child { margin-left:0; }
.faces img.talk { box-shadow:0 0 0 2px #7ee2a8; } .voice .t { flex:1; font-size:14px; line-height:1.35; } .voice .t span { color:var(--soft); display:block; font-size:12.5px; }
.join { height:40px; padding:0 18px; border-radius:99px; background:var(--pink); display:flex; align-items:center; gap:7px; font-weight:650; font-size:14.5px; }
.play { margin-top:12px; display:flex; align-items:center; gap:14px; padding:12px 14px; border-radius:22px; background:rgba(40,30,35,.45); -webkit-backdrop-filter:blur(26px) saturate(1.6); backdrop-filter:blur(26px) saturate(1.6); border:1px solid rgba(255,255,255,.1); }
.play .ic { width:42px; height:42px; border-radius:14px; background:var(--tonal); color:var(--on); display:grid; place-items:center; } .play .t { flex:1; font-size:14.5px; font-weight:650; } .play .t span { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.lr { display:flex; align-items:center; gap:14px; padding:12px 0; border-bottom:1px solid var(--line); }
.lr .o { font-family:Plate; font-weight:600; font-size:24px; width:18px; color:var(--soft); text-align:center; } .lr img { width:36px; height:36px; } .lr .t { flex:1; font-size:15px; font-weight:600; min-width:0; } .lr .t small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.lr .x { font-family:Plate; font-size:21px; font-weight:500; letter-spacing:.02em; } .lr.me .o, .lr.me .x { color:#ff8fb0; }
.lr.first .o { color:var(--gold); }
nav { position:fixed; left:14px; right:14px; bottom:14px; height:66px; display:flex; justify-content:space-around; align-items:center; border-radius:33px;
  background:rgba(30,22,26,.6); -webkit-backdrop-filter:blur(28px) saturate(1.8); backdrop-filter:blur(28px) saturate(1.8); border:1px solid rgba(255,255,255,.12); box-shadow:inset 0 1px 0 rgba(255,255,255,.14), 0 14px 40px rgba(0,0,0,.5); }
nav a { display:flex; flex-direction:column; align-items:center; gap:3px; font-size:11px; font-weight:600; color:var(--soft); width:62px; } nav a .p { width:56px; height:30px; border-radius:99px; display:grid; place-items:center; }
nav a.on { color:var(--on); } nav a.on .p { background:var(--tonal); }
"""
TABS = [("home", "Home"), ("film", "Clips"), ("trophy", "Ranks"), ("users", "Crew"), ("user", "Me")]
def nav(on): return "<nav>" + "".join(f'<a class="{"on" if l == on else ""}"><span class="p">{ic(t, 22)}</span>{l}</a>' for t, l in TABS) + "</nav>"
faces = "".join(f'<img class="av{" talk" if i == 1 else ""}" src="{p["av"]}">' for i, p in enumerate(vc[:4]))
lead = "".join(f'<div class="lr{" me" if r["id"] == you["id"] else ""}{" first" if i == 0 else ""}"><span class="o">{i+1}</span><img class="av" src="{r["av"]}"><span class="t">{nm(r)}<small>Level {r["level"]}</small></span><span class="x num">{k(r["xp"])}</span></div>' for i, r in enumerate(rows[:3]))
body = f"""<div class="bg"></div><div class="bg2"></div><div class="wrap">
<div class="top"><div class="l"><img src="logo.png">DPGS <b>HQ</b></div><img class="av" src="{you['av']}" width="34" height="34"></div>
<div class="hi">Good evening, <b>{E(you['name'])}</b></div>
<div class="hero"><div class="glow"></div><img class="p" src="plate2.png"><div class="refl"></div></div>
<div class="mp"><div class="mini"><div class="v num">{you['level']}</div><div class="k">LEVEL</div></div><div class="mini"><div class="v num">#{you['weekPos']}</div><div class="k">THIS WEEK</div></div><div class="mini"><div class="v num">#{you['allPos']}</div><div class="k">ALL TIME</div></div></div>
<div class="xp"><div class="bar"><i style="width:{frac*100:.0f}%"></i></div><div class="s"><span>{you['into']:,} / {you['need']:,} XP</span><span>Next badge at {you['next']['level']}</span></div></div>
<div class="sec"><div class="h"><b>In voice</b><a>Main VC</a></div>
<div class="voice"><div class="faces">{faces}</div><div class="t">{len(vc)} hanging out<span>Drjonhi is talking</span></div><span class="join">{ic('mic',15)} Join</span></div>
<div class="play"><span class="ic">{ic('play',18)}</span><span class="t">Play BLS<span>{H['bls']} riding right now</span></span>{ic('chev',18)}</div></div>
<div class="sec"><div class="h"><b>Top this week</b><a>Leaderboard</a></div>{lead}</div>
</div>{nav("Home")}"""
open("z-home.html", "w").write(f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>{CSS}</style></head><body>{body}</body></html>")
print("ok")
