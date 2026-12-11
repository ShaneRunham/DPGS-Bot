import asyncio, json, subprocess, sys, statistics, aiohttp
PORT, SER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
B = "https://dpgs-hq.tailnet.ts.net"
FRAMES = """new Promise(res => { const t = []; let last = performance.now(); const end = last + 5000;
  function f(now) { t.push(now - last); last = now; if (now < end) requestAnimationFrame(f); else res(t); } requestAnimationFrame(f); })"""
SCROLL = """(() => { let y = 0, d = 1; const i = setInterval(() => { y += 12 * d; if (y > document.body.scrollHeight - innerHeight || y < 0) d = -d; scrollTo(0, y); }, 16);
  setTimeout(() => clearInterval(i), 5200); })()"""
def cap(name):
    f = subprocess.run(["adb", "-s", SER, "shell", "dumpsys window | grep -m1 mCurrentFocus"], capture_output=True, text=True, timeout=10).stdout
    if "webapps" in f:
        open(f"{OUT}-{name}.png", "wb").write(subprocess.run(["adb", "-s", SER, "exec-out", "screencap", "-p"], capture_output=True, timeout=20).stdout); print("  captured", name)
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
            async def ev(js): return (await cmd("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True))["result"].get("value")
            await cmd("Network.enable"); await cmd("Network.setCacheDisabled", cacheDisabled=True)
            for path in sys.argv[4:]:
                await cmd("Page.navigate", url=B + path); await asyncio.sleep(5)
                print(path, "| refresh", await ev("new Promise(r=>{let c=0,t0=performance.now();(function f(){c++;if(c<120)requestAnimationFrame(f);else r(Math.round(1000*120/(performance.now()-t0)))})()})"), "Hz")
                cap(path.strip("/").replace("/", "-") or "home")
                for label, css in (("aurora on ", ""), ("aurora off", "body::before{display:none!important}")):
                    await ev(f"(()=>{{let s=document.getElementById('t');if(!s){{s=document.createElement('style');s.id='t';document.head.append(s)}};s.textContent={css!r}}})()")
                    await asyncio.sleep(1)
                    for mode in ("idle", "scroll"):
                        if mode == "scroll": await ev(SCROLL)
                        t = (await ev(FRAMES))[1:]
                        med = statistics.median(t); bad = sum(1 for x in t if x > 1.5 * med)
                        print(f"  {label} {mode:6}: {len(t)/5:.0f} fps, p95 {sorted(t)[int(len(t)*.95)]:.1f} ms, janky {bad}")
                await ev("document.getElementById('t')?.remove();scrollTo(0,0)")
asyncio.run(main())
