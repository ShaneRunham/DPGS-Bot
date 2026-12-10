# 🏍️ DPGS Bot

<img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/licence.png" alt="A Rider Licence welcome card (demo rider)" width="46%" align="right">

The house bot for **DontPanicGangers! (DPGS)**, a Roblox biker crew's Discord server where I'm on staff. In the server
it's called **DPGS HQ**. It started on 26 Nov 2026 as a read-only security audit and grew into one bot that replaced
four others (Welcomer, Arcane, Dyno and Honeypot). Written in Python with
[discord.py](https://github.com/Rapptz/discord.py), it runs as a user service on my homelab PC.

Everything is buttons, forms and cards: members hardly ever type a command. Each feature can be switched off in `.env`,
and new ones run silently first so staff can check them before members see them.

**Contents:** [Cards](#cards) · [Features](#features) · [Staff tools](#staff-tools) · [Audit](#audit) · [Files](#files)

## Cards

The image cards are drawn with Pillow in the server's colours (`licence.py`, `rankcard.py`, `ridercard.py`).
Shown here with a made-up demo rider.

| | |
|---|---|
| <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/rank.png" alt="/rank card" width="100%"> | <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/rider.png" alt="/rider profile card" width="100%"> |
| **`/rank`**: level, server rank, this week's XP, badge and XP bar | **`/rider`**: level, trader rank, trades, rides, garage, member since |

The **Rider Licence** (top right) is posted when someone joins. It's redrawn **VERIFIED** when they link their Roblox
account and greyed out and stamped **REVOKED** when they leave.

### In the server

Screenshots from Discord on my phone. Members' names and pictures are blurred.

| | | |
|---|---|---|
| <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/arrivals.jpg" alt="Welcome card with the Rider Licence" width="100%"> | <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/verification.jpg" alt="Verification guide" width="100%"> | <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/trades.jpg" alt="Trades card" width="100%"> |
| **Welcome**: licence and first steps | **Verification**: Bloxlink guide | **Trades**: how it works and the trader ranks |
| <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/rideouts.jpg" alt="Rideouts card with Start a ride" width="100%"> | <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/giveaways.jpg" alt="Giveaways card" width="100%"> | |
| **Rides**: Start a ride | **Giveaways** | |
| <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/roles.jpg" alt="Ping roles card" width="100%"> | <img src="https://raw.githubusercontent.com/ShaneRunham/ShaneRunham/main/screens/dpgs-bot/activity.jpg" alt="Monthly activity check" width="100%"> | |
| **Ping roles** | **Activity check** | |

## Features

| | |
|---|---|
| **Welcome** | Rider Licence on join, links to get started and a Verify button |
| **Names** | When Bloxlink renames someone to `RobloxName (@user)`, the bot puts back the name they chose: `TheirName (@user)` |
| **Levels** | XP for chat, voice and media clips on Arcane's curve, so old levels carried over. `/rank`, `/leaderboard`, weekly top riders and an 8-badge ladder from 🚲 Stabilisers (level 5) to 🐐 Bike Life GOAT (level 50). New ladders switch on at a set time: old roles are renamed in place and everyone's badge is re-checked |
| **Trades** | Members just type their trade. Each post gets a thread; both traders confirm with 🤝. Trader ranks need confirmed trades *and* different people traded with. Reports (staff decide Uphold or Dismiss), trade bans, `/trades` |
| **Crew ranks** | New members who verify get 🆕 New Rider (not tried out yet). Tryouts happen live in voice; staff then use one member menu, **Crew rank**: Passed tryout → 🌱 Prospect → Certi Rider → ⭐ Elite Rider, with a DM on each promotion. 📅 time-in-crew roles (1 month to 1 year) are given automatically, and `/crew` tracks the in-game crew size with warnings at 45/50 and 50/50. Members from before launch never get New Rider |
| **Rides** | 🏍️ Start a ride: members press I'm in or Can't. Once enough riders join, it's "Ride's on" and links the voice channel. A recap is posted after everyone leaves voice. `/garage` and `/rider` profiles |
| **Giveaways** | Form, preview, 🎉 Enter button, random winners when time's up. End now, reroll or cancel from the message menu. Posted in announcements |
| **Media** | Bikes, clips and memes. Posts get a 🔥; a thread opens only when someone replies (the reply is moved in). Chat is removed, and a how-it-works card stays near the bottom |
| **Number plates** | `/plate` makes a one-of-a-kind plate with dropdowns for style, font, slogan, colour and condition (clean, used, beat-up). Drawn with Pillow and NumPy: stamped letters, bolts, rust, holo foil. Extras: chrome, neon, two-tone and glow-in-the-dark letters (with lights on or off), frames, stickers, camo and diamond-plate designs, and three extra fonts, with rules for which finish suits which plate. Shown on `/rider` and a self-updating plate wall with a **🪪 Make my plate** button, so new members never need to know the command. Staff can impound or reset plates |
| **Ping roles** | A card where members pick which announcements ping them, plus a pick-your-pings DM the moment someone verifies |
| **Help desk** | `/help` and a topic panel: members ask in their own words and get an instant private answer from a written crew handbook. No AI: words are weighted by how rare they are, typos are tolerated, and one side word isn't enough for an answer. Rate limits, capped logging of unanswered questions for staff, answers that switch on at a launch time, and an anonymous usage count in the weekly summary |
| **BLS player count** | A locked voice channel whose name shows how many people are playing the game, from Roblox's public API, rounded and renamed at most every 30 minutes to keep the audit log quiet |
| **Activity check** | Monthly ✅ I'm active card in announcements, a DM reminder on day 4 and a report for staff. It never kicks anyone |
| **Contact staff** | A 🆘 button on the help desk opens a short form, then a private thread with the member where the senior staff get pinged. Close archives it and DMs the member. One open request each, with a cooldown (in testing) |
| **Milestones** | A card in announcements when the server reaches 50, 75 and 100 members, then every 50 (people only, each posted once), and a birthday card every 6 September |
| **Role audit** | A monthly DM to the owner: whose staff role changed, roles that gained powers, who holds staff roles now, members with roles that don't fit, and roles nobody has |
| **Spam trap** | Posting in #trap gets a non-staff account softbanned: banned with its last hour of messages wiped, then unbanned at once. A hijacked account can come back once it's secured |

## Staff tools

- **`/announce`** opens a form, then shows a preview. It posts in three house styles: as the staff member's own name
  through a webhook, the same with the crew's emoji, or a card from the bot. Rideouts become Discord events
- **Strikes** for rideout rules: Apps › Give strike on a member. Strikes expire after 60 days; the ladder is warning,
  final warning, sit out a ride, then demotion
- **Staff log:** one channel with a thread per log. The mod log covers deleted and edited messages (and who deleted
  them), nickname changes, kicks, bans and leaves
- **Weekly summary** DM: joins and leaves, trades, reports, spam caught, strikes and top riders
- **`/purge`**: delete up to 1,000 recent messages in a channel, or one member's, after a private confirm. Pinned messages are kept, it stops at Discord's 14-day limit, and it logs one line instead of one per message
- **`/handle`**: staff switch a member's `(@RobloxUser)` handle off or back on
- **`/tempstaff`**: a moderator role for a set number of days that comes off by itself
- **Layout backup** every Sunday: every role, channel, permission overwrite and member's roles, keeping the last 12

## Audit

`/inspect` posts a 🔴🟠🟢 report with a one-line fix for each finding. It checks:
- dangerous permissions on @everyone and other roles
- bots with Administrator or ranked above staff
- channels unverified members can see
- leaky channel overrides
- 2FA for moderators, the verification level, the content filter and AutoMod
- webhooks, empty or duplicate roles, dead channels
- members quiet for two weeks or more

It started read-only, and the audit still changes nothing.

## Files

`bot.py` starts it and wires everything up · `checks.py` the audit · `welcome.py` / `licence.py` the licences ·
`nicknames.py` names · `levels.py` / `rankcard.py` levels · `trades2.py` / `traderank.py` trades ·
`rides.py` / `garage.py` / `ridercard.py` rides and profiles · `plates.py` / `platekit/` number plates and the plate wall ·
`giveaway.py` · `suggestions.py` (switched off) · `media.py` · `crew.py` · `tryouts.py` (switched off) · `contact.py` ·
`selfroles.py` · `checkin.py` · `trap.py` · `announce.py` · `strikes.py` · `stafflog.py` / `modlog.py` ·
`summary.py` · `snapshot.py` backups · `cards.py` the house card style ·
`helpdesk.py` / `handbook.py` the help desk · `purge.py` · `tempstaff.py` · `blscount.py` the player count.
`tests/` has 313 offline tests using fake server objects; my Forgejo CI runs them on every push.

Server, channel and member IDs, tokens and members' names are replaced before publishing.
