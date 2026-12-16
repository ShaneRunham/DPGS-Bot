"""Home refinement round 1 (16 Dec), from gen4 (z-home), held to hq/DESIGN.md.
Fixes: smear reflection -> contact shadow; mini plates read as real plates with labels outside; calmer headings;
4px spacing; tokens; focus + aria. New: the plate catches the light as the phone tilts (demo loop for the video)."""
import json, html, sys
H = json.load(open("home.json")); R = json.load(open("ranks.json"))
you = H["you"]; vc = H["voice"][0]["people"]; rows = R["rows"]
E = html.escape
from gen import ic
def nm(p): return E(p["name"])
def k(x): return f"{x/1000:.1f}k"
frac = you["into"] / you["need"]
DEMO = "demo" in sys.argv
CSS = """
@font-face { font-family:Inter; src:url(Inter-latin.woff2) format('woff2'); font-weight:100 900; }
@font-face { font-family:Plate; src:url(oswald.ttf) format('truetype'); font-weight:200 700; }
@property --tx { syntax:'<number>'; inherits:true; initial-value:0; }
@property --ty { syntax:'<number>'; inherits:true; initial-value:0; }
:root {
  --page:#0b080a; --text:#fbf6f8; --soft:#cdb5bd; --on:#ffd9e2; --tonal:rgba(59,42,50,.6); --glass:rgba(40,30,35,.45);
  --line:rgba(255,255,255,.09); --pink:#ff2d6f; --pink-soft:#ffb1c8; --gold:#e9c46a; --gold-hi:#fff1c4; --gold-lo:#8c6a24; --talk:#7ee2a8;
  --shade:rgba(0,0,0,.55); --ui:Inter, system-ui, sans-serif; --plate:Plate, Inter, sans-serif;
  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:20px; --s6:24px; --s8:32px;
}
* { box-sizing:border-box; margin:0; padding:0; } ::-webkit-scrollbar { display:none; }
html { background:var(--page); overflow-x:clip; }
body { width:412px; min-height:915px; color:var(--text); font-family:var(--ui); -webkit-font-smoothing:antialiased; background:transparent; position:relative; z-index:0; overflow-x:clip; -webkit-tap-highlight-color:transparent; }
a, button { color:inherit; text-decoration:none; font:inherit; border:0; background:none; cursor:pointer; -webkit-user-select:none; user-select:none; }
:focus-visible { outline:2px solid var(--on); outline-offset:3px; border-radius:8px; }
.num { font-variant-numeric:tabular-nums; } img.av { border-radius:50%; object-fit:cover; display:block; background:var(--tonal); }
.bg { position:fixed; inset:-48px; background:url(street.jpg) center 30%/cover; filter:blur(20px) saturate(1.4) brightness(.62); z-index:-2; }
.bg2 { position:fixed; inset:0; background:linear-gradient(180deg, transparent, color-mix(in srgb, var(--page) 50%, transparent) 45%, color-mix(in srgb, var(--page) 90%, transparent) 75%); z-index:-1; }
.wrap { padding:0 var(--s5) 128px; }
.top { display:flex; align-items:center; justify-content:space-between; padding-top:var(--s4); }
.top .l { display:flex; align-items:center; gap:var(--s2); font-family:var(--plate); font-weight:600; font-size:19px; letter-spacing:.04em; }
.top .l img { width:28px; height:28px; border-radius:50%; } .top .l b { color:var(--on); font-weight:600; }
.hi { margin-top:var(--s6); font-size:15px; color:var(--soft); } .hi b { color:var(--text); font-weight:650; }

/* plate hero: tilts with the phone, a light band slides across the plate only (masked by the plate itself) */
.hero { margin:var(--s5) 0 0; position:relative; perspective:900px; }
.tilt { position:relative; transform:rotateX(calc(6deg + var(--ty) * 7deg)) rotateY(calc(var(--tx) * 9deg)); transform-style:preserve-3d; z-index:1; }
.tilt img.p { width:100%; display:block; filter:drop-shadow(0 18px 22px rgba(0,0,0,.55)); }
.shine { position:absolute; inset:0; -webkit-mask:url(plate2.png) center/100% 100%; mask:url(plate2.png) center/100% 100%; mix-blend-mode:screen; pointer-events:none;
  background:linear-gradient(105deg, transparent calc(30% + var(--tx) * 40%), rgba(255,255,255,.08) calc(40% + var(--tx) * 40%), rgba(255,244,214,.55) calc(46% + var(--tx) * 40%), rgba(255,255,255,.08) calc(52% + var(--tx) * 40%), transparent calc(62% + var(--tx) * 40%)); }
.floor { position:absolute; left:8%; right:8%; bottom:-14px; height:24px; border-radius:50%; background:radial-gradient(closest-side, rgba(0,0,0,.7), transparent); filter:blur(6px); transform:translateX(calc(var(--tx) * -10px)); }
.glow { position:absolute; left:12%; right:12%; top:18%; height:64%; background:url(plate2.png) center/cover; filter:blur(44px) saturate(1.8); opacity:.45; }
.demo .hero { animation:sway 9s ease-in-out infinite; }
@keyframes sway { 0%,100% { --tx:-.9; --ty:.15; } 50% { --tx:.9; --ty:-.25; } }
@media (prefers-reduced-motion:reduce) { .demo .hero { animation:none; } .shine { display:none; } }

/* stats as small real plates, labels underneath in the body face */
.mp { display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:var(--s3); margin-top:var(--s8); }
.st { text-align:center; }
.mini { position:relative; border-radius:9px; padding:var(--s2) 0 6px; padding:2px; background:linear-gradient(160deg, var(--gold-hi), var(--gold) 30%, var(--gold-lo) 70%, var(--gold)); box-shadow:0 10px 18px -10px var(--shade); }
.mini .in { border-radius:7px; padding:var(--s2) 0; background:radial-gradient(120% 90% at 50% 0%, #241b20, #100b0e); box-shadow:inset 0 0 0 1px rgba(233,196,106,.25), inset 0 6px 10px -6px rgba(255,255,255,.12); }
.mini .in::before, .mini .in::after { content:""; position:absolute; top:10px; width:5px; height:5px; border-radius:50%; background:radial-gradient(circle at 35% 35%, #fff, #7d7d7d); opacity:.75; }
.mini .in::before { left:10px; } .mini .in::after { right:10px; }
.mini .v { font-family:var(--plate); font-weight:600; font-size:30px; line-height:1; letter-spacing:.02em;
  background:linear-gradient(180deg, var(--gold-hi), var(--gold) 55%, #b48a33); -webkit-background-clip:text; background-clip:text; color:transparent; filter:drop-shadow(0 1px 0 rgba(0,0,0,.6)); }
.st .k { font-size:12.5px; color:var(--soft); margin-top:var(--s2); }
.xp { margin-top:var(--s6); } .xp .bar { height:6px; border-radius:3px; background:rgba(255,255,255,.1); } .xp .bar i { display:block; height:100%; border-radius:3px; background:linear-gradient(90deg, var(--pink-soft), var(--pink)); }
.xp .s { display:flex; justify-content:space-between; margin-top:var(--s2); font-size:12.5px; color:var(--soft); } .xp .s b { color:var(--text); font-weight:600; }

.sec { margin-top:var(--s8); } .sec .h { display:flex; align-items:baseline; justify-content:space-between; padding-bottom:var(--s2); border-bottom:1px solid var(--line); }
.sec .h h2 { font-family:var(--plate); font-weight:600; font-size:17px; letter-spacing:.07em; text-transform:uppercase; } .sec .h a { font-size:13.5px; color:var(--soft); font-weight:600; }
.voice { display:flex; align-items:center; gap:var(--s3); padding-top:var(--s4); } .faces { display:flex; } .faces img { width:40px; height:40px; border:2px solid var(--page); margin-left:-12px; } .faces img:first-child { margin-left:0; }
.faces img.talk { box-shadow:0 0 0 2px var(--talk); } .voice .t { flex:1; font-size:14.5px; font-weight:600; line-height:1.35; } .voice .t span { color:var(--soft); display:block; font-size:12.5px; font-weight:500; }
.join { height:40px; padding:0 var(--s4); border-radius:99px; background:var(--pink); display:flex; align-items:center; gap:6px; font-weight:650; font-size:14.5px; transition:transform .1s ease-out; } .join:active { transform:scale(.96); }
.play { margin-top:var(--s4); display:flex; align-items:center; gap:var(--s3); padding:var(--s3) var(--s4) var(--s3) var(--s3); border-radius:22px; background:var(--glass); -webkit-backdrop-filter:blur(26px) saturate(1.6); backdrop-filter:blur(26px) saturate(1.6); border:1px solid rgba(255,255,255,.1); width:100%; text-align:left; }
.play .ic { width:44px; height:44px; border-radius:14px; background:var(--tonal); color:var(--on); display:grid; place-items:center; } .play .t { flex:1; font-size:14.5px; font-weight:650; } .play .t span { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.lr { display:flex; align-items:center; gap:var(--s3); padding:var(--s3) 0; border-bottom:1px solid var(--line); }
.lr .o { font-family:var(--plate); font-weight:600; font-size:22px; width:20px; color:var(--soft); text-align:center; } .lr img { width:36px; height:36px; } .lr .t { flex:1; font-size:15px; font-weight:600; min-width:0; } .lr .t small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
.lr .x { font-family:var(--plate); font-size:20px; font-weight:500; letter-spacing:.02em; } .lr.me .o, .lr.me .x { color:var(--pink-soft); } .lr.first .o { color:var(--gold); }
nav { position:fixed; left:var(--s3); right:var(--s3); bottom:var(--s3); height:66px; display:flex; justify-content:space-around; align-items:center; border-radius:33px;
  background:rgba(30,22,26,.62); -webkit-backdrop-filter:blur(28px) saturate(1.8); backdrop-filter:blur(28px) saturate(1.8); border:1px solid rgba(255,255,255,.12); box-shadow:inset 0 1px 0 rgba(255,255,255,.14), 0 14px 40px rgba(0,0,0,.5); }
nav a { display:flex; flex-direction:column; align-items:center; gap:2px; font-size:11px; font-weight:600; color:var(--soft); width:64px; } nav a .p { width:56px; height:30px; border-radius:99px; display:grid; place-items:center; }
nav a.on { color:var(--on); } nav a.on .p { background:var(--tonal); }
"""
JS = """
// Real build: the phone's tilt drives --tx/--ty (iOS asks permission on first tap). Desktop: the pointer does.
const h = document.querySelector('.hero');
function set(x, y) { h.style.setProperty('--tx', Math.max(-1, Math.min(1, x)).toFixed(3)); h.style.setProperty('--ty', Math.max(-1, Math.min(1, y)).toFixed(3)); }
if (!document.body.classList.contains('demo') && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  addEventListener('deviceorientation', e => e.gamma != null && set(e.gamma / 25, (e.beta - 45) / 30));
  addEventListener('pointermove', e => set(e.clientX / innerWidth * 2 - 1, e.clientY / innerHeight * 2 - 1));
}
"""
TABS = [("home", "Home"), ("film", "Clips"), ("trophy", "Ranks"), ("users", "Crew"), ("user", "Me")]
def svg(n, s): return ic(n, s).replace("<svg", '<svg aria-hidden="true"', 1)
def nav(on): return '<nav aria-label="Main">' + "".join(f'<a href="#"{" class=on aria-current=page" if l == on else ""}><span class="p">{svg(t, 22)}</span>{l}</a>' for t, l in TABS) + "</nav>"
faces = "".join(f'<img class="av{" talk" if i == 1 else ""}" src="{p["av"]}" alt="">' for i, p in enumerate(vc[:4]))
lead = "".join(f'<div class="lr{" me" if r["id"] == you["id"] else ""}{" first" if i == 0 else ""}"><span class="o">{i+1}</span><img class="av" src="{r["av"]}" alt=""><span class="t">{nm(r)}<small>Level {r["level"]}</small></span><span class="x num">{k(r["xp"])}</span></div>' for i, r in enumerate(rows[:3]))
stat = lambda v, l: f'<div class="st"><div class="mini"><div class="in"><div class="v num">{v}</div></div></div><div class="k">{l}</div></div>'
body = f"""<div class="bg"></div><div class="bg2"></div><main class="wrap">
<header class="top"><div class="l"><img src="logo.png" alt="">DPGS <b>HQ</b></div><img class="av" src="{you['av']}" width="34" height="34" alt="Your profile"></header>
<p class="hi">Good evening, <b>{E(you['name'])}</b></p>
<div class="hero"><div class="glow"></div><div class="floor"></div><div class="tilt"><img class="p" src="plate2.png" alt="Your plate"><div class="shine"></div></div></div>
<div class="mp">{stat(you['level'], 'Level')}{stat('#' + str(you['weekPos']), 'This week')}{stat('#' + str(you['allPos']), 'All time')}</div>
<div class="xp"><div class="bar"><i style="width:{frac*100:.0f}%"></i></div><div class="s"><span><b class="num">{you['into']:,}</b> / {you['need']:,} XP</span><span>{E(you['next']['badge'])} at {you['next']['level']}</span></div></div>
<section class="sec"><div class="h"><h2>In voice</h2><a href="#">Main VC</a></div>
<div class="voice"><div class="faces">{faces}</div><div class="t">{len(vc)} hanging out<span>{E(vc[0]['name'])} and {len(vc)-1} others</span></div><button class="join">{svg('mic',15)} Join</button></div>
<a class="play" href="#"><span class="ic">{svg('play',18)}</span><span class="t">Play BLS<span>{H['bls']} riding right now</span></span>{svg('chev',18)}</a></section>
<section class="sec"><div class="h"><h2>Top this week</h2><a href="#">Leaderboard</a></div>{lead}</section>
</main>{nav("Home")}"""
out = "z2-home-demo.html" if DEMO else "z2-home.html"
still = "" if DEMO else "<style>.hero{--tx:-.35;--ty:.1}</style>"
open(out, "w").write(f"<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1,viewport-fit=cover'><meta name=theme-color content='#0b080a'><style>{CSS}</style>{still}</head><body class='{'demo' if DEMO else ''}'>{body}<script>{JS}</script></body></html>")
print(out)
