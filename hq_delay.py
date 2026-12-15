"""DPGS HQ delay notice (Shane 2026-12-15: launch moved from Wed 16 Dec to Wed 30 Dec 19:00 for the React rebuild).
`python hq_delay.py preview` DMs it to Shane; `python hq_delay.py post` posts it in #announcements (only on Shane's go,
no @everyone). Any other argument is refused (HQ-HANDOFF trap 3). Done once: hq_delay.done."""
import asyncio, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv; load_dotenv(".env")
import discord
SHANE, DONE = 000000000000000000, HERE / "hq_delay.done"

TEXT = ("🏍️ **DPGS HQ update**\n"
        "Change of plan: instead of a few more days of polish, the app is getting a **full rebuild**. New look, "
        "smoother on your phone, and a bunch of extra features on top of what we showed you.\n\n"
        "**New drop date: Wednesday 30 December, 7pm** 🗓️\n\n"
        "Worth the wait. See you on the 30th 💯")


async def main(mode):
    c = discord.Client(intents=discord.Intents(guilds=True))

    @c.event
    async def on_ready():
        try:
            if mode == "preview":
                u = await c.fetch_user(SHANE)
                await u.send("**Preview: HQ delay notice** (#announcements, no @everyone). Say go and the bot posts it, "
                             "or copy it and post it yourself.")
                await u.send(TEXT, allowed_mentions=discord.AllowedMentions.none())
            elif mode == "post" and not DONE.exists():
                g = c.get_guild(int(os.environ["GUILD_ID"]))
                ch = next(x for x in g.text_channels if x.name.split("・")[-1] == "announcements")
                await ch.send(TEXT, allowed_mentions=discord.AllowedMentions.none())
                DONE.write_text("posted\n")
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("preview", "post"):
        sys.exit("usage: hq_delay.py preview|post")
    asyncio.run(main(sys.argv[1]))
