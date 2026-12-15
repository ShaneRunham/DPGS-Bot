import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import hqpush, hqv2


class OldToV2Test(unittest.TestCase):
    def test_pages(self):
        self.assertEqual(hqv2.old_to_v2("/"), "/v2/")
        self.assertEqual(hqv2.old_to_v2("/ranks"), "/v2/ranks")
        self.assertEqual(hqv2.old_to_v2("/staff/log"), "/v2/staff/log")
        self.assertEqual(hqv2.old_to_v2("/u/123456789"), "/v2/u/123456789")

    def test_not_pages(self):
        for p in ("/login", "/card/1.png", "/plate/1.png", "/api/x", "/v2/", "/u/abc", "/static/app.css", "/sw.js"):
            self.assertIsNone(hqv2.old_to_v2(p), p)


class PushDedupeTest(unittest.TestCase):
    def push(self):
        p = hqpush.Push.__new__(hqpush.Push)
        p.st = {"subs": {}}
        p.save = lambda: None
        return p

    def sub(self, ep):
        return {"endpoint": ep, "keys": {"p256dh": "x", "auth": "y"}}

    def test_v2_replaces_old_on_same_service(self):
        p = self.push()
        p.add(1, self.sub("https://fcm.googleapis.com/a"), [])                   # old app, phone
        p.add(1, self.sub("https://web.push.apple.com/b"), [])                   # old app, another kind of device
        p.add(2, self.sub("https://fcm.googleapis.com/c"), [])                   # someone else
        p.add(1, self.sub("https://fcm.googleapis.com/d"), [], "v2")             # new app, phone
        self.assertEqual(sorted(p.st["subs"]), ["https://fcm.googleapis.com/c", "https://fcm.googleapis.com/d",
                                                 "https://web.push.apple.com/b"])

    def test_old_app_add_keeps_others(self):
        p = self.push()
        p.add(1, self.sub("https://fcm.googleapis.com/d"), [], "v2")
        p.add(1, self.sub("https://fcm.googleapis.com/a"), [])
        self.assertEqual(len(p.st["subs"]), 2)


if __name__ == "__main__":
    unittest.main()
