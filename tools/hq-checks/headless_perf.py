import asyncio, json, os, subprocess, sys, time, secrets, signal, statistics
import aiohttp
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot"); os.environ.setdefault("HQ_URL", "https://dpgs-hq.tailnet.ts.net")
import hqweb
OUT = "/tmp/hq-checks/"; PORT = 9417
FRAMES = """new Promise(res => { const t = []; let last = performance.now(); const end = last + 5000;
  function f(now) { t.push(now - last); last = now; if (now < end) requestAnimationFrame(f); else res(t); } requestAnimationFrame(f); })"""
SCROLL = """(() => { let y = 0, d = 1; const i = setInterval(() => { y += 9 * d; if (y > document.body.scrollHeight - innerHeight || y < 0) d = -d; scrollTo(0, y); }, 16);
  setTimeout(() => clearInterval(i), 5200); })()"""
async def main():
    p = subprocess.Popen(["brave-browser", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={OUT}prof3", "--enable-gpu-rasterization",
                          "--no-first-run", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        async with aiohttp.ClientSession() as s:
            for _ in range(40):
                try: tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
                except Exception: await asyncio.sleep(0.5)
            tab = next(t for t in tabs if t["type"] == "page")
            async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                n = 0; layers = []
                async def cmd(method, **params):
                    nonlocal n; n += 1; i = n
                    await ws.send_json({"id": i, "method": method, "params": params})
                    async for m in ws:
                        d = json.loads(m.data)
                        if d.get("id") == i: return d.get("result", {})
                        if d.get("method") == "LayerTree.layerTreeDidChange": layers[:] = d["params"].get("layers") or []
                async def ev(js): return (await cmd("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True))["result"].get("value")
                await cmd("Page.enable")
                await cmd("Emulation.setDeviceMetricsOverride", width=412, height=915, deviceScaleFactor=3, mobile=True)
                await cmd("Page.navigate", url=f"{hqweb.base_url()}/login?t={hqweb.sign(f'login:{hqweb.SHANE}:{int(time.time()) + 600}:{secrets.token_hex(8)}')}"); await asyncio.sleep(3)
                await cmd("Page.navigate", url=hqweb.base_url() + "/staff"); await asyncio.sleep(4)
                await cmd("Emulation.setCPUThrottlingRate", rate=4)
                await cmd("LayerTree.enable"); await asyncio.sleep(1.5)
                big = sorted(((l.get("width", 0) * l.get("height", 0), l.get("width"), l.get("height")) for l in layers), reverse=True)[:3]
                print("biggest layers (css px):", [(w, h) for _, w, h in big])
                for label, css in (("aurora on", ""), ("aurora off", "body::before{animation:none!important;display:none!important}")):
                    await ev(f"(()=>{{let s=document.getElementById('t');if(!s){{s=document.createElement('style');s.id='t';document.head.append(s)}};s.textContent={css!r}}})()")
                    await asyncio.sleep(1)
                    for mode in ("idle", "scroll"):
                        if mode == "scroll": await ev(SCROLL)
                        t = (await ev(FRAMES))[1:]
                        med = statistics.median(t); bad = sum(1 for x in t if x > 1.5 * med)
                        print(f"{label:9} {mode:6}: {len(t)/5:.0f} fps, median {med:.1f} ms, p95 {sorted(t)[int(len(t)*.95)]:.1f} ms, janky frames {bad}")
    finally:
        os.killpg(p.pid, signal.SIGTERM)
asyncio.run(main())
