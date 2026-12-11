"""DPGS HQ launch post (Shane 2026-12-10: "could look better, ping @everyone"). `python hq_launch.py preview` DMs it to
Shane; `python hq_launch.py post` posts it in #announcements with @everyone (only on Shane's go). Done once: hq_launch.done."""
import asyncio, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv; load_dotenv(".env")
import discord, cards
SHANE, DONE, IMAGE = 000000000000000000, HERE / "hq_launch.done", HERE / "assets" / "hq-launch.png"

def card():
    e = cards.house(cards.PINK, "🚀 OUT NOW", "DPGS HQ is live",
                    "The crew's own app is here, on your **phone, tablet and PC**.", fields=[
        ("What's inside", "🪪 Your rider card, and design your plate in the app\n🏆 The leaderboard, live\n"
                          "🎬 Every clip from #media in one place\n🎙️ Who's in voice right now\n"
                          "🔔 Pings when a rideout starts and when the weekly leaderboard drops", False),
        ("Get in", "**[Open DPGS HQ](https://dpgs-hq.tailnet.ts.net)**, then tap **Log in with Discord**\n-# or type `/hq` anywhere in the server", False),
        ("Install it", "Tap **Install** on Home\niPhone: Share › Add to Home Screen", True),
        ("Notifications", "Me › Notifications › **Turn on**", True),
        ("Opened inside Discord?", "Tap **⋮ › Open in Chrome** (iPhone: **Open in Safari**) to install it. iPhone notifications only work once it's on your home screen", False),   # v5, Shane 2026-12-11
        ("Something not right?", "Send <@000000000000000000> a **screenshot** or **screen recording** of it 📸", False),   # Shane approved v4, 2026-12-11
    ])
    e.set_image(url="attachment://dpgs-hq.png")
    return e

async def main(mode):
    c = discord.Client(intents=discord.Intents(guilds=True))
    @c.event
    async def on_ready():
        try:
            f = discord.File(IMAGE, "dpgs-hq.png")
            if mode == "preview":
                u = await c.fetch_user(SHANE)
                await u.send("**Preview: launch post v5** (Get in link + Log in with Discord; Opened inside Discord? tip; Something not right? › screenshots to Shane) (#announcements, Sun 13 Dec ~6pm, pings @everyone; the ping doesn't fire in this preview). Say go.")
                await u.send("@everyone", embed=card(), file=f, allowed_mentions=discord.AllowedMentions.none())
            elif mode == "post" and not DONE.exists():
                g = c.get_guild(int(os.environ["GUILD_ID"]))
                ch = next(x for x in g.text_channels if x.name.split("・")[-1] == "announcements")
                m = await ch.send("@everyone", embed=card(), file=f, allowed_mentions=discord.AllowedMentions(everyone=True))
                await m.add_reaction("🔥")
                DONE.write_text(str(m.id))
            print("ok", mode)
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("preview", "post"):
        sys.exit("usage: hq_launch.py preview|post")
    asyncio.run(main(sys.argv[1]))
