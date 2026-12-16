"""DPGS HQ website (2026-12-10, Shane: "build it but we'll keep it private for now"). Design: site-mockups/build.py v4.

Runs inside the bot (aiohttp on 127.0.0.1:HQ_PORT), so pages show live data and staff actions reuse the bot's code.
Private for now: Tailscale serves it only to Shane's own devices (`tailscale serve --https=8443`), and /hq (the login
command) is staff-only. Login: /hq in Discord replies privately with a one-time link (10 min) that sets a 30-day
session cookie. No Discord OAuth secret needed. Members must still be in DPGS and Verified (or staff) on every visit.

Pages: / (home), /me, /ranks, /crew, /u/<id> (profile; staff controls for staff), /staff (staff only).
Staff actions (POST /api/..., same-site cookie + X-HQ header): crew rank, in-game crew count, time-in-crew date,
Temp Staff, Nudge (a friendly DM to a quiet member, once a week each). Every action is logged in #staff-log › Mod log.
Installable app (2026-12-10, Shane: "part of me wants it installable", some members use PC): manifest + service worker,
Install card on Home and Me (Android/PC install prompt, iPhone "Add to Home Screen" hint), PC layout with a sidebar.
Installed apps on iPhone/PC don't share the browser's cookies, so /hq also gives a 6-character code (POST /login).
HQ_WEB in .env: off (default) / on. HQ_URL: the address links point to. Secret: hq_secret (gitignored, made on first run).
"""
from __future__ import annotations

import asyncio
import base64
import datetime as dt
import hashlib
import hmac
import html
import json
import logging
import os
import re
import secrets
from urllib.parse import quote
import time
from pathlib import Path

import aiohttp
import discord
from aiohttp import web

import crew
import hqpush
import levels
import plates
import stafflog

log = logging.getLogger("inspect-bot.hqweb")
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "hq"
SECRET_FILE = HERE / "hq_secret"
SESSION_DAYS, LINK_MIN, NUDGE_DAYS = 30, 10, 7
esc = html.escape


SHANE = 000000000000000000


def access() -> str:
    """Who can sign in, from HQ_PUBLIC in .env: off = only Shane (Shane 2026-12-10: "I only want me to be able to use it
    until it's live"), staff = the pre-launch test (Shane + TESTERS, Fri 11 Dec), on = every verified member."""
    v = os.getenv("HQ_PUBLIC", "off").strip().lower()
    return v if v in ("staff", "on") else "off"


def private() -> bool:
    return access() != "on"


# Use the app like any member, but never as staff: no Staff tab, staff controls, Mod log or staff actions
# (Shane 2026-12-11: the other two Co-Owners and bobbyyy; was "never let in" on 10 Dec).
NO_STAFF = {000000000000000000,   # tee1one (T K)
            000000000000000000,   # maverick0151_ (HARLZ)
            000000000000000000}   # rgb3nn3tt95 (bobbyyy)


def app_staff(m) -> bool:
    return crew.is_staff(m) and m.id not in NO_STAFF


# The staff test before launch (HQ_PUBLIC=staff): just Shane and these two (Shane 2026-12-10: "just us 3").
TESTERS = {000000000000000000,   # Kingpin (Founder)
           000000000000000000,   # Wheelie racer (Owner)
           000000000000000000,   # Rookie (Elite, not staff): iPhone tester, Shane 2026-12-11
           000000000000000000,   # shanerunhamalt: Shane's alt, tests the normal-member view (Shane 2026-12-11)
           000000000000000000}    # jorgeskies (n0tjxrge787, Elite, not staff, iPhone): v2 tester, Shane 2026-12-15


def allowed(m) -> bool:
    """May this member use the site right now (they're already known to be in DPGS and verified or staff)?"""
    a = access()
    if a == "on":   # crew only (Shane 2026-12-11): passed a tryout, or staff
        return m.id == SHANE or crew.is_staff(m) or crew.rank_of(m) is not None
    return m.id == SHANE or (a == "staff" and m.id in TESTERS)


def enabled() -> bool:
    return os.getenv("HQ_WEB", "off").strip().lower() == "on"


def port() -> int:
    return int(os.getenv("HQ_PORT", "8090"))


def base_url() -> str:
    return os.getenv("HQ_URL", f"http://127.0.0.1:{port()}").rstrip("/")


def secret() -> bytes:
    if not SECRET_FILE.exists():
        SECRET_FILE.write_text(secrets.token_hex(32))
        SECRET_FILE.chmod(0o600)
    return bytes.fromhex(SECRET_FILE.read_text().strip())


def sign(payload: str) -> str:
    mac = hmac.new(secret(), payload.encode(), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(payload.encode()).decode().rstrip("=") + "." + base64.urlsafe_b64encode(mac).decode().rstrip("=")


def unsign(token: str) -> str | None:
    try:
        body, mac = token.split(".")
        payload = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)).decode()
    except (ValueError, UnicodeDecodeError):
        return None
    good = base64.urlsafe_b64encode(hmac.new(secret(), payload.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return payload if hmac.compare_digest(good, mac) else None


# --- look (from the approved v4 mock-ups) ------------------------------------------------------------------------
ICONS = {
    'trash': '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    'out': '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>',
 "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
 "trophy": '<path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6"/><path d="M18 9h1.5a2.5 2.5 0 0 0 0-5H18"/><path d="M4 22h16"/><path d="M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22"/><path d="M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22"/><path d="M18 2H6v7a6 6 0 0 0 12 0V2Z"/>',
 "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
 "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/>',
 "mic": '<path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><path d="M12 19v3"/>',
 "play": '<path d="M7 4.5v15l12-7.5z" fill="currentColor"/>',
 "chev": '<path d="m9 18 6-6-6-6"/>', "back": '<path d="m15 18-6-6 6-6"/>',
 "share": '<path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/><path d="m16 6-4-4-4 4"/><path d="M12 2v13"/>',
 "cal": '<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>',
 "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
 "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
 "pen": '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/>',
 "send": '<path d="M14.536 21.686a.5.5 0 0 0 .937-.024l6.5-19a.496.496 0 0 0-.635-.635l-19 6.5a.5.5 0 0 0-.024.937l7.93 3.18a2 2 0 0 1 1.112 1.11z"/><path d="m21.854 2.147-10.94 10.939"/>',
 "key": '<path d="m15.5 7.5 2.3 2.3a1 1 0 0 0 1.4 0l2.1-2.1a1 1 0 0 0 0-1.4L19 4"/><path d="m21 2-9.6 9.6"/><circle cx="7.5" cy="15.5" r="5.5"/>',
 "film": '<rect width="18" height="18" x="3" y="3" rx="2"/><path d="M7 3v18"/><path d="M3 7.5h4"/><path d="M3 12h18"/><path d="M3 16.5h4"/><path d="M17 3v18"/><path d="M17 7.5h4"/><path d="M17 16.5h4"/>',
 "bell": '<path d="M10.268 21a2 2 0 0 0 3.464 0"/><path d="M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"/>',
 "search": '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
 "minus": '<path d="M5 12h14"/>', "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
}


def seg_pill(n: int, i: int) -> str:
    """The sliding highlight behind a .seg's selected option (polish preview; hidden otherwise)."""
    return f'<span class="segpill" style="--n:{n};--i:{i}" aria-hidden="true"></span>'


def tlocal(when, kind: str = "daytime") -> str:
    """A time of day shown in the viewer's own time zone (JS localTimes); the UK version is the fallback text.
    kind: time (7:00pm), day (Fri 13 Dec), daytime (Fri 13 Dec · 7:00pm). when: aware datetime or unix seconds."""
    if not isinstance(when, dt.datetime):
        when = dt.datetime.fromtimestamp(when, levels.UK)
    when = when.astimezone(levels.UK)
    fmt = {"time": "%-I:%M%p", "day": "%a %-d %b", "daytime": "%a %-d %b · %-I:%M%p"}[kind]
    return f'<time data-t="{int(when.timestamp())}" data-f="{kind}">{when.strftime(fmt).replace("AM", "am").replace("PM", "pm")}</time>'


def ic(name: str, size: int = 20) -> str:
    return (f'<svg class="i" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


CSS = """
@font-face { font-family: Inter; src: url(/static/Inter-latin.woff2) format("woff2"); font-weight: 100 900; font-display: swap; }
:root { --bg:#0a0a0d; --s1:rgba(19,19,23,.62); --s2:rgba(27,27,33,.7); --s3:#24242c; --line:rgba(255,255,255,.07);
  --t1:#f4f4f6; --t2:#a1a1aa; --t3:#71717a; --acc:#ff2d6f; --acc-s:rgba(255,45,111,.13); --ok:#34d399; }
* { box-sizing:border-box; margin:0; padding:0; -webkit-tap-highlight-color:transparent; }
a { color:inherit; text-decoration:none; }
body { background:var(--bg); color:var(--t1); font:500 15px/1.45 Inter, system-ui, sans-serif; max-width:520px; margin:0 auto;
  min-height:100vh; min-height:100dvh; padding-bottom:96px; font-feature-settings:"cv11","ss01","tnum"; -webkit-font-smoothing:antialiased; }
.i { flex:none; display:block; }
/* moving background (2026-12-10, Shane picked option D 11 Dec: aurora + see-through cards): a DPGS pink/purple aurora drifting behind everything.
   Drawn small (60vmax square) and scaled up 2.6x: it's soft anyway, and the GPU layer is ~1/3 the memory of a full-size one.
   Only transform animates, so it never repaints. Still for "reduce motion"; paused while the page is hidden. */
body::before { content:""; position:fixed; left:50%; top:50%; width:60vmax; height:60vmax; margin:-30vmax 0 0 -30vmax; z-index:-1;
  pointer-events:none; will-change:transform, opacity; transform:scale(2.6);
  background:radial-gradient(40% 18% at 30% 25%, rgba(255,45,111,.42), transparent 70%),
             radial-gradient(36% 16% at 70% 55%, rgba(160,60,255,.36), transparent 70%),
             radial-gradient(30% 20% at 40% 80%, rgba(200,20,60,.32), transparent 70%),
             radial-gradient(26% 14% at 80% 20%, rgba(255,90,160,.26), transparent 70%);
  animation:hqaurora 9s ease-in-out infinite alternate, hqpulse 4s ease-in-out infinite alternate; }
@keyframes hqaurora { 0% { transform:scale(2.6) translate3d(-12%,-8%,0) rotate(-25deg); }
  50% { transform:scale(3) translate3d(12%,9%,0) rotate(20deg); } 100% { transform:scale(2.7) translate3d(-6%,14%,0) rotate(-12deg); } }
@keyframes hqpulse { from { opacity:.75; } to { opacity:1; } }
html.hidden body::before { animation-play-state:paused; }
/* fade the glow out at the very top, so it melts into the phone's status bar instead of stopping at a hard line */
body::after { content:""; position:fixed; left:0; right:0; top:0; height:140px; z-index:-1; pointer-events:none;
  background:linear-gradient(var(--bg), rgba(10,10,13,0)); }
@media (prefers-reduced-motion: reduce) { body::before { animation:none; } }
/* wide layout (tablet landscape, PC): the sidebar lets the aurora through too */
@media (min-width: 768px) { body.app nav { background:rgba(16,16,20,.72); } }
.top { display:flex; align-items:center; gap:10px; padding:14px 20px 6px; }
.top .logo { width:26px; height:26px; border-radius:50%; }
.top .brand { font-weight:800; font-size:15px; letter-spacing:.02em; }
.top .brand b { color:var(--acc); }
.top .me { margin-left:auto; width:32px; height:32px; border-radius:50%; }
.title { padding:10px 20px 4px; font-size:30px; font-weight:750; letter-spacing:-.025em; }
.subtitle { padding:0 20px 8px; color:var(--t2); font-size:14px; display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
.upd { padding:0 20px; color:var(--t3); font-size:12.5px; display:flex; align-items:center; gap:6px; margin-top:-2px; }
main { padding:8px 16px; display:flex; flex-direction:column; gap:24px; }
section { display:flex; flex-direction:column; gap:10px; }
.sh { display:flex; align-items:baseline; justify-content:space-between; padding:0 4px; }
.sh h3 { font-size:13px; font-weight:650; letter-spacing:.06em; text-transform:uppercase; color:var(--t3); display:flex; align-items:center; gap:8px; }
.sh a { color:var(--acc); font-size:14px; font-weight:600; display:flex; align-items:center; gap:2px; padding:10px 0; margin:-10px 0; }
.card { background:var(--s1); border:1px solid var(--line); border-radius:16px; }
.pad { padding:16px; }
.row { display:flex; align-items:center; gap:12px; }
.list > .row { padding:11px 16px; position:relative; }
.list > .row + .row::before { content:""; position:absolute; top:0; left:64px; right:16px; height:1px; background:var(--line); }
.av { border-radius:50%; object-fit:cover; background:var(--s3); flex:none; }
.nm { font-weight:600; font-size:15px; line-height:1.25; }
.t2 { color:var(--t2); } .t3 { color:var(--t3); } .sm { font-size:13px; }
.meta { color:var(--t2); font-size:13px; display:flex; align-items:center; gap:6px; margin-top:2px; flex-wrap:wrap; }
.r { margin-left:auto; text-align:right; }
.chip { --c:#71717a; display:inline-flex; align-items:center; gap:5px; font-size:12px; font-weight:600; padding:2px 8px 2px 7px;
  border-radius:99px; color:var(--c); background:color-mix(in srgb, var(--c) 14%, transparent); white-space:nowrap; }
.chip i { width:6px; height:6px; border-radius:50%; background:var(--c); }
.stat { font-size:34px; font-weight:750; letter-spacing:-.03em; line-height:1.05; }
.lbl { font-size:13px; color:var(--t2); font-weight:500; }
.btn { display:inline-flex; align-items:center; justify-content:center; gap:7px; height:44px; padding:0 18px; border-radius:12px;
  font-weight:650; font-size:15px; background:var(--acc); color:#fff; border:0; font-family:inherit; cursor:pointer; }
.btn.sec { background:var(--s3); color:var(--t1); }
.btn.sec .i { color:var(--acc); }
.btn.sm { height:36px; padding:0 14px; font-size:14px; border-radius:10px; }
.ibtn { height:32px; padding:0 12px; border-radius:9px; background:var(--s3); color:var(--t1); font-size:13px; font-weight:600;
  display:inline-flex; align-items:center; gap:6px; border:0; font-family:inherit; cursor:pointer; }
.live { display:inline-flex; align-items:center; gap:6px; color:var(--ok); font-size:13px; font-weight:600; }
.live i { width:7px; height:7px; border-radius:50%; background:var(--ok); box-shadow:0 0 0 3px rgba(52,211,153,.18); }
.bar { height:6px; border-radius:99px; background:var(--s3); overflow:hidden; }
.bar i { display:block; height:100%; border-radius:99px; background:var(--acc); }
.pos { width:24px; height:24px; line-height:24px; text-align:center; font-weight:700; color:var(--t3); font-size:14px; flex:none; border-radius:50%; }
.pos.p1 { color:#f5c542; background:rgba(245,197,66,.16); } .pos.p2 { color:#c9cbd3; background:rgba(201,203,211,.14); }
.pos.p3 { color:#d0905a; background:rgba(208,144,90,.16); }
.you { background:var(--acc-s); }
.xp { font-weight:650; font-size:15px; white-space:nowrap; }
.xp span { color:var(--t3); font-weight:500; font-size:13px; margin-left:3px; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
.seg { display:flex; background:var(--s1); border:1px solid var(--line); border-radius:12px; padding:3px; }
.seg a { flex:1; text-align:center; height:34px; line-height:34px; border-radius:9px; font-weight:600; color:var(--t2); font-size:14px; }
.seg a.on { background:var(--s3); color:var(--t1); }
.plate { height:32px; border-radius:3px; flex:none; display:block; }
.empty { display:flex; gap:14px; align-items:flex-start; padding:16px; }
.iconbox { width:40px; height:40px; border-radius:12px; background:var(--s3); color:var(--t2); display:grid; place-items:center; flex:none; font-size:20px; }
.vch { display:flex; align-items:center; gap:8px; padding:14px 16px 4px; color:var(--t2); font-size:13px; font-weight:600; }
.vch .r { color:var(--t3); font-weight:500; }
.vch + .vch, .row + .vch { border-top:1px solid var(--line); margin-top:4px; padding-top:12px; }
.opt { display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; }
.opt button { white-space:nowrap; }
.ctl { flex-wrap:wrap; row-gap:10px; }
.search { display:flex; align-items:center; gap:10px; background:var(--s1); border:1px solid var(--line); border-radius:12px; padding:0 14px; height:44px; color:var(--t3); }
.search input { flex:1; min-width:0; background:none; border:0; outline:0; color:var(--t1); font:500 15px Inter, sans-serif; height:100%; }
.search input::placeholder { color:var(--t3); }
.search input:focus-visible { outline:0; }
.search input::-webkit-search-cancel-button { -webkit-appearance:none; width:18px; height:18px; cursor:pointer;
  background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23a1a1aa' stroke-width='2.5' stroke-linecap='round'%3E%3Cpath d='M18 6 6 18M6 6l12 12'/%3E%3C/svg%3E") center/16px no-repeat; }
.search:focus-within { border-color:color-mix(in srgb, var(--acc) 60%, transparent); }
.hide { display:none !important; }
.clips { display:grid; grid-template-columns:repeat(2, 1fr); gap:10px; }
.tile { display:flex; flex-direction:column; gap:8px; min-width:0; }
.tile .media { position:relative; aspect-ratio:4/5; border-radius:14px; overflow:hidden; background:var(--s2); border:1px solid var(--line); display:block; }
.tile .media img, .tile .media video { width:100%; height:100%; object-fit:cover; display:block; }
.tile .badge { position:absolute; left:8px; bottom:8px; display:inline-flex; align-items:center; gap:5px; padding:4px 8px; border-radius:99px;
  background:rgba(0,0,0,.6); color:#fff; font-size:12px; font-weight:600; backdrop-filter:blur(6px); }
.tile .site { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; text-align:center; padding:12px;
  background:radial-gradient(120% 90% at 50% 30%, rgba(255,45,111,.28), transparent 70%), linear-gradient(160deg, #24101b, #0f0d14); color:var(--t1); font-size:15px; }
.tile .playc { width:52px; height:52px; border-radius:50%; background:rgba(255,255,255,.12); display:grid; place-items:center; color:#fff; padding-left:3px; }
.tile .by { display:flex; align-items:center; gap:7px; font-size:13px; color:var(--t2); min-width:0; padding:0 2px; }
.tile .by .nm { font-size:13px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; color:var(--t1); }
.tile .cap { font-size:13px; color:var(--t2); padding:0 2px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin-top:-4px; }
.lightbox video { max-width:100%; max-height:100%; border-radius:12px; }
.pm-top { display:flex; flex-direction:column; gap:12px; }
.pm-prev { position:relative; padding:18px; display:grid; place-items:center; min-height:150px; }
.pm-prev img { width:100%; max-width:460px; display:block; transition:opacity .2s; }
.pm-prev.busy img { opacity:.45; }
.pm-prev .spin { position:absolute; width:28px; height:28px; border-radius:50%; border:3px solid var(--s3); border-top-color:var(--acc); animation:spin .8s linear infinite; display:none; }
.pm-prev.busy .spin { display:block; }
@keyframes spin { to { transform:rotate(360deg); } }
.field { display:flex; flex-direction:column; gap:8px; }
.field > input[type=text] { height:48px; border-radius:12px; background:var(--s1); border:1px solid var(--line); color:var(--t1); padding:0 14px;
  font:700 18px Inter, sans-serif; letter-spacing:.06em; text-transform:uppercase; }
.field > input[type=text]:focus { outline:0; border-color:color-mix(in srgb, var(--acc) 60%, transparent); }
.chips { display:flex; flex-wrap:wrap; gap:8px; }
.chips label { position:relative; cursor:pointer; }
.chips input { position:absolute; opacity:0; pointer-events:none; }
.chips span { display:inline-flex; align-items:center; min-height:36px; padding:0 13px; border-radius:10px; background:var(--s2); border:1px solid var(--line);
  color:var(--t2); font-size:14px; font-weight:600; }
.chips input:checked + span { color:var(--t1); border-color:var(--acc); background:var(--acc-s); }
.chips input:focus-visible + span { outline:2px solid var(--acc); outline-offset:2px; }
.grp { font-size:12px; font-weight:650; color:var(--t3); text-transform:uppercase; letter-spacing:.05em; margin:6px 2px 0; }
.pm-save { position:sticky; bottom:calc(84px + env(safe-area-inset-bottom)); z-index:5; box-shadow:0 10px 30px rgba(0,0,0,.5); width:100%; }
.note { color:var(--t3); font-size:13px; padding:0 2px; }
.err { color:#ff8a8a; font-size:13px; font-weight:600; padding:0 2px; }
.sw { display:flex; align-items:center; gap:12px; padding:12px 0; cursor:pointer; }
.sw + .sw { border-top:1px solid var(--line); }
.sw input { appearance:none; -webkit-appearance:none; width:46px; height:28px; border-radius:99px; background:#2b2b34; position:relative; flex:none; margin-left:auto; cursor:pointer;
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.07); transition:background .22s ease, box-shadow .22s ease; }
.sw input::after { content:""; position:absolute; top:3px; left:3px; width:22px; height:22px; border-radius:50%; background:#fff;
  box-shadow:0 1px 3px rgba(0,0,0,.4), 0 2px 6px rgba(0,0,0,.18); transition:transform .32s cubic-bezier(.3,1.35,.5,1); }
.sw input:checked { background:var(--acc); box-shadow:inset 0 0 0 1px rgba(255,255,255,.12); } .sw input:checked::after { transform:translateX(18px); }
@media (hover:hover) { .sw:hover input:not(:checked) { background:#32323c; } }
@media (prefers-reduced-motion: reduce) { .sw input, .sw input::after { transition:none; } }
.inbox .row { align-items:flex-start; }
.accs { overflow:hidden; }
details.acc + details.acc { border-top:1px solid var(--line); }
details.acc summary { list-style:none; display:flex; align-items:center; gap:10px; padding:15px 16px; cursor:pointer; min-height:52px; }
details.acc summary::-webkit-details-marker { display:none; }
details.acc summary .cur { margin-left:auto; color:var(--t2); font-size:14px; font-weight:500; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:58%; }
details.acc summary .i { color:var(--t3); transition:transform .15s; flex:none; }
details.acc[open] summary .i { transform:rotate(90deg); }
details.acc[open] summary .cur { color:var(--acc); }
.accb { padding:0 16px 16px; display:flex; flex-direction:column; gap:8px; }
.pm-save:disabled { background:var(--s3); color:var(--t3); box-shadow:none; cursor:default; }
.fchips { flex-wrap:nowrap; overflow-x:auto; scrollbar-width:none; margin:0 -16px; padding:0 16px; }
.fchips::-webkit-scrollbar { display:none; }
.fchips { gap:6px; }
.fchips span { white-space:nowrap; padding:0 11px; font-size:13.5px; }
.clips.swipe { display:flex; overflow-x:auto; scroll-snap-type:x mandatory; gap:10px; margin:0 -16px; padding:0 16px; scrollbar-width:none; scroll-padding-inline:16px; }
.clips.swipe::-webkit-scrollbar { display:none; }
.clips.swipe .tile { flex:0 0 42%; scroll-snap-align:start; }
.inbox .txt { font-size:14px; line-height:1.4; white-space:pre-line; word-break:break-word; }
.modlog .vch { padding-bottom:6px; }
.modlog .vch + .row::before { display:none; }
.inbox .acts { display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }
@media (max-width: 420px) {
  .opt { grid-template-columns:1fr 1fr; }
  .ctl > .r { margin-left:0; width:100%; }
  .ctl input[type=date] { flex:1; }
}
.opt button { flex:1; min-width:0; height:38px; border-radius:10px; background:var(--s2); color:var(--t2); font:600 13.5px Inter, sans-serif;
  border:1px solid var(--line); cursor:pointer; }
.opt button.on { color:var(--c); border-color:var(--c); background:color-mix(in srgb, var(--c) 12%, transparent); }
.backbar { display:flex; align-items:center; gap:4px; padding:14px 16px 0; color:var(--acc); font-weight:600; font-size:15px; }
.feat { display:flex; align-items:center; gap:14px; text-align:left; padding:12px 0; }
.feat + .feat { border-top:1px solid var(--line); }
input[type=date], input[type=number] { background:var(--s2); color:var(--t1); border:1px solid var(--line); border-radius:9px; height:32px;
  padding:0 8px; font:500 13px Inter, sans-serif; color-scheme:dark; }
input[type=number] { width:64px; }
.toast { position:fixed; left:50%; transform:translateX(-50%); bottom:96px; background:var(--s3); color:var(--t1); padding:10px 16px;
  border-radius:12px; font-size:14px; font-weight:600; box-shadow:0 8px 30px rgba(0,0,0,.5); max-width:90%; }
nav { position:fixed; bottom:0; left:50%; transform:translateX(-50%); width:100%; max-width:520px; display:flex; background:#101014;
  border-top:1px solid var(--line); padding:8px 8px calc(10px + env(safe-area-inset-bottom)); }
nav a { flex:1; display:flex; flex-direction:column; align-items:center; gap:4px; color:var(--t3); font-size:11.5px; font-weight:600; }
nav a { min-width:0; }
nav a .pill { width:min(56px, 100%); height:30px; border-radius:99px; display:grid; place-items:center; }
nav a.on { color:var(--t1); }
nav a.on .pill { background:var(--acc-s); color:var(--acc); }
.install { display:none; align-items:center; gap:14px; padding:14px 16px; }
.install.show { display:flex; }
.code { width:100%; height:52px; border-radius:12px; border:1px solid var(--line); background:var(--s1); color:var(--t1);
  font:700 22px Inter, sans-serif; letter-spacing:.35em; text-align:center; text-transform:uppercase; }
.code::placeholder { color:var(--t3); letter-spacing:.1em; font-size:15px; font-weight:500; }
.or { display:flex; align-items:center; gap:12px; color:var(--t3); font-size:13px; margin:18px 0 14px; }
body:not(.app) { padding-bottom:0; min-height:0; }
.center-screen { position:fixed; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:16px;
  padding:calc(24px + env(safe-area-inset-top)) 24px calc(24px + env(safe-area-inset-bottom)); text-align:center; overflow:auto; }
.loginwrap { min-height:100vh; min-height:100dvh; display:flex; flex-direction:column; padding:0 24px 40px;
  background:radial-gradient(120% 60% at 50% 22%, rgba(255,45,111,.18), transparent 60%); }
.loginwrap .grow { flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:20px; text-align:center; }
@media (min-width: 700px) {
  body:not(.app) { max-width:none; }
  .loginwrap { justify-content:center; padding:48px 24px; }
  .loginwrap .grow { flex:none; margin-bottom:28px; }
  .loginwrap > * { width:100%; max-width:420px; margin-left:auto; margin-right:auto; }
}
.or::before, .or::after { content:""; flex:1; height:1px; background:var(--line); }
.side-brand, .side-me { display:none; }
/* card and plate keep their space while they load (no jumping), with a soft shimmer */
@keyframes shimmer { from { background-position:-200% 0; } to { background-position:200% 0; } }
.cardimg, .plateimg { width:100%; display:block; background:linear-gradient(90deg, var(--s1) 30%, var(--s2) 50%, var(--s1) 70%) 0 0/200% 100%;
  animation:shimmer 1.4s linear infinite; }
.cardimg { aspect-ratio:1400/860; } .plateimg { aspect-ratio:1200/729; border-radius:6px; }
/* smooth page changes (Chrome/Edge/Brave/Safari): a quick cross-fade, the nav stays put */
@view-transition { navigation: auto; }
::view-transition-old(root), ::view-transition-new(root) { animation-duration: .16s; }
nav { view-transition-name: nav; }
/* installed iPhone app: keep the page below the clock and notch */
@media (display-mode: standalone) { body { padding-top: env(safe-area-inset-top); } }
/* mouse and keyboard (PC, tablet with a trackpad) */
@media (min-width: 1000px) {
  .pm-top { display:grid; grid-template-columns:minmax(0, 5fr) minmax(0, 6fr); gap:16px 24px; align-items:start; }
  .pm-top > .pm-prev { grid-column:1; grid-row:1 / span 3; position:sticky; top:16px; }
  .pm-top > :not(.pm-prev) { grid-column:2; }
}
@media (hover: hover) {
  a.row:hover { background:rgba(255,255,255,.065); }
  .btn:hover { filter:brightness(1.08); } .ibtn:hover, .seg a:hover { background:var(--s2); color:var(--t1); }
  nav a:hover { color:var(--t1); } .sh a:hover, .backbar:hover { opacity:.85; }
}
a:focus-visible, button:focus-visible, input:focus-visible { outline:2px solid var(--acc); outline-offset:2px; }
a.row:focus-visible { outline-offset:-2px; border-radius:12px; }
@media (max-width: 480px) { .vcempty { flex-wrap:wrap; } .vcempty .btn { width:100%; margin-left:0; }
  .install.show { flex-wrap:wrap; } .install > div { flex:1 1 calc(100% - 60px) !important; } .install .later { margin-left:auto; } }
.samtip { display:none; align-items:center; gap:14px; padding:14px 16px; } .samtip.show { display:flex; }
.install .later, .samtip .later { background:none; border:0; color:var(--t3); font:600 13px Inter, sans-serif; cursor:pointer; padding:0 8px; height:40px; }
/* Tablet portrait (600-767px): the phone layout, a bit wider */
nav { max-width:none; padding-left:max(8px, calc(50% - 252px)); padding-right:max(8px, calc(50% - 252px)); }
@media (min-width: 600px) and (max-width: 767px) { body.app { max-width:680px; } body.app nav { padding-left:calc(50% - 332px); padding-right:calc(50% - 332px); } }
a.row:active, .btn:active, .ibtn:active, nav a:active, .seg a:active, .opt button:active { opacity:.75; }
a.row { transition:background .15s; } a.row:active { background:rgba(255,255,255,.04); }
.lightbox { position:fixed; inset:0; background:rgba(5,5,7,.97); display:flex; flex-direction:column; align-items:center;
  justify-content:center; gap:14px; padding:16px; z-index:50; cursor:zoom-out; }
.lightbox span { color:var(--t3); font-size:13px; font-weight:600; }
.lightbox img { max-width:100%; max-height:100%; border-radius:12px; }
/* Tablet and PC: the bottom bar becomes a sidebar with the logo, the page gets wider, big images stay a sensible size */
@media (min-width: 768px) {
  body.app nav .side-brand { display:flex; align-items:center; gap:10px; position:absolute; top:22px; left:22px; font-weight:800; font-size:16px; color:var(--t1); }
  body.app nav .side-brand img { width:30px; height:30px; border-radius:50%; }
  body.app nav .side-brand b { color:var(--acc); }
  body.app .top { display:none; }
  body.app .phone-only { display:none; }
  body.app .title { padding-top:28px; }
  body.app nav .side-me { display:flex; align-items:center; gap:10px; position:absolute; left:14px; right:14px; bottom:20px;
    padding:10px; border-radius:14px; background:var(--s1); border:1px solid var(--line); }
  body.app nav .side-me img { width:34px; height:34px; border-radius:50%; }
  body.app nav .side-me .nm { font-size:14px; color:var(--t1); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  body.app nav .side-me a { color:var(--t3); font-size:12px; font-weight:600; padding:8px 12px 8px 0; display:inline-block; margin:-8px 0; }
  body.app .hero { width:100%; max-width:560px; align-self:center; }
  body.app { max-width:none; padding:0 0 48px 232px; }
  body.app > :not(nav):not(.toast) { max-width:900px; margin-left:auto; margin-right:auto; }
  .clips { grid-template-columns:repeat(4, 1fr); }
  .clips.swipe { display:grid; overflow:visible; margin:0; padding:0; } .clips.swipe .tile { flex:none; }
  .fchips { margin:0; padding:0; flex-wrap:wrap; }
  .pm-save { bottom:16px; }
  body.app nav { left:0; top:0; bottom:0; transform:none; width:232px; max-width:none; flex-direction:column; gap:4px;
    border-top:0; border-right:1px solid var(--line); padding:76px 14px 24px; }
  body.app nav a { flex:none; flex-direction:row; gap:12px; font-size:15px; padding:4px 6px; border-radius:12px; }
  body.app nav a .pill { width:40px; height:36px; }
  body.app nav a:hover { color:var(--t1); }
  body.app .toast { bottom:28px; }
  body.app .grid2.wide { grid-template-columns:1fr 1fr 1fr 1fr; }
}

/* new markup, hidden unless the polish preview is on */
.mlic, .nwdot, .nwin, .tile .media img.sitebg, .segpill { display:none; }
/* polish preview (html.next, Shane only until he says go) */
.next a.row:active, .next .btn:active, .next .ibtn:active, .next nav a:active, .next .seg a:active, .next .opt button:active { opacity:1; }
.next .btn, .next .ibtn, .next .opt button, .next a.card, .next .tile .media, .next .seg a, .next nav a .pill {
  transition:transform .22s cubic-bezier(.3,.7,.4,1), background-color .15s, box-shadow .15s, filter .15s; }
.next .btn:active, .next .ibtn:active, .next .opt button:active, .next a.card:active, .next .tile .media:active { transform:scale(.97); transition-duration:.07s; }
.next nav a:active .pill { transform:scale(.9); transition-duration:.07s; }
.next a.row:active { background:rgba(255,255,255,.055); }
.next nav, .next .btn, .next .ibtn, .next .seg, .next .chips, .next .sh, .next .top, .next .backbar, .next .tile .by, .next .pos, .next .lbl { -webkit-user-select:none; user-select:none; }
.next img, .next a { -webkit-touch-callout:none; -webkit-user-drag:none; }   /* iPhone: no link preview on long-press (Android: JS contextmenu) */
@media (display-mode: standalone) { html.next, .next body { overscroll-behavior-y:none; } }
.next .seg { position:relative; isolation:isolate; } .next .seg a, .next .seg a.on { background:transparent; position:relative; } .next .seg a:hover { background:transparent; }
.next .segpill { display:block; position:absolute; z-index:-1; top:3px; bottom:3px; left:calc(3px + var(--i) * (100% - 6px) / var(--n)); width:calc((100% - 6px) / var(--n));
  border-radius:9px; background:#30303a; box-shadow:0 1px 3px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.08); view-transition-name:segpill; }
::view-transition-group(segpill) { animation-duration:.3s; animation-timing-function:cubic-bezier(.3,.9,.3,1); }
.next .seg a:nth-child(2) { view-transition-name:seglab1; } .next .seg a:nth-child(3) { view-transition-name:seglab2; }
.next .seg a:nth-child(4) { view-transition-name:seglab3; } .next .seg a:nth-child(5) { view-transition-name:seglab4; }
::view-transition-group(seglab1), ::view-transition-group(seglab2), ::view-transition-group(seglab3), ::view-transition-group(seglab4) { animation-duration:.3s; }
.next .xp, .next .stat, .next .pos, .next .bar + .t3, .next .chip { font-variant-numeric:tabular-nums; }
.next .title, .next .subtitle { text-wrap:balance; }
.next .t2, .next .t3, .next .txt, .next .sm { text-wrap:pretty; }
.next a.row:has(> .pos) > div:not(.r) { min-width:0; flex:1; }
.next a.row:has(> .pos) .meta, .next a.row:has(> .pos) .nm { display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.next a.row:has(> .pos) .xp { margin-left:8px; }
.next .mlic { display:inline-flex; color:var(--t2); margin-right:7px; vertical-align:-3px; } .next .mlem { display:none; }
.next .modlog .txt { color:var(--t1); } .next .modlog .k { color:var(--t3); }
.next .crewbar i { background:var(--acc) !important; }
.next .nwchip, .next .nwout { display:none; }
.next .nwdot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:8px; vertical-align:1px; box-shadow:0 0 0 3px rgba(255,255,255,.04); }
.next .nwin { display:block; margin-top:10px; padding-top:10px; border-top:1px solid var(--line); }
.next .tile .media img.sitebg { display:block; position:absolute; inset:-20%; width:140%; height:140%; filter:blur(22px) saturate(1.7) brightness(.72); transform:scale(1.05); }
.next .tile .site { background:linear-gradient(160deg, rgba(255,45,111,.26), rgba(255,45,111,.06) 55%, rgba(10,10,13,.5)); }
.next .tile .site b { text-shadow:0 1px 8px rgba(0,0,0,.5); } .next .tile .site .t3 { color:rgba(255,255,255,.72); } .next .tile .playc { background:rgba(255,255,255,.18); -webkit-backdrop-filter:blur(8px); backdrop-filter:blur(8px); box-shadow:inset 0 1px 0 rgba(255,255,255,.25); }
@media (max-width: 767px) { .next .fchips.more { -webkit-mask-image:linear-gradient(90deg, #000 calc(100% - 36px), transparent); mask-image:linear-gradient(90deg, #000 calc(100% - 36px), transparent); } }
@media (prefers-reduced-motion: reduce) { .next .btn, .next .ibtn, .next .opt button, .next a.card, .next .tile .media, .next .seg a, .next nav a .pill { transition:none; } .next .segpill, .next .seg a { view-transition-name:none !important; } }
"""

JS = """
// Errors on members' phones/PCs land in the server log ("hq client error"), so problems show up without screenshots.
(() => { let n = 0; const seen = new Set();
  const report = (msg, src, line, col, stack) => { const key = msg + '|' + line; if (n >= 5 || seen.has(key) || /Transition was skipped|AbortError/.test(String(msg))) return;   // skipped page animations aren't errors seen.add(key); n++;
    try { fetch('/api/m/clienterr', {method: 'POST', keepalive: true, headers: {'Content-Type': 'application/json', 'X-HQ': '1'},
      body: JSON.stringify({msg: String(msg).slice(0, 300), src: String(src || '').slice(0, 200), line: line || 0, col: col || 0, stack: String(stack || '').slice(0, 600), page: location.pathname})}); } catch (x) {} };
  addEventListener('error', e => { if (e.filename && !e.filename.startsWith(location.origin)) return; report(e.message, e.filename, e.lineno, e.colno, e.error && e.error.stack); });
  addEventListener('unhandledrejection', e => { const r = e.reason || {}; report('Unhandled: ' + (r.message || r), '', 0, 0, r.stack); });
})();
async function hq(path, body, msg) {
  if (msg && !confirm(msg)) return;
  document.querySelectorAll('[data-api]').forEach(x => x.disabled = true);
  const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-HQ':'1'}, body:JSON.stringify(body)});
  const j = await r.json().catch(() => ({text:'Something went wrong'}));
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = j.text || (r.ok ? 'Done' : 'Something went wrong');
  document.body.appendChild(t); setTimeout(() => location.reload(), 1200);
}
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
document.addEventListener('visibilitychange', () => document.documentElement.classList.toggle('hidden', document.hidden));
// An app left open keeps its old look: when you come back to it, check for a newer version and reload if there is one
const myCss = (document.querySelector('link[href*="app.css"]') || {}).href;
let lastCheck = Date.now();
document.addEventListener('visibilitychange', async () => {
  if (document.hidden || Date.now() - lastCheck < 60000 || !myCss) return;
  lastCheck = Date.now();
  try {
    const r = await fetch(location.href, {cache:'no-store'}); if (!r.ok) return;
    const m = (await r.text()).match(/app\\.css\\?v=[a-f0-9]+/);
    if (m && !myCss.includes(m[0])) location.reload();
  } catch (e) {}
});
let deferredInstall = null;
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone;
addEventListener('beforeinstallprompt', e => { e.preventDefault(); deferredInstall = e; showInstall(); });
// Times and the greeting in the viewer's own time zone (members abroad); the server's UK text is the fallback.
function localTimes() {
  const f = {time: {hour: 'numeric', minute: '2-digit', hour12: true}, day: {weekday: 'short', day: 'numeric', month: 'short'}};
  const fix = t => t.replace(' am', 'am').replace(' pm', 'pm');
  document.querySelectorAll('time[data-t]').forEach(e => { const d = new Date(+e.dataset.t * 1000), k = e.dataset.f;
    e.textContent = k === 'time' ? fix(d.toLocaleTimeString('en-GB', f.time)) : k === 'day' ? d.toLocaleDateString('en-GB', f.day)
      : d.toLocaleDateString('en-GB', f.day) + ' · ' + fix(d.toLocaleTimeString('en-GB', f.time)); });
  const g = document.getElementById('greet'); if (g) { const h = new Date().getHours(); g.textContent = (h >= 5 && h < 12 ? 'Good morning' : h >= 12 && h < 18 ? 'Good afternoon' : 'Good evening') + ', ' + g.dataset.n; }
}
addEventListener('DOMContentLoaded', localTimes);
function samTip() {   // only in Samsung Internet on a phone in dark mode, until "Got it"
  const t = document.getElementById('samtip'); if (!t) return;
  let seen = false; try { seen = localStorage.getItem('hq-samtip') === '1'; } catch (x) {}
  if (/SamsungBrowser/.test(navigator.userAgent) && matchMedia('(prefers-color-scheme: dark)').matches && !seen) t.classList.add('show');
}
addEventListener('DOMContentLoaded', samTip);
function samTipDone() { try { localStorage.setItem('hq-samtip', '1'); } catch (x) {} const t = document.getElementById('samtip'); if (t) t.classList.remove('show'); }
function laterInstall() {
  localStorage.setItem('hqInstallLater', Date.now()); document.getElementById('install').classList.remove('show');
}
function showInstall() {
  if (standalone() || Date.now() - (+localStorage.getItem('hqInstallLater') || 0) < 30 * 864e5) return;
  const c = document.getElementById('install'); if (!c) return;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  if (deferredInstall || ios) c.classList.add('show');
  if (ios && !deferredInstall) document.getElementById('install-hint').textContent = 'Tap Share, then Add to Home Screen';
}
async function installApp() {
  if (!deferredInstall) return;
  deferredInstall.prompt(); await deferredInstall.userChoice; deferredInstall = null;
  document.getElementById('install').classList.remove('show');
}
addEventListener('DOMContentLoaded', showInstall);
addEventListener('click', e => {
  const b = e.target.closest('[data-api]');
  if (b) {
    e.preventDefault();
    const body = JSON.parse(b.dataset.body || '{}');
    for (const [k, id] of Object.entries(JSON.parse(b.dataset.read || '{}'))) {
      const el = document.getElementById(id); body[k] = el.type === 'number' ? +el.value : el.value;
    }
    hq(b.dataset.api, body, b.dataset.confirm); return;
  }
  const a = e.target.closest('[data-act]'); if (!a) return;
  ({share: () => shareCard(a.dataset.url), install: installApp, later: laterInstall, samtip: samTipDone, reload: () => location.reload(), push: pushOn, pushtest: pushTest})[a.dataset.act]?.();
});
addEventListener('load', e => { if (e.target.matches && e.target.matches('.cardimg, .plateimg')) e.target.style.animation = 'none'; }, true);
// a picture that was already saved can finish loading before this code runs: stop its shimmer too (it repaints every frame)
const stopShimmer = () => document.querySelectorAll('.cardimg, .plateimg').forEach(i => { if (i.complete && i.naturalWidth) i.style.animation = 'none'; });
stopShimmer(); addEventListener('DOMContentLoaded', stopShimmer); addEventListener('pageshow', stopShimmer);
addEventListener('click', e => {
  const a = e.target.closest('a.zoom'); if (!a) return;
  e.preventDefault();
  const lb = document.createElement('div'); lb.className = 'lightbox';
  lb.innerHTML = '<img alt=""><span>Tap to close</span>'; lb.firstChild.src = a.href; lb.onclick = () => lb.remove();
  document.body.appendChild(lb);
});
// Live pages (Home, Staff): check every 30 s while on screen, and only swap the content when something changed,
// so pictures never flicker and a swiped clips row stays where it was
let liveAt = Date.now();
const liveMain = document.querySelector('main[data-live]');
let liveHTML = liveMain ? liveMain.innerHTML : null;
setInterval(async () => {
  const main = document.querySelector('main[data-live]');
  if (!main || document.hidden || document.querySelector('.lightbox, .toast') || document.activeElement.tagName === 'INPUT') return;
  try {
    const r = await fetch(location.href, {cache:'no-store'}); if (!r.ok) return;
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    const fresh = doc.querySelector('main[data-live]'); if (!fresh) return;
    if (fresh.innerHTML !== liveHTML) {
      const row = main.querySelector('.clips.swipe'), x = row ? row.scrollLeft : 0;
      main.innerHTML = fresh.innerHTML; liveHTML = fresh.innerHTML; stopShimmer(); localTimes();
      const row2 = main.querySelector('.clips.swipe'); if (row2) row2.scrollLeft = x;
      showInstall();
    }
    liveAt = Date.now();
  } catch (e) {}
}, 30000);
setInterval(() => {
  const u = document.querySelector('.upd span'); if (!u) return;
  const s = Math.round((Date.now() - liveAt) / 1000);
  u.textContent = s < 45 ? 'Updated just now' : 'Updated ' + Math.round(s / 60) + ' min ago';
}, 15000);
// Crew search: filters the list as you type (fancy fonts read as plain letters)
const fold = s => s.normalize('NFKD').replace(/[^\\p{L}\\p{N}]/gu, '').toLowerCase();
function filterRows() {
  const qi = document.getElementById('q'); if (!qi) return;
  const q = fold(qi.value), kind = (document.querySelector('.fchips input:checked') || {}).value || ''; let shown = 0;
  document.querySelectorAll('[data-name]').forEach(r => { const hit = (!q || r.dataset.name.includes(q)) && (!kind || r.dataset.kind === kind); r.classList.toggle('hide', !hit); shown += hit; });
  document.querySelectorAll('main section').forEach(sec => { const rows = sec.querySelectorAll('[data-name]'); if (rows.length) sec.classList.toggle('hide', ![...rows].some(r => !r.classList.contains('hide'))); });
  document.querySelectorAll('[data-day]').forEach(h => { let n = h.nextElementSibling, any = false;
    while (n && !n.hasAttribute('data-day')) { if (n.dataset.name !== undefined && !n.classList.contains('hide')) any = true; n = n.nextElementSibling; }
    h.classList.toggle('hide', !any); });
  const none = document.getElementById('q-none'); if (none) { none.classList.toggle('hide', shown > 0); none.querySelector('b').textContent = qi.value || 'that'; }
}
addEventListener('input', e => { if (e.target.id === 'q') filterRows(); });
addEventListener('change', e => { if (e.target.closest('.fchips')) filterRows(); });
// Clips: a video opens full screen and plays
addEventListener('click', e => {
  const a = e.target.closest('a[data-video]'); if (!a) return;
  e.preventDefault();
  const lb = document.createElement('div'); lb.className = 'lightbox';
  const v = document.createElement('video'); v.src = a.dataset.video; v.controls = true; v.autoplay = true; v.playsInline = true;
  v.onclick = ev => ev.stopPropagation();
  const t = document.createElement('span'); t.textContent = 'Tap outside to close';
  lb.append(v, t); lb.onclick = () => lb.remove(); document.body.appendChild(lb);
}, true);
// Plate maker: live preview as you choose, Save when happy
let pmTimer = null, pmSeq = 0, pmAbort = null;
function pmData() { const f = document.getElementById('pm'); return Object.fromEntries(new FormData(f)); }
async function pmPreview() {
  const box = document.querySelector('.pm-prev'), seq = ++pmSeq; box.classList.add('busy');
  if (pmAbort) pmAbort.abort();   // a newer choice replaces the one still drawing
  pmAbort = new AbortController();
  try {
    const r = await fetch('/api/m/plate-preview', {method:'POST', signal:pmAbort.signal, headers:{'Content-Type':'application/json','X-HQ':'1'}, body:JSON.stringify(pmData())});
    const j = await r.json(); if (seq !== pmSeq) return;
    document.getElementById('pm-err').textContent = j.error || '';
    if (j.img) document.getElementById('pm-img').src = j.img;
    if (j.opts) { const o = document.getElementById('pm-opts'), y = scrollY, open = o.querySelector('details[open]')?.dataset.k;
                  o.innerHTML = j.opts; if (open) o.querySelector(`details[data-k="${open}"]`)?.setAttribute('open', ''); scrollTo(0, y); }
    pmDirty();
  } catch (e) {} finally { if (seq === pmSeq) box.classList.remove('busy'); }
}
let pmStart = null;
function pmDirty() {
  const f = document.getElementById('pm'); if (!f) return;
  const now = JSON.stringify(pmData()); if (pmStart === null) pmStart = now;
  const b = f.querySelector('.pm-save'); b.disabled = now === pmStart; b.classList.toggle('hide', now === pmStart && !!document.querySelector('.pm-prev img[src^="/plate"]'));
}
addEventListener('DOMContentLoaded', pmDirty);
addEventListener('change', e => { if (e.target.closest('#pm') && e.target.type === 'radio') { pmDirty(); clearTimeout(pmTimer); pmTimer = setTimeout(pmPreview, 250); } });
addEventListener('input', e => { if (e.target.id === 'pm-text') { pmDirty(); clearTimeout(pmTimer); pmTimer = setTimeout(pmPreview, 700); } });
addEventListener('submit', async e => {
  if (e.target.id !== 'pm') return; e.preventDefault();
  const b = e.target.querySelector('.pm-save'); b.disabled = true; b.textContent = 'Saving…';
  const r = await fetch('/api/m/plate-save', {method:'POST', headers:{'Content-Type':'application/json','X-HQ':'1'}, body:JSON.stringify(pmData())});
  const j = await r.json().catch(() => ({error:'Something went wrong'}));
  if (j.error) { document.getElementById('pm-err').textContent = j.error; b.disabled = false; b.textContent = 'Save plate'; return; }
  pmStart = JSON.stringify(pmData());
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = j.text; document.body.appendChild(t);
  setTimeout(() => location.href = '/me', 1200);
});
// Notifications (Me): turn on for this device, pick what you get
const b64 = s => Uint8Array.from(atob((s + '='.repeat((4 - s.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
async function pushPost(path, body) {
  return (await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-HQ':'1'}, body:JSON.stringify(body)})).json().catch(() => ({}));
}
async function pushInit() {
  const box = document.getElementById('push'); if (!box) return;
  const state = document.getElementById('push-state'), btn = document.getElementById('push-on'), opts = document.getElementById('push-opts');
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
    state.textContent = /iphone|ipad|ipod/i.test(navigator.userAgent) ? 'On iPhone, install the app first (Share › Add to Home Screen), then open it from there.' : "This browser can't do notifications.";
    btn.classList.add('hide'); return;
  }
  const reg = await navigator.serviceWorker.ready, sub = await reg.pushManager.getSubscription();
  if (Notification.permission === 'denied') { state.textContent = 'Notifications are blocked for this site. Allow them in your browser settings.'; btn.classList.add('hide'); return; }
  if (!sub) { state.textContent = 'Off on this device'; btn.classList.remove('hide'); opts.classList.add('hide'); return; }
  const j = await pushPost('/api/m/push-topics', {endpoint: sub.endpoint});
  if (!j.topics) { await sub.unsubscribe(); return pushInit(); }
  state.textContent = 'On for this device'; btn.classList.add('hide'); opts.classList.remove('hide');
  opts.querySelectorAll('input').forEach(i => i.checked = j.topics.includes(i.value));
}
async function pushOn() {
  if (await Notification.requestPermission() !== 'granted') return pushInit();
  const reg = await navigator.serviceWorker.ready;
  const sub = await reg.pushManager.subscribe({userVisibleOnly:true, applicationServerKey:b64(document.getElementById('push').dataset.key)});
  const topics = [...document.querySelectorAll('#push-opts input')].map(i => i.value);
  await pushPost('/api/m/push-sub', {sub:sub.toJSON(), topics}); pushInit();
}
addEventListener('change', async e => {
  if (!e.target.closest('#push-opts')) return;
  if (navigator.vibrate) navigator.vibrate(10);   // a small buzz on Android (silent mode and iPhones skip it)
  const sub = await (await navigator.serviceWorker.ready).pushManager.getSubscription(); if (!sub) return pushInit();
  const topics = [...document.querySelectorAll('#push-opts input:checked')].map(i => i.value);
  await pushPost('/api/m/push-sub', {sub:sub.toJSON(), topics});
});
addEventListener('DOMContentLoaded', pushInit);
if ('serviceWorker' in navigator) navigator.serviceWorker.addEventListener('message', e => { if (e.data && e.data.go && new URL(e.data.go).origin === location.origin) location.href = e.data.go; });
async function pushTest() {
  const sub = await (await navigator.serviceWorker.ready).pushManager.getSubscription(); if (!sub) return pushInit();
  const j = await pushPost('/api/m/push-test', {endpoint: sub.endpoint});
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = j.text || 'Something went wrong';
  document.body.appendChild(t); setTimeout(() => t.remove(), 2500);
}
async function shareCard(url) {
  try {
    const b = await (await fetch(url)).blob(); const f = new File([b], 'rider-card.png', {type:'image/png'});
    if (navigator.canShare && navigator.canShare({files:[f]})) return navigator.share({files:[f], title:'My DPGS rider card'});
  } catch (e) {}
  location.href = url;
}

document.addEventListener('contextmenu', e => { if (document.documentElement.classList.contains('next') && e.target.closest && e.target.closest('a, img, nav, button, label, .btn, .ibtn, .seg, .tile, .pos, .chips')) e.preventDefault(); });
function chipFade() { document.querySelectorAll('.fchips').forEach(c => c.classList.toggle('more', c.scrollLeft + c.clientWidth < c.scrollWidth - 2)); }
addEventListener('DOMContentLoaded', chipFade); addEventListener('resize', chipFade); document.addEventListener('scroll', e => { if (e.target.classList && e.target.classList.contains('fchips')) chipFade(); }, true);
"""

# Samsung Internet's "Dark sites" recolours the app (pink -> dull red, found 11 Dec) and a site can't opt out: tell those members.
SAMTIP = (f'<div class="card samtip" id="samtip"><div class="iconbox">{ic("moon")}</div>'
          '<div style="flex:1"><div class="nm">Colours look off?</div><div class="t2 sm">Samsung Internet\'s <b>Dark sites</b> is darkening DPGS HQ. '
          'Tap <b style="white-space:nowrap">⋮ › Light sites</b> to see it properly, or open it in Chrome.</div></div><button class="later" data-act="samtip">Got it</button></div>')

INSTALL = ('<div class="card install" id="install"><img src="/static/icon-192.png" alt="" style="width:44px;height:44px;border-radius:12px">'
           '<div style="flex:1"><div class="nm">Get the DPGS HQ app</div><div class="t2 sm" id="install-hint">Opens straight from your home screen or desktop</div></div>'
           '<button class="later" data-act="later">Not now</button><button class="btn sm" data-act="install">Install</button></div>')

MANIFEST = {
    "id": "/", "name": "DPGS HQ", "short_name": "DPGS HQ", "description": "The DPGS crew hub: rider cards, leaderboard, crew and who's in voice.",
    "start_url": "/", "scope": "/", "display": "standalone", "orientation": "any",
    "background_color": "#0a0a0d", "theme_color": "#0a0a0d", "categories": ["social", "games"],
    "icons": [{"src": "/static/icon-192.png", "sizes": "192x192", "type": "image/png"},
              {"src": "/static/icon-512.png", "sizes": "512x512", "type": "image/png"},
              {"src": "/static/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
    "shortcuts": [{"name": "Leaderboard", "url": "/ranks"}, {"name": "The crew", "url": "/crew"}, {"name": "My profile", "url": "/me"}],
}

# Service worker: keeps the font and icons, and shows a friendly page when the PC (and so the site) is offline.
SW = """const C = 'dpgs-hq-v7';
const KEEP = ['/offline', '/static/Inter-latin.woff2', '/static/icon-192.png', '/static/icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(C).then(c => c.addAll(KEEP))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== C).map(k => caches.delete(k))))); self.clients.claim(); });
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  // pages: if the site is down or the bot is restarting (502), show the friendly offline page instead of a browser error
  if (r.mode === 'navigate') { e.respondWith(fetch(r).then(res => res.status >= 500 ? caches.match('/offline').then(o => o || res) : res)
                                                    .catch(() => caches.match('/offline'))); return; }
  if (new URL(r.url).pathname.startsWith('/static/')) e.respondWith(caches.match(r).then(hit => hit || fetch(r)));
});
self.addEventListener('push', e => {
  let d = {}; try { d = e.data.json(); } catch (x) {}
  e.waitUntil(self.registration.showNotification(d.title || 'DPGS HQ', {body: d.body || '', icon: '/static/icon-192.png',
    badge: '/static/icon-192.png', tag: d.tag, data: {url: d.url || '/'}}));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = new URL(e.notification.data.url || '/', self.location.origin).href;
  e.waitUntil((async () => {   // iPhone: focus() can hand back nothing and navigate() can fail, so every step is guarded
    const ws = await clients.matchAll({type: 'window', includeUncontrolled: true});
    const w = ws.find(x => x.url.startsWith(self.location.origin));
    if (w) {
      let f = w; try { f = (await w.focus()) || w; } catch (x) {}
      try { if (f.navigate && await f.navigate(url)) return; } catch (x) {}
      try { f.postMessage({go: url}); return; } catch (x) {}
    }
    return clients.openWindow(url);
  })());
});
"""

# Chrome/Edge/Brave start loading a page when you press on a link, so it opens instantly. Never /logout or /login.
SPECULATION = json.dumps({"prefetch": [{"where": {"and": [{"href_matches": "/*"}, {"not": {"href_matches": "/logout"}},
                                                          {"not": {"href_matches": "/login*"}}, {"not": {"href_matches": "/api/*"}}]},
                                        "eagerness": "moderate"}]})

VERSION = hashlib.sha1((CSS + JS).encode()).hexdigest()[:10]   # changes whenever the look or code changes

SECURITY_HEADERS = {
    "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://cdn.discordapp.com https://media.discordapp.net https://*.discordapp.net; media-src https://cdn.discordapp.com https://media.discordapp.net; style-src 'self' 'unsafe-inline'; "
                               "script-src 'self' 'sha256-" + base64.b64encode(hashlib.sha256(SPECULATION.encode()).digest()).decode() + "'; "
                               "connect-src 'self'; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
}

RANK_LOOK = {crew.ELITE: ("Elite", "#ff999e"), crew.CERTI: ("Certi", "#3da9ff"), crew.PROSPECT: ("Prospect", "#beff0c")}


def shrink(data: bytes, width: int, fmt: str = "WEBP") -> bytes:
    """Resize (keeping the aspect) and re-encode: plates are ~750 KB PNGs and rider cards ~1.4 MB, far too heavy for
    phones on data (the Crew page was 13.6 MB). WebP at q82 is ~10x smaller and looks the same."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    out = io.BytesIO()
    if fmt == "PNG":
        im.save(out, "PNG", optimize=True)
    else:
        im.save(out, "WEBP", quality=82, method=4)
    return out.getvalue()


def act(api: str, body: dict, label: str, cls: str = "ibtn", confirm: str | None = None, read: dict | None = None,
        attrs: str = "") -> str:
    """A staff action button. Everything is a data attribute (escaped), read by one click handler in JS, so a
    member's nickname can never become code (an apostrophe in a name used to break the old onclick buttons)."""
    data = f' data-api="{esc(api)}" data-body="{esc(json.dumps(body))}"'
    if confirm:
        data += f' data-confirm="{esc(confirm)}"'
    if read:
        data += f' data-read="{esc(json.dumps(read))}"'
    return f'<button class="{cls}"{data}{attrs}>{label}</button>'


def sort_key(name: str) -> str:
    """A-Z order that reads fancy fonts as plain letters (𝕶𝖎𝖓𝖌𝖕𝖎𝖓 -> kingpin, Ķ4PŻ -> k4pz)."""
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFKD", name) if ch.isalnum()).casefold() or name.casefold()


def ago_text(when: dt.datetime) -> str:
    s = (dt.datetime.now(dt.timezone.utc) - when).total_seconds()
    if s < 3600:
        return f"{max(1, int(s // 60))}m"
    if s < 86400:
        return f"{int(s // 3600)}h"
    if s < 7 * 86400:
        return f"{int(s // 86400)}d"
    return when.astimezone(levels.UK).strftime("%-d %b")


def discord_plain(text: str, g) -> str:
    """A night-watch DM as plain text: mentions become names, timestamps become times, no ** or -#."""
    def who(mt):
        m = g.get_member(int(mt.group(1))) if g else None
        return "@" + (clean_name(m) if m else "someone")
    text = text.replace("`", "")   # before mentions: a mention inside `code` is still a mention
    text = re.sub(r"<@[\u200b!&]*(\d+)>", who, text)   # the logs break mentions with a zero-width space so they can't ping
    text = re.sub(r"<#(\d+)>", lambda mt: "#" + (getattr(g.get_channel(int(mt.group(1))), "name", "channel").split("・")[-1] if g else "channel"), text)
    text = re.sub(r"<t:(\d+)(?::\w)?>", lambda mt: dt.datetime.fromtimestamp(int(mt.group(1)), levels.UK).strftime("%-I:%M%p"), text)
    text = re.sub(r"<a?:\w+:\d+>", "", text)   # custom emoji
    text = re.sub(r"^-# ", "", text, flags=re.M)
    return text.replace("**", "").replace("__", "")


def clean_name(m) -> str:
    n = levels.bare(levels.plain(m.display_name))
    return n if any(ch.isalnum() for ch in n) else f"{m.display_name} ({m.name})"


class HQ:
    def __init__(self, bot):
        self.bot = bot
        self.used: dict[str, float] = {}      # login nonces already used
        self.cards: dict[int, tuple[float, bytes]] = {}
        self.imgs: dict[tuple, bytes] = {}
        self.warming: set[int] = set()
        self.fails: dict[str, list[float]] = {}  # wrong login codes per device (IP) -> times, for the lock-out
        self.health = {"bad": 0, "told": False}   # site self-check   # (kind, uid, mtime/stamp, width, fmt) -> encoded image
        self.nudged: dict[int, float] = {}
        self.codes: dict[str, tuple[int, float]] = {}   # 6-character login code -> (member id, expiry)
        self.runner = None
        self.push = hqpush.Push()
        self.push_tested: dict[int, float] = {}
        self.swr_store: dict[str, tuple[float, object]] = {}   # cached() results
        self.swr_busy: set[str] = set()

    # --- server ------------------------------------------------------------------------------------------------
    async def start(self):
        if not enabled() or self.runner:
            return
        app = web.Application(middlewares=[self.guard])
        app.add_routes([web.get("/", self.home), web.get("/me", self.me), web.get("/ranks", self.ranks),
                        web.get("/crew", self.crew), web.get("/u/{uid}", self.profile), web.get("/staff", self.staff), web.get("/clips", self.clips_page), web.get("/staff/log", self.modlog_page), web.get("/plate", self.plate_page),
                        web.get("/login", self.login), web.get("/auth/discord", self.auth_start), web.get("/auth", self.auth_done), web.post("/login", self.login_code), web.get("/logout", self.logout),
                        web.get("/manifest.webmanifest", self.manifest), web.get("/sw.js", self.sw), web.get("/offline", self.offline), web.get("/next", self.next_toggle),
                        web.get("/card/{uid}.png", self.card_png), web.get("/plate/{uid}.png", self.plate_png),
                        web.get("/static/{name}", self.static), web.get("/v2", self.v2_page), web.get("/v2/{tail:.*}", self.v2_page), web.get("/api/v2/{what}", self.v2_api), web.post("/api/v2/{what}", self.v2_post), web.post("/api/m/{action}", self.mapi), web.post("/api/{action}", self.api)])
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", port()).start()
        log.info("HQ website on 127.0.0.1:%s (%s)", port(), base_url())

    def code_for(self, uid: int) -> str:
        """A 6-character code for the installed app (iPhone and PC apps don't share the browser's login)."""
        now = time.time()
        self.codes = {k: v for k, v in self.codes.items() if v[1] > now}
        code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6))
        self.codes[code] = (uid, now + LINK_MIN * 60)
        return code

    def session(self, uid, nxt: str = "/") -> web.Response:
        safe = nxt.startswith("/") and not nxt.startswith("//") and "\\" not in nxt and all(32 < ord(c) < 127 for c in nxt)
        r = web.HTTPFound(nxt if safe else "/")   # never off-site (//evil, /\\evil, control characters)
        r.set_cookie("hq", sign(f"s:{uid}:{int(time.time()) + SESSION_DAYS * 86400}"), max_age=SESSION_DAYS * 86400,
                     httponly=True, secure=base_url().startswith("https"), samesite="Lax")
        return r

    async def login_code(self, request):
        now = time.time()
        # Guessing: 10 wrong codes in 10 minutes locks code login for that device only, so nobody on the internet can lock
        # everyone else out (Funnel, 2026-12-11). Codes are 6 of 32 characters (~1 billion), live 10 minutes, use once.
        ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote or "?")
        self.fails = {k: [t for t in v if now - t < 600] for k, v in self.fails.items()}
        self.fails = {k: v for k, v in self.fails.items() if v}
        if len(self.fails.get(ip, [])) >= 10:
            return self.login_page("Too many wrong codes. Wait 10 minutes, or use the button from /hq instead.")
        code = "".join(ch for ch in str((await request.post()).get("code", "")).upper() if ch.isalnum())[:6]
        hit = self.codes.pop(code, None)
        if not hit or hit[1] < now:
            self.fails.setdefault(ip, []).append(now)
            return self.login_page("That code didn't work. Codes run out after 10 minutes: type /hq for a new one.")
        return self.session(hit[0], self.home_for(hit[0]))

    def home_for(self, uid) -> str:
        """Where /hq lands you: /v2/ for those who can see it (Shane + testers now, everyone from launch; Shane 16 Dec)."""
        g = self.guild()
        m = g.get_member(int(uid)) if g else None
        return "/v2/" if m and __import__("hqv2").may_see(m) else "/"

    def link_for(self, uid: int) -> str:
        return (f"{base_url()}/login?t={sign(f'login:{uid}:{int(time.time()) + LINK_MIN * 60}:{secrets.token_hex(8)}')}"
                + ("&next=/v2/" if self.home_for(uid) == "/v2/" else ""))

    @web.middleware
    async def guard(self, request, handler):
        resp = await self.route(request, handler)
        for k, v in SECURITY_HEADERS.items():
            resp.headers.setdefault(k, v)
        return resp

    async def route(self, request, handler):
        if request.path.startswith(("/static/", "/manifest.webmanifest", "/sw.js", "/offline")) or request.path.startswith("/v2/") and request.path[4:] in __import__("hqv2").PUBLIC:
            return await handler(request)
        if not self.guild():   # the bot is still connecting to Discord: say so, and check again in a few seconds
            return self.message_page("DPGS HQ is starting up", "Give it a few seconds…", status=503, refresh=5)
        if "warm" not in self.swr_busy and not self.swr_store:   # first request after a start: fill the caches now
            self.swr_busy.add("warm")
            asyncio.create_task(self.warm_caches())
        if request.path.startswith(("/login", "/logout", "/auth")):
            return await handler(request)
        member = self.member(request)
        if member is None:
            return self.login_page(nxt=request.path_qs)
        request["m"] = member
        hv2 = __import__("hqv2")
        if request.method == "GET" and hv2.live() and (to := hv2.old_to_v2(request.path)):
            raise web.HTTPFound(to + (f"?{request.query_string}" if request.query_string else ""))
        hit = self.cards.get(member.id)
        if (not hit or time.time() - hit[0] > 600) and member.id not in self.warming:
            asyncio.create_task(self.warm_card(member))   # their rider card is ready by the time they open Me
        try:
            return await handler(request)
        except web.HTTPException:
            raise
        except Exception:
            log.exception("hq: %s failed", request.path)
            return self.message_page("Something went wrong", "That's on us, not you. Try again in a minute.", status=500)

    def message_page(self, title: str, text: str, status: int = 200, refresh: int = 0) -> web.Response:
        r = self.html(title, f"""<div class="center-screen">
<img src="/static/icon-192.png" alt="" style="width:88px;height:88px;border-radius:50%"><div style="font-size:24px;font-weight:750">{esc(title)}</div>
<div class="t2" style="max-width:330px">{esc(text)}</div><button class="btn" data-act="reload">Try again</button></div>""", bare=True)
        r.set_status(status)
        if refresh:
            r.headers["Refresh"] = str(refresh)
        return r

    def guild(self):
        return self.bot.guild()

    def member(self, request):
        p = unsign(request.cookies.get("hq", ""))
        if not p or not p.startswith("s:"):
            return None
        _, uid, exp = p.split(":")
        g = self.guild()
        m = g.get_member(int(uid)) if g and time.time() < int(exp) else None
        if not m or not (crew.is_staff(m) or any(r.name == "Verified" for r in m.roles)):
            return None
        return m if allowed(m) else None

    # --- login ---------------------------------------------------------------------------------------------------
    async def login(self, request):
        p = unsign(request.query.get("t", ""))
        try:
            kind, uid, exp, nonce = p.split(":") if p else ("", "", "0", "")
        except ValueError:
            kind = ""
        now = time.time()
        if kind != "login" or now > int(exp) or nonce in self.used:
            return self.login_page("That login link has expired or was already used. Type /hq in Discord for a new one.")
        self.used = {k: v for k, v in self.used.items() if v > now}
        self.used[nonce] = int(exp)
        return self.session(uid, request.query.get("next", "/"))

    async def logout(self, request):
        r = web.HTTPFound("/")
        r.del_cookie("hq")
        return r

    # --- Log in with Discord (OAuth2, 2026-12-11) ------------------------------------------------------------------
    async def auth_start(self, request):
        """Send them to Discord's "Authorise DPGS HQ" screen (identify scope only: their id and name)."""
        nxt = request.query.get("next", "/")
        nxt64 = base64.urlsafe_b64encode(nxt.encode()).decode().rstrip("=")
        state = sign(f"oauth:{int(time.time()) + 600}:{secrets.token_hex(6)}:{nxt64}")
        q = {"client_id": str(self.bot.application_id or ""), "redirect_uri": base_url() + "/auth", "response_type": "code",
             "scope": "identify", "state": state, "prompt": "none"}
        from urllib.parse import urlencode
        raise web.HTTPFound("https://discord.com/oauth2/authorize?" + urlencode(q))

    async def auth_done(self, request):
        """Discord sends them back here with a one-time code: swap it for their id, then the usual session cookie."""
        if request.query.get("error"):
            return self.login_page("Login cancelled. Tap Log in with Discord to try again.")
        p = unsign(request.query.get("state", ""))
        if not p or not p.startswith("oauth:") or int(p.split(":")[1]) < time.time() or not request.query.get("code"):
            return self.login_page("That login took too long. Tap Log in with Discord to try again.")
        nxt64 = p.split(":", 3)[3]
        nxt = base64.urlsafe_b64decode(nxt64 + "=" * (-len(nxt64) % 4)).decode(errors="ignore") or "/"
        secret = os.getenv("HQ_DISCORD_SECRET", "")
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
                async with s.post("https://discord.com/api/v10/oauth2/token", data={
                        "grant_type": "authorization_code", "code": request.query["code"], "redirect_uri": base_url() + "/auth"},
                        auth=aiohttp.BasicAuth(str(self.bot.application_id), secret)) as r:
                    tok = await r.json()
                async with s.get("https://discord.com/api/v10/users/@me",
                                 headers={"Authorization": f"Bearer {tok.get('access_token', '')}"}) as r:
                    who = await r.json() if r.status == 200 else {}
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            log.exception("hq: Discord login failed")
            who = {}
        uid = int(who["id"]) if str(who.get("id", "")).isdigit() else None
        if not uid:
            return self.login_page("Discord didn't let that login through. Try again, or type /hq in Discord for a code.")
        g = self.guild()
        m = g.get_member(uid) if g else None
        if not m or not (crew.is_staff(m) or any(r.name == "Verified" for r in m.roles)):
            return self.login_page("That Discord account isn't a verified member of DPGS.")
        if not allowed(m):
            return self.login_page("DPGS HQ is for the crew. Pass your tryout to get in: hop in Main VC and ask staff."
                                   if access() == "on" else "DPGS HQ isn't open yet. Coming soon.")
        log.info("hq: %s logged in with Discord", m)
        return self.session(uid, nxt)

    def login_page(self, note: str = "", nxt: str = "/") -> web.Response:
        g = self.guild()
        body = f"""<div class="loginwrap">
<div class="grow">
  <img src="/static/icon.png" style="width:112px;height:112px;border-radius:50%">
  <div><div style="font-size:34px;font-weight:800;letter-spacing:-.02em">DPGS <span style="color:var(--acc)">HQ</span></div>
  <div class="t2" style="margin-top:8px;font-size:16px">The DPGS crew hub.</div></div>
  <div class="card" style="width:100%;padding:4px 16px">
    <div class="feat"><div class="iconbox">{ic("user")}</div><div><div class="nm">Your rider card</div><div class="t2 sm">Level, badge, crew rank and plate</div></div></div>
    <div class="feat"><div class="iconbox">{ic("trophy")}</div><div><div class="nm">Weekly leaderboard</div><div class="t2 sm">See where you rank this week</div></div></div>
    <div class="feat"><div class="iconbox">{ic("mic")}</div><div><div class="nm">Who's in voice, live</div><div class="t2 sm">Jump in when the crew's on</div></div></div>
  </div>
</div>
{f'<div class="card pad t2 sm" style="margin-bottom:14px;text-align:center">{esc(note)}</div>' if note else ''}
<a class="btn" style="width:100%;height:52px;background:#5865f2;font-size:16px" href="/auth/discord?next={esc(quote(nxt, safe='/?=&'))}">Log in with Discord</a>
<div class="t3 sm" style="text-align:center;margin-top:12px">One tap, then Authorise. For the DPGS crew.</div>
<div class="or">iPhone home-screen app? Type /hq in Discord, then enter the code</div>
<form method="post" action="/login" style="display:flex;flex-direction:column;gap:10px">
  <input class="code" name="code" maxlength="6" autocomplete="one-time-code" autocapitalize="characters" placeholder="Code from /hq">
  <button class="btn sec" style="height:48px">Log in</button>
</form>
</div>"""
        og = "hqog=1" in nxt   # link preview: only on the test link until Shane's go (16 Dec)
        meta = ('<meta property="og:type" content="website"><meta property="og:site_name" content="DPGS HQ">'
                '<meta property="og:title" content="DPGS HQ">'
                '<meta property="og:description" content="The DPGS crew hub: ranks, plates, clips and who\'s in voice.">'
                f'<meta property="og:image" content="{base_url()}/static/icon-192.png"><meta name="theme-color" content="#0a0a0d">') if og else ""
        return self.html("DPGS HQ", body, bare=True, meta=meta, full_title=og)

    async def next_toggle(self, request):
        """Shane only: /next?on=1 shows him the polish preview in the real app, /next?on=0 back to what everyone sees."""
        if request["m"].id != SHANE:
            raise web.HTTPFound("/")
        r = web.HTTPFound("/me")
        r.set_cookie("hq_next", "1" if request.query.get("on", "1") == "1" else "0", max_age=30 * 86400, secure=True, httponly=True, samesite="Lax")
        raise r

    # --- shared bits -----------------------------------------------------------------------------------------------
    def html(self, title: str, body: str, bare: bool = False, cls: str = "", meta: str = "", full_title: bool = False) -> web.Response:
        doc = (f'<!doctype html><html lang="en"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
               f'initial-scale=1,viewport-fit=cover">{meta or '<meta name="theme-color" content="#0a0a0d">'}<title>{esc(title) if full_title else f"{esc(title)} · DPGS HQ"}</title>'
               f'<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/static/favicon-48.png">'
               f'<link rel="apple-touch-icon" href="/static/apple-touch-icon.png"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes">'
               f'<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent"><meta name="apple-mobile-web-app-title" content="DPGS HQ">'
               f'<link rel="preload" href="/static/Inter-latin.woff2" as="font" type="font/woff2" crossorigin>'
               f'<link rel="stylesheet" href="/static/app.css?v={VERSION}"><script src="/static/app.js?v={VERSION}" defer></script>'
               f'<script type="speculationrules">{SPECULATION}</script>'
               f'</head><body class="{"" if bare else "app"}">{body}</body></html>')
        return web.Response(text=doc, content_type="text/html", headers={"Cache-Control": "no-store"})

    def page(self, request, tab: str, title: str, body: str, sub: str = "", upd: bool = False, back: str | None = None):
        me = request["m"]
        tabs = [("/", "home", "Home"), ("/clips", "film", "Clips"), ("/ranks", "trophy", "Ranks"), ("/crew", "users", "Crew"), ("/me", "user", "Me")]
        if app_staff(me):
            tabs.append(("/staff", "shield", "Staff"))
        nav = ('<a href="/" class="side-brand"><img src="/static/icon.png"><span>DPGS <b>HQ</b></span></a>'
               + "".join(f'<a href="{h}" class="{"on" if h == tab else ""}"><span class="pill">{ic(i, 22)}</span>{l}</a>' for h, i, l in tabs)
               + f'<div class="side-me"><img src="{me.display_avatar.replace(size=64, format="png").url}" alt="">'
                 f'<div style="min-width:0"><div class="nm">{esc(clean_name(me))}</div><a href="/logout">Log out</a></div></div>')
        head = (f'<a class="backbar" href="{back[0]}">{ic("back")}{esc(back[1])}</a>' if back else
                f'<div class="top"><img class="logo" src="/static/icon.png"><div class="brand">DPGS <b>HQ</b></div>'
                f'<a href="/me" class="r"><img class="me" src="{me.display_avatar.replace(size=64, format="png").url}"></a></div>')
        nxt = "" if me.id == SHANE and request.cookies.get("hq_next") == "0" else "next"   # polish: live for everyone 11 Dec (Shane can switch it off for himself with /next?on=0)
        return self.html(title, cls=nxt, body=f'{head}<div class="title">{esc(title)}</div>'
                                + (f'<div class="subtitle">{sub}</div>' if sub else "")
                                + (f'<div class="upd">{ic("clock", 13)}<span>Updated just now</span></div>' if upd else "")
                                + f"<main{' data-live' if upd else ''}>{body}</main><nav>{nav}</nav>")

    def lv(self):
        return self.bot.levels

    def chip(self, m) -> str:
        r = crew.rank_of(m)
        if r in RANK_LOOK:
            label, col = RANK_LOOK[r]
        elif any(crew.base(x.name) == crew.base(crew.NEW) for x in m.roles):
            label, col = "New Rider", "#a1a1aa"
        else:
            return '<span class="chip">Member</span>'
        return f'<span class="chip" style="--c:{col}"><i></i>{label}</span>'

    def badge(self, m) -> str | None:
        ids = self.lv().st.get("badge_roles", [])
        return next((r.name for r in reversed(m.roles) if r.id in ids), None)

    @staticmethod
    def av(m, s: int = 40) -> str:
        return f'<img class="av" alt="" style="width:{s}px;height:{s}px" src="{m.display_avatar.replace(size=128, format="png").url}">'

    def plate(self, m) -> str:
        return (f'<img class="plate" src="/plate/{m.id}.png?w=160" alt="">' if self.bot.plates.cached(m.id)
                else '<span class="t3 sm">No plate yet</span>')

    def humans(self):
        g = self.guild()
        return [m for m in g.members if not m.bot] if g else []

    def table(self, which: str):
        return self.lv().ranked(self.guild(), self.lv().st[which])

    # --- pages -----------------------------------------------------------------------------------------------------
    async def home(self, request):
        g, me = self.guild(), request["m"]
        verified = discord.utils.get(g.roles, name="Verified")
        vcs = [v for v in g.voice_channels if not v.name.startswith("🏍️・BLS")
               and (crew.is_staff(me) or (verified and v.permissions_for(verified).view_channel))]
        busy = [(v, [m for m in v.members if not m.bot]) for v in vcs]
        quiet = [v.name.split("・")[-1] for v, ppl in busy if not ppl]
        busy = [(v, ppl) for v, ppl in busy if ppl]
        main_vc = next((v for v in vcs if v.name.split("・")[-1] == "Main VC"), vcs[0] if vcs else None)
        if busy:
            vc_html = ""
            for v, people in busy:
                vc_html += f'<div class="vch">{ic("mic", 16)}{esc(v.name.split("・")[-1])}<span class="r">{len(people)} in</span></div>'
                vc_html += "".join(f'<a class="row" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div>'
                                   f'<div class="meta">{self.chip(m)}<span>Level {levels.level_of(self.lv().xp(m.id))[0]}</span></div></div></a>' for m in people)
            if quiet:
                vc_html += f'<div class="vch" style="padding-bottom:14px">{ic("mic", 16)}<span class="t3">{esc(quiet[0] + " is empty" if len(quiet) == 1 else ", ".join(quiet[:-1]) + " and " + quiet[-1] + " are empty")}</span></div>'
            voice = f'<div class="card list">{vc_html}</div>'
        else:
            join = (f'<a class="btn sm sec r" href="https://discord.com/channels/{g.id}/{main_vc.id}">{ic("mic", 16)}Join Main VC</a>' if main_vc else "")
            voice = (f'<div class="card empty vcempty" style="align-items:center"><div class="iconbox">{ic("mic")}</div><div style="flex:1;min-width:0">'
                     f'<div class="nm">Nobody\'s in voice</div><div class="t2 sm">Be the first in, the crew will follow</div></div>{join}</div>')
        events = sorted([e for e in g.scheduled_events if e.status in (discord.EventStatus.scheduled, discord.EventStatus.active)],
                        key=lambda e: e.start_time)
        if events:
            e = events[0]
            ride = (f'<a class="card empty" href="https://discord.com/events/{g.id}/{e.id}"><div class="iconbox">{ic("cal")}</div><div style="flex:1">'
                    f'<div class="nm">{esc(e.name)}</div><div class="t2 sm">{"Happening now" if e.status == discord.EventStatus.active else tlocal(e.start_time)}'
                    f' · {e.user_count or 0} interested</div></div><span class="ibtn">Interested</span></a>')
        else:
            ride = (f'<div class="card empty"><div class="iconbox">{ic("cal")}</div><div><div class="nm">No rides planned yet</div>'
                    '<div class="t2 sm" style="margin-top:2px">Planned rides appear here with a reminder. Turn on Rideouts pings so you never miss one.</div></div></div>')
        top3 = "".join(f'<a class="row" href="/u/{m.id}"><span class="pos p{n}">{n}</span>{self.av(m, 32)}<div class="nm">{esc(clean_name(m))}</div>'
                       f'<div class="r xp">{x:,}<span>XP</span></div></a>' for n, (m, x) in enumerate(self.table("week")[:3], 1))
        bls = self.bot.blscount.last
        h = dt.datetime.now(levels.UK).hour
        greet = "Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 18 else "Good evening"
        body = f"""{INSTALL}{SAMTIP}
<div class="card pad row"><div><div class="lbl">Playing BLS right now</div><div class="stat">{f"{bls:,}" if bls is not None else "–"}</div></div>
  <a class="btn sm sec r" href="https://www.roblox.com/games/114502773150473">{ic("play", 16)}Play BLS</a></div>
<section><div class="sh"><h3>In voice</h3><span class="live"><i></i>Live</span></div>{voice}</section>
<section><div class="sh"><h3>Next rideout</h3></div>{ride}</section>
{self.clip_section(await self.clips(), 4)}
<section><div class="sh"><h3>Top this week</h3><a href="/ranks">Leaderboard{ic("chev", 16)}</a></div><div class="card list">{top3 or '<div class="row t2">No XP yet this week</div>'}</div></section>"""
        return self.page(request, "/", "Home", body, sub=f'<span id="greet" data-n="{esc(clean_name(me))}">{greet}, {esc(clean_name(me))}</span>', upd=True)

    def stats_tiles(self, m) -> str:
        wk = self.table("week")
        al = self.table("xp")
        wpos = next((k for k, (x, _) in enumerate(wk, 1) if x.id == m.id), None)
        apos = next((k for k, (x, _) in enumerate(al, 1) if x.id == m.id), None)
        return (f'<div class="grid2"><div class="card pad"><div class="lbl">This week</div><div class="stat">{self.lv().st["week"].get(str(m.id), 0):,}</div>'
                f'<div class="t3 sm">XP{f" · #{wpos} in DPGS" if wpos else ""}</div></div>'
                f'<div class="card pad"><div class="lbl">All time</div><div class="stat">{self.lv().xp(m.id):,}</div>'
                f'<div class="t3 sm">XP{f" · #{apos} in DPGS" if apos else ""}</div></div></div>')

    def sub_line(self, m) -> str:
        b = self.badge(m)
        return f'{self.chip(m)}<span>Level {levels.level_of(self.lv().xp(m.id))[0]} · {esc(levels.bare(b)) if b else "No badge yet"}</span>'

    async def me(self, request):
        m = request["m"]
        lv, into, need = levels.level_of(self.lv().xp(m.id))
        nxt = next(((l, n) for l, n in levels.badges() if l > lv), None)
        body = f"""
<a class="card hero zoom" style="overflow:hidden;padding:0" href="/card/{m.id}.png?w=1400"><img class="cardimg" src="/card/{m.id}.png" alt="Rider card"></a>
<div class="grid2 hero"><button class="btn" data-act="share" data-url="/card/{m.id}.png?w=1400&amp;fmt=png">{ic("share", 18)}Share card</button>
  <a class="btn sec" href="/plate">{ic("pen", 18)}{"Edit plate" if self.bot.plates.rec(m.id) else "Make your plate"}</a></div>
<section><div class="sh"><h3>Progress</h3></div><div class="card pad">
  <div class="row"><div class="nm">Level {lv}</div><div class="r t2 sm">{need - into:,} XP to level {lv + 1}</div></div>
  <div class="bar" style="margin:12px 0 16px"><i style="width:{int(100 * into / need) if need else 0}%"></i></div>
  <div class="row"><div class="iconbox">{nxt[1].split(" ")[0] if nxt else "🐐"}</div><div><div class="nm">{esc(levels.bare(nxt[1])) if nxt else "Every badge earned"}</div>
  <div class="t2 sm">{f"Next badge at level {nxt[0]}" if nxt else "Top of the ladder"}</div></div></div></div></section>
{self.stats_tiles(m)}
<section><div class="sh"><h3>Notifications</h3></div><div class="card pad" id="push" data-key="{self.push.public}">
  <div class="row"><div class="iconbox">{ic("bell")}</div><div style="flex:1;min-width:0"><div class="nm">On this device</div><div class="t2 sm" id="push-state">Checking…</div></div>
    <button class="btn sm hide" id="push-on" data-act="push">Turn on</button></div>
  <div id="push-opts" class="hide" style="margin-top:6px">{"".join(f'<label class="sw"><div><div class="nm" style="font-size:14px">{lab}</div></div><input type="checkbox" value="{k}" aria-label="{lab}"></label>' for k, lab in hqpush.TOPICS.items())}
    <button class="btn sm sec" data-act="pushtest" style="margin-top:12px;width:100%">{ic("bell", 16)}Send me a test</button></div>
</div></section>
{INSTALL}
<div class="t3 sm phone-only" style="text-align:center"><a href="/logout" style="display:inline-block;padding:12px 20px">Log out</a></div>"""
        return self.page(request, "/me", "Your profile", body, sub=self.sub_line(m))

    async def ranks(self, request):
        me, all_time = request["m"], request.query.get("all") == "1"
        rows = self.table("xp" if all_time else "week")
        html_rows = "".join(
            f'<a class="row{" you" if m.id == me.id else ""}" href="/u/{m.id}"><span class="pos{" p" + str(n) if n <= 3 else ""}">{n}</span>{self.av(m, 36)}'
            f'<div><div class="nm">{esc(clean_name(m))}</div><div class="meta">Level {levels.level_of(self.lv().xp(m.id))[0]} · '
            f'{esc(levels.bare(self.badge(m))) if self.badge(m) else "No badge yet"}</div></div><div class="r xp">{x:,}<span>XP</span></div></a>'
            for n, (m, x) in enumerate(rows[:10], 1))
        pos = next((k for k, (x, _) in enumerate(rows, 1) if x.id == me.id), None)
        body = f"""<div class="seg">{seg_pill(2, 1 if all_time else 0)}<a href="/ranks" class="{"" if all_time else "on"}">This week</a><a href="/ranks?all=1" class="{"on" if all_time else ""}">All time</a></div>
<div class="card list">{html_rows or '<div class="row t2">No XP yet</div>'}</div>
<div class="t3 sm" style="text-align:center">{"" if all_time else "Resets Sundays at 7pm · "}{f"You're #{pos}" if pos else "Earn some XP to get on the board"}</div>"""
        return self.page(request, "/ranks", "Leaderboard", body, sub="Chat, voice and clips in #media all earn XP")

    async def crew(self, request):
        everyone = request.query.get("all") == "1"
        people = self.humans()
        xp = self.lv().xp
        if everyone:
            rows = "".join(f'<a class="row" data-name="{esc(sort_key(clean_name(m)) + " " + sort_key(m.name))}" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div>'
                           f'<div class="meta">{self.chip(m)}<span>Level {levels.level_of(xp(m.id))[0]}</span></div></div><div class="r">{self.plate(m)}</div></a>'
                           for m in sorted(people, key=lambda m: sort_key(clean_name(m))))
            groups = f'<div class="card list">{rows}</div>'
        else:
            groups = ""
            for title, key in (("Elite Riders", crew.ELITE), ("Certi Riders", crew.CERTI), ("Prospects", crew.PROSPECT)):
                ms = sorted([m for m in people if crew.rank_of(m) == key], key=lambda m: -xp(m.id))
                rows = "".join(f'<a class="row" data-name="{esc(sort_key(clean_name(m)) + " " + sort_key(m.name))}" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div>'
                               f'<div class="meta">Level {levels.level_of(xp(m.id))[0]}{" · " + esc(t.name.replace("📅", "").strip()) if (t := next((r for r in m.roles if r.name.startswith("📅")), None)) else ""}</div></div>'
                               f'<div class="r">{self.plate(m)}</div></a>' for m in ms)
                groups += (f'<section><div class="sh"><h3><span style="width:8px;height:8px;border-radius:50%;background:{RANK_LOOK[key][1]}"></span>'
                           f'{title} · {len(ms)}</h3></div><div class="card list">{rows or "<div class=row><span class=t3>Nobody yet</span></div>"}</div></section>')
        n_crew = sum(1 for m in people if crew.rank_of(m))
        body = (f'<label class="search">{ic("search", 18)}<input id="q" type="search" placeholder="Search the crew" autocomplete="off" enterkeyhint="search" aria-label="Search the crew"></label>'
                f'<div class="seg">{seg_pill(2, 1 if everyone else 0)}<a href="/crew" class="{"" if everyone else "on"}">Crew</a><a href="/crew?all=1" class="{"on" if everyone else ""}">Everyone</a></div>{groups}'
                '<div id="q-none" class="card empty hide"><div class="iconbox">' + ic("search") + '</div><div><div class="nm">Nobody called “<b></b>”</div>'
                f'<div class="t2 sm" style="margin-top:2px">{"Try Everyone, they might not be in the crew yet." if not everyone else "Check the spelling, or they might have left."}</div></div></div>')
        return self.page(request, "/crew", "The crew", body, sub=f"{n_crew} riders in the crew · {len(people)} in the server")

    async def profile(self, request):
        me, g = request["m"], self.guild()
        try:
            m = g.get_member(int(request.match_info["uid"]))
        except ValueError:
            m = None
        if not m or m.bot:
            raise web.HTTPFound("/crew")
        if m.id == me.id:
            raise web.HTTPFound("/me")
        body = (f'<a class="card hero zoom" style="overflow:hidden;padding:0" href="/card/{m.id}.png?w=1400"><img class="cardimg" src="/card/{m.id}.png" alt="Rider card"></a>'
                f'<a class="btn sec hero" href="https://discord.com/users/{m.id}">{ic("send", 18)}Open in Discord</a>'
                + self.stats_tiles(m)
                + (f'<section><div class="sh"><h3>Plate</h3></div><a class="card pad hero zoom" href="/plate/{m.id}.png?w=1400"><img class="plateimg" src="/plate/{m.id}.png" alt="Plate"></a></section>'
                   if self.bot.plates.cached(m.id) else ""))
        if app_staff(me):
            cur = crew.rank_of(m)
            opts = [("Not in crew", "none", None, "#a1a1aa"), ("Prospect", "prospect", crew.PROSPECT, "#beff0c"),
                    ("Certi", "certi", crew.CERTI, "#3da9ff"), ("Elite", "elite", crew.ELITE, "#ff999e")]
            btns = "".join(act("/api/rank", {"uid": str(m.id), "rank": v}, lab, cls="on" if key == cur else "",
                               confirm=f"Make {clean_name(m)} {lab}?", attrs=f' style="--c:{c}"')
                           for lab, v, key, c in opts)
            since = self.bot.crew.st["since"].get(str(m.id))
            tenure = next((r.name.replace("📅", "").strip() for r in m.roles if r.name.startswith("📅")), None)
            temp = self.bot.tempstaff.st.get(str(m.id))
            body += f"""<section><div class="sh"><h3>Staff controls</h3><span class="t3 sm">Only staff see this</span></div>
<div class="card pad" style="display:flex;flex-direction:column;gap:14px">
  <div><div class="lbl" style="margin-bottom:8px">Crew rank</div><div class="opt">{btns}</div></div>
  <div class="row ctl"><div><div class="lbl">Time in the crew</div><div class="nm">{esc(tenure or ("Under a month" if cur else "Not in the crew"))}</div>
    <div class="t3 sm">{f"Since {dt.datetime.fromtimestamp(since, levels.UK):%-d %b %Y}" if since else "From their Discord join date"}</div></div>
    <div class="r row" style="gap:6px"><input type="date" id="since" value="{dt.datetime.fromtimestamp(since, levels.UK).date() if since else (m.joined_at.astimezone(levels.UK).date() if m.joined_at else "")}" max="{dt.datetime.now(levels.UK).date()}">{act("/api/since", {"uid": str(m.id)}, "Set", read={"date": "since"})}</div></div>
  <div class="row ctl"><div><div class="lbl">Temp Staff</div><div class="nm">{f"Until {tlocal(temp)}" if temp else "Not temp staff"}</div></div>
    <div class="r row" style="gap:6px"><input type="number" id="days" min="1" max="30" value="3" aria-label="Days"><span class="t3 sm">days</span>{act("/api/temp", {"uid": str(m.id)}, ic("key", 14) + "Give", confirm=f"Make {clean_name(m)} Temp Staff?", read={"days": "days"})}</div></div>
  <div class="t3 sm">Every change is logged in #staff-log with your name.</div>
</div></section>"""
        return self.page(request, "/crew", clean_name(m), body, sub=self.sub_line(m), back=("/crew", "Crew"))

    async def staff(self, request):
        me = request["m"]
        if not app_staff(me):
            raise web.HTTPFound("/")
        people, now = self.humans(), time.time()
        cc = self.bot.crew.st.get("count") or 0
        newr = [m for m in people if any(crew.base(r.name) == crew.base(crew.NEW) for r in m.roles) and not crew.rank_of(m)]
        seen = getattr(self.bot, "seen", {})
        since = getattr(self.bot, "since", None)
        quiet = [m for m in people if not seen.get(m.id) or now - seen[m.id].timestamp() > 14 * 86400]
        never = [m for m in quiet if not seen.get(m.id)]
        dated = sorted([m for m in quiet if seen.get(m.id)], key=lambda m: seen[m.id])
        nudge = lambda m: (f'<span class="t3 sm r">Nudged</span>' if now - self.nudged.get(m.id, 0) < NUDGE_DAYS * 86400 else
                           act("/api/nudge", {"uid": str(m.id)}, ic("send", 14) + "Nudge", cls="ibtn r", confirm=f"Send {clean_name(m)} a friendly DM?"))
        qrows = "".join(f'<div class="row"><a class="row" style="flex:1;min-width:0;align-self:stretch" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div><div class="meta">{self.chip(m)}'
                        f'{f"<span>{int((now - seen[m.id].timestamp()) // 86400)} days</span>" if seen.get(m.id) else ""}</div></div></a>{nudge(m)}</div>'
                        for m in dated + never)
        tryouts = "".join(f'<a class="row" href="/u/{m.id}">{self.av(m, 36)}<div class="nm">{esc(clean_name(m))}</div><span class="ibtn r">Crew rank</span></a>' for m in newr)
        import nightwatch
        nw = nightwatch.mode()
        nw_text = {"on": ("Live", "#34d399", "Watching while no staff are around."), "shane": ("Dry run", "#ff2d6f", "Watching, changing nothing yet.")}.get(nw, ("Off", "#71717a", "Not running."))
        body = f"""
<div class="card pad"><div class="row"><div><div class="lbl">In-game crew</div><div class="stat">{cc}<span class="t3" style="font-size:18px;font-weight:600"> / 50</span></div></div>
  <div class="r row" style="gap:8px">{act("/api/count", {"delta": -1}, ic("minus", 16), attrs=' aria-label="One fewer in the in-game crew"')}{act("/api/count", {"delta": 1}, ic("plus", 16), attrs=' aria-label="One more in the in-game crew"')}</div></div>
  <div class="bar crewbar" style="margin-top:14px"><i style="width:{min(100, cc * 2)}%;background:#f5a524"></i></div>
  <div class="t3 sm" style="margin-top:8px">{max(0, 50 - cc)} spots left · goes up by itself when someone passes a tryout</div></div>
<section><div class="sh"><h3>Tryouts to do</h3>{f'<span class="chip" style="--c:#f5a524">{len(newr)} waiting</span>' if newr else ''}</div>
{f'<div class="card list">{tryouts}</div>' if tryouts else '<div class="card empty"><div class="iconbox">' + ic("users") + '</div><div><div class="nm">Nobody waiting</div><div class="t2 sm" style="margin-top:2px">New members show up here when they verify.</div></div></div>'}</section>
<section><div class="sh"><h3>Night watch</h3></div><div class="card empty"><div class="iconbox">{ic("moon")}</div><div style="flex:1">
  <div class="row"><div class="nm"><span class="nwdot" style="background:{nw_text[1]}"></span>{nw_text[0]}</div><span class="chip r nwchip" style="--c:{nw_text[1]}"><i></i>{nw_text[0]}</span></div>
  <div class="t2 sm" style="margin-top:2px">{nw_text[2]} Alerts go to Shane's DMs and show here{", with Ban, Kick, Time out and Let off" if me.id == SHANE else ""}.</div>
  {"" if self.bot.nightwatch.st.get("inbox") else '<div class="t3 sm nwin">Nothing flagged yet. Alerts from the watch and /report land here.</div>'}</div></div>
{self.inbox(me)}</section>
<a class="card empty" href="/staff/log" style="align-items:center"><div class="iconbox">{ic("shield")}</div><div style="flex:1;min-width:0"><div class="nm">Mod log</div>
  <div class="t2 sm" style="margin-top:2px">Staff actions, deleted messages, leaves&nbsp;· searchable</div></div>{ic("chev")}</a>
<section><div class="sh"><h3>Quiet members · {len(quiet)}</h3></div>
<div class="t2 sm" style="padding:0 4px">{f"{len(never)} not seen since tracking began on {since:%-d %b}. " if never and since else ""}Nudge sends them a friendly DM (once a week each).</div>
<div class="card list">{qrows or '<div class="row t2">Everyone has been around lately</div>'}</div></section>"""
        return self.page(request, "/staff", "Staff", body, sub="Only staff see this tab", upd=True)

    # --- night watch inbox (Staff) ---------------------------------------------------------------------------------
    def inbox(self, me) -> str:
        items = list(reversed(self.bot.nightwatch.st.get("inbox", [])))[:15]
        if not items:
            return '<div class="t3 sm nwout" style="padding:0 4px">Nothing flagged yet. Alerts from the watch and /report land here.</div>'
        g = self.guild()
        rows = ""
        for it in items:
            who = g.get_member(it["uid"]) if it.get("uid") else None
            when = dt.datetime.fromtimestamp(it["t"], levels.UK)
            ago = "Today" if when.date() == dt.datetime.now(levels.UK).date() else f"{when:%a %-d %b}"
            btns = ""
            if it.get("done"):
                btns = f'<span class="chip" style="--c:#34d399">{esc(it["done"].replace("**", ""))}</span>'
            elif it.get("uid") and me.id == SHANE:
                name = clean_name(who) if who else "them"
                btns = "".join(act("/api/watch", {"uid": str(it["uid"]), "do": k}, lab, cls="ibtn", confirm=f"{lab}: {name}?")
                               for k, lab in (("ban", "Ban"), ("kick", "Kick"), ("mute", "Time out 1 day"), ("off", "Let off")))
            rows += (f'<div class="row">{self.av(who, 32) if who else "<div class=iconbox style=width:32px;height:32px>" + ic("moon", 16) + "</div>"}'
                     f'<div style="flex:1;min-width:0"><div class="t3 sm">{ago} · {tlocal(when, 'time')}</div>'
                     f'<div class="txt">{esc(discord_plain(it["text"], g))}</div>{f"<div class=acts>{btns}</div>" if btns else ""}</div></div>')
        return f'<div class="card list inbox">{rows}</div>'

    async def warm_caches(self):
        try:
            await self.clips()
            await self.cached("modlog", 60, self._modlog_rows)
            # every crew/staff rider card, 4 at a time: after the 6pm launch restart ~40 people open Me at once, and drawing
            # them all cold took ~15 s each (load test 11 Dec); warmed, Me is instant
            g, sem = self.guild(), asyncio.Semaphore(4)
            async def one(m):
                async with sem:
                    if m.id not in self.warming and m.id not in self.cards:
                        await self.warm_card(m)
            t0 = time.time()
            people = [m for m in g.members if not m.bot and (crew.rank_of(m) or crew.is_staff(m))]
            await asyncio.gather(*(one(m) for m in people))
            log.info("hq: %d rider cards ready in %.0f s", len(people), time.time() - t0)
        except Exception:
            log.exception("hq: warming caches failed")

    async def cached(self, key: str, ttl: float, fn):
        """Stale-while-revalidate: give the saved copy straight away and refresh it in the background once it's older than
        ttl, so no visitor waits on Discord. Only the very first call (after a restart) waits."""
        now, hit = time.time(), self.swr_store.get(key)
        if hit and now - hit[0] < ttl:
            return hit[1]
        if hit:
            if key not in self.swr_busy:
                self.swr_busy.add(key)
                async def refresh():
                    try:
                        self.swr_store[key] = (time.time(), await fn())
                    except Exception:
                        log.exception("hq: refreshing %s failed", key)
                    finally:
                        self.swr_busy.discard(key)
                asyncio.create_task(refresh())
            return hit[1]
        val = await fn()
        self.swr_store[key] = (time.time(), val)
        return val

    # --- mod log (Staff) ----------------------------------------------------------------------------------------------
    async def modlog_page(self, request):
        """#staff-log › Mod log in the app: the last 200 entries, newest first, searchable (same box as Crew)."""
        me = request["m"]
        if not app_staff(me):
            raise web.HTTPFound("/")
        rows = await self.cached("modlog", 60, self._modlog_rows)
        body = (f'<label class="search">{ic("search", 18)}<input id="q" type="search" placeholder="Search: a name, ban, crew rank…" autocomplete="off" enterkeyhint="search" aria-label="Search the mod log"></label>'
                + '<div class="fchips chips" role="group" aria-label="Show">' + "".join(
                    f'<label><input type="radio" name="kind" value="{k}"{" checked" if not k else ""}><span>{lab}</span></label>'
                    for k, lab in (("", "All"), ("staff", "Staff"), ("del", "Deleted"), ("edit", "Edited"), ("join", "Leaves"), ("nick", "Names"))) + "</div>"
                + (f'<div class="card list inbox modlog">{rows}</div>' if rows else
                   '<div class="card empty"><div class="iconbox">' + ic("shield") + '</div><div><div class="nm">Nothing logged yet</div></div></div>')
                + '<div id="q-none" class="card empty hide"><div class="iconbox">' + ic("search") + '</div><div><div class="nm">Nothing matches “<b></b>”</div>'
                  '<div class="t2 sm" style="margin-top:2px">Only the last 200 entries are here. Older ones are in #staff-log › Mod log.</div></div></div>')
        return self.page(request, "/staff", "Mod log", body, sub="Staff actions, deleted and edited messages, joins and leaves · the last 200", back=("/staff", "Staff"))

    async def _modlog_rows(self) -> str:
        g = self.guild()
        th = await stafflog.target(self.bot, g, "mod")
        rows, days = "", None
        if th:
            try:
                async for msg in th.history(limit=200):
                    text = msg.content or ""
                    for e in msg.embeds:
                        text += "\n" + "\n".join(x for x in (e.title, e.description) if x)
                        text += "".join(f"\n{f.name}: {f.value}" for f in e.fields)
                    text = discord_plain(text.strip(), g)
                    text = re.sub(r"\s*·\s*\d{17,20}\b|\b\d{17,20}\s*·\s*|\(?\b\d{17,20}\b\)?", "", text)   # raw Discord ids
                    text = re.sub(r"(^|:\s)\s*>{1,3}\s?", r"\1", text, flags=re.M).strip()          # quote marks
                    if not text:
                        continue
                    head, _, rest = text.partition("\n")
                    when = msg.created_at.astimezone(levels.UK)
                    day = "Today" if when.date() == dt.datetime.now(levels.UK).date() else f"{when:%A %-d %b}"
                    if day != days:
                        rows += f'<div class="vch" data-day>{esc(day)}</div>'
                        days = day
                    who = "" if msg.author.bot else f'{esc(clean_name(msg.author))} · '
                    low = head.lower()
                    kind = ("del" if "deleted" in low else "edit" if "edited" in low else "nick" if "nickname" in low
                            else "join" if any(w in low for w in ("left", "joined", "join", "leave")) else "staff")
                    em, title = (re.match(r"^([^\w\s@#(]+)\s*(.*)$", head) or re.match(r"^()(.*)$", head)).groups()
                    icon = ("trash" if kind == "del" else "pen" if kind == "edit" else "user" if kind == "nick"
                            else ("out" if any(w in low for w in ("left", "leave")) else "users") if kind == "join" else "shield")
                    body_html = re.sub(r"(?m)^([A-Z][A-Za-z ]{0,18}):(?=\s)", r'<span class="k">\1:</span>', esc(rest))
                    rows += (f'<div class="row" data-kind="{kind}" data-name="{esc(sort_key(text))}"><div style="min-width:0;flex:1">'
                             f'<div class="row" style="gap:8px"><div class="nm" style="font-size:14px"><span class="mlic">{ic(icon, 16)}</span><span class="mlem">{esc(em)} </span>{esc(title)}</div><div class="r t3 sm" style="white-space:nowrap">{who}{tlocal(when, 'time')}</div></div>'
                             f'{f"<div class=\'txt t2\' style=\'margin-top:2px\'>{body_html}</div>" if rest else ""}</div></div>')
            except discord.HTTPException as e:
                log.warning("hq: couldn't read the mod log: %s", e)
        return rows


    # --- clips from #media --------------------------------------------------------------------------------------------
    async def clips(self) -> list[dict]:
        """The newest photos, videos and clip links in #media (refreshed in the background every 3 min; Discord's file
        links are signed for a day)."""
        return await self.cached("clips", 180, self._read_clips)

    async def _read_clips(self) -> list[dict]:
        g = self.guild()
        ch = next((c for c in g.text_channels if c.name.split("・")[-1] == "media"), None) if g else None
        out = []
        if ch:
            import media
            try:
                async for msg in ch.history(limit=120):
                    if msg.author.bot or msg.webhook_id or len(out) >= 24:
                        continue
                    fires = sum(r.count for r in msg.reactions)
                    cap = discord_plain(re.sub(r"https?://\S+", "", msg.content or ""), g).strip()
                    base = {"by": msg.author, "t": msg.created_at, "cap": cap[:140], "fires": fires, "jump": msg.jump_url}
                    a = next((a for a in msg.attachments if (a.content_type or "").startswith(("image/", "video/"))), None)
                    if a and a.content_type.startswith("video/"):
                        out.append({**base, "kind": "video", "src": a.url, "thumb": a.proxy_url + ("&" if "?" in a.proxy_url else "?") + "format=webp&width=480&height=600"})
                    elif a:
                        w, h = a.width or 480, a.height or 600
                        out.append({**base, "kind": "image", "src": a.url,
                                    "thumb": a.proxy_url + ("&" if "?" in a.proxy_url else "?") + f"format=webp&width=480&height={max(1, round(h * 480 / w))}"})
                    else:
                        url = next((u for u in re.findall(r"https?://\S+", msg.content or "") if any(d in u for d in media.CLIPS)), None)
                        if url:
                            e = next((e for e in msg.embeds if e.thumbnail and e.thumbnail.proxy_url), None)
                            site = next(d for d in media.CLIPS if d in url).split(".")[0].replace("youtu", "youtube").replace("youtubebe", "youtube").title()
                            out.append({**base, "kind": "link", "src": url, "thumb": e.thumbnail.proxy_url if e else None,
                                        "site": {"Youtube": "YouTube", "Tiktok": "TikTok"}.get(site, site)})
            except discord.HTTPException as e:
                log.warning("hq: couldn't read #media: %s", e)
        return out

    def clip_tiles(self, items, row: bool = False) -> str:
        tiles = ""
        for c in items:
            ago = ago_text(c["t"])
            if c["kind"] == "link":
                inner = (f'<img src="{esc(c["thumb"])}" alt="" loading="lazy">' if c["thumb"] else
                         f'<img class="sitebg" src="{esc(c["by"].display_avatar.replace(size=128, format="webp").url)}" alt="" loading="lazy"><span class="site"><span class="playc">{ic("play", 22)}</span><b>{esc(c["site"])}</b><span class="t3 sm">Tap to watch</span></span>')
                media_html = f'<a class="media" href="{esc(c["src"])}" target="_blank" rel="noopener">{inner}{f'<span class="badge">{ic("play", 12)}{esc(c["site"])}</span>' if c["thumb"] else ""}</a>'
            elif c["kind"] == "video":
                media_html = (f'<a class="media" href="{esc(c["jump"])}" data-video="{esc(c["src"])}"><img src="{esc(c["thumb"])}" alt="" loading="lazy">'
                              f'<span class="badge">{ic("play", 12)}Video</span></a>')
            else:
                media_html = f'<a class="media zoom" href="{esc(c["src"])}"><img src="{esc(c["thumb"])}" alt="{esc(c["cap"])}" loading="lazy"></a>'
            tiles += (f'<div class="tile" data-kind="{c["kind"]}">{media_html}<div class="by">{self.av(c["by"], 20)}<span class="nm">{esc(clean_name(c["by"]))}</span>'
                      f'<span class="r t3" style="white-space:nowrap">{f"🔥 {c['fires']} · " if c["fires"] else ""}{ago}</span></div>'
                      f'<div class="cap">{esc(c["cap"]) or "&nbsp;"}</div></div>')
        return f'<div class="clips{" swipe" if row else ""}">{tiles}</div>'

    def clip_section(self, items, n: int) -> str:
        if not items:
            return ""
        return (f'<section><div class="sh"><h3>Latest clips</h3><a href="/clips">All clips{ic("chev", 16)}</a></div>'
                f'{self.clip_tiles(items[:n], row=True)}</section>')

    async def clips_page(self, request):
        f = request.query.get("f", "")
        f = f if f in ("video", "image", "link") else ""
        items = [c for c in await self.clips() if not f or c["kind"] == f]
        g = self.guild()
        ch = next((c for c in g.text_channels if c.name.split("・")[-1] == "media"), None)
        post = f'<a class="btn sec" href="https://discord.com/channels/{g.id}/{ch.id}">{ic("film", 18)}Post yours in #media</a>' if ch else ""
        seg = '<div class="seg">' + seg_pill(4, ("", "video", "image", "link").index(f)) + "".join(f'<a href="/clips{"?f=" + k if k else ""}" class="{"on" if f == k else ""}">{lab}</a>'
                                            for k, lab in (("", "All"), ("video", "Videos"), ("image", "Photos"), ("link", "Links"))) + "</div>"
        body = seg + (self.clip_tiles(items) if items else
                f'<div class="card empty"><div class="iconbox">{ic("film")}</div><div><div class="nm">No clips yet</div>'
                f'<div class="t2 sm" style="margin-top:2px">{"Nothing like that in the latest posts." if f else "Photos, videos and clip links posted in #media show up here."}</div></div></div>') + post
        return self.page(request, "/clips", "Clips", body, sub="The latest from #media · posting earns XP")

    # --- plate maker --------------------------------------------------------------------------------------------------
    def plate_rec(self, m) -> dict:
        return dict(self.bot.plates.rec(m.id) or {"text": "", "style": "classic", "font": "classic", "slogan": None, "condition": "clean"})

    def plate_opts(self, m, r: dict) -> str:
        """One fold-out per option (only one open at a time), each showing the current pick."""
        o = self.bot.plates.web_options(m, r)
        def chips(name, items, cur):
            return '<div class="chips">' + "".join(
                f'<label title="{esc(d or "")}"><input type="radio" name="{name}" value="{esc(k)}"{" checked" if k == cur else ""}><span>{esc(lab)}</span></label>'
                for k, lab, d in items) + "</div>"
        def label_of(groups, cur):
            return next((lab for items in groups for k, lab, _ in items if k == cur), "")
        def field(key, title, inner, cur, note=""):
            return (f'<details class="acc" name="pm" data-k="{key}"><summary><span class="nm">{title}</span><span class="cur">{esc(cur)}</span>{ic("chev", 16)}</summary>'
                    f'<div class="accb">{f"<div class=note>{note}</div>" if note else ""}{inner}</div></details>')
        style = "".join(f'<div class="grp">{emo} {esc(name)}</div>' + chips("style", items, r["style"]) for _, emo, name, items in o["styles"])
        letters = "".join((f'<div class="grp">{esc(n)}</div>' if len(o["letters"]) > 1 else "") + chips("letter", items, o["letter"]) for _, n, items in o["letters"])
        font = r.get("font", "classic")
        out = (field("style", "Design", style, label_of([i for *_, i in o["styles"]], r["style"]).replace(" (yours only)", "").replace(" (your role)", ""))
               + field("font", "Font", chips("font", o["fonts"], font), label_of([o["fonts"]], font))
               + field("letter", "Letters", letters, label_of([i for _, _, i in o["letters"]], o["letter"])))
        if o["slogans"]:
            cur = r.get("slogan") or o["slogans"][0]
            out += field("slogan", "Slogan", chips("slogan", [(x, x, "") for x in o["slogans"]], cur), cur.title(), "Small print at the bottom")
        if o["frames"]:
            cur = r.get("frame") or "none"
            out += field("frame", "Frame", chips("frame", o["frames"], cur), label_of([o["frames"]], cur))
        if o["stickers"]:
            cur = r.get("sticker") or "none"
            st = [(k, lab, "") for k, lab in o["stickers"]]
            out += field("sticker", "Sticker", chips("sticker", st, cur), label_of([st], cur))
        cond = r.get("condition", "clean")
        out += field("condition", "Wear", chips("condition", o["conditions"], cond), label_of([o["conditions"]], cond))
        if o["lights"]:
            cur = r.get("lights") or "off"
            out += field("lights", "Lights", chips("lights", [("on", "Lights on", ""), ("off", "Lights off", "")], cur), "Lights " + cur)
        return f'<div class="card accs">{out}</div>'

    async def plate_page(self, request):
        m, pl = request["m"], self.bot.plates
        mode = pl.access()
        if m.id != SHANE and (mode == "off" or (mode == "staff" and not pl.is_staff(m))):
            return self.page(request, "/me", "Your plate", '<div class="card empty"><div class="iconbox">' + ic("pen") + '</div><div><div class="nm">Plates aren\'t open yet</div>'
                             '<div class="t2 sm" style="margin-top:2px">Keep an eye on announcements.</div></div></div>', back=("/me", "Me"))
        if not pl.rec(m.id) and not pl.earned(m):
            return self.page(request, "/me", "Your plate", '<div class="card empty"><div class="iconbox">🪪</div><div><div class="nm">Plates are earned</div>'
                             '<div class="t2 sm" style="margin-top:2px">Pass your DPGS tryout to unlock yours: hop in Main VC and ask staff for a tryout.</div></div></div>', back=("/me", "Me"))
        imp = pl.impounded(m.id)
        if imp:
            until = dt.datetime.fromtimestamp(imp["until"], levels.UK)
            return self.page(request, "/me", "Your plate", f'<div class="card empty"><div class="iconbox">🚨</div><div><div class="nm">Your plate is impounded</div>'
                             f'<div class="t2 sm" style="margin-top:2px">You can change it after {tlocal(until)}.</div></div></div>', back=("/me", "Me"))
        r = self.plate_rec(m)
        have = bool(pl.rec(m.id))
        img = f"/plate/{m.id}.png?w=920" if have and pl.cached(m.id) else "data:,"
        locked = have and time.time() - r.get("changed", 0) < 7 * 86400
        note = (f"You can change the text once a week (next: {tlocal(r['changed'] + 7 * 86400, 'day')}). Everything else, any time."
                if locked else "One of a kind: nobody else can have the same text. You can change it once a week.")
        body = f"""<form id="pm" class="pm-top" autocomplete="off">
<div class="card pm-prev"><img id="pm-img" src="{img}" alt="Your plate"><div class="spin"></div></div>
<div class="field"><div class="lbl">Plate text</div><input type="text" id="pm-text" name="text" value="{esc(r["text"])}" maxlength="{plates.MAX_LEN}" placeholder="YOUR NAME" required>
<div class="note">{note}</div><div class="err" id="pm-err"></div></div>
<div id="pm-opts">{self.plate_opts(m, r)}</div>
<button class="btn pm-save" type="submit">Save plate</button></form>"""
        return self.page(request, "/me", "Your plate" if have else "Make your plate", body, back=("/me", "Me"))

    # --- member actions (plate maker, notifications) ----------------------------------------------------------------
    async def mapi(self, request):
        me = request["m"]
        if request.headers.get("X-HQ") != "1":
            return web.json_response({"error": "Bad request"}, status=403)
        try:
            data = await request.json()
        except ValueError:
            data = {}
        action, pl = request.match_info["action"], getattr(self.bot, "plates", None)
        if action == "clienterr":   # an error on someone's phone/PC (see JS): log it, at most 20 per member per 10 min
            q = self.__dict__.setdefault("_cerr", {}); now = time.time()
            recent = [t for t in q.get(me.id, []) if now - t < 600]
            if len(recent) >= 20:
                return web.json_response({"ok": False}, status=429)
            q[me.id] = recent + [now]
            ua = request.headers.get("User-Agent", "")
            dev = "iPhone" if "iPhone" in ua else "iPad" if "iPad" in ua else "Android" if "Android" in ua else "PC"
            f = lambda k, n: str(data.get(k, ""))[:n].replace("\n", " | ")
            log.warning("hq client error · %s · %s · %s · %s (%s:%s:%s) %s", dev, clean_name(me), f("page", 60), f("msg", 300),
                        f("src", 120).rsplit("/", 1)[-1], f("line", 8), f("col", 8), f("stack", 400))
            return web.json_response({"ok": True})
        if action == "push-sub":
            ok = self.push.add(me.id, data.get("sub") or {}, list(data.get("topics") or []), "v2" if data.get("app") == "v2" else None)
            return web.json_response({"ok": ok}, status=200 if ok else 400)
        if action == "push-test":
            ep = str(data.get("endpoint", ""))
            if self.push.topics_for(ep, me.id) is None:
                return web.json_response({"text": "Turn notifications on first"}, status=400)
            if time.time() - self.push_tested.get(me.id, 0) < 30:
                return web.json_response({"text": "Just sent one, give it a moment"}, status=429)
            self.push_tested[me.id] = time.time()
            ok = await self.push.test(ep, "🧪 DPGS HQ", "Notifications work on this device 🏍️", "/me")
            return web.json_response({"text": "Sent: it should pop up in a few seconds" if ok else "Couldn't send it. Turn notifications off and on again."},
                                     status=200 if ok else 502)
        if action == "push-topics":
            return web.json_response({"topics": self.push.topics_for(str(data.get("endpoint", "")), me.id)})
        if action in ("plate-preview", "plate-save"):
            mode = pl.access()
            if (me.id != SHANE and (mode == "off" or (mode == "staff" and not pl.is_staff(me)))) or pl.impounded(me.id):
                return web.json_response({"error": "You can't change your plate right now."}, status=403)
            old = pl.rec(me.id)
            if not old and not pl.earned(me):
                return web.json_response({"error": "Plates are earned: pass your tryout to unlock yours."}, status=403)
            base = self.plate_rec(me)
            raw = str(data.get("text", ""))[:40]
            t, why = pl.check_text(me, old, raw, when=lambda ts: dt.datetime.fromtimestamp(ts, levels.UK).strftime("%a %-d %b"))
            if action == "plate-preview":
                if not t:
                    why = why or "Type your plate text"
                # a text that can't be used is shown as the error, and the preview keeps the saved text
                r = pl.web_apply(me, {**base, "text": (base["text"] or "DPGS") if why else t}, data)
                try:
                    img = await pl.draw(me, r, preview=True)   # small WebP straight from the renderer
                except Exception:
                    log.exception("hq: plate preview failed")
                    return web.json_response({"error": "Couldn't draw that just now. Try again in a minute."}, status=502)
                return web.json_response({"img": "data:image/webp;base64," + base64.b64encode(img).decode(), "opts": self.plate_opts(me, r),
                                          "groups": __import__("hqv2").plate_groups(self, me, r), "error": why or ""})
            if why or not t:
                return web.json_response({"error": why or "Type your plate text"}, status=400)
            if me.id in pl.busy:
                return web.json_response({"error": "Still drawing your last change, give it a second."}, status=429)
            r = pl.set_text(me, old, t)
            r.update(pl.web_apply(me, r, data))
            pl.st["plates"][str(me.id)] = r
            pl.save()
            pl.busy.add(me.id)
            try:
                await pl.render(me, r)
            finally:
                pl.busy.discard(me.id)
            pl.schedule_wall(self.guild())
            self.cards.pop(me.id, None)
            self.imgs = {k: v for k, v in self.imgs.items() if k[1] != me.id}
            log.info("hq: %s saved plate %s", me, t)
            return web.json_response({"text": "Plate saved 🏍️"})
        return web.json_response({"error": "Unknown action"}, status=404)

    async def notify(self, topic: str, title: str, body: str, url: str = "/", per_user=None):
        """Web push to everyone who turned this on (only Shane can sign in while the site is private)."""
        try:
            g = self.guild()
            only = None if access() == "on" else {m.id for m in (g.members if g else []) if allowed(m)} | {SHANE}
            await self.push.send(topic, title, body, url, only=only, per_user=per_user)
        except Exception:
            log.exception("hq: push %s failed", topic)

    # --- app (installable web app) -------------------------------------------------------------------------------------
    async def manifest(self, request):
        return web.json_response(MANIFEST, content_type="application/manifest+json", headers={"Cache-Control": "public, max-age=3600"})

    async def sw(self, request):
        return web.Response(text=SW, content_type="application/javascript", headers={"Cache-Control": "no-cache"})

    async def offline(self, request):
        return self.html("Offline", f"""<div class="center-screen">
<img src="/static/icon-192.png" alt="" style="width:88px;height:88px;border-radius:50%"><div style="font-size:24px;font-weight:750">DPGS HQ can't be reached</div>
<div class="t2" style="max-width:330px">It might be restarting, which takes a few seconds. Check your connection too.</div>
<button class="btn" data-act="reload">Try again</button></div>""", bare=True)

    # --- images ------------------------------------------------------------------------------------------------------
    async def warm_card(self, m):
        self.warming.add(m.id)
        try:
            png = await self.bot.rider.card(m)
            self.cards[m.id] = (time.time(), png)
            key = ("card", m.id, self.cards[m.id][0], 1000, "WEBP")
            self.imgs = {k: v for k, v in self.imgs.items() if not (k[0] == "card" and k[1] == m.id)}
            self.imgs[key] = await asyncio.to_thread(shrink, png, 1000, "WEBP")
        except Exception:
            log.exception("hq: warming %s's card", m)
        finally:
            self.warming.discard(m.id)

    @staticmethod
    def img_args(request, default: int) -> tuple[int, str]:
        w = request.query.get("w", "")
        width = int(w) if w.isdigit() and int(w) in (160, 400, 1000, 1400) else default
        return width, ("PNG" if request.query.get("fmt") == "png" else "WEBP")

    def img_response(self, body: bytes, fmt: str, age: int) -> web.Response:
        return web.Response(body=body, content_type="image/png" if fmt == "PNG" else "image/webp",
                            headers={"Cache-Control": f"private, max-age={age}"})

    async def card_png(self, request):
        try:
            m = self.guild().get_member(int(request.match_info["uid"]))
        except ValueError:
            m = None
        if not m:
            raise web.HTTPNotFound()
        for _ in range(30):                     # already being drawn in the background: wait for it rather than draw twice
            if m.id not in self.warming:
                break
            await asyncio.sleep(0.1)
        hit = self.cards.get(m.id)
        if not hit or time.time() - hit[0] > 600:
            hit = (time.time(), await self.bot.rider.card(m))
            self.cards[m.id] = hit
        width, fmt = self.img_args(request, 1000)
        key = ("card", m.id, hit[0], width, fmt)
        if key not in self.imgs:
            self.imgs = {k: v for k, v in self.imgs.items() if not (k[0] == "card" and k[1] == m.id)}
            self.imgs[key] = await asyncio.to_thread(shrink, hit[1], width, fmt)
        return self.img_response(self.imgs[key], fmt, 300)

    async def plate_png(self, request):
        try:
            uid = int(request.match_info["uid"])
            p = self.bot.plates.cached(uid)
        except ValueError:
            p = None
        if not p:
            raise web.HTTPNotFound()
        width, fmt = self.img_args(request, 1000)
        key = ("plate", uid, p.stat().st_mtime, width, fmt)
        if key not in self.imgs:
            self.imgs = {k: v for k, v in self.imgs.items() if not (k[0] == "plate" and k[1] == uid and k[3] == width and k[4] == fmt)}
            self.imgs[key] = await asyncio.to_thread(shrink, p.read_bytes(), width, fmt)
        return self.img_response(self.imgs[key], fmt, 600)

    async def static(self, request):
        name = request.match_info["name"]
        if name in ("app.css", "app.js"):   # versioned in the page (?v=), so browsers keep them for a year
            return web.Response(text=CSS if name == "app.css" else JS,
                                content_type="text/css" if name == "app.css" else "application/javascript",
                                headers={"Cache-Control": "public, max-age=31536000, immutable"})
        files = {"Inter.ttf": ASSETS / "Inter.ttf", "Inter-latin.woff2": ASSETS / "Inter-latin.woff2", "icon.png": HERE / "assets" / "server_icon.png",
                 **{n: ASSETS / n for n in ("icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png", "favicon-48.png")}}
        if name not in files:
            raise web.HTTPNotFound()
        return web.FileResponse(files[name], headers={"Cache-Control": "public, max-age=2592000"})

    # --- the React rebuild at /v2/ (hqv2.py, Shane only until launch) -------------------------------------------------
    async def v2_page(self, request):
        import hqv2
        return await hqv2.page(self, request)

    async def v2_api(self, request):
        import hqv2
        return await hqv2.api(self, request)

    # --- staff actions -------------------------------------------------------------------------------------------------
    async def v2_post(self, request):
        import hqv2
        return await hqv2.post(self, request)

    async def api(self, request):
        me = request["m"]
        if request.headers.get("X-HQ") != "1" or not app_staff(me):
            return web.json_response({"text": "Only staff can do that."}, status=403)
        try:
            data = await request.json()
        except ValueError:
            data = {}
        g = self.guild()
        action = request.match_info["action"]
        target = g.get_member(int(data["uid"])) if str(data.get("uid", "")).isdigit() else None
        try:
            if action == "count":
                if data.get("delta") not in (1, -1):   # only the +/- buttons; anything else used to count as -1 (found 11 Dec)
                    return web.json_response({"text": "Bad request"}, status=400)
                n = max(0, min(200, (self.bot.crew.st.get("count") or 0) + data["delta"]))
                self.bot.crew.st["count"] = n
                self.bot.crew.save()
                await self.bot.crew.crew_check(g)
                text = f"In-game crew now {n}/50"
                await self.logline(g, f"🏍️ {me.mention} set the in-game crew to **{n}/50** (website)")
            elif action == "watch":
                if me.id != SHANE or data.get("do") not in ("ban", "kick", "mute", "off") or not str(data.get("uid", "")).isdigit():
                    return web.json_response({"text": "Only Shane can use these."}, status=403)
                text = (await self.bot.nightwatch.act(data["do"], int(data["uid"]))).replace("**", "")
                await self.logline(g, f"🌙 {me.mention} night watch call on <@{data['uid']}>: {text} (website)")
            elif not target or target.bot:
                return web.json_response({"text": "They're not in the server any more."}, status=404)
            elif action == "rank":
                rank = {"none": None, "prospect": crew.PROSPECT, "certi": crew.CERTI, "elite": crew.ELITE}.get(data.get("rank"), "bad")
                if rank == "bad":
                    return web.json_response({"text": "Unknown rank"}, status=400)
                before = crew.rank_of(target)
                await self.bot.crew.set_rank(g, target, rank, me)
                text = f"{clean_name(target)}: {crew.base(before) if before else 'not in the crew'} → {crew.base(rank) if rank else 'not in the crew'}"
                await self.logline(g, f"🏍️ {me.mention} changed {target.mention}'s crew rank: **{crew.base(before) if before else 'not in the crew'}** → "
                                      f"**{crew.base(rank) if rank else 'not in the crew'}** (website)")
            elif action == "since":
                try:
                    d = dt.datetime.strptime(str(data.get("date", "")), "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
                except ValueError:
                    return web.json_response({"text": "Pick a date first"}, status=400)
                if d.timestamp() > time.time():
                    return web.json_response({"text": "That date's in the future"}, status=400)
                self.bot.crew.st["since"][str(target.id)] = d.timestamp()
                self.bot.crew.save()
                role = await self.bot.crew.tenure(g, target)
                text = f"Joined the crew {d:%-d %b %Y}" + (f": {role}" if role else "")
                await self.logline(g, f"📅 {me.mention} set {target.mention}'s crew start to **{d:%-d %b %Y}** (website)")
            elif action == "temp":
                days = int(data.get("days") or 0)
                text = await self.bot.tempstaff.grant(g, target, days, me)
                text = text.replace("**", "").split(" until <")[0] + f" for {max(1, min(30, days))} day(s)"
            elif action == "nudge":
                if time.time() - self.nudged.get(target.id, 0) < NUDGE_DAYS * 86400:
                    return web.json_response({"text": "Already nudged this week"}, status=429)
                try:
                    await target.send(f"👋 Hey {clean_name(target)}, it's been a while! The DPGS crew would love to see you back. "
                                      "Hop in 🎙️ Main VC or say hi in #main-chat any time. 🏍️")
                except discord.HTTPException:
                    return web.json_response({"text": "Their DMs are closed"}, status=400)
                self.nudged[target.id] = time.time()
                text = f"Nudged {clean_name(target)}"
                await self.logline(g, f"📨 {me.mention} nudged {target.mention} (quiet member, website)")
            else:
                return web.json_response({"text": "Unknown action"}, status=404)
        except discord.HTTPException as e:
            return web.json_response({"text": f"Discord said no: {e.text or e.status}"}, status=502)
        self.cards.pop(getattr(target, "id", 0), None)
        return web.json_response({"text": text})

    async def logline(self, g, line: str):
        th = await stafflog.target(self.bot, g, "mod")
        if th:
            try:
                await th.send(line, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                pass

    async def health_tick(self):
        """Is the site reachable through its own address (Tailscale node + bot)? 3 misses in a row -> DM Shane once;
        a DM again when it's back."""
        if not enabled():
            return
        ok = False
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as s:
                async with s.get(base_url() + "/manifest.webmanifest") as r:
                    ok = r.status == 200
        except Exception:
            ok = False
        h = self.health
        if ok:
            if h["told"]:
                await self.tell_shane("✅ **DPGS HQ is reachable again.**")
            h.update(bad=0, told=False)
            return
        h["bad"] += 1
        if h["bad"] >= 3 and not h["told"]:
            h["told"] = True
            await self.tell_shane("⚠️ **DPGS HQ can't be reached** (checked 3 times over 30 minutes). Usually the dpgs-hq "
                                  "Tailscale container or its key: `docker ps` / `docker restart dpgs-hq-tailscale` on the PC, "
                                  "or ask Claude.")

    async def tell_shane(self, text: str):
        try:
            u = self.bot.get_user(SHANE) or await self.bot.fetch_user(SHANE)
            await u.send(text)
        except discord.HTTPException as e:
            log.warning("hq: couldn't DM Shane: %s", e)

    async def stop(self):
        if self.runner:
            await self.runner.cleanup()
            self.runner = None
