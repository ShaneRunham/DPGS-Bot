"""🪪 Make my plate (plate wall button): the form, and the plate landing in #bot-cmds with a link back."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import plates  # noqa: E402


def box(plates_st=None):
    b = plates.Plates.__new__(plates.Plates)
    b.st = {"plates": plates_st or {}}
    b.rec = lambda uid: b.st["plates"].get(str(uid))
    return b


def it(cid, data=None, channel=None, guild=None):
    i = mock.MagicMock()
    i.data = {"custom_id": cid, **(data or {})}
    i.user = NS(id=5)
    i.channel, i.guild = channel, guild
    i.response.send_modal = mock.AsyncMock()
    i.response.send_message = mock.AsyncMock()
    return i


class Button(unittest.IsolatedAsyncioTestCase):
    async def test_button_opens_form_with_current_text(self):
        b = box({"5": {"text": "BLACKI"}})
        i = it("pl:make")
        self.assertTrue(await b.handle(i))
        form = i.response.send_modal.call_args[0][0]
        self.assertEqual(form.children[0].default, "BLACKI")
        self.assertEqual(form.children[0].max_length, 8)

    async def test_form_posts_in_bot_cmds(self):
        cmds = NS(name="🤖・bot-cmds")
        g = NS(text_channels=[NS(name="🪪・plate-wall"), cmds])
        b = box()
        b.command = mock.AsyncMock()
        i = it("pl:makeform", {"components": [{"components": [{"custom_id": "pl:text", "value": "DPGS 1"}]}]}, guild=g)
        self.assertTrue(await b.handle(i))
        b.command.assert_awaited_once_with(i, "DPGS 1", post_to=cmds)

    def test_wall_button(self):
        v = plates.make_view()
        self.assertEqual(v.children[0].custom_id, "pl:make")


if __name__ == "__main__":
    unittest.main()
