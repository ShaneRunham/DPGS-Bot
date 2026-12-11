import asyncio, base64, json, os, subprocess, sys, time, secrets, signal
import aiohttp
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot"); os.environ.setdefault("HQ_URL", "https://dpgs-hq.tailnet.ts.net")
import hqweb
OUT = "/tmp/hq-checks/"; PORT = 9415
async def main():
    p = subprocess.Popen(["brave-browser", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={OUT}prof2",
                          "--no-first-run", "--window-size=1440,900", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        async with aiohttp.ClientSession() as s:
            for _ in range(40):
                try: tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
                except Exception: await asyncio.sleep(0.5)
            tab = next(t for t in tabs if t["type"] == "page")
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
                async def shot(name, full=True):
                    r = await cmd("Page.captureScreenshot", format="png", captureBeyondViewport=full)
                    open(f"{OUT}f-{name}.png", "wb").write(base64.b64decode(r["data"]))
                for dom in ("Page", "Log", "Runtime"): await cmd(f"{dom}.enable")
                link = f"{hqweb.base_url()}/login?t={hqweb.sign(f'login:{hqweb.SHANE}:{int(time.time()) + 600}:{secrets.token_hex(8)}')}"
                await cmd("Page.navigate", url=link); await asyncio.sleep(3)
                B = hqweb.base_url()
                for W, H, mob, tag in ((1440, 900, False, "pc"), (412, 915, True, "ph")):
                    await cmd("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1 if not mob else 2, mobile=mob)
                    for name, path in (("home", "/"), ("clips", "/clips"), ("me", "/me"), ("staff", "/staff"), ("plate", "/plate")):
                        await cmd("Page.navigate", url=B + path); await asyncio.sleep(4 if name != "clips" else 6)
                        await shot(f"{tag}-{name}")
                    await cmd("Page.navigate", url=B + "/crew?all=1"); await asyncio.sleep(3)
                    await ev("(()=>{const q=document.getElementById('q');q.value='show';q.dispatchEvent(new Event('input',{bubbles:true}))})()")
                    await asyncio.sleep(0.5); print(tag, "search 'show' visible rows:", await ev("[...document.querySelectorAll('[data-name]')].filter(r=>!r.classList.contains('hide')).map(r=>r.querySelector('.nm').textContent)"))
                    await ev("(()=>{const q=document.getElementById('q');q.value='zzzz';q.dispatchEvent(new Event('input',{bubbles:true}))})()")
                    await asyncio.sleep(0.3); print(tag, "no-match card shown:", await ev("!document.getElementById('q-none').classList.contains('hide')"))
                    await shot(f"{tag}-search", False)
                # plate preview: pick another font, wait for the new image
                await cmd("Page.navigate", url=B + "/plate"); await asyncio.sleep(4)
                before = await ev("document.getElementById('pm-img').src.slice(0,40)")
                t0 = time.time()
                await ev("(()=>{const r=document.querySelector('input[name=font][value=slab]');r.checked=true;r.dispatchEvent(new Event('change',{bubbles:true}))})()")
                for _ in range(40):
                    await asyncio.sleep(0.25)
                    if (await ev("document.getElementById('pm-img').src.slice(0,22)")) == "data:image/webp;base64": break
                print("preview updated in", round(time.time() - t0, 1), "s; error text:", repr(await ev("document.getElementById('pm-err').textContent")))
                await shot("ph-plate-preview", False)
                await ev("(()=>{const t=document.getElementById('pm-text');t.value='KINGPIN';t.dispatchEvent(new Event('input',{bubbles:true}))})()")
                await asyncio.sleep(5); print("taken-text error:", repr(await ev("document.getElementById('pm-err').textContent")))
                errs = [e for e in events if e["method"] == "Runtime.exceptionThrown" or (e["method"] == "Log.entryAdded" and e["params"]["entry"]["level"] in ("error", "warning"))]
                print("console errors/warnings:", len(errs)); [print("  ", json.dumps(e["params"])[:300]) for e in errs[:8]]
    finally:
        os.killpg(p.pid, signal.SIGTERM)
asyncio.run(main())
