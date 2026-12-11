import asyncio, json, sys, aiohttp
async def main():
    async with aiohttp.ClientSession() as s:
        tabs = await (await s.get(f"http://127.0.0.1:{sys.argv[1]}/json")).json()
        tab = next(t for t in tabs if t["type"] == "page" and "dpgs-hq" in t["url"])
        async with s.ws_connect(tab["webSocketDebuggerUrl"], max_msg_size=0) as ws:
            await ws.send_json({"id": 1, "method": "Page.navigate", "params": {"url": sys.argv[2]}})
            async for m in ws:
                if json.loads(m.data).get("id") == 1: print("navigated", tab["id"]); break
asyncio.run(main())
