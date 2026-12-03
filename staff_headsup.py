"""One-off (Shane, 2026-12-03): post the plates heads-up in #staff-talk as the bot on 2026-12-04 15:00 UK, a day before the
new plates and the announcement go live. Run by staff-headsup.timer; writes staff_headsup.done so it never posts twice and
DMs Shane the link (or the error). No pings."""
import sys
from pathlib import Path

import plates_launch as L

HERE = Path(__file__).resolve().parent
DONE = HERE / "staff_headsup.done"
STAFF_TALK = "000000000000000000"


def dm(text):
    ch = L.api("POST", "/users/@me/channels", {"recipient_id": L.SHANE})["id"]
    L.api("POST", f"/channels/{ch}/messages", {"content": text, "allowed_mentions": {"parse": []}})


def main():
    if DONE.exists():
        print("already posted"); return
    text = (HERE / "staff-plates-heads-up.md").read_text().strip()
    msg = L.api("POST", f"/channels/{STAFF_TALK}/messages", {"content": text, "allowed_mentions": {"parse": []}})
    DONE.write_text(msg["id"])
    dm(f"🪪 Posted the plates heads-up in staff-talk: https://discord.com/channels/{L.G}/{STAFF_TALK}/{msg['id']}")
    print("posted", msg["id"])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        try:
            dm(f"⚠️ The staff heads-up failed: `{e}`. Nothing was posted.")
        finally:
            sys.exit(1)
