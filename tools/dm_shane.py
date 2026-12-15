"""DM Shane a preview through the DPGS bot: `dm_shane.py "<text>" [file ...]`. Only ever DMs Shane (no server posts)."""
import asyncio, os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv; load_dotenv(".env")
import discord
SHANE = 000000000000000000

async def main(text, files):
    c = discord.Client(intents=discord.Intents.none())
    @c.event
    async def on_ready():
        try:
            u = await c.fetch_user(SHANE)
            await u.send(text, files=[discord.File(f) for f in files], allowed_mentions=discord.AllowedMentions.none())
            print("sent")
        finally:
            await c.close()
    await c.start(os.environ["INSPECT_BOT_TOKEN"])

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1].startswith("-") or not all(Path(f).is_file() for f in sys.argv[2:]):
        sys.exit("usage: dm_shane.py \"<text>\" [file ...]")
    asyncio.run(main(sys.argv[1], [os.path.abspath(f) for f in sys.argv[2:]]))
