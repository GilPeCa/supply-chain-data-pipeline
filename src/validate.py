"""Validate stage: runs data quality checks and writes Markdown & JSON reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def _check(name: str, table: str, failed_count: int, expected: str) -> dict:
    return {
        "check": name,
        "table": table,
        "status": "PASS" if failed_count == 0 else "FAIL",
        "failed_records": int(failed_count),
        "expected": expected,
    }


def validate_all(
    tables: dict[str, pd.DataFrame],
    stats: dict[str, dict[str, int]],
    reports_dir: Path,
) -> dict:
    """Run PK, null, domain, and foreign-key checks and save validation reports."""
    customers = tables["customers"]
    sellers = tables["sellers"]
    products = tables["products"]
    orders = tables["orders"]
    items = tables["order_items"]
    payments = tables["order_payments"]
    reviews = tables["order_reviews"]

    checks = [
        _check("customers_pk_unique", "customers", customers["customer_id"].duplicated().sum(), "0 duplicate customer_id"),
        _check("sellers_pk_unique", "sellers", sellers["seller_id"].duplicated().sum(), "0 duplicate seller_id"),
        _check("products_pk_unique", "products", products["product_id"].duplicated().sum(), "0 duplicate product_id"),
        _check("orders_pk_unique", "orders", orders["order_id"].duplicated().sum(), "0 duplicate order_id"),
        _check("order_items_pk_unique", "order_items", items.duplicated(subset=["order_id", "order_item_id"]).sum(), "0 duplicate (order_id, order_item_id)"),
        _check("products_positive_weight", "products", (products["product_weight_g"] <= 0).sum() + products["product_weight_g"].isna().sum(), "product_weight_g > 0"),
        _check("order_items_positive_price", "order_items", (items["price"] <= 0).sum(), "price > 0"),
        _check("order_items_non_negative_freight", "order_items", (items["freight_value"] < 0).sum(), "freight_value >= 0"),
        _check("orders_non_negative_lead_time", "orders", (orders["delivery_lead_time_days"].dropna() < 0).sum(), "delivery_lead_time_days >= 0"),
        _check("payments_non_negative", "order_payments", (payments["payment_value"] < 0).sum(), "payment_value >= 0"),
        _check("reviews_score_1_to_5", "order_reviews", (~reviews["review_score"].between(1, 5)).sum(), "review_score in 1..5"),
        _check("orders_fk_customers", "orders", (~orders["customer_id"].isin(customers["customer_id"])).sum(), "100% valid customer_id FK"),
        _check("items_fk_orders", "order_items", (~items["order_id"].isin(orders["order_id"])).sum(), "100% valid order_id FK"),
        _check("items_fk_products", "order_items", (~items["product_id"].isin(products["product_id"])).sum(), "100% valid product_id FK"),
        _check("items_fk_sellers", "order_items", (~items["seller_id"].isin(sellers["seller_id"])).sum(), "100% valid seller_id FK"),
    ]

    failed_checks = sum(1 for c in checks if c["status"] == "FAIL")
    report = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "overall_status": "PASS" if failed_checks == 0 else "FAIL",
        "passed": len(checks) - failed_checks,
        "failed": failed_checks,
        "table_stats": stats,
        "checks": checks,
    }

    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        "# Supply Chain Data Validation Report",
        "",
        f"- **Generated (UTC):** {report['generated_at_utc']}",
        f"- **Overall Status:** `{report['overall_status']}` ({report['passed']}/{len(checks)} checks passed)",
        "",
        "## Row Counts (Raw vs Clean)",
        "",
        "| Table | Raw Rows | Clean Rows | Removed / Collapsed |",
        "| --- | ---: | ---: | ---: |",
    ]
    for tbl, counts in stats.items():
        diff = counts["raw"] - counts["clean"]
        lines.append(f"| `{tbl}` | {counts['raw']:,} | {counts['clean']:,} | {diff:,} |")

    lines.extend([
        "",
        "## Quality Checks",
        "",
        "| Check | Table | Status | Failed Records | Expected |",
        "| --- | --- | --- | ---: | --- |",
    ])
    for c in checks:
        lines.append(f"| `{c['check']}` | `{c['table']}` | **{c['status']}** | {c['failed_records']:,} | {c['expected']} |")

    (reports_dir / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[validate] {report['overall_status']} ({report['passed']}/{len(checks)} checks passed)")
    return report
