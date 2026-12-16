"""Home round 2 (16 Dec): level-up moment, long-press plate sheet, bolt pull-to-refresh, light that follows the clock.
Built on z2-home.html (gen5). Each moment is a timed demo page for film.py (all CSS animations, stepped)."""
import re
from gen import ic, ICON
ICON.update(edit='<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
            grid='<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
            share='<path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M5 14v5a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-5"/>')
base = open("z2-home.html").read()
def svg(n, s): return ic(n, s).replace("<svg", '<svg aria-hidden="true"', 1)
def page(name, css="", body_add="", subs=(), cls=""):
    h = base
    for a, b in subs:
        assert a in h, a; h = h.replace(a, b, 1)
    h = h.replace("</style>", css + "</style>", 1).replace("<script>", body_add + "<script>", 1)
    h = h.replace("<body class=''>", f"<body class='{cls}'>")
    open(name, "w").write(h); print(name)

EASE = "cubic-bezier(.32,.72,0,1)"   # Vaul's sheet curve: fast out, soft landing

# ---------- 1. Level-up: light sweep, Level plate flips 30 -> 31, XP bar fills and restarts, quiet toast ----------
LV = """
.tilt::after { content:""; position:absolute; inset:0; -webkit-mask:url(plate2.png) center/100% 100%; mask:url(plate2.png) center/100% 100%; mix-blend-mode:screen; pointer-events:none;
  background:linear-gradient(105deg, transparent 35%, rgba(255,240,200,.25) 45%, rgba(255,250,230,.95) 50%, rgba(255,240,200,.25) 55%, transparent 65%) no-repeat; background-size:250% 100%; background-position:120% 0;
  animation:sweep 1.1s cubic-bezier(.45,0,.2,1) .7s both; }
@keyframes sweep { to { background-position:-20% 0; } }
.glow { animation:bloom 1.6s ease-out .7s both; } @keyframes bloom { 40% { opacity:.85; filter:blur(44px) saturate(2.4); } }
.flip { position:relative; height:30px; overflow:hidden; background:none!important; color:inherit!important; filter:none!important; }
.flip span { display:block; background:linear-gradient(180deg, var(--gold-hi), var(--gold) 55%, #b48a33); -webkit-background-clip:text; background-clip:text; color:transparent; }
.flip .a { animation:out .45s cubic-bezier(.55,0,.75,0) 1.5s both; } .flip .b { position:absolute; inset:0; animation:in .55s cubic-bezier(.2,.9,.3,1.25) 1.85s both; }
@keyframes out { to { transform:translateY(-110%) rotateX(70deg); opacity:0; } } @keyframes in { from { transform:translateY(110%) rotateX(-70deg); opacity:0; } }
.lvl .mini { animation:frame 1.2s ease-out 1.8s both; } @keyframes frame { 25% { box-shadow:0 0 0 1px var(--gold-hi), 0 0 22px rgba(233,196,106,.55), 0 10px 18px -10px var(--shade); } }
.xp .bar i { width:24%; animation:fill .7s cubic-bezier(.4,0,.2,1) .2s both, reset .6s cubic-bezier(.2,.8,.2,1) 1.9s forwards; }
@keyframes fill { from { width:88%; } to { width:100%; } } @keyframes reset { from { width:0; } to { width:4%; } }
.xs { position:relative; } .xs .b2 { position:absolute; left:0; top:0; white-space:nowrap; animation:fadein .3s ease 1.95s both; } .xs .b1 { animation:fadeout .2s ease 1.85s both; }
@keyframes fadein { from { opacity:0; } } @keyframes fadeout { to { opacity:0; } }
.toast { position:fixed; top:10px; left:12px; right:12px; display:flex; align-items:center; gap:10px; padding:8px 16px 8px 8px; border-radius:99px; z-index:5;
  background:rgba(30,22,26,.9); -webkit-backdrop-filter:blur(24px) saturate(1.6); backdrop-filter:blur(24px) saturate(1.6); border:1px solid rgba(255,255,255,.12); box-shadow:0 12px 30px rgba(0,0,0,.45);
  font-size:14px; font-weight:600; animation:drop .6s """ + EASE + """ 2.3s both, lift .4s ease-in 5.4s both; }
.toast .pl { font-family:var(--plate); font-weight:600; font-size:17px; color:var(--gold); padding:2px 8px; border-radius:6px; border:1.5px solid rgba(233,196,106,.7); background:#140e11; }
.toast small { display:block; font-size:12px; color:var(--soft); font-weight:500; }
@keyframes drop { from { transform:translateY(-140%); opacity:0; } } @keyframes lift { to { transform:translateY(-140%); opacity:0; } }
"""
page("r2-levelup.html", LV, '<div class="toast" role="status"><span class="pl">31</span><span>Level up<small>19 more levels to Absolute Menace</small></span></div>',
     subs=[('<div class="st"><div class="mini"><div class="in"><div class="v num">30</div>', '<div class="st lvl"><div class="mini"><div class="in"><div class="v num flip"><span class="a">30</span><span class="b">31</span></div>'),
           (re.search(r'<span><b class="num">[^<]+</b> / [^<]+</span>', base).group(0), '<span class="xs"><span class="b1"><b class="num">6,100</b> / 6,100 XP</span><span class="b2"><b class="num">40</b> / 6,350 XP</span></span>'),
           ('<i style="width:24%"></i>', '<i></i>')])

# ---------- 2. Long-press the plate: plate presses in, sheet slides up (Vaul-style) ----------
SH = """
.tilt { animation:press .5s ease-out .3s both, release .35s """ + EASE + """ .95s both; } .tilt img.p { transition:none; }
@keyframes press { to { transform:rotateX(6deg) scale(.955); } } @keyframes release { from { transform:rotateX(6deg) scale(.955); } }
.dim { position:fixed; inset:0; background:rgba(5,3,4,.55); z-index:6; animation:fadein .35s ease .9s both; }
.sheet { position:fixed; left:8px; right:8px; bottom:8px; z-index:7; border-radius:28px; padding:10px 16px 18px; background:#1c1418; border:1px solid rgba(255,255,255,.08);
  box-shadow:0 -10px 40px rgba(0,0,0,.5); animation:up .55s """ + EASE + """ .9s both; }
@keyframes up { from { transform:translateY(110%); } }
.sheet .grab { width:40px; height:5px; border-radius:3px; background:rgba(255,255,255,.22); margin:0 auto 16px; }
.sheet .hd { display:flex; align-items:center; gap:14px; padding:0 4px 16px; border-bottom:1px solid var(--line); }
.sheet .hd img { width:92px; filter:drop-shadow(0 6px 8px rgba(0,0,0,.5)); } .sheet .hd b { display:block; font-size:16px; } .sheet .hd span { font-size:13px; color:var(--soft); }
.sheet a { display:flex; align-items:center; gap:14px; padding:12px 4px; font-size:15.5px; font-weight:600; }
.sheet a .i { width:40px; height:40px; border-radius:13px; background:var(--tonal); color:var(--on); display:grid; place-items:center; } .sheet a small { display:block; font-size:12.5px; color:var(--soft); font-weight:500; }
@keyframes fadein { from { opacity:0; } }
"""
page("r2-sheet.html", SH, f"""<div class="dim"></div><div class="sheet" role="dialog" aria-label="Your plate"><div class="grab"></div>
<div class="hd"><img src="plate2.png" alt=""><div><b>BLACKEST</b><span>DPGS Staff plate</span></div></div>
<a href="#"><span class="i">{svg('edit',19)}</span><span>Edit plate<small>Text, colours and frame</small></span></a>
<a href="#"><span class="i">{svg('share',19)}</span><span>Share as image<small>Save it to post anywhere</small></span></a>
<a href="#"><span class="i">{svg('grid',19)}</span><span>See the plate wall<small>Every crew plate</small></span></a></div>""")

# ---------- 3. Pull to refresh: a chrome gear turns as you pull and spins while it loads (Shane: gear, not bolt) ----------
PR = """
.wrap { animation:pull .9s cubic-bezier(.3,.6,.4,1) .3s both, hold 1.1s linear 1.2s both, back .55s """ + EASE + """ 2.4s both; }
@keyframes pull { from { transform:translateY(0); } to { transform:translateY(96px); } } @keyframes hold { from, to { transform:translateY(72px); } } @keyframes back { from { transform:translateY(72px); } to { transform:translateY(0); } }
.gear { position:fixed; top:24px; left:0; right:0; margin:auto; z-index:3; filter:drop-shadow(0 4px 8px rgba(0,0,0,.6));
  animation:wind .9s cubic-bezier(.3,.6,.4,1) .3s both, spin 1.1s cubic-bezier(.4,0,.6,1) 1.2s both, gone .3s ease-in 2.4s both; }
@keyframes wind { from { transform:translateY(-30px) rotate(-240deg) scale(.6); opacity:0; } 30% { opacity:1; } to { transform:translateY(8px) rotate(0) scale(1); } }
@keyframes spin { from { transform:translateY(8px) rotate(0); } to { transform:translateY(8px) rotate(720deg); } }
@keyframes gone { from { transform:translateY(8px) rotate(720deg) scale(1); } to { transform:translateY(-10px) rotate(780deg) scale(.5); opacity:0; } }
.ride b { display:inline-block; } .ride .n2 { display:none; }
"""
page("r2-pull.html", PR, '<svg class="gear" viewBox="0 0 40 40" width="38" height="38" aria-hidden="true"><defs><linearGradient id="ch" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="#c9c9c9"/><stop offset=".7" stop-color="#7a7a7a"/><stop offset="1" stop-color="#d0d0d0"/></linearGradient></defs><polygon points="36.80,17.40 36.80,22.60 32.68,22.88 31.56,25.94 34.54,28.81 31.20,32.79 27.86,30.35 25.04,31.98 25.48,36.09 20.36,37.00 19.36,32.98 16.16,32.42 13.85,35.85 9.35,33.25 11.17,29.54 9.07,27.04 5.10,28.19 3.32,23.30 7.10,21.63 7.10,18.37 3.32,16.70 5.10,11.81 9.07,12.96 11.17,10.46 9.35,6.75 13.85,4.15 16.16,7.58 19.36,7.02 20.36,3.00 25.48,3.91 25.04,8.02 27.86,9.65 31.20,7.21 34.54,11.19 31.56,14.06 32.68,17.12" fill="url(#ch)" stroke="#2c2c2c" stroke-width=".8" stroke-linejoin="round"/><circle cx="20" cy="20" r="8.5" fill="none" stroke="rgba(0,0,0,.35)" stroke-width="1"/><circle cx="20" cy="20" r="4.2" fill="#1a1316" stroke="#9a9a9a" stroke-width="1"/></svg>')

# ---------- 4. The plate's light follows the clock ----------
for nm, light, wash, bright, glow, hi, tx in [("day", "255,255,255", "255,255,255,.03", .66, .40, "Good afternoon", -.35),
                                               ("eve", "255,205,140", "255,140,60,.16", .6, .6, "Good evening", -.2),
                                               ("night", "165,195,255", "70,100,210,.18", .48, .3, "Late one", -.45)]:
    CL = f""".shine {{ background:linear-gradient(105deg, transparent calc(30% + var(--tx) * 40%), rgba({light},.1) calc(40% + var(--tx) * 40%), rgba({light},.7) calc(46% + var(--tx) * 40%), rgba({light},.1) calc(52% + var(--tx) * 40%), transparent calc(62% + var(--tx) * 40%)); }}
.hero {{ --tx:{tx}!important; }} .glow {{ opacity:{glow}; }} .bg {{ filter:blur(20px) saturate(1.4) brightness({bright}); }}
.bg2 {{ background:linear-gradient(180deg, rgba({wash}), rgba(11,8,10,.5) 50%, rgba(11,8,10,.9) 78%); }}"""
    page(f"r2-clock-{nm}.html", CL, subs=[("Good evening,", hi + ",")])
