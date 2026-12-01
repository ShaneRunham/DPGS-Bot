"""One-off (2026-12-01, Shane): post the BLS Bike Ownership ranks 90-111 as a house card.
Usage: python bike-list/post_ranks.py <channel suffix, e.g. bot-testing or trades-chat>"""
import json, sys, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cards

here = Path(__file__).resolve().parent
rows = [l.split("|") for l in (here / "ownership_ranks_090-111.txt").read_text().splitlines() if l and l[0].isdigit()]
rows = [(int(r[0]), "|".join(r[1:-1]).strip(), int(r[-1])) for r in rows]
tiers = [("🔥 Under 200 owners", lambda o: o < 200), ("💎 200 to 399 owners", lambda o: 200 <= o < 400),
         ("⭐ 400 to 650 owners", lambda o: o >= 400)]
fields = []
for name, test in tiers:
    lines = [f"`{o}` {b.replace(' | ', ' · ')}" for r, b, o in sorted(rows, key=lambda x: -x[0]) if test(o)]
    fields.append((name, "\n".join(lines), False))
e = cards.house(cards.GREEN, "📊 BIKE RARITY", "The rarest bikes in BLS",
                "**Bike Ownership** ranks 90–111. The number is how many riders own one: fewer = rarer.",
                fields, footer="DPGS · Owner counts from BLS, 1 Dec 2026", logo=False)
env = dict(l.strip().split("=", 1) for l in open(here.parent / ".env") if "=" in l and not l.startswith("#"))
T, G = env["INSPECT_BOT_TOKEN"].strip('"'), env["GUILD_ID"].strip('"')
H = {"Authorization": "Bot " + T, "User-Agent": "DiscordBot (dpgs, 1)", "Content-Type": "application/json"}
def api(method, path, body=None):
    r = urllib.request.Request("https://discord.com/api/v10" + path, method=method, headers=H,
                               data=json.dumps(body).encode() if body is not None else None)
    return json.load(urllib.request.urlopen(r))
ch = next(c for c in api("GET", f"/guilds/{G}/channels") if c["type"] == 0 and c["name"].split("・")[-1] == sys.argv[1])
m = api("POST", f"/channels/{ch['id']}/messages", {"embeds": [e.to_dict()], "allowed_mentions": {"parse": []}})
print("posted", ch["name"], m["id"])
