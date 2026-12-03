"""Offline tests for purge.py: what gets picked, and who may use it."""
import datetime as dt
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import purge  # noqa: E402

NOW = dt.datetime(2026, 12, 3, 20, 0, tzinfo=dt.timezone.utc)


def msg(author=1, days=0, pinned=False):
    return NS(author=NS(id=author), created_at=NOW - dt.timedelta(days=days), pinned=pinned)


class Pick(unittest.TestCase):
    def test_amount_and_pins(self):
        ms = [msg(), msg(pinned=True), msg(), msg(), msg()]
        out, old = purge.pick(ms, 3, None, NOW)
        self.assertEqual(len(out), 3)
        self.assertFalse(any(m.pinned for m in out))
        self.assertFalse(old)

    def test_only_member(self):
        ms = [msg(1), msg(2), msg(1), msg(2), msg(1)]
        out, _ = purge.pick(ms, 10, 2, NOW)
        self.assertEqual([m.author.id for m in out], [2, 2])

    def test_stops_at_14_days(self):
        ms = [msg(days=1), msg(days=13), msg(days=14), msg(days=1)]
        out, old = purge.pick(ms, 10, None, NOW)
        self.assertEqual(len(out), 2)
        self.assertTrue(old)

    def test_just_under_14_days_kept_out(self):   # margin: Discord rejects a batch with anything at the 14-day edge
        out, old = purge.pick([msg(days=14 - 1 / 24 / 60)], 10, None, NOW)
        self.assertEqual(out, [])
        self.assertTrue(old)


class Who(unittest.TestCase):
    def check(self, mode, uid, staff, want):
        with mock.patch.dict(os.environ, {"PURGE": mode}), mock.patch.object(purge, "is_staff", return_value=staff):
            self.assertEqual(purge.can_use(NS(id=uid)), want, (mode, uid, staff))

    def test_modes(self):
        self.check("off", purge.SHANE, True, False)
        self.check("shane", purge.SHANE, True, True)
        self.check("shane", 42, True, False)
        self.check("on", 42, True, True)
        self.check("on", 42, False, False)


class Buttons(unittest.IsolatedAsyncioTestCase):
    async def press(self, cid, user=1, job=None):
        p = purge.Purge(mock.MagicMock())
        if job:
            p.pending["t"] = job
        it = mock.MagicMock()
        it.data, it.user.id = {"custom_id": cid}, user
        it.response.edit_message = mock.AsyncMock()
        p.run = mock.AsyncMock()
        handled = await p.handle(it)
        return handled, it, p

    async def test_someone_elses_or_old_confirm_does_nothing(self):
        import time
        job = {"at": time.time(), "user": 1, "ch": 5, "n": 10, "member": None}
        _, it, p = await self.press("pg:yes:t", user=2, job=dict(job))
        p.run.assert_not_called()
        _, it, p = await self.press("pg:yes:t", job=dict(job, at=time.time() - 999))
        p.run.assert_not_called()
        _, it, p = await self.press("pg:yes:nope")
        p.run.assert_not_called()

    async def test_cancel_and_confirm(self):
        import time
        job = {"at": time.time(), "user": 1, "ch": 5, "n": 10, "member": None}
        _, it, p = await self.press("pg:no:t", job=dict(job))
        p.run.assert_not_called()
        _, it, p = await self.press("pg:yes:t", job=dict(job))
        p.run.assert_called_once()

    async def test_other_buttons_ignored(self):
        handled, _, _ = await self.press("hd:ask")
        self.assertFalse(handled)


if __name__ == "__main__":
    unittest.main()
