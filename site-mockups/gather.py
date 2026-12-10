import asyncio, os, sys, json, time, datetime as dt
sys.path.insert(0, "/home/shanerunham/homelab/inspect-bot"); os.chdir("/home/shanerunham/homelab/inspect-bot")
from dotenv import load_dotenv; load_dotenv(".env")
import discord, levels, crew
OUT = "/tmp/claude-1000/s/002406404609/scratchpad/site/data.json"
i = discord.Intents.none(); i.guilds = True; i.members = True; i.voice_states = True
c = discord.Client(intents=i)
lv = json.load(open("levels.json")); act = json.load(open("activity.json")); cj = json.load(open("crew.json"))
@c.event
async def on_ready():
    try:
        g = c.get_guild(int(os.environ["GUILD_ID"]))
        if not g.chunked: await g.chunk()
        badge_ids = lv.get("badge_roles", [])
        mem = []
        for m in g.members:
            if m.bot: continue
            xp = lv["xp"].get(str(m.id), 0)
            badge = next((r.name for r in m.roles if r.id in badge_ids), None)
            nm = levels.bare(levels.plain(m.display_name))
            if not any(ch.isalnum() for ch in nm): nm = f"{m.display_name} ({m.name})"
            mem.append(dict(id=str(m.id), name=nm, avatar=str(m.display_avatar.replace(size=128, format="png").url),
                            xp=xp, week=lv["week"].get(str(m.id), 0), level=levels.level_of(xp)[0], into=levels.level_of(xp)[1], need=levels.level_of(xp)[2],
                            crew=crew.rank_of(m), tenure=next((r.name for r in m.roles if r.name.startswith("📅")), None), badge=badge,
                            new=any(r.name == crew.NEW for r in m.roles), staff=crew.is_staff(m),
                            top=m.top_role.name, seen=act["seen"].get(str(m.id)),
                            plate=os.path.exists(f"plates_cache/{m.id}.png")))
        vcs = [dict(name=v.name, members=[str(x.id) for x in v.members if not x.bot]) for v in g.voice_channels]
        json.dump(dict(members=mem, vcs=vcs, crew_count=cj.get("count"), taken=time.time()), open(OUT, "w"), ensure_ascii=False, indent=1)
        print("ok", len(mem), [ (v['name'], len(v['members'])) for v in vcs])
    finally:
        await c.close()
asyncio.run(c.start(os.environ["INSPECT_BOT_TOKEN"]))
