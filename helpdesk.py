"""Help desk (2026-12-03, Shane): members ask in their own words, the bot answers from handbook.py. No AI.

Matching: words are lower-cased, shortened (riding -> rid, plates -> plate) and common words dropped. Each word that
appears in an entry's keys scores its rarity (a word in one entry counts more than one in ten); a near miss
(typos like "verfy") counts 70%. Typed phrases that match an entry's question closely get a bonus.
Best score >= SURE: answered, with up to two related entries as buttons. MAYBE..SURE: "Did you mean" buttons.
Below MAYBE: no answer, pointed to staff, and the question is logged so the handbook can grow.

HELP_DESK in .env: off (default) / shane (preview: the panel is DMed to Shane once, he can type questions in the
bot's DMs, unanswered ones are DMed to him instead of logged; nothing in the server changes) / on (/help for
everyone, unanswered questions go to the ❓ Help desk thread in #staff-log).
Buttons: "hd:t:<topic>", "hd:a:<entry id>", "hd:ask"; the topic list is a select "hd:q". State: helpdesk.json.
"""
from __future__ import annotations

import difflib
import json
import logging
import math
import os
import re
import time
from pathlib import Path

import discord

import cards
import contact
import handbook
import stafflog

SHANE = 000000000000000000
CHANNEL = "help-desk"   # the panel's channel, by the name after "・"
FILE = Path(__file__).resolve().parent / "helpdesk.json"
SURE, MAYBE = 2.0, 1.0
BOOST = 1.5                    # a word from the entry's own question counts this much more
MAX_Q = 200                    # characters read from a question (the /help option and the form stop there too)
ASK_LIMIT = (8, 60)            # questions per person per 60 s; more gets "slow down"
LOG_USER, LOG_ALL = 3, 30      # unanswered questions logged per person / in total, per hour
STOP = set("a an the i im id ive my me mine to do does did how can could what whats is it its of in on for and or "
           "you your u ur we be get got there this that where wheres when why who with if at as are was not dont "
           "any some about just like so need want please pls plz hey hi yo bro i'm should would will from "
           "people someone somebody anyone anybody wanna gonna".split())
BY_ID = {e["id"]: e for e in handbook.ENTRIES}
# Entries with after="NEW_AT"/"ADD_AT" stay hidden until that plates.py launch time (so nobody asks about them early)
AFTER = {}
log = logging.getLogger("inspect-bot.helpdesk")


def mode() -> str:
    return os.environ.get("HELP_DESK", "off")


# --- matching -----------------------------------------------------------------------------------------------
def live(eid: str, now: float | None = None) -> bool:
    """False for an entry whose launch (plates.NEW_AT / ADD_AT) hasn't happened yet."""
    if BY_ID[eid].get("draft") and os.environ.get("HELP_BLS", "off") != "on":
        return False
    flag = BY_ID[eid].get("needs")   # e.g. needs="TRYOUTS": only while that feature is on
    if flag and os.environ.get(flag, "off") != "on":
        return False
    flag = BY_ID[eid].get("unless")   # the old answer, hidden once that feature is on
    if flag and os.environ.get(flag, "off") == "on":
        return False
    now = time.time() if now is None else now
    for key, live_after in (("after", True), ("until", False)):   # after= shows from that launch, until= hides from it
        when = BY_ID[eid].get(key)
        if when:
            if when not in AFTER:
                import plates
                AFTER[when] = getattr(plates, when)
            if (now >= AFTER[when]) != live_after:
                return False
    return True


def stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[:-len(suf)]
    return w


def words(text: str) -> list[str]:
    raw = re.findall(r"[a-z0-9🤝🪤]+", text.lower().replace("'", "").replace("’", ""))
    return [stem(w) for w in raw if w not in STOP]


def _index():
    keys = {e["id"]: set(words(e["keys"] + " " + e["q"])) for e in handbook.ENTRIES}
    df: dict[str, int] = {}
    for ks in keys.values():
        for w in ks:
            df[w] = df.get(w, 0) + 1
    n = len(keys)
    idf = {w: math.log(1 + n / c) for w, c in df.items()}
    return keys, idf


KEYS, IDF = _index()
QWORDS = {e["id"]: set(words(e["q"])) for e in handbook.ENTRIES}   # the subject of each entry
VOCAB = sorted(IDF)


def score(question: str) -> list[tuple[float, str]]:
    """(score, entry id) best first, only entries that scored anything."""
    qw = list(dict.fromkeys(words(question[:MAX_Q])))[:40]
    if not qw:
        return []
    near = {w: [m for m in difflib.get_close_matches(w, VOCAB, n=1, cutoff=0.85) if m[0] == w[0]]
            if len(w) >= 4 and w not in IDF else [] for w in qw}   # typos keep the first letter
    flat = " ".join(qw)
    out = []
    for eid, ks in KEYS.items():
        if not live(eid):
            continue
        s, hits = 0.0, []
        for w in qw:
            hit = w if w in ks else near[w][0] if near[w] and near[w][0] in ks else None
            if hit:   # a typo counts 70%; a word from the entry's own question 150% ("giveaway" beats "next")
                s += IDF[hit] * (0.7 if hit != w else 1) * (BOOST if hit in QWORDS[eid] else 1)
                hits.append(hit)
        s += 1.5 * max(0.0, difflib.SequenceMatcher(None, flat, " ".join(words(BY_ID[eid]["q"]))).ratio() - 0.5)
        if len(qw) > 1 and len(hits) == 1 and hits[0] not in QWORDS[eid]:
            s = min(s, SURE - 0.01)   # one side word ("who WON the football") is a "did you mean", not an answer
        if s > 0:
            out.append((round(s, 2), eid))
    return sorted(out, reverse=True)


def match(question: str) -> tuple[str | None, list[str]]:
    """(answer id or None, other ids worth offering)."""
    ranked = score(question)
    if not ranked:
        return None, []
    best, top = ranked[0]
    if best >= SURE:
        return top, [eid for s, eid in ranked[1:3] if s >= max(MAYBE, best * 0.6)]
    return None, [eid for s, eid in ranked[:3] if s >= MAYBE]


def related(eid: str) -> list[str]:
    """The next two questions in the same topic, in handbook order (wrapping round): a natural "what next"."""
    same = [x["id"] for x in handbook.ENTRIES if x["topic"] == BY_ID[eid]["topic"] and live(x["id"])]
    if eid not in same:
        return same[:2]
    i = same.index(eid)
    return [x for x in (same[(i + 1) % len(same)], same[(i + 2) % len(same)]) if x != eid][:2]


# --- cards --------------------------------------------------------------------------------------------------
def links(g: discord.Guild | None, text: str) -> str:
    return re.sub(r"#\{([^}]+)\}", lambda m: cards.ch(g, m[1]) if g else f"#{m[1]}", text)


def panel(preview: bool = False) -> discord.Embed:
    how = ("**Type your question** in this DM, or pick a topic." if preview
           else "Press **✍️ Ask a question**, or pick a topic. You can also type `/help` in any channel.")
    return cards.house(cards.PINK, "❓ HELP DESK", "Got a question about DPGS?",
                       f"{how}\nAnswers come straight away, and only you see them.",
                       footer="DPGS · Stuck? Ping a staff member")


def panel_view() -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    for key, (label, emoji, _) in handbook.TOPICS.items():
        if not any(e["topic"] == key and live(e["id"]) for e in handbook.ENTRIES):
            continue   # a topic with nothing live yet (e.g. the BLS drafts) gets no button
        v.add_item(discord.ui.Button(custom_id=f"hd:t:{key}", label=label, emoji=emoji,
                                     style=discord.ButtonStyle.secondary))
    v.add_item(discord.ui.Button(custom_id="hd:ask", label="Ask a question", emoji="✍️",
                                 style=discord.ButtonStyle.primary))
    if contact.live():
        v.add_item(contact.button())   # 🆘 Contact staff (contact.py, CONTACT=on)
    return v


def answer(g, eid: str) -> discord.Embed:
    e = BY_ID[eid]
    label, emoji, colour = handbook.TOPICS[e["topic"]]
    return cards.house(colour, f"❓ HELP DESK · {emoji} {label.upper()}", e["q"], links(g, e["a"]),
                       footer="DPGS · Not what you meant? Ask again or ping a staff member")


def answer_view(others: list[str]) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    for eid in others:
        v.add_item(discord.ui.Button(custom_id=f"hd:a:{eid}", label=BY_ID[eid]["q"][:80],
                                     emoji=handbook.TOPICS[BY_ID[eid]["topic"]][1], style=discord.ButtonStyle.secondary))
    v.add_item(discord.ui.Button(custom_id="hd:ask", label="Ask something else", emoji="✍️",
                                 style=discord.ButtonStyle.primary))
    return v


def clean(text: str) -> str:
    """One line, no markdown, no live mentions, at most MAX_Q characters: safe to quote back or log."""
    text = " ".join(text.split())[:MAX_Q]
    return discord.utils.escape_mentions(discord.utils.escape_markdown(text))


def unsure(g, question: str, guesses: list[str]) -> discord.Embed:
    staff = f"ping a staff member in {links(g, '#{main-chat}')} or DM one"
    text = (f"> {clean(question)}\n\n"
            + (f"Did you mean one of these? If not, {staff}." if guesses else f"{staff[0].upper()}{staff[1:]}.")
            + " I've passed your question on, so I'll know it next time.")
    return cards.house(cards.AMBER, "❓ HELP DESK", "I don't know that one yet", text,
                       footer="DPGS · Stuck? Ping a staff member")


def topic(key: str) -> tuple[discord.Embed, discord.ui.View]:
    label, emoji, colour = handbook.TOPICS[key]
    items = [e for e in handbook.ENTRIES if e["topic"] == key and live(e["id"])]
    v = discord.ui.View(timeout=None)
    v.add_item(discord.ui.Select(custom_id="hd:q", placeholder=f"{emoji} Pick a question", options=[
        discord.SelectOption(label=e["q"][:100], value=e["id"]) for e in items[:25]]))
    e = cards.house(colour, f"❓ HELP DESK · {emoji} {label.upper()}", None,
                    "\n".join(f"• {e['q']}" for e in items), footer="DPGS · Pick one below")
    return e, v


class AskModal(discord.ui.Modal, title="Ask the help desk"):
    """Answered by HelpDesk.handle from its custom_id, so a form still works if the bot restarted while it was open."""
    question = discord.ui.TextInput(label="Your question", placeholder="e.g. how do I change my plate?",
                                    custom_id="hd:text", min_length=2, max_length=MAX_Q)

    def __init__(self):
        super().__init__(custom_id="hd:form")

    async def on_submit(self, interaction: discord.Interaction):
        pass  # HelpDesk.handle replies


def form_text(data: dict) -> str:
    """The typed question out of a modal submit payload, however Discord nests it."""
    for c in data.get("components", []):
        if c.get("custom_id") == "hd:text":
            return str(c.get("value") or "")
        found = form_text({"components": c.get("components", []) + ([c["component"]] if "component" in c else [])})
        if found:
            return found
    return ""


# --- the desk -----------------------------------------------------------------------------------------------
class HelpDesk:
    def __init__(self, bot: discord.Client):
        self.bot = bot
        try:
            self.st = json.loads(FILE.read_text()) if FILE.exists() else {}
            assert isinstance(self.st, dict)
        except (ValueError, AssertionError, OSError):
            log.warning("helpdesk: helpdesk.json unreadable, starting fresh")
            self.st = {}
        self.st.setdefault("preview_sent", False)
        self.st.setdefault("unanswered", [])
        self.st.setdefault("stats", [])   # anonymous: [{"at", "topic" or None}], no names or wording (2026-12-04)
        self.asked: dict[int, list[float]] = {}   # rate limit, memory only

    def save(self):
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.st, indent=1, ensure_ascii=False))
        tmp.replace(FILE)

    def record(self, user, eid: str | None, now: float | None = None):
        """Count one answered (or unanswered: eid None) question for the weekly summary. Shane's tests don't count."""
        if getattr(user, "id", None) == SHANE:
            return
        self.st["stats"].append({"at": int(time.time() if now is None else now),
                                 "topic": BY_ID[eid]["topic"] if eid in BY_ID else None})
        self.st["stats"] = self.st["stats"][-2000:]
        self.save()

    def week(self, now: float) -> tuple[int, int, list[tuple[str, int]]]:
        """(questions, unanswered, [(topic label, count)] busiest first) for the 7 days before now."""
        rows = [r for r in self.st["stats"] if now - 7 * 86400 <= r["at"] <= now]
        top: dict[str, int] = {}
        for r in rows:
            if r["topic"]:
                label = handbook.TOPICS[r["topic"]][0] if r["topic"] in handbook.TOPICS else r["topic"]
                top[label] = top.get(label, 0) + 1
        return len(rows), sum(1 for r in rows if not r["topic"]), sorted(top.items(), key=lambda kv: -kv[1])

    def too_fast(self, uid: int, now: float | None = None) -> bool:
        """True once someone has asked ASK_LIMIT questions in the window (the extra ones aren't counted)."""
        now = time.time() if now is None else now
        n, window = ASK_LIMIT
        recent = [t for t in self.asked.get(uid, []) if now - t < window]
        if len(recent) >= n:
            self.asked[uid] = recent
            return True
        self.asked[uid] = recent + [now]
        return False

    def worth_logging(self, uid: int, question: str, now: float | None = None) -> bool:
        """Skip junk, repeats of a question already logged today, and floods (per person and overall)."""
        now = time.time() if now is None else now
        key = " ".join(words(question))
        if len(key) < 4 or (len(key.split()) < 2 and len(key) < 8):   # "lol", "help", "?"
            return False
        items = self.st["unanswered"]
        hour = [i for i in items if now - i["at"] < 3600]
        if any(" ".join(words(i["q"])) == key for i in items if now - i["at"] < 86400):
            return False
        return sum(i["user"] == uid for i in hour) < LOG_USER and len(hour) < LOG_ALL

    def allowed(self, user) -> bool:
        return mode() == "on" or (mode() == "shane" and user.id == SHANE)

    def guild(self):
        return self.bot.guild()

    async def send_preview(self):
        """HELP_DESK=shane: DM Shane the panel once (helpdesk.json remembers)."""
        if mode() != "shane" or self.st.get("preview_sent"):
            return
        try:
            dm = await (await self.bot.fetch_user(SHANE)).create_dm()
            await dm.send("**Help desk preview** (only you can see or use this; nothing in the server has changed). "
                          "Type questions here the way a member would, typos and all. Type `help` to get this panel "
                          "again.", embed=panel(preview=True), view=panel_view())
            self.st["preview_sent"] = True
            self.save()
        except discord.HTTPException as e:
            log.warning("helpdesk: couldn't DM the preview: %s", e)

    async def ensure_panel(self, g: discord.Guild):
        """HELP_DESK=on: the panel in #❓・help-desk (read-only; answers are private, so it's the only message there).
        Posted once, and again if it's deleted."""
        ch = next((c for c in g.text_channels if c.name.split("・")[-1] == CHANNEL), None)
        if mode() != "on" or not ch:
            return
        if self.st.get("panel"):
            try:
                msg = await ch.fetch_message(self.st["panel"])
                await msg.edit(view=panel_view())   # keep the buttons current (e.g. 🆘 Contact staff switched on)
                return
            except discord.NotFound:
                pass
            except discord.HTTPException as e:
                return log.warning("helpdesk: couldn't check the panel: %s", e)
        try:
            msg = await ch.send(embed=panel(), view=panel_view())
        except discord.HTTPException as e:
            return log.warning("helpdesk: couldn't post the panel: %s", e)
        self.st["panel"] = msg.id
        self.save()

    async def on_dm(self, message: discord.Message):
        """Preview: Shane's typed DMs are questions."""
        if mode() != "shane" or message.author.id != SHANE or not message.content.strip():
            return
        text = message.content.strip()
        if text.lower() in ("help", "menu", "/help"):
            return await message.channel.send(embed=panel(preview=True), view=panel_view())
        eid, others = match(text)
        if eid:
            return await message.channel.send(embed=answer(self.guild(), eid), view=answer_view(related(eid)))
        await message.channel.send(embed=unsure(self.guild(), text, others), view=answer_view(others))
        await self.log_unanswered(message.author, text)

    async def command(self, interaction: discord.Interaction, question: str | None):
        """/help [question] (HELP_DESK=on)."""
        if question:
            return await self.reply(interaction, question)
        await interaction.response.send_message(embed=panel(), view=panel_view(), ephemeral=True)

    async def reply(self, interaction: discord.Interaction, question: str):
        if self.too_fast(interaction.user.id):
            return await interaction.response.send_message("Slow down a bit, try again in a minute.", ephemeral=True)
        eid, others = match(question)
        self.record(interaction.user, eid)
        if eid:
            return await interaction.response.send_message(embed=answer(interaction.guild or self.guild(), eid),
                                                           view=answer_view(related(eid)), ephemeral=True)
        await interaction.response.send_message(embed=unsure(interaction.guild or self.guild(), question, others), view=answer_view(others),
                                                ephemeral=True)
        await self.log_unanswered(interaction.user, question)

    async def log_unanswered(self, user, question: str):
        if not self.worth_logging(user.id, question):
            return
        self.st["unanswered"].append({"at": int(time.time()), "user": user.id, "q": " ".join(question.split())[:MAX_Q]})
        self.st["unanswered"] = self.st["unanswered"][-200:]
        self.save()
        line = f"❓ <@{user.id}> asked: {clean(question)}"   # one line, no markdown, links don't unfurl, nobody pinged
        quiet = dict(allowed_mentions=discord.AllowedMentions.none(), suppress_embeds=True)
        try:
            if mode() == "shane":
                dm = await (await self.bot.fetch_user(SHANE)).create_dm()
                await dm.send(f"-# Preview: when live, this goes to #staff-log › ❓ Help desk:\n{line}", **quiet)
            elif (g := self.guild()) and (where := await stafflog.target(self.bot, g, "help")):
                await where.send(line, **quiet)
        except discord.HTTPException as e:
            log.warning("helpdesk: couldn't log a question: %s", e)

    async def handle(self, interaction: discord.Interaction) -> bool:
        cid = (interaction.data or {}).get("custom_id", "")
        if not cid.startswith("hd:"):
            return False
        if not self.allowed(interaction.user):
            await interaction.response.send_message("The help desk isn't open yet.", ephemeral=True)
            return True
        g = interaction.guild or self.guild()
        values = interaction.data.get("values") or [""]
        eid = values[0] if cid == "hd:q" else cid[5:] if cid.startswith("hd:a:") else ""
        try:
            if cid == "hd:ask":
                await interaction.response.send_modal(AskModal())
            elif cid == "hd:form":
                await self.reply(interaction, form_text(interaction.data))
            elif cid.startswith("hd:t:") and cid[5:] in handbook.TOPICS:
                e, v = topic(cid[5:])
                await interaction.response.send_message(embed=e, view=v, ephemeral=True)
            elif eid in BY_ID and live(eid):
                self.record(interaction.user, eid)
                others = related(eid)
                await interaction.response.send_message(embed=answer(g, eid), view=answer_view(others), ephemeral=True)
            else:   # an old or made-up button: answer it so it doesn't show "interaction failed"
                await interaction.response.send_message("That button's out of date. Type `/help` again.", ephemeral=True)
        except discord.HTTPException as e:
            log.warning("helpdesk: %s failed: %s", cid, e)
        return True
