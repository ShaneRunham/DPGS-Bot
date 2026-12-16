"""Ranks moment (16 Dec): when you move up a place, the 3D wheel rolls in under the podium, burnout smoke covers it,
you swap places (3rd -> 2nd here, a demo), the smoke clears, the chase line updates. Built on p-ranks.html (gen14)."""
import random, re
random.seed(9)
h = open("p-ranks.html").read()
def rnd(a, b): return round(random.uniform(a, b), 2)
W = 54
TI, TB, TS, TL = .3, .9, 1.62, 2.0
RD = .7
def bez(x1, y1, x2, y2):
    def f(t):
        lo, hi = 0.0, 1.0
        for _ in range(40):
            m = (lo + hi) / 2; X = 3*(1-m)**2*m*x1 + 3*(1-m)*m**2*x2 + m**3
            lo, hi = (m, hi) if X < t else (lo, m)
        m = (lo + hi) / 2; return 3*(1-m)**2*m*y1 + 3*(1-m)*m**2*y2 + m**3
    return f
prog = bez(.22, .7, .3, 1)
ROLL = " ".join(f"{t:.1f}% {{ background-position:-{(int(prog(t/100) * 36 * 230/170)) % 36 * W}px 0; }}" for t in [i*2.5 for i in range(41)])
JET = "".join(f'<i style="--d:{i*0.02:.3f}s;--t:{rnd(.5,.8)}s;--x:{rnd(-190,190)}px;--y:{rnd(-70,-8)}px;--s:{rnd(2.6,3.8)}"></i>' for i in range(56))
BIL = "".join(f'<i style="--d:{i*0.06:.2f}s;--t:{rnd(1.1,1.6)}s;--x:{rnd(-200,200)}px;--y:{rnd(-120,-30)}px;--s:{rnd(2.6,3.8)}"></i>' for i in range(18))

CSS = f"""
.pod {{ position:relative; }}
.lv {{ position:absolute; left:calc(50% - {W//2}px); bottom:-8px; width:{W}px; height:{W}px; z-index:4; pointer-events:none; }}
.lv .wh {{ position:absolute; inset:0; animation:rollin {RD}s cubic-bezier(.22,.7,.3,1) {TI}s both, kick .2s cubic-bezier(.3,1.6,.5,1) {TB}s, shud .9s linear {TB+.15:.2f}s, launch .55s cubic-bezier(.55,0,.85,.4) {TL}s forwards; }}
@keyframes rollin {{ from {{ transform:translateX(-230px); }} to {{ transform:translateX(0); }} }}
@keyframes kick {{ 35% {{ transform:translate(-2px,-3px) rotate(-2deg); }} }}
@keyframes shud {{ {" ".join(f"{p}% {{ transform:translate({rnd(-1,1)}px,{rnd(-.8,.3)}px); }}" for p in range(0, 101, 5))} }}
@keyframes launch {{ 0% {{ transform:translate(0,0) scale(1); }} 20% {{ transform:translate(-5px,1px) scale(1.04,.95); }} 32% {{ transform:translate(-2px,0) scale(1); }} 100% {{ transform:translate(300px,0); }} }}
.lv .sp {{ position:absolute; inset:0; background-repeat:no-repeat; filter:drop-shadow(0 3px 4px rgba(0,0,0,.6)); }}
.lv .sharp {{ background-image:url(wheel-sharp.webp); background-size:{W*36}px {W}px; animation:turn {RD}s step-end {TI}s both, fadeout .08s linear {TB+.12:.2f}s forwards; }}
@keyframes turn {{ {ROLL} }}
.lv .blur {{ background-image:url(wheel-blur.webp); background-size:{W*6}px {W}px; opacity:0; animation:fadein .1s linear {TB}s forwards, whirl .16s steps(6) {TB}s infinite; }}
@keyframes whirl {{ from {{ background-position:0 0; }} to {{ background-position:-{W*6}px 0; }} }}
@keyframes fadein {{ to {{ opacity:1; }} }} @keyframes fadeout {{ to {{ opacity:0; }} }}
.lv .ground {{ position:absolute; left:2px; right:2px; bottom:-4px; height:6px; border-radius:50%; background:radial-gradient(closest-side, rgba(0,0,0,.8), transparent);
  animation:rollin {RD}s cubic-bezier(.22,.7,.3,1) {TI}s both, gout .25s ease {TL}s forwards; }}
@keyframes gout {{ to {{ opacity:0; transform:translateX(40px) scaleX(.5); }} }}
.lv .fx {{ position:absolute; left:-200px; top:-150px; width:420px; height:220px; filter:url(#smk); pointer-events:none; }}
.lv .o {{ position:absolute; left:212px; top:{150+W-1}px; width:0; height:0; }}
.lv .jet, .lv .bil {{ position:absolute; animation:on {TL-TB+.1:.2f}s linear {TB}s both; }}
@keyframes on {{ 0% {{ opacity:0; }} 10% {{ opacity:1; }} 85% {{ opacity:1; }} 100% {{ opacity:0; }} }}
.lv .jet i, .lv .bil i {{ position:absolute; left:-10px; top:-10px; width:20px; height:20px; border-radius:50%; opacity:0; }}
.lv .jet i {{ background:radial-gradient(circle, rgba(238,234,236,.85), rgba(212,207,210,.4) 45%, transparent 68%); filter:blur(3px); animation:jet var(--t) cubic-bezier(.15,.7,.35,1) calc({TB}s + var(--d)) infinite; }}
@keyframes jet {{ 0% {{ transform:translate(0,0) scale(.4); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.lv .bil i {{ width:34px; height:34px; left:-17px; top:-17px; background:radial-gradient(circle, rgba(220,215,218,.65), rgba(175,170,173,.3) 55%, transparent 70%); filter:blur(5px);
  animation:bil var(--t) cubic-bezier(.2,.6,.3,1) calc({TB+.06:.2f}s + var(--d)) infinite; }}
@keyframes bil {{ 0% {{ transform:translate(0,0) scale(.6); opacity:0; }} 18% {{ opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.lv .cloud {{ position:absolute; left:-225px; top:-160px; width:450px; height:200px; border-radius:50%; background:radial-gradient(closest-side, rgba(226,221,224,.96) 35%, rgba(214,209,212,.7) 65%, transparent); filter:blur(10px); opacity:0;
  animation:cl 1.9s ease-out {TB+.05:.2f}s both; }}
@keyframes cl {{ 0% {{ opacity:0; transform:scale(.3); }} 28% {{ opacity:1; transform:scale(1); }} 48% {{ opacity:1; transform:scale(1.04); }} 100% {{ opacity:0; transform:scale(1.3) translate(-18px,-24px); }} }}
/* places swap under the smoke */
.pa {{ animation:hide .01s linear {TS}s forwards; }} .pb {{ position:absolute; inset:0; opacity:0; animation:show .01s linear {TS}s forwards; }}
@keyframes show {{ to {{ opacity:1; }} }} @keyframes hide {{ to {{ opacity:0; }} }}
.podw {{ position:relative; margin-top:var(--s6); }} .podw .pod {{ margin-top:0; }}
.pb .c.me .pl {{ animation:settle .55s cubic-bezier(.2,1.5,.4,1) {TB+1.05:.2f}s both; }} @keyframes settle {{ from {{ transform:scale(1.1); filter:brightness(1.5) drop-shadow(0 12px 14px rgba(0,0,0,.6)); }} }}
.chase .ca {{ animation:hide .2s ease {TS}s forwards; }} .chase .cb {{ position:absolute; inset:var(--s3) var(--s4) auto; opacity:0; animation:show .3s ease {TS+.1:.2f}s forwards; }} .chase {{ position:relative; }}
.chase .bar i {{ animation:bar .7s cubic-bezier(.2,.8,.2,1) {TS+.1:.2f}s forwards; }} @keyframes bar {{ to {{ width:62%; }} }}
@media (prefers-reduced-motion:reduce) {{ .lv {{ display:none; }} }}
"""
# the podium as it is (pa) and after the swap (pb): you take 2nd, Rookie drops to 3rd
pod = re.search(r'<div class="pod">.*?</div></div></div>', h).group(0)
cols = re.findall(r'<div class="c[^"]*">.*?</div></div>', pod)
assert len(cols) == 3, len(cols)
left, mid, right = cols
def renum(c, n): return re.sub(r'<div class="n">\d</div>', f'<div class="n">{n}</div>', c)
swapped = f'<div class="pod">{renum(right, 2).replace(">8.3k<", ">11.2k<")}{mid}{renum(left, 3)}</div>'
LV = (f'<div class="lv" aria-hidden="true"><div class="ground"></div>'
      f'<div class="fx"><div class="o"><div class="cloud"></div><div class="bil">{BIL}</div><div class="jet">{JET}</div></div></div>'
      f'<div class="wh"><div class="sp sharp"></div><div class="sp blur"></div></div></div>')
h = h.replace(pod, f'<div class="podw"><div class="pa">{pod}</div><div class="pb">{swapped}</div>{LV}</div>', 1)
chase_t = re.search(r'<div class="t">You\'re 3rd this week<span>[^<]+</span></div>', h).group(0)
h = h.replace(chase_t, f'<div class="ca">{chase_t}</div><div class="cb"><div class="t">You\'re 2nd this week<span>7.2k XP to pass 𝕶𝖎𝖓𝖌𝖕𝖎𝖓</span></div></div>', 1)
h = h.replace("</style>", CSS + "</style>", 1)
h = h.replace("<body>", '<body><svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="smk" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.024 0.04" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="28" xChannelSelector="R" yChannelSelector="G"/></filter></svg>', 1)
open("r12-rankup.html", "w").write(h); print("r12-rankup.html")
