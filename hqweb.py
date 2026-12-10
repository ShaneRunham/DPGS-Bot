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
import secrets
import time
from pathlib import Path

import aiohttp
import discord
from aiohttp import web

import crew
import levels
import stafflog

log = logging.getLogger("inspect-bot.hqweb")
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "hq"
SECRET_FILE = HERE / "hq_secret"
SESSION_DAYS, LINK_MIN, NUDGE_DAYS = 30, 10, 7
esc = html.escape


SHANE = 000000000000000000


def private() -> bool:
    """Until launch only Shane can log in (Shane 2026-12-10: "I only want me to be able to use it until it's live").
    HQ_PUBLIC=on in .env opens it to verified members."""
    return os.getenv("HQ_PUBLIC", "off").strip().lower() != "on"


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
 "minus": '<path d="M5 12h14"/>', "plus": '<path d="M5 12h14"/><path d="M12 5v14"/>',
}


def ic(name: str, size: int = 20) -> str:
    return (f'<svg class="i" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


CSS = """
@font-face { font-family: Inter; src: url(/static/Inter-latin.woff2) format("woff2"); font-weight: 100 900; font-display: swap; }
:root { --bg:#0a0a0d; --s1:#131317; --s2:#1b1b21; --s3:#24242c; --line:rgba(255,255,255,.07);
  --t1:#f4f4f6; --t2:#a1a1aa; --t3:#71717a; --acc:#ff2d6f; --acc-s:rgba(255,45,111,.13); --ok:#34d399; }
* { box-sizing:border-box; margin:0; padding:0; -webkit-tap-highlight-color:transparent; }
a { color:inherit; text-decoration:none; }
body { background:var(--bg); color:var(--t1); font:500 15px/1.45 Inter, system-ui, sans-serif; max-width:520px; margin:0 auto;
  min-height:100vh; min-height:100dvh; padding-bottom:96px; font-feature-settings:"cv11","ss01","tnum"; -webkit-font-smoothing:antialiased; }
.i { flex:none; display:block; }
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
nav a .pill { width:56px; height:30px; border-radius:99px; display:grid; place-items:center; }
nav a.on { color:var(--t1); }
nav a.on .pill { background:var(--acc-s); color:var(--acc); }
.install { display:none; align-items:center; gap:14px; padding:14px 16px; }
.install.show { display:flex; }
.code { width:100%; height:52px; border-radius:12px; border:1px solid var(--line); background:var(--s1); color:var(--t1);
  font:700 22px Inter, sans-serif; letter-spacing:.35em; text-align:center; text-transform:uppercase; }
.code::placeholder { color:var(--t3); letter-spacing:.1em; font-size:15px; font-weight:500; }
.or { display:flex; align-items:center; gap:12px; color:var(--t3); font-size:13px; margin:18px 0 14px; }
body:not(.app) { padding-bottom:0; }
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
@media (hover: hover) {
  a.row:hover { background:rgba(255,255,255,.065); }
  .btn:hover { filter:brightness(1.08); } .ibtn:hover, .seg a:hover { background:var(--s2); color:var(--t1); }
  nav a:hover { color:var(--t1); } .sh a:hover, .backbar:hover { opacity:.85; }
}
a:focus-visible, button:focus-visible, input:focus-visible { outline:2px solid var(--acc); outline-offset:2px; }
a.row:focus-visible { outline-offset:-2px; border-radius:12px; }
@media (max-width: 480px) { .vcempty { flex-wrap:wrap; } .vcempty .btn { width:100%; margin-left:0; } }
.install .later { background:none; border:0; color:var(--t3); font:600 13px Inter, sans-serif; cursor:pointer; padding:0 8px; height:40px; }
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
  body.app nav { left:0; top:0; bottom:0; transform:none; width:232px; max-width:none; flex-direction:column; gap:4px;
    border-top:0; border-right:1px solid var(--line); padding:76px 14px 24px; }
  body.app nav a { flex:none; flex-direction:row; gap:12px; font-size:15px; padding:4px 6px; border-radius:12px; }
  body.app nav a .pill { width:40px; height:36px; }
  body.app nav a:hover { color:var(--t1); }
  body.app .toast { bottom:28px; }
  body.app .grid2.wide { grid-template-columns:1fr 1fr 1fr 1fr; }
}
"""

JS = """
async function hq(path, body, msg) {
  if (msg && !confirm(msg)) return;
  document.querySelectorAll('[data-api]').forEach(x => x.disabled = true);
  const r = await fetch(path, {method:'POST', headers:{'Content-Type':'application/json','X-HQ':'1'}, body:JSON.stringify(body)});
  const j = await r.json().catch(() => ({text:'Something went wrong'}));
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = j.text || (r.ok ? 'Done' : 'Something went wrong');
  document.body.appendChild(t); setTimeout(() => location.reload(), 1200);
}
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
let deferredInstall = null;
const standalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone;
addEventListener('beforeinstallprompt', e => { e.preventDefault(); deferredInstall = e; showInstall(); });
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
  ({share: () => shareCard(a.dataset.url), install: installApp, later: laterInstall, reload: () => location.reload()})[a.dataset.act]?.();
});
addEventListener('load', e => { if (e.target.matches && e.target.matches('.cardimg, .plateimg')) e.target.style.animation = 'none'; }, true);
addEventListener('click', e => {
  const a = e.target.closest('a.zoom'); if (!a) return;
  e.preventDefault();
  const lb = document.createElement('div'); lb.className = 'lightbox';
  lb.innerHTML = '<img alt=""><span>Tap to close</span>'; lb.firstChild.src = a.href; lb.onclick = () => lb.remove();
  document.body.appendChild(lb);
});
// Live pages (Home, Staff): refresh the content every 30 s while the page is on screen
let liveAt = Date.now();
setInterval(async () => {
  const main = document.querySelector('main[data-live]');
  if (!main || document.hidden || document.querySelector('.lightbox, .toast') || document.activeElement.tagName === 'INPUT') return;
  try {
    const r = await fetch(location.href, {cache:'no-store'}); if (!r.ok) return;
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    const fresh = doc.querySelector('main[data-live]'); if (fresh) { main.innerHTML = fresh.innerHTML; liveAt = Date.now(); showInstall(); }
  } catch (e) {}
}, 30000);
setInterval(() => {
  const u = document.querySelector('.upd span'); if (!u) return;
  const s = Math.round((Date.now() - liveAt) / 1000);
  u.textContent = s < 45 ? 'Updated just now' : 'Updated ' + Math.round(s / 60) + ' min ago';
}, 15000);
async function shareCard(url) {
  try {
    const b = await (await fetch(url)).blob(); const f = new File([b], 'rider-card.png', {type:'image/png'});
    if (navigator.canShare && navigator.canShare({files:[f]})) return navigator.share({files:[f], title:'My DPGS rider card'});
  } catch (e) {}
  location.href = url;
}
"""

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
SW = """const C = 'dpgs-hq-v3';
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
"""

# Chrome/Edge/Brave start loading a page when you press on a link, so it opens instantly. Never /logout or /login.
SPECULATION = json.dumps({"prefetch": [{"where": {"and": [{"href_matches": "/*"}, {"not": {"href_matches": "/logout"}},
                                                          {"not": {"href_matches": "/login*"}}, {"not": {"href_matches": "/api/*"}}]},
                                        "eagerness": "moderate"}]})

VERSION = hashlib.sha1((CSS + JS).encode()).hexdigest()[:10]   # changes whenever the look or code changes

SECURITY_HEADERS = {
    "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data: https://cdn.discordapp.com; style-src 'self' 'unsafe-inline'; "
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
        self.fails: list[float] = []             # wrong login codes (time), for the lock-out
        self.health = {"bad": 0, "told": False}   # site self-check   # (kind, uid, mtime/stamp, width, fmt) -> encoded image
        self.nudged: dict[int, float] = {}
        self.codes: dict[str, tuple[int, float]] = {}   # 6-character login code -> (member id, expiry)
        self.runner = None

    # --- server ------------------------------------------------------------------------------------------------
    async def start(self):
        if not enabled() or self.runner:
            return
        app = web.Application(middlewares=[self.guard])
        app.add_routes([web.get("/", self.home), web.get("/me", self.me), web.get("/ranks", self.ranks),
                        web.get("/crew", self.crew), web.get("/u/{uid}", self.profile), web.get("/staff", self.staff),
                        web.get("/login", self.login), web.post("/login", self.login_code), web.get("/logout", self.logout),
                        web.get("/manifest.webmanifest", self.manifest), web.get("/sw.js", self.sw), web.get("/offline", self.offline),
                        web.get("/card/{uid}.png", self.card_png), web.get("/plate/{uid}.png", self.plate_png),
                        web.get("/static/{name}", self.static), web.post("/api/{action}", self.api)])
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
        self.fails = [t for t in self.fails if now - t < 600]
        if len(self.fails) >= 20:   # guessing: 20 wrong codes in 10 minutes locks code login for a while
            return self.login_page("Too many wrong codes. Wait 10 minutes, or use the button from /hq instead.")
        code = "".join(ch for ch in str((await request.post()).get("code", "")).upper() if ch.isalnum())[:6]
        hit = self.codes.pop(code, None)
        if not hit or hit[1] < now:
            self.fails.append(now)
            return self.login_page("That code didn't work. Codes run out after 10 minutes: type /hq for a new one.")
        return self.session(hit[0])

    def link_for(self, uid: int) -> str:
        return f"{base_url()}/login?t={sign(f'login:{uid}:{int(time.time()) + LINK_MIN * 60}:{secrets.token_hex(8)}')}"

    @web.middleware
    async def guard(self, request, handler):
        resp = await self.route(request, handler)
        for k, v in SECURITY_HEADERS.items():
            resp.headers.setdefault(k, v)
        return resp

    async def route(self, request, handler):
        if request.path.startswith(("/static/", "/manifest.webmanifest", "/sw.js", "/offline")):
            return await handler(request)
        if not self.guild():   # the bot is still connecting to Discord: say so, and check again in a few seconds
            return self.message_page("DPGS HQ is starting up", "Give it a few seconds…", status=503, refresh=5)
        if request.path.startswith(("/login", "/logout")):
            return await handler(request)
        member = self.member(request)
        if member is None:
            return self.login_page()
        request["m"] = member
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
        r = self.html(title, f"""<div style="min-height:100dvh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:24px;text-align:center">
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
        if private() and m.id != SHANE:
            return None
        return m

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

    def login_page(self, note: str = "") -> web.Response:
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
<a class="btn" style="width:100%;height:52px;background:#5865f2;font-size:16px" href="https://discord.com/channels/{g.id if g else ''}">Open Discord and type /hq</a>
<div class="t3 sm" style="text-align:center;margin-top:12px">The bot sends you a private login link and a code. For verified DPGS members.</div>
<div class="or">or enter your code</div>
<form method="post" action="/login" style="display:flex;flex-direction:column;gap:10px">
  <input class="code" name="code" maxlength="6" autocomplete="one-time-code" autocapitalize="characters" placeholder="Code from /hq">
  <button class="btn sec" style="height:48px">Log in</button>
</form>
</div>"""
        return self.html("DPGS HQ", body, bare=True)

    # --- shared bits -----------------------------------------------------------------------------------------------
    def html(self, title: str, body: str, bare: bool = False) -> web.Response:
        doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
               f'initial-scale=1,viewport-fit=cover"><meta name="theme-color" content="#0a0a0d"><title>{esc(title)} · DPGS HQ</title>'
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
        tabs = [("/", "home", "Home"), ("/me", "user", "Me"), ("/ranks", "trophy", "Ranks"), ("/crew", "users", "Crew")]
        if crew.is_staff(me):
            tabs.append(("/staff", "shield", "Staff"))
        nav = ('<a href="/" class="side-brand"><img src="/static/icon.png"><span>DPGS <b>HQ</b></span></a>'
               + "".join(f'<a href="{h}" class="{"on" if h == tab else ""}"><span class="pill">{ic(i, 22)}</span>{l}</a>' for h, i, l in tabs)
               + f'<div class="side-me"><img src="{me.display_avatar.replace(size=64, format="png").url}" alt="">'
                 f'<div style="min-width:0"><div class="nm">{esc(clean_name(me))}</div><a href="/logout">Log out</a></div></div>')
        head = (f'<a class="backbar" href="{back[0]}">{ic("back")}{esc(back[1])}</a>' if back else
                f'<div class="top"><img class="logo" src="/static/icon.png"><div class="brand">DPGS <b>HQ</b></div>'
                f'<a href="/me" class="r"><img class="me" src="{me.display_avatar.replace(size=64, format="png").url}"></a></div>')
        return self.html(title, f'{head}<div class="title">{esc(title)}</div>'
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
                    f'<div class="nm">{esc(e.name)}</div><div class="t2 sm">{"Happening now" if e.status == discord.EventStatus.active else e.start_time.astimezone(levels.UK).strftime("%a %-d %b · %-I:%M%p").replace("AM", "am").replace("PM", "pm")}'
                    f' · {e.user_count or 0} interested</div></div><span class="ibtn">Interested</span></a>')
        else:
            ride = (f'<div class="card empty"><div class="iconbox">{ic("cal")}</div><div><div class="nm">No rides planned yet</div>'
                    '<div class="t2 sm" style="margin-top:2px">Planned rides appear here with a reminder. Turn on Rideouts pings so you never miss one.</div></div></div>')
        top3 = "".join(f'<a class="row" href="/u/{m.id}"><span class="pos p{n}">{n}</span>{self.av(m, 32)}<div class="nm">{esc(clean_name(m))}</div>'
                       f'<div class="r xp">{x:,}<span>XP</span></div></a>' for n, (m, x) in enumerate(self.table("week")[:3], 1))
        bls = self.bot.blscount.last
        h = dt.datetime.now(levels.UK).hour
        greet = "Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 18 else "Good evening"
        body = f"""{INSTALL}
<div class="card pad row"><div><div class="lbl">Playing BLS right now</div><div class="stat">{f"{bls:,}" if bls is not None else "–"}</div></div>
  <a class="btn sm sec r" href="https://www.roblox.com/games/114502773150473">{ic("play", 16)}Play BLS</a></div>
<section><div class="sh"><h3>In voice</h3><span class="live"><i></i>Live</span></div>{voice}</section>
<section><div class="sh"><h3>Next rideout</h3></div>{ride}</section>
<section><div class="sh"><h3>Top this week</h3><a href="/ranks">Leaderboard{ic("chev", 16)}</a></div><div class="card list">{top3 or '<div class="row t2">No XP yet this week</div>'}</div></section>"""
        return self.page(request, "/", "Home", body, sub=f"{greet}, {esc(clean_name(me))}", upd=True)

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
        wall = self.bot.plates.wall_channel(self.guild()) if hasattr(self.bot.plates, "wall_channel") else None
        plate_link = f"https://discord.com/channels/{self.guild().id}/{wall.id}" if wall else f"https://discord.com/channels/{self.guild().id}"
        body = f"""
<a class="card hero zoom" style="overflow:hidden;padding:0" href="/card/{m.id}.png?w=1400"><img class="cardimg" src="/card/{m.id}.png" alt="Rider card"></a>
<div class="grid2 hero"><button class="btn" data-act="share" data-url="/card/{m.id}.png?w=1400&amp;fmt=png">{ic("share", 18)}Share card</button>
  <a class="btn sec" href="{plate_link}">{ic("pen", 18)}Edit plate</a></div>
<section><div class="sh"><h3>Progress</h3></div><div class="card pad">
  <div class="row"><div class="nm">Level {lv}</div><div class="r t2 sm">{need - into:,} XP to level {lv + 1}</div></div>
  <div class="bar" style="margin:12px 0 16px"><i style="width:{int(100 * into / need) if need else 0}%"></i></div>
  <div class="row"><div class="iconbox">{nxt[1].split(" ")[0] if nxt else "🐐"}</div><div><div class="nm">{esc(levels.bare(nxt[1])) if nxt else "Every badge earned"}</div>
  <div class="t2 sm">{f"Next badge at level {nxt[0]}" if nxt else "Top of the ladder"}</div></div></div></div></section>
{self.stats_tiles(m)}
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
        body = f"""<div class="seg"><a href="/ranks" class="{"" if all_time else "on"}">This week</a><a href="/ranks?all=1" class="{"on" if all_time else ""}">All time</a></div>
<div class="card list">{html_rows or '<div class="row t2">No XP yet</div>'}</div>
<div class="t3 sm" style="text-align:center">{"" if all_time else "Resets Sundays at 7pm · "}{f"You're #{pos}" if pos else "Earn some XP to get on the board"}</div>"""
        return self.page(request, "/ranks", "Leaderboard", body, sub="Chat, voice and clips in #media all earn XP")

    async def crew(self, request):
        everyone = request.query.get("all") == "1"
        people = self.humans()
        xp = self.lv().xp
        if everyone:
            rows = "".join(f'<a class="row" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div>'
                           f'<div class="meta">{self.chip(m)}<span>Level {levels.level_of(xp(m.id))[0]}</span></div></div><div class="r">{self.plate(m)}</div></a>'
                           for m in sorted(people, key=lambda m: sort_key(clean_name(m))))
            groups = f'<div class="card list">{rows}</div>'
        else:
            groups = ""
            for title, key in (("Elite Riders", crew.ELITE), ("Certi Riders", crew.CERTI), ("Prospects", crew.PROSPECT)):
                ms = sorted([m for m in people if crew.rank_of(m) == key], key=lambda m: -xp(m.id))
                rows = "".join(f'<a class="row" href="/u/{m.id}">{self.av(m, 36)}<div><div class="nm">{esc(clean_name(m))}</div>'
                               f'<div class="meta">Level {levels.level_of(xp(m.id))[0]}{" · " + esc(t.name.replace("📅", "").strip()) if (t := next((r for r in m.roles if r.name.startswith("📅")), None)) else ""}</div></div>'
                               f'<div class="r">{self.plate(m)}</div></a>' for m in ms)
                groups += (f'<section><div class="sh"><h3><span style="width:8px;height:8px;border-radius:50%;background:{RANK_LOOK[key][1]}"></span>'
                           f'{title} · {len(ms)}</h3></div><div class="card list">{rows or "<div class=row><span class=t3>Nobody yet</span></div>"}</div></section>')
        n_crew = sum(1 for m in people if crew.rank_of(m))
        body = f"""<div class="seg"><a href="/crew" class="{"" if everyone else "on"}">Crew</a><a href="/crew?all=1" class="{"on" if everyone else ""}">Everyone</a></div>{groups}"""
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
        if crew.is_staff(me):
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
  <div class="row ctl"><div><div class="lbl">Temp Staff</div><div class="nm">{f"Until {dt.datetime.fromtimestamp(temp, levels.UK):%-d %b, %-I:%M%p}" if temp else "Not temp staff"}</div></div>
    <div class="r row" style="gap:6px"><input type="number" id="days" min="1" max="30" value="3" aria-label="Days"><span class="t3 sm">days</span>{act("/api/temp", {"uid": str(m.id)}, ic("key", 14) + "Give", confirm=f"Make {clean_name(m)} Temp Staff?", read={"days": "days"})}</div></div>
  <div class="t3 sm">Every change is logged in #staff-log with your name.</div>
</div></section>"""
        return self.page(request, "/crew", clean_name(m), body, sub=self.sub_line(m), back=("/crew", "Crew"))

    async def staff(self, request):
        me = request["m"]
        if not crew.is_staff(me):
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
  <div class="bar" style="margin-top:14px"><i style="width:{min(100, cc * 2)}%;background:#f5a524"></i></div>
  <div class="t3 sm" style="margin-top:8px">{max(0, 50 - cc)} spots left · goes up by itself when someone passes a tryout</div></div>
<section><div class="sh"><h3>Tryouts to do</h3>{f'<span class="chip" style="--c:#f5a524">{len(newr)} waiting</span>' if newr else ''}</div>
{f'<div class="card list">{tryouts}</div>' if tryouts else '<div class="card empty"><div class="iconbox">' + ic("users") + '</div><div><div class="nm">Nobody waiting</div><div class="t2 sm" style="margin-top:2px">New members show up here when they verify.</div></div></div>'}</section>
<section><div class="sh"><h3>Night watch</h3></div><div class="card empty"><div class="iconbox">{ic("moon")}</div><div style="flex:1">
  <div class="row"><div class="nm">{nw_text[0]}</div><span class="chip r" style="--c:{nw_text[1]}"><i></i>{nw_text[0]}</span></div>
  <div class="t2 sm" style="margin-top:2px">{nw_text[2]} Alerts go to Shane's DMs with Ban, Kick, Time out and Let off.</div></div></div></section>
<section><div class="sh"><h3>Quiet members · {len(quiet)}</h3></div>
<div class="t2 sm" style="padding:0 4px">{f"{len(never)} not seen since tracking began on {since:%-d %b}. " if never and since else ""}Nudge sends them a friendly DM (once a week each).</div>
<div class="card list">{qrows or '<div class="row t2">Everyone has been around lately</div>'}</div></section>"""
        return self.page(request, "/staff", "Staff", body, sub="Only staff see this tab", upd=True)

    # --- app (installable web app) -------------------------------------------------------------------------------------
    async def manifest(self, request):
        return web.json_response(MANIFEST, content_type="application/manifest+json", headers={"Cache-Control": "public, max-age=3600"})

    async def sw(self, request):
        return web.Response(text=SW, content_type="application/javascript", headers={"Cache-Control": "no-cache"})

    async def offline(self, request):
        return self.html("Offline", f"""<div style="min-height:100dvh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:24px;text-align:center">
<img src="/static/icon-192.png" alt="" style="width:88px;height:88px;border-radius:50%"><div style="font-size:24px;font-weight:750">DPGS HQ can't be reached</div>
<div class="t2" style="max-width:330px">It might be restarting, which takes a few seconds. Check your connection too (and Tailscale while the app is private).</div>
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

    # --- staff actions -------------------------------------------------------------------------------------------------
    async def api(self, request):
        me = request["m"]
        if request.headers.get("X-HQ") != "1" or not crew.is_staff(me):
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
                n = max(0, min(200, (self.bot.crew.st.get("count") or 0) + (1 if data.get("delta") == 1 else -1)))
                self.bot.crew.st["count"] = n
                self.bot.crew.save()
                await self.bot.crew.crew_check(g)
                text = f"In-game crew now {n}/50"
                await self.logline(g, f"🏍️ {me.mention} set the in-game crew to **{n}/50** (website)")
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
