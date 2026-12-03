"""One-off (Shane, 2026-12-03): post the plates heads-up in #staff-talk as the bot on 2026-12-03 15:00 UK (moved from 12-04 by Shane), two days before the
new plates and the announcement go live. Run by staff-headsup.timer; writes staff_headsup.done so it never posts twice and
DMs Shane the link (or the error). No pings."""
import json
import sys
import uuid
from pathlib import Path

import plates_launch as L

HERE = Path(__file__).resolve().parent
DONE = HERE / "staff_headsup.done"
STAFF_TALK = "000000000000000000"


def dm(text):
    ch = L.api("POST", "/users/@me/channels", {"recipient_id": L.SHANE})["id"]
    L.api("POST", f"/channels/{ch}/messages", {"content": text, "allowed_mentions": {"parse": []}})


def main():
    # 2026-12-03: also used for the add-ons heads-up: staff_headsup.py MESSAGE.md PICTURE.png DONE-FILE
    global DONE
    md, pic = "staff-plates-heads-up.md", "new-plates-staff.png"
    if len(sys.argv) == 4:
        md, pic, DONE = sys.argv[1], sys.argv[2], HERE / sys.argv[3]
    if DONE.exists():
        print("already posted"); return
    text = (HERE / md).read_text().strip()
    img = HERE / "assets" / pic
    b = uuid.uuid4().hex
    pj = {"content": text, "allowed_mentions": {"parse": []}, "attachments": [{"id": 0, "filename": "new-plates.png"}]}
    data = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n'.encode()
            + json.dumps(pj).encode() + b"\r\n"
            + f'--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="new-plates.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + img.read_bytes() + f"\r\n--{b}--\r\n".encode())
    msg = L.api("POST", f"/channels/{STAFF_TALK}/messages", ctype=f"multipart/form-data; boundary={b}", data=data)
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
