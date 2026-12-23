"""Download the most recent monthly Job Bank files (English) into data/raw.

Source: Job Postings Advertised on Canada's National Job Bank Website,
Open Government Licence - Canada. Files already downloaded are skipped.
"""
import argparse
import json
import re
import shutil
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DATASET = "ea639e28-c0fc-48bf-b5dd-b8899bd43072"
API = f"https://open.canada.ca/data/api/action/package_show?id={DATASET}"
RAW = Path(__file__).parent / "data" / "raw"
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]


def list_months():
    """Return {"2026-11": url, ...} for every English monthly file."""
    with urllib.request.urlopen(API, timeout=60) as response:
        resources = json.load(response)["result"]["resources"]
    found = {}
    for item in resources:
        match = re.match(r"\s*([A-Za-z]+)\s+(\d{4})", item["name"])
        if not match or "en" not in item.get("language", []) or item["format"] != "CSV":
            continue
        month = match[1].lower()
        if month in MONTHS:
            found[f"{match[2]}-{MONTHS.index(month) + 1:02d}"] = item["url"]
    return found


def fetch(month, url):
    target = RAW / f"{month}.csv"
    if target.exists():
        return f"{month}: already here"
    partial = target.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=120) as response, open(partial, "wb") as out:
        shutil.copyfileobj(response, out)
        expected = response.headers.get("Content-Length")
    size = partial.stat().st_size
    if expected and int(expected) != size:
        raise IOError(f"{month}: got {size} of {expected} bytes")
    partial.rename(target)
    return f"{month}: {size / 1e6:.0f} MB"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--months", type=int, default=12)
    count = parser.parse_args().months
    RAW.mkdir(parents=True, exist_ok=True)
    months = sorted(list_months().items())[-count:]
    with ThreadPoolExecutor(3) as pool:
        for line in pool.map(lambda pair: fetch(*pair), months):
            print(line)
