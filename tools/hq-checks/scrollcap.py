"""scrollcap.py PORT OUTPREFIX [names...]: each page screen by screen, exactly as the device shows it (CDP)."""
import asyncio, base64, json, sys, aiohttp
PORT, OUT = sys.argv[1], sys.argv[2]
B = "https://dpgs-hq.tailnet.ts.net"
lv = json.load(open('/home/shanerunham/homelab/inspect-bot/levels.json'))
order = [u for u, _ in sorted(lv['week'].items(), key=lambda x: -x[1])]
ALL = [("home", "/"), ("me", "/me"), ("ranks", "/ranks"), ("ranksall", "/ranks?all=1"), ("crew", "/crew"),
       ("everyone", "/crew?all=1"), ("profile", f"/u/{order[1]}"), ("staff", "/staff"), ("offline", "/offline")]
PAGES = [p for p in ALL if len(sys.argv) < 4 or p[0] in sys.argv[3:]]
async def main():
    async with aiohttp.ClientSession() as s:
        tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json()
        tab = next(t for t in tabs if t["type"] == "page" and "dpgs-hq" in t["url"])
        async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
            n = 0
            async def cmd(method, **params):
                nonlocal n; n += 1; i = n
                await ws.send_json({"id": i, "method": method, "params": params})
                async for m in ws:
                    d = json.loads(m.data)
                    if d.get("id") == i: return d.get("result", {})
            async def ev(js): return (await cmd("Runtime.evaluate", expression=js, returnByValue=True))["result"]["value"]
            for name, path in PAGES:
                await cmd("Page.navigate", url=B + path); await asyncio.sleep(3)
                H, vh = await ev("document.documentElement.scrollHeight"), await ev("innerHeight")
                ys, y = [], 0
                while True:
                    ys.append(min(y, max(0, H - vh)))
                    if y + vh >= H: break
                    y += int(vh * 0.85)
                for k, y in enumerate(dict.fromkeys(ys)):
                    await ev(f"scrollTo(0,{y})"); await asyncio.sleep(0.7)
                    r = await cmd("Page.captureScreenshot", format="png")
                    open(f"{OUT}-{name}-{k}.png", "wb").write(base64.b64decode(r["data"]))
                print(name, "page", H, "viewport", vh, "->", len(dict.fromkeys(ys)), "screens")
            await cmd("Page.navigate", url=B + "/")
asyncio.run(main())
