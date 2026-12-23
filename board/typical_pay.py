"""Work out the usual pay for each occupation from a year of Quebec postings.

Run it after download.py. The result, usual_pay.json, is kept in the repository:
{occupation code: [lower quarter, middle, upper quarter, ads used]}, in dollars a
year at 37.5 hours a week.
"""
import csv
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from build import RAW, yearly_pay
from occupations import FIELD_OF_CODE

MIN_ADS = 30


def middle(low, high):
    """One figure for a pay range. A very wide range says little, so stay near its start."""
    return min((low + high) / 2, low * 1.25)


def usual_pay(rows):
    seen, pays = set(), {}
    for month, row in rows:
        noc = row["NOC21 Code"]
        if row["Province/Territory"] != "Québec" or noc not in FIELD_OF_CODE:
            continue
        low, high = yearly_pay(row["Salary Minimum"], row["Salary Maximum"], row["Salary Per"])
        title = (row["Original Job Title"] or row["Job Title"]).strip().lower()
        # The same ad posted in many towns counts once a month.
        key = (month, noc, title, low, high)
        if low is None or key in seen:
            continue
        seen.add(key)
        pays.setdefault(noc, []).append(middle(low, high))
    return {noc: [*(round(value, -2) for value in statistics.quantiles(values, n=4)), len(values)]
            for noc, values in sorted(pays.items()) if len(values) >= MIN_ADS}


def read_rows():
    for file in sorted(RAW.glob("*.csv")):
        with file.open(encoding="utf-16", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                yield file.stem, row


if __name__ == "__main__":
    result = usual_pay(read_rows())
    text = json.dumps(result).replace("], ", "],\n ")
    Path(__file__).with_name("usual_pay.json").write_text(text + "\n", "utf-8")
    print(f"Usual pay for {len(result)} of {len(FIELD_OF_CODE)} occupations")
