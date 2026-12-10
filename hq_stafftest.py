"""One-off (Shane 2026-12-10): open DPGS HQ to staff for the pre-launch test, Fri 11 Dec 12:00 (hq-stafftest.timer).
HQ_PUBLIC=staff in .env, Funnel on for the dpgs-hq node (login still keeps everyone but staff out), bot restarted so /hq
shows for everyone (non-staff get "coming soon"), then a DM to Shane. The staff note in #staff-talk posts only if
hq_stafftest.note exists (written when Shane says go on the preview). Done once: hq_stafftest.done."""
import asyncio, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv
DONE, NOTE, ENV = HERE / "hq_stafftest.done", HERE / "hq_stafftest.note", HERE / ".env"
TS = ["docker", "exec", "dpgs-hq-tailscale", "tailscale", "--socket=/tmp/ts.sock"]
SHANE = 000000000000000000

def main():
    if DONE.exists():
        return print("already done")
    env = ENV.read_text()
    env = re.sub(r"(?m)^HQ_PUBLIC=.*\n?", "", env).rstrip("\n") + "\nHQ_PUBLIC=staff\n"
    ENV.write_text(env)
    funnel = subprocess.run(TS + ["funnel", "--bg", "8090"], capture_output=True, text=True, timeout=60)
    subprocess.run(["systemctl", "--user", "restart", "inspect-bot"], check=True)
    DONE.write_text("ok")
    load_dotenv(ENV)
    import discord
    c = discord.Client(intents=discord.Intents(guilds=True))
    @c.event
    async def on_ready():
        try:
            note = NOTE.read_text() if NOTE.exists() else None
            if note:
                g = c.get_guild(int(os.environ["GUILD_ID"]))
                ch = next(x for x in g.text_channels if x.name.split("・")[-1] == "staff-talk")
                await ch.send(note, allowed_mentions=discord.AllowedMentions(roles=True))
            u = await c.fetch_user(SHANE)
            ok = funnel.returncode == 0
            await u.send(f"🌐 **DPGS HQ staff test is open.** Staff can type `/hq` now.{'' if ok else ' ⚠️ Funnel failed: ' + (funnel.stderr or funnel.stdout)[-300:]}"
                         + ("\nStaff note posted in #staff-talk." if note else "\nNo staff note posted (no go given)."))
        finally:
            await c.close()
    asyncio.run(c.start(os.environ["INSPECT_BOT_TOKEN"]))

if __name__ == "__main__":
    main()
