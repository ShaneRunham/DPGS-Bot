"""One-off (Shane 2026-12-10): open DPGS HQ to staff for the pre-launch test, Fri 11 Dec 12:00 (hq-stafftest.timer).
HQ_PUBLIC=staff in .env, Funnel on for the dpgs-hq node (login still keeps everyone but staff out), bot restarted so /hq
shows for everyone (anyone else gets "coming soon"), then a DM to Shane. The invite is DMed to TESTERS (Kingpin and
Wheelie racer, Shane 2026-12-10; not in a channel, the other two Co-Owners can see every staff channel) only if
hq_stafftest.note exists (written when Shane says go on the preview). Done once: hq_stafftest.done."""
import asyncio, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.chdir(HERE); sys.path.insert(0, str(HERE))
from dotenv import load_dotenv
DONE, NOTE, ENV = HERE / "hq_stafftest.done", HERE / "hq_stafftest.note", HERE / ".env"
TS = ["docker", "exec", "dpgs-hq-tailscale", "tailscale", "--socket=/tmp/ts.sock"]
SHANE = 000000000000000000
TESTERS = {000000000000000000: "Kingpin", 000000000000000000: "Wheelie racer"}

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
            told = []
            for uid, name in (TESTERS.items() if note else []):
                try:
                    await (await c.fetch_user(uid)).send(note, allowed_mentions=discord.AllowedMentions.none())
                    told.append(f"✅ {name}")
                except discord.HTTPException as e:
                    told.append(f"⚠️ {name}: DMs closed ({e.status})")
            u = await c.fetch_user(SHANE)
            ok = funnel.returncode == 0
            await u.send(f"🌐 **DPGS HQ staff test is open.** Staff can type `/hq` now.{'' if ok else ' ⚠️ Funnel failed: ' + (funnel.stderr or funnel.stdout)[-300:]}"
                         + (f"\nInvites: {' · '.join(told)}" if note else "\nNo invites sent (no go given)."))
        finally:
            await c.close()
    asyncio.run(c.start(os.environ["INSPECT_BOT_TOKEN"]))

if __name__ == "__main__":
    main()
