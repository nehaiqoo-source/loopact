"""No model installation required for the bounded planner checks."""
import json
import unittest
from unittest.mock import patch

if __package__:
    from . import local_terms as planner
else:
    import local_terms as planner


class LocalPlanner(unittest.TestCase):
    @patch.dict("os.environ", LOOPACT_AI="1")
    @patch.object(planner, "HTTPConnection")
    def test_no_arbitrary_output(self, connection):
        response = connection.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({"response": json.dumps({
            "offer": "Creds", "need": "Logo design", "plan": "mobile",
            "seconds": 400000, "hours": True, "extra": "Approved!"
        })})
        self.assertEqual(planner.infer("test"), {"need": "Logo design", "plan": "mobile"})
        response.read.return_value = "invalid"
        self.assertEqual(planner.infer("test"), {})
        connection.return_value.request.side_effect = TimeoutError()
        self.assertEqual(planner.infer("test"), {})

    def test_explicit_priority(self):
        self.assertEqual(planner.normalize("30 seconds", {"seconds": 60}, False), "30 seconds")
        self.assertEqual(planner.normalize("a one-minute reel", {}, False), "a one-minute reel 60s")

    def test_services(self):
        request = "I can build a microsite for a reel of forty seconds"
        planned = dict(offer="Landing page", need="Launch video", seconds=40)
        self.assertEqual(planner.normalize(request, planned, True),
                         "I offer a Landing page and need a Launch video in 5 hours 40s")
        self.assertNotIn("Landing page", planner.normalize(request, planned, False))
        self.assertEqual(planner.normalize("Can I get a reel?", planned, True), "Can I get a reel?")

    @patch.dict("os.environ", LOOPACT_AI="0")
    @patch.object(planner, "HTTPConnection")
    def test_disabled(self, connection):
        self.assertEqual(planner.infer("hello"), {})
        connection.assert_not_called()


if __name__ == "__main__":
    unittest.main()
