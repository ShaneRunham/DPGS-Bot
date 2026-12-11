"""Staff guide (pinned in #staff-announcements) and the member commands card for #bot-cmds (Shane approved 2026-12-08)."""
import cards


def staff_guide():
    """Short "when this happens → do this" card (Shane: the long one wasn't clear, 2026-12-08)."""
    return cards.house(cards.STAFF, "🧰 STAFF GUIDE", "When this happens → do this",
        "**Long-press** = hold on a member or message, then tap **Apps**.",
        fields=[
            ("🛡️ Someone breaks the rules",
             "Broke the rideout rules → warn them; sit them out next ride if it keeps happening\n"
             "Spam in a channel → `/purge`\n"
             "Overnight, the bot times out spam and reports and DMs Shane", False),
            ("🏁 Tryouts & ranks",
             "🆕 New Rider = not tried out yet → do it in Main VC\n"
             "They passed → long-press them › **Crew rank** › Passed tryout\n"
             "Promote or demote → long-press › **Crew rank**\n"
             "Left the crew in-game → **Crew rank** › Not in the crew, or `/crew number:`", False),
            ("📢 Posting",
             "Announcement or giveaway → `/announce`", False),
            ("🪪 Plates", "Offensive plate → long-press them › **Plate tools**", False),
            ("🎧 Music", "In the VC's chat: `/play` · `/skip` · `/disconnect` to make it leave", False),
            ("🆘 Not sure?", "Ask TopDog", False),
        ], footer="DPGS · Everything you do is logged in #staff-log")


def commands_card():
    return cards.house(cards.PINK, "🤖 BOT COMMANDS", "What you can type",
        "Only you see the answers to most of these, so use them anywhere.",
        fields=[
            ("🏍️ You", "`/rank` your level card\n`/rider` your profile (or anyone's)\n`/leaderboard` top 10 riders\n"
                        "`/plate` your number plate (unlocks when you pass your tryout)", True),
            ("🎧 Music", "Join a VC, then in its chat:\n`/play` a song or link\n`/queue` · `/skip` (vote)", True),
            ("❓ Stuck?", "Ask in #main-chat or ping a staff member", True),
        ])
