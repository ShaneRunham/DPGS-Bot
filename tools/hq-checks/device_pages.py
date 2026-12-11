import asyncio, json, subprocess, sys, aiohttp
PORT, SER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
B = "https://dpgs-hq.tailnet.ts.net"
lv = json.load(open('/home/shanerunham/homelab/inspect-bot/levels.json'))
other = sorted(lv['week'].items(), key=lambda x: -x[1])[1][0]
PAGES = [("home", "/"), ("clips", "/clips"), ("ranks", "/ranks"), ("ranksall", "/ranks?all=1"), ("crew", "/crew"), ("everyone", "/crew?all=1"),
         ("profile", f"/u/{other}"), ("me", "/me"), ("plate", "/plate"), ("staff", "/staff"), ("modlog", "/staff/log"), ("offline", "/offline")]
def onscreen():
    f = subprocess.run(["adb", "-s", SER, "shell", "dumpsys window | grep -m1 mCurrentFocus"], capture_output=True, text=True, timeout=10).stdout
    return "webapps" in f or "chrome" in f
def cap(name):
    if not onscreen():
        print("  skipped", name); return False
    open(f"{OUT}-{name}.png", "wb").write(subprocess.run(["adb", "-s", SER, "exec-out", "screencap", "-p"], capture_output=True, timeout=20).stdout)
    return True
async def main():
    async with aiohttp.ClientSession() as s:
        tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json()
        tab = next(t for t in tabs if t["type"] == "page" and "dpgs-hq" in t["url"])
        async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
            n = 0; events = []
            async def cmd(method, **params):
                nonlocal n; n += 1; i = n
                await ws.send_json({"id": i, "method": method, "params": params})
                async for m in ws:
                    d = json.loads(m.data)
                    if d.get("id") == i: return d.get("result", {})
                    if "method" in d: events.append(d)
            async def ev(js): return (await cmd("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True))["result"].get("value")
            for d in ("Runtime", "Log"): await cmd(f"{d}.enable")
            for name, path in PAGES:
                await cmd("Page.navigate", url=B + path); await asyncio.sleep(4)
                H, vh = await ev("document.documentElement.scrollHeight"), await ev("innerHeight")
                ys, y = [], 0
                while True:
                    ys.append(min(y, max(0, H - vh)))
                    if y + vh >= H: break
                    y += int(vh * 0.8)
                k = 0
                for y in dict.fromkeys(ys):
                    await ev(f"scrollTo(0,{y})"); await asyncio.sleep(0.9)
                    if cap(f"{name}-{k}"): k += 1
                print(name, H, "->", k, "screens")
            errs = [e for e in events if e["method"] == "Runtime.exceptionThrown" or (e["method"] == "Log.entryAdded" and e["params"]["entry"]["level"] in ("error", "warning"))]
            print("console errors/warnings:", len(errs)); [print("  ", json.dumps(e["params"])[:250]) for e in errs[:5]]
            await cmd("Page.navigate", url=B + "/")
asyncio.run(main())
