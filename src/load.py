"""Load stage: exports processed CSV and loads tables into SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

LOAD_ORDER = [
    "customers",
    "sellers",
    "products",
    "geolocation",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
    "fact_order_items",
]


def load_all(
    tables: dict[str, pd.DataFrame],
    processed_dir: Path,
    schema_path: Path,
    db_name: str = "supply_chain.db",
) -> Path:
    """Write ``fact_order_items.csv`` and load all tables into SQLite."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    fact_csv = processed_dir / "fact_order_items.csv"
    tables["fact_order_items"].to_csv(fact_csv, index=False)

    db_path = processed_dir / db_name
    schema_sql = schema_path.read_text(encoding="utf-8")

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        # Clear child tables before parents so re-running the pipeline is idempotent
        for table_name in reversed(LOAD_ORDER):
            conn.execute(f"DELETE FROM {table_name};")

        for table_name in LOAD_ORDER:
            df = tables[table_name]
            df.to_sql(table_name, conn, if_exists="append", index=False, chunksize=5000)
            print(f"[load]     {table_name:<22} {len(df):>9,} rows -> {db_path.name}")

    return db_path
