SELECT
    o.order_id,
    c.customer_unique_id,
    c.customer_state,
    DATE(o.order_purchase_timestamp)  AS purchase_date,
    YEAR(o.order_purchase_timestamp)  AS purchase_year,
    MONTH(o.order_purchase_timestamp) AS purchase_month,
    o.order_status,
    COALESCE(p.payment_total, 0)      AS payment_total,
    DATEDIFF(o.order_delivered_customer_date, o.order_purchase_timestamp) AS delivery_days,
    CASE
        WHEN o.order_delivered_customer_date IS NULL THEN NULL
        WHEN DATE(o.order_delivered_customer_date) > DATE(o.order_estimated_delivery_date) THEN 1
        ELSE 0
    END                               AS is_late,
    r.review_score
FROM orders AS o
JOIN customers AS c
    ON c.customer_id = o.customer_id
LEFT JOIN (
    SELECT order_id, SUM(payment_value) AS payment_total
    FROM order_payments
    GROUP BY order_id
) AS p
    ON p.order_id = o.order_id
LEFT JOIN (
    SELECT order_id, AVG(review_score) AS review_score
    FROM order_reviews
    GROUP BY order_id
) AS r
    ON r.order_id = o.order_id
