import sqlite3
import tempfile
import unittest
from pathlib import Path
from monitor import analyze


class MonitorTests(unittest.TestCase):
    def check_rows(self, rows):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.csv"
            path.write_text("minute_utc,device,attempts,failures\n" + rows)
            return analyze(path)

    def test_exact_threshold(self):
        self.assertTrue(self.check_rows("10:00,TV,20,1")[0][3])

    def test_weighted_rate(self):
        result = self.check_rows("10:00,TV,10,1\n10:00,TV,90,0")
        self.assertEqual(result, [("10:00", "TV", 1.0, False)])

    def test_impossible_counts(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.check_rows("10:00,TV,1,2")

    def test_sample(self):
        rows = analyze(Path(__file__).with_name("playback.csv"))
        self.assertEqual([(m, d) for m, d, _, alert in rows if alert],
                         [("18:01", "TV"), ("18:02", "TV")])

    def test_zero_attempts(self):
        self.assertEqual(self.check_rows("10:00,TV,0,0"),
                         [("10:00", "TV", None, False)])

    def test_empty_batch_with_active_batch(self):
        result = self.check_rows("10:00,TV,0,0\n10:00,TV,100,8")
        self.assertEqual(result, [("10:00", "TV", 8.0, True)])

    def test_failures_without_attempts(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.check_rows("10:00,TV,0,1")
