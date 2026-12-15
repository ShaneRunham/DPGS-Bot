"""Step 5 audit: every /v2 page in one logged-in headless Brave (412x915 phone, CPU 4x slower):
load timing, bundle sizes, console errors, fps idle + scrolling, tap targets, names/alt, overflow; then impeccable detect over CDP."""
import asyncio, json, os, subprocess, sys, time, secrets, signal, statistics
import aiohttp
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot"); os.environ.setdefault("HQ_URL", "https://dpgs-hq.tailnet.ts.net")
import hqweb
OUT = "/tmp/hq-checks/v2"; os.makedirs(OUT, exist_ok=True); PORT = 9419
DETECT = os.path.expanduser("~/.claude/skills/impeccable/scripts/impeccable")
FRAMES = """new Promise(res => { const t = []; let last = performance.now(); const end = last + 3000;
  function f(now) { t.push(now - last); last = now; if (now < end) requestAnimationFrame(f); else res(t); } requestAnimationFrame(f); })"""
SCROLL = """(() => { let y = 0, d = 1; const i = setInterval(() => { y += 9 * d; if (y > document.body.scrollHeight - innerHeight || y < 0) d = -d; scrollTo(0, y); }, 16);
  setTimeout(() => clearInterval(i), 3200); })()"""
CHECKS = r"""(() => {
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const name = e => (e.getAttribute('aria-label') || e.textContent || e.title || e.querySelector('img[alt]')?.alt || '').trim();
  const ctl = [...document.querySelectorAll('a[href], button, input, [role=tab], [role=button], label')].filter(vis);
  const small = ctl.map(e => { const r = e.getBoundingClientRect(); return [e, Math.round(r.width), Math.round(r.height)] })
    .filter(([e, w, h]) => (w < 44 || h < 44) && !(e.tagName === 'LABEL' && e.querySelector('input'))).map(([e, w, h]) => `${e.tagName.toLowerCase()}.${(e.className || '').toString().split(' ')[0]} "${name(e).slice(0, 18)}" ${w}x${h}`);
  const noname = ctl.filter(e => (e.tagName === 'BUTTON' || e.tagName === 'A') && !name(e)).map(e => e.outerHTML.slice(0, 90));
  const noalt = [...document.images].filter(i => !i.hasAttribute('alt')).map(i => i.src.slice(-50));
  const brokenimg = [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.src && !i.src.startsWith('data:,')).map(i => i.src.slice(-60));
  const h = [...document.querySelectorAll('h1,h2,h3')].map(e => e.tagName).join(' ');
  const over = document.documentElement.scrollWidth > innerWidth + 1;
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const res = performance.getEntriesByType('resource');
  const kb = t => Math.round(res.filter(r => r.initiatorType === t || r.name.endsWith('.' + t)).reduce((a, r) => a + (r.transferSize || 0), 0) / 1024);
  const lcp = (window.__lcp || 0);
  return { small: [...new Set(small)].slice(0, 25), smallCount: small.length, noname, noalt, brokenimg, headings: h, overflow: over,
           dcl: Math.round(nav.domContentLoadedEventEnd || 0), load: Math.round(nav.loadEventEnd || 0), lcp: Math.round(lcp),
           jsKB: kb('script'), cssKB: kb('css'), imgKB: kb('img'), height: document.documentElement.scrollHeight };
})()"""
async def main(paths):
    p = subprocess.Popen(["brave-browser", "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={OUT}/prof", "--no-first-run", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    report = {}
    try:
        async with aiohttp.ClientSession() as s:
            for _ in range(40):
                try: tabs = await (await s.get(f"http://127.0.0.1:{PORT}/json")).json(); break
                except Exception: await asyncio.sleep(0.5)
            tab = next(t for t in tabs if t["type"] == "page")
            async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
                n = 0; errs = []
                async def cmd(method, **params):
                    nonlocal n; n += 1; i = n
                    await ws.send_json({"id": i, "method": method, "params": params})
                    async for m in ws:
                        d = json.loads(m.data)
                        if d.get("id") == i: return d.get("result", {})
                        if d.get("method") == "Runtime.exceptionThrown": errs.append(d["params"]["exceptionDetails"].get("exception", {}).get("description", "?")[:200])
                        if d.get("method") == "Runtime.consoleAPICalled" and d["params"]["type"] in ("error", "warning"):
                            errs.append(" ".join(str(a.get("value", a.get("description", "")))[:150] for a in d["params"]["args"]))
                        if d.get("method") == "Log.entryAdded" and d["params"]["entry"]["level"] in ("error", "warning"):
                            errs.append(d["params"]["entry"]["text"][:200] + " " + d["params"]["entry"].get("url", "")[-60:])
                async def ev(js): return (await cmd("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True))["result"].get("value")
                for dom in ("Page", "Runtime", "Log", "Network"): await cmd(f"{dom}.enable")
                await cmd("Emulation.setDeviceMetricsOverride", width=412, height=915, deviceScaleFactor=2, mobile=True)
                await cmd("Page.addScriptToEvaluateOnNewDocument", source="new PerformanceObserver(l => { for (const e of l.getEntries()) window.__lcp = e.startTime }).observe({type:'largest-contentful-paint', buffered:true})")
                await cmd("Page.navigate", url=f"{hqweb.base_url()}/login?t={hqweb.sign(f'login:{hqweb.SHANE}:{int(time.time()) + 600}:{secrets.token_hex(8)}')}"); await asyncio.sleep(3)
                for path in paths:
                    errs.clear()
                    await cmd("Network.clearBrowserCache")
                    await cmd("Emulation.setCPUThrottlingRate", rate=4)
                    await ev("localStorage.clear()")   # cold: no saved copy
                    await cmd("Page.navigate", url=hqweb.base_url() + path); await asyncio.sleep(6)
                    r = await ev(CHECKS)
                    t = (await ev(FRAMES))[1:]; await ev(SCROLL); t2 = (await ev(FRAMES))[1:]
                    fps = lambda t: f"{len(t)/3:.0f}fps p95 {sorted(t)[int(len(t)*.95)]:.0f}ms"
                    r["idle"], r["scroll"] = fps(t), fps(t2)
                    await cmd("Emulation.setCPUThrottlingRate", rate=1)
                    await ev("scrollTo(0,0)")
                    r["errors"] = list(dict.fromkeys(errs))[:8]
                    det = await asyncio.create_subprocess_exec(DETECT, "detect", "--cdp", str(PORT), "--target", tab["id"], "--json",
                                                               stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
                    o, e = await asyncio.wait_for(det.communicate(), 180)
                    try: r["detect"] = json.loads(o)
                    except Exception: r["detect"] = (o or e).decode()[-600:]
                    report[path] = r
                    print(path, "done", flush=True)
    finally:
        os.killpg(p.pid, signal.SIGTERM)
    json.dump(report, open(f"{OUT}/report.json", "w"), indent=1)
asyncio.run(main(sys.argv[1:]))
