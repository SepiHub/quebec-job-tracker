"""Yearly pay for a job, using its real hours, and how it compares with the usual."""
import json
import re
from pathlib import Path

from occupations import FIELD_OF_CODE, TECH
from typical_pay import middle

USUAL = json.loads(Path(__file__).with_name("usual_pay.json").read_text("utf-8"))
FULL_TIME = 37.5
TOO_FAR = 60  # % above or below: more likely a job filed under the wrong occupation
HOURLY = re.compile(r"^\$ ([\d.,]+)(?: to \$ ([\d.,]+))? hourly")
HOURS = re.compile(r"/ ([\d.]+)(?: to ([\d.]+))?(?: hours (per week|bi-weekly)|\s*$)")


def number(text):
    return float(text.replace(",", ""))


def weekly_hours(pay_text):
    found = HOURS.search(pay_text or "")
    if not found:
        return None
    share = 2 if found[3] == "bi-weekly" else 1
    low = float(found[1]) / share
    high = float(found[2]) / share if found[2] else low
    # Over 50 is usually two weeks of hours without saying so.
    return (low, high) if 4 <= low <= high <= 50 else None


def pay_facts(row, field):
    """pay_low and pay_high a year, hourly rate and hours if given, and the usual pay."""
    low, high, text = row["pay_low"], row["pay_high"], row["pay_text"] or ""
    filed_right = FIELD_OF_CODE.get(row["noc"]) in (TECH, field)
    usual = USUAL.get(row["noc"]) if filed_right else None
    if low is None:
        return {"pay_low": usual and usual[0], "pay_high": usual and usual[2], "pay_guess": bool(usual),
                "rate": None, "hours": None, "usual": usual and usual[1], "versus": None}
    # Compared at full-time hours, so part-time jobs aren't marked down.
    versus = round(100 * middle(low, high) / usual[1]) - 100 if usual else None
    if versus is not None and abs(versus) > TOO_FAR:
        usual = versus = None
    hourly, hours, rate = HOURLY.match(text), weekly_hours(text), None
    if hourly and number(hourly[1]) < 1000:
        rate = [number(hourly[1]), number(hourly[2] or hourly[1])]
        start, end = hours or (FULL_TIME, FULL_TIME)
        low, high = round(rate[0] * start * 52), round(rate[1] * end * 52)
    return {"pay_low": low, "pay_high": high, "pay_guess": False, "rate": rate,
            "hours": hours and list(hours), "usual": usual and usual[1], "versus": versus}
