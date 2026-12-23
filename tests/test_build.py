import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import build


def posting(id, title="Analyste", city="Québec", posted="2026-11-01", pay="$60,000",
            generic=0):
    area = build.area_of(city, None)
    return (id, posted[:7], posted, title, generic, "21222", city, None, None, area, 0,
            1, None, None, pay, 60000, 60000, 1)


def statuses(*rows):
    db = build.make_db(":memory:", [("2026-11", len(rows), rows)])
    return dict(db.execute("SELECT id, status FROM flags"))


class Pay(unittest.TestCase):
    def test_periods(self):
        self.assertEqual(build.yearly_pay("20", "30", "Hour"), (39000, 58500))
        self.assertEqual(build.yearly_pay("60000", None, "Year"), (60000, 60000))

    def test_unit_mix_ups(self):
        self.assertEqual(build.yearly_pay("57492", "105469", "Hour"), (57492, 105469))
        self.assertEqual(build.yearly_pay("28", "28", "Year"), (54600, 54600))

    def test_unusable(self):
        for args in [("101", "101", "Day"), ("85", "105000", "Hour"),
                     ("90000", "1250000", "Year"), (None, None, None)]:
            self.assertEqual(build.yearly_pay(*args), (None, None))


class Flags(unittest.TestCase):
    def test_mass_posted_needs_20_towns(self):
        rows = [posting(str(i), city=f"Town {i}") for i in range(20)]
        self.assertEqual(set(statuses(*rows).values()), {"mass_posted"})
        found = list(statuses(*rows[:19]).values())
        self.assertEqual((found.count("unique"), found.count("copy")), (1, 18))

    def test_copy_keeps_the_local_town(self):
        found = statuses(posting("a", city="Alma"), posting("b", city="Lévis"))
        self.assertEqual(found, {"a": "copy", "b": "unique"})

    def test_repost_window(self):
        found = statuses(posting("a", posted="2026-01-01"),
                         posting("b", posted="2026-02-01"),
                         posting("c", posted="2026-06-01"))
        self.assertEqual(found, {"a": "unique", "b": "repost", "c": "unique"})

    def test_generic_titles_are_not_copies(self):
        found = statuses(posting("a", generic=1), posting("b", city="Alma", generic=1))
        self.assertEqual(set(found.values()), {"unique"})

    def test_different_pay_is_a_different_job(self):
        found = statuses(posting("a"), posting("b", pay="$70,000"))
        self.assertEqual(set(found.values()), {"unique"})


if __name__ == "__main__":
    unittest.main()
