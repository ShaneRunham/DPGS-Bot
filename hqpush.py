"""DPGS HQ notifications (2026-12-10, Shane): web push to phones and PCs that turned them on in the app (Me › Notifications).

Topics, each switched on or off per device:
  rides  a rideout (Discord scheduled event) has started
  crew   someone passed their tryout and joined the crew
  ranks  the weekly leaderboard has reset (who won, where you finished)
Keys and subscriptions: hq_push.json (gitignored). A device whose subscription is gone (404/410) is dropped.
While the site is private (hqweb.private) only Shane can sign in, so only his devices get anything.
"""
from __future__ import annotations

import asyncio
import base64
import json
from urllib.parse import urlsplit
import logging
import time
from pathlib import Path

log = logging.getLogger("inspect-bot.hqpush")
FILE = Path(__file__).resolve().parent / "hq_push.json"
TOPICS = {"rides": "Rideouts starting", "crew": "New riders joining the crew", "ranks": "Weekly leaderboard results"}
CONTACT = "https://dpgs-hq.tailnet.ts.net"   # VAPID contact: the site itself (no personal address). Apple rejects mailto:…@invalid.example with 403 BadJwtToken (found 2026-12-11)


class Push:
    def __init__(self):
        try:
            self.st = json.loads(FILE.read_text())
        except (OSError, ValueError):
            self.st = {}
        self.st.setdefault("subs", {})      # endpoint -> {"uid": int, "sub": {...}, "topics": [...], "t": time}
        if "key" not in self.st:
            self.new_key()

    def new_key(self):
        from cryptography.hazmat.primitives import serialization
        from py_vapid import Vapid
        v = Vapid()
        v.generate_keys()
        self.st["key"] = v.private_pem().decode()
        raw = v.public_key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
        self.st["public"] = base64.urlsafe_b64encode(raw).decode().rstrip("=")
        self.save()

    def save(self):
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.st))
        tmp.chmod(0o600)
        tmp.replace(FILE)

    @property
    def public(self) -> str:
        return self.st["public"]

    def add(self, uid: int, sub: dict, topics: list[str], app: str | None = None) -> bool:
        ep = str(sub.get("endpoint", ""))
        if not ep.startswith("https://") or not isinstance(sub.get("keys"), dict):
            return False
        self.st["subs"][ep] = {"uid": uid, "sub": sub, "topics": [t for t in topics if t in TOPICS], "t": time.time(),
                               **({"app": app} if app else {})}
        if app == "v2":   # same member, same push service (same phone/PC in practice), old app: drop it, or each ping comes twice
            host = urlsplit(ep).netloc
            for old in [e for e, s in self.st["subs"].items()
                        if e != ep and s["uid"] == uid and s.get("app") != "v2" and urlsplit(e).netloc == host]:
                del self.st["subs"][old]
        self.save()
        return True

    def remove(self, uid: int, endpoint: str):
        s = self.st["subs"].get(endpoint)
        if s and s["uid"] == uid:
            del self.st["subs"][endpoint]
            self.save()

    def topics_for(self, endpoint: str, uid: int) -> list[str] | None:
        s = self.st["subs"].get(endpoint)
        return s["topics"] if s and s["uid"] == uid else None

    def _send_one(self, sub: dict, payload: str) -> int:
        from pywebpush import WebPushException, webpush
        try:
            if not getattr(self, "vapid", None):
                from py_vapid import Vapid
                self.vapid = Vapid.from_pem(self.st["key"].encode())
            webpush(sub, payload, vapid_private_key=self.vapid, vapid_claims={"sub": CONTACT}, ttl=3600, timeout=10,
                    headers={"Urgency": "high"})   # deliver now, even in Low Power Mode (Apple holds back normal ones)
            return 201
        except WebPushException as e:
            code = getattr(e.response, "status_code", 0) or 0
            log.warning("push: %s refused (%s): %s", sub.get("endpoint", "?").split("/")[2], code, (getattr(e.response, "text", "") or "")[:200])
            return code
        except Exception:
            log.exception("push: send failed")
            return 0

    async def test(self, endpoint: str, title: str, body: str, url: str = "/") -> bool:
        s = self.st["subs"].get(endpoint)
        if not s:
            return False
        code = await asyncio.to_thread(self._send_one, s["sub"], json.dumps({"title": title, "body": body, "url": url, "tag": "test"}))
        if code in (404, 410):
            self.st["subs"].pop(endpoint, None)
            self.save()
        return code == 201

    async def send(self, topic: str, title: str, body: str, url: str = "/", only=None, per_user=None):
        """To every device with this topic on (topic None = every device, whatever it picked: Shane's "notify everyone").
        only: a set of member ids allowed (None = all signed-in devices). per_user: uid -> body override (e.g. "You finished #3").
        Returns how many devices took it."""
        gone, sent = [], 0
        for ep, s in list(self.st["subs"].items()):
            if (topic is not None and topic not in s["topics"]) or (only is not None and s["uid"] not in only):
                continue
            payload = json.dumps({"title": title, "body": (per_user or {}).get(s["uid"], body), "url": url, "tag": topic or "news"})
            code = await asyncio.to_thread(self._send_one, s["sub"], payload)
            if code in (404, 410):
                gone.append(ep)
            sent += code == 201
        for ep in gone:
            self.st["subs"].pop(ep, None)
        if gone:
            self.save()
        return sent
