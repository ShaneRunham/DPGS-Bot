"""Pull to refresh, take 3 (16 Dec): a bike wheel does a burnout (Shane: the gear wasn't animated enough).
Pull: wheel drops in and spins up. Loading: full burnout (motion-blurred spokes, shake, smoke out the back).
Done: it launches off to the right, leaving a tyre mark and the smoke. Built on z2-home.html; film with film.py."""
import math
base = open("z2-home.html").read()

# wheel, 56px: tyre with tread blocks, dark rim, 5 chrome spokes, brake disc
tread = "".join(f'<rect x="27" y="1.2" width="2" height="3.4" rx=".6" fill="#3a3a3a" transform="rotate({i*15} 28 28)"/>' for i in range(24))
spokes = "".join(f'<path d="M26.6 20 L25 7.8 Q28 6.6 31 7.8 L29.4 20 Z" fill="url(#sp)" transform="rotate({i*72} 28 28)"/>' for i in range(5))
WHEEL = f'''<svg viewBox="0 0 56 56" width="68" height="68"><defs>
<linearGradient id="sp" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8d8d8d"/><stop offset=".5" stop-color="#f2f2f2"/><stop offset="1" stop-color="#8d8d8d"/></linearGradient>
<radialGradient id="disc" cx=".4" cy=".35"><stop offset="0" stop-color="#d8d8d8"/><stop offset="1" stop-color="#6b6b6b"/></radialGradient></defs>
<circle cx="28" cy="28" r="27" fill="#111"/>{tread}<circle cx="28" cy="28" r="21.5" fill="#1b1b1b" stroke="#000" stroke-width="1"/>
<circle cx="28" cy="28" r="19.5" fill="none" stroke="#9a9a9a" stroke-width="1.6"/>
<g class="spk">{spokes}</g>
<circle cx="28" cy="28" r="9.5" fill="url(#disc)" stroke="#3b3b3b" stroke-width=".8"/>
{"".join(f'<circle cx="{28+6.3*math.cos(a):.2f}" cy="{28+6.3*math.sin(a):.2f}" r="1.1" fill="#2a2a2a"/>' for a in [i*2*math.pi/6 for i in range(6)])}
<circle cx="28" cy="28" r="3" fill="#222" stroke="#bbb" stroke-width=".8"/></svg>'''

PUFFS = "".join(f'<i style="--d:{i*0.05:.2f}s;--x:{-60 - (i%4)*22}px;--y:{-14 - (i%3)*16}px;--s:{1.8 + (i%3)*.6}"></i>' for i in range(18))

CSS = """
.wrap { animation:pull .9s cubic-bezier(.3,.6,.4,1) .3s both, hold 1.8s linear 1.2s both, back .55s cubic-bezier(.32,.72,0,1) 3.0s both; }
@keyframes pull { from { transform:translateY(0); } to { transform:translateY(116px); } } @keyframes hold { from, to { transform:translateY(100px); } } @keyframes back { from { transform:translateY(100px); } to { transform:translateY(0); } }
.ptr { position:fixed; top:16px; left:0; right:0; margin:auto; width:68px; height:68px; z-index:3; }
/* the wheel: drops in turning, spins up, shakes through the burnout, then launches right */
.wh { position:absolute; inset:0; animation:drop .9s cubic-bezier(.3,.6,.4,1) .3s both, shake .06s linear 1.2s 22 alternate, launch .45s cubic-bezier(.6,0,.9,.6) 2.55s forwards; }
.wh svg { display:block; filter:drop-shadow(0 5px 6px rgba(0,0,0,.7)); animation:roll .9s cubic-bezier(.5,0,1,1) .3s both, spin 1.35s linear 1.2s forwards, spin2 .45s linear 2.55s forwards; }
@keyframes drop { from { transform:translateY(-46px) scale(.7); opacity:0; } 35% { opacity:1; } to { transform:translateY(10px) scale(1); } }
@keyframes shake { from { transform:translate(-1.2px,10px) rotate(-1deg); } to { transform:translate(1.2px,11px) rotate(1deg); } }
@keyframes launch { from { transform:translate(0,10px); } to { transform:translate(330px,10px); } }
@keyframes roll { from { transform:rotate(0); } to { transform:rotate(400deg); } }
@keyframes spin { from { transform:rotate(400deg); } to { transform:rotate(1660deg); } }
@keyframes spin2 { from { transform:rotate(1660deg); } to { transform:rotate(2200deg); } }
/* motion blur: as it spins up the spokes smear into a disc */
.blur { position:absolute; inset:9px; border-radius:50%; background:conic-gradient(from 0deg, rgba(230,230,230,.5), rgba(120,120,120,.15), rgba(230,230,230,.45), rgba(120,120,120,.15), rgba(230,230,230,.5)); filter:blur(2px); opacity:0; pointer-events:none;
  animation:smear .5s ease-in .9s both, bspin 2.3s linear .9s both; }
@keyframes bspin { to { rotate:2600deg; } }
@keyframes smear { to { opacity:.95; } }
.spk { animation:fadeSpk .5s ease-in .9s both; } @keyframes fadeSpk { to { opacity:.15; } }
/* smoke pours out behind (left), rising and swelling */
.smoke { position:absolute; left:10px; top:48px; width:50px; height:24px; animation:smk 2.4s linear .75s both; }
@keyframes smk { 0% { opacity:0; } 12% { opacity:1; } 85% { opacity:1; } 100% { opacity:0; } }
.smoke i { position:absolute; left:14px; top:0; width:34px; height:34px; border-radius:50%; background:radial-gradient(circle, rgba(235,230,232,.95), rgba(205,200,203,.45) 55%, transparent 72%); filter:blur(3px);
  animation:puff .9s cubic-bezier(.2,.6,.4,1) var(--d) infinite; opacity:0; }
@keyframes puff { 0% { transform:translate(0,0) scale(.4); opacity:.9; } 100% { transform:translate(var(--x), var(--y)) scale(var(--s)); opacity:0; } }
/* a haze that stays where the burnout was and drifts off after the launch */
.haze { position:absolute; left:-130px; top:0; width:240px; height:90px; border-radius:50%; background:radial-gradient(closest-side, rgba(220,215,218,.55), transparent); filter:blur(12px);
  animation:hz 2.3s ease-out 1s both; opacity:0; }
@keyframes hz { 0% { opacity:0; transform:scale(.5); } 40% { opacity:1; } 75% { opacity:.9; transform:scale(1.1) translateY(-6px); } 100% { opacity:0; transform:scale(1.3) translate(-20px,-14px); } }
/* tyre mark stretched out by the launch */
.mark { position:absolute; left:26px; top:76px; height:5px; width:0; border-radius:3px; background:linear-gradient(90deg, rgba(0,0,0,.0), rgba(0,0,0,.65) 20%, rgba(0,0,0,.4)); filter:blur(.6px);
  animation:mk .45s cubic-bezier(.6,0,.9,.6) 2.55s forwards, mkfade .3s ease 2.95s forwards; }
@keyframes mk { from { width:12px; } to { width:240px; } } @keyframes mkfade { to { opacity:0; } }
@media (prefers-reduced-motion:reduce) { .ptr * { animation:none!important; } }
"""
BODY = f'<div class="ptr" aria-hidden="true"><div class="haze"></div><div class="mark"></div><div class="smoke">{PUFFS}</div><div class="wh">{WHEEL}<div class="blur"></div></div></div>'
h = base.replace("</style>", CSS + "</style>", 1).replace("<script>", BODY + "<script>", 1)
open("r3-burnout.html", "w").write(h); print("r3-burnout.html")
