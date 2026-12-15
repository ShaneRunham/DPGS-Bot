"""One-off: DPGS HQ launch, Sat 19 Dec 19:00 (hq-golive.timer; Shane 2026-12-15 "go for Saturday 7pm", was 30 Dec).
1. HQ_PUBLIC=on in .env (crew only: Prospect/Certi/Elite + staff; Shane 2026-12-11), Funnel on, bot restarted.
   HQ_ANNIV=on too (crew anniversary pings, Shane 15 Dec). HQ_PUBLIC=on also makes the rebuilt app THE app (hqv2.live): /v2 opens for everyone allowed, old pages redirect into /v2.
2. Waits until the site answers with the bot connected, then posts the launch card (hq_launch.py post: @everyone).
3. DMs Shane what happened. Done once: hq_golive.done. To hold the launch: systemctl --user disable --now hq-golive.timer."""
import os, re, subprocess, sys, time, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent
os.chdir(HERE)
DONE, ENV = HERE / "hq_golive.done", HERE / ".env"
PY = sys.executable
TS = ["docker", "exec", "dpgs-hq-tailscale", "tailscale", "--socket=/tmp/ts.sock"]

def site_ready() -> bool:
    try:
        with urllib.request.urlopen("https://dpgs-hq.tailnet.ts.net/ranks", timeout=10) as r:
            body = r.read().decode(errors="replace")
        return r.status == 200 and "starting up" not in body
    except Exception:
        return False

def dm(text):
    subprocess.run([PY, "-c", f"""
import asyncio, os, discord
from dotenv import load_dotenv; load_dotenv('.env')
c = discord.Client(intents=discord.Intents.none())
@c.event
async def on_ready():
    try: await (await c.fetch_user(000000000000000000)).send({text!r})
    finally: await c.close()
asyncio.run(c.start(os.environ['INSPECT_BOT_TOKEN']))"""], timeout=60)

def main():
    if DONE.exists():
        return print("already done")
    env = ENV.read_text()
    env = re.sub(r"(?m)^(HQ_PUBLIC|HQ_ANNIV)=.*\n?", "", env).rstrip("\n")
    ENV.write_text(env + "\nHQ_PUBLIC=on\nHQ_ANNIV=on\n")   # HQ_ANNIV: crew anniversary pings from launch (Shane 15 Dec)
    funnel = subprocess.run(TS + ["funnel", "--bg", "8090"], capture_output=True, text=True, timeout=60)
    subprocess.run(["systemctl", "--user", "restart", "inspect-bot"], check=True)
    DONE.write_text("switched")
    for _ in range(60):                     # up to 5 minutes for the bot to connect
        time.sleep(5)
        if site_ready():
            break
    else:
        return dm("⚠️ **DPGS HQ launch:** the app is switched on for everyone, but the site didn't come up within 5 minutes, "
                  "so the launch post was NOT posted. Check `systemctl --user status inspect-bot`.")
    time.sleep(10)
    post = subprocess.run([PY, "hq_launch.py", "post"], capture_output=True, text=True, timeout=120)
    ok = post.returncode == 0 and (HERE / "hq_launch.done").exists()
    dm(("🚀 **DPGS HQ is live.** The crew (Prospect, Certi, Elite) and staff can get in with `/hq`, and the launch post is up in #announcements."
        if ok else "⚠️ **DPGS HQ is live for everyone, but the launch post failed:** " + (post.stderr or post.stdout)[-300:])
       + ("" if funnel.returncode == 0 else "\n⚠️ Funnel: " + (funnel.stderr or funnel.stdout)[-200:]))

if __name__ == "__main__":
    main()
