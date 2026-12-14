-- Analytical SQL queries for supply-chain KPIs (SQLite)

-- name: kpi_overview
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(*) AS total_items,
    ROUND(SUM(price), 2) AS total_gmv,
    ROUND(SUM(freight_value), 2) AS total_freight,
    ROUND(100.0 * SUM(freight_value) / NULLIF(SUM(total_item_value), 0), 2) AS freight_share_pct,
    ROUND(AVG(CASE WHEN order_status = 'delivered' THEN delivery_lead_time_days END), 2) AS avg_lead_time_days,
    ROUND(100.0 * AVG(CASE WHEN is_late_delivery IS NOT NULL THEN is_late_delivery END), 2) AS late_delivery_rate_pct,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score
FROM fact_order_items;

-- name: monthly_trends
SELECT
    order_purchase_month,
    COUNT(DISTINCT order_id) AS orders_count,
    ROUND(SUM(price), 2) AS gmv,
    ROUND(AVG(delivery_lead_time_days), 2) AS avg_lead_days,
    ROUND(100.0 * AVG(CASE WHEN is_late_delivery IS NOT NULL THEN is_late_delivery END), 2) AS late_rate_pct
FROM fact_order_items
GROUP BY order_purchase_month
ORDER BY order_purchase_month;

-- name: state_delivery_performance
SELECT
    customer_state,
    COUNT(DISTINCT order_id) AS orders_count,
    ROUND(SUM(price), 2) AS gmv,
    ROUND(AVG(freight_value), 2) AS avg_freight,
    ROUND(AVG(delivery_lead_time_days), 2) AS avg_lead_days,
    ROUND(100.0 * AVG(CASE WHEN is_late_delivery IS NOT NULL THEN is_late_delivery END), 2) AS late_rate_pct,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score
FROM fact_order_items
GROUP BY customer_state
ORDER BY orders_count DESC
LIMIT 15;

-- name: interstate_vs_intrastate
SELECT
    CASE WHEN is_interstate = 1 THEN 'Interstate' ELSE 'Intrastate' END AS route_type,
    COUNT(*) AS shipments,
    ROUND(AVG(freight_value), 2) AS avg_freight,
    ROUND(100.0 * AVG(freight_ratio), 2) AS avg_freight_to_price_pct,
    ROUND(AVG(delivery_lead_time_days), 2) AS avg_lead_days,
    ROUND(100.0 * AVG(CASE WHEN is_late_delivery IS NOT NULL THEN is_late_delivery END), 2) AS late_rate_pct
FROM fact_order_items
GROUP BY is_interstate;

-- name: top_categories
SELECT
    product_category_name_english AS category,
    COUNT(*) AS units_sold,
    ROUND(SUM(price), 2) AS gmv,
    ROUND(AVG(price), 2) AS avg_price,
    ROUND(100.0 * AVG(freight_ratio), 2) AS avg_freight_ratio_pct,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score
FROM fact_order_items
GROUP BY product_category_name_english
ORDER BY gmv DESC
LIMIT 10;

-- name: late_delivery_vs_reviews
SELECT
    CASE
        WHEN is_late_delivery = 1 THEN 'Late'
        WHEN is_late_delivery = 0 THEN 'On Time'
        ELSE 'Undelivered'
    END AS delivery_status,
    COUNT(DISTINCT order_id) AS orders_count,
    ROUND(AVG(avg_review_score), 2) AS avg_review_score,
    ROUND(AVG(delivery_lead_time_days), 2) AS avg_lead_days
FROM fact_order_items
GROUP BY delivery_status
ORDER BY orders_count DESC;
