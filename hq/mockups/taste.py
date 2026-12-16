"""Taste test: the same HQ piece (your level + this week's top 3) in six styles. One image, labelled A-F."""
import json, html
H = json.load(open("home.json")); R = json.load(open("ranks.json"))
you = H["you"]; top = R["rows"][:3]; E = html.escape
frac = you["into"] / you["need"]
def nm(p): return E(p["name"])
def k(x): return f"{x/1000:.1f}k"
FONTS = "@font-face { font-family:Inter; src:url(Inter-latin.woff2) format('woff2'); font-weight:100 900; } @font-face { font-family:'Instrument Serif'; src:url(serif.woff2) format('woff2'); font-style:italic; }"
rows3 = lambda cls: "".join(f'<div class="{cls}"><i>{i+1}</i><img src="{r["av"]}"><span>{nm(r)}</span><b>{k(r["xp"])}</b></div>' for i, r in enumerate(top))
CARDS = {
"A": ("Clean", """
.A { background:#0c0c0e; color:#ededef; padding:26px 22px; font-family:Inter; }
.A .l { font-size:12px; color:#8a8a90; font-weight:500; } .A .n { font-size:44px; font-weight:600; letter-spacing:-.04em; margin-top:4px; }
.A .bar { height:4px; background:#1f1f23; border-radius:2px; margin:14px 0 6px; } .A .bar i { display:block; height:100%; width:FR%; background:#ededef; border-radius:2px; }
.A .s { font-size:12.5px; color:#8a8a90; } .A hr { border:0; border-top:1px solid #1d1d21; margin:22px 0 10px; }
.A .r { display:flex; align-items:center; gap:12px; padding:9px 0; font-size:14px; } .A .r i { font-style:normal; color:#5c5c63; width:10px; font-size:12.5px; }
.A .r img { width:24px; height:24px; border-radius:50%; } .A .r span { flex:1; } .A .r b { font-weight:500; color:#b4b4ba; font-variant-numeric:tabular-nums; }
""", lambda: f'<div class="l">Level</div><div class="n">{you["level"]}</div><div class="bar"><i></i></div><div class="s">{you["into"]:,} of {you["need"]:,} XP · #{you["weekPos"]} this week</div><hr><div class="l">This week</div>{rows3("r")}'),
"B": ("Rich", """
.B { position:relative; color:#fff; padding:22px; font-family:Inter; background:#120a10; overflow:hidden; }
.B::before { content:""; position:absolute; inset:-40px; background:url(street.jpg) center/cover; filter:blur(28px) saturate(1.6) brightness(.55); }
.B > * { position:relative; } .B .hd { display:flex; align-items:center; gap:14px; } .B .hd img { width:110px; border-radius:6px; box-shadow:0 14px 30px rgba(0,0,0,.5); }
.B .n { font-size:40px; font-weight:800; letter-spacing:-.04em; line-height:1; } .B .l { font-size:12px; font-weight:700; color:rgba(255,255,255,.7); text-transform:uppercase; letter-spacing:.08em; }
.B .bar { height:6px; background:rgba(255,255,255,.2); border-radius:3px; margin:16px 0 18px; } .B .bar i { display:block; height:100%; width:FR%; background:#fff; border-radius:3px; }
.B .r { display:flex; align-items:center; gap:12px; padding:8px 10px; margin-top:6px; background:rgba(0,0,0,.25); border-radius:12px; font-size:14px; font-weight:650; }
.B .r i { font-style:normal; width:10px; opacity:.7; } .B .r img { width:30px; height:30px; border-radius:8px; } .B .r span { flex:1; } .B .r b { font-weight:800; }
""", lambda: f'<div class="hd"><img src="plate2.png"><div><div class="l">Level</div><div class="n">{you["level"]}</div></div></div><div class="bar"><i></i></div><div class="l" style="margin-bottom:4px">This week</div>{rows3("r")}'),
"C": ("Sharp", """
.C { background:#000; color:#fff; padding:22px; font-family:Inter; }
.C .top { display:flex; align-items:flex-end; justify-content:space-between; } .C .n { font-size:96px; font-weight:900; letter-spacing:-.07em; line-height:.8; }
.C .u { text-align:right; font-size:12px; font-weight:800; text-transform:uppercase; letter-spacing:.04em; color:#9a9a9a; line-height:1.5; } .C .u b { color:#fff; font-size:20px; letter-spacing:-.02em; display:block; }
.C .bar { height:10px; background:#1c1c1c; margin:18px 0 20px; } .C .bar i { display:block; height:100%; width:FR%; background:#ff2d6f; }
.C .r { display:grid; grid-template-columns:28px 28px 1fr auto; align-items:center; gap:10px; padding:10px 0; border-top:1px solid #222; font-size:15px; font-weight:700; }
.C .r i { font-style:normal; font-size:22px; font-weight:900; } .C .r img { width:28px; height:28px; border-radius:50%; } .C .r b { font-size:20px; font-weight:900; letter-spacing:-.03em; }
""", lambda: f'<div class="top"><div class="n">{you["level"]}</div><div class="u">Level<b>#{you["weekPos"]}</b>this week</div></div><div class="bar"><i></i></div>{rows3("r")}'),
"D": ("Street", """
.D { background:#07070a; color:#fff; padding:22px; font-family:Inter; border:1px solid #ff2d6f33; position:relative; }
.D::after { content:""; position:absolute; left:0; top:0; width:4px; height:64px; background:#ff2d6f; }
.D .l { font-size:11px; font-weight:900; letter-spacing:.2em; color:#ff2d6f; } .D .n { font-size:50px; font-weight:900; font-style:italic; letter-spacing:-.04em; transform:skewX(-6deg); }
.D .bar { height:6px; background:#1a1a20; margin:6px 0 18px; transform:skewX(-20deg); } .D .bar i { display:block; height:100%; width:FR%; background:linear-gradient(90deg, #ff2d6f, #ff8a3d); }
.D .r { display:flex; align-items:center; gap:12px; padding:9px 12px; margin-top:6px; background:#121218; transform:skewX(-8deg); font-size:14px; font-weight:800; text-transform:uppercase; }
.D .r > * { transform:skewX(8deg); } .D .r i { font-style:italic; color:#ff2d6f; width:14px; } .D .r img { width:26px; height:26px; } .D .r span { flex:1; } .D .r b { font-style:italic; }
""", lambda: f'<div class="l">LEVEL</div><div class="n">{you["level"]}</div><div class="bar"><i></i></div><div class="l">THIS WEEK</div>{rows3("r")}'),
"E": ("Soft", """
.E { background:#1a1316; color:#f3dde4; padding:20px; font-family:Inter; }
.E .box { background:#2b1f25; border-radius:28px; padding:18px 20px; } .E .l { font-size:13px; font-weight:600; color:#d6b8c2; } .E .n { font-size:42px; font-weight:500; letter-spacing:-.02em; color:#ffd9e2; }
.E .bar { height:12px; background:#3b2a32; border-radius:6px; margin:10px 0 4px; } .E .bar i { display:block; height:100%; width:FR%; background:#ffb1c8; border-radius:6px; }
.E .r { display:flex; align-items:center; gap:12px; padding:10px 14px; margin-top:8px; background:#2b1f25; border-radius:99px; font-size:14px; font-weight:600; }
.E .r i { font-style:normal; width:22px; height:22px; border-radius:50%; background:#5a3c49; display:grid; place-items:center; font-size:12px; color:#ffd9e2; }
.E .r img { width:26px; height:26px; border-radius:50%; } .E .r span { flex:1; } .E .r b { color:#ffd9e2; }
""", lambda: f'<div class="box"><div class="l">Your level</div><div class="n">{you["level"]}</div><div class="bar"><i></i></div><div class="l" style="font-size:12px">{you["into"]:,} / {you["need"]:,} XP</div></div>{rows3("r")}'),
"F": ("Glass", """
.F { position:relative; color:#fff; padding:20px; font-family:Inter; background:#0a0a0d; overflow:hidden; }
.F::before { content:""; position:absolute; inset:-40px; background:url(street.jpg) center/cover; filter:blur(12px) brightness(.6); }
.F > * { position:relative; } .F .g { background:rgba(255,255,255,.08); -webkit-backdrop-filter:blur(24px) saturate(1.7); backdrop-filter:blur(24px) saturate(1.7); border:1px solid rgba(255,255,255,.14);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.2); border-radius:24px; padding:16px 18px; } .F .g + .g { margin-top:10px; }
.F .l { font-size:12px; font-weight:600; color:rgba(255,255,255,.65); } .F .n { font-size:44px; font-weight:300; letter-spacing:-.04em; }
.F .bar { height:5px; background:rgba(255,255,255,.18); border-radius:3px; margin-top:6px; } .F .bar i { display:block; height:100%; width:FR%; background:#fff; border-radius:3px; }
.F .r { display:flex; align-items:center; gap:12px; padding:7px 0; font-size:14px; font-weight:600; } .F .r i { font-style:normal; width:10px; opacity:.6; } .F .r img { width:26px; height:26px; border-radius:50%; } .F .r span { flex:1; }
""", lambda: f'<div class="g"><div class="l">Level</div><div class="n">{you["level"]}</div><div class="bar"><i></i></div></div><div class="g"><div class="l">This week</div>{rows3("r")}</div>'),
}
css = FONTS + """
* { box-sizing:border-box; margin:0; padding:0; } body { width:1236px; background:#1b1b1f; padding:20px; font-family:Inter; color:#fff; }
.wall { display:grid; grid-template-columns:repeat(3, 1fr); gap:20px; }
.cell .tag { display:flex; align-items:baseline; gap:10px; margin:0 0 10px 4px; } .cell .tag b { font-size:28px; font-weight:900; } .cell .tag span { font-size:16px; color:#a1a1aa; font-weight:600; }
.card { border-radius:26px; overflow:hidden; height:400px; } .card img { object-fit:cover; display:block; }
.card span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
""" + "".join(c[1].replace("FR", f"{frac*100:.0f}") for c in CARDS.values())
cells = "".join(f'<div class="cell"><div class="tag"><b>{key}</b><span>{name}</span></div><div class="card {key}">{f()}</div></div>' for key, (name, _, f) in CARDS.items())
open("taste.html", "w").write(f"<!doctype html><html><head><meta charset=utf-8><style>{css}</style></head><body><div class='wall'>{cells}</div></body></html>")
print("ok")
