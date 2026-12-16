"""Three from-scratch DPGS HQ Home mock-ups (Weather / Sports / Garage), real data. Static, for Shane to pick from."""
import json, html
H = json.load(open("home.json")); R = json.load(open("ranks.json"))
you = H["you"]; vc = H["voice"][0]["people"]; top = R["rows"][:5]; feed = H["feed"][:4]
E = html.escape
ICON = {
 "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>',
 "film": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4"/>',
 "trophy": '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"/>',
 "users": '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M21.5 20a6.5 6.5 0 0 0-4-6"/>',
 "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 "mic": '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>',
 "bolt": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 "chev": '<path d="m9 6 6 6-6 6"/>',
 "play": '<path d="M7 4v16l13-8z" fill="currentColor"/>',
 "up": '<path d="M12 19V5M5 12l7-7 7 7"/>',
 "flag": '<path d="M5 21V4h11l-2 4 2 4H5"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
}
def ic(n, s=18, w=2): return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">{ICON[n]}</svg>'
def nm(p): return E(p["name"])
def n(x): return f"{x:,}"

BASE = """
@font-face { font-family:Inter; src:url(Inter-latin.woff2) format('woff2'); font-weight:100 900; }
* { box-sizing:border-box; margin:0; padding:0; } ::-webkit-scrollbar { display:none; } html { scrollbar-width:none; }
html, body { width:412px; height:915px; overflow:hidden; background:#050507; color:#fff; font-family:Inter, system-ui; -webkit-font-smoothing:antialiased; }
.num { font-variant-numeric:tabular-nums; }
.glass { background:rgba(255,255,255,.07); -webkit-backdrop-filter:blur(30px) saturate(180%); backdrop-filter:blur(30px) saturate(180%);
  border:1px solid rgba(255,255,255,.12); box-shadow:inset 0 1px 0 rgba(255,255,255,.16), inset 0 -1px 0 rgba(255,255,255,.03); border-radius:26px; }
.cap { display:flex; align-items:center; gap:6px; font-size:12px; font-weight:600; letter-spacing:.02em; color:rgba(255,255,255,.55); text-transform:uppercase; }
.hair { height:1px; background:rgba(255,255,255,.1); }
.av { border-radius:50%; object-fit:cover; display:block; background:#222; }
.tabbar { position:absolute; left:16px; right:16px; bottom:18px; height:64px; display:flex; align-items:center; justify-content:space-around; padding:0 6px;
  border-radius:32px; background:rgba(28,28,34,.55); -webkit-backdrop-filter:blur(30px) saturate(180%); backdrop-filter:blur(30px) saturate(180%);
  border:1px solid rgba(255,255,255,.14); box-shadow:inset 0 1px 0 rgba(255,255,255,.18), 0 12px 40px rgba(0,0,0,.45); }
.tabbar a { display:flex; flex-direction:column; align-items:center; gap:3px; font-size:10.5px; font-weight:600; color:rgba(255,255,255,.6); width:64px; padding:7px 0; border-radius:24px; }
.tabbar a.on { color:#ff2d6f; background:rgba(255,255,255,.09); }
.pinkbtn { display:inline-flex; align-items:center; justify-content:center; gap:6px; height:38px; padding:0 16px; border-radius:99px; background:#ff2d6f; color:#fff; font-weight:650; font-size:14px; }
.ghost { display:inline-flex; align-items:center; justify-content:center; gap:6px; height:38px; padding:0 16px; border-radius:99px; background:rgba(255,255,255,.12); color:#fff; font-weight:600; font-size:14px; border:1px solid rgba(255,255,255,.14); }
"""
def tabbar():
    t = [("home","Home",1),("film","Clips",0),("trophy","Ranks",0),("users","Crew",0),("user","Me",0)]
    return '<div class="tabbar">' + "".join(f'<a class="{"on" if o else ""}">{ic(i,22)}{l}</a>' for i,l,o in t) + "</div>"
def page(css, body): return f"<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>{BASE}{css}</style></head><body>{body}{tabbar()}</body></html>"

# ---------- A: WEATHER -------------------------------------------------------------------------------------------
A_CSS = """
.bg { position:absolute; inset:0; background:url(street.jpg) center 30%/cover; }
.bg::after { content:""; position:absolute; inset:0; background:linear-gradient(180deg, rgba(5,5,8,.25) 0%, rgba(5,5,8,.15) 30%, rgba(5,5,8,.7) 55%, rgba(5,5,8,.92) 100%); }
.wrap { position:relative; padding:0 16px; }
.top { display:flex; align-items:center; justify-content:space-between; padding:18px 4px 0; font-weight:700; font-size:15px; }
.top .l { display:flex; align-items:center; gap:8px; } .top img.logo { width:24px; height:24px; border-radius:50%; }
.hero { text-align:center; padding:34px 0 26px; text-shadow:0 2px 20px rgba(0,0,0,.35); }
.hero .where { font-size:22px; font-weight:600; letter-spacing:-.01em; }
.hero .big { font-size:104px; font-weight:200; letter-spacing:-.05em; line-height:1; margin:2px 0 2px 18px; }
.hero .sub { font-size:17px; font-weight:600; color:rgba(255,255,255,.9); }
.hero .sub2 { font-size:15px; color:rgba(255,255,255,.72); margin-top:2px; }
.mod { padding:12px 16px 14px; margin-bottom:10px; }
.mod .cap { padding-bottom:10px; }
.vrow { display:flex; justify-content:space-between; padding-top:12px; }
.vp { display:flex; flex-direction:column; align-items:center; gap:7px; width:70px; font-size:13px; font-weight:600; }
.vp span { max-width:70px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .vp em { font-style:normal; font-size:12px; color:rgba(255,255,255,.55); font-weight:500; }
.two { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin-bottom:10px; }
.sq { padding:12px 16px 14px; height:150px; display:flex; flex-direction:column; }
.sq .v { font-size:44px; font-weight:300; letter-spacing:-.03em; margin-top:6px; } .sq .d { margin-top:auto; font-size:13px; color:rgba(255,255,255,.75); line-height:1.35; }
.lvbar { height:5px; border-radius:3px; background:rgba(255,255,255,.15); margin-top:10px; overflow:hidden; } .lvbar i { display:block; height:100%; width:24%; background:#fff; border-radius:3px; }
.lrow { display:flex; align-items:center; gap:12px; padding:9px 0; font-size:15px; font-weight:600; }
.lrow .p { width:14px; color:rgba(255,255,255,.55); font-size:14px; } .lrow .rng { flex:1; height:5px; border-radius:3px; background:rgba(255,255,255,.12); position:relative; }
.lrow .rng i { position:absolute; left:0; top:0; bottom:0; border-radius:3px; background:linear-gradient(90deg, rgba(255,255,255,.5), #fff); }
.lrow .x { width:62px; text-align:right; } .lrow .nm { width:96px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.lrow.me .x, .lrow.me .nm { color:#ff2d6f; } .lrow.me .rng i { background:#ff2d6f; }
"""
def A():
    mx = top[0]["xp"]
    vp = "".join(f'<div class="vp"><img class="av" src="{p["av"]}" width="44" height="44"><span>{nm(p)}</span><em>Lvl {p["level"]}</em></div>' for p in vc[:4])
    rows = "".join(f'<div class="hair"></div><div class="lrow{" me" if r["id"]==you["id"] else ""}"><span class="p num">{i+1}</span><img class="av" src="{r["av"]}" width="28" height="28"><span class="nm">{nm(r)}</span><span class="rng"><i style="width:{r["xp"]/mx*100:.0f}%"></i></span><span class="x num">{n(r["xp"])}</span></div>' for i,r in enumerate(top[:4]))
    body = f"""<div class="bg"></div><div class="wrap">
<div class="top"><div class="l"><img class="logo" src="logo.png">DPGS HQ</div><img class="av" src="{you['av']}" width="32" height="32"></div>
<div class="hero"><div class="where">Riding BLS</div><div class="big num">{H['bls']}</div>
<div class="sub">{len(vc)} in Main VC · Kingpin leads the week</div><div class="sub2">Good evening, {E(you['name'])}</div></div>
<div class="glass mod"><div class="cap">{ic('mic',14)} In voice now</div><div class="hair"></div><div class="vrow">{vp}</div>
<div style="display:flex;gap:8px;margin-top:14px"><span class="pinkbtn" style="flex:1">Join Main VC</span><span class="ghost">Play BLS</span></div></div>
<div class="two"><div class="glass sq"><div class="cap">{ic('bolt',14)} Your level</div><div class="v num">{you['level']}</div><div class="lvbar"><i></i></div><div class="d">{n(you['into'])} of {n(you['need'])} XP<br>Next badge at {you['next']['level']}</div></div>
<div class="glass sq"><div class="cap">{ic('trophy',14)} This week</div><div class="v num">#{you['weekPos']}</div><div class="d">{n(you['week'])} XP<br>#{you['allPos']} all time</div></div></div>
<div class="glass mod"><div class="cap">{ic('clock',14)} Top this week · resets in 4d</div>{rows}</div>
</div>"""
    return page(A_CSS, body)

# ---------- B: SPORTS --------------------------------------------------------------------------------------------
B_CSS = """
body { background:#050507; } body::before { content:""; position:absolute; left:-40px; right:-40px; top:-40px; height:560px; background:url(street.jpg) center 60%/cover; filter:blur(28px) saturate(1.3) brightness(.6); -webkit-mask-image:linear-gradient(180deg,#000 40%,transparent); mask-image:linear-gradient(180deg,#000 40%,transparent); }
.wrap { position:relative; }
.wrap { padding:0 16px; }
.top { display:flex; align-items:flex-end; justify-content:space-between; padding:22px 4px 14px; }
.top h1 { font-size:34px; font-weight:800; letter-spacing:-.03em; } .top .d { font-size:13px; font-weight:600; color:rgba(255,255,255,.5); text-transform:uppercase; letter-spacing:.04em; margin-bottom:2px; }
.score { padding:14px 16px 16px; position:relative; overflow:hidden; }
.score::before { content:""; position:absolute; inset:0; background:url(street.jpg) center/cover; opacity:.22; filter:blur(18px) saturate(1.3); z-index:-1; }
.score .head { display:flex; justify-content:space-between; align-items:center; }
.live { display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:700; color:#ff2d6f; letter-spacing:.04em; }
.live i { width:7px; height:7px; border-radius:50%; background:#ff2d6f; }
.vs { display:grid; grid-template-columns:1fr auto 1fr; align-items:center; margin-top:16px; }
.side { display:flex; flex-direction:column; align-items:center; gap:8px; text-align:center; }
.side .nm { font-size:14px; font-weight:650; max-width:120px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .side .lv { font-size:12px; color:rgba(255,255,255,.5); }
.mid { text-align:center; } .mid .xp { white-space:nowrap; font-size:27px; font-weight:750; letter-spacing:-.04em; line-height:1; } .mid .xp span { color:rgba(255,255,255,.35); font-weight:400; margin:0 5px; }
.mid .gap { font-size:12px; color:rgba(255,255,255,.55); margin-top:6px; }
.statline { display:grid; grid-template-columns:repeat(4,1fr); margin-top:10px; padding:14px 4px; }
.st { text-align:center; } .st + .st { border-left:1px solid rgba(255,255,255,.1); } .st .v { font-size:24px; font-weight:750; letter-spacing:-.03em; } .st .l { font-size:11px; color:rgba(255,255,255,.5); font-weight:600; margin-top:2px; text-transform:uppercase; letter-spacing:.03em; }
.sect { display:flex; justify-content:space-between; align-items:baseline; margin:22px 4px 10px; } .sect h2 { font-size:20px; font-weight:750; letter-spacing:-.02em; } .sect a { font-size:14px; color:rgba(255,255,255,.55); font-weight:600; }
.rail { display:flex; gap:10px; overflow:hidden; }
.tile { width:150px; flex:none; padding:12px 14px; height:112px; display:flex; flex-direction:column; }
.tile .k { font-size:12px; color:rgba(255,255,255,.55); font-weight:600; } .tile .v { font-size:30px; font-weight:750; letter-spacing:-.03em; margin-top:auto; } .tile .s { font-size:12px; color:rgba(255,255,255,.6); }
.faces { display:flex; margin-top:auto; } .faces img { width:26px; height:26px; border:2px solid #17171c; margin-left:-7px; } .faces img:first-child { margin-left:0; }
.pbp { padding:4px 16px; } .ev { display:flex; align-items:center; gap:12px; padding:11px 0; } .ev + .ev { border-top:1px solid rgba(255,255,255,.08); }
.ev .t { flex:1; font-size:14px; } .ev .t b { font-weight:650; } .ev .t span { color:rgba(255,255,255,.5); }
.ev .lvl { font-size:15px; font-weight:750; min-width:34px; text-align:center; padding:3px 8px; border-radius:8px; background:rgba(255,255,255,.08); }
"""
def B():
    a, b = top[0], top[1]
    tiles = (f'<div class="glass tile"><div class="k">Riding BLS</div><div class="v num">{H["bls"]}</div><div class="s">players now</div></div>'
             f'<div class="glass tile"><div class="k">Main VC</div><div class="faces">' + "".join(f'<img class="av" src="{p["av"]}">' for p in vc[:4]) + f'</div><div class="s" style="margin-top:6px">{len(vc)} talking · Join</div></div>'
             f'<div class="glass tile"><div class="k">Next rideout</div><div class="v" style="font-size:18px">None yet</div><div class="s">Get pinged</div></div>')
    evs = "".join(f'<div class="ev"><img class="av" src="{f["who"]["av"]}" width="34" height="34"><div class="t"><b>{nm(f["who"])}</b> levelled up<br><span>{f["ago"]} ago</span></div><div class="lvl num">{f["level"]}</div></div>' for f in feed)
    body = f"""<div class="wrap">
<div class="top"><div><div class="d">Wednesday 16 Dec</div><h1>Tonight</h1></div><img class="av" src="{you['av']}" width="36" height="36" style="margin-bottom:4px"></div>
<div class="glass score"><div class="head"><span class="cap">Weekly leaderboard</span><span class="live"><i></i>LIVE · 4D 17H LEFT</span></div>
<div class="vs"><div class="side"><img class="av" src="{a['av'].replace('128','256')}" width="54" height="54"><div class="nm">{nm(a)}</div><div class="lv">1st · Lvl {a['level']}</div></div>
<div class="mid"><div class="xp num">{round(a['xp']/1000,1)}k<span>–</span>{round(b['xp']/1000,1)}k</div><div class="gap">XP this week</div></div>
<div class="side"><img class="av" src="{b['av'].replace('128','256')}" width="54" height="54"><div class="nm">{nm(b)}</div><div class="lv">2nd · Lvl {b['level']}</div></div></div></div>
<div class="glass statline"><div class="st"><div class="v num">{you['level']}</div><div class="l">Level</div></div><div class="st"><div class="v num">#{you['weekPos']}</div><div class="l">This week</div></div><div class="st"><div class="v num">{round(you['week']/1000,1)}k</div><div class="l">XP week</div></div><div class="st"><div class="v num">#{you['allPos']}</div><div class="l">All time</div></div></div>
<div class="sect"><h2>Live now</h2><a>See all</a></div><div class="rail">{tiles}</div>
<div class="sect"><h2>Crew activity</h2><a>All</a></div><div class="glass pbp">{evs}</div>
</div>"""
    return page(B_CSS, body)

# ---------- C: GARAGE --------------------------------------------------------------------------------------------
C_CSS = """
.bg { position:absolute; inset:0; height:520px; background:url(bike.jpg) center 40%/cover; filter:blur(2px) saturate(1.2) brightness(.7); }
.bg2 { position:absolute; inset:0; background:linear-gradient(180deg, rgba(5,5,8,.35) 0%, rgba(5,5,8,.2) 25%, rgba(5,5,8,.85) 48%, #050507 62%); }
.wrap { position:relative; padding:0 16px; }
.top { display:flex; align-items:center; justify-content:space-between; padding:18px 4px 0; font-weight:700; font-size:15px; }
.top .l { display:flex; align-items:center; gap:8px; } .top img.logo { width:24px; height:24px; border-radius:50%; }
.id { margin-top:26px; display:flex; align-items:center; gap:12px; }
.id .t1 { font-size:28px; font-weight:800; letter-spacing:-.03em; } .id .t2 { font-size:14px; color:rgba(255,255,255,.7); font-weight:500; margin-top:2px; }
.dot { display:inline-block; width:8px; height:8px; border-radius:50%; background:#ff999e; margin-right:6px; }
.plate { margin:22px auto 0; width:300px; transform:perspective(900px) rotateX(10deg); filter:drop-shadow(0 24px 30px rgba(0,0,0,.6)); }
.plate img { width:100%; display:block; border-radius:10px; }
.refl { width:300px; height:40px; margin:0 auto; background:url(plate2.png) center top/300px auto; transform:scaleY(-1); opacity:.12; -webkit-mask-image:linear-gradient(0deg, #000, transparent); mask-image:linear-gradient(0deg, #000, transparent); filter:blur(1px); }
.grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; margin-top:6px; }
.w { aspect-ratio:1; padding:14px; display:flex; flex-direction:column; }
.w .v { font-size:40px; font-weight:750; letter-spacing:-.04em; line-height:1; margin-top:auto; } .w .s { font-size:13px; color:rgba(255,255,255,.65); margin-top:4px; }
.ring { width:64px; height:64px; margin-top:auto; position:relative; } .ring b { position:absolute; inset:0; display:grid; place-items:center; font-size:20px; font-weight:750; }
.faces { display:flex; flex-wrap:wrap; gap:6px; margin-top:auto; } .faces img { width:34px; height:34px; }
.w .cta { margin-top:10px; align-self:flex-start; height:30px; padding:0 12px; font-size:13px; }
"""
def C():
    frac = you["into"] / you["need"]; C_ = 2 * 3.14159 * 27
    ring = f'<svg width="64" height="64" viewBox="0 0 64 64"><circle cx="32" cy="32" r="27" stroke="rgba(255,255,255,.14)" stroke-width="7" fill="none"/><circle cx="32" cy="32" r="27" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" stroke-dasharray="{C_*frac:.1f} {C_:.1f}" transform="rotate(-90 32 32)"/></svg>'
    faces = "".join(f'<img class="av" src="{p["av"]}">' for p in vc[:4])
    body = f"""<div class="bg"></div><div class="bg2"></div><div class="wrap">
<div class="top"><div class="l"><img class="logo" src="logo.png">DPGS HQ</div><span class="ghost" style="height:32px;font-size:13px">Edit plate</span></div>
<div class="plate"><img src="plate2.png"></div><div class="refl"></div>
<div class="id"><img class="av" src="{you['av']}" width="52" height="52"><div><div class="t1">{E(you['name'])}</div><div class="t2"><span class="dot"></span>Elite · Level {you['level']} · #{you['weekPos']} this week</div></div></div>
<div class="grid" style="margin-top:18px">
<div class="glass w"><div class="cap">{ic('mic',14)} Main VC</div><div class="faces">{faces}</div><span class="pinkbtn cta">Join</span></div>
<div class="glass w"><div class="cap">{ic('bolt',14)} Next badge</div><div class="ring">{ring}<b class="num">{you['next']['level']}</b></div><div class="s">{E(you['next']['badge'])}</div></div>
<div class="glass w"><div class="cap">{ic('play',12)} BLS</div><div class="v num">{H['bls']}</div><div class="s">riding right now</div></div>
<div class="glass w" style="background:url(mural.jpg) center/cover;"><div class="cap" style="color:#fff;text-shadow:0 1px 6px rgba(0,0,0,.6)">{ic('film',14)} Top clip</div></div>
</div></div>"""
    return page(C_CSS, body)

for name, f in [("a-weather", A), ("b-sports", B), ("c-garage", C)]:
    open(f"{name}.html", "w").write(f())
print("ok")

# ---------- D: A + B + a smidge of C ------------------------------------------------------------------------------
D_CSS = A_CSS + """
html, body { height:auto; min-height:915px; overflow:visible; }
.bg { position:fixed; height:915px; }
.sect { display:flex; justify-content:space-between; align-items:baseline; margin:18px 4px 10px; } .sect h2 { font-size:20px; font-weight:750; letter-spacing:-.02em; } .sect a { font-size:14px; color:rgba(255,255,255,.6); font-weight:600; }
.score { padding:14px 16px 16px; }
.score .head { display:flex; justify-content:space-between; align-items:center; }
.live { display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:700; color:#ff2d6f; letter-spacing:.04em; } .live i { width:7px; height:7px; border-radius:50%; background:#ff2d6f; }
.vs { display:grid; grid-template-columns:1fr auto 1fr; align-items:center; margin-top:14px; }
.side { display:flex; flex-direction:column; align-items:center; gap:7px; text-align:center; }
.side .nm { font-size:14px; font-weight:650; max-width:110px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .side .lv { font-size:12px; color:rgba(255,255,255,.55); }
.mid { text-align:center; } .mid .xp { white-space:nowrap; font-size:27px; font-weight:750; letter-spacing:-.04em; } .mid .xp span { color:rgba(255,255,255,.35); font-weight:400; margin:0 5px; } .mid .gap { font-size:12px; color:rgba(255,255,255,.55); margin-top:4px; }
.me { padding:14px 16px 6px; }
.me .row1 { display:flex; align-items:center; gap:14px; }
.me .plate { width:132px; flex:none; filter:drop-shadow(0 8px 14px rgba(0,0,0,.5)); } .me .plate img { width:100%; display:block; border-radius:6px; }
.me .who { flex:1; min-width:0; } .me .who b { display:block; font-size:18px; font-weight:750; letter-spacing:-.02em; } .me .who span { font-size:13px; color:rgba(255,255,255,.65); }
.me .ring { width:54px; height:54px; position:relative; flex:none; } .me .ring b { position:absolute; inset:0; display:grid; place-items:center; font-size:17px; font-weight:750; }
.statline { display:grid; grid-template-columns:repeat(4,1fr); margin-top:14px; padding:12px 0 10px; border-top:1px solid rgba(255,255,255,.1); }
.st { text-align:center; } .st + .st { border-left:1px solid rgba(255,255,255,.1); } .st .v { font-size:22px; font-weight:750; letter-spacing:-.03em; } .st .l { font-size:11px; color:rgba(255,255,255,.55); font-weight:600; margin-top:2px; text-transform:uppercase; letter-spacing:.03em; }
.pbp { padding:4px 16px; } .ev { display:flex; align-items:center; gap:12px; padding:11px 0; } .ev + .ev { border-top:1px solid rgba(255,255,255,.08); }
.ev .t { flex:1; font-size:14px; } .ev .t b { font-weight:650; } .ev .t span { color:rgba(255,255,255,.55); }
.ev .lvl { font-size:15px; font-weight:750; min-width:34px; text-align:center; padding:3px 8px; border-radius:8px; background:rgba(255,255,255,.09); }
.tabbar { position:fixed; }
.spacer { height:100px; }
"""
def D():
    a, b = top[0], top[1]
    frac = you["into"] / you["need"]; C_ = 2 * 3.14159 * 22
    ring = f'<svg width="54" height="54" viewBox="0 0 54 54"><circle cx="27" cy="27" r="22" stroke="rgba(255,255,255,.14)" stroke-width="6" fill="none"/><circle cx="27" cy="27" r="22" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round" stroke-dasharray="{C_*frac:.1f} {C_:.1f}" transform="rotate(-90 27 27)"/></svg>'
    vp = "".join(f'<div class="vp"><img class="av" src="{p["av"]}" width="44" height="44"><span>{nm(p)}</span><em>Lvl {p["level"]}</em></div>' for p in vc[:4])
    evs = "".join(f'<div class="ev"><img class="av" src="{f["who"]["av"]}" width="34" height="34"><div class="t"><b>{nm(f["who"])}</b> levelled up<br><span>{f["ago"]} ago</span></div><div class="lvl num">{f["level"]}</div></div>' for f in feed)
    body = f"""<div class="bg"></div><div class="wrap">
<div class="top"><div class="l"><img class="logo" src="logo.png">DPGS HQ</div><img class="av" src="{you['av']}" width="32" height="32"></div>
<div class="hero"><div class="where">Riding BLS</div><div class="big num">{H['bls']}</div>
<div class="sub">{len(vc)} in Main VC · Kingpin leads the week</div><div class="sub2">Good evening, {E(you['name'])}</div></div>
<div class="glass mod"><div class="cap">{ic('mic',14)} In voice now</div><div class="hair"></div><div class="vrow">{vp}</div>
<div style="display:flex;gap:8px;margin-top:14px"><span class="pinkbtn" style="flex:1">Join Main VC</span><span class="ghost">Play BLS</span></div></div>
<div class="glass score"><div class="head"><span class="cap">{ic('trophy',14)} Weekly leaderboard</span><span class="live"><i></i>4D 17H LEFT</span></div>
<div class="vs"><div class="side"><img class="av" src="{a['av']}" width="54" height="54"><div class="nm">{nm(a)}</div><div class="lv">1st · Lvl {a['level']}</div></div>
<div class="mid"><div class="xp num">{round(a['xp']/1000,1)}k<span>–</span>{round(b['xp']/1000,1)}k</div><div class="gap">XP this week</div></div>
<div class="side"><img class="av" src="{b['av']}" width="54" height="54"><div class="nm">{nm(b)}</div><div class="lv">2nd · Lvl {b['level']}</div></div></div></div>
<div class="glass me" style="margin-top:10px"><div class="row1"><div class="plate"><img src="plate2.png"></div><div class="who"><b>You</b><span>Elite · badge at {you['next']['level']}</span></div><div class="ring">{ring}<b class="num">{you['level']}</b></div></div>
<div class="statline"><div class="st"><div class="v num">#{you['weekPos']}</div><div class="l">This week</div></div><div class="st"><div class="v num">{round(you['week']/1000,1)}k</div><div class="l">XP week</div></div><div class="st"><div class="v num">#{you['allPos']}</div><div class="l">All time</div></div><div class="st"><div class="v num">{round(you['into']/you['need']*100)}%</div><div class="l">To lvl {you['level']+1}</div></div></div></div>
<div class="sect"><h2>Crew activity</h2><a>All</a></div><div class="glass pbp">{evs}</div>
<div class="spacer"></div></div>"""
    return page(D_CSS, body)
open("d-mix.html", "w").write(D())

# ---------- E: D mixed with today's v2 (all its Home sections, serif greeting, a touch more pink) ----------------
SERIF = "@font-face { font-family:'Instrument Serif'; src:url(serif.woff2) format('woff2'); font-style:italic; }\n.ser { font-family:'Instrument Serif', serif; font-style:italic; font-weight:400; color:#ff2d6f; letter-spacing:-.01em; }\n"
E_CSS = D_CSS + SERIF + """
.bg { background:url(street.jpg) center 30%/cover !important; filter:blur(10px) saturate(1.2) brightness(.75); transform:scale(1.08); }
.hero .hi { font-size:30px; font-weight:800; letter-spacing:-.035em; line-height:1.05; margin-top:8px; }
.hero .hi .ser { font-size:33px; }
.cap .pd { width:6px; height:6px; border-radius:50%; background:#ff2d6f; }
.qv { display:flex; align-items:center; gap:8px; font-size:13px; color:rgba(255,255,255,.55); padding-top:12px; margin-top:12px; border-top:1px solid rgba(255,255,255,.1); }
.news { padding:14px 16px 16px; }
.news .by { display:flex; align-items:center; gap:10px; font-size:14px; font-weight:650; } .news .by span { margin-left:auto; font-size:12px; color:rgba(255,255,255,.55); font-weight:500; }
.news p { margin:10px 0; font-size:15px; } .news img.pic { width:100%; height:200px; object-fit:cover; object-position:center 20%; border-radius:14px; display:block; }
.chat { padding:4px 16px; } .cm { display:flex; gap:12px; padding:11px 0; } .cm + .cm { border-top:1px solid rgba(255,255,255,.08); }
.cm .t { font-size:14px; line-height:1.35; } .cm .t b { font-weight:650; } .cm .t i { font-style:normal; font-size:12px; color:rgba(255,255,255,.5); margin-left:6px; } .cm .t div { color:rgba(255,255,255,.85); }
.rail { display:flex; gap:10px; overflow:hidden; margin-right:-16px; }
.clip { width:132px; flex:none; } .clip .m { height:170px; border-radius:20px; background-size:cover; background-position:center; border:1px solid rgba(255,255,255,.14); position:relative; }
.clip .m .pl { position:absolute; left:10px; bottom:10px; width:30px; height:30px; border-radius:50%; display:grid; place-items:center; background:rgba(255,255,255,.22); -webkit-backdrop-filter:blur(10px); backdrop-filter:blur(10px); }
.clip .by { font-size:12.5px; color:rgba(255,255,255,.75); margin-top:6px; padding-left:2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.two2 { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.wd { padding:14px; height:132px; display:flex; flex-direction:column; } .wd .v { margin-top:auto; font-size:17px; font-weight:700; letter-spacing:-.01em; } .wd .s { font-size:12.5px; color:rgba(255,255,255,.6); margin-top:2px; }
.wd .go { margin-top:8px; font-size:13px; font-weight:650; color:#ff2d6f; }
.rules { display:flex; align-items:center; gap:12px; padding:14px 16px; margin-top:10px; font-size:15px; font-weight:650; } .rules svg:last-child { margin-left:auto; color:rgba(255,255,255,.5); }
"""
def E_():
    a, b = top[0], top[1]
    frac = you["into"] / you["need"]; C_ = 2 * 3.14159 * 22
    ring = f'<svg width="54" height="54" viewBox="0 0 54 54"><circle cx="27" cy="27" r="22" stroke="rgba(255,255,255,.14)" stroke-width="6" fill="none"/><circle cx="27" cy="27" r="22" stroke="#ff2d6f" stroke-width="6" fill="none" stroke-linecap="round" stroke-dasharray="{C_*frac:.1f} {C_:.1f}" transform="rotate(-90 27 27)"/></svg>'
    vp = "".join(f'<div class="vp"><img class="av" src="{p["av"]}" width="44" height="44"><span>{nm(p)}</span><em>Lvl {p["level"]}</em></div>' for p in vc[:4])
    evs = "".join(f'<div class="ev"><img class="av" src="{f["who"]["av"]}" width="34" height="34"><div class="t"><b>{nm(f["who"])}</b> levelled up<br><span>{f["ago"]} ago</span></div><div class="lvl num">{f["level"]}</div></div>' for f in feed[:3])
    nw = H["news"][0]
    chats = "".join(f'<div class="cm"><img class="av" src="{r["by"]["av"]}" width="32" height="32"><div class="t"><b>{nm(r["by"])}</b><i>{E(r["when"])}</i><div>{r["html"] or "<p>📷 Photo</p>"}</div></div></div>' for r in H["chat"]["rows"][:3])
    cl = H["clips"]
    clips = "".join(f'<div class="clip"><div class="m" style="background-image:url({img})">{"<div class=pl>"+ic("play",13)+"</div>" if k else ""}</div><div class="by">{E(who)}</div></div>'
                    for img, who, k in [("clip13.jpg", "𝕶𝖎𝖓𝖌𝖕𝖎𝖓", 0), ("clip06.jpg", "BandoWit223s", 1), ("clip11.jpg", "Drjonhi", 0), ("clip14.jpg", "SNOW", 1)])
    cap = lambda icon, t: f'<div class="cap"><span class="pd"></span>{t}</div>'
    body = f"""<div class="bg"></div><div class="wrap">
<div class="top"><div class="l"><img class="logo" src="logo.png">DPGS <span style="color:#ff2d6f">HQ</span></div><img class="av" src="{you['av']}" width="32" height="32"></div>
<div class="hero"><div class="where">Riding BLS</div><div class="big num">{H['bls']}</div>
<div class="sub">{len(vc)} in Main VC · Kingpin leads the week</div>
<div class="hi">Good evening, <span class="ser">{E(you['name'])}.</span></div></div>
<div class="glass mod">{cap('mic','In voice now')}<div class="hair" style="margin-top:10px"></div><div class="vrow">{vp}</div>
<div style="display:flex;gap:8px;margin-top:14px"><span class="pinkbtn" style="flex:1">{ic('mic',16)} Join Main VC</span><span class="ghost">{ic('play',14)} Play BLS</span></div>
<div class="qv">{ic('mic',14)} Rideout VC is empty</div></div>
<div class="glass score"><div class="head">{cap('trophy','Top this week')}<span class="live"><i></i>4D 17H LEFT</span></div>
<div class="vs"><div class="side"><img class="av" src="{a['av']}" width="54" height="54"><div class="nm">{nm(a)}</div><div class="lv">1st · Lvl {a['level']}</div></div>
<div class="mid"><div class="xp num">{round(a['xp']/1000,1)}k<span>–</span>{round(b['xp']/1000,1)}k</div><div class="gap">XP this week</div></div>
<div class="side"><img class="av" src="{b['av']}" width="54" height="54"><div class="nm">{nm(b)}</div><div class="lv">2nd · Lvl {b['level']}</div></div></div></div>
<div class="glass me" style="margin-top:10px"><div class="row1"><div class="plate"><img src="plate2.png"></div><div class="who"><b>Level {you['level']}</b><span>Elite · badge at {you['next']['level']}</span></div><div class="ring">{ring}<b class="num">{round(frac*100)}%</b></div></div>
<div class="statline"><div class="st"><div class="v num">#{you['weekPos']}</div><div class="l">This week</div></div><div class="st"><div class="v num">{n(you['week'])}</div><div class="l">XP week</div></div><div class="st"><div class="v num">#{you['allPos']}</div><div class="l">All time</div></div></div></div>
<div class="sect"><h2>Announcements</h2><a>All news</a></div>
<div class="glass news"><div class="by"><img class="av" src="{nw['by']['av']}" width="30" height="30">{nm(nw['by'])}<span>{E(nw['when'])}</span></div>{nw['html']}<img class="pic" src="news.jpg"></div>
<div class="sect"><h2>#main-chat</h2><a>Open in Discord</a></div><div class="glass chat">{chats}</div>
<div class="sect"><h2>Latest clips</h2><a>All clips</a></div><div class="rail">{clips}</div>
<div class="two2" style="margin-top:18px"><div class="glass wd">{cap('flag','Next rideout')}<div class="v">None planned</div><div class="go">Get pinged</div></div>
<div class="glass wd">{cap('play','Music')}<div class="v">Flavibot</div><div class="s">Add songs · DJs control</div><div class="go">Open</div></div></div>
<div class="sect"><h2>Crew activity</h2><a>All</a></div><div class="glass pbp">{evs}</div>
<div class="glass rules">{ic('flag',18)} Rules &amp; who to ask {ic('chev',18)}</div>
<div class="spacer"></div></div>"""
    return page(E_CSS, body)
open("e-home.html", "w").write(E_())

# ---------- F: Ranks in the same style -------------------------------------------------------------------------
F_CSS = E_CSS + """
.phead { padding:26px 4px 16px; } .phead .cap { margin-bottom:8px; }
.phead h1 { font-size:42px; font-weight:800; letter-spacing:-.045em; line-height:1; } .phead h1 .ser { font-size:46px; }
.phead p { margin-top:8px; font-size:14px; color:rgba(255,255,255,.7); }
.seg { display:flex; padding:4px; border-radius:99px; margin-bottom:14px; } .seg a { flex:1; text-align:center; height:36px; line-height:36px; border-radius:99px; font-size:14px; font-weight:650; color:rgba(255,255,255,.65); }
.seg a.on { background:rgba(255,255,255,.16); color:#fff; box-shadow:inset 0 1px 0 rgba(255,255,255,.2); }
.pod { display:grid; grid-template-columns:1fr 1.15fr 1fr; gap:8px; align-items:end; margin-bottom:10px; }
.pc { display:flex; flex-direction:column; align-items:center; text-align:center; padding:14px 8px 12px; }
.pc .nm { font-size:13.5px; font-weight:650; margin-top:8px; max-width:100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .pc .x { font-size:20px; font-weight:750; letter-spacing:-.03em; margin-top:4px; } .pc .p { font-size:12px; color:rgba(255,255,255,.55); }
.pc.first { padding-top:20px; padding-bottom:18px; } .pc.first .x { font-size:24px; }
.medal { font-size:12px; font-weight:750; width:24px; height:24px; border-radius:50%; display:grid; place-items:center; margin-top:-12px; position:relative; color:#111; }
.lst { padding:2px 16px; } .lst .lrow { padding:11px 0; } .lst .nm { width:auto; flex:1; } .lst .b { display:block; font-size:12px; color:rgba(255,255,255,.5); font-weight:500; }
.lst .rng { flex:none; width:60px; }
"""
def F():
    rows = R["rows"]; mx = rows[0]["xp"]
    def pc(r, i, cls=""):
        col = ["#f5c84c", "#cfd3da", "#d7955b"][i]
        return f'<div class="glass pc {cls}"><img class="av" src="{r["av"]}" width="{64 if i==0 else 52}" height="{64 if i==0 else 52}"><div class="medal" style="background:{col}">{i+1}</div><div class="nm">{nm(r)}</div><div class="x num">{n(r["xp"])}</div><div class="p">XP · Lvl {r["level"]}</div></div>'
    pod = pc(rows[1], 1) + pc(rows[0], 0, "first") + pc(rows[2], 2)
    lst = "".join(f'{"<div class=hair></div>" if i else ""}<div class="lrow{" me" if r["id"]==you["id"] else ""}"><span class="p num">{i+4}</span><img class="av" src="{r["av"]}" width="34" height="34"><span class="nm">{nm(r)}<span class="b">Lvl {r["level"]} · {E(r.get("badge") or "")}</span></span><span class="rng"><i style="width:{r["xp"]/mx*100:.0f}%"></i></span><span class="x num">{n(r["xp"])}</span></div>' for i, r in enumerate(rows[3:10]))
    body = f"""<div class="bg"></div><div class="wrap">
<div class="top"><div class="l"><img class="logo" src="logo.png">DPGS <span style="color:#ff2d6f">HQ</span></div><img class="av" src="{you['av']}" width="32" height="32"></div>
<div class="phead"><div class="cap"><span class="pd"></span>4D 17H until reset</div><h1>Top <span class="ser">riders.</span></h1><p>Chat, voice and clips in #media all earn XP. Resets Sundays at 7pm.</p></div>
<div class="glass seg"><a class="on">This week</a><a>All time</a></div>
<div class="pod">{pod}</div>
<div class="glass lst">{lst}</div>
<div class="spacer"></div></div>"""
    return page(F_CSS, body).replace('<a class="on">' + ic("home",22) + 'Home</a>', '<a>' + ic("home",22) + 'Home</a>').replace('<a class="">' + ic("trophy",22) + 'Ranks</a>', '<a class="on">' + ic("trophy",22) + 'Ranks</a>')
open("f-ranks.html", "w").write(F())

# ---------- idle motion (Shane 16 Dec: "some movement or animation on idle") ---------------------------------------
MOTION = """
.bg { background:url(street-blur.jpg) center 30%/cover !important; filter:none !important; animation:drift 38s ease-in-out infinite alternate; will-change:transform; }
@keyframes drift { from { transform:scale(1.08) translate3d(0,0,0); } to { transform:scale(1.18) translate3d(-2.5%,-2%,0); } }
.glass { position:relative; overflow:hidden; }
@property --lx { syntax:'<percentage>'; inherits:true; initial-value:10%; }
@property --ly { syntax:'<percentage>'; inherits:true; initial-value:15%; }
/* ONE light in the room: a big soft glow drifting slowly across the screen. Each glass card shows only the part of it that
   falls on it (background fixed to the screen), so the highlight flows card to card like real glass; edges brighten only
   where the light is close. Build note: iOS Safari ignores background-attachment:fixed, so the real app sets each card's
   offset in JS instead. */
html { animation:light 20s ease-in-out infinite alternate; }
@keyframes light { 0% { --lx:8%; --ly:12%; } 50% { --lx:85%; --ly:38%; } 100% { --lx:20%; --ly:78%; } }
.glass::before { content:""; position:absolute; inset:0; pointer-events:none; border-radius:inherit; mix-blend-mode:plus-lighter;
  background:radial-gradient(260px 220px at var(--lx) var(--ly), rgba(255,255,255,.2), rgba(255,255,255,.075) 45%, transparent 75%) fixed; }
.glass::after { content:""; position:absolute; inset:0; border-radius:inherit; padding:1.5px; pointer-events:none;
  background:radial-gradient(200px 180px at var(--lx) var(--ly), rgba(255,255,255,.8), rgba(255,255,255,.17) 55%, transparent 80%) fixed;
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite:xor; mask-composite:exclude; }
.tabbar::after { content:""; position:absolute; inset:0; border-radius:inherit; padding:1.5px; pointer-events:none;
  background:radial-gradient(200px 180px at var(--lx) var(--ly), rgba(255,255,255,.65), transparent 75%) fixed;
  -webkit-mask:linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite:xor; mask-composite:exclude; }
.tabbar { overflow:hidden; }
.pd, .live i { position:relative; } .pd::after, .live i::after { content:""; position:absolute; inset:0; border-radius:50%; background:inherit; animation:breathe 2.4s ease-out infinite; }
@keyframes breathe { from { transform:scale(1); opacity:.7; } to { transform:scale(3); opacity:0; } }
.vp.talk img { box-shadow:0 0 0 2.5px #23a55a, 0 0 0 0 rgba(35,165,90,.6); animation:talk 1.1s ease-in-out infinite alternate; }
@keyframes talk { to { box-shadow:0 0 0 2.5px #23a55a, 0 0 0 7px rgba(35,165,90,0); } }
.big { display:inline-block; } .big.tick { animation:tick .5s cubic-bezier(.2,.8,.2,1); }
@keyframes tick { from { transform:translateY(14px); opacity:.2; filter:blur(3px); } to { transform:none; opacity:1; filter:none; } }
.medal { overflow:hidden; } .medal::after { content:""; position:absolute; inset:0; border-radius:50%; background:linear-gradient(120deg, transparent 30%, rgba(255,255,255,.9) 50%, transparent 70%); transform:translateX(-120%); animation:glint 4.5s ease-in-out infinite 1s; }
@keyframes glint { 0%, 75% { transform:translateX(-120%); } 100% { transform:translateX(120%); } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation:none !important; } }
"""
JS = """<script>
document.querySelectorAll('.glass').forEach((g, i) => g.style.setProperty('--sd', (0.5 + i * 0.32).toFixed(2) + 's'));
const v = document.querySelectorAll('.vp'); if (v[1]) v[1].classList.add('talk');
const b = document.querySelector('.big'); if (b) { let n = +b.textContent; setInterval(() => { n += Math.random() < .6 ? 1 : -1; b.textContent = n; b.classList.remove('tick'); void b.offsetWidth; b.classList.add('tick'); }, 2600); }
</script>"""
for nm_, f in [("e-home", E_), ("f-ranks", F)]:
    h_ = f().replace("</style>", MOTION + "</style>").replace("</body>", JS + "</body>")
    open(nm_ + "-m.html", "w").write(h_)

# ---------- G/H: + Whoop (ring card), Strava (props, movement, best week), Forza Horizon (Ride now tile, bold headings) ----
import re
ADD_CSS = """
.sect h2 { font-style:italic; font-weight:900; text-transform:uppercase; letter-spacing:-.01em; font-size:19px; }
/* Forza: big angled photo tile */
.fz { position:relative; height:132px; margin:10px 0 0; border-radius:24px; overflow:hidden; background:url(bike.jpg) center 45%/cover; border:1px solid rgba(255,255,255,.16); }
.fz::before { content:""; position:absolute; inset:0; background:linear-gradient(100deg, rgba(5,5,8,.92) 0%, rgba(5,5,8,.6) 50%, rgba(5,5,8,.05) 100%); }
.fz .in { position:absolute; left:18px; top:16px; bottom:16px; display:flex; flex-direction:column; }
.fz .k { font-size:12px; font-weight:800; letter-spacing:.12em; color:#ff2d6f; text-transform:uppercase; }
.fz .t { font-size:38px; font-weight:900; font-style:italic; text-transform:uppercase; letter-spacing:-.03em; line-height:.95; margin-top:6px; transform:skewX(-6deg); }
.fz .s { margin-top:auto; font-size:13px; color:rgba(255,255,255,.8); font-weight:600; display:flex; align-items:center; gap:6px; }
.fz .go { position:absolute; right:14px; bottom:14px; width:46px; height:46px; border-radius:50%; background:#ff2d6f; display:grid; place-items:center; }
/* Whoop: three rings, one big number */
.wh { padding:16px; margin-top:10px; }
.wh .hd { display:flex; align-items:center; gap:10px; } .wh .hd .pl { width:86px; } .wh .hd .pl img { width:100%; display:block; border-radius:5px; }
.wh .hd b { font-size:16px; font-weight:750; } .wh .hd span { display:block; font-size:12.5px; color:rgba(255,255,255,.6); }
.rings { display:grid; grid-template-columns:repeat(3,1fr); margin-top:16px; text-align:center; }
.rg { position:relative; width:92px; height:92px; margin:0 auto; } .rg .c { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.rg .c b { font-size:24px; font-weight:800; letter-spacing:-.03em; line-height:1; } .rg .c i { font-style:normal; font-size:11px; color:rgba(255,255,255,.55); margin-top:3px; }
.rgl { font-size:11.5px; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:rgba(255,255,255,.6); margin-top:8px; }
/* Strava: props */
.props { display:inline-flex; align-items:center; gap:5px; height:30px; padding:0 11px; border-radius:99px; font-size:13px; font-weight:700; background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.12); margin-left:8px; }
.props.on { background:rgba(255,45,111,.16); border-color:rgba(255,45,111,.45); color:#ff8fb0; }
.mv { font-size:11.5px; font-weight:800; width:26px; text-align:center; } .mv.up { color:#3ddc84; } .mv.dn { color:#ff6b6b; } .mv.eq { color:rgba(255,255,255,.35); }
.pc .you { margin-top:4px; font-size:11px; font-weight:800; letter-spacing:.06em; color:#ff2d6f; }
.pc .best { font-size:11px; color:rgba(255,255,255,.6); margin-top:2px; }
"""
def ringsvg(frac, col, r=40):
    C_ = 2 * 3.14159 * r
    return (f'<svg width="92" height="92" viewBox="0 0 92 92"><circle cx="46" cy="46" r="{r}" stroke="rgba(255,255,255,.1)" stroke-width="8" fill="none"/>'
            f'<circle cx="46" cy="46" r="{r}" stroke="{col}" stroke-width="8" fill="none" stroke-linecap="round" stroke-dasharray="{C_*frac:.1f} {C_:.1f}" transform="rotate(-90 46 46)"/></svg>')
def G():
    h_ = E_()
    lead = top[0]["xp"]
    wk = you["week"] / lead; lv = you["into"] / you["need"]; bd = (you["level"] - 20) / (you["next"]["level"] - 20)
    whoop = (f'<div class="glass wh"><div class="hd"><div class="pl"><img src="plate2.png"></div><div><b>Your week</b><span>Elite · Level {you["level"]} · #{you["weekPos"]} this week</span></div></div>'
             f'<div class="rings"><div><div class="rg">{ringsvg(lv, "#ff2d6f")}<div class="c"><b class="num">{round(lv*100)}%</b><i>to lvl {you["level"]+1}</i></div></div><div class="rgl">Level</div></div>'
             f'<div><div class="rg">{ringsvg(wk, "#ffffff")}<div class="c"><b class="num">{round(you["week"]/1000,1)}k</b><i>vs {round(lead/1000,1)}k</i></div></div><div class="rgl">Week vs #1</div></div>'
             f'<div><div class="rg">{ringsvg(bd, "#f5c84c")}<div class="c"><b class="num">{you["next"]["level"]}</b><i>next badge</i></div></div><div class="rgl">Badge</div></div></div></div>')
    h_ = re.sub(r'<div class="glass me".*?(?=<div class="sect"><h2>Announcements)', whoop, h_, flags=re.S)
    h_ = h_.replace(f'<span class="ghost">{ic("play",14)} Play BLS</span>', "")
    fz = (f'<div class="fz"><div class="in"><div class="k">BLS · live</div><div class="t">Ride<br>now</div><div class="s">{ic("users",14)} {H["bls"]} riding right now</div></div>'
          f'<div class="go">{ic("play",18)}</div></div>')
    h_ = h_.replace('<div class="glass score">', fz + '<div class="glass score" style="margin-top:10px">', 1)
    props = iter([("🔥 12", " on"), ("🔥 7", ""), ("🔥 4", "")])
    h_ = re.sub(r'(<div class="lvl num">\d+</div>)', lambda m: (lambda p: m.group(1) + f'<span class="props{p[1]}">{p[0]}</span>')(next(props)), h_)
    return h_.replace("</style>", ADD_CSS + "</style>")
def Hh():
    h_ = F()
    moves = iter([("▲1", "up"), ("▼1", "dn"), ("▲2", "up"), ("–", "eq"), ("▲3", "up"), ("▼2", "dn"), ("–", "eq")])
    h_ = re.sub(r'(<span class="p num">\d+</span>)', lambda m: m.group(1).replace('class="p num"', 'class="p num" style="width:auto"') + (lambda v: f'<span class="mv {v[1]}">{v[0]}</span>')(next(moves)), h_)
    h_ = h_.replace(f'<div class="p">XP · Lvl {you["level"]}</div></div>', f'<div class="p">XP · Lvl {you["level"]}</div><div class="you">YOU · ▲1</div></div>')
    return h_.replace("</style>", ADD_CSS + "</style>")
open("g-home.html", "w").write(G()); open("h-ranks.html", "w").write(Hh())

# ---------- Shane: no big "Riding BLS" number (the Ride now tile has the count): greeting leads ----------------------
GREET_CSS = """
.hero2 { padding:30px 4px 22px; }
.hero2 .hi { font-size:40px; font-weight:800; letter-spacing:-.045em; line-height:1.02; }
.hero2 .hi .ser { display:block; font-size:46px; letter-spacing:-.02em; }
.hero2 .sub { margin-top:12px; font-size:15px; font-weight:600; color:rgba(255,255,255,.75); display:flex; align-items:center; gap:8px; }
.hero2 .sub .pd { width:7px; height:7px; border-radius:50%; background:#3ddc84; }
"""
def G2():
    h_ = G()
    hero = (f'<div class="hero2"><div class="hi">Good evening,<span class="ser">{E(you["name"])}.</span></div>'
            f'<div class="sub"><span class="pd"></span>{len(vc)} in Main VC · Kingpin leads the week</div></div>')
    h_ = re.sub(r'<div class="hero">.*?</div></div>', hero, h_, count=1, flags=re.S)
    return h_.replace("</style>", GREET_CSS + "</style>")
open("g2-home.html", "w").write(G2())
