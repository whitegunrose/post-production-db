"""Combine the numbered files in sql/ into one submission script.

Usage:  python tools/build_final_sql.py
Output: final_project.sql (in the repo's top folder)

The validation tests (08_tests.sql) are left out on purpose: several
of them are supposed to fail, and an error stops a script in Workbench.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = [
    "01_schema.sql",
    "02_constraints.sql",
    "03_indexes.sql",
    "04_features.sql",
    "05_sample_data.sql",
    "06_queries.sql",
    "07_transaction.sql",
]

HEADER = """-- ============================================================
-- COMP 440 Semester Database Project — Team 1
-- Movie Post Production Management System
-- Final SQL script: runs from top to bottom on a clean MySQL 8 server.
-- Generated from the files in sql/ by tools/build_final_sql.py
-- ============================================================

"""


def main():
    out = [HEADER]
    for name in PARTS:
        text = (ROOT / "sql" / name).read_text(encoding="utf-8").strip()
        out.append(f"-- >>> from sql/{name}\n{text}\n\n")
    target = ROOT / "final_project.sql"
    target.write_text("".join(out), encoding="utf-8")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
