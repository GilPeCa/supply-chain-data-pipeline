# Supply Chain Data Validation Report

- **Generated (UTC):** 2026-12-14 09:45:48 UTC
- **Overall Status:** `PASS` (15/15 checks passed)

## Row Counts (Raw vs Clean)

| Table | Raw Rows | Clean Rows | Removed / Collapsed |
| --- | ---: | ---: | ---: |
| `customers` | 99,441 | 99,441 | 0 |
| `sellers` | 3,095 | 3,095 | 0 |
| `geolocation` | 1,000,163 | 19,015 | 981,148 |
| `products` | 32,951 | 32,951 | 0 |
| `orders` | 99,441 | 99,441 | 0 |
| `order_items` | 112,650 | 112,650 | 0 |
| `order_payments` | 103,886 | 103,886 | 0 |
| `order_reviews` | 99,224 | 99,224 | 0 |
| `fact_order_items` | 112,650 | 112,650 | 0 |

## Quality Checks

| Check | Table | Status | Failed Records | Expected |
| --- | --- | --- | ---: | --- |
| `customers_pk_unique` | `customers` | **PASS** | 0 | 0 duplicate customer_id |
| `sellers_pk_unique` | `sellers` | **PASS** | 0 | 0 duplicate seller_id |
| `products_pk_unique` | `products` | **PASS** | 0 | 0 duplicate product_id |
| `orders_pk_unique` | `orders` | **PASS** | 0 | 0 duplicate order_id |
| `order_items_pk_unique` | `order_items` | **PASS** | 0 | 0 duplicate (order_id, order_item_id) |
| `products_positive_weight` | `products` | **PASS** | 0 | product_weight_g > 0 |
| `order_items_positive_price` | `order_items` | **PASS** | 0 | price > 0 |
| `order_items_non_negative_freight` | `order_items` | **PASS** | 0 | freight_value >= 0 |
| `orders_non_negative_lead_time` | `orders` | **PASS** | 0 | delivery_lead_time_days >= 0 |
| `payments_non_negative` | `order_payments` | **PASS** | 0 | payment_value >= 0 |
| `reviews_score_1_to_5` | `order_reviews` | **PASS** | 0 | review_score in 1..5 |
| `orders_fk_customers` | `orders` | **PASS** | 0 | 100% valid customer_id FK |
| `items_fk_orders` | `order_items` | **PASS** | 0 | 100% valid order_id FK |
| `items_fk_products` | `order_items` | **PASS** | 0 | 100% valid product_id FK |
| `items_fk_sellers` | `order_items` | **PASS** | 0 | 100% valid seller_id FK |
