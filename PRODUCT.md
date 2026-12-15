# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Members of DPGS (DontPanicGangers), a Roblox crew that rides in Bike Life Society (BLS). About 40 crew riders
(Prospect, Certi Rider, Elite Rider) plus staff; mostly teens and young adults, UK-based and international.
Main scene (Shane, 15 Dec): **on their phone while playing BLS on a console or PC**, glancing at HQ between rides.
Staff (Shane, Kingpin, Wheelie racer and others) also run the crew from it.

## Product Purpose
DPGS HQ is the crew's own app, installed from the browser as a home-screen app, signed in with Discord. It
mirrors the crew's Discord server (via the DPGS bot) into one fast place. Success: riders open it every play
session because it tells them in a glance who's on and where they stand.

What riders open it for, most first (Shane, 15 Dec): **who's on / in voice right now**, **their own progress**
(level, XP, leaderboard place, badges), **their rider card and plate**.

## Positioning
Nothing else shows *this* crew: its live voice channels, its own XP ladder and badges, its plates, its clips,
pulled straight from the DPGS Discord by its own bot. Generic Discord or Roblox apps can't.

## Operating Context
- Lives beside Discord: everything comes from the DPGS server (voice, #media clips, #announcements, roles).
- Riders play BLS on another device; HQ is a second screen, used in short glances, often one-handed.
- Installed app (Android WebAPK, iPhone Add to Home Screen), also opened from Discord links (in-app browser), tablet and PC.
- Sunday 19:00 UK weekly leaderboard reset; rideouts planned in Discord; monthly activity check.

## Capabilities and Constraints
- Pages: Home, Clips, Ranks, Crew, Me, rider profiles (/u/id), plate maker, Staff (staff only), Mod log, login.
- Push notifications (rideouts, crew joins, weekly ranks). Live data refreshes every ~30 s.
- Access: crew + staff only; some members are members-only, never staff (`NO_STAFF`).
- Rebuild (15 Dec): React + TypeScript + Vite + Tailwind front end; the Python bot serves JSON and the built files.
- Must run smoothly on mid-range Android phones; idle CPU near zero; respect reduced motion.
- Terms: Prospect, Certi Rider, Elite Rider, rideout, plate, rider card, XP, level, badge, Main VC, BLS.
- Coming features: activity feed, announcements, crew anniversaries, rules + who to ask, notify everyone (Shane),
  staff member history, Music button (Flavibot), who's online, #main-chat peek, Join voice links, Open in Discord.
- Open: whether the rider card and plate artwork get restyled (Shane didn't mark them as untouchable).

## Brand Commitments
- DPGS pink `#ff2d6f` on near-black stays (Shane, 15 Dec).
- DPGS logo (pink script mark). Bike-life street crew identity.
- Must NOT feel: too corporate/clean (a bank or SaaS app), too gamer/neon (glowing RGB esports), or too busy
  (effects everywhere, slow on phones) (Shane, 15 Dec).
- Voice: short, plain, crew slang in moderation ("Earned it 💯"), emoji used sparingly.

## Evidence on Hand
Real live data from the bot: member names, Roblox avatars, ranks, levels, XP, badges, plates (rendered PNG),
rider cards, voice channel occupancy, BLS player count, #media clips with thumbnails. No fabricated stats or quotes.

## Product Principles
1. Glanceable first: who's on and where I stand, readable in two seconds while a game runs on another screen.
2. The crew is the content: real names, avatars, plates and clips carry the look, not decoration.
3. Earned, not given: ranks, plates and badges are earned and should feel like it.
4. Fast on a cheap phone beats any effect.

## Accessibility & Inclusion
Text contrast to WCAG AA on the dark ground; tap targets 44 px; reduced-motion respected; works at 320 px wide.
