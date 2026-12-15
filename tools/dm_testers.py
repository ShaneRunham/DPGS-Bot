"""DM the step 7 tester invite (a house card + banner of the new app + an Open button) to the testers; staff testers
get the Staff field, Rookie the iPhone one. `dm_testers.py --preview` sends all three to Shane only. Only DMs."""
import asyncio, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv; load_dotenv(".env")
import discord, cards

SHANE, BRYDZ = 000000000000000000, 000000000000000000
STAFF = {000000000000000000, 000000000000000000}   # Kingpin, Wheelie racer
IPHONE = {BRYDZ, 000000000000000000}   # Rookie, jorgeskies (Shane 15 Dec: Jorge has an iPhone)
NAMES = {000000000000000000: "Kingpin", 000000000000000000: "Wheelie racer", BRYDZ: "Rookie",
         000000000000000000: "n0tjxrge787"}
URL, IMAGE = "https://dpgs-hq.tailnet.ts.net/v2/", HERE / "assets" / "hq-v2-testers.png"


def card(uid: int) -> discord.Embed:
    fields = [("What's new", "📰 Announcements and #main-chat on Home\n🎙️ **Join** busy voice in one tap · 🎵 **Music** for Flavibot\n"
                             "🪪 A new **plate maker** · 🟢 who's online on Crew\n📜 The rules and who to ask", False)]
    if uid in STAFF:
        fields.append(("🛡️ For staff", "The Staff tab: **Notify everyone** and the Mod log\n**History** on member profiles", False))
    if uid in IPHONE:
        fields.append(("📱 On your iPhone", "Check **Join** and **Open in Discord** open the Discord app\nOnce it's on your home screen, "
                                            "turn on **Notifications** on Me", False))
    fields += [("Install it", "Tap **Install** on Home\niPhone: Safari › Share › Add to Home Screen", True),
               ("Keep the old one", "Until launch. Notifications\nmight come twice till then", True),
               ("Something off?", f"Send <@{SHANE}> a **screenshot** or **screen recording** 📸", False)]
    e = cards.house(cards.PINK, "🧪 TESTERS ONLY", "The new DPGS HQ",
                    "Rebuilt from the ground up: same look, quicker, more in it. You get it before everyone else does "
                    "on **Wed 30 Dec at 7pm**.\n**[Open the new HQ](https://dpgs-hq.tailnet.ts.net/v2/)** · already signed in if you've used HQ before.", fields=fields,
                    footer="Keep it between us until launch 🤫")
    e.set_image(url="attachment://hq-v2.png")
    return e


def view() -> discord.ui.View:
    v = discord.ui.View()
    v.add_item(discord.ui.Button(label="Open the new HQ", url=URL, emoji="🚀"))
    return v


ONLY = None   # --preview <id>: just that tester's card


async def main(preview: bool):
    c = discord.Client(intents=discord.Intents.none())

    @c.event
    async def on_ready():
        try:
            if preview:
                u = await c.fetch_user(SHANE)
                if ONLY is None:
                    await u.send("To forward, in this order: Kingpin, Wheelie racer, Rookie (staff, staff, iPhone version).")
                for uid, n in NAMES.items():
                    if ONLY is not None and uid != ONLY:
                        continue
                    await u.send(embed=card(uid), view=view(), file=discord.File(IMAGE, "hq-v2.png"),
                                 allowed_mentions=discord.AllowedMentions.none())
                print("preview sent to Shane")
            else:
                for uid, n in NAMES.items():
                    try:
                        await (await c.fetch_user(uid)).send(embed=card(uid), view=view(), file=discord.File(IMAGE, "hq-v2.png"),
                                                             allowed_mentions=discord.AllowedMentions.none())
                        print("sent", n)
                    except discord.HTTPException as e:
                        print("FAILED", n, e.status)
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--preview" and sys.argv[2].isdigit():
        ONLY = int(sys.argv.pop())
    if sys.argv[1:] not in (["--preview"], ["--send"]):
        sys.exit("usage: dm_testers.py --preview [tester id] | --send")
    asyncio.run(main(sys.argv[1] == "--preview"))
