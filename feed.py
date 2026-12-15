"""Activity feed for DPGS HQ Home (Shane 2026-12-15): level-ups, crew joins/promotions, new plates.

Recording starts now so the feed isn't empty when the rebuilt app launches (Wed 30 Dec). Nothing reads it yet.
Each event: {"t": unix time, "kind": "level"|"rank"|"plate", "uid": "<member id>", ...details}. Newest last, last 500 kept.
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

FILE = Path(__file__).resolve().parent / "feed.json"
KEEP = 500
log = logging.getLogger(__name__)


def load() -> list[dict]:
    try:
        return json.loads(FILE.read_text())
    except (OSError, ValueError):
        return []


def add(kind: str, uid: int | str, **data) -> None:
    """Never raises: the feed must not break a level-up, rank change or plate save."""
    try:
        ev = load()
        ev.append({"t": round(time.time()), "kind": kind, "uid": str(uid), **data})
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(ev[-KEEP:]))
        tmp.replace(FILE)
    except Exception:
        log.exception("feed: couldn't record %s for %s", kind, uid)
