import sys, sqlite3, unittest, io
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deployment"))
import manager as m
from unittest.mock import patch


class Deals(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.files = {}
        self.plan = m.draft(
            "I need a website, logo and marketing. I have ₹5,000 and 20 hours of Python development. Launch in 15 days."
        )
        self.plan.update(title="Startup", rate=500)
        self.service = dict(
            skill="Digital marketing",
            fee=3500,
            cap=5,
            credit=500,
            need="Python",
            days=3,
            scope="Launch plan",
            fmt="txt",
        )

    def store(self, key, data=None):
        if data is not None:
            self.files[key] = data
        else:
            return self.files[key], None

    def go(self, user, action="view", raw=None, **kw):
        return m.perform(
            self.db, (user, user), dict(action=action, **kw), raw, self.store
        )

    def deal(self):
        self.go("p", "list", **self.service)
        self.plan["tasks"][-1]["check"] = "channels"
        p = self.go("c", "create", **self.plan)["projects"][0]
        t = p["tasks"][-1]
        q = t["quotes"][0]
        self.assertEqual((q["cash"], q["hours"]), (1000, 5))
        self.args = dict(project=p["id"], task=t["id"], rev=1)
        result = self.go(
            "c", "invite", **self.args, service=q["service"], cash=1000, hours=5
        )
        p = result["projects"][0]
        self.assertEqual((p["leftCash"], p["leftHours"]), (4000, 15))
        self.args["rev"] = 2

    def test_provider_profile(self):
        with self.assertRaises(ValueError):
            self.go("p", "profile", portfolio="javascript:invalid")
        self.go(
            "p",
            "profile",
            bio="Studio",
            portfolio="https://example.com/",
            priority="cash",
            rate=800,
        )
        self.go("p", "list", **self.service)
        other = self.go("b", "list", **dict(self.service, fee=2500, cap=0))
        self.assertEqual(other["profile"], {})
        self.go("c", "profile", priority="cash")
        out = self.go("c", "create", **self.plan)
        match = out["projects"][0]["tasks"][-1]["quotes"][0]
        self.assertEqual(match["bio"], "Studio")
        self.assertNotIn("priority", match)
        self.assertNotIn("rate", match)
        out = self.go("c", "profile", priority="hours")
        self.assertEqual(out["projects"][0]["tasks"][-1]["quotes"][0]["alias"], "b")

    def test_parse(self):
        self.assertEqual(len(self.plan["tasks"]), 3)
        self.assertEqual(self.plan["offer"], "Python development")
        self.assertEqual(self.plan["cash"], 5000)
        self.assertEqual(self.plan["hours"], 20)

    def test_baskets(self):
        a = m.simulate(dict(self.plan, prefer="cash"))
        b = m.simulate(dict(self.plan, prefer="time"))
        self.assertEqual((a["cash"], a["hours"]), (0, 16))
        self.assertEqual((b["cash"], b["hours"]), (4700, 7))
        self.assertFalse(m.simulate(dict(self.plan, cash=100, hours=1))["fits"])

    def test_quote(self):
        p = m.plan(self.plan)
        t = p["tasks"][-1]
        for cap, cash in [(0, 3500), (5, 1000), (7, 0)]:
            s = m.service(dict(self.service, cap=cap))
            self.assertEqual(m.bid(p, t, s)["cash"], cash)
        p["hours"] = 2
        p["cash"] = 400
        self.assertIsNone(m.bid(p, t, s))

    @patch("broker.confirm")
    def test_limits(self, confirm):
        self.deal()
        self.assertEqual(self.go("x")["inbox"], [])
        with self.assertRaises(ValueError):
            self.go("x", "approve", **self.args)
        with self.assertRaises(ValueError):
            self.go("p", "counter", **self.args, cash=6000, hours=5)
        with self.assertRaises(ValueError):
            self.go("c", "approve", **self.args)
        self.go("p", "counter", **self.args, cash=1500, hours=3)
        with self.assertRaises(ValueError):
            self.go("c", "approve", **self.args)
        self.args["rev"] = 3
        p = self.go("c", "cancel", **self.args)["projects"][0]
        self.assertEqual((p["leftCash"], p["leftHours"]), (5000, 20))

    def test_full(self):
        self.deal()
        self.go("p", "approve", **self.args)
        self.args["rev"] = 3
        with self.assertRaises(ValueError):
            self.go("p", "deliver", b"hello", **self.args)
        self.go("p", "deliver", b"channels", **self.args)
        with self.assertRaises(ValueError):
            self.go("x", "download", **self.args)
        self.assertEqual(self.go("c", "download", **self.args)[1], b"channels")
        self.args["rev"] = 4
        self.go("c", "fix", reason="more details", **self.args)
        for i, (who, op, data) in enumerate(
            [
                ("p", "deliver", b"channels now"),
                ("c", "deliver", b"return"),
                ("p", "accept", None),
                ("c", "accept", None),
            ],
            5,
        ):
            out = self.go(who, op, data, **dict(self.args, rev=i))
        self.assertEqual(out["projects"][0]["tasks"][-1]["status"], "complete")

    def test_file(self):
        from PIL import Image

        for mode in ["RGB", "RGBA"]:
            f = io.BytesIO()
            Image.new(mode, (512, 512)).save(f, "PNG")
            if mode == "RGB":
                with self.assertRaises(ValueError):
                    m.inspect_file(f.getvalue(), "png", "", "Logo design")
            else:
                m.inspect_file(f.getvalue(), "png", "", "Logo design")
        with self.assertRaises(ValueError):
            m.inspect_file(b"bad", "zip", "", "Landing page")


if __name__ == "__main__":
    unittest.main()
