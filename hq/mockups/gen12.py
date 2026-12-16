"""Level-up v3 (16 Dec; Shane: "could do with refinement"): rolling synced to distance (and the right way round), wispy turbulent smoke,
number settles with its own glint as the smoke thins, tighter one-climax timing. Was: Level-up moment, 3D wheel version (16 Dec; Shane: "make the level-up moment use the 3D wheel style too").
The rendered wheel rolls in along the mini plates, stops on Level, does a burnout whose smoke hides the number change 30 -> 31,
launches off across the other plates leaving a tyre mark, the smoke clears to a glowing 31, then the plate light sweep and the toast.
Built on z2-home.html; film with film.py."""
import random
random.seed(5)
base = open("z2-home.html").read()
def rnd(a, b): return round(random.uniform(a, b), 2)
W = 54
TI, TB, TS, TL = .25, .85, 1.45, 1.9
RD = .6   # roll-in duration
import math
def bez(x1, y1, x2, y2):
    # CSS cubic-bezier: returns progress for time fraction t
    def f(t):
        lo, hi = 0.0, 1.0
        for _ in range(40):
            m = (lo + hi) / 2; X = 3*(1-m)**2*m*x1 + 3*(1-m)*m**2*x2 + m**3
            lo, hi = (m, hi) if X < t else (lo, m)
        m = (lo + hi) / 2; return 3*(1-m)**2*m*y1 + 3*(1-m)*m**2*y2 + m**3
    return f
EASE = (.22, .7, .3, 1)
prog = bez(*EASE)
# frame shown at each moment = distance rolled / circumference (170px travel ~ one turn of a 54px wheel); frames go up = clockwise = rolling right
ROLL_KF = ' '.join(f'{t:.1f}% {{ background-position:-{min(35, int(prog(t/100) * 36)) * 54}px 0; }}' for t in [i*2.5 for i in range(41)])      # roll in, burnout starts, number swaps (under smoke), launch
JET = "".join(f'<i style="--d:{i*0.022:.3f}s;--t:{rnd(.5,.75)}s;--x:{rnd(-115,-50)}px;--y:{rnd(-34,-6)}px;--s:{rnd(2.2,3.2)}"></i>' for i in range(40))
BIL = "".join(f'<i style="--d:{i*0.07:.2f}s;--t:{rnd(1.1,1.5)}s;--x:{rnd(-120,-50)}px;--y:{rnd(-40,-12)}px;--s:{rnd(2.3,3.2)}"></i>' for i in range(14))
BITS = "".join(f'<b style="--d:{rnd(TB+.05, TL-.15):.2f}s;--x:{rnd(-80,-30)}px;--y:{rnd(-20,-6)}px"></b>' for i in range(7))
TR = TB + 1.15   # smoke thin enough to see through
CSS = f"""
.mp {{ position:relative; }}
.lv {{ position:absolute; left:{116 - W + 10}px; top:6px; width:{W}px; height:{W}px; z-index:4; pointer-events:none; }}
.lv .wh {{ position:absolute; inset:0; animation:rollin {RD}s cubic-bezier(.22,.7,.3,1) {TI}s both, kick .2s cubic-bezier(.3,1.6,.5,1) {TB}s, shud 1s linear {TB+.15:.2f}s, launch .55s cubic-bezier(.55,0,.85,.4) {TL}s forwards; }}
@keyframes rollin {{ from {{ transform:translateX(-170px); }} to {{ transform:translateX(0); }} }}
@keyframes kick {{ 35% {{ transform:translate(-2px,-3px) rotate(-2deg); }} }}
@keyframes shud {{ {" ".join(f"{p}% {{ transform:translate({rnd(-1,1)}px,{rnd(-.8,.3)}px); }}" for p in range(0, 101, 5))} }}
@keyframes launch {{ 0% {{ transform:translate(0,0) scale(1); }} 20% {{ transform:translate(-5px,1px) scale(1.04,.95); }} 32% {{ transform:translate(-2px,0) scale(1); }} 100% {{ transform:translate(330px,0); }} }}
.lv .sp {{ position:absolute; inset:0; background-repeat:no-repeat; filter:drop-shadow(0 3px 4px rgba(0,0,0,.6)); }}
.lv .sharp {{ background-image:url(wheel-sharp.webp); background-size:{W*36}px {W}px; animation:turn {RD}s step-end {TI}s both, fadeout .08s linear {TB+.12:.2f}s forwards; }}
@keyframes turn {{ """ + ROLL_KF + f""" }}
.lv .blur {{ background-image:url(wheel-blur.webp); background-size:{W*6}px {W}px; opacity:0; animation:fadein .1s linear {TB}s forwards, whirl .16s steps(6) {TB}s infinite; }}
@keyframes whirl {{ from {{ background-position:0 0; }} to {{ background-position:-{W*6}px 0; }} }}
@keyframes fadein {{ to {{ opacity:1; }} }} @keyframes fadeout {{ to {{ opacity:0; }} }}
.lv .ground {{ position:absolute; left:2px; right:2px; bottom:-4px; height:6px; border-radius:50%; background:radial-gradient(closest-side, rgba(0,0,0,.8), transparent);
  animation:rollin {RD}s cubic-bezier(.22,.7,.3,1) {TI}s both, gout .25s ease {TL}s forwards; }}
@keyframes gout {{ to {{ opacity:0; transform:translateX(40px) scaleX(.5); }} }}
.lv .fx {{ position:absolute; left:-160px; top:-70px; width:250px; height:150px; filter:url(#smk); pointer-events:none; }}
.lv .o {{ position:absolute; left:172px; top:{70+W-1}px; width:0; height:0; }}
.lv .jet, .lv .bil {{ position:absolute; animation:on {TL-TB+.1:.2f}s linear {TB}s both; }}
@keyframes on {{ 0% {{ opacity:0; }} 10% {{ opacity:1; }} 85% {{ opacity:1; }} 100% {{ opacity:0; }} }}
.lv .jet i, .lv .bil i {{ position:absolute; left:-10px; top:-10px; width:20px; height:20px; border-radius:50%; opacity:0; }}
.lv .jet i {{ background:radial-gradient(circle, rgba(238,234,236,.85), rgba(212,207,210,.4) 45%, transparent 68%); filter:blur(3px); animation:jet var(--t) cubic-bezier(.15,.7,.35,1) calc({TB}s + var(--d)) infinite; }}
@keyframes jet {{ 0% {{ transform:translate(0,0) scale(.4); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.lv .bil i {{ width:30px; height:30px; left:-15px; top:-15px; background:radial-gradient(circle, rgba(220,215,218,.6), rgba(175,170,173,.3) 55%, transparent 70%); filter:blur(5px);
  animation:bil var(--t) cubic-bezier(.2,.6,.3,1) calc({TB+.08:.2f}s + var(--d)) infinite; }}
@keyframes bil {{ 0% {{ transform:translate(0,0) scale(.6); opacity:0; }} 18% {{ opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.lv .bits b {{ position:absolute; left:0; top:-1px; width:2px; height:2px; border-radius:1px; background:#0d0d0d; opacity:0; animation:bit .5s cubic-bezier(.2,.6,.5,1) var(--d) forwards; }}
@keyframes bit {{ 0% {{ transform:translate(0,0); opacity:1; }} 50% {{ transform:translate(calc(var(--x)*.55), var(--y)); }} 100% {{ transform:translate(var(--x), 3px); opacity:0; }} }}
/* the haze that hides the Level plate while the number changes, then clears */
.lv .cloud {{ position:absolute; left:-130px; top:{-26-(W-1)}px; width:200px; height:96px; border-radius:50%; background:radial-gradient(closest-side, rgba(226,221,224,.97) 30%, rgba(214,209,212,.7) 62%, transparent); filter:blur(8px); opacity:0;
  animation:cl 1.95s ease-out {TB+.05:.2f}s both; }}
@keyframes cl {{ 0% {{ opacity:0; transform:scale(.3); }} 26% {{ opacity:1; transform:scale(1); }} 48% {{ opacity:1; transform:scale(1.04); }} 100% {{ opacity:0; transform:scale(1.35) translate(-18px,-22px); }} }}
.lv .mark {{ position:absolute; left:22px; top:{W+1}px; height:3px; width:0; border-radius:2px; background:linear-gradient(90deg, transparent, rgba(0,0,0,.75) 12%, rgba(0,0,0,.35)); filter:blur(.5px);
  animation:mk .5s cubic-bezier(.55,0,.85,.4) {TL+.1:.2f}s forwards, mkf .5s ease {TL+1.0:.2f}s forwards; }}
@keyframes mk {{ from {{ width:6px; }} to {{ width:250px; }} }} @keyframes mkf {{ to {{ opacity:0; }} }}
/* number change: instant, hidden under the smoke */
.swap {{ position:relative; display:block; background:none!important; color:inherit!important; filter:none!important; }}
.swap span {{ display:block; background:linear-gradient(180deg, var(--gold-hi), var(--gold) 55%, #b48a33); -webkit-background-clip:text; background-clip:text; color:transparent; }}
.swap .b {{ position:absolute; inset:0; opacity:0; animation:show .01s linear {TS}s forwards; }} .swap .a {{ animation:hide .01s linear {TS}s forwards; }}
@keyframes show {{ to {{ opacity:1; }} }} @keyframes hide {{ to {{ opacity:0; }} }}
.swap .b {{ transform-origin:50% 60%; }} .swap {{ animation:settle .5s cubic-bezier(.2,1.5,.4,1) {TR:.2f}s; }}
@keyframes settle {{ from {{ transform:scale(1.12); filter:brightness(1.5); }} }}
.lvl .mini {{ overflow:hidden; animation:frame 1.3s ease-out {TR:.2f}s both; }}
.lvl .mini::after {{ content:""; position:absolute; inset:0; border-radius:9px; background:linear-gradient(105deg, transparent 35%, rgba(255,246,220,.7) 50%, transparent 65%) no-repeat; background-size:260% 100%; background-position:130% 0; mix-blend-mode:screen; animation:glint .7s cubic-bezier(.45,0,.2,1) {TR+.05:.2f}s both; }}
@keyframes glint {{ to {{ background-position:-30% 0; }} }} @keyframes frame {{ 25% {{ box-shadow:0 0 0 1px var(--gold-hi), 0 0 24px rgba(233,196,106,.6), 0 10px 18px -10px var(--shade); }} }}
/* XP bar fills, restarts after the swap */
.xp .bar i {{ width:24%; animation:fill .6s cubic-bezier(.4,0,.2,1) .2s both, reset .6s cubic-bezier(.2,.8,.2,1) {TS+.1:.2f}s forwards; }}
@keyframes fill {{ from {{ width:88%; }} to {{ width:100%; }} }} @keyframes reset {{ from {{ width:0; }} to {{ width:4%; }} }}
.xs {{ position:relative; }} .xs .b2 {{ position:absolute; left:0; top:0; white-space:nowrap; opacity:0; animation:show .25s ease {TS+.1:.2f}s forwards; }} .xs .b1 {{ animation:hide .2s ease {TS}s forwards; }}
/* then the reward: light across your plate, and the note */
.tilt::after {{ content:""; position:absolute; inset:0; -webkit-mask:url(plate2.png) center/100% 100%; mask:url(plate2.png) center/100% 100%; mix-blend-mode:screen; pointer-events:none;
  background:linear-gradient(105deg, transparent 35%, rgba(255,240,200,.25) 45%, rgba(255,250,230,.95) 50%, rgba(255,240,200,.25) 55%, transparent 65%) no-repeat; background-size:250% 100%; background-position:120% 0;
  animation:sweep 1.1s cubic-bezier(.45,0,.2,1) {TR+.15:.2f}s both; }}
@keyframes sweep {{ to {{ background-position:-20% 0; }} }}
.glow {{ animation:bloom 1.6s ease-out {TR+.15:.2f}s both; }} @keyframes bloom {{ 40% {{ opacity:.85; filter:blur(44px) saturate(2.4); }} }}
.toast {{ position:fixed; top:10px; left:12px; right:12px; display:flex; align-items:center; gap:10px; padding:8px 16px 8px 8px; border-radius:99px; z-index:5;
  background:rgba(30,22,26,.9); -webkit-backdrop-filter:blur(24px) saturate(1.6); backdrop-filter:blur(24px) saturate(1.6); border:1px solid rgba(255,255,255,.12); box-shadow:0 12px 30px rgba(0,0,0,.45);
  font-size:14px; font-weight:600; animation:drop .6s cubic-bezier(.32,.72,0,1) {TR+.45:.2f}s both; }}
.toast .pl {{ font-family:var(--plate); font-weight:600; font-size:17px; color:var(--gold); padding:2px 8px; border-radius:6px; border:1.5px solid rgba(233,196,106,.7); background:#140e11; }}
.toast small {{ display:block; font-size:12px; color:var(--soft); font-weight:500; }}
@keyframes drop {{ from {{ transform:translateY(-140%); opacity:0; }} }}
@media (prefers-reduced-motion:reduce) {{ .lv {{ display:none; }} .swap .a {{ display:none; }} .swap .b {{ opacity:1; position:static; }} }}
"""
LV = (f'<div class="lv" aria-hidden="true"><div class="ground"></div>'
      f'<div class="fx"><div class="o"><div class="cloud"></div><div class="bil">{BIL}</div><div class="jet">{JET}</div><div class="bits">{BITS}</div></div></div>'
      f'<div class="wh"><div class="sp sharp"></div><div class="sp blur"></div></div></div>')
import re
h = base
subs = [('<div class="mp"><div class="st"><div class="mini"><div class="in"><div class="v num">30</div>',
         '<div class="mp">' + LV + '<div class="st lvl"><div class="mini"><div class="in"><div class="v num swap"><span class="a">30</span><span class="b">31</span></div>'),
        (re.search(r'<span><b class="num">[^<]+</b> / [^<]+</span>', base).group(0), '<span class="xs"><span class="b1"><b class="num">6,100</b> / 6,100 XP</span><span class="b2"><b class="num">40</b> / 6,350 XP</span></span>'),
        ('<i style="width:24%"></i>', '<i></i>')]
for a, b in subs:
    assert a in h, a[:40]; h = h.replace(a, b, 1)
h = h.replace("</style>", CSS + "</style>", 1).replace("<script>", '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="smk" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.028 0.045" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="26" xChannelSelector="R" yChannelSelector="G"/></filter></svg><div class="toast" role="status"><span class="pl">31</span><span>Level up<small>19 more levels to Absolute Menace</small></span></div><script>', 1)
open("r10-levelup.html", "w").write(h); print("r10-levelup.html")
