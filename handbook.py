"""Crew handbook for the help desk (helpdesk.py, 2026-12-03, Shane). Written from the bot's own cards and README.

Member-facing only: nothing about the spam trap's workings, strikes, moderation or staff tools.
Each entry: id, topic, the question as shown, keys (words and phrases members might type, typos welcome) and the
answer. "#{name}" in an answer becomes a link to the channel whose name ends in that (cards.ch), so renaming the emoji
or category is safe. Edit this file to change what the help desk says; restart the bot afterwards.
"""
from __future__ import annotations

TOPICS = {  # key -> (button label, emoji, card colour)
    "start": ("Verify & start", "✅", 0x30A46C),
    "rides": ("Rides", "🏍️", 0x9664FF),
    "plates": ("Plates", "🪪", 0xFF286E),
    "trades": ("Trades", "💱", 0x30A46C),
    "ranks": ("Levels & ranks", "🏆", 0xF5A524),
    "server": ("Server & rules", "📕", 0xFF286E),
    "bls": ("BLS game", "🎮", 0xE5484D),   # draft=True entries: hidden until HELP_BLS=on (2026-12-04)
}

ENTRIES = [
    # --- ✅ verify & start ------------------------------------------------------------------------------------
    dict(id="verify", topic="start", q="How do I verify?",
         keys="verify verification verified link roblox account bloxlink unlock join new here get in start "
              "how do i get verified link my roblox",
         a="Link your Discord to your **Roblox account** in #{verification} and the whole server opens up.\n"
           "1. Press **Verify with Bloxlink**\n"
           "2. Log in with Discord and pick your **Roblox account**\n"
           "3. Prove it's yours: **join the verification game** (easiest) or paste the code into your Roblox **About**\n"
           "4. Come back. Your roles and name update by themselves ✅\n"
           "-# Bloxlink **never** asks for your Roblox password. Anything that does is a scam."),
    dict(id="verify-stuck", topic="start", q="Verify didn't work / I can't see the channels",
         keys="verify not working didnt work broken stuck nothing happened cant see channels only see one channel "
              "locked out already verified button does nothing error",
         a="• **Nothing happened?** On a phone, Bloxlink opens in your browser. Finish there, then press **Verify** "
           "again in #{verification}\n"
           "• **\"Already verified\"?** You've used Bloxlink before. Press **Verify** again or type `/verify`\n"
           "• **Still only see a few channels?** Your Verified role hasn't landed yet. Type `/verify` once more and "
           "give it a few seconds\n"
           "Still stuck? Ping a staff member, they'll sort it."),
    dict(id="name", topic="start", q="How do I change my name or Roblox account?",
         keys="name nickname nick change my name rename wrong roblox account wrong account display name "
              "username handle (@ brackets",
         a="Names here are `YourName (@RobloxUser)`.\n"
           "• **Change the first part:** just change your server nickname. The bot keeps it and puts your "
           "`(@RobloxUser)` back on the end within seconds\n"
           "• **Wrong Roblox account?** Change it at **blox.link** › Linked Accounts, then type `/verify` "
           "in #{verification}"),
    dict(id="commands", topic="start", q="What bot commands are there?",
         keys="commands command slash bot cmds what can the bot do list help menu features",
         a="Use these in #{bot-cmds}:\n"
           "`/plate` your number plate · `/rank` your level card · `/leaderboard` top 10\n"
           "`/rider` your rider profile · `/garage` your bikes · `/trades` your trader rank\n"
           "`/ride` call a ride · `/help` this help desk\n"
           "-# Most of them answer privately, so only you see them."),
    dict(id="staff", topic="start", q="How do I contact staff or report someone?",
         keys="staff contact report someone mod moderator admin owner problem issue complain help me person "
              "being toxic harassing dm staff who are the staff",
         a="Ping or DM a staff member. Beef goes to staff, not the chat.\n"
           "• **A trade went wrong?** Press **🚩 Report** in that trade's thread\n"
           "• **Someone breaking the rules?** Tell staff with a screenshot\n"
           "Staff names are at the top of the member list."),

    # --- 🏍️ rides ----------------------------------------------------------------------------------------------
    dict(id="ride-start", topic="rides", q="How do I start a ride?",
         keys="start a ride call ride /ride ride now quick ride who wants to ride ride with people host a ride "
              "go riding",
         a="Tap **🏍️ Start a ride** on the card in #{rides}, or type `/ride`.\n"
           "1. Say where (optional) and when: now, 15, 30 or 60 minutes\n"
           "2. @Rideouts gets pinged and people tap **I'm in**\n"
           "3. **3 riders and it's on.** Jump in #{Main VC} and ride together\n"
           "-# One ride call each per hour. Calls that don't fill expire after 2 hours. You get a recap after."),
    dict(id="rideout", topic="rides", q="How do I join a rideout?",
         keys="rideout rideouts join planned event events when is the next rideout interested reminder "
              "rideout vc time",
         a="Staff post planned rideouts in #{rides} as Discord **events**.\n"
           "• Tap **Interested** on the event (top of the channel list › **Events**) and Discord reminds you\n"
           "• At ride time, join #{Rideout VC}\n"
           "• Turn on **🏍️ Rideouts** in #{roles} to get pinged\n"
           "-# Times show in your own time zone."),
    dict(id="ride-rules", topic="rides", q="What are the rideout rules?",
         keys="rideout rules ride rules formation lead host ram rammed ramming griefing late behaviour on rides",
         a="1. **Follow the lead.** The host sets the route and the pace\n"
           "2. **Stay in formation.** No racing ahead or wandering off\n"
           "3. **No ramming or griefing.** Not crew, not randoms, not anyone\n"
           "4. **Be on time.** Late? Catch up quietly\n"
           "5. **Host's word is final.** Arguments go to staff after the ride\n"
           "6. **Represent DPGS.** No toxicity in chat or voice\n"
           "Full rules: #{rules}"),
    dict(id="battles", topic="rides", q="How do battles work?",
         keys="battle battles challenge 1v1 race fight versus vs call out wager bet",
         a="Call someone out in #{rides} and settle it on the road.\n"
           "1. **Call it:** tag your opponent, name the battle, set a time\n"
           "2. **Agree it:** rules and stakes settled before you ride\n"
           "3. **Prove it:** clip it and post the result. **No clip, no win**\n"
           "-# Disputes go to staff with proof. Wagers are between you two, at your own risk."),
    dict(id="garage", topic="rides", q="How do I add bikes to my garage?",
         keys="garage add bike my bikes quad bikes i own collection /garage who owns find bike",
         a="• `/garage add <bike>` adds one (up to 30), `/garage remove <bike>` takes it out\n"
           "• `/garage view` shows yours, or add a member to see theirs\n"
           "• `/garage find <bike>` shows who owns one\n"
           "Your top bikes show on your `/rider` card. Only you see the answers."),

    # --- 🪪 plates ---------------------------------------------------------------------------------------------
    dict(id="plate", topic="plates", q="How do I make a number plate?",
         keys="plate plates number plate licence plate license reg registration make get /plate custom",
         a="Tap **🪪 Make my plate** under the wall in #{plate-wall} and type your text, or type `/plate DPGS 1` "
           "in #{bot-cmds}.\n"
           "• Up to **8** letters, numbers and spaces. Every plate is one of a kind\n"
           "• Then use the menus under it: **Design**, **Font**, **Slogan**, **Letters** and **Wear**\n"
           "• `/plate` on its own shows yours again\n"
           "It shows on your `/rider` card and on #{plate-wall}."),
    dict(id="plate-change", topic="plates", q="How do I change my plate?",
         keys="change plate edit plate new text different text design font colour color slogan wear swap "
              "once a week cant change",
         a="• **The look** (design, font, slogan, letters, wear): any time, from the menus under your plate. "
           "Type `/plate` to bring it back up\n"
           "• **The text:** once a week. Type `/plate` with the new text. If it's too soon, the bot tells you "
           "when you can next change it"),
    dict(id="plate-refused", topic="plates", q="Why won't it take my plate text?",
         keys="plate taken already got someone has it refused not allowed rejected blocked swear filter "
              "cant use name wont work",
         a="Usually one of these:\n"
           "• **Someone's already got it.** Plates are one of a kind, so pick another\n"
           "• **Over 8 characters**, or symbols (only letters, numbers and spaces)\n"
           "• **Swears or slurs**, or **another member's name**\n"
           "• You changed the text in the last week\n"
           "The bot's reply says which one."),
    dict(id="plate-impound", topic="plates", q="My plate's been impounded",
         keys="impound impounded plate taken away plate gone reset plate missing",
         a="Staff can impound a plate for 1, 3 or 7 days. You got a DM saying why and for how long. "
           "**It comes back by itself** when the time's up.\n"
           "Think it's a mistake? Ask a staff member."),

    dict(id="plate-new", topic="plates", q="How do I get a UK, bike, Trade or Christmas plate?", after="NEW_AT",
         keys="uk plate british rear front bike plate motorcycle us plate usa trade plate christmas jumper xmas "
              "reindeer new design new designs",
         a="Type `/plate`, open the **🏍️ Design** menu and pick **📂 Show more designs**:\n"
           "• **📂 Show more designs: UK & Bike:** UK rear, UK front, UK bike, US bike and the **Trade plate** "
           "(it shows your trader rank)\n"
           "• **📂 Show more designs: Designs:** the **🎄 Christmas Jumper**\n"
           "Your text stays the same when you change design."),
    dict(id="plate-extras", topic="plates", q="Where are the plate extras (glow, chrome, frames)?", after="ADD_AT",
         keys="extras glow glow in the dark chrome neon two tone twotone special letters lights on off frame frames "
              "sticker stickers camo woodland urban desert diamond graffiti brush script stencil slogan disappeared "
              "gone missing cant pick neon finish",
         a="Type `/plate` and use the menus under your plate:\n"
           "• **Chrome, Neon, Two-tone, Glow in the dark:** 🎨 Letters › 📂 Show more. Lights on/off is in 🧽 Wear\n"
           "• **Frames and stickers:** 💬 Slogan, frame & sticker › 📂 Show more\n"
           "• **Camo and Diamond Plate:** 🏍️ Design › 📂 Show more designs: Designs\n"
           "• **Graffiti, Brush Script, Stencil:** 🔤 Font\n"
           "-# Slogan gone? With a frame on, it moves onto the frame. No neon? It only shows on darker plates. "
           "The Christmas Jumper doesn't take letter finishes."),

    # --- 💱 trades ---------------------------------------------------------------------------------------------
    dict(id="trade-post", topic="trades", q="How do I sell or trade a bike?",
         keys="trade trading post a trade sell selling buy buying swap list listing lf looking for bump offer "
              "how to trade",
         a="Just type it in #{trades}. One line is fine: `Trading Jason · LF 70th`\n"
           "• **Offers go in the thread** the bot opens on your post, or in DMs\n"
           "• **Posting again replaces your last post**, so that's your bump\n"
           "• Bikes and quads only · one post every 15 minutes · posts clear after 7 days\n"
           "Chat and values go in #{trades-chat}."),
    dict(id="trade-done", topic="trades", q="How do I mark a trade as done?",
         keys="trade done finished traded completed confirm 🤝 all gone close listing sold",
         a="In your post's thread:\n"
           "• **🤝 Traded with someone:** pick who, they confirm, and it counts toward your trader rank. "
           "The post stays open for more\n"
           "• **✅ All gone** closes the post"),
    dict(id="trade-safe", topic="trades", q="How do I avoid getting scammed?",
         keys="scam scammed scammer safe safety trust robux real money cross trade cross trading "
              "got scammed scammers dodgy safely trade safely",
         a="• Always use the **in-game trade pop-up**. Never hand a bike over first\n"
           "• **No cross trading.** Robux, real money or other games = BLS trade ban, even just asking\n"
           "• **Trades are final.** Check before you accept\n"
           "• Something dodgy? Press **🚩 Report** in the trade's thread and add a screenshot"),
    dict(id="trader-rank", topic="trades", q="How do trader ranks work?",
         keys="trader rank certi trader pro trader trade boss /trades how many trades trade count",
         a="Confirmed trades (the **🤝** ones) earn a rank. You need both numbers:\n"
           "🟤 **Certi Trader:** 10 trades with 5 different people\n"
           "⚪ **Pro Trader:** 25 trades with 10 people\n"
           "🟡 **Trade Boss:** 50 trades with 15 people\n"
           "Check yours with `/trades`. The same two people count once a day."),
    dict(id="trade-values", topic="trades", q="What's my bike worth?",
         keys="value values worth price how much rarity rare good deal fair is this a good trade w or l",
         a="Ask in #{trades-chat}, that's where values and \"is this a good deal?\" go.\n"
           "Want more eyes on a trade? List it on **bikelifesociety.com/trading** too."),

    # --- 🏆 levels & ranks -------------------------------------------------------------------------------------
    dict(id="xp", topic="ranks", q="How do levels and XP work?",
         keys="level levels xp exp experience level up rank card /rank leaderboard how to level fast grind",
         a="You earn XP for:\n"
           "• **Chatting:** 15-25 XP, once a minute\n"
           "• **Voice:** 10 XP a minute with someone else unmuted\n"
           "• **Posting a clip or photo** in #{media}: +50 (up to 3 a day)\n"
           "`/rank` shows your card, `/leaderboard` the top 10. Top 3 of the week get a shout-out on Sundays.\n"
           "-# No XP in #{bot-cmds}."),
    dict(id="badges", topic="ranks", q="What are the level badges?", until="ADD_AT",
         keys="badge badges level roles rookie rider street rider road veteran road legend role for level next badge",
         a="Hit a level and the badge role comes by itself:\n"
           "🔰 **Rookie Rider:** level 5\n"
           "🛞 **Street Rider:** level 10\n"
           "🔥 **Road Veteran:** level 20\n"
           "👑 **Road Legend:** level 30"),
    dict(id="badges-v2", topic="ranks", q="What are the level badges?", after="ADD_AT",
         keys="badge badges level roles stabilisers l-plates l plates rev bomber wheelie merchant fed dodger "
              "12 oclock club o'clock absolute menace bike life goat role for level new badges renamed next badge",
         a="Hit a level and the badge role comes by itself:\n"
           "🚲 **Stabilisers:** level 5\n"
           "🔰 **L-Plates:** level 10\n"
           "📢 **Rev Bomber:** level 15\n"
           "💨 **Wheelie Merchant:** level 20\n"
           "🚓 **Fed Dodger:** level 25\n"
           "🕛 **12 O'Clock Club:** level 30\n"
           "😈 **Absolute Menace:** level 40\n"
           "🐐 **Bike Life GOAT:** level 50\n"
           "-# Check yours with `/rank`."),
    dict(id="crew-rank", topic="ranks", q="How do I join the crew and rank up?", unless="TRYOUTS",
         keys="rank up promote promotion crew rank tryout tryouts try out join the crew become a member get in "
              "how do i join higher rank earn your spot certi rider prospect elite new rider",
         a="**Join:** hop in #{Main VC} and ask a staff member for a tryout. It's done there and then, with the crew.\n"
           "**The ladder:** 🆕 New Rider (not tried out yet) → 🌱 **Prospect** (passed) → **Certi Rider** → "
           "⭐ **Elite Rider**. Staff promote you as you prove yourself.\n"
           "-# Didn't pass? No stress: practise and ask for another go."),
    dict(id="crew-time", topic="ranks", q="What are the 📅 roles?", needs="CREW",
         keys="time in crew month months year 1 month 3 months 6 months 1 year calendar role how long tenure",
         a="They show how long you've been in the crew: **📅 1 Month**, **3 Months**, **6 Months**, then **1 Year**. "
           "The bot moves you up by itself."),
    dict(id="tryout-how", topic="ranks", q="How do I join the crew / try out?", needs="TRYOUTS",
         keys="tryout tryouts try out apply application sign up signup join the crew join dpgs become a member get in "
              "trialist how do i join earn your spot certi rider",
         a="New riders try out to join the crew:\n"
           "1. Verify (link your Roblox) in #{verification}\n"
           "2. Press **I want to try out** in #{tryouts}. You get **🏁 Trialist**\n"
           "3. You get pinged for the next tryout day, plus a DM 30 minutes before. Join #{Tryout VC} on time\n"
           "4. Pass and you're in the crew as **Certi Rider**\n"
           "Tryouts are **1-on-1**. If someone's got the next one, you're in the queue and move up by yourself, with a DM.\n"
           "-# Already in DPGS from before tryouts? You don't need one."),
    dict(id="tryout-when", topic="ranks", q="When's the next tryout?", needs="TRYOUTS",
         keys="next tryout when is the tryout tryout day date time event what time tryout tonight",
         a="Staff set tryout days and post them in #{tryouts} as a server event. If you've signed up you get "
           "pinged, plus a DM 30 minutes before it starts. Join #{Tryout VC} on time. Not signed up? Press "
           "**I want to try out** in #{tryouts}."),
    dict(id="tryout-cant-see", topic="ranks", q="I can't find the tryouts channel", needs="TRYOUTS",
         keys="cant see tryouts channel hidden where is tryouts no tryout button try out button gone missing",
         a="🏁 Tryouts only shows for riders who joined after tryouts opened (they get **🆕 New Rider** when they "
           "verify). If you were here before that, you're already part of DPGS and don't need a tryout. It also "
           "disappears once you've passed. Not verified yet? Do that first in #{verification}."),
    dict(id="tryout-declined", topic="ranks", q="I didn't pass my tryout. What now?", needs="TRYOUTS",
         keys="declined rejected denied didnt pass failed tryout no for now try again apply again "
              "when can i reapply",
         a="No stress. Press **I want to try out** in #{tryouts} again and you're in for the next one. "
           "Ride, practise, and come back 🏁"),
    dict(id="rider", topic="ranks", q="What's the /rider card?",
         keys="rider card profile /rider licence license my stats rides joined",
         a="`/rider` shows your DPGS profile: plate, level, trader rank, trades, rides joined, server rank, top "
           "bikes and when you joined. Add a member to see theirs. Only you see it, unless you press **Share**."),

    # --- 📕 server & rules -------------------------------------------------------------------------------------
    dict(id="rules", topic="server", q="What are the server rules?",
         keys="rules server rules allowed banned not allowed can i what gets you banned punish alt alts "
              "two accounts 2 accounts second account advertise advertising",
         a="The short version (full list in #{rules}):\n"
           "Respect the crew · keep it clean · no spam or mass pings · right channel, right thing · no scams · "
           "no advertising without staff OK · keep private stuff private · one account each · "
           "Discord's and Roblox's rules apply too"),
    dict(id="pings", topic="server", q="How do I choose which pings I get?",
         keys="ping pings roles role notifications notify mute too many pings self roles get pinged opt in "
              "rideouts role giveaways role announcements role",
         a="Go to #{roles} and tap the buttons to turn each one on or off: **Announcements**, **Rideouts**, "
           "**Battles**, **Polls**, **Giveaways**, **Trades**."),
    dict(id="media", topic="server", q="How does #media work?",
         keys="media clips clip video photo picture pic post meme memes upload thread reply share",
         a="#{media} is for bikes, clips and memes.\n"
           "• Post a photo, video, meme or clip link and it gets a 🔥\n"
           "• **Reply** to a post to talk about it, and a thread opens\n"
           "• Chat goes in #{main-chat}\n"
           "-# Clips and photos earn +50 XP (up to 3 a day)."),
    dict(id="giveaways", topic="server", q="How do giveaways work?",
         keys="giveaway giveaways win prize enter enter giveaway winner",
         a="In #{announcements}, tap **🎉 Enter** (tap again to back out). Winners are picked when it ends and get "
           "pinged in a reply.\n"
           "-# Verified members only, and you have to still be in the server. Turn on **🎉 Giveaways** in #{roles}."),
    dict(id="checkin", topic="server", q="What's the activity check?",
         keys="activity check active check in checkin monthly im active kicked inactive",
         a="On the first Sunday of each month a card goes up in #{announcements}. Press **✅ I'm active** within a "
           "week. Only the button counts, chatting doesn't."),
    dict(id="suggest", topic="server", q="How do I suggest an idea?",
         keys="suggest suggestion suggestions idea ideas feedback add feature request bls idea",
         a="Drop it in #{main-chat} or message a staff member: staff read every idea. Ideas for the BLS game itself go "
           "to BLS, so post them in their Discord."),
    dict(id="channels", topic="server", q="Where do I find things?",
         keys="channels channel where where is map lost find general chat main chat news templates clothing "
              "gta",
         a="The server map in #{rules} lists every channel. The main ones:\n"
           "#{main-chat} chat · #{media} clips · #{rides} rides · #{trades} trades · "
           "#{bike-life-news} BLS news · #{clothing-templates} kit templates · #{gta-vi-chat} GTA VI (no spoilers)"),
    dict(id="trap", topic="server", q="What's the trap channel?",
         keys="trap spam trap 🪤 kicked removed for posting",
         a="#{trap} catches spam bots and hacked accounts. **Never post there**: anything posted gets you removed "
           "automatically. Looking for the chat? It's #{main-chat}."),

    # --- 🎮 BLS game (2026-12-04): from the BLS game page, BLS's Discord and fan guides; Shane checked. draft until HELP_BLS=on
    dict(id="bls-what", topic="bls", draft=True, q="What is Bike Life Society?",
         keys="bls bike life society bikelife game what is roblox play where",
         a="A realistic bike life game on Roblox: wheelies, rideouts, crews and police chases across 3 cities.\n"
           "[▶️ Play BLS](https://www.roblox.com/games/114502773150473)"),
    dict(id="bls-maps", topic="bls", draft=True, q="What maps are there in BLS?",
         keys="map maps city cities baltimore chicago puerto rico where ride",
         a="Three: **Baltimore** (the newest), **Chicago** and **Puerto Rico**."),
    dict(id="bls-cash", topic="bls", draft=True, q="How do I earn cash in BLS?",
         keys="cash money earn make money rich grind fast cash bls",
         a="Riding and doing tricks, plus **daily missions**, **daily rewards** and **jobs**."),
    dict(id="bls-bikes", topic="bls", draft=True, q="How do I get more bikes in BLS?",
         keys="bikes new bike buy bike get bikes dirt bike motorcycle collect more bikes quad",
         a="There are 100+ dirt bikes and motorcycles. Buy them with cash, or trade other riders in #{trades} "
           "or on **bikelifesociety.com/trading**."),
    dict(id="bls-level", topic="bls", draft=True, q="How do BLS missions and leaderboards work?",
         keys="bls level in game leaderboard leaderboards global missions daily rewards jobs bls rank level up in bls",
         a="Daily missions, daily rewards and jobs. Top riders make the **global leaderboards**.\n"
           "-# Not the same as your DPGS `/rank`, that's XP for being active here."),
    dict(id="bls-police", topic="bls", draft=True, q="How do I become a cop in BLS?",
         keys="police cop cops join police be a cop gamepass chase jail arrest",
         a="The police team is a **gamepass**. With it you can chase riders and send them to jail."),
    dict(id="bls-devices", topic="bls", draft=True, q="Can I play BLS on phone or console?",
         keys="phone mobile console xbox playstation ps5 controller pc device platform",
         a="Yes: **PC, mobile and console**."),
    dict(id="bls-trade", topic="bls", draft=True, q="How does trading work in the BLS game?",
         keys="in game trade pop up bls trading game trade menu",
         a="Always use the **in-game trade pop-up**, never hand a bike over first. No cross trading: Robux, real "
           "money or other games = BLS trade ban. Trades are final."),
    dict(id="bls-kits", topic="bls", draft=True, q="How do I make a custom helmet or kit?",
         keys="custom helmet kit clothing outfit design paint template decal",
         a="BLS's Discord has **custom helmet kit** and **custom clothing tutorials**, and our #{clothing-templates} "
           "has kit templates to paint."),
    dict(id="bls-update", topic="bls", draft=True, q="When's the next BLS update?",
         keys="update next update new update patch leaks sneak peek coming soon when",
         a="Sneak peeks and update news land in #{bike-life-news}. We follow BLS's #leaks, so you see them first."),
    dict(id="bls-staff", topic="bls", draft=True, q="How do I become BLS staff?",
         keys="bls staff apply application moderator become mod tester event host rp staff roleplay",
         a="Apply at **bikelifesociety.com/apply** (sign in with Discord). There are **Staff**, **Tester**, **Event Host** "
           "and **RP Staff** roles; the page shows which are open right now. BLS announces new rounds in their Discord."),
    dict(id="bls-codes", topic="bls", draft=True, q="Are there BLS codes?",
         keys="codes code redeem free cash promo",
         a="1. Join the **BikeLife Society Roblox group** (codes need it)\n"
           "2. Open **Codes** on your in-game phone\n"
           "3. Type the code exactly and tap **Redeem**\n"
           "New codes go up in BLS's **#codes**."),
    dict(id="bls-wheelie", topic="bls", draft=True, q="How do I wheelie in BLS?",
         keys="wheelie wheelies how to wheelie controls keys shift stoppie tricks controller keyboard keybinds",
         a="**PC:** hold **Shift**\n**Controller:** push the **right stick up**\n"
           "**Every control, mobile too:** open the **Controls** app on your in-game phone"),
    dict(id="bls-crew", topic="bls", draft=True, q="How do I start a crew in BLS?",
         keys="crew start crew create crew crew pass tag above head official crew own crew",
         a="Tap **Crews** › **Create crew** and it asks you to buy the **crew pass**. That makes it an official crew, "
           "with your tag above your members' heads. Without it you can still run one, it just isn't official in-game."),
    dict(id="bls-dpgs", topic="bls", draft=True, q="How do I join DPGS in-game?",
         keys="dpgs in game join dpgs crew tag rep dpgs ingame join the crew",
         a="DPGS is an **official BLS crew**. Ask a staff member and they'll get you in."),
    dict(id="bls-help", topic="bls", draft=True, q="How do I get BLS help or appeal a ban?",
         keys="bls help support bug report hacker exploiter banned ban appeal unban trade banned ticket",
         a="Game questions and bugs: BLS's **#⁉️ get-help** in their Discord.\n"
           "**Banned or trade banned?** Appeal at **bikelifesociety.com/appeal**."),

    # --- more (2026-12-04, Shane's answers), also draft until HELP_BLS=on
    dict(id="server-tag", topic="server", draft=True, q="How do I get the DPGS server tag?",
         keys="server tag dpgs tag tag next to name guild tag rep dpgs badge next to my name",
         a="Tap the server name › **Server Tag** › **Use tag**. **DPGS** then shows next to your name everywhere on Discord."),
    dict(id="media-gone", topic="server", draft=True, q="Why did my message in #media disappear?",
         keys="media message deleted disappeared removed my message gone chat in media",
         a="#{media} is for bikes, clips and memes, so chat there is removed. **Reply to a post** to talk about it "
           "(a thread opens), or chat in #{main-chat}."),
    dict(id="trade-gone", topic="trades", draft=True, q="Why did my trade post disappear?",
         keys="trade post deleted disappeared gone removed listing missing my trade where did my trade go",
         a="Two usual reasons: you **posted again** (a new post replaces your last one), or it was **7 days old** "
           "(posts clear after a week). If staff removed it, you got a DM saying why."),
    dict(id="trade-slow", topic="trades", draft=True, q="Why can't I post in #trades yet?",
         keys="cant post trades slowmode slow mode wait timer cooldown trades locked",
         a="#{trades} has a **15-minute slowmode**: one post every 15 minutes. Chat about trades any time in #{trades-chat}."),
    dict(id="boosters", topic="server", draft=True, q="What do server boosters get?",
         keys="boost boosting booster perks nitro boost server benefits",
         a="No extra perks, but every boost helps the whole server: boosts are how we got the **DPGS server tag**. 💜"),
    dict(id="giveaway-prize", topic="server", draft=True, q="How do I claim my prize?",
         keys="won giveaway prize claim winner how do i get my prize collect reward",
         a="Winners get pinged in #{announcements} and staff sort the prize out with you. Not heard anything? Message a staff member."),
    dict(id="bls-cc", topic="bls", draft=True, q="How do I get BLS content creator?",
         keys="content creator cc youtuber tiktok creator role bls cc",
         a="Apply at **bikelifesociety.com/apply** › **Content Creator** (sign in with Discord). What they look for:\n"
           "• **YouTube:** 2,500+ subs, 1,000+ views a video, 2+ BLS videos every 2 weeks\n"
           "• **TikTok:** 5,000+ followers, 3,000+ views a post, 4+ BLS posts every 2 weeks\n"
           "• **Twitch:** 1,500+ followers, 75+ viewers, 2+ BLS streams every 2 weeks\n"
           "• **Other platforms:** no set numbers, staff review your profile by hand\n"
           "You need at least 7 BLS videos or posts up already (4 streams on Twitch), and to be in the BLS Discord "
           "and the **BLS Roblox group**.\n"
           "-# From BLS's apply page. Clean, BLS-focused content matters more than the numbers."),
    dict(id="bls-bug", topic="bls", draft=True, q="Where do I tell BLS about a bug?",
         keys="bug glitch broken report bug fix forks problem in game bug report",
         a="Post it in BLS's **#⁉️ get-help** in their Discord, with the bike or map and what went wrong."),
    dict(id="bls-passenger", topic="bls", draft=True, q="Can I ride passenger in BLS?",
         keys="passenger ride passenger two seats 2 seats back seat ride with friend pillion",
         a="Yes, **some bikes have 2 seats**, so a mate can ride on the back."),
    dict(id="bls-fuel", topic="bls", draft=True, q="How do I fill up with gas in BLS?",
         keys="gas fuel petrol refuel fill up gas station petrol station empty tank",
         a="Ride to a **petrol station**. Every map has at least one (Baltimore has one)."),
    dict(id="bls-bikelist", topic="bls", draft=True, q="Is there a list of every BLS bike?",
         keys="list of bikes every bike all bikes bike list how many bikes",
         a="Not an official one yet. There are 100+ bikes; ask in #{trades-chat} about a specific one."),
]
