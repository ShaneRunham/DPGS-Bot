"""Tryouts (tryouts.py): who may apply, the VC lock, the cards, and that preview mode never touches the server."""
import asyncio
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest import mock

import discord

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import tryouts  # noqa: E402

NOW = 1_800_000_000.0


def member(*roles, mid=5):
    return NS(id=mid, roles=[NS(name=r) for r in roles], display_name="Rider", joined_at=None)


def st(**apps):
    return {"apps": apps, "events": [], "locked": None}


class WhoCanSignUp(unittest.TestCase):
    def test_must_be_verified(self):
        self.assertIn("Verify first", tryouts.why_not(st(), member()))

    def test_verified_can(self):
        self.assertIsNone(tryouts.why_not(st(), member("Verified")))

    def test_crew_cant(self):
        self.assertIn("already in the crew", tryouts.why_not(st(), member("Verified", tryouts.CREW)))

    def test_passed_cant(self):
        self.assertIn("already passed", tryouts.why_not(st(**{"5": {"status": "passed"}}), member("Verified")))

    def test_after_a_tryout_can_again(self):
        self.assertIsNone(tryouts.why_not(st(**{"5": {"status": "cleared"}}), member("Verified")))

    def test_joined_before_opening_cant(self):
        import datetime as dt
        m = member("Verified"); m.joined_at = dt.datetime.fromtimestamp(NOW - 86400, dt.timezone.utc)
        s = st(); s["opened_at"] = NOW
        self.assertIn("already part of DPGS", tryouts.why_not(s, m))

    def test_live_needs_new_rider(self):
        self.assertIn("already part of DPGS", tryouts.why_not(st(), member("Verified"), need_new=True))
        self.assertIsNone(tryouts.why_not(st(), member("Verified", tryouts.NEW), need_new=True))


class Cards(unittest.TestCase):
    def test_panel_button(self):
        self.assertEqual(tryouts.panel_view().children[0].custom_id, "to:join")

    def test_results_view(self):
        v = tryouts.results_view("k", [(1, "A"), (2, "B")])
        self.assertEqual(v.children[0].custom_id, "to:res:k")
        self.assertEqual([o.value for o in v.children[0].options], ["1", "2"])
        self.assertEqual(v.children[1].custom_id, "to:none:k")


class Toggle(unittest.IsolatedAsyncioTestCase):
    def setup(self, roles, signed=(), wait=(), spots=None):
        role = NS(name=tryouts.ROLE, members=[])
        people = {}

        def person(i, rs):
            m = NS(id=i, roles=[NS(name=r) for r in rs], joined_at=None, mention=f"@{i}",
                   add_roles=mock.AsyncMock(), remove_roles=mock.AsyncMock(), send=mock.AsyncMock())
            people[i] = m
            return m
        me = person(5, roles)
        for i in list(signed) + list(wait):
            if i != 5:
                person(i, ["Verified", tryouts.NEW])
        g = NS(roles=[role], channels=[], get_member=people.get, get_scheduled_event=lambda i: None)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {str(i): {"status": "signed"} for i in signed}, "events": [], "locked": None,
                  "waitlist": list(wait), "spots": spots}
        box.save = lambda: None
        place = NS(send=mock.AsyncMock())
        box.staff_place = mock.AsyncMock(return_value=place)
        it = mock.MagicMock(); it.user.id = 5
        it.response.send_message, it.response.defer, it.followup.send = mock.AsyncMock(), mock.AsyncMock(), mock.AsyncMock()
        return box, g, me, it, place, role, people

    async def press(self, box, g, it, mode="on"):
        with mock.patch.dict(os.environ, {"TRYOUTS": mode}):
            await box.toggle(it, g)
        return it.followup.send.call_args[0][0]

    async def test_sign_up_gives_trialist(self):
        box, g, me, it, place, role, _ = self.setup(["Verified", tryouts.NEW])
        self.assertIn("You're in", await self.press(box, g, it))
        me.add_roles.assert_called_once_with(role, reason=mock.ANY)
        board = next(c.kwargs["embed"] for c in place.send.call_args_list if "embed" in c.kwargs)
        self.assertIn("1/1", board.fields[0].name)   # staff board
        self.assertTrue(any("ready for a tryout" in (c.args[0] if c.args else "") for c in place.send.call_args_list))

    async def test_full_goes_on_waiting_list(self):
        box, g, me, it, place, role, _ = self.setup(["Verified", tryouts.NEW], signed=[1])
        text = await self.press(box, g, it)
        self.assertIn("already got the next tryout", text)
        self.assertIn("#1", text)
        me.add_roles.assert_not_called()
        self.assertEqual(box.st["waitlist"], [5])

    async def test_staff_can_raise_places(self):
        box, g, me, it, place, role, _ = self.setup(["Verified", tryouts.NEW], signed=[1], spots=2)
        self.assertIn("You're in", await self.press(box, g, it))

    async def test_drop_out_moves_waiting_list_up(self):
        box, g, me, it, place, role, people = self.setup(["Verified", tryouts.NEW, tryouts.ROLE],
                                                         signed=[5], wait=[7, 8])
        self.assertIn("off the tryout list", await self.press(box, g, it))
        me.remove_roles.assert_called_once()
        people[7].add_roles.assert_called_once()     # first in line gets the place
        people[7].send.assert_called_once()          # and a DM
        people[8].add_roles.assert_not_called()
        self.assertEqual(box.st["waitlist"], [8])

    async def test_leave_waiting_list(self):
        box, g, me, it, place, role, _ = self.setup(["Verified", tryouts.NEW], signed=[1], wait=[5])
        self.assertIn("out of the queue", await self.press(box, g, it))
        self.assertEqual(box.st["waitlist"], [])

    async def test_old_member_refused(self):
        box, g, me, it, place, role, _ = self.setup(["Verified"])
        self.assertIn("already part of DPGS", await self.press(box, g, it))
        me.add_roles.assert_not_called()

    async def test_preview_gives_no_role(self):
        box, g, me, it, place, role, _ = self.setup(["Verified"])
        self.assertIn("Preview", await self.press(box, g, it, mode="shane"))
        me.add_roles.assert_not_called()


class OnVerified(unittest.IsolatedAsyncioTestCase):
    async def run_it(self, joined_offset, mode="on", has=False):
        import datetime as dt
        role = NS(name=tryouts.NEW)
        m = NS(id=5, joined_at=dt.datetime.fromtimestamp(NOW + joined_offset, dt.timezone.utc),
               roles=[role] if has else [], guild=NS(roles=[role]), add_roles=mock.AsyncMock())
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {}, "events": [], "locked": None, "opened_at": NOW}
        with mock.patch.dict(os.environ, {"TRYOUTS": mode}):
            await box.on_verified(m)
        return m.add_roles

    async def test_new_member_gets_role(self):
        (await self.run_it(60)).assert_called_once()

    async def test_old_member_doesnt(self):
        (await self.run_it(-60)).assert_not_called()

    async def test_not_in_preview(self):
        (await self.run_it(60, mode="shane")).assert_not_called()

    async def test_already_has_it(self):
        (await self.run_it(60, has=True)).assert_not_called()


class Results(unittest.IsolatedAsyncioTestCase):
    async def test_marking(self):
        new, crew = NS(name=tryouts.NEW), NS(name=tryouts.CREW, members=[])
        m1 = NS(roles=[new], remove_roles=mock.AsyncMock(), add_roles=mock.AsyncMock(), send=mock.AsyncMock())
        m2 = NS(roles=[new], remove_roles=mock.AsyncMock(), add_roles=mock.AsyncMock(), send=mock.AsyncMock())
        g = NS(roles=[new, crew], get_member=lambda i: {1: m1, 2: m2}[i])
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {"1": {"status": "cleared"}, "2": {"status": "cleared"}}, "events": [], "locked": None,
                  "results": {"k": [1, 2]}}
        box.guild, box.save, box.refresh = (lambda: g), (lambda: None), mock.AsyncMock()
        it = mock.MagicMock(); it.response.defer = mock.AsyncMock(); it.edit_original_response = mock.AsyncMock()
        await box.results(it, "k", ["1"])
        m1.remove_roles.assert_called_once()
        m1.add_roles.assert_called_once_with(crew, reason=mock.ANY)   # Certi Rider on pass
        m2.remove_roles.assert_not_called()
        m2.add_roles.assert_not_called()
        self.assertIn("passed", m1.send.call_args[0][0])
        self.assertIn("sign up again", m2.send.call_args[0][0])
        self.assertEqual(box.st["apps"]["1"]["status"], "passed")
        self.assertEqual(box.st["apps"]["2"]["status"], "cleared")
        it2 = mock.MagicMock(); it2.response.send_message = mock.AsyncMock()
        await box.results(it2, "k", ["2"])   # second press: already saved
        it2.response.send_message.assert_called_once()


class Tick(unittest.IsolatedAsyncioTestCase):
    def setup(self, start_in, status=discord.EventStatus.scheduled):
        import datetime as dt, time as t
        ev = NS(start_time=dt.datetime.fromtimestamp(t.time() + start_in, dt.timezone.utc), status=status,
                start=mock.AsyncMock(), end=mock.AsyncMock())
        trial = NS(send=mock.AsyncMock())
        g = NS(roles=[], channels=[], get_scheduled_event=lambda i: ev, get_member=lambda i: trial)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {"1": {"status": "signed"}}, "events": [7], "locked": None}
        box.save = lambda: None
        box.nudge = mock.AsyncMock()
        return box, g, ev, trial

    async def test_reminder_30_min_before_once(self):
        box, g, ev, trial = self.setup(20 * 60)
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.tick(g); await box.tick(g)
        trial.send.assert_called_once()
        box.nudge.assert_called_once()          # staff heads-up too
        ev.start.assert_not_called()

    async def test_starts_on_time(self):
        box, g, ev, trial = self.setup(-30)
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.tick(g)
        ev.start.assert_called_once()

    async def test_nothing_in_preview(self):
        box, g, ev, trial = self.setup(-30)
        with mock.patch.dict(os.environ, {"TRYOUTS": "shane"}):
            await box.tick(g)
        ev.start.assert_not_called()
        trial.send.assert_not_called()

    async def test_results_reminder_after_a_day(self):
        import time as t
        box, g, ev, trial = self.setup(99999)
        box.st["results"] = {"k": {"ids": [1], "at": t.time() - 90000}}
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.tick(g); await box.tick(g)
        self.assertEqual(sum("who passed" in c.args[1] for c in box.nudge.call_args_list), 1)


class Attendance(unittest.IsolatedAsyncioTestCase):
    def test_on_voice_notes_signed_riders(self):
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {"1": {"status": "signed"}}, "events": [], "locked": {"vc": 9}}
        box.save = lambda: None
        box.on_voice(NS(id=1, guild=None), NS(channel=NS(id=9)))
        box.on_voice(NS(id=2, guild=None), NS(channel=NS(id=9)))   # not signed up
        box.on_voice(NS(id=1, guild=None), NS(channel=NS(id=9)))   # no duplicate
        self.assertEqual(box.st["attended"], [1])

    async def test_no_shows_go_to_back_of_waiting_list(self):
        role = NS(name=tryouts.ROLE)
        people = {i: NS(id=i, display_name=f"R{i}", roles=[role], mention=f"@{i}", remove_roles=mock.AsyncMock(),
                        send=mock.AsyncMock()) for i in (1, 2)}
        g = NS(roles=[role], channels=[], get_member=people.get, get_scheduled_event=lambda i: None)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {"1": {"status": "signed"}, "2": {"status": "signed"}}, "events": [], "locked": None,
                  "attended": [1], "waitlist": [8]}
        box.save = lambda: None
        place = NS(send=mock.AsyncMock())
        box.staff_place = mock.AsyncMock(return_value=place)
        box.promote = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.unlock(g, True)
        self.assertEqual(box.st["waitlist"], [8, 2])                 # no-show at the back
        self.assertIn("missed", people[2].send.call_args[0][0])
        rec = next(iter(box.st["results"].values()))
        self.assertEqual(rec["ids"], [1])                            # only the one who came is on the card
        self.assertNotIn("2", box.st["apps"])
        self.assertIn("Didn't turn up", place.send.call_args.kwargs["embed"].description)


class Hardening(unittest.IsolatedAsyncioTestCase):
    """The ways one person (or one mistake) could break tryouts."""
    def box(self, apps=None, wait=None, events=()):
        b = tryouts.Tryouts.__new__(tryouts.Tryouts)
        b.busy, b.pressed = asyncio.Lock(), {}
        b.st = {"apps": apps or {}, "events": list(events), "locked": None, "waitlist": wait or []}
        b.save, b.refresh = (lambda: None), mock.AsyncMock()
        b.staff_place = mock.AsyncMock(return_value=NS(send=mock.AsyncMock()))
        return b

    def person(self, i, *roles):
        async def slow(*a, **k):
            await asyncio.sleep(0.01)   # a real Discord call takes time: other presses run meanwhile
        return NS(id=i, roles=[NS(name=r) for r in ("Verified", tryouts.NEW) + roles], joined_at=None, mention=f"@{i}",
                  add_roles=mock.AsyncMock(side_effect=slow), remove_roles=mock.AsyncMock(side_effect=slow),
                  send=mock.AsyncMock())

    def it(self, uid):
        it = mock.MagicMock(); it.user.id = uid
        it.response.send_message, it.response.defer, it.followup.send = mock.AsyncMock(), mock.AsyncMock(), mock.AsyncMock()
        return it

    def guild(self, people, role=None):
        role = role or NS(name=tryouts.ROLE)
        return NS(roles=[role], channels=[], get_member=people.get, get_scheduled_event=lambda i: None)

    async def test_two_presses_at_once_only_one_place(self):
        people = {1: self.person(1), 2: self.person(2)}
        g, b = self.guild(people), self.box()
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await asyncio.gather(b.toggle(self.it(1), g), b.toggle(self.it(2), g))
        self.assertEqual(len(b.signed(g)), 1)
        self.assertEqual(len(b.st["waitlist"]), 1)

    async def test_button_mashing(self):
        people = {1: self.person(1)}
        g, b = self.guild(people), self.box()
        it = self.it(1)
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.toggle(it, g)
            await b.toggle(it, g)   # straight away again
        self.assertIn("one press", it.response.send_message.call_args[0][0])
        self.assertEqual(b.signed(g), [1])   # the second press changed nothing

    async def test_rider_leaves_server_queue_moves(self):
        people = {2: self.person(2)}
        g, b = self.guild(people), self.box(apps={"1": {"status": "signed"}}, wait=[2])
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.on_member_remove(NS(id=1, guild=g))
        self.assertEqual(b.signed(g), [2])
        people[2].send.assert_called_once()

    async def test_queued_member_leaves(self):
        g, b = self.guild({}), self.box(apps={"1": {"status": "signed"}}, wait=[2, 3])
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.on_member_remove(NS(id=2, guild=g))
        self.assertEqual(b.st["waitlist"], [3])
        self.assertEqual(b.signed(g), [1])

    async def test_trialist_removed_by_hand(self):
        people = {2: self.person(2)}
        g, b = self.guild(people), self.box(apps={"1": {"status": "signed"}}, wait=[2])
        before = NS(id=1, roles=[NS(name=tryouts.ROLE)], guild=g)
        after = NS(id=1, roles=[], guild=g)
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.on_member_update(before, after)
        self.assertEqual(b.signed(g), [2])

    async def test_role_removed_by_the_bot_after_a_tryout_is_not_a_drop(self):
        g, b = self.guild({}), self.box(apps={"1": {"status": "cleared"}}, wait=[2])
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.on_member_update(NS(id=1, roles=[NS(name=tryouts.ROLE)], guild=g), NS(id=1, roles=[], guild=g))
        self.assertEqual(b.st["waitlist"], [2])   # untouched

    async def test_only_one_tryout_booked_at_a_time(self):
        import datetime as dt
        ev = NS(status=discord.EventStatus.scheduled, start_time=dt.datetime.fromtimestamp(NOW, dt.timezone.utc), url="u")
        g = NS(roles=[], channels=[], get_scheduled_event=lambda i: ev, get_member=lambda i: None)
        b = self.box(apps={"1": {"status": "signed"}}, events=[7])
        it = self.it(9); it.guild = g
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}), mock.patch.object(tryouts, "is_staff", return_value=True):
            await b.schedule(it, "sat 7pm", None)
        self.assertIn("already booked", it.response.send_message.call_args[0][0])

    async def test_no_booking_without_a_rider(self):
        g = self.guild({})
        b = self.box()
        it = self.it(9); it.guild = g
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}), mock.patch.object(tryouts, "is_staff", return_value=True):
            await b.schedule(it, "sat 7pm", None)
        self.assertIn("Nobody's signed up", it.response.send_message.call_args[0][0])

    async def test_stuck_lock_after_restart_is_undone(self):
        g, b = self.guild({}), self.box(events=[7])
        b.st["locked"] = {"vc": 9}
        b.unlock = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.reconcile(g)   # the event is gone (ended while the bot was off)
        b.unlock.assert_called_once()
        self.assertEqual(b.st["events"], [])

    async def test_deleted_card_comes_back(self):
        g, b = self.guild({}), self.box()
        b.refresh = tryouts.Tryouts.refresh.__get__(b)
        b.st["panel"] = 123
        gone = discord.NotFound(NS(status=404, reason="gone"), "gone")
        ch = NS(name="🏁・tryouts", get_partial_message=lambda i: NS(edit=mock.AsyncMock(side_effect=gone)))
        g.channels = [ch]
        b.ensure_panel = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.refresh(g)
        b.ensure_panel.assert_called_once()

    async def test_staff_remove_blocks_alt(self):
        new = NS(name=tryouts.NEW)
        alt = self.person(4); alt.roles.append(new)
        g = NS(roles=[NS(name=tryouts.ROLE), new], channels=[], get_member={4: alt}.get, get_scheduled_event=lambda i: None)
        b = self.box(apps={"1": {"status": "signed"}}, wait=[4])
        it = self.it(9); it.guild = g
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}), mock.patch.object(tryouts, "is_staff", return_value=True):
            await b.remove(it, alt)
        self.assertEqual(b.st["waitlist"], [])
        alt.remove_roles.assert_called_once_with(new, reason=mock.ANY)
        self.assertIn("can't sign up again", it.followup.send.call_args[0][0])

    async def test_crew_doesnt_get_new_rider_again(self):
        import datetime as dt
        role = NS(name=tryouts.NEW)
        m = NS(id=5, joined_at=dt.datetime.fromtimestamp(NOW + 60, dt.timezone.utc), roles=[NS(name=tryouts.CREW)],
               guild=NS(roles=[role]), add_roles=mock.AsyncMock())
        b = self.box(); b.st["opened_at"] = NOW
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await b.on_verified(m)
        m.add_roles.assert_not_called()


class CrewCap(unittest.IsolatedAsyncioTestCase):
    async def check(self, n, warned=0):
        g = NS(roles=[NS(name=tryouts.CREW, members=[object()] * n)])
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {}, "events": [], "locked": None, "crew_warned": warned}
        box.save, box.nudge = (lambda: None), mock.AsyncMock()
        await box.crew_check(g)
        return box

    async def test_quiet_under_45(self):
        (await self.check(31)).nudge.assert_not_called()

    async def test_warns_at_45_once(self):
        box = await self.check(45)
        self.assertIn("45/50", box.nudge.call_args[0][1])
        self.assertTrue(box.nudge.call_args.kwargs["owner"])     # ShowTime pinged too
        (await self.check(46, warned=45)).nudge.assert_not_called()

    async def test_full_at_50(self):
        self.assertIn("full: 50/50", (await self.check(50, warned=45)).nudge.call_args[0][1])

    async def test_rearms_after_people_leave(self):
        box = await self.check(40, warned=50)
        self.assertEqual(box.st["crew_warned"], 0)


class CrewCount(unittest.IsolatedAsyncioTestCase):
    """Shane 2026-12-09: the board said 31 (Certi Riders on Discord) but the in-game crew is 38."""
    def box(self, **st):
        b = tryouts.Tryouts.__new__(tryouts.Tryouts)
        b.busy, b.pressed = asyncio.Lock(), {}
        b.st = {"apps": {}, "events": [], "locked": None, **st}
        b.save, b.nudge, b.refresh = (lambda: None), mock.AsyncMock(), mock.AsyncMock()
        return b

    def test_set_number_beats_role_count(self):
        g = NS(roles=[NS(name=tryouts.CREW, members=[object()] * 31)])
        self.assertEqual(self.box().crew_count(g), 31)
        self.assertEqual(self.box(crew_count=38).crew_count(g), 38)
        self.assertEqual(self.box(crew_count=0).crew_count(g), 0)

    async def test_warning_uses_set_number(self):
        g = NS(roles=[NS(name=tryouts.CREW, members=[object()] * 31)])
        b = self.box(crew_count=45, crew_warned=0)
        await b.crew_check(g)
        self.assertIn("45/50", b.nudge.call_args[0][1])

    async def test_slash_crew(self):
        g = NS(roles=[NS(name=tryouts.CREW, members=[])])
        b = self.box()
        b.allowed = lambda u: True
        it = mock.MagicMock(guild=g); it.response.defer = mock.AsyncMock(); it.followup.send = mock.AsyncMock()
        with mock.patch.object(tryouts, "is_staff", return_value=True):
            await b.set_crew(it, 38)
        self.assertEqual(b.st["crew_count"], 38)
        b.refresh.assert_awaited()
        self.assertIn("38/50", it.followup.send.call_args[0][0])
        it2 = mock.MagicMock(); it2.response.send_message = mock.AsyncMock()
        with mock.patch.object(tryouts, "is_staff", return_value=False):
            await b.set_crew(it2, 1)
        self.assertEqual(b.st["crew_count"], 38)   # non-staff can't change it

    async def test_pass_adds_one(self):
        new, crew = NS(name=tryouts.NEW), NS(name=tryouts.CREW, members=[])
        m = NS(roles=[new], remove_roles=mock.AsyncMock(), add_roles=mock.AsyncMock(), send=mock.AsyncMock())
        g = NS(roles=[new, crew], get_member=lambda i: m if i == 1 else None)
        b = self.box(crew_count=38, results={"k": [1, 2]}, apps={"1": {"status": "cleared"}, "2": {"status": "cleared"}})
        b.guild, b.crew_check = (lambda: g), mock.AsyncMock()
        it = mock.MagicMock(); it.response.defer = mock.AsyncMock(); it.edit_original_response = mock.AsyncMock()
        await b.results(it, "k", ["1"])
        self.assertEqual(b.st["crew_count"], 39)   # one pass, one fail


class Boards(unittest.TestCase):
    def test_panel_counts(self):
        e = tryouts.panel(1800000000, 3, 5, 2)
        vals = [f.value for f in e.fields]
        self.assertIn("<t:1800000000:F>", vals[0])
        self.assertIn("3/5", vals[1])
        self.assertIn("2", vals[2])
        self.assertIn("Not set yet", tryouts.panel().fields[0].value)

    def test_staff_board(self):
        e = tryouts.staff_board(None, [1, 2], 5, [3], crew=31)
        self.assertIn("31/50", e.fields[2].value)
        self.assertIn("/crew", e.fields[2].value)
        self.assertIn("/tryout", e.title)
        self.assertIn("<@1>", e.fields[0].value)
        self.assertIn("2/5", e.fields[0].name)
        self.assertIn("<@3>", e.fields[1].value)


class Returning(unittest.IsolatedAsyncioTestCase):
    async def test_known_member_gets_no_new_rider(self):
        import datetime as dt
        role = NS(name=tryouts.NEW)
        m = NS(id=42, joined_at=dt.datetime.fromtimestamp(NOW + 60, dt.timezone.utc), roles=[],
               guild=NS(roles=[role]), add_roles=mock.AsyncMock())
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {}, "events": [], "locked": None, "opened_at": NOW, "known": ["42"]}
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.on_verified(m)
        m.add_roles.assert_not_called()

    def test_known_members_reads_backups(self):
        ids = tryouts.known_members(NS(members=[NS(id=1)]))
        self.assertIn("1", ids)
        self.assertGreater(len(ids), 1)   # real backups on disk add past members


class MayStay(unittest.TestCase):
    def mem(self, *roles, bot=False, admin=False, mid=9):
        return NS(id=mid, roles=[NS(name=r) for r in roles], bot=bot, guild_permissions=NS(administrator=admin))

    def test_who_stays(self):
        with mock.patch.object(tryouts, "is_staff", side_effect=lambda m: m.guild_permissions.administrator):
            self.assertTrue(tryouts.may_stay(self.mem("Verified", tryouts.ROLE, mid=1), riders=[1]))   # booked rider
            self.assertFalse(tryouts.may_stay(self.mem("Verified", tryouts.ROLE, mid=2), riders=[1]))  # other Trialist
            self.assertTrue(tryouts.may_stay(self.mem("Verified", "Higher Ups")))
            self.assertTrue(tryouts.may_stay(self.mem("Verified", "🔑 Temp Staff")))
            self.assertTrue(tryouts.may_stay(self.mem(admin=True)))
            self.assertTrue(tryouts.may_stay(self.mem(bot=True)))
            self.assertFalse(tryouts.may_stay(self.mem("Verified")))


class Obj:   # like NS, but hashable (Discord objects are dict keys in overwrites)
    def __init__(self, **kw):
        self.__dict__.update(kw)


class LockPerRider(unittest.IsolatedAsyncioTestCase):
    async def test_only_the_booked_rider_gets_in(self):
        verified, trialist = Obj(name="Verified"), Obj(name=tryouts.ROLE)
        rider, other = Obj(id=1, mention="@1"), Obj(id=2, mention="@2")
        set_perms = mock.AsyncMock()
        vc = NS(id=9, name="🏁・Tryout VC", members=[], set_permissions=set_perms,
                overwrites_for=lambda t: discord.PermissionOverwrite(connect=True) if t is trialist else discord.PermissionOverwrite())
        g = NS(roles=[verified, trialist], channels=[vc], get_member={1: rider, 2: other}.get)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {"1": {"status": "signed"}}, "events": [], "locked": None}
        box.save = lambda: None
        box.staff_place = mock.AsyncMock(return_value=NS(send=mock.AsyncMock()))
        await box.lock(g)
        targets = {c.args[0]: c.kwargs["overwrite"] for c in set_perms.call_args_list}
        self.assertTrue(targets[rider].connect)                 # the booked rider, by name
        self.assertNotIn(other, targets)                        # another Trialist gets nothing
        self.assertIsNone(targets[trialist])                    # the role itself grants nothing
        self.assertFalse(targets[verified].connect)             # everyone else locked out
        set_perms.reset_mock()
        box.refresh = mock.AsyncMock(); box.promote = mock.AsyncMock()
        await box.unlock(g, False)
        self.assertIn(mock.call(rider, overwrite=None, reason="Tryout over"), set_perms.call_args_list)


class Lock(unittest.TestCase):
    def test_locked_keeps_view_blocks_connect(self):
        before = discord.PermissionOverwrite(view_channel=True, send_messages=True)
        o = tryouts.locked_overwrite(before)
        self.assertTrue(o.view_channel)
        self.assertFalse(o.connect)
        self.assertTrue(o.send_messages)   # everything else kept
        self.assertIsNone(before.connect)  # original untouched (it's saved to restore later)


class PreviewMode(unittest.IsolatedAsyncioTestCase):
    async def test_shane_mode_only_shane(self):
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        with mock.patch.dict(os.environ, {"TRYOUTS": "shane"}):
            self.assertTrue(box.allowed(NS(id=tryouts.SHANE)))
            self.assertFalse(box.allowed(NS(id=1)))
        with mock.patch.dict(os.environ, {"TRYOUTS": "off"}):
            self.assertFalse(box.allowed(NS(id=tryouts.SHANE)))

    async def test_events_ignored_unless_on(self):
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {}, "events": [9], "locked": None}
        box.lock = mock.AsyncMock()
        with mock.patch.dict(os.environ, {"TRYOUTS": "shane"}):
            await box.on_event(NS(id=9, status=discord.EventStatus.active, guild=None))
        box.lock.assert_not_called()
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.on_event(NS(id=9, status=discord.EventStatus.active, guild=None))
            await box.on_event(NS(id=8, status=discord.EventStatus.active, guild=None))   # not ours
        box.lock.assert_called_once()


if __name__ == "__main__":
    unittest.main()


class FullCycle(unittest.IsolatedAsyncioTestCase):
    """Sign up → queue → book → start (lock) → turn up → end → results → next rider moves up."""
    async def test_whole_tryout(self):
        import datetime as dt
        verified, trialist, new, crew = (Obj(name=n, members=[], mention=f"<@&{n}>") for n in ("Verified", tryouts.ROLE, tryouts.NEW, tryouts.CREW))

        def rider(i):
            m = Obj(id=i, display_name=f"R{i}", mention=f"<@{i}>", bot=False, joined_at=None,
                    roles=[verified, new], guild_permissions=NS(administrator=False), send=mock.AsyncMock())
            async def add(*roles, reason=None):
                m.roles += [r for r in roles if r not in m.roles]
            async def rem(*roles, reason=None):
                m.roles = [r for r in m.roles if r not in roles]
            m.add_roles, m.remove_roles, m.move_to = add, rem, mock.AsyncMock()
            return m
        r1, r2 = rider(1), rider(2)
        overwrites = {}
        async def set_perms(target, overwrite=None, reason=None):
            overwrites[target] = overwrite
        vc = Obj(id=50, name="🏁・Tryout VC", mention="<#50>", members=[], set_permissions=set_perms,
                 overwrites_for=lambda t: overwrites.get(t) or discord.PermissionOverwrite())
        tryouts_ch = Obj(id=51, name="🏁・tryouts", mention="<#51>", send=mock.AsyncMock(),
                         get_partial_message=lambda i: Obj(edit=mock.AsyncMock()))
        staff = Obj(id=52, name="🗣️・staff-talk", mention="<#52>", sent=[])
        async def staff_send(*a, **k):
            staff.sent.append((a, k)); return Obj(id=len(staff.sent))
        staff.send, staff.get_partial_message = staff_send, lambda i: Obj(edit=mock.AsyncMock())
        ev = Obj(id=7, status=discord.EventStatus.scheduled, url="https://discord.com/events/x/7",
                 start_time=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1))
        async def make_event(**kw):
            return ev
        g = Obj(roles=[verified, trialist, new, crew], channels=[vc, tryouts_ch, staff],
                get_member={1: r1, 2: r2}.get, get_scheduled_event=lambda i: ev if i == 7 else None,
                create_scheduled_event=make_event)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.busy, box.pressed = asyncio.Lock(), {}
        box.st = {"apps": {}, "events": [], "locked": None}
        box.save = lambda: None
        box.bot = NS(guild=lambda: g)

        def it(uid):
            i = mock.MagicMock(); i.user = NS(id=uid, mention=f"<@{uid}>", guild_permissions=NS(administrator=True), roles=[]); i.guild = g
            i.response.send_message, i.response.defer, i.followup.send = mock.AsyncMock(), mock.AsyncMock(), mock.AsyncMock()
            i.edit_original_response = mock.AsyncMock()
            return i
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}), mock.patch.object(tryouts, "is_staff",
                                                                               side_effect=lambda m: m.id == 99):
            await box.toggle(it(1), g)                       # rider 1 gets the place
            await box.toggle(it(2), g)                       # rider 2 queued
            self.assertEqual(box.signed(g), [1]); self.assertEqual(box.st["waitlist"], [2])
            self.assertIn(trialist, r1.roles); self.assertNotIn(trialist, r2.roles)

            staff_it = it(99)
            await box.schedule(staff_it, "tomorrow 19:00", None)    # staff book it
            self.assertEqual(box.st["events"], [7])
            tryouts_ch.send.assert_called_once()                      # ping posted in #tryouts

            ev.status = discord.EventStatus.active                    # it starts
            vc.members = [r1]                                         # rider 1 is there
            await box.on_event(Obj(id=7, status=ev.status, guild=g))
            self.assertTrue(overwrites[r1].connect)                   # rider 1 by name
            self.assertNotIn(r2, overwrites)                          # rider 2 can't get in
            self.assertFalse(overwrites[verified].connect)

            ev.status = discord.EventStatus.completed                 # staff end it
            await box.on_event(Obj(id=7, status=ev.status, guild=g))
            self.assertIsNone(overwrites[r1])                         # rider 1's access gone
            self.assertNotIn(trialist, r1.roles)
            self.assertEqual(box.signed(g), [2])                      # rider 2 moved up
            self.assertIn(trialist, r2.roles)

            key = next(iter(box.st["results"]))
            res_it = it(99)
            await box.results(res_it, key, ["1"])                     # staff tick: rider 1 passed
            self.assertIn(crew, r1.roles)
            self.assertNotIn(new, r1.roles)
            self.assertIn("passed", r1.send.call_args_list[-1].args[0])
            self.assertEqual(box.st["apps"]["1"]["status"], "passed")
            self.assertIn("already in the crew", tryouts.why_not(box.st, r1, True))   # can't sign up again


class PrivateTestMode(unittest.IsolatedAsyncioTestCase):
    """TRYOUTS=test: real roles/events/lock, but only the testers, notes in #bot-testing, no pings, not 'opened'."""
    def test_only_testers(self):
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        with mock.patch.dict(os.environ, {"TRYOUTS": "test", "TRYOUT_TESTERS": "1,2"}):
            self.assertTrue(box.allowed(NS(id=2)))
            self.assertFalse(box.allowed(NS(id=3)))
            self.assertTrue(tryouts.live())

    async def test_notes_go_to_bot_testing_without_pings(self):
        bt = NS(name="🧪・bot-testing", send=mock.AsyncMock())
        staff_role = NS(name="Co-Owner", mention="<@&1>")
        g = NS(channels=[bt, NS(name="🗣️・staff-talk")], roles=[staff_role])
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        with mock.patch.dict(os.environ, {"TRYOUTS": "test"}):
            self.assertIs(await box.staff_place(g), bt)
            await box.nudge(g, "hello")
        self.assertNotIn("<@&1>", bt.send.call_args[0][0])

    async def test_test_run_doesnt_open_tryouts(self):
        ch = NS(name="🏁・tryouts", send=mock.AsyncMock(return_value=NS(id=5)), fetch_message=mock.AsyncMock())
        g = NS(channels=[ch], members=[], get_scheduled_event=lambda i: None)
        box = tryouts.Tryouts.__new__(tryouts.Tryouts)
        box.st = {"apps": {}, "events": [], "locked": None}
        box.save, box.refresh = (lambda: None), mock.AsyncMock()
        with mock.patch.dict(os.environ, {"TRYOUTS": "test"}):
            await box.ensure_panel(g)
        box.refresh.assert_not_called()                # no staff board on the private test
        self.assertNotIn("opened_at", box.st)          # real members aren't judged by the test date
        with mock.patch.dict(os.environ, {"TRYOUTS": "on"}):
            await box.ensure_panel(g)                  # panel already there, but going live sets it
        self.assertIn("opened_at", box.st)
        box.refresh.assert_called_once()               # and posts the staff board

    def test_vc_name(self):
        with mock.patch.dict(os.environ, {"TRYOUT_VC": "Tryout Test VC"}):
            self.assertEqual(tryouts.vc_name(), "Tryout Test VC")
