"""Clean the raw files and join them into one row per shelter stay.

Runs sql/01_stays.sql in DuckDB, then stops if the result does not reproduce the
numbers in PLAN.md. Run: python src/build_stays.py
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DATABASE = ROOT / "data" / "shelter.duckdb"

IN_CARE = """
    SELECT COUNT(*) FROM stays
    WHERE has_outcome AND intake_date < DATE '{day}' AND outcome_date >= DATE '{day}' AND {species}
"""
ADOPTED = """
    SELECT COUNT(*) FROM outcomes
    WHERE outcome_type = 'Adoption' AND animal_type = '{animal}'
      AND CAST(outcome_at AS DATE) BETWEEN DATE '2014-07-12' AND DATE '2014-07-13'
"""

# name, query, expected, allowed difference
CHECKS = [
    ("Cat intakes, raw",
     "SELECT COUNT(*) FROM read_csv(getvariable('intakes_file'), all_varchar=true) WHERE animal_type='Cat'",
     69_324, 0),
    ("Cat outcomes, raw",
     "SELECT COUNT(*) FROM read_csv(getvariable('outcomes_file'), all_varchar=true) WHERE animal_type='Cat'",
     69_399, 0),
    ("Cats adopted July 12 to 13, 2014", ADOPTED.format(animal="Cat"), 192, 0),
    ("Dogs adopted July 12 to 13, 2014", ADOPTED.format(animal="Dog"), 36, 0),
    # The shelter published rounded or approximate counts for these two, so allow 2%.
    ("Cats in care June 27, 2016", IN_CARE.format(day="2016-06-27", species="species = 'cat'"), 800, 16),
    ("Cats and dogs in care June 22, 2022", IN_CARE.format(day="2022-06-22", species="true"), 1_081, 22),
]


def build(database=DATABASE):
    con = duckdb.connect(str(database))
    con.execute(f"SET VARIABLE intakes_file = '{RAW / 'intakes.csv.gz'}'")
    con.execute(f"SET VARIABLE outcomes_file = '{RAW / 'outcomes.csv.gz'}'")
    con.execute((ROOT / "sql" / "01_stays.sql").read_text(encoding="utf-8"))
    return con


def run_checks(con):
    """Return (name, expected, found, passed) for every check."""
    results = []
    for name, query, expected, allowed in CHECKS:
        found = con.execute(query).fetchone()[0]
        results.append((name, expected, found, abs(found - expected) <= allowed))
    return results


def main():
    con = build()
    results = run_checks(con)
    for name, expected, found, passed in results:
        print(f"{'pass' if passed else 'FAIL'}  {name}: expected {expected:,}, found {found:,}")
    if not all(r[3] for r in results):
        raise SystemExit("The cleaned data does not reproduce the published numbers.")


if __name__ == "__main__":
    main()
