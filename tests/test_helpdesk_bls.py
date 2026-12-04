"""BLS game topic (handbook draft entries): hidden until HELP_BLS=on, and when on it answers BLS questions without
stealing DPGS ones (e.g. "how do i level up" stays DPGS XP)."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import handbook  # noqa: E402
import helpdesk  # noqa: E402

ASKS = {"how do i wheelie": "bls-wheelie", "how to wheelie on pc": "bls-wheelie", "wheelie on controller": "bls-wheelie",
        "how do i redeem codes": "bls-codes", "how do i make a crew in bls": "bls-crew",
        "how do i join dpgs in game": "bls-dpgs", "i got banned from bls": "bls-help", "how do i appeal a ban": "bls-help",
        "how do i become a cop": "bls-police", "how do i join the police": "bls-police", "what maps are there": "bls-maps",
        "how do i get money fast": "bls-cash", "can i play on xbox": "bls-devices", "how do i get new bikes": "bls-bikes",
        "when is the next update": "bls-update", "how do i level up in bls": "bls-level", "how do i level up": "xp",
        "how do i trade": "trade-post", "how do i trade safely": "trade-safe", "how does trading work in bls": "bls-trade",
        "how do i make a plate": "plate", "how do i become bls staff": "bls-staff",
        "how do i get the dpgs tag": "server-tag", "how do i use the server tag": "server-tag", "my media post got deleted": "media-gone", "why did my message in media disappear": "media-gone", "where did my trade go": "trade-gone", "my trade post disappeared": "trade-gone", "why cant i post in trades": "trade-slow", "what do boosters get": "boosters", "i won the giveaway": "giveaway-prize", "how do i claim my prize": "giveaway-prize", "how do i become a content creator for bls": "bls-cc", "i found a bug": "bls-bug", "where do i report a bug": "bls-bug", "can my friend ride on the back": "bls-passenger", "can i ride passenger": "bls-passenger", "where do i get gas": "bls-fuel", "how do i refuel": "bls-fuel", "is there a list of all bikes": "bls-bikelist", "how do i get the dpgs tag in game": "bls-dpgs", "how do i report someone": "staff", "when is the next giveaway": "giveaways"}


class BLSTopic(unittest.TestCase):
    def test_hidden_when_off(self):
        with mock.patch.dict(os.environ, {"HELP_BLS": "off"}):
            self.assertFalse(helpdesk.live("bls-wheelie"))
            self.assertNotEqual(helpdesk.match("how do i wheelie")[0], "bls-wheelie")
            self.assertNotIn("hd:t:bls", [b.custom_id for b in helpdesk.panel_view().children])

    def test_answers_when_on(self):
        with mock.patch.dict(os.environ, {"HELP_BLS": "on"}):
            wrong = {q: (helpdesk.match(q)[0], w) for q, w in ASKS.items() if helpdesk.match(q)[0] != w}
            self.assertEqual(wrong, {})
            self.assertIn("hd:t:bls", [b.custom_id for b in helpdesk.panel_view().children])
            for e in handbook.ENTRIES:
                if e.get("draft"):
                    self.assertEqual(helpdesk.match(e["q"])[0], e["id"], e["q"])


if __name__ == "__main__":
    unittest.main()
