"""Pick-your-pings DM on verify (selfroles.verified_dm) and ping buttons pressed in DMs."""
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import selfroles  # noqa: E402


def member(roles=()):
    m = mock.MagicMock()
    m.roles = list(roles); m.display_name = "Rider"; m.send = mock.AsyncMock()
    m.guild.roles = [NS(name=n) for n in ("Announcements", "Rideouts", "Battles", "Polls", "Giveaways", "Trades")]
    return m


class VerifiedDM(unittest.IsolatedAsyncioTestCase):
    async def test_off_by_default(self):
        m = member()
        with mock.patch.dict(os.environ, {"PING_DM": "off"}):
            await selfroles.SelfRoles().verified_dm(m)
        m.send.assert_not_called()

    async def test_sent_when_on_and_no_pings(self):
        m = member()
        with mock.patch.dict(os.environ, {"PING_DM": "on"}):
            await selfroles.SelfRoles().verified_dm(m)
        m.send.assert_called_once()

    async def test_not_sent_if_they_already_have_one(self):
        m = member()
        m.roles = [m.guild.roles[1]]
        with mock.patch.dict(os.environ, {"PING_DM": "on"}):
            await selfroles.SelfRoles().verified_dm(m)
        m.send.assert_not_called()

    async def test_dm_button_without_server_membership(self):
        g = mock.MagicMock(); g.get_member.return_value = None
        it = mock.MagicMock(); it.guild = None; it.type = __import__("discord").InteractionType.component
        it.data = {"custom_id": "sr:rideouts"}; it.response.send_message = mock.AsyncMock()
        self.assertTrue(await selfroles.SelfRoles(lambda: g).handle(it))
        self.assertIn("DPGS server", it.response.send_message.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
