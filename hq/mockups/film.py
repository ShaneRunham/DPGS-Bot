"""Smooth, sharp video of a mock-up's idle motion: freeze every CSS animation, step them to t = i/30 s, screenshot at 2x.
film.py <page> <seconds> -> frames-<page>-film/*.png"""
import asyncio, base64, json, os, subprocess, sys, signal
import aiohttp
PORT = 9422; OUT = os.path.dirname(os.path.abspath(__file__)); FPS = 30
STEP = """(t => {
  const b = document.querySelector('.big');
  if (b) { const k = Math.floor(t / 2.6); if (k !== window._k) { window._k = k; window._lt = k * 2.6;
    if (k > 0) { b.textContent = 271 + [0, 1, 2, 1, 2, 3][k % 6]; b.classList.remove('tick'); void b.offsetWidth; b.classList.add('tick'); } } }
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = ((a.animationName === 'tick') ? (t - (window._lt || 0)) : t) * 1000; });
})(TT)"""
async def main(name, secs):
    d = f"{OUT}/frames-{name}-film"; os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(f"{d}/{f}")
    p = subprocess.Popen(["brave-browser", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={OUT}/prof4", "--no-first-run", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        async with aiohttp.ClientSession() as s:
            for _ in range(40):
                try: tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
                except Exception: await asyncio.sleep(0.5)
            tab = next(t for t in tabs if t["type"] == "page")
            async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                n = 0
                async def cmd(method, **params):
                    nonlocal n; n += 1; i = n
                    await ws.send_json({"id": i, "method": method, "params": params})
                    async for m in ws:
                        x = json.loads(m.data)
                        if x.get("id") == i: return x.get("result", {})
                await cmd("Page.enable")
                await cmd("Page.addScriptToEvaluateOnNewDocument", source="window.setInterval = () => 0;")   # the number roll is stepped by hand
                await cmd("Emulation.setDeviceMetricsOverride", width=412, height=915, deviceScaleFactor=2, mobile=False)
                await cmd("Page.navigate", url=f"http://127.0.0.1:8766/{name}.html"); await asyncio.sleep(3)
                total = int(secs * FPS)
                for i in range(total):
                    await cmd("Runtime.evaluate", expression=STEP.replace("TT", f"{i / FPS:.5f}"))
                    await cmd("Runtime.evaluate", expression="new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))", awaitPromise=True)
                    r = await cmd("Page.captureScreenshot", format="png")
                    open(f"{d}/{i:05d}.png", "wb").write(base64.b64decode(r["data"]))
                print(name, total, "frames")
    finally:
        os.killpg(p.pid, signal.SIGTERM)
asyncio.run(main(sys.argv[1], float(sys.argv[2])))
