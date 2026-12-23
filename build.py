"""Build data/jobs.db from the monthly files in data/raw."""
import csv
import re
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "jobs.db"

HOURS_PER_YEAR = 37.5 * 52
PERIODS = {"Hour": HOURS_PER_YEAR, "Day": 260, "Week": 52, "Bi-weekly": 26,
           "Month": 12, "Year": 1}
# Outside this yearly range a full-time figure is almost certainly a typo or a
# wrong pay period (Quebec's minimum wage alone is over $30,000).
PAY_RANGE = (30_000, 300_000)
REMOTE = re.compile(r"\bremote\b|t[ée]l[ée]travail|work from home|virtuel", re.I)


def clean(value):
    value = (value or "").replace("\xa0", " ").strip()
    return None if value in ("", "NA", "*No data") else value


def yearly_pay(low, high, period):
    """Convert a pay range to yearly dollars, or (None, None) if unusable."""
    try:
        low = float(low.replace(",", ""))
        high = float(high.replace(",", "")) if high else low
        # Fix obvious unit mix-ups: "$57,000 hourly" and "$28 annually".
        if period == "Hour" and min(low, high) >= 20_000:
            period = "Year"
        elif period == "Year" and max(low, high) <= 200:
            period = "Hour"
        low, high = low * PERIODS[period], high * PERIODS[period]
    except (KeyError, ValueError, AttributeError):
        return None, None
    high = max(low, high)
    if low < PAY_RANGE[0] or high > PAY_RANGE[1]:
        return None, None
    return round(low), round(high)


def area_of(city, region):
    if city in ("Québec", "Lévis"):
        return "Quebec City / Lévis"
    if region and region.startswith(("Capitale-Nationale", "Chaudière-Appalaches")):
        return "Nearby"
    return "Rest of Quebec" if city or region else "Not stated"


def to_posting(row, month):
    get = lambda name: clean(row.get(name))
    own_title = get("Original Job Title")
    title = own_title or get("Job Title") or "(no title)"
    city, region = get("City"), get("Economic  Region")
    telework = get("Employment Term Telework")
    vacancies = get("Vacancy Count")
    return (
        row["WIC Job Location Snapshot ID"], month,
        row["First Posting Date"].replace("/", "-"),
        title, int(own_title is None), row["NOC21 Code"], city, region,
        get("Work Location Postal Code"), area_of(city, region),
        int(telework not in (None, "No", "0") or bool(REMOTE.search(title))),
        int(vacancies) if vacancies and vacancies.isdigit() else None,
        get("Education LOS"), get("Experience Level"), get("Salary Condition Detail"),
        *yearly_pay(get("Salary Minimum"), get("Salary Maximum"), get("Salary Per")),
        int(row["External Indicator"] == "1"),
    )


def read_month(path, nocs):
    """Return (month, all Quebec postings, tracked postings) for one file."""
    total, tracked = 0, []
    with open(path, encoding="utf-16", newline="") as handle:
        for row in csv.DictReader(handle, delimiter="\t"):
            if row["Province/Territory"] != "Québec":
                continue
            total += 1
            if row["NOC21 Code"] in nocs:
                tracked.append(to_posting(row, path.stem))
    return path.stem, total, tracked


def make_db(path, months):
    """Create the database from read_month results."""
    db = sqlite3.connect(path)
    db.executescript((ROOT / "sql" / "schema.sql").read_text("utf-8"))
    for month, total, tracked in months:
        db.execute("INSERT INTO monthly_totals VALUES (?, ?)", (month, total))
        db.executemany(f"INSERT INTO postings VALUES ({','.join('?' * 18)})", tracked)
    db.executescript((ROOT / "sql" / "flags.sql").read_text("utf-8"))
    db.commit()
    return db


def tracked_nocs():
    db = sqlite3.connect(":memory:")
    db.executescript((ROOT / "sql" / "schema.sql").read_text("utf-8"))
    return {noc for (noc,) in db.execute("SELECT noc FROM roles")}


if __name__ == "__main__":
    files = sorted(RAW.glob("*.csv"))
    if not files:
        raise SystemExit("No files in data/raw. Run download.py first.")
    with ProcessPoolExecutor(4) as pool:
        months = list(pool.map(read_month, files, [tracked_nocs()] * len(files)))
    fresh = DB.with_suffix(".new")
    fresh.unlink(missing_ok=True)
    db = make_db(fresh, months)
    for status, count in db.execute(
            "SELECT status, COUNT(*) FROM flags GROUP BY 1 ORDER BY 2 DESC"):
        print(f"{status:12} {count:6,}")
    db.close()
    fresh.replace(DB)
