"""Cross-check the dashboard KPIs (computed from output/*.csv) against raw SQL on the Olist tables (T34).

Run: docker compose run --rm -v ./dashboard:/app/dashboard etl python -m scripts.crosscheck_dashboard
Exit code 0 = every figure matches, 1 = at least one mismatch.
"""

import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from dashboard import kpis
from src.config import get_db_url

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
TOLERANCE = 1e-6

# Each query is written from the raw tables, not from the ETL code, so a grain bug in the ETL shows up here.
SQL = {
    "Total revenue": "SELECT SUM(payment_value) FROM order_payments",
    "Orders": "SELECT COUNT(*) FROM orders",
    # README section 6: "delivered" = status delivered with a delivery date; "late" = delivered after the estimated DATE
    # (the day itself is on time), so the dates are compared, not the timestamps.
    "Late deliveries": """
        SELECT AVG((DATE(order_delivered_customer_date) > DATE(order_estimated_delivery_date)) * 1.0e0)
        FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL""",
    "Average delivery time": """
        SELECT AVG(DATEDIFF(order_delivered_customer_date, order_purchase_timestamp) * 1.0e0)
        FROM orders WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL""",
    "Average review score": """
        SELECT AVG(order_score) FROM (SELECT AVG(review_score) AS order_score
                                      FROM order_reviews GROUP BY order_id) per_order""",
    "Unique customers": """
        SELECT COUNT(DISTINCT c.customer_unique_id)
        FROM orders o JOIN customers c ON c.customer_id = o.customer_id""",
}


def dashboard_figures(pedidos: pd.DataFrame) -> dict[str, float]:
    return {
        "Total revenue": kpis.total_revenue(pedidos),
        "Orders": kpis.order_count(pedidos),
        "Late deliveries": kpis.late_share(pedidos),
        "Average delivery time": kpis.average_delivery_days(pedidos),
        "Average review score": kpis.average_review_score(pedidos),
        "Unique customers": kpis.unique_customers(pedidos),
    }


def main() -> int:
    load_dotenv()  # read .env here, src.config no longer does it at import
    pedidos = pd.read_csv(OUTPUT_DIR / "pedidos.csv")
    engine = create_engine(get_db_url())
    try:
        with engine.connect() as connection:
            expected = {name: float(connection.execute(text(query)).scalar()) for name, query in SQL.items()}
    finally:
        engine.dispose()
    actual = dashboard_figures(pedidos)

    mismatches = 0
    for name, sql_value in expected.items():
        matches = abs(actual[name] - sql_value) <= TOLERANCE * max(1.0, abs(sql_value))
        mismatches += not matches
        print(f"{'OK  ' if matches else 'DIFF'} {name:<24} dashboard={actual[name]:,.4f}  mysql={sql_value:,.4f}")
    print(f"{len(expected) - mismatches}/{len(expected)} figures match")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
