"""DPGS HQ website (hqweb.py): signed tokens, one-time login links, sessions, staff-only actions."""
import asyncio
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

from aiohttp.test_utils import make_mocked_request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hqweb  # noqa: E402

TMP = Path(tempfile.mkdtemp()) / "hq_secret"


def member(uid=5, roles=("Verified",)):
    return NS(id=uid, bot=False, roles=[NS(name=r) for r in roles], display_name="Rider", name="rider")


def hq(members=()):
    h = hqweb.HQ(NS(guild=lambda: NS(id=1, get_member=lambda uid: next((m for m in members if m.id == uid), None))))
    return h


@mock.patch.object(hqweb, "SECRET_FILE", TMP)
class Tokens(unittest.TestCase):
    def test_sign_roundtrip_and_tamper(self):
        t = hqweb.sign("s:5:999")
        self.assertEqual(hqweb.unsign(t), "s:5:999")
        body, mac = t.split(".")
        self.assertIsNone(hqweb.unsign(body + "x." + mac))
        self.assertIsNone(hqweb.unsign("garbage"))

    def test_login_link_works_once(self):
        h = hq([member()])
        url = h.link_for(5)
        req = make_mocked_request("GET", url.split(hqweb.base_url())[1])
        r = asyncio.run(h.login(req))
        self.assertEqual(r.status, 302)
        self.assertIn("hq", r.cookies)
        again = asyncio.run(h.login(make_mocked_request("GET", url.split(hqweb.base_url())[1])))
        self.assertIn("expired or was already used", again.text)

    def test_expired_link(self):
        h = hq([member()])
        t = hqweb.sign(f"login:5:{int(time.time()) - 1}:abc")
        r = asyncio.run(h.login(make_mocked_request("GET", f"/login?t={t}")))
        self.assertIn("expired", r.text)

    def test_private_means_shane_only(self):
        shane, other = member(hqweb.SHANE), member(5)
        h = hq([shane, other])
        tok = lambda uid: hqweb.sign(f"s:{uid}:{int(time.time()) + 60}")
        with mock.patch.dict(os.environ, {"HQ_PUBLIC": "off"}):
            self.assertIs(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={tok(hqweb.SHANE)}"})), shane)
            self.assertIsNone(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={tok(5)}"})))

    def test_staff_test_lets_testers_in_only(self):
        shane, staff, rider = member(hqweb.SHANE), member(000000000000000000), member(7)
        h = hq([shane, staff, rider])
        tok = lambda uid: hqweb.sign(f"s:{uid}:{int(time.time()) + 60}")
        req = lambda uid: make_mocked_request("GET", "/", headers={"Cookie": f"hq={tok(uid)}"})
        with mock.patch.dict(os.environ, {"HQ_PUBLIC": "staff"}), mock.patch.object(hqweb.crew, "is_staff", lambda m: True):
            self.assertIs(h.member(req(hqweb.SHANE)), shane)
            self.assertIs(h.member(req(000000000000000000)), staff)
            self.assertIsNone(h.member(req(7)))          # other staff (e.g. bobbyyy) wait for launch
            self.assertTrue(hqweb.private())

    def test_launch_is_crew_only(self):
        with mock.patch.dict(os.environ, {"HQ_PUBLIC": "on"}), mock.patch.object(hqweb.crew, "is_staff", lambda m: False):
            with mock.patch.object(hqweb.crew, "rank_of", lambda m: None):
                self.assertFalse(hqweb.allowed(member(9)))       # verified but never passed a tryout
                self.assertTrue(hqweb.allowed(member(hqweb.SHANE)))
            with mock.patch.object(hqweb.crew, "rank_of", lambda m: hqweb.crew.CERTI):
                self.assertTrue(hqweb.allowed(member(9)))

    def test_no_staff_members_use_the_app_but_not_as_staff(self):
        with mock.patch.dict(os.environ, {"HQ_PUBLIC": "on"}), mock.patch.object(hqweb.crew, "is_staff", lambda m: True):
            for uid in hqweb.NO_STAFF:
                self.assertTrue(hqweb.allowed(member(uid)))
                self.assertFalse(hqweb.app_staff(member(uid)))
            self.assertTrue(hqweb.app_staff(member(hqweb.SHANE)))

    @mock.patch.dict(os.environ, {"HQ_PUBLIC": "on"})
    @mock.patch.object(hqweb.crew, "rank_of", lambda m: hqweb.crew.PROSPECT if m.id == 5 else None)
    @mock.patch.object(hqweb.crew, "is_staff", lambda m: False)
    def test_session_needs_verified_member(self):
        ok, outsider = member(5), member(6, roles=())
        h = hq([ok, outsider])
        good = hqweb.sign(f"s:5:{int(time.time()) + 60}")
        self.assertIs(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={good}"})), ok)
        bad = hqweb.sign(f"s:6:{int(time.time()) + 60}")
        self.assertIsNone(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={bad}"})))
        old = hqweb.sign(f"s:5:{int(time.time()) - 1}")
        self.assertIsNone(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={old}"})))
        left = hqweb.sign(f"s:7:{int(time.time()) + 60}")
        self.assertIsNone(h.member(make_mocked_request("GET", "/", headers={"Cookie": f"hq={left}"})))

    def test_code_login_once(self):
        h = hq([member()])
        code = h.code_for(5)
        self.assertEqual(len(code), 6)
        async def post(c):
            req = make_mocked_request("POST", "/login", headers={"Content-Type": "application/x-www-form-urlencoded"})
            req.post = mock.AsyncMock(return_value={"code": c})
            return await h.login_code(req)
        r = asyncio.run(post(" " + code.lower()))          # typed in lower case with a space: still works
        self.assertEqual(r.status, 302)
        self.assertIn("hq", r.cookies)
        self.assertIn("That code didn", asyncio.run(post(code)).text)   # used up
        self.assertIn("That code didn", asyncio.run(post("ZZZZZZ")).text)

    def test_manifest_is_installable(self):
        m = hqweb.MANIFEST
        self.assertEqual(m["display"], "standalone")
        self.assertTrue(any(i["sizes"] == "512x512" for i in m["icons"]))
        self.assertTrue(any(i.get("purpose") == "maskable" for i in m["icons"]))

    def test_actions_need_staff_and_header(self):
        h = hq([member()])
        req = make_mocked_request("POST", "/api/count", headers={"X-HQ": "1"}, match_info={"action": "count"})
        req["m"] = member()
        with mock.patch.object(hqweb.crew, "is_staff", lambda m: False):
            self.assertEqual(asyncio.run(h.api(req)).status, 403)
        req2 = make_mocked_request("POST", "/api/count", match_info={"action": "count"})
        req2["m"] = member()
        with mock.patch.object(hqweb.crew, "is_staff", lambda m: True):
            self.assertEqual(asyncio.run(h.api(req2)).status, 403)     # no X-HQ header: cross-site form


class Bombproof(unittest.TestCase):
    def test_names_cannot_become_code(self):
        html = hqweb.act("/api/nudge", {"uid": "5"}, "Nudge", confirm="Send O'Neil\"><script>alert(1)</script> a DM?")
        self.assertNotIn("<script>", html)
        self.assertNotIn("onclick", html)
        self.assertIn("&#x27;", html)          # the apostrophe is escaped, so the button still works

    @mock.patch.object(hqweb, "SECRET_FILE", TMP)
    def test_login_never_redirects_off_site(self):
        h = hq([member()])
        for bad in ("//evil.com", "/\\evil.com", "https://evil.com", "/%0d%0aSet-Cookie:x"):
            t = hqweb.sign(f"login:5:{int(time.time()) + 60}:{bad[:3]}x{len(bad)}")
            from urllib.parse import quote
            r = asyncio.run(h.login(make_mocked_request("GET", f"/login?t={t}&next={quote(bad)}")))
            self.assertNotIn("\r", r.headers["Location"]); self.assertNotIn("\n", r.headers["Location"])
            self.assertFalse(r.headers["Location"].startswith(("//", "http", "/\\")))

    def test_code_guessing_locks_out(self):
        h = hq([member()])
        async def post(c):
            req = make_mocked_request("POST", "/login", headers={"Content-Type": "application/x-www-form-urlencoded"})
            req.post = mock.AsyncMock(return_value={"code": c})
            return await h.login_code(req)
        for _ in range(10):
            asyncio.run(post("AAAAAA"))
        real = h.code_for(5)
        self.assertIn("Too many wrong codes", asyncio.run(post(real)).text)

    def test_guessing_only_locks_the_guesser(self):
        h = hq([member()])
        async def post(c, ip):
            req = make_mocked_request("POST", "/login", headers={"Content-Type": "application/x-www-form-urlencoded", "X-Forwarded-For": ip})
            req.post = mock.AsyncMock(return_value={"code": c})
            return await h.login_code(req)
        for _ in range(30):
            asyncio.run(post("AAAAAA", "203.0.113.9"))
        self.assertEqual(asyncio.run(post(h.code_for(5), "198.51.100.7")).status, 302)   # someone else still gets in

    def test_security_headers(self):
        csp = hqweb.SECURITY_HEADERS["Content-Security-Policy"]
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertNotIn("'unsafe-inline'", csp.split("script-src")[1].split(";")[0])
        self.assertEqual(hqweb.SECURITY_HEADERS["X-Frame-Options"], "DENY")

    def test_starting_up_page_while_discord_connects(self):
        h = hqweb.HQ(NS(guild=lambda: None))
        req = make_mocked_request("GET", "/")
        r = asyncio.run(h.guard(req, mock.AsyncMock()))
        self.assertEqual(r.status, 503)
        self.assertIn("starting up", r.text)
        self.assertEqual(r.headers["X-Frame-Options"], "DENY")


class NewFeatures(unittest.TestCase):
    def test_member_api_needs_header(self):
        h = hq([member()])
        req = make_mocked_request("POST", "/api/m/push-topics", match_info={"action": "push-topics"})
        req["m"] = member()
        self.assertEqual(asyncio.run(h.mapi(req)).status, 403)

    def test_push_rejects_bad_subscription(self):
        import hqpush
        with mock.patch.object(hqpush, "FILE", Path(tempfile.mkdtemp()) / "p.json"):
            p = hqpush.Push()
            self.assertFalse(p.add(5, {"endpoint": "http://plain"}, ["rides"]))
            self.assertTrue(p.add(5, {"endpoint": "https://fcm.example/x", "keys": {"p256dh": "a", "auth": "b"}}, ["rides", "evil"]))
            self.assertEqual(p.topics_for("https://fcm.example/x", 5), ["rides"])
            self.assertIsNone(p.topics_for("https://fcm.example/x", 6))   # someone else's device

    def test_push_signs_with_the_saved_key(self):
        import hqpush
        from py_vapid import Vapid
        with mock.patch.object(hqpush, "FILE", Path(tempfile.mkdtemp()) / "p.json"):
            p = hqpush.Push()
            with mock.patch("pywebpush.webpush") as wp:
                self.assertEqual(p._send_one({"endpoint": "https://x"}, "{}"), 201)
            self.assertIsInstance(wp.call_args.kwargs["vapid_private_key"], Vapid)   # a PEM string made pywebpush fail (2026-12-10)

    def test_discord_text_made_plain(self):
        g = NS(get_member=lambda i: NS(display_name="Jay", name="jay") if i == 7 else None, get_channel=lambda i: None)
        out = hqweb.discord_plain("**Flood** by <@7> in <#9>\n-# hxxp://x", g)
        self.assertEqual(out, "Flood by @Jay in #channel\nhxxp://x")
        self.assertEqual(hqweb.discord_plain("Before: `<@7>`", g), "Before: @Jay")
        self.assertEqual(hqweb.discord_plain("After: <@\u200b7>", g), "After: @Jay")


class DiscordLogin(unittest.TestCase):
    def test_start_sends_to_discord_identify_only(self):
        h = hqweb.HQ(NS(guild=lambda: NS(id=1), application_id=42))
        with self.assertRaises(hqweb.web.HTTPFound) as cm:
            asyncio.run(h.auth_start(make_mocked_request("GET", "/auth/discord?next=/me")))
        loc = cm.exception.location
        self.assertTrue(loc.startswith("https://discord.com/oauth2/authorize?"))
        self.assertIn("client_id=42", loc); self.assertIn("scope=identify", loc)

    @mock.patch.object(hqweb, "SECRET_FILE", TMP)
    def test_bad_or_old_state_is_refused(self):
        h = hqweb.HQ(NS(guild=lambda: NS(id=1), application_id=42))
        for state in ("junk", hqweb.sign(f"oauth:{int(time.time()) - 5}:ab:Lw")):
            r = asyncio.run(h.auth_done(make_mocked_request("GET", f"/auth?code=x&state={state}")))
            self.assertIn("took too long", r.text)
        r = asyncio.run(h.auth_done(make_mocked_request("GET", "/auth?error=access_denied")))
        self.assertIn("cancelled", r.text)


class Stylesheet(unittest.TestCase):
    def test_brackets_balance(self):
        """A stray } once broke every style after it (the top bar fell apart, 2026-12-11)."""
        import re
        css = re.sub(r"/\*.*?\*/", "", hqweb.CSS, flags=re.S)
        depth = 0
        for i, ch in enumerate(css):
            depth += {"{": 1, "}": -1}.get(ch, 0)
            self.assertGreaterEqual(depth, 0, f"stray }} near: {css[max(0, i - 60):i + 1]!r}")
        self.assertEqual(depth, 0)


class Cache(unittest.TestCase):
    def test_stale_copy_served_while_refreshing(self):
        h = hq()
        calls = []
        async def fn():
            calls.append(1)
            return len(calls)
        async def run():
            first = await h.cached("k", 60, fn)                    # first call waits
            h.swr_store["k"] = (time.time() - 120, first)          # make it old
            stale = await h.cached("k", 60, fn)                    # old copy straight away...
            await asyncio.sleep(0)
            await asyncio.sleep(0)
            return first, stale, h.swr_store["k"][1]               # ...and the new one lands in the background
        self.assertEqual(asyncio.run(run()), (1, 1, 2))


class PlateMaker(unittest.TestCase):
    def test_options_not_offered_are_ignored(self):
        import plates
        pl = plates.Plates.__new__(plates.Plates)
        m = NS(id=5)
        with mock.patch.object(pl, "styles_for", lambda m: [("classic", "Classic"), ("navy", "Navy")]), \
             mock.patch.object(pl, "fonts_for", lambda m: plates.FONTS), \
             mock.patch.object(pl, "adds", lambda m: False), mock.patch.object(pl, "finishes_for", lambda m, s: {}):
            r = pl.web_apply(m, {"text": "X", "style": "classic"}, {"style": "gold", "font": "slab", "frame": "gold", "slogan": "HACKED", "letter": "pink"})
        self.assertEqual(r["style"], "classic")      # Gold is staff-only
        self.assertEqual(r["font"], "slab")
        self.assertNotIn("frame", r)                 # add-ons not open to them
        self.assertIsNone(r.get("slogan"))
        self.assertEqual(r["ink"], "pink")


if __name__ == "__main__":
    unittest.main()
