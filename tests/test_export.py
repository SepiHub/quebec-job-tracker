import json
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent / "board"))
import collect
import export

TODAY = date.today().isoformat()


class Export(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(collect, "DB", Path(folder.name) / "live.db")
        patch.start()
        self.addCleanup(patch.stop)
        self.db = collect.connect()
        self.addCleanup(self.db.close)

    def add(self, id, city="Québec", title="Analyste", expires=None, seen=TODAY, url=None):
        self.db.execute("INSERT INTO live_jobs (id, title, employer, city, posted, expires, last_seen, description,"
                        " apply_url, detailed) VALUES (?, ?, 'Acme', ?, ?, ?, ?, 'SECRET TEXT with SQL', ?, 1)",
                        (id, title, city, TODAY, expires, seen, url))

    def jobs(self):
        return {job["id"]: job for job in export.open_jobs(self.db)[0]}

    def test_broken_punctuation(self):
        self.add(1, title="Analyste d?affaires ? Web, prêt ?")
        self.assertEqual(self.jobs()[1]["title"], "Analyste d’affaires – Web, prêt ?")

    def test_same_ad_twice_shows_once(self):
        self.add(1), self.add(2)
        self.assertEqual({id: job["copies"] for id, job in self.jobs().items()}, {2: 2})

    def test_closed_jobs_are_left_out(self):
        old = (date.today() - timedelta(days=10)).isoformat()
        self.add(1, title="A", expires=old), self.add(2, title="B", seen=old), self.add(3, title="C")
        self.assertEqual(set(self.jobs()), {3})

    def test_mass_posted_ads_are_hidden(self):
        for id in range(20):
            self.add(id, city=f"Town {id}")
        self.add(99, title="Real job")
        jobs, hidden = export.open_jobs(self.db)
        self.assertEqual(([job["id"] for job in jobs], hidden), ([99], 20))

    def test_spam_copies_are_recognised_early(self):
        for id in range(25):
            self.add(id, city=f"Town {id}")
        self.db.execute("UPDATE live_jobs SET detailed = 0 WHERE id >= 5")
        self.assertEqual(collect.mass_posted(self.db, {"employer": "Acme", "title": "Analyste"}), "Analyste")
        self.db.execute("UPDATE live_jobs SET source_title = 'Another job' WHERE id = 1")
        self.assertIsNone(collect.mass_posted(self.db, {"employer": "Acme", "title": "Analyste"}))

    def test_ad_text_is_not_published(self):
        self.add(1)
        self.assertNotIn("SECRET", json.dumps(self.jobs()))

    def test_only_https_links(self):
        self.add(1, url="javascript:alert(1)")
        self.assertTrue(self.jobs()[1]["url"].startswith("https://www.jobbank.gc.ca/"))


if __name__ == "__main__":
    unittest.main()
