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
                await cmd("Performance.enable")
                async def metrics():
                    m = {x["name"]: x["value"] for x in (await cmd("Performance.getMetrics"))["metrics"]}
                    return {k: m.get(k, 0) for k in ("LayoutCount", "RecalcStyleCount", "TaskDuration", "ScriptDuration", "JSHeapUsedSize")}
                for path in ("/me", "/", "/u/000000000000000000", "/plate", "/crew", "/clips"):
                    await cmd("Page.navigate", url=hqweb.base_url() + path); await asyncio.sleep(5)
                    a = await metrics(); await asyncio.sleep(10); b = await metrics()
                    print(f"{path:4} over 10 s idle: layouts +{b['LayoutCount']-a['LayoutCount']:.0f}, style recalcs +{b['RecalcStyleCount']-a['RecalcStyleCount']:.0f}, "
                          f"main-thread busy {1000*(b['TaskDuration']-a['TaskDuration']):.0f} ms, script {1000*(b['ScriptDuration']-a['ScriptDuration']):.0f} ms, heap {b['JSHeapUsedSize']/1e6:.1f} MB")
    finally:
        os.killpg(p.pid, signal.SIGTERM)
asyncio.run(main())
