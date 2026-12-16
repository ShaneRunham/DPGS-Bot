"""Pull to refresh, take 8: wispy turbulent smoke (as in the level-up, gen12). Was take 7 (16 Dec): the Blender-rendered dirt wheel (Shane approved the look) at 48px, with smaller, lower smoke.
Sprites: wheel-sharp.webp (36 frames, 10 deg apart) for slow turning, wheel-blur.webp (6 frames, Cycles motion blur) for the burnout.
Built on z2-home.html; film with film.py."""
import random
random.seed(11)
base = open("z2-home.html").read()
def rnd(a, b): return round(random.uniform(a, b), 2)
T0, TH, TL = .3, 1.05, 2.5     # pull starts, rev kick, launch
W = 48
JET = "".join(f'<i style="--d:{i*0.022:.3f}s;--t:{rnd(.5,.75)}s;--x:{rnd(-85,-35)}px;--y:{rnd(-16,-2)}px;--s:{rnd(1.6,2.5)}"></i>' for i in range(38))
BIL = "".join(f'<i style="--d:{i*0.085:.3f}s;--t:{rnd(1.2,1.6)}s;--x:{rnd(-115,-55)}px;--y:{rnd(-36,-14)}px;--s:{rnd(2.1,3.0)}"></i>' for i in range(16))
BITS = "".join(f'<b style="--d:{rnd(TH+.05, TL-.2):.2f}s;--x:{rnd(-80,-30)}px;--y:{rnd(-22,-8)}px"></b>' for i in range(7))
BURST = "".join(f'<i style="--x:{rnd(-90,-25)}px;--y:{rnd(-24,4)}px;--s:{rnd(1.6,2.6)}"></i>' for i in range(10))
CSS = f"""
.wrap {{ animation:pull .75s cubic-bezier(.3,.6,.4,1) {T0}s both, hold {TL-TH+.45:.2f}s linear {TH}s both, back .55s cubic-bezier(.32,.72,0,1) {TL+.45:.2f}s both; }}
@keyframes pull {{ from {{ transform:translateY(0); }} to {{ transform:translateY(86px); }} }}
@keyframes hold {{ from, to {{ transform:translateY(76px); }} }} @keyframes back {{ from {{ transform:translateY(76px); }} to {{ transform:translateY(0); }} }}
.ptr {{ position:fixed; top:20px; left:0; right:0; margin:auto; width:{W}px; height:{W}px; z-index:3; }}
.ground {{ position:absolute; left:2px; right:2px; bottom:-4px; height:7px; border-radius:50%; background:radial-gradient(closest-side, rgba(0,0,0,.8), transparent);
  animation:gin .5s ease {T0+.2}s both, gout .25s ease {TL}s forwards; }}
@keyframes gin {{ from {{ opacity:0; transform:scaleX(.3); }} }} @keyframes gout {{ to {{ opacity:0; transform:translateX(30px) scaleX(.5); }} }}
.wh {{ position:absolute; inset:0; animation:drop .75s cubic-bezier(.3,.6,.4,1) {T0}s both, kick .22s cubic-bezier(.3,1.6,.5,1) {TH}s, shud 1.3s linear {TH+.18:.2f}s, launch .5s cubic-bezier(.55,0,.85,.4) {TL}s forwards; }}
@keyframes drop {{ from {{ transform:translateY(-44px); opacity:0; }} 45% {{ opacity:1; }} to {{ transform:translateY(0); }} }}
@keyframes kick {{ 35% {{ transform:translate(-2px,-3px) rotate(-2deg); }} }}
@keyframes shud {{ {" ".join(f"{p}% {{ transform:translate({rnd(-1,1)}px,{rnd(-.8,.3)}px); }}" for p in range(0, 101, 5))} }}
@keyframes launch {{ 0% {{ transform:translate(0,0) scale(1); }} 20% {{ transform:translate(-5px,1px) scale(1.04,.95); }} 32% {{ transform:translate(-2px,0) scale(1); }} 100% {{ transform:translate(260px,0); }} }}
.sp {{ position:absolute; inset:0; background-repeat:no-repeat; filter:drop-shadow(0 3px 4px rgba(0,0,0,.55)); }}
.sharp {{ background-image:url(wheel-sharp.webp); background-size:{W*36}px {W}px; animation:turn .75s steps(36, jump-none) {T0}s both, fadeout .08s linear {TH+.17:.2f}s forwards; }}
@keyframes turn {{ from {{ background-position:0 0; }} to {{ background-position:-{W*35}px 0; }} }}
.blur {{ background-image:url(wheel-blur.webp); background-size:{W*6}px {W}px; opacity:0; animation:fadein .12s linear {TH+.05:.2f}s forwards, whirl .16s steps(6) {TH}s infinite; }}
@keyframes whirl {{ from {{ background-position:0 0; }} to {{ background-position:-{W*6}px 0; }} }}
@keyframes fadein {{ to {{ opacity:1; }} }} @keyframes fadeout {{ to {{ opacity:0; }} }}
.fx {{ position:absolute; left:-170px; top:-60px; width:262px; height:140px; filter:url(#smk); pointer-events:none; }}
.o {{ position:absolute; left:184px; top:{60+W+2}px; width:0; height:0; }}
.jet, .bil {{ position:absolute; animation:on {TL-TH+.15:.2f}s linear {TH}s both; }}
@keyframes on {{ 0% {{ opacity:0; }} 12% {{ opacity:1; }} 88% {{ opacity:1; }} 100% {{ opacity:0; }} }}
.jet i, .bil i, .burst i {{ position:absolute; left:-10px; top:-10px; width:20px; height:20px; border-radius:50%; opacity:0; }}
.jet i {{ background:radial-gradient(circle, rgba(238,234,236,.82), rgba(212,207,210,.38) 45%, transparent 68%); filter:blur(3px); animation:jet var(--t) cubic-bezier(.15,.7,.35,1) calc({TH}s + var(--d)) infinite; }}
@keyframes jet {{ 0% {{ transform:translate(0,0) scale(.4); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.bil i {{ width:28px; height:28px; left:-14px; top:-14px; background:radial-gradient(circle, rgba(218,213,216,.55), rgba(175,170,173,.26) 55%, transparent 70%); filter:blur(5px);
  animation:bil var(--t) cubic-bezier(.2,.6,.3,1) calc({TH+.1:.2f}s + var(--d)) infinite; }}
@keyframes bil {{ 0% {{ transform:translate(0,0) scale(.6); opacity:0; }} 18% {{ opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.bits b {{ position:absolute; left:0; top:-1px; width:2px; height:2px; border-radius:1px; background:#0d0d0d; opacity:0; animation:bit .5s cubic-bezier(.2,.6,.5,1) var(--d) forwards; }}
@keyframes bit {{ 0% {{ transform:translate(0,0); opacity:1; }} 50% {{ transform:translate(calc(var(--x)*.55), var(--y)); }} 100% {{ transform:translate(var(--x), 3px); opacity:0; }} }}
.burst i {{ background:radial-gradient(circle, rgba(236,232,234,.6), rgba(212,207,210,.28) 50%, transparent 70%); filter:blur(5px); animation:burst .8s cubic-bezier(.1,.7,.3,1) {TL+.06:.2f}s forwards; }}
@keyframes burst {{ 0% {{ transform:translate(0,0) scale(.5); opacity:1; }} 100% {{ transform:translate(var(--x),var(--y)) scale(var(--s)); opacity:0; }} }}
.cloud {{ position:absolute; left:-124px; top:{4-(W+2)}px; width:160px; height:54px; border-radius:50%; background:radial-gradient(closest-side, rgba(218,213,216,.48), transparent); filter:blur(10px); opacity:0;
  animation:cl 2.3s ease-out {TH+.15:.2f}s both; }}
@keyframes cl {{ 0% {{ opacity:0; transform:scale(.4); }} 45% {{ opacity:1; }} 70% {{ opacity:.85; transform:scale(1.08) translateY(-4px); }} 100% {{ opacity:0; transform:scale(1.25) translate(-20px,-12px); }} }}
.mark {{ position:absolute; left:22px; top:{W+1}px; height:3px; width:0; border-radius:2px; background:linear-gradient(90deg, transparent, rgba(0,0,0,.7) 15%, rgba(0,0,0,.35)); filter:blur(.5px);
  animation:mk .45s cubic-bezier(.55,0,.85,.4) {TL+.1:.2f}s forwards, mkf .25s ease {TL+.42:.2f}s forwards; }}
@keyframes mk {{ from {{ width:6px; }} to {{ width:200px; }} }} @keyframes mkf {{ to {{ opacity:0; }} }}
@media (prefers-reduced-motion:reduce) {{ .ptr * {{ animation:none!important; }} .blur, .fx, .cloud, .mark {{ display:none; }} }}
"""
BODY = ('<svg width="0" height="0" style="position:absolute" aria-hidden="true"><filter id="smk" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.028 0.045" numOctaves="3" seed="4"/><feDisplacementMap in="SourceGraphic" scale="24" xChannelSelector="R" yChannelSelector="G"/></filter></svg>'
        f'<div class="ptr" aria-hidden="true"><div class="mark"></div><div class="ground"></div>'
        f'<div class="fx"><div class="o"><div class="cloud"></div><div class="bil">{BIL}</div><div class="jet">{JET}</div><div class="bits">{BITS}</div><div class="burst">{BURST}</div></div></div>'
        f'<div class="wh"><div class="sp sharp"></div><div class="sp blur"></div></div></div>')
open("r11-burnout.html", "w").write(base.replace("</style>", CSS + "</style>", 1).replace("<script>", BODY + "<script>", 1))
print("r11-burnout.html")
