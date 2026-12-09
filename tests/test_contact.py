"""🆘 Contact staff (contact.py): one open request each, cooldown, who's pinged, who can close."""
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import contact  # noqa: E402


def box(st=None):
    b = contact.Contact.__new__(contact.Contact)
    b.bot = NS(guild=lambda: None)
    b.st = st or {"open": {}, "last": {}}
    b.save = lambda: None
    return b


def role(name):
    return NS(name=name, mention=f"<@&{name}>")


def it(user, guild=None, channel=None):
    i = mock.MagicMock()
    i.user, i.guild, i.channel = user, guild, channel
    i.response.send_message = mock.AsyncMock()
    i.response.send_modal = mock.AsyncMock()
    i.response.defer = mock.AsyncMock()
    i.response.edit_message = mock.AsyncMock()
    i.response.is_done = lambda: False
    i.followup.send = mock.AsyncMock()
    return i


def user(uid=5, *roles, admin=False):
    return NS(id=uid, roles=[role(r) for r in roles], display_name="Rider", mention=f"<@{uid}>",
              guild_permissions=NS(administrator=admin), send=mock.AsyncMock())


class Rules(unittest.IsolatedAsyncioTestCase):
    def test_form_values(self):
        data = {"components": [{"components": [{"custom_id": "cs:about", "value": " Report "}]},
                               {"components": [{"custom_id": "cs:details", "value": "he scammed me"}]}]}
        self.assertEqual(contact.form_values(data), {"cs:about": "Report", "cs:details": "he scammed me"})

    def test_cooldown(self):
        b = box({"open": {}, "last": {"5": 1000.0}})
        self.assertGreater(b.wait(5, now=1000 + 60), 0)
        self.assertEqual(b.wait(5, now=1000 + contact.COOLDOWN + 1), 0)
        self.assertEqual(b.wait(6, now=1000), 0)

    def test_staff_is_co_owner_and_up(self):
        self.assertTrue(contact.is_staff(user(1, "Co-Owner")))
        self.assertTrue(contact.is_staff(user(1, "Founder 👑")))
        self.assertTrue(contact.is_staff(user(1, admin=True)))
        self.assertFalse(contact.is_staff(user(1, "Higher Ups")))
        self.assertFalse(contact.is_staff(user(1, "Verified")))

    @mock.patch.dict(os.environ, {"CONTACT": "off"})
    async def test_off_does_nothing(self):
        i = it(user())
        await box().open_form(i)
        i.response.send_modal.assert_not_called()

    @mock.patch.dict(os.environ, {"CONTACT": "on"})
    async def test_one_open_request(self):
        t = NS(id=99, archived=False, mention="<#99>")
        g = NS(get_thread=lambda tid: t if tid == 99 else None)
        i = it(user(), guild=g)
        await box({"open": {"5": 99}, "last": {}}).open_form(i)
        i.response.send_modal.assert_not_called()
        self.assertIn("already", i.response.send_message.call_args[0][0])

    @mock.patch.dict(os.environ, {"CONTACT": "on"})
    async def test_archived_thread_frees_the_slot(self):
        t = NS(id=99, archived=True)
        g = NS(get_thread=lambda tid: t)
        b = box({"open": {"5": 99}, "last": {}})
        i = it(user(), guild=g)
        await b.open_form(i)
        i.response.send_modal.assert_called_once()
        self.assertNotIn("5", b.st["open"])

    async def run_create(self, env):
        with mock.patch.dict(os.environ, {"CONTACT": env}):
            thread = NS(id=77, mention="<#77>", send=mock.AsyncMock())
            ch = NS(name="❓・help-desk", create_thread=mock.AsyncMock(return_value=thread))
            g = NS(text_channels=[ch], roles=[role("Co-Owner"), role("Owner 🌐"), role("Founder 👑"), role("Higher Ups")],
                   get_thread=lambda tid: None)
            u = user(contact.SHANE if env == "shane" else 5)
            b = box()
            i = it(u, guild=g)
            await b.create(i, {"cs:about": "Report", "cs:details": "someone scammed me in trades"})
            return b, thread, ch, i, u

    async def test_create_pings_co_owner_and_up(self):
        b, thread, ch, i, u = await self.run_create("on")
        self.assertEqual(ch.create_thread.call_args.kwargs["type"], discord.ChannelType.private_thread)
        first = thread.send.call_args_list[0]
        self.assertIn("<@&Co-Owner>", first.args[0])
        self.assertIn("<@&Founder 👑>", first.args[0])
        self.assertNotIn("Higher Ups", first.args[0])
        self.assertEqual(b.st["open"][str(u.id)], 77)
        self.assertIn("<#77>", i.followup.send.call_args[0][0])

    async def test_preview_pings_nobody(self):
        b, thread, *_ = await self.run_create("shane")
        self.assertNotIn("<@&", thread.send.call_args_list[0].args[0])

    async def test_close_rules(self):
        t = NS(id=77, name="🆘 Rider", send=mock.AsyncMock(), edit=mock.AsyncMock())
        member = user(5)
        g = NS(get_member=lambda uid: member)
        b = box({"open": {"5": 77}, "last": {}})
        stranger = it(user(8, "Verified"), guild=g, channel=t)
        await b.close(stranger, 5)
        t.edit.assert_not_called()                      # random members can't close it
        staff = it(user(1, "Co-Owner"), guild=g, channel=t)
        await b.close(staff, 5)
        self.assertTrue(t.edit.call_args.kwargs["archived"])
        self.assertTrue(t.edit.call_args.kwargs["name"].startswith("✅ "))
        self.assertNotIn("5", b.st["open"])
        member.send.assert_called_once()                # the member hears it's closed


if __name__ == "__main__":
    unittest.main()
