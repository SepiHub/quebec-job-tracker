"""Write docs/data/jobs.json, the file the website reads.

Only facts and links are published. The ads' own text stays out of it.
"""
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone

from collect import MASS_TOWNS, ROOT, SITE, connect
from pay import pay_facts
from read_ads import analyse, rules

OUT = ROOT / "docs" / "data" / "jobs.json"


def repair(text):
    """Job Bank turns some dashes and apostrophes into question marks. Put them back."""
    return re.sub(r" \?(?= )", " –", re.sub(r"(?<=\w)\?(?=\w)", "’", text or ""))


def ad_name(row):
    return row["employer"], row["source_title"] or row["title"]


def open_jobs(db, today=None):
    """Every open job once, without mass-posted ads. Returns (jobs, hidden ads)."""
    today = today or date.today()
    rows = db.execute("SELECT * FROM live_jobs WHERE detailed > 0 ORDER BY posted DESC, id DESC").fetchall()
    newest = db.execute("SELECT MAX(last_seen) FROM live_jobs").fetchone()[0] or today.isoformat()
    # A job can slip through one search, so it counts as gone after three days.
    gone = (date.fromisoformat(newest) - timedelta(days=3)).isoformat()
    towns, jobs, seen, hidden = {}, [], {}, 0
    for row in rows:
        towns.setdefault(ad_name(row), set()).add(row["city"])
    for row in rows:
        if (row["expires"] or "9999") < today.isoformat() or row["last_seen"] < gone:
            continue
        if len(towns[ad_name(row)]) >= MASS_TOWNS:
            hidden += 1
            continue
        if row["detailed"] != 1:
            continue
        key = tuple((row[name] or "").lower() for name in ("source_title", "title", "employer", "city"))
        if key in seen:
            seen[key]["copies"] += 1
            continue
        link = row["apply_url"] or ""
        facts = analyse(dict(row))
        job = {
            "id": row["id"], "title": repair(row["source_title"] or row["title"]), "employer": repair(row["employer"]),
            "city": row["city"], "posted": row["posted"], "expires": row["expires"],
            **pay_facts(row, facts["field"]), "source": row["source"],
            "url": link if link.startswith("https://") else f"{SITE}/jobposting/{row['id']}",
            "described": bool(row["description"]), "copies": 1, **facts,
        }
        seen[key] = job
        jobs.append(job)
    return jobs, hidden


if __name__ == "__main__":
    db = connect()
    waiting = db.execute("SELECT COUNT(*) FROM live_jobs WHERE detailed = 0").fetchone()[0]
    jobs, hidden = open_jobs(db)
    if not jobs:
        sys.exit("No jobs to publish, so the website's file was left as it is.")
    before = len(json.loads(OUT.read_text("utf-8"))["jobs"]) if OUT.exists() else 0
    if len(jobs) < before / 2:
        sys.exit(f"Only {len(jobs)} jobs, down from {before}. Something is wrong, so nothing was changed.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"), "hidden": hidden, "rules": rules(), "jobs": jobs}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"{len(jobs)} jobs written, {hidden} mass-posted ads hidden, {waiting} not read yet")
