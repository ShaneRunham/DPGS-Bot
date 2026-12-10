"""DPGS house cards (2026-11-30, Shane approved the clean style): every bot card is built the same way, with a small
label, a bold title, short lines, DPGS number tiles for steps, the 3D logo in the corner, one colour per kind and the
same footer. No banners. announce.py, selfroles.py, checkin.py and welcome.py use house(); the static cards
(rules, map, battles, trades, guides, suggestions) are defined here and put live with scripts that edit the existing
messages in place (ids in memory dpgs-channel-layout).
"""
from __future__ import annotations

import json
from pathlib import Path

import discord

EMOJI = json.loads((Path(__file__).resolve().parent / "assets/brand/emoji/ids.json").read_text())
LOGO_URL = "https://cdn.discordapp.com/emojis/" + EMOJI["dpgs"].rstrip(">").split(":")[-1] + ".png?size=256"
FOOTER = "DPGS · Earn your spot"
PINK, PURPLE, RED, AMBER, GREEN, GREY, STAFF = 0xFF286E, 0x9664FF, 0xE5484D, 0xF5A524, 0x30A46C, 0x5C5F66, 0x8E4EC6


def n(i: int) -> str:
    """DPGS number tile 1-9."""
    return EMOJI[f"dpgs_{i}"]


def steps(items) -> str:
    return "\n".join(f"{n(i)} {t}" for i, t in enumerate(items, 1))


def house(colour: int, label: str, title: str | None, text: str | None, fields=(), footer: str = FOOTER,
          logo: bool = True) -> discord.Embed:
    e = discord.Embed(colour=colour, title=title, description=text)
    e.set_author(name=label)
    for name, value, inline in fields:
        e.add_field(name=name, value=value, inline=inline)
    if logo:
        e.set_thumbnail(url=LOGO_URL)
    e.set_footer(text=footer, icon_url=LOGO_URL)
    return e


def ch(g: discord.Guild, name: str) -> str:
    """#channel link by the name after "・" (exact, so suggestions ≠ bls-suggestions); plain text if it's gone."""
    c = next((c for c in g.channels if c.name.split("・")[-1].lower() == name.lower()), None)
    return c.mention if c else f"#{name}"


# --- 📕 rules ----------------------------------------------------------------------------
SERVER_RULES = [
    ("Respect the crew.", "Banter's fine. Bullying, slurs and hate aren't. Beef goes to staff, not the chat."),
    ("Keep it clean.", "No NSFW, gore or shock content, including names and pfps."),
    ("Don't spam.", "No floods, mass pings or pinging everyone."),
    ("Right channel, right thing.", "Trades in {trades}, clips in {media}."),
    ("No scams.", "Always use the in-game trade pop-up. Scammers get banned, no second chances."),
    ("No advertising.", "Other servers and crews need staff OK first, DMs included."),
    ("Keep private stuff private.", "Don't share anyone's personal info, DMs or staff chats."),
    ("One account each.", "No alts, and no dodging a punishment."),
    ("Follow Discord's and Roblox's rules.", "They apply here too."),
]


def rules(g) -> list[discord.Embed]:
    from strikes import EXPIRE_DAYS, RULES as RIDE
    links = {"trades": ch(g, "trades"), "media": ch(g, "media")}
    server = house(PINK, "📕 SERVER RULES", "Follow these and you'll never hear from staff",
                   "\n".join(f"{n(i)} **{a}** {b.format(**links)}" for i, (a, b) in enumerate(SERVER_RULES, 1)),
                   [("If you break them", "⚠️ Warning › 🔇 Timeout › 👢 Kick › 🔨 Ban\n"
                                          "-# Scams, hate, NSFW and leaks skip straight to a ban.", False)],
                   footer="DPGS · Staff have the final say")
    ride = house(PURPLE, "🏍️ ON RIDEOUTS", "Ride like DPGS",
                 "Break these and you get a strike.\n\n" +
                 "\n".join(f"{n(i)} **{a}.** {b}" for i, (a, b) in enumerate(RIDE.values(), 1)),
                 [("Strikes", "**1** warning · **2** final warning · **3** sit out the next rideout · "
                              f"**4** demotion or removal\n-# Strikes expire after {EXPIRE_DAYS} days. "
                              "Think one's unfair? Message a Higher Up.", False)],
                 footer="DPGS · Being here means you agree to these", logo=False)
    return [server, ride]


# --- 🗺️ server map -----------------------------------------------------------------------
MAP = {  # channel name after "・" -> what it's for; shown in the server's own category order
    "rules": "Server and rideout rules: read these first",
    "verification": "Link your Roblox to unlock the server",
    "arrivals": "Who's joined and who's left",
    "roles": "Pick which pings you get",
    "trap": "Spam trap: never post here",
    "announcements": "Official news, giveaways and the monthly check-in",
    "activity-check": "Monthly check-in: press ✅ I'm active",
    "bike-life-news": "News from Bike Life Society",
    "main-chat": "General chat for the crew",
    "media": "Bikes, clips and memes: reply to a post to talk about it",
    "wall-of-shame": "The best fails and bails",
    "gta-vi-chat": "GTA VI talk, no story spoilers",
    "bot-cmds": "Commands: `/plate`, `/rank`, `/rider`",
    "main vc": "Hang out and chat",
    "rides": "Rideouts and battles: planned rides and call-outs",
    "plate-wall": "Everyone's number plates: tap 🪪 Make my plate to get yours",
    "clothing-templates": "BLS kit templates: paint your fit",
    "rideout vc": "Where rideouts happen",
    "trades": "Bikes to swap, values and deals",
}


def server_map(g) -> discord.Embed:
    fields = []
    loose = [c for c in g.text_channels if c.category is None and c.name.split("・")[-1].lower() in MAP]
    if loose:
        fields.append(("Keep out", "\n".join(f"{c.mention} {MAP[c.name.split('・')[-1].lower()]}" for c in loose), False))
    for cat in g.categories:
        rows = [f"{c.mention} {MAP[c.name.split('・')[-1].lower()]}" for c in cat.channels
                if c.name.split("・")[-1].lower() in MAP]
        if rows:
            fields.append((cat.name.strip("━ ").title().replace("Dpgs Hq", "DPGS HQ"), "\n".join(rows), False))
    return house(PINK, "🗺️ SERVER MAP", "Where everything is", "New here, or lost? Tap any channel to jump to it.",
                 fields, footer="DPGS · Staff channels are private")


# --- ⚔️ battles ---------------------------------------------------------------------------
def battles(g) -> discord.Embed:
    return house(RED, "⚔️ BATTLES", "Who's really the best rider in DPGS?",
                 "Call someone out and settle it on the road.\n\n" + steps([
                     "**Call it:** tag your opponent, name the battle, set a time.",
                     "**Agree it:** rules and stakes settled before you ride.",
                     "**Prove it:** clip it and post the result. No clip, no win."]),
                 [("Good to know", f"Disputes go to staff with proof · wagers are between you two, at your own risk · "
                                   f"rideout rules apply: {ch(g, 'rules')}", False)])


# --- 💱 trades ----------------------------------------------------------------------------
def trades(g) -> discord.Embed:
    """The one plain trades channel (2026-12-10: the trade system was cut, #trades and #trades-chat merged)."""
    return house(GREEN, "💱 TRADES", "Bikes to swap? Sort it here",
                 'Post what you\'ve got and what you want, talk values and rarity, ask "is this a good deal?"',
                 [("Rules", "**No cross trading.** Robux, real money or other games = BLS trade ban, even just asking\n"
                            "Always use the **in-game trade pop-up**. Never hand a bike over first\n"
                            "Trades are final. Check before you accept\n"
                            "Got scammed? Tell a staff member and send BLS a ticket", False)],
                 footer="DPGS · Want more eyes on it? bikelifesociety.com/trading")


# --- ⚠️ strikes (staff) --------------------------------------------------------------------
def strike_guide(g) -> discord.Embed:
    from strikes import EXPIRE_DAYS
    return house(STAFF, "⚠️ STAFF GUIDE", "Strikes",
                 f"For rideout rule breaks only. The rules are in {ch(g, 'rules')}, under 🏍️ On rideouts.",
                 [("Give a strike", steps(["Long-press (phone) or right-click (PC) the member or a message of theirs",
                                           "**Apps › Give strike**",
                                           "Pick the rule, say what happened, add the ride if you want",
                                           "It posts here and they get a DM automatically"]), False),
                  (f"What happens next (strikes expire after {EXPIRE_DAYS} days)",
                   "**1** → warning DM, nothing else\n**2** → final warning DM\n"
                   "**3** → 🚨 they sit out the next rideout. Tell the host.\n"
                   "**4+** → 🚨 demotion or removal. Higher Ups decide together.\n"
                   "The bot only keeps the record. **You** carry out 3 and 4.", False),
                  ("Buttons on each strike", "↩️ **Remove**: wrong person, mistake, or appeal accepted. They get a DM.\n"
                                             "📋 **Record**: their full history (only you see it)", False),
                  ("Ground rules", '• Be specific: "rammed 3 riders at the docks", not "being annoying"\n'
                                   "• One incident = one strike. Don't stack them for the same thing.\n"
                                   "• Not for stuff outside rideouts, handle that normally\n"
                                   "• Appeals come to Higher Ups by DM. If you gave the strike, let someone else decide.",
                   False)],
                 footer="DPGS · Co-Owners and up, plus Temp Staff")


# --- 💡 suggestions -------------------------------------------------------------------------
# --- ✅ verification (2026-11-30, Shane: replaces his hand-written pinned message) ----------------------
def verification(g) -> discord.Embed:
    """Sits under Bloxlink's Verify panel, so the button is "above"."""
    return house(GREEN, "✅ VERIFICATION", "Verify to unlock DPGS",
                 "Link your Discord to your **Roblox account** and the whole server opens up. "
                 "Your name changes to your Roblox one, e.g. `Rider (@Rider123)`.\n\n" + steps([
                     "Press **Verify with Bloxlink** above ⬆️",
                     "Log in with Discord and pick your **Roblox account**",
                     "Prove it's yours: **join the verification game** (easiest) or paste the code into your "
                     "Roblox **About**",
                     "Come back here. Your roles and name update by themselves ✅"]),
                 [("Problems?", "**Nothing happened?** On mobile it opens in your browser. Finish there, then press "
                                "Verify again\n"
                                "**\"Already verified\"?** You've used Bloxlink before. Press Verify again or type "
                                "`/verify`\n"
                                "**Wrong Roblox account?** Type `/verify` here after changing it at **blox.link** › "
                                "Linked Accounts\n"
                                "**Name didn't change?** Give it a few seconds. Still wrong? Ping a staff member", False),
                  ("🔒 Stay safe", "Bloxlink **never** asks for your Roblox password. Anything that does is a scam",
                   False)],
                 footer="DPGS · Earn your spot · stuck? ping a staff member")


# --- 🏍️ rideouts (2026-11-30, Shane) -------------------------------------------------------
def rideouts(g) -> discord.Embed:
    """One card for #rides: planned rides (the Start a ride button went with the rides tool, 2026-12-10)."""
    return house(PURPLE, "🏍️ RIDEOUTS", "Ride with the crew",
                 steps(["**Planned rides:** staff post them here. Tap **Interested** on the event (top of the channel "
                        "list › **Events**) and Discord reminds you",
                        f"**Fancy one now?** Say so in {ch(g, 'main-chat')} and jump in {ch(g, 'Main VC')}"]),
                 [("Good to know", f"Turn on 🏍️ Rideouts in {ch(g, 'roles')} to get pinged · times show in your own "
                                   f"time zone · rules and strikes: {ch(g, 'rules')}", False)])


# --- 🪤 trap (2026-11-30, replaces the Honeypot bot) ------------------------------------------------------
def trap(g) -> discord.Embed:
    return house(RED, "🪤 SPAM TRAP", "Don't post here",
                 "This channel catches spam bots and hacked accounts. **Anything posted here gets you removed "
                 "automatically**, and your recent messages are deleted.\n\n"
                 f"Looking for the chat? It's {ch(g, 'main-chat')}.",
                 footer="DPGS · Staff are exempt")


# --- 🧾 staff log (2026-11-30): one channel, a thread per log ----------------------------------------
def staff_log(g) -> discord.Embed:
    return house(STAFF, "🧾 STAFF LOG", "Every log, one channel",
                 "Each kind of log has its own thread here. Open one, or **Follow** the ones you care about.\n\n"
                 "🛡️ **Mod log** · deleted and edited messages, nicknames, kicks, bans, leaves\n"
                 "⚠️ **Strikes** · strikes given and removed, plus the strikes guide\n"
                 "🪤 **Spam trap** · accounts removed by the trap\n"
                 "🎯 **Activity checks** · the monthly check-in report and 📨 Nudge",
                 footer="DPGS · Co-Owners and up, plus Temp Staff · testing still goes in bot-testing")
