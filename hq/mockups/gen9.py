"""Pull to refresh, take 5: dirt wheel refined (Shane: sport style out, dirt better but needs refinement). Was take 4 (16 Dec): a proper bike wheel and better motion (Shane: wheel could look better, animation needs improving).
Wheel: tyre + tread, chrome rim lip, split spokes, drilled disc behind, gold caliper that stays still, lighting that stays still.
Motion: pull winds it in, rev kick at the threshold, burnout (spoke smear, shudder, contact-patch smoke jet + billows + rubber bits),
squat then launch right with a smoke burst and tyre mark, page returns after. Built on z2-home.html; film with film.py."""
import math, random
random.seed(7)
base = open("z2-home.html").read()
C = 50  # viewBox 100, centre 50

import sys
V = sys.argv[1] if len(sys.argv) > 1 else "dirt"   # sport (Shane's refs 1+2) or dirt (refs 3+4)
P = lambda r, a: (C + r*math.cos(math.radians(a)), C + r*math.sin(math.radians(a)))
def ring(n, r, rad, ph=0): return "".join(f'<circle cx="{P(r, k*360/n+ph)[0]:.2f}" cy="{P(r, k*360/n+ph)[1]:.2f}" r="{rad}"/>' for k in range(n))
def arc_block(r1, r2, a1, a2):
    p = lambda r, a: "%.2f %.2f" % P(r, a)
    return f"M{p(r2,a1)} A{r2} {r2} 0 0 1 {p(r2,a2)} L{p(r1,a2)} A{r1} {r1} 0 0 0 {p(r1,a1)} Z"
DEFS = """<defs>
<linearGradient id="chr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fafafa"/><stop offset=".45" stop-color="#b9b9b9"/><stop offset=".55" stop-color="#8a8a8a"/><stop offset="1" stop-color="#e2e2e2"/></linearGradient>
<linearGradient id="gun" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#151515"/><stop offset=".45" stop-color="#4a4a4a"/><stop offset=".55" stop-color="#2a2a2a"/><stop offset="1" stop-color="#101010"/></linearGradient>
<radialGradient id="dsc" cx=".42" cy=".38" r=".7"><stop offset="0" stop-color="#e2e2e2"/><stop offset=".7" stop-color="#a5a5a5"/><stop offset="1" stop-color="#6d6d6d"/></radialGradient>
<radialGradient id="side" cx=".35" cy=".3" r=".75"><stop offset="0" stop-color="#444"/><stop offset=".6" stop-color="#1e1e1e"/><stop offset="1" stop-color="#121212"/></radialGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff1c4"/><stop offset=".45" stop-color="#e9c46a"/><stop offset="1" stop-color="#9a7428"/></linearGradient>
<linearGradient id="goldr" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff1c4"/><stop offset=".4" stop-color="#e9c46a"/><stop offset=".6" stop-color="#a8812f"/><stop offset="1" stop-color="#f0d48c"/></linearGradient>
<linearGradient id="knob" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3a3a"/><stop offset="1" stop-color="#161616"/></linearGradient>
<radialGradient id="spec" cx=".3" cy=".22" r=".6"><stop offset="0" stop-color="#fff" stop-opacity=".2"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>"""

if V == "sport":
    # black alloy wheel, 5 split spokes in gunmetal with a lit edge, big floating drilled disc with gold carrier buttons, gold caliper
    SP = "".join(f'<path d="M{C-2.6} {C-11} L{C-1.6} {C-36} L{C+1.6} {C-36} L{C+2.6} {C-11} Z" transform="rotate({i*72+o} {C} {C})"/>' for i in range(5) for o in (-8, 8))
    SMEAR = "".join(f'<g transform="rotate({-d} {C} {C})" opacity="{.55 - i*.07:.2f}">{SP}</g>' for i, d in enumerate([0, 5, 10, 15, 20, 25, 30]))
    grooves = "".join(f'<path d="M{C-3} 3.2 q3 1.8 6 4.2" transform="rotate({k*12} {C} {C})"/>' for k in range(30))
    buttons = "".join(f'<path d="{"M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" % (*P(15, k*45-6), *P(15, k*45+6), *P(20.5, k*45))}"/>' for k in range(8))
    ROT = f"""<g fill="none" stroke="#050505" stroke-width="1.6" stroke-linecap="round">{grooves}</g>
  <circle cx="{C}" cy="{C}" r="41.5" fill="none" stroke="#000" stroke-opacity=".6" stroke-width=".8"/>
  <circle cx="{C}" cy="{C}" r="38.5" fill="#0c0c0c"/>
  <circle cx="{C}" cy="{C}" r="31" fill="url(#dsc)"/><circle cx="{C}" cy="{C}" r="20.5" fill="#262626"/>
  <g fill="#3a3a3a">{ring(20, 27.5, 1.35)}{ring(20, 23.8, 1.15, 9)}</g>
  <g fill="url(#gold)" stroke="#6b501a" stroke-width=".4">{buttons}</g>
  <g class="sharp" fill="url(#gun)" stroke="#8a8a8a" stroke-width=".45">{SP}</g>
  <g class="smear" fill="#3c3c3c">{SMEAR}</g>
  <circle cx="{C}" cy="{C}" r="10.5" fill="#1d1d1d" stroke="#5a5a5a" stroke-width=".8"/><g fill="url(#chr)">{ring(5, 6.8, 1.4)}</g>
  <circle cx="{C}" cy="{C}" r="3.4" fill="#0a0a0a" stroke="#9a9a9a" stroke-width=".8"/>"""
    STATIC = f"""<circle cx="{C}" cy="{C}" r="38" fill="none" stroke="#2a2a2a" stroke-width="2.6"/><circle cx="{C}" cy="{C}" r="39.1" fill="none" stroke="url(#chr)" stroke-width=".7"/>
<path d="{arc_block(25, 33.5, -74, -44)}" fill="url(#gold)" stroke="url(#gold)" stroke-width="2.6" stroke-linejoin="round"/><path d="{arc_block(25, 33.5, -74, -44)}" fill="none" stroke="#6b501a" stroke-width=".6" stroke-linejoin="round"/>"""
    TYRE_R = 48.5
else:
    # dirt bike, refined toward Shane's 3D reference: block knobs (lit top face, shaded sides, staggered rows),
    # deep gold rim with the inner wall showing, 36 crossed spokes with nipples, big chrome hub with dome bolts and windows
    def knob(a, r_out, depth, w, lit):
        # a block seen side-on: dark body, a lighter top face, a thin highlight on its leading edge
        body = f'<rect x="{C-w/2}" y="{C-r_out}" width="{w}" height="{depth}" rx="1.1" fill="#161616" stroke="#050505" stroke-width=".5" transform="rotate({a} {C} {C})"/>'
        top = f'<rect x="{C-w/2+.7}" y="{C-r_out+.5}" width="{w-1.4}" height="{depth*.42:.2f}" rx=".7" fill="{lit}" transform="rotate({a} {C} {C})"/>'
        return body + top
    knobs = "".join(knob(k*10, 49.7, 7.6, 7.9, "#404040") for k in range(36))
    knobs += "".join(knob(k*10+5, 44.6, 4.2, 5.4, "#323232") for k in range(36))
    spokes, nips = [], []
    for k in range(36):
        a = k*10; tw = 38 if k % 2 else -38
        x1, y1 = P(11.5, a); x2, y2 = P(33.4, a + tw)
        spokes.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')
        nips.append(f'<circle cx="{x2:.2f}" cy="{y2:.2f}" r=".75"/>')
    SP = "".join(spokes)
    SMEAR = "".join(f'<g transform="rotate({-d} {C} {C})" opacity="{.45 - i*.05:.2f}">{SP}</g>' for i, d in enumerate([0, 3, 6, 9, 12, 15, 18, 21]))
    windows = "".join(f'<path d="{"M%.2f %.2f L%.2f %.2f L%.2f %.2f L%.2f %.2f Z" % (*P(4.6, k*360/7-9), *P(4.6, k*360/7+9), *P(8, k*360/7+13), *P(8, k*360/7-13))}"/>' for k in range(7))
    bolts = "".join(f'<circle cx="{P(11.2, k*18)[0]:.2f}" cy="{P(11.2, k*18)[1]:.2f}" r=".95" fill="url(#dome)"/>' for k in range(20))
    ROT = f"""<g>{knobs}</g>
  <circle cx="{C}" cy="{C}" r="41.6" fill="url(#side)"/>
  <circle cx="{C}" cy="{C}" r="39.6" fill="none" stroke="#000" stroke-opacity=".7" stroke-width="1.2"/>
  <circle cx="{C}" cy="{C}" r="33.6" fill="#0a0a0a"/>
  <g class="sharp" stroke="url(#wire)" stroke-width=".7" stroke-linecap="round">{SP}</g>
  <g class="smear" stroke="#c4c4c4" stroke-width=".9">{SMEAR}</g>
  <g fill="#e4e4e4" stroke="#6d6d6d" stroke-width=".25">{"".join(nips)}</g>
  <circle cx="{C}" cy="{C}" r="13" fill="url(#hub)" stroke="#5c5c5c" stroke-width=".6"/>{bolts}
  <circle cx="{C}" cy="{C}" r="9.4" fill="url(#hub2)" stroke="#777" stroke-width=".4"/>
  <g fill="#1b1b1b" stroke="#9a9a9a" stroke-width=".3">{windows}</g>
  <circle cx="{C}" cy="{C}" r="3.3" fill="#0d0d0d" stroke="#cfcfcf" stroke-width=".6"/>"""
    STATIC = f"""<circle cx="{C}" cy="{C}" r="36.2" fill="none" stroke="url(#wall)" stroke-width="4"/>
<circle cx="{C}" cy="{C}" r="38.6" fill="none" stroke="url(#goldr)" stroke-width="1.6"/>
<circle cx="{C}" cy="{C}" r="33.8" fill="none" stroke="url(#goldr)" stroke-width=".9"/>
<circle cx="{C}" cy="{C}" r="40.5" fill="none" stroke="#000" stroke-opacity=".55" stroke-width=".5"/>"""
    TYRE_R = 41.6
    DEFS = DEFS.replace("</defs>", """<linearGradient id="wire" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f4f4"/><stop offset=".5" stop-color="#9b9b9b"/><stop offset="1" stop-color="#dcdcdc"/></linearGradient>
<linearGradient id="wall" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d9b25a"/><stop offset=".35" stop-color="#8c6a26"/><stop offset=".65" stop-color="#5e4718"/><stop offset="1" stop-color="#b8913f"/></linearGradient>
<radialGradient id="hub" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#fbfbfb"/><stop offset=".55" stop-color="#b3b3b3"/><stop offset="1" stop-color="#6c6c6c"/></radialGradient>
<radialGradient id="hub2" cx=".6" cy=".65" r=".8"><stop offset="0" stop-color="#e6e6e6"/><stop offset="1" stop-color="#8f8f8f"/></radialGradient>
<radialGradient id="dome" cx=".35" cy=".3" r=".7"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#6a6a6a"/></radialGradient></defs>""")

WHEEL = f"""<svg viewBox="0 0 100 100" width="88" height="88" aria-hidden="true">{DEFS}
<circle cx="{C}" cy="{C}" r="{TYRE_R}" fill="url(#side)"/>
<g class="rot">{ROT}</g>{STATIC}
<circle cx="{C}" cy="{C}" r="{TYRE_R}" fill="url(#spec)"/><circle cx="{C}" cy="{C}" r="48.6" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width=".8"/></svg>"""

def rnd(a, b): return round(random.uniform(a, b), 2)
# dense jet out of the contact patch, along the ground and up
JET = "".join(f'<i style="--d:{i*0.028:.3f}s;--t:{rnd(.5,.75)}s;--x:{rnd(-150,-80)}px;--y:{rnd(-40,-6)}px;--s:{rnd(1.6,2.6)};--r:{rnd(-90,90)}deg"></i>' for i in range(34))
# slow billows that lift and swell behind
BIL = "".join(f'<i style="--d:{i*0.11:.2f}s;--t:{rnd(1.3,1.8)}s;--x:{rnd(-190,-90)}px;--y:{rnd(-80,-30)}px;--s:{rnd(2.6,3.8)};--r:{rnd(-120,120)}deg"></i>' for i in range(14))
# rubber bits flung backwards in arcs
BITS = "".join(f'<b style="--d:{rnd(1.05,2.3)}s;--x:{rnd(-170,-70)}px;--y:{rnd(-60,-20)}px"></b>' for i in range(12))
# launch burst
BURST = "".join(f'<i style="--x:{rnd(-170,-40)}px;--y:{rnd(-55,8)}px;--s:{rnd(2.2,3.6)}"></i>' for i in range(16))

T0, TH, TL = .3, 1.05, 2.55   # pull starts, rev kick at threshold, launch
CSS = f"""
.wrap {{ animation:pull .75s cubic-bezier(.3,.6,.4,1) {T0}s both, hold {TL-TH+.45:.2f}s linear {TH}s both, back .6s cubic-bezier(.32,.72,0,1) {TL+.5:.2f}s both; }}
@keyframes pull {{ from {{ transform:translateY(0); }} to {{ transform:translateY(132px); }} }}
@keyframes hold {{ from, to {{ transform:translateY(118px); }} }} @keyframes back {{ from {{ transform:translateY(118px); }} to {{ transform:translateY(0); }} }}
.ptr {{ position:fixed; top:14px; left:0; right:0; margin:auto; width:88px; height:88px; z-index:3; }}
.ground {{ position:absolute; left:-10px; right:-10px; bottom:-8px; height:14px; border-radius:50%; background:radial-gradient(closest-side, rgba(0,0,0,.75), transparent); filter:blur(3px);
  animation:gin .6s ease {T0+.15}s both, gout .3s ease {TL}s forwards; }}
@keyframes gin {{ from {{ opacity:0; transform:scaleX(.4); }} }} @keyframes gout {{ to {{ opacity:0; transform:translateX(60px) scaleX(.6); }} }}

/* wheel body: drops in as you pull, rev kick, shudder, squat, launch */
.wh {{ position:absolute; inset:0; animation:drop .75s cubic-bezier(.3,.6,.4,1) {T0}s both, kick .25s cubic-bezier(.3,1.6,.5,1) {TH}s, shud 1.4s linear {TH+.2:.2f}s, launch .55s cubic-bezier(.55,0,.85,.4) {TL}s forwards; }}
@keyframes drop {{ from {{ transform:translateY(-70px) rotate(-30deg); opacity:0; }} 40% {{ opacity:1; }} to {{ transform:translateY(0); }} }}
@keyframes kick {{ 0% {{ transform:translateY(0); }} 35% {{ transform:translate(-3px,-5px) rotate(-3deg); }} 100% {{ transform:translateY(0); }} }}
@keyframes shud {{ {" ".join(f"{p}% {{ transform:translate({rnd(-1.8,1.8)}px,{rnd(-1.4,.6)}px) rotate({rnd(-1.2,1.2)}deg); }}" for p in range(0, 101, 5))} }}
@keyframes launch {{ 0% {{ transform:translate(0,0) scale(1); }} 18% {{ transform:translate(-8px,2px) scale(1.04,.95); }} 30% {{ transform:translate(-4px,0) scale(1); }} 100% {{ transform:translate(420px,0); }} }}
/* spin: winds with the pull, revs up, holds at burnout speed, then carries through the launch */
.rot {{ transform-origin:50px 50px; animation:wind .75s cubic-bezier(.4,0,.6,1) {T0}s both, rev {TL-TH:.2f}s cubic-bezier(.5,0,.6,1) {TH}s forwards, go .55s linear {TL}s forwards; }}
@keyframes wind {{ from {{ transform:rotate(-200deg); }} to {{ transform:rotate(0); }} }}
@keyframes rev {{ from {{ transform:rotate(0); }} to {{ transform:rotate(2700deg); }} }}
@keyframes go {{ from {{ transform:rotate(2700deg); }} to {{ transform:rotate(3700deg); }} }}
.smear {{ opacity:0; animation:sm .35s ease-in {TH+.05:.2f}s forwards; }} .sharp {{ animation:sh .35s ease-in {TH+.05:.2f}s forwards; }}
@keyframes sm {{ to {{ opacity:1; }} }} @keyframes sh {{ to {{ opacity:.12; }} }}

/* smoke: from the contact patch (bottom of the tyre), backwards and up */
.fx {{ position:absolute; left:26px; bottom:-6px; width:0; height:0; }}
.jet, .bil {{ position:absolute; left:0; top:0; animation:on {TL-TH+.2:.2f}s linear {TH}s both; }}
@keyframes on {{ 0% {{ opacity:0; }} 10% {{ opacity:1; }} 88% {{ opacity:1; }} 100% {{ opacity:0; }} }}
.jet i, .bil i, .burst i {{ position:absolute; left:-18px; top:-18px; width:36px; height:36px; border-radius:50%; opacity:0; }}
.jet i {{ background:radial-gradient(circle, rgba(240,236,238,.7), rgba(215,210,213,.3) 45%, transparent 68%); filter:blur(5px); animation:jet var(--t) cubic-bezier(.15,.7,.35,1) calc({TH}s + var(--d)) infinite; }}
@keyframes jet {{ 0% {{ transform:translate(0,0) scale(.35) rotate(0); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)) rotate(var(--r)); opacity:0; }} }}
.bil i {{ background:radial-gradient(circle, rgba(215,210,214,.6), rgba(170,165,168,.28) 55%, transparent 70%); filter:blur(6px); animation:bil var(--t) cubic-bezier(.2,.6,.3,1) calc({TH+.1:.2f}s + var(--d)) infinite; }}
@keyframes bil {{ 0% {{ transform:translate(0,0) scale(.6) rotate(0); opacity:0; }} 15% {{ opacity:.9; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)) rotate(var(--r)); opacity:0; }} }}
.bits b {{ position:absolute; left:0; top:-2px; width:3px; height:3px; border-radius:1px; background:#111; opacity:0; animation:bit .55s cubic-bezier(.2,.6,.5,1) var(--d) forwards; }}
@keyframes bit {{ 0% {{ transform:translate(0,0); opacity:1; }} 50% {{ transform:translate(calc(var(--x)*.55), var(--y)); }} 100% {{ transform:translate(var(--x), 6px); opacity:0; }} }}
.burst i {{ background:radial-gradient(circle, rgba(235,231,233,.42), rgba(210,205,208,.2) 50%, transparent 70%); filter:blur(8px); animation:burst .9s cubic-bezier(.1,.7,.3,1) {TL+.08:.2f}s forwards; }}
@keyframes burst {{ 0% {{ transform:translate(0,0) scale(.5); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
/* the cloud left hanging after it goes, drifting up and away */
.cloud {{ position:absolute; left:-200px; top:-10px; width:300px; height:110px; border-radius:50%; background:radial-gradient(closest-side, rgba(220,215,218,.5), transparent); filter:blur(14px); opacity:0;
  animation:cl 2.5s ease-out {TH+.2:.2f}s both; }}
@keyframes cl {{ 0% {{ opacity:0; transform:scale(.4); }} 45% {{ opacity:1; }} 70% {{ opacity:.85; transform:scale(1.1) translateY(-6px); }} 100% {{ opacity:0; transform:scale(1.35) translate(-30px,-22px); }} }}
.mark {{ position:absolute; left:40px; top:84px; height:6px; width:0; border-radius:3px; background:linear-gradient(90deg, transparent, rgba(0,0,0,.7) 15%, rgba(0,0,0,.35)); filter:blur(.7px);
  animation:mk .5s cubic-bezier(.55,0,.85,.4) {TL+.12:.2f}s forwards, mkf .3s ease {TL+.5:.2f}s forwards; }}
@keyframes mk {{ from {{ width:10px; }} to {{ width:330px; }} }} @keyframes mkf {{ to {{ opacity:0; }} }}
@media (prefers-reduced-motion:reduce) {{ .ptr *, .ptr {{ animation:none!important; }} .smear, .jet, .bil, .bits, .burst, .cloud, .mark {{ display:none; }} }}
"""
BODY = (f'<div class="ptr" aria-hidden="true"><div class="cloud"></div><div class="mark"></div><div class="ground"></div>'
        f'<div class="fx"><div class="bil">{BIL}</div><div class="jet">{JET}</div><div class="bits">{BITS}</div><div class="burst">{BURST}</div></div>'
        f'<div class="wh">{WHEEL}</div></div>')
h = base.replace("</style>", CSS + "</style>", 1).replace("<script>", BODY + "<script>", 1)
open("r6-burnout.html", "w").write(h)
# a still of the wheel alone, big, to judge the design
open("r6-wheel.html", "w").write(f"<!doctype html><html><head><meta name=viewport content='width=device-width'><style>html,body{{margin:0;background:#0b080a;height:100%;display:grid;place-items:center}} svg{{width:340px;height:340px}} .smear{{display:none}}</style></head><body>{WHEEL}</body></html>")
print("ok")
