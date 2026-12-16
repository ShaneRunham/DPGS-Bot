"""Three completely different DPGS HQ Home directions (16 Dec): Bento, Social feed, Game menu. Real data from the saved API JSON."""
import json, html
H = json.load(open("home.json")); R = json.load(open("ranks.json")); CR = json.load(open("crew.json"))
you = H["you"]; vc = H["voice"][0]["people"]; top = R["rows"][:5]; feed = H["feed"][:4]
E = html.escape
from gen import ic, n, nm   # icons and helpers from the first mock-ups

FONTS = "@font-face { font-family:Inter; src:url(Inter-latin.woff2) format('woff2'); font-weight:100 900; } @font-face { font-family:'Instrument Serif'; src:url(serif.woff2) format('woff2'); font-style:italic; }"
RESET = FONTS + """
* { box-sizing:border-box; margin:0; padding:0; } ::-webkit-scrollbar { display:none; }
html, body { width:412px; min-height:915px; background:#050507; color:#fff; font-family:Inter, system-ui; -webkit-font-smoothing:antialiased; }
.num { font-variant-numeric:tabular-nums; } .av { border-radius:50%; object-fit:cover; display:block; background:#222; }
"""
def doc(css, body): return f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>{RESET}{css}</style></head><body>{body}</body></html>"
TABS = [("home", "Home"), ("film", "Clips"), ("trophy", "Ranks"), ("users", "Crew"), ("user", "Me")]
def tabs(cls):
    return f'<div class="{cls}">' + "".join(f'<a class="{"on" if i == 0 else ""}">{ic(t, 22)}<span>{l}</span></a>' for i, (t, l) in enumerate(TABS)) + "</div>"
frac = you["into"] / you["need"]

# ---------- 1. BENTO ---------------------------------------------------------------------------------------------
B_CSS = """
body { background:#09090b; }
.hd { display:flex; align-items:center; justify-content:space-between; padding:20px 18px 14px; }
.hd .w { font-size:26px; font-weight:900; letter-spacing:-.04em; } .hd .w span { color:#ff2d6f; } .hd .d { font-size:13px; color:#8a8a93; font-weight:600; margin-top:2px; }
.grid { display:grid; grid-template-columns:repeat(4, 1fr); grid-auto-rows:71px; gap:8px; padding:0 12px; }
.t { background:#151518; border-radius:24px; padding:14px; position:relative; overflow:hidden; display:flex; flex-direction:column; }
.lb { font-size:12px; font-weight:700; color:#8a8a93; display:flex; align-items:center; gap:6px; }
.big { font-size:44px; font-weight:800; letter-spacing:-.05em; line-height:1; } .sm { font-size:12.5px; color:#a1a1aa; font-weight:500; }
.you { grid-column:span 4; grid-row:span 2; background:linear-gradient(135deg, #ff2d6f, #c0164f); }
.you .row { display:flex; align-items:center; gap:14px; height:100%; } .you .pl { width:150px; flex:none; filter:drop-shadow(0 10px 18px rgba(0,0,0,.35)); transform:rotate(-4deg); }
.you .pl img { width:100%; display:block; border-radius:7px; } .you .lb { color:rgba(255,255,255,.75); } .you .big { font-size:50px; } .you .sm { color:rgba(255,255,255,.85); }
.you .bar { height:6px; border-radius:3px; background:rgba(0,0,0,.25); margin-top:8px; } .you .bar i { display:block; height:100%; border-radius:3px; background:#fff; }
.vc { grid-column:span 2; grid-row:span 3; } .vc .p { display:flex; align-items:center; gap:9px; margin-top:9px; font-size:13.5px; font-weight:650; }
.vc .p span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .vc .join { margin-top:auto; height:38px; border-radius:14px; background:#fff; color:#000; font-weight:750; font-size:14px; display:grid; place-items:center; }
.bls { grid-column:span 2; grid-row:span 2; background:url(bike.jpg) center/cover; } .bls::before { content:""; position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,.1), rgba(0,0,0,.75)); }
.bls > * { position:relative; } .bls .lb { color:#fff; } .bls .big { margin-top:auto; }
.ride { grid-column:span 2; grid-row:span 1; } .ride .v { margin-top:auto; font-size:15px; font-weight:700; }
.lead { grid-column:span 4; grid-row:span 2; } .lead .rows { display:grid; grid-template-columns:repeat(3, 1fr); gap:8px; margin-top:auto; }
.lead .r { display:flex; flex-direction:column; align-items:center; gap:5px; font-size:12.5px; font-weight:650; text-align:center; } .lead .r b { font-size:17px; font-weight:800; letter-spacing:-.03em; }
.lead .r span { max-width:100px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .lead .r .pos { font-size:11px; color:#8a8a93; font-weight:700; }
.clip { grid-column:span 2; grid-row:span 2; background:url(mural.jpg) center/cover; } .clip::before { content:""; position:absolute; inset:0; background:linear-gradient(180deg, transparent 40%, rgba(0,0,0,.8)); }
.clip > * { position:relative; } .clip .lb { color:#fff; margin-top:auto; }
.news { grid-column:span 2; grid-row:span 2; } .news .q { margin-top:auto; font-size:16px; font-weight:700; line-height:1.25; }
.tb { position:fixed; left:0; right:0; bottom:0; height:78px; background:#09090b; border-top:1px solid #1f1f23; display:flex; justify-content:space-around; padding-top:10px; }
.tb a { display:flex; flex-direction:column; align-items:center; gap:4px; font-size:11px; font-weight:600; color:#71717a; } .tb a.on { color:#fff; }
"""
def bento():
    a, b, c = top[0], top[1], top[2]
    vcp = "".join(f'<div class="p"><img class="av" src="{p["av"]}" width="26" height="26"><span>{nm(p)}</span></div>' for p in vc[:4])
    lead = "".join(f'<div class="r"><span class="pos">{i}</span><img class="av" src="{r["av"]}" width="34" height="34"><span>{nm(r)}</span><b class="num">{round(r["xp"]/1000,1)}k</b></div>' for i, r in ((2, b), (1, a), (3, c)))
    body = f"""<div class="hd"><div><div class="w">DPGS <span>HQ</span></div><div class="d">Wednesday · Good evening</div></div><img class="av" src="{you['av']}" width="38" height="38"></div>
<div class="grid">
<div class="t you"><div class="row"><div class="pl"><img src="plate2.png"></div><div style="flex:1"><div class="lb">LEVEL</div><div class="big num">{you['level']}</div><div class="sm">#{you['weekPos']} this week · {n(you['week'])} XP</div><div class="bar"><i style="width:{frac*100:.0f}%"></i></div></div></div></div>
<div class="t vc"><div class="lb">{ic('mic',14)} MAIN VC · {len(vc)}</div>{vcp}<div class="join">Join</div></div>
<div class="t bls"><div class="lb">{ic('play',12)} RIDING BLS</div><div class="big num">{H['bls']}</div><div class="sm" style="color:#ddd">Tap to play</div></div>
<div class="t ride"><div class="lb">{ic('flag',14)} NEXT RIDEOUT</div><div class="v">None yet</div></div>
<div class="t lead"><div class="lb">{ic('trophy',14)} TOP THIS WEEK · 4D 17H LEFT</div><div class="rows">{lead}</div></div>
<div class="t clip"><div class="lb">{ic('film',14)} TOP CLIP · Kingpin</div></div>
<div class="t news"><div class="lb">{ic('bolt',14)} LATEST</div><div class="q">New plate styles are in. Make yours.</div><div class="sm" style="margin-top:6px">TopDog69 · yesterday</div></div>
</div><div style="height:100px"></div>{tabs('tb')}"""
    return doc(B_CSS, body)

# ---------- 2. SOCIAL FEED ---------------------------------------------------------------------------------------
S_CSS = """
.hd { display:flex; align-items:center; justify-content:space-between; padding:16px 16px 10px; }
.hd .w { font-family:'Instrument Serif', serif; font-style:italic; font-size:34px; letter-spacing:-.01em; } .hd .w b { font-family:Inter; font-style:normal; font-weight:900; font-size:15px; color:#ff2d6f; margin-left:4px; vertical-align:6px; }
.hd .ic { display:flex; gap:18px; }
.stories { display:flex; gap:14px; padding:6px 16px 14px; overflow:hidden; }
.st { width:68px; flex:none; text-align:center; font-size:11.5px; color:#d4d4d8; }
.st .ring { width:66px; height:66px; border-radius:50%; padding:2.5px; background:conic-gradient(#ff2d6f, #ff8a3d, #ff2d6f); position:relative; }
.st .ring.vcr { background:conic-gradient(#23a55a, #7ee2a8, #23a55a); } .st .ring.off { background:#2a2a30; }
.st .ring img { width:100%; height:100%; border:3px solid #050507; }
.st .tag { position:absolute; left:50%; bottom:-5px; transform:translateX(-50%); font-size:9px; font-weight:900; padding:1px 6px; border-radius:6px; background:#23a55a; color:#fff; border:2px solid #050507; }
.st span { display:block; margin-top:6px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.live { margin:0 16px 14px; display:flex; align-items:center; gap:10px; padding:12px 14px; border-radius:16px; background:#131316; font-size:14px; font-weight:600; }
.live .d { width:8px; height:8px; border-radius:50%; background:#ff2d6f; } .live b { margin-left:auto; color:#ff2d6f; font-weight:700; }
.post { border-top:1px solid #1c1c20; padding:12px 0 14px; }
.post .by { display:flex; align-items:center; gap:10px; padding:0 16px; font-size:14px; font-weight:700; } .post .by span { color:#8a8a93; font-weight:500; font-size:13px; } .post .by .k { margin-left:auto; font-size:11px; font-weight:800; letter-spacing:.06em; color:#8a8a93; }
.post .img { margin-top:10px; height:330px; background-size:cover; background-position:center; }
.post .act { display:flex; align-items:center; gap:16px; padding:10px 16px 0; font-size:14px; font-weight:700; } .post .act .on { color:#ff2d6f; }
.post .cap { padding:6px 16px 0; font-size:14px; color:#d4d4d8; } .post .cap b { color:#fff; }
.lvl { display:flex; align-items:center; gap:12px; padding:14px 16px; border-top:1px solid #1c1c20; }
.lvl .t { flex:1; font-size:14px; } .lvl .t b { font-weight:700; } .lvl .t span { color:#8a8a93; font-size:13px; display:block; }
.lvl .badge { width:46px; height:46px; border-radius:14px; background:linear-gradient(135deg, #ff2d6f, #ff8a3d); display:grid; place-items:center; font-size:18px; font-weight:900; }
.lvl .pr { font-size:13px; font-weight:700; padding:7px 12px; border-radius:99px; background:#1a1a1e; }
.tb { position:fixed; left:0; right:0; bottom:0; height:76px; background:rgba(5,5,7,.92); border-top:1px solid #1c1c20; display:flex; justify-content:space-around; padding-top:12px; }
.tb a { color:#8a8a93; } .tb a span { display:none; } .tb a.on { color:#fff; }
"""
def social():
    ppl = [p for p in CR["people"] if p.get("on")][:7]
    vids = {p["id"] for p in vc}
    order = [p for p in vc] + [p for p in ppl if p["id"] not in vids]
    st = f'<div class="st"><div class="ring off"><img class="av" src="{you["av"]}"></div><span>You</span></div>' + "".join(
        f'<div class="st"><div class="ring{" vcr" if p["id"] in vids else ""}"><img class="av" src="{p["av"]}">{"<span class=tag>VC</span>" if p["id"] in vids else ""}</div><span>{nm(p)}</span></div>' for p in order[:6])
    f0, f1 = feed[0], feed[1]
    body = f"""<div class="hd"><div class="w">DPGS<b>HQ</b></div><div class="ic">{ic('bolt',24)}{ic('mic',24)}</div></div>
<div class="stories">{st}</div>
<div class="live"><span class="d"></span>{H['bls']} riding BLS · {len(vc)} in Main VC<b>Join</b></div>
<div class="post"><div class="by"><img class="av" src="{top[0]['av']}" width="34" height="34">{nm(top[0])}<span>· 2d</span><span class="k">CLIP</span></div>
<div class="img" style="background-image:url(mural.jpg)"></div>
<div class="act"><span class="on">🔥 20</span><span>{ic('bolt',18)}</span><span style="margin-left:auto">{ic('flag',18)}</span></div>
<div class="cap"><b>{nm(top[0])}</b> crew day out 📸</div></div>
<div class="lvl"><img class="av" src="{f0['who']['av']}" width="40" height="40"><div class="t"><b>{nm(f0['who'])}</b> hit level {f0['level']}<span>{f0['ago']} ago</span></div><span class="pr">🔥 Props</span><div class="badge num">{f0['level']}</div></div>
<div class="lvl"><img class="av" src="{f1['who']['av']}" width="40" height="40"><div class="t"><b>{nm(f1['who'])}</b> hit level {f1['level']}<span>{f1['ago']} ago</span></div><span class="pr">🔥 7</span><div class="badge num">{f1['level']}</div></div>
<div class="post"><div class="by"><img class="av" src="{you['av']}" width="34" height="34">{E(you['name'])}<span>· yesterday</span><span class="k">ANNOUNCEMENT</span></div>
<div class="img" style="background-image:url(news.jpg);height:260px;background-position:center 25%"></div>
<div class="cap" style="padding-top:10px"><b>New plate styles</b> are in. Make yours in the app.</div></div>
<div style="height:90px"></div>{tabs('tb')}"""
    return doc(S_CSS, body)

# ---------- 3. GAME MENU -----------------------------------------------------------------------------------------
M_CSS = """
html, body { height:915px; overflow:hidden; }
.bg { position:absolute; inset:0; background:url(bike.jpg) 62% center/cover; }
.bg::after { content:""; position:absolute; inset:0; background:linear-gradient(90deg, rgba(5,5,8,.95) 0%, rgba(5,5,8,.7) 45%, rgba(5,5,8,.15) 100%), linear-gradient(180deg, rgba(5,5,8,.6), transparent 25%, transparent 70%, rgba(5,5,8,.95)); }
.wrap { position:relative; height:915px; padding:18px 18px 0; }
.pc { display:flex; align-items:center; gap:12px; }
.pc .ring { width:58px; height:58px; border-radius:50%; padding:3px; background:conic-gradient(#ff2d6f 0 FRAC%, rgba(255,255,255,.15) FRAC% 100%); }
.pc .ring img { width:100%; height:100%; border:3px solid #0a0a0d; }
.pc .nm { font-size:19px; font-weight:900; font-style:italic; text-transform:uppercase; letter-spacing:-.01em; } .pc .sub { font-size:12px; font-weight:700; color:rgba(255,255,255,.65); letter-spacing:.06em; text-transform:uppercase; margin-top:2px; }
.pc .lv { margin-left:auto; text-align:right; } .pc .lv b { display:block; font-size:30px; font-weight:900; font-style:italic; line-height:1; } .pc .lv span { font-size:11px; font-weight:800; letter-spacing:.1em; color:#ff2d6f; }
.xp { margin-top:10px; height:4px; background:rgba(255,255,255,.15); } .xp i { display:block; height:100%; background:#ff2d6f; }
.xpl { display:flex; justify-content:space-between; font-size:11px; font-weight:700; letter-spacing:.06em; color:rgba(255,255,255,.55); margin-top:6px; }
.online { margin-top:22px; display:inline-flex; align-items:center; gap:8px; font-size:12px; font-weight:800; letter-spacing:.1em; padding:6px 10px; background:rgba(255,255,255,.1); transform:skewX(-10deg); }
.online i { width:7px; height:7px; border-radius:50%; background:#3ddc84; }
.menu { margin-top:22px; display:flex; flex-direction:column; gap:4px; }
.mi { display:flex; align-items:center; gap:14px; height:60px; padding:0 16px; transform:skewX(-10deg); position:relative; }
.mi > * { transform:skewX(10deg); }
.mi .t { font-size:30px; font-weight:900; font-style:italic; text-transform:uppercase; letter-spacing:-.03em; color:rgba(255,255,255,.88); }
.mi .s { margin-left:auto; font-size:12px; font-weight:700; color:rgba(255,255,255,.55); letter-spacing:.05em; text-transform:uppercase; }
.mi.on { background:linear-gradient(90deg, #ff2d6f, rgba(255,45,111,.55) 70%, transparent); }
.mi.on .t, .mi.on .s { color:#fff; }
.ticker { position:absolute; left:0; right:0; bottom:0; height:96px; padding:0 18px; background:linear-gradient(180deg, transparent, rgba(5,5,8,.9) 30%); }
.ticker .row { position:absolute; bottom:24px; left:18px; right:18px; display:flex; align-items:center; gap:10px; font-size:13px; font-weight:600; color:rgba(255,255,255,.8); white-space:nowrap; overflow:hidden; }
.ticker .k { flex:none; font-size:11px; font-weight:900; letter-spacing:.1em; color:#000; background:#fff; padding:3px 8px; transform:skewX(-10deg); }
.ticker .row span b { color:#fff; } .ticker .sep { color:#ff2d6f; }
.keys { position:absolute; right:18px; bottom:64px; display:flex; gap:12px; font-size:11px; font-weight:800; letter-spacing:.08em; color:rgba(255,255,255,.55); }
"""
def game():
    items = [("Play BLS", f"{H['bls']} riding", 1), ("Join voice", f"{len(vc)} in Main VC", 0), ("Leaderboard", f"#{you['weekPos']} this week", 0),
             ("Clips", "7 today", 0), ("The crew", "39 riders", 0), ("My plate", "Blackest", 0)]
    menu = "".join(f'<div class="mi{" on" if o else ""}"><span class="t">{t}</span><span class="s">{s}</span></div>' for t, s, o in items)
    tick = ' <span class="sep">/</span> '.join(f'<span><b>{nm(f["who"])}</b> hit level {f["level"]}</span>' for f in feed)
    body = f"""<div class="bg"></div><div class="wrap">
<div class="pc"><div class="ring"><img class="av" src="{you['av']}"></div><div><div class="nm">{E(you['name'])}</div><div class="sub">Elite · DPGS Staff</div></div><div class="lv"><b class="num">{you['level']}</b><span>LEVEL</span></div></div>
<div class="xp"><i style="width:{frac*100:.0f}%"></i></div><div class="xpl"><span>{n(you['into'])} / {n(you['need'])} XP</span><span>Next badge · lvl {you['next']['level']}</span></div>
<div class="online"><i></i>{H['bls']} ONLINE · {len(vc)} IN VOICE</div>
<div class="menu">{menu}</div>
</div><div class="ticker"><div class="row"><span class="k">CREW</span>{tick}</div></div>"""
    return doc(M_CSS.replace("FRAC", f"{frac*100:.0f}"), body)

for name, f in [("x1-bento", bento), ("x2-social", social), ("x3-game", game)]:
    open(f"{name}.html", "w").write(f())
print("ok")

# ---------- X4: mix of all three (game player card + ticker, social stories + props, bento tiles) -----------------
X_CSS = """
body { background:#09090b; }
.top { position:relative; padding:16px 16px 0; }
.top::before { content:""; position:absolute; left:0; right:0; top:0; height:250px; background:url(bike.jpg) 60% 40%/cover; opacity:.35;
  -webkit-mask-image:linear-gradient(180deg, #000 20%, transparent); mask-image:linear-gradient(180deg, #000 20%, transparent); }
.top > * { position:relative; }
.pc { display:flex; align-items:center; gap:12px; }
.pc .ring { width:54px; height:54px; border-radius:50%; padding:3px; background:conic-gradient(#ff2d6f 0 FRAC%, rgba(255,255,255,.15) FRAC% 100%); }
.pc .ring img { width:100%; height:100%; border:3px solid #0a0a0d; }
.pc .nm { font-size:19px; font-weight:900; font-style:italic; text-transform:uppercase; letter-spacing:-.01em; } .pc .sub { font-size:11.5px; font-weight:700; color:rgba(255,255,255,.65); letter-spacing:.06em; text-transform:uppercase; margin-top:2px; }
.pc .lv { margin-left:auto; text-align:right; } .pc .lv b { display:block; font-size:32px; font-weight:900; font-style:italic; line-height:1; } .pc .lv span { font-size:10.5px; font-weight:800; letter-spacing:.1em; color:#ff2d6f; }
.xp { margin-top:10px; height:4px; background:rgba(255,255,255,.15); border-radius:2px; } .xp i { display:block; height:100%; background:#ff2d6f; border-radius:2px; }
.xpl { display:flex; justify-content:space-between; font-size:10.5px; font-weight:700; letter-spacing:.06em; color:rgba(255,255,255,.55); margin-top:5px; text-transform:uppercase; }
.stories { display:flex; gap:12px; padding:14px 16px 12px; overflow:hidden; }
.st { width:58px; flex:none; text-align:center; font-size:11px; color:#d4d4d8; }
.st .ring { width:56px; height:56px; border-radius:50%; padding:2.5px; background:#2a2a30; position:relative; } .st .ring.vcr { background:conic-gradient(#23a55a, #7ee2a8, #23a55a); } .st .ring.onl { background:conic-gradient(#ff2d6f, #ff8a3d, #ff2d6f); }
.st .ring img { width:100%; height:100%; border:3px solid #09090b; }
.st .tag { position:absolute; left:50%; bottom:-5px; transform:translateX(-50%); font-size:8.5px; font-weight:900; padding:1px 5px; border-radius:6px; background:#23a55a; border:2px solid #09090b; }
.st span { display:block; margin-top:5px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.grid { display:grid; grid-template-columns:repeat(4, 1fr); grid-auto-rows:64px; gap:8px; padding:0 12px; }
.t { background:#151518; border-radius:22px; padding:13px 14px; position:relative; overflow:hidden; display:flex; flex-direction:column; }
.lb { font-size:11.5px; font-weight:700; color:#8a8a93; display:flex; align-items:center; gap:6px; text-transform:uppercase; letter-spacing:.03em; }
.play { grid-column:span 4; grid-row:span 2; background:url(bike.jpg) center 45%/cover; padding:0; }
.play::before { content:""; position:absolute; inset:0; background:linear-gradient(100deg, rgba(5,5,8,.95), rgba(5,5,8,.55) 55%, rgba(5,5,8,.1)); }
.play .in { position:relative; padding:14px 16px; height:100%; display:flex; flex-direction:column; }
.play .k { font-size:11px; font-weight:800; letter-spacing:.12em; color:#ff2d6f; } .play .tt { font-size:34px; font-weight:900; font-style:italic; text-transform:uppercase; letter-spacing:-.03em; line-height:1; margin-top:4px; transform:skewX(-6deg); }
.play .s { margin-top:auto; font-size:12.5px; font-weight:600; color:rgba(255,255,255,.8); }
.play .go { position:absolute; right:14px; top:50%; transform:translateY(-50%); width:48px; height:48px; border-radius:50%; background:#ff2d6f; display:grid; place-items:center; }
.vc { grid-column:span 2; grid-row:span 2; } .vc .fc { display:flex; margin-top:10px; } .vc .fc img { width:30px; height:30px; border:2px solid #151518; margin-left:-8px; } .vc .fc img:first-child { margin-left:0; }
.vc .join { margin-top:auto; height:32px; border-radius:12px; background:#fff; color:#000; font-weight:750; font-size:13.5px; display:grid; place-items:center; }
.lead { grid-column:span 2; grid-row:span 2; } .lead .r { display:flex; align-items:center; gap:8px; font-size:12.5px; font-weight:650; margin-top:6px; }
.lead .r span { flex:1; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .lead .r b { font-weight:800; } .lead .r i { font-style:normal; color:#8a8a93; width:10px; font-weight:800; } .lead .r.me { color:#ff2d6f; }
.clip { grid-column:span 2; grid-row:span 2; background:url(mural.jpg) center/cover; } .clip::before { content:""; position:absolute; inset:0; background:linear-gradient(180deg, transparent 35%, rgba(0,0,0,.85)); }
.clip > * { position:relative; } .clip .b { margin-top:auto; display:flex; align-items:center; justify-content:space-between; font-size:12.5px; font-weight:700; }
.props { display:inline-flex; align-items:center; gap:4px; height:26px; padding:0 9px; border-radius:99px; font-size:12px; font-weight:800; background:rgba(255,45,111,.18); border:1px solid rgba(255,45,111,.5); color:#ff8fb0; }
.news { grid-column:span 2; grid-row:span 2; } .news .q { margin-top:auto; font-size:14.5px; font-weight:700; line-height:1.25; } .news .sm { font-size:11.5px; color:#8a8a93; margin-top:4px; }
.sm1 { grid-column:span 2; grid-row:span 1; } .sm1 .v { margin-top:auto; font-size:13.5px; font-weight:700; }
.ticker { position:fixed; left:0; right:0; bottom:74px; height:34px; display:flex; align-items:center; gap:10px; padding:0 14px; background:#09090b; border-top:1px solid #1f1f23; font-size:12.5px; font-weight:600; color:rgba(255,255,255,.8); white-space:nowrap; overflow:hidden; }
.ticker .k { flex:none; font-size:10.5px; font-weight:900; letter-spacing:.1em; color:#000; background:#fff; padding:2px 7px; transform:skewX(-10deg); } .ticker b { color:#fff; } .ticker .sep { color:#ff2d6f; }
.tb { position:fixed; left:0; right:0; bottom:0; height:74px; background:#09090b; border-top:1px solid #1f1f23; display:flex; justify-content:space-around; padding-top:10px; }
.tb a { display:flex; flex-direction:column; align-items:center; gap:4px; font-size:11px; font-weight:600; color:#71717a; } .tb a.on { color:#fff; }
"""
def mix():
    ppl = [p for p in CR["people"] if p.get("on")]
    vids = {p["id"] for p in vc}
    order = vc + [p for p in ppl if p["id"] not in vids and p["id"] != you["id"]]
    st = "".join(f'<div class="st"><div class="ring {"vcr" if p["id"] in vids else "onl"}"><img class="av" src="{p["av"]}">{"<span class=tag>VC</span>" if p["id"] in vids else ""}</div><span>{nm(p)}</span></div>' for p in order[:6])
    fc = "".join(f'<img class="av" src="{p["av"]}">' for p in vc[:4])
    lead = "".join(f'<div class="r{" me" if r["id"] == you["id"] else ""}"><i>{i+1}</i><img class="av" src="{r["av"]}" width="22" height="22"><span>{nm(r)}</span><b class="num">{round(r["xp"]/1000,1)}k</b></div>' for i, r in enumerate(top[:3]))
    tick = ' <span class="sep">/</span> '.join(f'<span><b>{nm(f["who"])}</b> hit level {f["level"]}</span>' for f in feed)
    body = f"""<div class="top">
<div class="pc"><div class="ring"><img class="av" src="{you['av']}"></div><div><div class="nm">{E(you['name'])}</div><div class="sub">Elite · DPGS Staff</div></div><div class="lv"><b class="num">{you['level']}</b><span>LEVEL</span></div></div>
<div class="xp"><i style="width:{frac*100:.0f}%"></i></div><div class="xpl"><span>{n(you['into'])} / {n(you['need'])} XP</span><span>#{you['weekPos']} this week</span></div></div>
<div class="stories">{st}</div>
<div class="grid">
<div class="t play"><div class="in"><div class="k">BLS · LIVE</div><div class="tt">Play BLS</div><div class="s">{H['bls']} riding right now</div></div><div class="go">{ic('play',18)}</div></div>
<div class="t vc"><div class="lb">{ic('mic',13)} Main VC · {len(vc)}</div><div class="fc">{fc}</div><div class="join">Join</div></div>
<div class="t lead"><div class="lb">{ic('trophy',13)} This week</div>{lead}</div>
<div class="t clip"><div class="lb" style="color:#fff">{ic('film',13)} Top clip</div><div class="b"><span>{nm(top[0])}</span><span class="props">🔥 20</span></div></div>
<div class="t news"><div class="lb">{ic('bolt',13)} Latest</div><div class="q">New plate styles are in. Make yours.</div><div class="sm">TopDog69 · yesterday</div></div>
<div class="t sm1"><div class="lb">{ic('flag',13)} Next rideout</div><div class="v">None yet · <span style="color:#ff2d6f">Get pinged</span></div></div>
<div class="t sm1"><div class="lb">{ic('play',11)} Music</div><div class="v">Flavibot · <span style="color:#ff2d6f">Open</span></div></div>
</div><div style="height:130px"></div>
<div class="ticker"><span class="k">CREW</span>{tick}</div>{tabs('tb')}"""
    return doc(X_CSS.replace("FRAC", f"{frac*100:.0f}"), body)
open("x4-mix.html", "w").write(mix())
