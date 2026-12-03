"""One-off (Shane, 2026-12-02): post "Things You Might've Missed" as Shane via the DPGS Announce webhook, with @everyone (Shane).
Run by the user timer missed-announce.timer on 2026-12-05 15:00 UK. Writes missed_announce.done so it never posts twice,
and DMs Shane the link (or the error)."""
import json
import sys
import urllib.request
import uuid
from pathlib import Path

import plates_launch as L

HERE = Path(__file__).resolve().parent
DONE = HERE / "missed_announce.done"


def dm(text):
    ch = L.api("POST", "/users/@me/channels", {"recipient_id": L.SHANE})["id"]
    L.api("POST", f"/channels/{ch}/messages", {"content": text, "allowed_mentions": {"parse": []}})


def main():
    # 2026-12-03: also posts the Monday add-ons announcement: missed_announce.py MESSAGE.md PICTURE.png DONE-FILE "TITLE"
    global DONE
    md, pic, title = "missed-announce.md", "new-plates-announce.png", "Things You Might've Missed"
    if len(sys.argv) == 5:
        md, pic, DONE, title = sys.argv[1], sys.argv[2], HERE / sys.argv[3], sys.argv[4]
    if DONE.exists():
        print("already posted"); return
    plates = len(json.loads((HERE / "plates.json").read_text())["plates"])
    text = (HERE / md).read_text().strip().replace("{PLATES}", str(plates))
    m = L.api("GET", f"/guilds/{L.G}/members/{L.SHANE}"); u = m["user"]
    name = (m.get("nick") or u.get("global_name") or u["username"])[:80]
    av = (f"https://cdn.discordapp.com/guilds/{L.G}/users/{L.SHANE}/avatars/{m['avatar']}.png?size=256" if m.get("avatar")
          else f"https://cdn.discordapp.com/avatars/{L.SHANE}/{u['avatar']}.png?size=256")
    hook = next(w for w in L.api("GET", f"/channels/{L.ANN}/webhooks") if w["id"] == L.HOOK_ID)
    payload = {"content": text, "username": name, "avatar_url": av, "allowed_mentions": {"parse": ["everyone"]}}
    img = HERE / "assets" / pic   # the plates launching at the same moment (plates.NEW_AT / ADD_AT)
    b = uuid.uuid4().hex
    payload["attachments"] = [{"id": 0, "filename": "new-plates.png"}]
    body = (f'--{b}\r\nContent-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json\r\n\r\n'.encode()
            + json.dumps(payload).encode() + b"\r\n"
            + f'--{b}\r\nContent-Disposition: form-data; name="files[0]"; filename="new-plates.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
            + img.read_bytes() + f"\r\n--{b}--\r\n".encode())
    req = urllib.request.Request(f"https://discord.com/api/v10/webhooks/{L.HOOK_ID}/{hook['token']}?wait=true", method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": "DiscordBot (dpgs, 1)"},
                                 data=body)
    msg = json.load(urllib.request.urlopen(req))
    DONE.write_text(msg["id"])
    dm(f"📢 Posted **{title}**: https://discord.com/channels/{L.G}/{L.ANN}/{msg['id']}")
    print("posted", msg["id"])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        try:
            dm(f"⚠️ The scheduled announcement failed: `{e}`. Nothing was posted.")
        finally:
            sys.exit(1)
