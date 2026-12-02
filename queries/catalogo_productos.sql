SELECT
    oi.order_id,
    oi.order_item_id,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category_en,
    oi.seller_id,
    oi.price,
    oi.freight_value,
    YEAR(o.order_purchase_timestamp) AS purchase_year,
    c.customer_state
FROM order_items AS oi
JOIN orders AS o
    ON o.order_id = oi.order_id
JOIN customers AS c
    ON c.customer_id = o.customer_id
LEFT JOIN products AS p
    ON p.product_id = oi.product_id
LEFT JOIN categoria_traduccion AS t
    ON t.product_category_name = p.product_category_name
