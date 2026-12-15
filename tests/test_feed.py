import json, tempfile, unittest
from pathlib import Path
from unittest import mock

import feed

# Discovery imports every test module before any test runs, so this keeps the whole suite (crew, plates,
# levels tests call the real hooks) away from the live feed.json.
_RUN_DIR = tempfile.TemporaryDirectory()
feed.FILE = Path(_RUN_DIR.name) / "feed.json"


class FeedTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.p = mock.patch.object(feed, "FILE", Path(self.d.name) / "feed.json")
        self.p.start()

    def tearDown(self):
        self.p.stop(); self.d.cleanup()

    def test_add_and_keep(self):
        with mock.patch.object(feed, "KEEP", 3):
            for i in range(5):
                feed.add("level", 42, level=i)
        ev = feed.load()
        self.assertEqual([e["level"] for e in ev], [2, 3, 4])
        self.assertEqual(ev[0]["uid"], "42")

    def test_broken_file_never_raises(self):
        feed.FILE.write_text("{nope")
        feed.add("plate", 1, text="X", new=True)
        self.assertEqual(len(feed.load()), 1)

    def test_plate_hook(self):
        import plates
        pl = plates.Plates.__new__(plates.Plates)
        pl.st = {"plates": {}}; pl.save = lambda: None
        m = mock.Mock(id=7)
        r = pl.set_text(m, None, "DPGS 1")
        pl.set_text(m, r, "DPGS 1")          # same text: no event
        pl.set_text(m, r, "DPGS 2")
        self.assertEqual([(e["text"], e["new"]) for e in feed.load()], [("DPGS 1", True), ("DPGS 2", False)])
