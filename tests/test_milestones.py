"""Server milestones (milestones.py): which step, posted once, no catch-up post, birthday once a year."""
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import milestones  # noqa: E402


def guild(people, bots=4):
    return NS(members=[NS(bot=False)] * people + [NS(bot=True)] * bots, text_channels=[])


def box(st=None):
    b = milestones.Milestones.__new__(milestones.Milestones)
    b.bot, b.st, b.save = None, dict(st or {}), lambda: None
    b.post = mock.AsyncMock()
    return b


class Steps(unittest.TestCase):
    def test_steps(self):
        self.assertEqual([milestones.step_for(n) for n in (39, 49, 50, 74, 75, 99, 100, 149, 150, 260)],
                         [0, 0, 50, 50, 75, 75, 100, 100, 150, 250])


@mock.patch.dict(os.environ, {"MILESTONES": "on"})
class Posting(unittest.IsolatedAsyncioTestCase):
    async def test_first_run_no_catch_up(self):
        b = box()
        b.prime(guild(77))
        await b.check(guild(77))
        b.post.assert_not_called()
        self.assertEqual(b.st["done"], 75)

    async def test_first_join_after_start_can_post(self):
        b = box()
        b.prime(guild(49))
        await b.check(guild(50))
        b.post.assert_called_once()

    async def test_bots_not_counted(self):
        b = box({"done": 0})
        await b.check(guild(49, bots=10))
        b.post.assert_not_called()

    async def test_posts_once(self):
        b = box({"done": 0})
        await b.check(guild(50))
        await b.check(guild(49))
        await b.check(guild(50))
        b.post.assert_called_once()
        self.assertIn("50 riders", b.post.call_args.args[1].title)

    async def test_birthday_once_a_year(self):
        b = box({"done": 0})
        g = guild(40)
        await b.tick(g, dt.date(2026, 9, 6))      # the day it was made: not a birthday
        await b.tick(g, dt.date(2027, 9, 5))
        b.post.assert_not_called()
        await b.tick(g, dt.date(2027, 9, 6))
        await b.tick(g, dt.date(2027, 9, 6))
        b.post.assert_called_once()
        self.assertIn("turns 1", b.post.call_args.args[1].title)

    @mock.patch.dict(os.environ, {"MILESTONES": "off"})
    async def test_off(self):
        b = box({"done": 0})
        await b.check(guild(60))
        await b.tick(guild(60), dt.date(2027, 9, 6))
        b.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
