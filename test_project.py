import unittest
from unittest.mock import patch
import aha_alert as app


class Qualification(unittest.TestCase):
    def setUp(self):
        self.db = app.connect(":memory:")
        self.addCleanup(self.db.close)
        self.batch = app.fixture()[:104]  # Four identity/group messages plus 100 calls

    def run_batch(self):
        return app.process(self.db, self.batch)["delivered"]

    def test_replay(self):
        self.assertEqual(self.run_batch(), 1)
        self.assertEqual(self.run_batch(), 0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0],100)

    def test_day_seven_boundary(self):
        self.batch[-1]["timestamp"] = "2026-01-08T00:00:00Z"
        self.assertEqual(self.run_batch(),0)

    def test_late_arrival(self):
        last = self.batch.pop()
        self.assertEqual(self.run_batch(),0)
        self.batch = [last]
        self.assertEqual(self.run_batch(),1)

    def test_error(self):
        self.batch[-1]["properties"]["status_code"] = 500
        self.assertEqual(self.run_batch(),0)

    def test_paid(self):
        for event in self.batch:
            if event["type"]=="group":
                event["traits"]["plan"]="paid"
        self.assertEqual(self.run_batch(),0)

    def test_exact_score(self):
        for event in self.batch:
            if event["type"]=="identify":
                event["traits"]["email"]="test@gmail.com"
            if event["type"]=="track":
                event["userId"]="acme-0"
        self.assertEqual(self.run_batch(),1)
        self.assertIn("= 70",self.db.execute("SELECT body FROM alerts").fetchone()[0])

    @patch("aha_alert.urlopen")
    def test_slack_retry(self,send):
        send.side_effect = OSError()
        url = "https://example.invalid/test"
        self.assertEqual(app.process(self.db,self.batch,url)["pending"],1)
        send.side_effect = None
        send.return_value.__enter__.return_value.read.return_value=b"ok"
        self.assertEqual(app.process(self.db,self.batch,url)["delivered"],1)
        self.assertEqual(app.process(self.db,self.batch,url)["delivered"],0)
        self.assertEqual(send.call_count,2)


if __name__=="__main__":
    unittest.main(verbosity=2)
