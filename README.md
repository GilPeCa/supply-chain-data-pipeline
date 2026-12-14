# supply-chain-data-pipeline

Automated ETL pipeline in **Python (`pandas`)** and **SQL (`sqlite3`)** that cleans, validates, and integrates **100k+ supply chain records** from the Brazilian E-Commerce (Olist) dataset into an analytics-ready SQLite warehouse.

## Architecture

```text
data/raw/*.csv  ──►  src/extract.py    (load 9 Olist CSVs into pandas)
                ──►  src/transform.py  (dedupe, impute, compute delivery KPIs, build fact table)
                ──►  src/validate.py   (15 PK, null, domain & FK checks -> reports/)
                ──►  src/load.py       (export fact CSV + load SQLite via sql/schema.sql)
                ──►  sql/analysis.sql  (supply-chain KPIs -> reports/analysis_results.json)
```

## Project Structure

```text
supply-chain-data-pipeline/
├── data/
│   ├── raw/          # Original Olist CSVs (ignored in .gitignore)
│   └── processed/    # Cleaned fact_order_items.csv + supply_chain.db
├── src/
│   ├── extract.py    # Reads raw CSVs with zip-prefix string preservation
│   ├── transform.py  # Cleans tables, collapses geolocation, computes lead times
│   ├── validate.py   # Runs 15 data quality checks and generates reports
│   ├── load.py       # Creates schema and loads SQLite idempotently
│   └── pipeline.py   # Orchestrates ETL + SQL analysis end-to-end
├── sql/
│   ├── schema.sql    # Normalized tables + fact_order_items + indexes
│   └── analysis.sql  # Business KPI queries
├── reports/          # validation_report.md, validation_report.json, analysis_results.json
├── notebooks/        # explore.py (initial raw CSV profiling)
└── requirements.txt
```

## Key Results (Full Olist Dataset)

- **Pipeline execution:** 10.49s end-to-end across 9 raw tables (including 1,000,163 geolocation rows and 112,650 order items).
- **Data quality gate:** **PASS (15/15 checks passed)** — see [validation_report.md](reports/validation_report.md).
- **Overall KPIs (`kpi_overview`):**
  - **98,666** orders / **112,650** order items
  - **R$ 13,591,643.70** GMV and **R$ 2,251,909.54** total freight (**14.21%** of total item+freight value)
  - **12.47 days** average delivery lead time | **7.91%** late delivery rate | **4.03** average review score
- **SLA impact on customer satisfaction (`late_delivery_vs_reviews`):**
  - **On Time** (88,649 orders): **4.21** avg review score (10.85 days avg lead time)
  - **Late** (7,827 orders): **2.55** avg review score (31.35 days avg lead time) — a **1.66-point drop** in rating
- **Interstate vs. Intrastate logistics (`interstate_vs_intrastate`):**
  - **Intrastate** (40,756 shipments): **7.93 days** avg lead time, **5.98%** late rate, **R$ 13.46** avg freight
  - **Interstate** (71,894 shipments): **15.05 days** avg lead time, **9.00%** late rate, **R$ 23.69** avg freight
- **Regional bottleneck (`state_delivery_performance`):**
  - **SP** (41,375 orders) averages **8.72 days** with a **5.77%** late rate, while **RJ** (12,762 orders) has a **12.97%** late rate and **3.81** avg review score.

## Design Decisions

1. **Collapsing `geolocation` before joining:** The raw geolocation file has **1,000,163** coordinate pings for the same 5-digit zip prefixes. Aggregating to 1 centroid row per `zip_code_prefix` (**19,015** rows) prevents many-to-many join explosions.
2. **Pre-aggregating 1-to-many tables (`order_payments`, `order_reviews`):** An order can have multiple payment rows or reviews. Aggregating payments (`SUM`) and reviews (`MEAN`) at `order_id` grain before merging into `fact_order_items` prevents double-counting GMV.
3. **Category-median imputation for missing product dimensions:** Invalid (`<= 0`) or missing product weights/dimensions are imputed using the product category median (with global median fallback) instead of dropping valid sales records.
4. **Fixing raw schema quirks & inverted timestamps:** Renamed Olist's `product_name_lenght` / `product_description_lenght` typos to `length`, translated Portuguese categories to English via `product_category_name_translation.csv`, and nullified impossible `delivered < purchase` timestamps.
5. **Idempotent SQLite loading:** `load.py` clears child tables before parent tables inside a transaction before inserting, so re-running `pipeline.py` always produces a clean, duplicate-free warehouse.

## How to Run

```bash
# 1. Activate virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Place the 9 Olist Kaggle CSVs inside data/raw/
# 3. Run the full ETL + validation + SQL analysis pipeline
python src/pipeline.py
```
