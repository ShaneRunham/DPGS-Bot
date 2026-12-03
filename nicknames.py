"""Shared by bot.py and rename.py: the "ServerName (@RobloxUsername)" nickname, the remembered server names
(names.json, gitignored) and the Bloxlink/Roblox lookups."""
import asyncio
import json
import os
import re
from pathlib import Path

NAMES = Path(__file__).resolve().parent / "names.json"  # member id -> server name before any "(@...)" was added
SUFFIX = re.compile(r" \(@[^)]*\)$")


def nickname(display: str, username: str) -> str:
    tail = f" (@{username})"
    if len(display) + len(tail) > 32:  # Discord's nickname limit
        display = display[: max(0, 32 - len(tail))]
    return (display + tail) if display else f"@{username}"[:32]


def load_names() -> dict:
    return json.loads(NAMES.read_text()) if NAMES.exists() else {}


def save_names(names: dict):
    NAMES.write_text(json.dumps(names, indent=1, ensure_ascii=False))


def base_name(names: dict, member) -> str:
    """The member's own server name: remembered, else their Discord display name."""
    return names.get(str(member.id)) or member.global_name or member.name


PLAIN = Path(__file__).resolve().parent / "names_plain.json"  # [discord id]: staff opted them out of the "(@roblox)" handle


def plain_ids() -> set[str]:
    """Members staff opted out of the handle (member menu › Apps › Toggle Roblox handle, 2026-12-03)."""
    try:
        return set(json.loads(PLAIN.read_text()))
    except (FileNotFoundError, ValueError):
        return set()


def set_plain(member_id: int, on: bool) -> None:
    ids = plain_ids()
    (ids.add if on else ids.discard)(str(member_id))
    PLAIN.write_text(json.dumps(sorted(ids)))


OVERRIDES = Path(__file__).resolve().parent / "roblox_overrides.json"  # {discord id: roblox username}, set by staff


def override(member_id: int) -> str | None:
    """A Roblox username staff set by hand (beats Bloxlink: wrong or missing link). 2026-12-01."""
    try:
        return json.loads(OVERRIDES.read_text()).get(str(member_id))
    except (FileNotFoundError, ValueError):
        return None


async def roblox_username(s, guild_id: int, member_id: int) -> str | None:
    """Linked Roblox username: a staff override first, else Bloxlink's server API, else None."""
    if hand := override(member_id):
        return hand
    url = f"https://api.blox.link/v4/public/guilds/{guild_id}/discord-to-roblox/{member_id}"
    rid = None
    for _ in range(3):
        async with s.get(url, headers={"Authorization": os.environ["BLOXLINK_API_KEY"]}) as r:
            if r.status == 429:
                await asyncio.sleep(10)
                continue
            rid = (await r.json(content_type=None)).get("robloxID")
            break
    if not rid:
        return None
    async with s.get(f"https://users.roblox.com/v1/users/{rid}") as r:
        return (await r.json())["name"]
