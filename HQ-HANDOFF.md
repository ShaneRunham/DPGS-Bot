# DPGS HQ: handoff (written 2026-12-11, end of the build chat)

Read this before touching the DPGS HQ app. Short version of status first, then how everything works, then the traps
we fell into so you don't repeat them. The README has the feature-by-feature log; this file is the "how to work on it".

## Status and schedule (all automatic, nothing needs a chat)

| When | What | How |
|---|---|---|
| Fri 11 Dec 12:00 | Staff test: only Shane, Kingpin, Wheelie racer can sign in; Funnel on; invite DMed to the two testers; DM to Shane | `hq-stafftest.timer` → `hq_stafftest.py` (writes `HQ_PUBLIC=staff`, invite text in `hq_stafftest.note`) |
| Sat 12 Dec 12:00 | Night watch goes live (separate thing, keep it a separate day from app changes) | `nightwatch-golive.timer` |
| **Wed 16 Dec 19:00** (moved from Sun 13 Dec 18:00, Shane 11 Dec: build #announcements section + Flavibot Music button on Tue 15 after usage reset 17:59, then launch) | Launch: every verified member, @everyone launch card in #announcements (Shane approved v3: Open DPGS HQ link + Log in with Discord), DM to Shane | `hq-golive.timer` → `hq_golive.py` → `hq_launch.py post` |
| Sun 19:00 | First weekly leaderboard notification lands | levels weekly reset |

- **Launch moved to Wed 30 Dec 19:00** (timer disabled until then; re-arm it for that date) for the React rebuild: see `HQ-REBUILD-PLAN.md`. Re-arm: set OnCalendar in `~/.config/systemd/user/hq-golive.timer`, `daemon-reload`, `systemctl --user enable --now hq-golive.timer`.
- After they've run: delete `hq-stafftest.*` and `hq-golive.*` in `~/.config/systemd/user/` (+ `daemon-reload`).
- Usage was tight when this was written: fixes only, no polishing.

## Access (hqweb.access / allowed)

- `.env HQ_PUBLIC`: unset/off = Shane only; `staff` = Shane + `hqweb.TESTERS` (Kingpin 000000000000000000, Wheelie racer 000000000000000000); `on` = **crew only** (Prospect/Certi/Elite) + staff (Shane 11 Dec: "crew only for app"); anyone else gets "DPGS HQ is for the crew. Pass your tryout to get in" from /hq.
- `hqweb.NO_STAFF` = T K (000000000000000000), HARLZ (000000000000000000), bobbyyy (000000000000000000): use the app like any member from launch, but `app_staff()` is False for them (no Staff tab, staff controls, Mod log or staff actions). Shane 11 Dec (on 10 Dec they were blocked entirely). They're not testers, so no access during the staff test. **Still never post about the app where the Co-Owner role can read before launch** (every staff channel): DM people instead.
- **Log in with Discord** (OAuth2, identify only, 11 Dec): login page button → /auth/discord → Discord's Authorise screen → /auth → session. Secret: `.env HQ_DISCORD_SECRET` (bot application 000000000000000000, redirect https://dpgs-hq.tailnet.ts.net/auth set in the Developer Portal). Tested on Shane's phone. iPhone home-screen apps keep logins separate from Safari, so the code below stays.
- `/hq` gives a one-time link + 6-char code. Code login locks per device (X-Forwarded-For from Tailscale) after 10 wrong in 10 min.

## How it's built

- One file: `hqweb.py` (aiohttp on 127.0.0.1:8090 inside the bot). CSS and JS are Python strings (`CSS`, `JS`) served as `/static/app.css|app.js?v=<hash>`; `VERSION` changes whenever they change.
- Address: https://dpgs-hq.tailnet.ts.net, Tailscale node `dpgs-hq` in Docker (`hq/tailscale/compose.yaml`, key expiry disabled). Funnel = public internet (pages still need login). `docker exec dpgs-hq-tailscale tailscale --socket=/tmp/ts.sock funnel --bg 8090` / `funnel --https=443 off` then `serve --bg 8090`.
- Pages: Home (BLS count, voice, next rideout, clips row, top 3), Clips (filters), Ranks, Crew (search), Me (card, plate, progress, notifications, install), /plate (plate maker), /u/<id> profiles (+ staff controls), Staff (crew count, tryouts, night watch inbox, quiet members), /staff/log (Mod log), /offline.
- Notifications: `hqpush.py` (pywebpush, VAPID key in `hq_push.json`, sign with a `Vapid` object, not the PEM string). Topics rides/crew/ranks; Me › Notifications › Send me a test.
- Background: `body::before` aurora (option D, Shane 11 Dec): a 60vmax layer scaled 2.6x, transform + opacity only (GPU, no repaint), cards see-through (`--s1 .62`, `--s2 .7`), `body::after` fades it into the status bar, paused when hidden, still for reduce-motion. Wide layout: sidebar `rgba(16,16,20,.72)`.
- Speed: `HQ.cached(key, ttl, fn)` = stale-while-revalidate (clips 3 min, mod log 60 s), warmed on the first request. Live pages (Home, Staff) poll every 30 s and only redraw when the HTML changed. An app left open reloads itself on return if `app.css?v=` changed (after 60 s away).
- Plates: `plates.draw(member, r, preview=True)` → small WebP for the maker; `platekit/fastrank.py` = numpy Max/Min filter (pixel-identical, 46 designs compared), ~2.5x faster previews.
- Tests: `~/.local/share/homelab-bot-venv/bin/python -m unittest discover -s tests` (all pass). `tests/test_hqweb.py` covers access, login, push, plate maker, cache, CSS bracket balance.

## Errors from members' phones (since 11 Dec)

- Any code error on a member's phone/PC is reported to the server: `journalctl --user -u inspect-bot --since today | grep "hq client error"` shows device (iPhone/Android/PC), member, page, error and line. Max 5 per page load, 20 per member per 10 min. Push refusals are logged too (`push: <host> refused (<code>)`).

## Launch-path findings (11 Dec tests)

- From a Discord link: Discord shows **Leaving Discord › Visit site**, then opens HQ in its in-app browser (Android: a Custom Tab of the default browser). `/hq` link logs in there; notifications work (two prompts: site + browser app); **no install** (card hidden). Phones with the HQ app installed open the app instead.
- Launch rush: rider cards are pre-drawn after every restart (38 in ~22 s); cold they took ~15 s each.
- Small screens checked at 320/360/375 px. iPhone (Bryddz) checked: app, video, long-press, notifications (after the VAPID + Urgency fixes).
- Testers now: Kingpin, Wheelie racer, Rookie (iPhone), shanerunhamalt (Shane's alt, member view; not crew, so refused from launch).

## Checking on the real devices (Shane wants it ON DEVICE)

- adb: `~/.claude/skills/adb-devices/scripts/adb-connect.py phone|tablet` (ports change; if "no adb port found", ask Shane to turn on Wireless debugging / send the pairing code: `adb pair <ip>:<port> <code>`). Phone 100.64.0.1, tablet 100.64.0.1 / 192.168.0.114.
- Phone uses the **installed app** (WebAPK `org.chromium.webapk.a2b8b634cfc2bb4b5_v2`): open with `adb shell monkey -p <pkg> -c android.intent.category.LAUNCHER 1`; its page is the `dpgs-hq` CDP target. Tablet uses Brave (`com.brave.browser`, DPGS tab).
- CDP: `adb forward tcp:9433 localabstract:chrome_devtools_remote` (phone) / `tcp:9422` (tablet). Scripts in `tools/hq-checks/`: `nav.py PORT URL`, `ev.py PORT JS`, `device_pages.py` (every page screen by screen), `device_interactions.py`, `device_perf.py` (fps/jank, on vs off), `headless_*.py` (PC: throwaway headless Brave, 4x CPU throttle, idle main-thread work).
- **Only screenshot when the app is on screen** (scripts check `dumpsys window` focus). Shane uses his phone: don't drive it while he's mid-call/app unless he said go; a background tab never runs requestAnimationFrame (scripts hang).
- `/json/activate` on Chrome doesn't bring the tab forward if another tab is showing: open the WebAPK instead.

## Traps we hit (don't repeat)

1. **Backslashes in the JS string:** `JS` is a normal Python string, so `\'` becomes `'` and `\p`/`\.` warn. Use `"..."` in JS for apostrophes and `\\` for regex escapes. Check every JS change: `python -W error -c "import hqweb"` then `node --check` on `hqweb.JS` written to a file.
2. **A stray `}` in CSS** broke every rule after it (phone top bar stacked). The bracket test catches it now.
3. **Preview flags:** a script that checks `argv[1] == "preview"` ran LIVE on `--preview` (teaser posted 7 min early). Read argument parsing before running anything that posts; new scripts refuse unknown args.
4. **Stale page on the phone:** an open app kept old CSS for hours; now it reloads on return, but when checking a change on device, reload first.
5. **Shimmer that never stopped** (Me page, 60 repaints/s): images already cached finish before JS runs; `stopShimmer()` handles it. Measure idle main-thread work (`headless_idle_work.py`) after any animation change.
6. **`pkill -f <pattern>` inside the same bash command** matches the shell itself and kills it (exit 144). Kill the browser by process group in Python instead (`os.killpg`), as the scripts do.
7. **Renaming a member:** set only the plain name ("OTF WES"); the bot stores it in `names.json` and adds " (@roblox)". A full "X (@roblox)" gets reverted.
8. **bikelifesociety.com:** its robots.txt blocks AI collection. Never scrape or collect data from it (Shane OK'd looking at the public homepage once for design reference, 15 Dec: HQ /v2/ borrows its style: photo hero, mono pill labels, glow button); the BLS bike list (`bike-list/bls_bikes.json`, 134) came from Shane's own screenshots. "My bikes" was built and dropped (anyone could add bikes they don't own).
9. Restart the bot at most about once a minute (rapid restarts stall the member chunk ~2 min). Wait for `/ranks` to answer 200/302 before testing.

10. **iPhone notifications need a real VAPID contact:** Apple refused every push with 403 `BadJwtToken` while `hqpush.CONTACT` was `mailto:…@invalid.example` (Google accepted it). Now the site URL; push refusals are logged with the reason. Tested 11 Dec on Bryddz's iPhone (201) and Shane's Android (201).

- **Plates are earned** (Shane 11 Dec): only crew (Prospect/Certi/Elite) or staff can make a plate (`Plates.earned`), in /plate, the wall's Make my plate button and the app; existing plates kept. New-rider checklist step 1 is "Pass your tryout".

## Shane's preferences for this project

- Previews in his DMs via the bot before anything goes live (posts, DMs, images); nothing public without "go".
- Fix the real problem, check it on the phone/tablet/PC, report in plain words; restrained, polished look (DPGS pink #ff2d6f on near-black).
- Ideas he turned down: My bikes, rideouts "I'm going" walk-through not built yet (options A/B + reminders/attendance offered), BLS stats need 3VOL (he thinks it won't happen; don't push).
