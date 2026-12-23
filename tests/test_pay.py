import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "board"))
import pay
from typical_pay import usual_pay


def facts(text, low, high, noc="21222", field="Programming"):
    return pay.pay_facts({"pay_text": text, "pay_low": low, "pay_high": high, "noc": noc}, field)


class Pay(unittest.TestCase):
    def test_part_time_uses_real_hours(self):
        found = facts("$ 21.00 hourly / 30 hours per week", 40950, 40950, "14101", "Office and administration")
        self.assertEqual((found["pay_low"], found["pay_high"], found["hours"]), (32760, 32760, [30, 30]))
        self.assertEqual(facts("$ 20.00 to $ 22.00 hourly (To be negotiated) / 60 to 80 hours bi-weekly", 39000, 42900)["pay_high"], 45760)
        self.assertIsNone(facts("$ 25.00 hourly / 60 hours per week", 48750, 48750)["hours"])
        self.assertEqual(facts("$ 30.00 hourly", 58500, 58500)["pay_low"], 58500)
        self.assertEqual(facts("$ 60,000 to $ 80,000 annually / 40 hours per week", 60000, 80000)["pay_low"], 60000)

    def test_compared_with_usual(self):
        usual = pay.USUAL["21222"][1]
        self.assertEqual(facts("", usual * 1.2, usual * 1.2)["versus"], 20)
        self.assertIsNone(facts("", usual * 2, usual * 2)["versus"])
        self.assertIsNone(facts("", usual, usual, "42201", "Engineering and automation")["versus"])

    def test_estimate_when_no_pay_is_listed(self):
        found = facts(None, None, None)
        self.assertTrue(found["pay_guess"] and found["pay_low"] < found["usual"] < found["pay_high"])
        self.assertEqual(facts(None, None, None, "00000")["pay_low"], None)

    def test_mass_posted_ads_count_once(self):
        row = lambda title, pay: {"NOC21 Code": "21222", "Province/Territory": "Québec", "Original Job Title": title,
                                  "Job Title": "", "Salary Minimum": pay, "Salary Maximum": pay, "Salary Per": "Year"}
        rows = [("2026-01", row("Spam", "200000"))] * 500 + [("2026-01", row(f"Job {n}", str(50000 + n * 1000))) for n in range(31)]
        self.assertEqual(usual_pay(rows)["21222"][3], 32)


if __name__ == "__main__":
    unittest.main()
