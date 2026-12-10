"""One-off (2026-12-10, Shane): the DPGS HQ "coming soon" teaser in #announcements, no ping, with the bot's own 🔥
so people react. `python hq_teaser.py preview` DMs Shane the exact post; no argument posts it (run by the user timer
hq-teaser.timer at 19:00 UK, enabled only after Shane's go). Safe to run twice: it won't post a second time.
"""
import asyncio
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
os.chdir(HERE)
from dotenv import load_dotenv  # noqa: E402
load_dotenv(HERE / ".env")
import discord  # noqa: E402
import cards  # noqa: E402

SHANE = 000000000000000000
DONE = HERE / "hq_teaser.done"
IMAGE = HERE / "assets" / "hq-teaser.png"
TEXT = ("**DPGS HQ**, the crew's own app, is nearly here.\n"
        "Your rider card, the leaderboard, the whole crew and who's in voice, on your **phone and PC**.\n\n"
        "Staff are testing it now. Dropping soon 🏍️\n\n"
        "**React 🔥 if you want in**")


def card() -> discord.Embed:
    e = cards.house(cards.PINK, "👀 COMING SOON", "Something's coming to DPGS…", TEXT, logo=False)
    e.set_image(url="attachment://dpgs-hq-teaser.png")
    return e


async def main(preview: bool):
    i = discord.Intents.none()
    i.guilds = True
    c = discord.Client(intents=i)

    @c.event
    async def on_ready():
        try:
            f = discord.File(IMAGE, "dpgs-hq-teaser.png")
            if preview:
                u = c.get_user(SHANE) or await c.fetch_user(SHANE)
                m = await u.send("**Final preview: DPGS HQ teaser** (posts in #announcements at 7pm, no ping, the bot adds the first 🔥). Say go.",
                                 embed=card(), file=f)
            else:
                if DONE.exists():
                    print("already posted"); return
                g = c.get_guild(int(os.environ["GUILD_ID"]))
                ch = next(x for x in g.text_channels if x.name.split("・")[-1] == "announcements")
                m = await ch.send(embed=card(), file=f, allowed_mentions=discord.AllowedMentions.none())
                DONE.write_text(str(m.id))
            await m.add_reaction("🔥")
            print("sent", m.id)
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])


if __name__ == "__main__":
    asyncio.run(main(len(sys.argv) > 1 and sys.argv[1] == "preview"))
