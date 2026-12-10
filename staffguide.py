"""Staff guide (pinned in #staff-talk) and the member commands card for #bot-cmds (Shane approved 2026-12-08)."""
import cards


def staff_guide():
    """Short "when this happens → do this" card (Shane: the long one wasn't clear, 2026-12-08)."""
    LOG = "<#000000000000000000>"
    return cards.house(cards.STAFF, "🧰 STAFF GUIDE", "When this happens → do this",
        "**Long-press** = hold on a member or message, then tap **Apps**.",
        fields=[
            ("🛡️ Someone breaks the rules",
             "Rideout rules → long-press them › **Give strike**\n"
             "Spam in a channel → `/purge`\n"
             "Scamming in trades → long-press them › **Trade ban**", False),
            ("🏁 Tryouts & ranks",
             "🆕 New Rider = not tried out yet → do it in Main VC\n"
             "They passed → long-press them › **Crew rank** › Passed tryout\n"
             "Promote or demote → long-press › **Crew rank**\n"
             "Left the crew in-game → **Crew rank** › Not in the crew, or `/crew number:`", False),
            ("📢 Posting",
             "Announcement → `/announce`\n"
             "Giveaway → `/giveaway`", False),
            ("💱 Trades & plates",
             f"Trade report in {LOG} → **Uphold** or **Dismiss**\n"
             "Bad listing → long-press it › **Remove listing**\n"
             "Offensive plate → long-press them › **Plate tools**", False),
            ("🎧 Music", "In the VC's chat: `/play` · `/skip` · `/disconnect` to make it leave", False),
            ("🆘 Not sure?", "Ask BlackiChan", False),
        ], footer="DPGS · Everything you do is logged in #staff-log")


def commands_card():
    return cards.house(cards.PINK, "🤖 BOT COMMANDS", "What you can type",
        "Only you see the answers to most of these, so use them anywhere.",
        fields=[
            ("🏍️ You", "`/rank` your level card\n`/rider` your profile (or anyone's)\n`/leaderboard` top 10 riders\n"
                        "`/plate` make your number plate", True),
            ("🔧 Bikes & trades", "`/garage add` · `view` · `find`\n`/trades` your trader rank\n`/ride` call a ride", True),
            ("🎧 Music", "Join a VC, then in its chat:\n`/play` a song or link\n`/queue` · `/skip` (vote)", True),
            ("❓ Help", "`/help` ask anything about DPGS", True),
        ])
