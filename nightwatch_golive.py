"""One-off (Sat 12 Dec 2026 12:00 UK, user timer nightwatch-golive.timer; Shane asked 2026-12-10 for night watch to go
live after two nights of dry run): if the dry run looks healthy, set NIGHT_WATCH=on, restart the bot (that also
registers /report) and DM Shane. Otherwise change nothing and DM him why. Safe to run twice (skips if already on).
"""
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plates_launch as L  # noqa: E402

SINCE = "2026-12-10 04:30"   # dry run started


def dm(text):
    ch = L.api("POST", "/users/@me/channels", {"recipient_id": str(L.SHANE)})
    L.api("POST", f"/channels/{ch['id']}/messages", {"content": text})


def active() -> bool:
    return subprocess.run(["systemctl", "--user", "is-active", "--quiet", "inspect-bot"]).returncode == 0


def main():
    env_path = HERE / ".env"
    env = env_path.read_text()
    now = re.search(r"(?m)^NIGHT_WATCH=(.*)$", env)
    if not now or now.group(1).strip() != "shane":
        print("night watch go-live: skipped, NIGHT_WATCH is", now.group(1) if now else "unset")
        return
    bad = []
    if not active():
        bad.append("the bot (inspect-bot) isn't running")
    logtext = subprocess.run(["journalctl", "--user", "-u", "inspect-bot", "--since", SINCE, "--no-pager", "-o", "cat"],
                             capture_output=True, text=True).stdout
    errs = [l for l in logtext.splitlines() if re.search(r"night watch|nightwatch", l, re.I)
            and re.search(r"ERROR|WARNING|failed|Traceback", l)]
    if errs:
        bad.append(f"{len(errs)} night watch errors in the log, e.g. `{errs[-1][-150:]}`")
    if bad:
        dm("## 🌙 Night watch: NOT switched on\nIt's still in dry run (watching, changing nothing) because:\n"
           + "\n".join(f"- {b}" for b in bad) + "\n-# Ask Claude to look at it.")
        print("night watch go-live: not switched on:", bad)
        return
    env_path.write_text(re.sub(r"(?m)^NIGHT_WATCH=.*$", "NIGHT_WATCH=on", env))
    subprocess.run(["systemctl", "--user", "restart", "inspect-bot"])
    time.sleep(20)
    if not active():
        env_path.write_text(env)   # put the dry run back
        subprocess.run(["systemctl", "--user", "restart", "inspect-bot"])
        dm("## 🌙 Night watch: NOT switched on\nThe bot didn't come back after the switch, so I put the dry run back "
           "and restarted it.\n-# Ask Claude to look at it.")
        print("night watch go-live: bot didn't start, rolled back")
        return
    dm("## 🌙 Night watch is LIVE ✅\nTwo nights of dry run, no errors, so from now on:\n"
       "- While no staff are around (nobody in VC or chatting for 30 min) it **acts for real**: spam bots softbanned, "
       "floods and new-account links stopped, 3 reports = 1 h timeout, slowmode in a raid\n"
       "- `/report` is now there for every verified member\n"
       "- Everything comes to your DMs with Ban / Kick / Time out / Let off buttons, and a summary at 9am\n"
       "-# Members don't know about /report yet: ask Claude for a short announcement if you want one.")
    print("night watch go-live: switched on")


if __name__ == "__main__":
    main()
