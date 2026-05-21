"""
load_csv.py
-----------
Reads a local CSV file and loads it into a SQLite database.
Run this ONCE before starting the app:
    python load_csv.py

By default it reads 'orders.csv' and writes 'orders.db'.
Change CSV_FILE and DB_FILE below to use your own files.
"""

import sqlite3
import csv
import os

# ── CONFIG ────────────────────────────────────────────────────────────────────
CSV_FILE = "orders.csv"   # path to your CSV file
DB_FILE  = "orders.db"    # SQLite database that will be created
TABLE    = "orders"       # table name inside the DB
# ─────────────────────────────────────────────────────────────────────────────


def infer_type(value: str) -> str:
    """Guess INTEGER or REAL vs TEXT from a sample value."""
    try:
        int(value)
        return "INTEGER"
    except ValueError:
        pass
    try:
        float(value)
        return "REAL"
    except ValueError:
        pass
    return "TEXT"


def load_csv_to_sqlite(csv_file: str, db_file: str, table: str) -> None:
    if not os.path.exists(csv_file):
        raise FileNotFoundError(
            f"CSV file '{csv_file}' not found. "
            "Make sure it is in the same folder as this script."
        )

    with open(csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows    = list(reader)

    if not rows:
        raise ValueError("CSV file is empty.")

    # Infer column types from the first data row
    sample   = rows[0]
    col_defs = ", ".join(
        f'"{col}" {infer_type(sample[col])}' for col in headers
    )

    conn   = sqlite3.connect(db_file)
    cursor = conn.cursor()

    # Drop and recreate so re-running is always safe
    cursor.execute(f'DROP TABLE IF EXISTS "{table}"')
    cursor.execute(f'CREATE TABLE "{table}" ({col_defs})')

    placeholders = ", ".join("?" * len(headers))
    for row in rows:
        values = [row[col] for col in headers]
        cursor.execute(
            f'INSERT INTO "{table}" VALUES ({placeholders})', values
        )

    conn.commit()
    conn.close()

    print(f"✅ Loaded {len(rows)} rows from '{csv_file}' → '{db_file}' (table: {table})")
    print(f"   Columns detected: {', '.join(headers)}")


if __name__ == "__main__":
    load_csv_to_sqlite(CSV_FILE, DB_FILE, TABLE)
