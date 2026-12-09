"""Offline tests for helpdesk.py: real-sounding member questions land on the right handbook entry."""
import re
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import handbook  # noqa: E402
import helpdesk  # noqa: E402

ASKS = {  # what members might type -> the entry it should answer
    "how do i verify": "verify",
    "how do i get verified": "verify",
    "how to link my roblox": "verify",
    "verfy pls": "verify",
    "verify isnt working": "verify-stuck",
    "i cant see any channels": "verify-stuck",
    "bloxlink button does nothing": "verify-stuck",
    "how do i change my nickname": "name",
    "wrong roblox account linked": "name",
    "what commands does the bot have": "commands",
    "someone is being toxic who do i tell": "staff",
    "how do i report someone": "staff",
    "how do i start a ride": "ride-start",
    "anyone wanna ride, how do i call one": "ride-start",
    "when is the next rideout": "rideout",
    "how do i join rideouts": "rideout",
    "rules for rides": "ride-rules",
    "can i ram people": "ride-rules",
    "how do i challenge someone to a 1v1": "battles",
    "how do battles work": "battles",
    "how do i add my bike to my garage": "garage",
    "how do i get a number plate": "plate",
    "how do i make a plate": "plate",
    "how do i make a licence plate": "plate",
    "how do i change my plate font": "plate-change",
    "can i change my plate text": "plate-change",
    "it says my plate is taken": "plate-refused",
    "why was my plate impounded": "plate-impound",
    "how do i trade": "trade-post",
    "how do i sell my bike": "trade-post",
    "how do i bump my listing": "trade-post",
    "how do i mark my trade as done": "trade-done",
    "i got scammed": "trade-safe",
    "can i trade for robux": "trade-safe",
    "how do i get trade boss": "trader-rank",
    "how much is my bike worth": "trade-values",
    "is this a good deal": "trade-values",
    "how do i level up": "xp",
    "how does xp work": "xp",
    "how do i get road legend": "badges",
    "how do i rank up": "crew-rank",
    "when are tryouts": "crew-rank",
    "what are the rules": "rules",
    "too many pings, how do i turn them off": "pings",
    "how do i post a clip": "media",
    "how do i enter the giveaway": "giveaways",
    "what is the activity check": "checkin",
    "i have an idea for the server": "suggest",
    "where is main chat": "channels",
    "what is the trap channel": "trap",
    "when is the next giveaway": "giveaways",
    "when is the next activity check": "checkin",
    "when is the next rideout": "rideout",
    "when do i get my next badge": "badges",
    "how do i change my plate": "plate-change",
    "how do i trade safely": "trade-safe",
    "how do i sell or trade": "trade-post",
}
UNKNOWN = ["what's the capital of france", "lol", "hello", "whats the weather like", "who won the football"]


class Match(unittest.TestCase):
    def test_member_questions(self):
        import plates
        with mock.patch.object(helpdesk.time, "time", return_value=plates.NEW_AT - 3600):   # answers as before the launches
            self._member_questions()

    def _member_questions(self):
        wrong = {q: (helpdesk.match(q)[0], want, helpdesk.score(q)[:3]) for q, want in ASKS.items()
                 if helpdesk.live(want) and helpdesk.match(q)[0] != want}   # answers switched off by a flag are skipped
        self.assertEqual(wrong, {})

    def test_off_topic_gets_no_answer(self):
        for q in UNKNOWN:
            self.assertIsNone(helpdesk.match(q)[0], (q, helpdesk.score(q)[:3]))

    def test_every_question_finds_itself(self):
        for e in handbook.ENTRIES:
            if not helpdesk.live(e["id"]):
                continue   # launch-timed entries: tests.Launches
            self.assertEqual(helpdesk.match(e["q"])[0], e["id"], e["q"])


class Handbook(unittest.TestCase):
    def test_entries_fit_discord(self):
        ids = [e["id"] for e in handbook.ENTRIES]
        self.assertEqual(len(ids), len(set(ids)))
        for e in handbook.ENTRIES:
            self.assertIn(e["topic"], handbook.TOPICS)
            self.assertLessEqual(len(e["q"]), 80)            # button label
            self.assertLessEqual(len(e["a"]), 3500)
        for t in handbook.TOPICS:
            self.assertLessEqual(sum(e["topic"] == t for e in handbook.ENTRIES), 25)   # one select menu

    def test_no_staff_only_topics(self):
        text = " ".join(e["a"] for e in handbook.ENTRIES).lower()
        for word in ("strike", "staff-log", "softban", "trade ban them", "apps ›"):
            self.assertNotIn(word, text)

    def test_channel_links_are_real_channels(self):
        import cards
        known = set(cards.MAP) | {"main vc", "rideout vc", "tryout vc"}
        for e in handbook.ENTRIES:
            for name in re.findall(r"#\{([^}]+)\}", e["a"]):
                self.assertIn(name.lower(), known, e["id"])


class Related(unittest.TestCase):
    def test_related_stay_in_topic(self):
        for e in handbook.ENTRIES:
            if not helpdesk.live(e["id"]):
                continue
            rel = helpdesk.related(e["id"])
            self.assertNotIn(e["id"], rel)
            self.assertTrue(all(helpdesk.BY_ID[x]["topic"] == e["topic"] for x in rel), e["id"])
            self.assertEqual(len(rel), 2, e["id"])


def desk(tmp=None):
    from unittest import mock
    d = Path(tmp or "/nonexistent") / "helpdesk.json"
    with mock.patch.object(helpdesk, "FILE", d):
        return helpdesk.HelpDesk(mock.MagicMock())


class Abuse(unittest.TestCase):
    def test_rate_limit_per_person(self):
        h = desk()
        n, window = helpdesk.ASK_LIMIT
        self.assertFalse(any(h.too_fast(1, 1000 + i) for i in range(n)))
        self.assertTrue(h.too_fast(1, 1000 + n))
        self.assertFalse(h.too_fast(2, 1000 + n))             # someone else isn't affected
        self.assertFalse(h.too_fast(1, 1000 + window + 1))     # and it wears off

    def test_log_flood_is_capped(self):
        h = desk()
        now = 50_000
        for i in range(10):    # one person spamming different questions
            if h.worth_logging(7, f"what about thing number {i} please", now):
                h.st["unanswered"].append({"at": now, "user": 7, "q": f"what about thing number {i} please"})
        self.assertEqual(len(h.st["unanswered"]), helpdesk.LOG_USER)
        for uid in range(100, 200):   # a raid of many accounts
            q = f"random question from {uid} here"
            if h.worth_logging(uid, q, now):
                h.st["unanswered"].append({"at": now, "user": uid, "q": q})
        self.assertEqual(len(h.st["unanswered"]), helpdesk.LOG_ALL)
        self.assertTrue(h.worth_logging(7, "a brand new question an hour later", now + 3601))

    def test_junk_and_repeats_not_logged(self):
        h = desk()
        for q in ("lol", "?", "aaaa", "   ", "help"):
            self.assertFalse(h.worth_logging(1, q, 0), q)
        h.st["unanswered"].append({"at": 0, "user": 1, "q": "how do i get a pet dragon"})
        self.assertFalse(h.worth_logging(2, "How do I get a PET dragon??", 60))

    def test_quoted_text_is_defused(self):
        out = helpdesk.clean("@everyone **hi**\n\n# fake header <@123> " + "x" * 500)
        self.assertNotIn("\n", out)
        self.assertNotIn("@everyone", out.replace("@\u200beveryone", ""))
        self.assertNotIn("**hi**", out)
        self.assertLessEqual(len(out), helpdesk.MAX_Q * 2)

    def test_huge_question_is_quick_and_safe(self):
        import time as t
        start = t.perf_counter()
        helpdesk.match("plate " * 5000 + "verfy trde scamm " * 2000)
        self.assertLess(t.perf_counter() - start, 0.5)
        self.assertEqual(helpdesk.match(""), (None, []))
        self.assertEqual(helpdesk.match("🙂🙂🙂 !!! ..."), (None, []))

    def test_corrupt_state_file_doesnt_stop_the_bot(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for junk in ("{not json", "[1, 2]", ""):
                (Path(tmp) / "helpdesk.json").write_text(junk)
                h = desk(tmp)
                self.assertEqual(h.st["unanswered"], [])

    def test_form_text_both_payload_shapes(self):
        row = {"components": [{"type": 1, "components": [{"type": 4, "custom_id": "hd:text", "value": "hi there"}]}]}
        label = {"components": [{"type": 18, "component": {"type": 4, "custom_id": "hd:text", "value": "hi there"}}]}
        self.assertEqual(helpdesk.form_text(row), "hi there")
        self.assertEqual(helpdesk.form_text(label), "hi there")
        self.assertEqual(helpdesk.form_text({}), "")


class Buttons(unittest.IsolatedAsyncioTestCase):
    async def press(self, data, user_id=helpdesk.SHANE, mode="on"):
        from unittest import mock
        import os
        it = mock.MagicMock()
        it.data, it.user.id, it.guild = data, user_id, None
        it.response.send_message = mock.AsyncMock()
        it.response.send_modal = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"HELP_DESK": mode}):
            handled = await desk().handle(it)
        return handled, it

    async def test_forged_or_old_ids_get_a_polite_reply(self):
        for data in ({"custom_id": "hd:q", "values": ["../../etc"]}, {"custom_id": "hd:q"},
                     {"custom_id": "hd:a:nope"}, {"custom_id": "hd:t:nope"}, {"custom_id": "hd:"}):
            handled, it = await self.press(data)
            self.assertTrue(handled)
            self.assertIn("out of date", it.response.send_message.call_args.args[0])

    async def test_preview_is_shane_only(self):
        handled, it = await self.press({"custom_id": "hd:ask"}, user_id=42, mode="shane")
        self.assertTrue(handled)
        it.response.send_modal.assert_not_called()
        handled, it = await self.press({"custom_id": "hd:ask"}, user_id=helpdesk.SHANE, mode="shane")
        it.response.send_modal.assert_called_once()

    async def test_off_means_off(self):
        handled, it = await self.press({"custom_id": "hd:a:verify"}, user_id=helpdesk.SHANE, mode="off")
        self.assertIn("isn't open", it.response.send_message.call_args.args[0])

    async def test_other_features_buttons_ignored(self):
        handled, _ = await self.press({"custom_id": "pl:style:1"})
        self.assertFalse(handled)


class Launches(unittest.TestCase):
    """plate-new / plate-extras appear only after plates.NEW_AT / ADD_AT."""
    def at(self, when):
        from unittest import mock
        return mock.patch.object(helpdesk.time, "time", return_value=when)

    def test_hidden_before_launch(self):
        import plates
        with self.at(plates.NEW_AT - 60):
            self.assertNotEqual(helpdesk.match("how do i get the christmas jumper plate")[0], "plate-new")
            self.assertNotIn("plate-new", [x for _, x in helpdesk.score("uk plate")])
            self.assertNotIn("plate-extras", helpdesk.related("plate"))

    def test_answered_after_launch(self):
        import plates
        with self.at(plates.ADD_AT + 60):
            for q, want in {"how do i get the christmas jumper plate": "plate-new", "uk plate": "plate-new",
                            "how do i get a trade plate": "plate-new", "where is glow in the dark": "plate-extras",
                            "how do i get chrome letters": "plate-extras", "where are frames and stickers": "plate-extras",
                            "my slogan disappeared": "plate-extras", "why cant i pick neon": "plate-extras",
                            "how do i get camo plate": "plate-extras", "how do i make a plate": "plate",
                            "how do i change my plate": "plate-change"}.items():
                self.assertEqual(helpdesk.match(q)[0], want, (q, helpdesk.score(q)[:3]))
            for q, want in {"what are the level badges": "badges-v2", "how do i get absolute menace": "badges-v2",
                            "what level is fed dodger": "badges-v2"}.items():
                self.assertEqual(helpdesk.match(q)[0], want, (q, helpdesk.score(q)[:3]))
            for e in handbook.ENTRIES:
                if helpdesk.live(e["id"]):
                    self.assertEqual(helpdesk.match(e["q"])[0], e["id"], e["q"])
            self.assertFalse(helpdesk.live("badges"))


if __name__ == "__main__":
    unittest.main()
