import tempfile
import unittest
from pathlib import Path
from service import JobService


class JobTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.db"
        self.jobs = JobService(self.path)
        self.addCleanup(self.jobs.db.close)
        self.job = dict(company=" Acme ", role="Developer", applied="2025-01-01", stage="Applied")

    def test_empty(self):
        self.assertIsNone(self.jobs.dashboard()["rate"])

    def test_conversion_and_deletion(self):
        self.jobs.save(self.job)
        self.jobs.save(self.job)
        key = self.jobs.save(dict(self.job, stage="Interview"))
        self.assertEqual(self.jobs.dashboard()["rate"], 33.3)
        self.jobs.delete(key)
        self.assertEqual(self.jobs.dashboard()["rate"], 0)

    def test_rounds_and_rejection(self):
        key = self.jobs.save(self.job)
        for stage in ["Interview", "Interview", "Rejected"]:
            self.jobs.save(dict(self.job, stage=stage), key)
        self.assertEqual(self.jobs.dashboard()["rate"], 100)
        self.jobs.save(dict(self.job, stage="Rejected", interviewed=False), key)
        self.assertEqual(self.jobs.dashboard()["interviews"], 0)

    def test_backfill_and_offers(self):
        self.jobs.save(dict(self.job, stage="Accepted", interviewed=True))
        self.jobs.save(dict(self.job, stage="Offer"))
        self.assertEqual(self.jobs.dashboard()["offers"], 2)
        self.assertEqual(self.jobs.dashboard()["rate"], 50)

    def test_persistence_and_sort(self):
        self.jobs.save(self.job)
        self.jobs.save(dict(self.job, applied="2025-02-01", notes="Follow up"))
        other = JobService(self.path)
        self.addCleanup(other.db.close)
        row = other.dashboard()["jobs"][0]
        self.assertEqual((row["company"], row["notes"]), ("Acme", "Follow up"))

    def test_invalid_input(self):
        for change in [dict(company=" "), dict(role=""), dict(stage="Other"),
                       dict(applied="2025-02-29"), dict(applied="9999-12-31"),
                       dict(interviewed="false"), dict(notes="x"*4001)]:
            with self.subTest(change=list(change)), self.assertRaises(ValueError):
                self.jobs.save(self.job | change)
        self.assertEqual(self.jobs.dashboard()["total"], 0)

    def test_missing_record(self):
        with self.assertRaises(LookupError):
            self.jobs.save(self.job, 9)
        with self.assertRaises(LookupError):
            self.jobs.delete(9)
