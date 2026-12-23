"""Collect current Quebec analyst, IT and programming jobs from Job Bank.

Pages are requested one at a time, 5 seconds apart, as the site's robots.txt
asks. Jobs already saved are not requested again.
"""
import argparse
import html
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from build import yearly_pay
from occupations import FIELD_OF_CODE
from places import km_from_levis

DB = ROOT / "data" / "live.db"
SITE = "https://www.jobbank.gc.ca/jobsearch"
DELAY = 5
MASS_TOWNS = 20  # the same ad in this many towns is mass-posted
COPIES_READ = 5  # copies to read before the rest of a mass-posted ad is skipped
PERIODS = {"HOUR": "Hour", "DAY": "Day", "WEEK": "Week", "BIWEEKLY": "Bi-weekly",
           "MONTH": "Month", "YEAR": "Year"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS live_jobs (
    id INTEGER PRIMARY KEY, title TEXT, source_title TEXT, employer TEXT,
    city TEXT, postal_code TEXT, posted TEXT, expires TEXT, noc TEXT,
    workplace TEXT, languages TEXT, pay_text TEXT, pay_low REAL, pay_high REAL,
    education TEXT, experience TEXT, description TEXT, source TEXT,
    apply_url TEXT, first_seen TEXT, last_seen TEXT, detailed INTEGER DEFAULT 0
);
"""


def connect():
    DB.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


class Fetcher:
    """Gets pages with a pause between requests."""

    def __init__(self):
        self.last = 0

    def get(self, url):
        wait = self.last + DELAY - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (personal job search)"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read().decode("utf-8", "replace")
        finally:
            self.last = time.monotonic()


def text_of(fragment):
    fragment = re.sub(r'(?s)<span class="(?:wb-inv|fa )[^>]*>.*?</span>', " ", fragment or "")
    plain = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return re.sub(r"\s+", " ", plain).strip()


def find(pattern, page):
    match = re.search(pattern, page, re.S)
    return match[1] if match else None


def parse_list(page):
    """Return the jobs shown on one search results page."""
    jobs = []
    for job_id, body in re.findall(r'(?s)<article id="article-(\d+)"(.*?)</article>', page):
        day = text_of(find(r'<li class="date">(.*?)</li>', body))
        jobs.append({
            "id": int(job_id),
            "title": text_of(find(r'<span class="noctitle">(.*?)</span>', body)),
            "employer": text_of(find(r'<li class="business">(.*?)</li>', body)),
            "city": re.sub(r"\s*\(QC\).*", "", text_of(find(r'<li class="location">(.*?)</li>', body))),
            "posted": datetime.strptime(day, "%B %d, %Y").date().isoformat(),
            "source": text_of(find(r'job-source-icon-\d+">\s*<span class="wb-inv">(.*?)</span>', body)),
        })
    return jobs


def parse_job(page):
    """Return the details from one job page."""
    prop = lambda name: text_of(find(rf'property="{name}"[^>]*>(.*?)</', page))
    content = lambda name: find(rf'property="{name}" content="([^"]*)"', page)
    description = text_of(find(r'property="description">(.*?)</span>\s*<ul', page))
    pay = find(r'property="baseSalary"(.*?)</li>', page) or ""
    overview = lambda name: text_of(find(rf"<h4>\s*{name}\s*</h4>(.*?)(?:<h4|</div>)", page)) or None
    pay_low, pay_high = yearly_pay(content("minValue"), content("maxValue"),
                                   PERIODS.get(prop("unitText")))
    return {
        "source_title": text_of(find(r'orig-title-label">.*?</span>(.*?)</span>', page)) or None,
        "postal_code": prop("postalCode") or None,
        "expires": (prop("validThrough") or "")[:10] or None,
        "noc": find(r'job_noccode">(\d+)<', page),
        "workplace": text_of(find(r'Work location</span>\s*<span>(.*?)</span>', page)) or None,
        "languages": overview("Languages"),
        "education": overview("Education"),
        "experience": overview("Experience"),
        "pay_text": re.sub(r"\b(?:HOUR|DAY|WEEK|BIWEEKLY|MONTH|YEAR)\b ?", "",
                           text_of("<a " + pay.split("<span id=")[0])) or None,
        "pay_low": pay_low, "pay_high": pay_high,
        "description": description,
        "apply_url": html.unescape(find(r'id="externalJobLink"[^>]*href="([^"]+)"', page) or "") or None,
    }


def save(db, job_id, values):
    sets = ", ".join(f"{name} = ?" for name in values)
    db.execute(f"UPDATE live_jobs SET {sets} WHERE id = ?", (*values.values(), job_id))
    db.commit()


def mass_posted(db, job):
    """The advertised title, if this looks like one more copy of a mass-posted ad."""
    same = (job["employer"], job["title"])
    towns = db.execute("SELECT COUNT(DISTINCT city) FROM live_jobs WHERE employer = ? AND title = ?", same).fetchone()[0]
    if towns < MASS_TOWNS:
        return None
    titles = [row[0] for row in db.execute("SELECT COALESCE(source_title, title) FROM live_jobs"
                                           " WHERE employer = ? AND title = ? AND detailed > 0", same)]
    return titles[0] if len(titles) >= COPIES_READ and len(set(titles)) == 1 else None


def collect(progress=print, limit=None, minutes=None):
    """Update data/live.db. Returns (new jobs, pages that failed)."""
    db, web, today = connect(), Fetcher(), date.today().isoformat()
    new = failed = 0
    # One occupation at a time: long result lists repeat some jobs and miss others.
    searches = [(noc, number) for noc in sorted(FIELD_OF_CODE) for number in range(1, 21)]
    finished = set()
    for noc, number in searches:
        if noc in finished:
            continue
        progress(f"Searching occupation {noc}, page {number}")
        jobs = parse_list(web.get(f"{SITE}/jobsearch?fprov=QC&fage=30&sort=D&fn21={noc}&page={number}"))
        for job in jobs:
            new += db.execute(
                "INSERT OR IGNORE INTO live_jobs (id, title, employer, city, posted, source, first_seen)"
                " VALUES (:id, :title, :employer, :city, :posted, :source, :today)",
                {**job, "today": today}).rowcount
            db.execute("UPDATE live_jobs SET last_seen = ? WHERE id = ?", (today, job["id"]))
        db.commit()
        if len(jobs) < 25:
            finished.add(noc)
    waiting = db.execute("SELECT id, city, employer, title FROM live_jobs WHERE detailed = 0"
                         " ORDER BY posted DESC, id DESC").fetchall()
    # Nearest first, so a run that stops early still covers Lévis.
    waiting.sort(key=lambda job: distance if (distance := km_from_levis(job["city"])) is not None else 9999)
    stop = time.monotonic() + minutes * 60 if minutes else None
    for count, job in enumerate(waiting[:limit], 1):
        if stop and time.monotonic() > stop:
            progress(f"Out of time, {len(waiting) - count + 1} jobs left for the next run")
            break
        if copied := mass_posted(db, job):
            save(db, job["id"], {"detailed": 2, "source_title": copied})
            continue
        progress(f"Reading job {count} of {len(waiting)}")
        try:
            page = web.get(f"{SITE}/jobposting/{job['id']}")
            if 'property="description"' not in page:
                raise ValueError("page layout not recognised")
            details = parse_job(page)  # some partner ads have an empty description
            save(db, job["id"], {**details, "detailed": 1})
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            failed += 1
            progress(f"Job {job['id']} skipped: {error}")
            if isinstance(error, urllib.error.HTTPError) and error.code in (404, 410):
                save(db, job["id"], {"detailed": -1})
    db.close()
    return new, failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="read at most this many job pages")
    parser.add_argument("--minutes", type=int, help="stop reading job pages after this long")
    options = parser.parse_args()
    new, failed = collect(limit=options.limit, minutes=options.minutes)
    print(f"New jobs: {new}, failed pages: {failed}")
