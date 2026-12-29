"""Download the shelter's current records (system in use since May 5, 2025).

Leaves out names and the address where an animal was found.
Run: python src/fetch_live.py OUTPUT_FOLDER
"""

import sys
from pathlib import Path

import fetch_data

FILES = {
    "live_intakes": ("pyqf-r2dc", ["id", "source_date", "animal_id", "type", "source_name", "date_of_birth",
                                   "intake_health_condition"]),
    "live_outcomes": ("gsvs-ypi7", ["id", "outcome_date", "animal_id", "type", "outcome_status",
                                    "date_of_birth", "intake_date", "days_in_shelter"]),
}


def main(folder):
    for name, (dataset_id, columns) in FILES.items():
        rows = fetch_data.fetch(dataset_id, columns, where=None)
        if len(rows) < 1_000:
            raise SystemExit(f"{name}: only {len(rows)} rows. Nothing saved.")
        fetch_data.save(rows, columns, Path(folder) / f"{name}.csv.gz")
        print(f"{name}: {len(rows):,} rows")


if __name__ == "__main__":
    main(sys.argv[1])
