"""Turn the current shelter records into the small tables behind the "shelter today" page.

Run: python src/build_live.py RAW_FOLDER      (RAW_FOLDER is the output of src/fetch_live.py)
Writes data/live/today.csv, waiting.csv and weekly.csv.
"""

import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "live"


def build(raw, today):
    con = duckdb.connect()
    for name in ("live_intakes", "live_outcomes"):
        con.execute(f"SET VARIABLE {name}_file = '{Path(raw) / (name + '.csv.gz')}'")
    con.execute(f"SET VARIABLE today = '{today}'")
    con.execute((ROOT / "sql" / "02_live.sql").read_text(encoding="utf-8"))
    return con


def main(raw):
    con = build(raw, datetime.now(ZoneInfo("America/Chicago")).date())
    in_care, adopted = con.execute("SELECT cats_in_care, adopted_last_30_days FROM live_today").fetchone()
    if not in_care or not adopted:
        raise SystemExit("No cats in care or no recent adoptions, so the download looks broken. Nothing saved.")
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("today", "waiting", "weekly"):
        con.execute(f"COPY live_{name} TO '{OUT / (name + '.csv')}' (HEADER)")
    print(con.execute("SELECT * FROM live_today").df().to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
