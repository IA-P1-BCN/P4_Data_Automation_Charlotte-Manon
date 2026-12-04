-- One row per seller (grain: seller_id). Contract: README section 5.2.
-- revenue = SUM(order_items.price): item price only, no freight, no vouchers.
--   It differs from pedidos.payment_total on purpose.
-- avg_review_score = mean over distinct (seller, order) pairs of one score per
--   order (README 5.5). Items and reviews are aggregated BEFORE joining so an
--   order with several items from one seller is never counted twice.
WITH items_agg AS (
    SELECT
        seller_id,
        COUNT(DISTINCT order_id) AS n_orders,
        COUNT(*)                 AS n_items,
        SUM(price)               AS revenue
    FROM order_items
    GROUP BY seller_id
),
order_score AS (
    SELECT order_id, AVG(review_score) AS score
    FROM order_reviews
    GROUP BY order_id
),
seller_score AS (
    SELECT p.seller_id, AVG(os.score) AS avg_review_score
    FROM (SELECT DISTINCT seller_id, order_id FROM order_items) p
    LEFT JOIN order_score os ON os.order_id = p.order_id
    GROUP BY p.seller_id
)
SELECT
    s.seller_id,
    s.seller_state,
    i.n_orders,
    i.n_items,
    i.revenue,
    ss.avg_review_score
FROM sellers s
JOIN items_agg i     ON i.seller_id = s.seller_id
JOIN seller_score ss ON ss.seller_id = s.seller_id;
