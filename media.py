"""Media v2 (2026-11-30, Shane). #📸・media is for photos and videos; talk happens in each post's thread.

A message with a photo/video upload, or a clip link (TikTok, YouTube, Twitch clips, Medal, Streamable, Outplayed,
Instagram, Kick), gets a public thread named from its caption ("Night run on the R1 · Jay") or what it is
("🎬 Video · Jay"), with a "💬 Talk about this post here" first line. Uploads with no caption from the same person
within BURST seconds are one set (a photo dump): no second thread. A caption or clip link always gets its own.
GIFs (picker links, stickers) are allowed but get no thread. Anything else is chat: deleted, with a note that goes
after 10 s pointing to the threads and #main-chat. A reply to a post typed in the channel is moved into that post's
thread (webhook, same name and avatar); a reply to an older post without a thread opens one first.
No state file: a thread made from a message has the message's id. Only new messages count; nothing old is touched.
Off unless MEDIA=on. The bot needs in #📸・media: Manage Messages, Manage Webhooks, Create Public Threads,
Send Messages in Threads.

v3 (2026-12-02, Shane): in channels listed in MEDIA_V3 (.env, comma-separated name endings, e.g. "media-test,media")
posts get NO thread up front: the bot reacts 🔥 (DPGS fire) instead, and a thread only opens when someone replies.
Memes count as posts. A "how it works" card is kept near the bottom: reposted (old one deleted) once STICKY_AFTER
posts have gone by and the channel has been quiet for QUIET seconds. State: media.json (gitignored).

Thread cleanup (2026-12-01, Shane): a post's thread is deleted once nobody has written in it for QUIET_DAYS (7).
The post itself stays. Only threads the bot made after MEDIA_CLEANUP_FROM (.env, ISO time; unset = off) count,
so older threads are left alone. Checked hourly (bot.py). Needs Manage Threads in #📸・media.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import asyncio
import json
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlparse

import discord

CHANNEL, CHAT = "media", "main-chat"
FIRE = "<a:dpgs_fire_a:000000000000000000>"   # animated: the static dpgs_fire went unavailable when Level 1 was turned off for the server tag (2026-12-04)
STICKY_AFTER, QUIET = 15, 600
STATE = Path(__file__).resolve().parent / "media.json"
TILES = ["<:dpgs_1:000000000000000000>", "<:dpgs_2:000000000000000000>", "<:dpgs_3:000000000000000000>",
         "<:dpgs_4:000000000000000000>", "<:dpgs_5:000000000000000000>"]
HOOK, BURST = "DPGS Media", 120
CLIPS = ("tiktok.com", "youtube.com", "youtu.be", "medal.tv", "streamable.com", "outplayed.tv", "instagram.com",
         "kick.com")
GIFS = ("klipy.com", "tenor.com", "giphy.com")
log = logging.getLogger("inspect-bot.media")


def v3_names() -> list[str]:
    return [n.strip() for n in os.environ.get("MEDIA_V3", "").split(",") if n.strip()]


def is_v3(ch) -> bool:
    return isinstance(ch, discord.TextChannel) and any(ch.name.endswith(n) for n in v3_names())


def plain_name(name: str) -> str:
    """Fancy Unicode letters to plain, emoji and the " (@roblox)" tail dropped: "𝕾𝖍𝖔𝖜𝕿𝖎𝖒𝖊♛" -> "ShowTime"."""
    raw = re.sub(r"\s*\(@[^)]*\)\s*$", "", name or "")
    s = "".join(ch for ch in unicodedata.normalize("NFKC", raw) if ch.isascii() and (ch.isalnum() or ch in " -_.'!&"))
    s = re.sub(r"\s+", " ", s).strip(" -_.'")
    return s if len(s.replace(" ", "")) >= 2 else (raw.strip() or "Someone")


def enabled() -> bool:  # read when used: bot.py loads .env after importing this module
    return os.environ.get("MEDIA", "off") == "on"


QUIET_DAYS = 7


def cleanup_from() -> dt.datetime | None:
    """MEDIA_CLEANUP_FROM from .env (ISO, UTC if no zone); None = thread cleanup off."""
    raw = os.environ.get("MEDIA_CLEANUP_FROM", "").strip()
    if not raw:
        return None
    t = dt.datetime.fromisoformat(raw)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def stale(created: dt.datetime, last: dt.datetime, now: dt.datetime, start: dt.datetime,
          days: int = QUIET_DAYS) -> bool:
    """A thread made after the cleanup start whose last message is at least `days` old."""
    return created >= start and now - last >= dt.timedelta(days=days)


def host(url: str) -> str:
    h = urlparse(url).netloc.lower().split(":")[0]
    for p in ("www.", "m.", "vm.", "vt.", "clips."):
        h = h.removeprefix(p)
    return h


def is_clip(url: str) -> bool:
    h, path = host(url), urlparse(url).path.lower()
    if h == "twitch.tv":  # clips only, not "I'm live" stream links
        return urlparse(url).netloc.lower().startswith("clips.") or "/clip/" in path
    if h == "kick.com":
        return "/clips/" in path or "clip=" in urlparse(url).query
    return any(h == c or h.endswith("." + c) for c in CLIPS)


def kind(content: str, attachments: list, stickers: bool = False) -> str:
    """"photo" / "video" / "clip" (gets a thread), "gif" (allowed, no thread) or "chat" (removed)."""
    types = [(a.content_type or "") for a in attachments]
    if any(t.startswith("video") for t in types):
        return "video"
    if any(t.startswith("image") for t in types):
        return "photo"
    urls = re.findall(r"https?://\S+", content or "")
    if any(is_clip(u) for u in urls):
        return "clip"
    if stickers or (urls and all(any(host(u) == g or host(u).endswith("." + g) for g in GIFS) for u in urls)):
        return "gif"
    return "chat"


STARTER = "💬 Talk about this post here."


def caption(content: str) -> str:
    """The first line with words left after links, mentions, custom emoji and markdown are taken out."""
    for line in (content or "").splitlines():
        s = re.sub(r"<a?:\w+:\d+>|<[@#&!]+\d+>|https?://\S+", "", line)
        s = re.sub(r"\s+", " ", re.sub(r"[*_~`|>#]", "", s)).strip(" -•·:")
        if s:
            return s
    return ""


def grouped(what: str, content: str, since_last: float) -> bool:
    """Part of a photo dump: an upload with no caption soon after the same person's last post."""
    return what in ("photo", "video") and not caption(content) and since_last < BURST


def thread_name(content: str, what: str, author: str) -> str:
    """ "💬 caption · Name", or "💬 Name's photo" when there's no caption. Names in plain letters."""
    author = plain_name(author)
    cap = caption(content)
    if not cap:
        return f"💬 {author}'s {'meme' if what == 'gif' else what}"[:100]
    tail = f" · {author}"
    room = 100 - len(tail) - 2
    if len(cap) > room:
        cap = cap[:room - 1].rstrip(" ,") + "…"
    return f"💬 {cap}{tail}"


def chat_note(member: discord.Member, chat) -> str:
    where = chat.mention if chat else "#main-chat"
    return (f"{member.mention} 📸 Photos and videos only here. Talk about a post in its thread, or in {where}.\n"
            "-# This note goes in 10 seconds.")


def names(content: str, message) -> str:
    """Mentions as plain names, so a caption like "PROD BY @❄️" keeps the name in the thread title."""
    for u in getattr(message, "mentions", []):
        content = re.sub(rf"<@!?{u.id}>", u.display_name, content)
    for r in getattr(message, "role_mentions", []):
        content = content.replace(f"<@&{r.id}>", r.name)
    return content


def parts(message: discord.Message):
    """Content and attachments, including a forwarded message's."""
    snaps = getattr(message, "message_snapshots", None) or []
    content = names("\n".join([message.content or ""] + [s.content or "" for s in snaps]), message)
    files = list(message.attachments) + [a for s in snaps for a in s.attachments]
    return content, files, bool(message.stickers or any(getattr(s, "stickers", None) for s in snaps))


class Media:
    def __init__(self, bot: discord.Client):
        self.bot = bot
        self.last: dict[int, float] = {}  # member id -> when their last threaded post was (for BURST)
        self.hooks: dict[int, discord.Webhook] = {}
        self.st = json.loads(STATE.read_text()) if STATE.exists() else {}
        self.st.setdefault("card", {}); self.st.setdefault("since", {})
        self.timers: dict[int, asyncio.Task] = {}

    @staticmethod
    def channel(g: discord.Guild, suffix: str):
        return next((c for c in g.text_channels if c.name.endswith("・" + suffix) or c.name == suffix), None)

    @staticmethod
    def is_media(ch) -> bool:
        return isinstance(ch, discord.TextChannel) and (ch.name.endswith("・" + CHANNEL) or ch.name == CHANNEL or is_v3(ch))

    async def hook(self, ch: discord.TextChannel) -> discord.Webhook:
        if ch.id not in self.hooks:
            found = next((h for h in await ch.webhooks() if h.name == HOOK and h.user == self.bot.user), None)
            self.hooks[ch.id] = found or await ch.create_webhook(name=HOOK, reason="Media: move replies into threads")
        return self.hooks[ch.id]

    async def on_message(self, message: discord.Message):
        if not enabled() or message.author.bot or message.webhook_id or not self.is_media(message.channel):
            return
        if message.type not in (discord.MessageType.default, discord.MessageType.reply):
            return
        if not isinstance(message.author, discord.Member):
            return
        try:
            content, files, stickers = parts(message)
            what = kind(content, files, stickers)
            ref = message.reference.message_id if message.reference and message.type == discord.MessageType.reply else None
            if what == "chat" and ref and await self.move_reply(message, ref):
                return
            if what == "chat":
                await self.remove_chat(message)
            elif is_v3(message.channel):
                await self.new_post_v3(message)
            elif what != "gif":
                await self.new_post(message, content, what)
        except Exception:
            log.exception("media: message %s failed", message.id)

    async def new_post(self, message: discord.Message, content: str, what: str):
        m, now = message.author, time.time()
        dump = grouped(what, content, now - self.last.get(m.id, 0))
        self.last[m.id] = now  # a dump keeps its window open
        if dump:
            return
        name = thread_name(content, what, m.display_name)
        thread = await message.create_thread(name=name, auto_archive_duration=4320, reason="Media post")
        await thread.send(STARTER)
        log.info("media: %s posted %s", m.display_name, name)

    async def new_post_v3(self, message: discord.Message):
        """No thread up front: a 🔥 so the post doesn't look ignored, and the sticky card counter."""
        try:
            await message.add_reaction(discord.PartialEmoji.from_str(FIRE))
        except discord.HTTPException as e:
            log.warning("media: couldn't react: %s", e)
        ch = message.channel; key = str(ch.id)
        self.st["since"][key] = self.st["since"].get(key, 0) + 1
        self.save()
        old = self.timers.get(ch.id)
        if old and not old.done():
            old.cancel()
        self.timers[ch.id] = asyncio.get_running_loop().create_task(self._sticky_later(ch))
        log.info("media: %s posted in #%s", message.author.display_name, ch.name)

    async def _sticky_later(self, ch):
        try:
            await asyncio.sleep(QUIET)
            if self.st["since"].get(str(ch.id), 0) >= STICKY_AFTER:
                await self.post_card(ch)
        except asyncio.CancelledError:
            pass
        except Exception:
            log.exception("media: sticky card failed")

    def card(self, g) -> discord.Embed:
        import cards
        chat = self.channel(g, CHAT)
        return cards.house(cards.PINK, "📸 MEDIA", "Bikes, clips and memes",
                           f"{TILES[0]} **Post** a photo, video, clip link or meme\n"
                           f"{TILES[1]} **Add a caption** to say what it is\n"
                           f"{TILES[2]} **Reply to a post** to talk about it: it opens a thread\n"
                           f"{TILES[3]} **React** {FIRE} to show some love\n"
                           f"{TILES[4]} **Chatting?** Do it in a post's thread or in {chat.mention if chat else '#main-chat'}",
                           footer="DPGS · Chat typed here is moved or removed")

    async def post_card(self, ch):
        """Post the card at the bottom and delete the previous one."""
        key = str(ch.id); old = self.st["card"].get(key)
        msg = await ch.send(embed=self.card(ch.guild), allowed_mentions=discord.AllowedMentions.none())
        if old:
            try:
                await ch.get_partial_message(old).delete()
            except discord.HTTPException:
                pass
        self.st["card"][key] = msg.id; self.st["since"][key] = 0
        self.save()
        log.info("media: card refreshed in #%s", ch.name)

    def save(self):
        tmp = STATE.with_suffix(".tmp"); tmp.write_text(json.dumps(self.st)); tmp.replace(STATE)

    async def move_reply(self, message: discord.Message, ref: int) -> bool:
        """Into the replied-to post's thread (opened now for an older post). False if it isn't a media post."""
        g, ch = message.guild, message.channel
        thread = g.get_thread(ref)
        if not thread:
            try:
                thread = await self.bot.fetch_channel(ref)
            except discord.HTTPException:  # no thread on it yet
                try:
                    target = await ch.fetch_message(ref)
                except discord.NotFound:
                    return False
                content, files, stickers = parts(target)
                what = kind(content, files, stickers)
                if what == "chat" or (what == "gif" and not is_v3(ch)) or target.author.bot:
                    return False
                thread = await target.create_thread(name=thread_name(content, what, target.author.display_name),
                                                    auto_archive_duration=4320, reason="Media post (reply)")
        hook = await self.hook(ch)
        files = [await a.to_file() for a in message.attachments[:10]]
        await hook.send(f"{message.content[:1900]}\n-# moved from the channel".strip(), thread=thread, files=files,
                        username=message.author.display_name[:80], avatar_url=message.author.display_avatar.url,
                        allowed_mentions=discord.AllowedMentions.none())
        await thread.add_user(message.author)
        await message.delete()
        return True

    async def tick(self, g: discord.Guild):
        """Hourly: a v3 channel with no card gets one; delete the bot's media threads quiet for QUIET_DAYS."""
        if enabled():
            for ch in g.text_channels:
                if is_v3(ch) and str(ch.id) not in self.st["card"]:
                    try:
                        await self.post_card(ch)
                    except discord.HTTPException:
                        log.exception("media: couldn't post card in #%s", ch.name)
        start = cleanup_from()
        ch = self.channel(g, CHANNEL)
        if not enabled() or not start or not ch:
            return
        if not ch.permissions_for(g.me).manage_threads:
            log.warning("media: thread cleanup needs Manage Threads in #%s", ch.name)
            return
        now = discord.utils.utcnow()
        threads = [t for t in g.threads if t.parent_id == ch.id]
        threads += [t async for t in ch.archived_threads(limit=None)]
        for t in threads:
            if t.owner_id != self.bot.user.id:
                continue
            created = discord.utils.snowflake_time(t.id)
            last = discord.utils.snowflake_time(t.last_message_id) if t.last_message_id else created
            if stale(created, last, now, start):
                try:
                    await t.delete(reason=f"Media thread quiet for {QUIET_DAYS} days")
                    log.info("media: deleted quiet thread %s", t.name)
                except discord.HTTPException:
                    log.exception("media: could not delete thread %s", t.id)

    async def remove_chat(self, message: discord.Message):
        await message.delete()
        await message.channel.send(chat_note(message.author, self.channel(message.guild, CHAT)), delete_after=10,
                                   allowed_mentions=discord.AllowedMentions(users=[message.author]))
        log.info("media: removed chat from %s", message.author.display_name)
