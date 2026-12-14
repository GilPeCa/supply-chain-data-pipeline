"""Extract stage: reads raw Olist CSV files into pandas DataFrames."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

RAW_FILES: dict[str, str] = {
    "customers": "olist_customers_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

ZIP_DTYPES = {
    "customer_zip_code_prefix": "string",
    "seller_zip_code_prefix": "string",
    "geolocation_zip_code_prefix": "string",
}


def extract_all(raw_dir: Path) -> dict[str, pd.DataFrame]:
    """Load all raw Olist CSVs from ``raw_dir`` into a dictionary of DataFrames."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw directory not found: {raw_dir}")

    data: dict[str, pd.DataFrame] = {}
    for name, filename in RAW_FILES.items():
        path = raw_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Missing required Olist file: {path}")

        df = pd.read_csv(path, dtype=ZIP_DTYPES)
        data[name] = df
        print(f"[extract] {name:<22} {len(df):>9,} rows x {df.shape[1]} cols")

    return data
