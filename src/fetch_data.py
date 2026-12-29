"""Download Austin shelter intakes and outcomes (October 2013 to May 2025).

Saves cats and dogs only, without names or the address where an animal was found.
Run: python src/fetch_data.py
"""

import csv
import gzip
import io
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

SITE = "https://data.austintexas.gov/resource"
PAGE = 50_000
OUT = Path(__file__).resolve().parent.parent / "data" / "raw"

FILES = {
    "intakes": {
        "id": "wter-evkm",
        "columns": ["animal_id", "datetime", "intake_type", "intake_condition", "animal_type",
                    "sex_upon_intake", "age_upon_intake", "breed", "color"],
        "expected_cats": 69_324,
    },
    "outcomes": {
        "id": "9t4d-g238",
        "columns": ["animal_id", "date_of_birth", "datetime", "outcome_type", "outcome_subtype",
                    "animal_type", "sex_upon_outcome", "age_upon_outcome", "breed", "color"],
        "expected_cats": 69_399,
    },
}


def get_json(url, tries=4):
    """Read a URL as JSON, waiting longer after each failure."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=120) as response:
                return json.load(response)
        except OSError:
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2**attempt)


def fetch(dataset_id, columns, get=get_json, where="animal_type in('Cat','Dog')"):
    """Download every matching row, one page at a time. The default keeps cats and dogs only."""
    rows = []
    while True:
        parameters = {"$select": ",".join(columns), "$order": ":id", "$limit": PAGE, "$offset": len(rows)}
        if where:
            parameters["$where"] = where
        query = urllib.parse.urlencode(parameters)
        page = get(f"{SITE}/{dataset_id}.json?{query}")
        rows.extend(page)
        if len(page) < PAGE:
            return rows


def save(rows, columns, path):
    """Write a compressed CSV that is identical each time the data is identical."""
    text = io.StringIO()
    writer = csv.DictWriter(text, fieldnames=columns, restval="", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(text.getvalue().encode("utf-8"), mtime=0))


def main():
    for name, spec in FILES.items():
        rows = fetch(spec["id"], spec["columns"])
        cats = sum(row["animal_type"] == "Cat" for row in rows)
        if cats != spec["expected_cats"]:
            raise SystemExit(f"{name}: found {cats:,} cats, expected {spec['expected_cats']:,}. Nothing saved.")
        save(rows, spec["columns"], OUT / f"{name}.csv.gz")
        print(f"{name}: {len(rows):,} rows, {cats:,} cats")


if __name__ == "__main__":
    main()
