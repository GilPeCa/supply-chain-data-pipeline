"""Transform stage: cleans, deduplicates, imputes, and integrates Olist tables."""

from __future__ import annotations

import pandas as pd


def _clean_zip(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.zfill(5)


def _clean_text(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.lower()


def transform_all(raw: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], dict[str, dict[str, int]]]:
    """Clean all Olist tables and build the integrated ``fact_order_items`` table."""
    stats: dict[str, dict[str, int]] = {}

    # 1. Customers & Sellers
    customers = raw["customers"].drop_duplicates(subset=["customer_id"]).copy()
    customers["customer_zip_code_prefix"] = _clean_zip(customers["customer_zip_code_prefix"])
    customers["customer_city"] = _clean_text(customers["customer_city"])
    customers["customer_state"] = customers["customer_state"].astype("string").str.strip().str.upper()
    stats["customers"] = {"raw": len(raw["customers"]), "clean": len(customers)}

    sellers = raw["sellers"].drop_duplicates(subset=["seller_id"]).copy()
    sellers["seller_zip_code_prefix"] = _clean_zip(sellers["seller_zip_code_prefix"])
    sellers["seller_city"] = _clean_text(sellers["seller_city"])
    sellers["seller_state"] = sellers["seller_state"].astype("string").str.strip().str.upper()
    stats["sellers"] = {"raw": len(raw["sellers"]), "clean": len(sellers)}

    # 2. Geolocation: collapse ~1M raw pings to 1 centroid row per 5-digit zip prefix
    geo = raw["geolocation"].copy()
    geo["zip_code_prefix"] = _clean_zip(geo["geolocation_zip_code_prefix"])
    geo["city"] = _clean_text(geo["geolocation_city"])
    geo["state"] = geo["geolocation_state"].astype("string").str.strip().str.upper()
    geolocation = (
        geo.dropna(subset=["zip_code_prefix", "geolocation_lat", "geolocation_lng"])
        .groupby("zip_code_prefix", as_index=False)
        .agg(
            lat=("geolocation_lat", "mean"),
            lng=("geolocation_lng", "mean"),
            city=("city", "first"),
            state=("state", "first"),
        )
    )
    stats["geolocation"] = {"raw": len(raw["geolocation"]), "clean": len(geolocation)}

    # 3. Products: fix Olist's 'lenght' typo, translate categories, impute missing dimensions
    products = raw["products"].drop_duplicates(subset=["product_id"]).copy()
    products = products.rename(
        columns={
            "product_name_lenght": "product_name_length",
            "product_description_lenght": "product_description_length",
        }
    )
    translations = raw["category_translation"].drop_duplicates(subset=["product_category_name"])
    products = products.merge(translations, on="product_category_name", how="left")
    products["product_category_name"] = products["product_category_name"].fillna("unknown")
    products["product_category_name_english"] = (
        products["product_category_name_english"]
        .fillna(products["product_category_name"])
        .fillna("unknown")
    )

    dim_cols = ["product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm"]
    for col in dim_cols:
        products.loc[products[col] <= 0, col] = pd.NA
        cat_medians = products.groupby("product_category_name_english")[col].transform("median")
        products[col] = products[col].fillna(cat_medians).fillna(products[col].median())
    stats["products"] = {"raw": len(raw["products"]), "clean": len(products)}

    # 4. Orders: parse timestamps, guard against inverted dates, compute delivery KPIs
    orders = raw["orders"].drop_duplicates(subset=["order_id"]).copy()
    orders = orders[orders["customer_id"].isin(customers["customer_id"])].copy()
    orders["order_status"] = _clean_text(orders["order_status"])

    ts_cols = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in ts_cols:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    orders = orders.dropna(subset=["order_purchase_timestamp"]).copy()
    # Nullify impossible delivered timestamps that occur before purchase
    invalid_delivered = orders["order_delivered_customer_date"] < orders["order_purchase_timestamp"]
    orders.loc[invalid_delivered, "order_delivered_customer_date"] = pd.NaT

    orders["delivery_lead_time_days"] = (
        (orders["order_delivered_customer_date"] - orders["order_purchase_timestamp"])
        .dt.total_seconds()
        .div(86400)
        .round(2)
    )
    orders["estimated_vs_actual_days"] = (
        (orders["order_estimated_delivery_date"] - orders["order_delivered_customer_date"])
        .dt.total_seconds()
        .div(86400)
        .round(2)
    )
    orders["is_late_delivery"] = pd.Series(pd.NA, index=orders.index, dtype="Int64")
    delivered_mask = orders["order_delivered_customer_date"].notna() & orders["order_estimated_delivery_date"].notna()
    orders.loc[delivered_mask, "is_late_delivery"] = (
        orders.loc[delivered_mask, "order_delivered_customer_date"]
        > orders.loc[delivered_mask, "order_estimated_delivery_date"]
    ).astype("Int64")

    for col in ts_cols:
        orders[col] = orders[col].dt.strftime("%Y-%m-%d %H:%M:%S")
    stats["orders"] = {"raw": len(raw["orders"]), "clean": len(orders)}

    # 5. Order Items, Payments, Reviews (enforce valid values & foreign keys)
    order_items = raw["order_items"].drop_duplicates(subset=["order_id", "order_item_id"]).copy()
    order_items = order_items[
        (order_items["price"] > 0)
        & (order_items["freight_value"] >= 0)
        & order_items["order_id"].isin(orders["order_id"])
        & order_items["product_id"].isin(products["product_id"])
        & order_items["seller_id"].isin(sellers["seller_id"])
    ].copy()
    order_items["total_item_value"] = (order_items["price"] + order_items["freight_value"]).round(2)
    order_items["freight_ratio"] = (order_items["freight_value"] / order_items["price"]).round(4)
    stats["order_items"] = {"raw": len(raw["order_items"]), "clean": len(order_items)}

    order_payments = raw["order_payments"].drop_duplicates(subset=["order_id", "payment_sequential"]).copy()
    order_payments = order_payments[
        (order_payments["payment_value"] >= 0)
        & order_payments["order_id"].isin(orders["order_id"])
    ].copy()
    stats["order_payments"] = {"raw": len(raw["order_payments"]), "clean": len(order_payments)}

    order_reviews = raw["order_reviews"].drop_duplicates(subset=["review_id", "order_id"]).copy()
    order_reviews = order_reviews[
        order_reviews["review_score"].between(1, 5)
        & order_reviews["order_id"].isin(orders["order_id"])
    ].copy()
    stats["order_reviews"] = {"raw": len(raw["order_reviews"]), "clean": len(order_reviews)}

    # 6. Build integrated analytics table at order-item grain (pre-aggregate 1-to-many tables first)
    pay_agg = order_payments.groupby("order_id", as_index=False).agg(
        order_payment_total=("payment_value", "sum"),
        primary_payment_type=("payment_type", "first"),
    )
    rev_agg = order_reviews.groupby("order_id", as_index=False).agg(
        avg_review_score=("review_score", "mean"),
    )
    rev_agg["avg_review_score"] = rev_agg["avg_review_score"].round(2)

    fact = (
        order_items.merge(
            orders[
                [
                    "order_id",
                    "customer_id",
                    "order_status",
                    "order_purchase_timestamp",
                    "delivery_lead_time_days",
                    "estimated_vs_actual_days",
                    "is_late_delivery",
                ]
            ],
            on="order_id",
            how="inner",
        )
        .merge(customers[["customer_id", "customer_state", "customer_city"]], on="customer_id", how="left")
        .merge(sellers[["seller_id", "seller_state", "seller_city"]], on="seller_id", how="left")
        .merge(
            products[["product_id", "product_category_name_english", "product_weight_g"]],
            on="product_id",
            how="left",
        )
        .merge(pay_agg, on="order_id", how="left")
        .merge(rev_agg, on="order_id", how="left")
    )
    fact["order_purchase_month"] = fact["order_purchase_timestamp"].str.slice(0, 7)
    fact["is_interstate"] = (fact["customer_state"] != fact["seller_state"]).astype(int)
    fact["order_payment_total"] = fact["order_payment_total"].fillna(0.0).round(2)
    fact["primary_payment_type"] = fact["primary_payment_type"].fillna("unknown")
    stats["fact_order_items"] = {"raw": len(raw["order_items"]), "clean": len(fact)}

    tables = {
        "customers": customers,
        "sellers": sellers,
        "products": products,
        "geolocation": geolocation,
        "orders": orders,
        "order_items": order_items,
        "order_payments": order_payments,
        "order_reviews": order_reviews,
        "fact_order_items": fact,
    }
    return tables, stats
