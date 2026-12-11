import asyncio, json, subprocess, sys, aiohttp
PORT, SER, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
B = "https://dpgs-hq.tailnet.ts.net"
def cap(name):
    f = subprocess.run(["adb", "-s", SER, "shell", "dumpsys window | grep -m1 mCurrentFocus"], capture_output=True, text=True, timeout=10).stdout
    if "webapps" not in f: print("  skipped", name); return
    open(f"{OUT}-{name}.png", "wb").write(subprocess.run(["adb", "-s", SER, "exec-out", "screencap", "-p"], capture_output=True, timeout=20).stdout)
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
            async def go(p, w=4): await cmd("Page.navigate", url=B + p); await asyncio.sleep(w)
            for d in ("Runtime", "Log"): await cmd(f"{d}.enable")
            await go("/offline", 3); print("offline scrolls:", await ev("document.scrollingElement.scrollHeight > innerHeight")); cap("offline")
            await go("/plate")
            for k in ("style", "letter", "slogan", "frame", "sticker", "condition"):
                if not await ev(f"!!document.querySelector('details[data-k={k}]')"): continue
                await ev(f"(()=>{{const d=document.querySelector('details[data-k={k}]');d.open=true;d.scrollIntoView({{block:'start'}});scrollBy(0,-60)}})()"); await asyncio.sleep(0.8); cap(f"plate-{k}")
            await go("/clips")
            await ev("document.querySelector('a.media.zoom').click()"); await asyncio.sleep(2.5); cap("clip-photo")
            await ev("document.querySelector('.lightbox')?.click()"); await asyncio.sleep(0.5)
            await ev("document.querySelector('a[data-video]').click()"); await asyncio.sleep(3); cap("clip-video")
            await ev("document.querySelector('.lightbox')?.click()")
            await go("/crew?all=1"); await ev("(()=>{const q=document.getElementById('q');q.value='bear';q.dispatchEvent(new Event('input',{bubbles:true}))})()"); await asyncio.sleep(0.8); cap("search-bear")
            bear = await ev("document.querySelector('[data-name]:not(.hide)')?.getAttribute('href')")
            if bear: await go(bear); cap("profile-prospect")
            nop = await ev("(async()=>{const h=await (await fetch('/crew?all=1')).text();const d=new DOMParser().parseFromString(h,'text/html');const r=[...d.querySelectorAll('a.row')].find(a=>a.textContent.includes('No plate yet'));return r&&r.getAttribute('href')})()")
            if nop: await go(nop); cap("profile-noplate")
            await go("/me"); await ev("document.querySelector('a.card.zoom').click()"); await asyncio.sleep(2.5); cap("card-lightbox")
            await ev("document.querySelector('.lightbox')?.click()")
            await go("/staff/log", 5)
            for k in ("staff", "edit", "join"):
                await ev(f"(()=>{{const r=document.querySelector('.fchips input[value={k}]');r.checked=true;r.dispatchEvent(new Event('change',{{bubbles:true}}));scrollTo(0,0)}})()"); await asyncio.sleep(0.8); cap(f"modlog-{k}")
            errs = [e for e in events if e["method"] == "Runtime.exceptionThrown" or (e["method"] == "Log.entryAdded" and e["params"]["entry"]["level"] in ("error", "warning"))]
            print("console errors/warnings:", len(errs)); [print("  ", json.dumps(e["params"])[:250]) for e in errs[:5]]
            await go("/", 1)
asyncio.run(main())
