"""One-off (2026-12-15, Shane: "tease the updated app"): the rebuilt DPGS HQ teaser in #announcements, no ping, the bot
adds the first 🔥. `python hq_teaser2.py preview` DMs Shane the exact post; `python hq_teaser2.py post` posts it (only on
Shane's go). Won't post twice (hq_teaser2.done)."""
import asyncio, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); os.chdir(HERE)
from dotenv import load_dotenv; load_dotenv(HERE / ".env")
import discord, cards

SHANE, DONE, IMAGE = 000000000000000000, HERE / "hq_teaser2.done", HERE / "assets" / "hq-teaser2.png"
LAUNCH = 1797706800   # Sat 19 Dec 2026 19:00 UK (hq-golive.timer)


def card(g) -> discord.Embed:
    text = ("The crew app's been **rebuilt** from the ground up.\n\n"
            "🧱 A **plate wall** with every crew plate\n🎙️ **Join** voice in one tap · 🎵 **Music** for Flavibot\n"
            f"📰 Announcements and {cards.ch(g, 'main-chat')} right on Home\n…and a lot more under the hood.\n\n"
            f"**Drops <t:{LAUNCH}:F>** (<t:{LAUNCH}:R>)\n\n**React 🔥 if you're in**")
    e = cards.house(cards.PINK, "👀 COMING SATURDAY", "DPGS HQ drops this Saturday", text, logo=False)
    e.set_image(url="attachment://dpgs-hq-teaser.png")
    return e


async def main(mode):
    c = discord.Client(intents=discord.Intents(guilds=True))

    @c.event
    async def on_ready():
        try:
            g = c.get_guild(int(os.environ["GUILD_ID"]))
            f = discord.File(IMAGE, "dpgs-hq-teaser.png")
            if mode == "preview":
                u = await c.fetch_user(SHANE)
                await u.send("**Preview: DPGS HQ teaser** (#announcements, no ping, the bot adds the first 🔥; the date shows in each person's own time with a live countdown). Say go and when.")
                m = await u.send(embed=card(g), file=f)
            elif mode == "post" and not DONE.exists():
                ch = next(x for x in g.text_channels if x.name.split("・")[-1] == "announcements")
                m = await ch.send("@everyone", embed=card(g), file=f, allowed_mentions=discord.AllowedMentions(everyone=True))   # Shane 15 Dec: "@everyone and post it now"
                DONE.write_text(str(m.id))
            else:
                return print("nothing to do")
            await m.add_reaction("🔥")
            print("ok", mode)
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])

if __name__ == "__main__":
    if sys.argv[1:] not in (["preview"], ["post"]):
        sys.exit("usage: hq_teaser2.py preview | post")
    asyncio.run(main(sys.argv[1]))
