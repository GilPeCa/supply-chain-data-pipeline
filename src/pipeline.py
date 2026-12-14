"""Pipeline orchestrator: extract -> transform -> validate -> load -> SQL analysis."""

from __future__ import annotations

import json
import sqlite3
import sys
import time
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from extract import extract_all  # noqa: E402
from load import load_all  # noqa: E402
from transform import transform_all  # noqa: E402
from validate import validate_all  # noqa: E402


def run_analysis(db_path: Path, analysis_sql_path: Path, reports_dir: Path) -> dict[str, list[dict]]:
    """Run named queries from ``sql/analysis.sql`` and save ``reports/analysis_results.json``."""
    sql_text = analysis_sql_path.read_text(encoding="utf-8")
    queries: list[tuple[str, str]] = []
    name: str | None = None
    buf: list[str] = []

    for line in sql_text.splitlines():
        if line.strip().startswith("-- name:"):
            if name and any(l.strip() and not l.strip().startswith("--") for l in buf):
                queries.append((name, "\n".join(buf).strip()))
            name = line.split(":", 1)[1].strip()
            buf = []
        else:
            buf.append(line)
    if name and any(l.strip() and not l.strip().startswith("--") for l in buf):
        queries.append((name, "\n".join(buf).strip()))

    results: dict[str, list[dict]] = {}
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        for q_name, stmt in queries:
            rows = [dict(r) for r in conn.execute(stmt).fetchall()]
            results[q_name] = rows
            print(f"[analysis] {q_name:<28} ({len(rows)} rows)")

    (reports_dir / "analysis_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main() -> None:
    t0 = time.perf_counter()
    raw_dir = ROOT_DIR / "data" / "raw"
    processed_dir = ROOT_DIR / "data" / "processed"
    reports_dir = ROOT_DIR / "reports"
    schema_path = ROOT_DIR / "sql" / "schema.sql"
    analysis_path = ROOT_DIR / "sql" / "analysis.sql"

    raw = extract_all(raw_dir)
    tables, stats = transform_all(raw)
    report = validate_all(tables, stats, reports_dir)
    if report["overall_status"] != "PASS":
        raise RuntimeError("Validation failed! Check reports/validation_report.md")

    db_path = load_all(tables, processed_dir, schema_path)
    run_analysis(db_path, analysis_path, reports_dir)

    print(f"\nPipeline finished in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    main()
