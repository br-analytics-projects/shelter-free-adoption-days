import csv
import gzip
from datetime import date
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import fetch_data

EVENTS = list(csv.DictReader(open(ROOT / "data" / "events.csv", encoding="utf-8")))


def test_events_follow_the_rule_in_the_plan():
    assert [sum(e["use"] == u for e in EVENTS) for u in ("main", "sensitivity", "block")] == [13, 5, 16]
    for e in EVENTS:
        start, end = date.fromisoformat(e["start_date"]), date.fromisoformat(e["end_date"])
        assert start <= end
        if e["use"] != "block":
            assert (end - start).days <= 2
            assert start < date(2023, 6, 1)
            assert e["species"] in ("cat", "both")
            assert e["source"].startswith("https://")
        if e["use"] == "main":
            assert e["date_status"] == "confirmed"


def test_fetch_reads_every_page(monkeypatch):
    monkeypatch.setattr(fetch_data, "PAGE", 2)
    pages = [[{"animal_id": "A1"}, {"animal_id": "A2"}], [{"animal_id": "A3"}]]
    urls = []

    def fake(url):
        urls.append(url)
        return pages[len(urls) - 1]

    assert len(fetch_data.fetch("x", ["animal_id"], get=fake)) == 3
    assert "offset=0" in urls[0] and "offset=2" in urls[1]


def test_save_fills_missing_values_and_is_repeatable(tmp_path):
    rows = [{"animal_id": "A1"}, {"animal_id": "A2", "breed": "Domestic Shorthair Mix"}]
    a, b = tmp_path / "a.gz", tmp_path / "b.gz"
    fetch_data.save(rows, ["animal_id", "breed"], a)
    fetch_data.save(rows, ["animal_id", "breed"], b)
    assert a.read_bytes() == b.read_bytes()
    assert gzip.decompress(a.read_bytes()).decode() == "animal_id,breed\nA1,\nA2,Domestic Shorthair Mix\n"


def test_private_columns_are_not_downloaded():
    for spec in fetch_data.FILES.values():
        assert not {"name", "found_location"} & set(spec["columns"])
