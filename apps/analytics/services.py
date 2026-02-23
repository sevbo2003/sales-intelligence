from datetime import date
from decimal import Decimal
from typing import Any

from django.db import connection
from django.utils import timezone


def get_metrics(
    start_date: date | None = None,
    end_date: date | None = None,
    region: str | None = None,
    use_materialized: bool = True,
) -> dict[str, Any]:
    if use_materialized and not (start_date or end_date or region):
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT total_orders, total_revenue, total_profit, avg_order_value,
                           first_order_date, last_order_date
                    FROM mv_metrics
                    LIMIT 1
                    """
                )
                row = cursor.fetchone()
                if row:
                    return {
                        "total_orders": row[0],
                        "total_revenue": float(row[1]),
                        "total_profit": float(row[2]),
                        "avg_order_value": float(row[3]),
                        "first_order_date": row[4].isoformat() if row[4] else None,
                        "last_order_date": row[5].isoformat() if row[5] else None,
                    }
        except Exception:
            pass

    params = []
    where_clauses = []
    if start_date:
        where_clauses.append("order_date >= %s")
        params.append(start_date)
    if end_date:
        where_clauses.append("order_date <= %s")
        params.append(end_date)
    if region:
        where_clauses.append("region = %s")
        params.append(region)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT
                COUNT(DISTINCT order_id) AS total_orders,
                COALESCE(SUM(revenue), 0) AS total_revenue,
                COALESCE(SUM(profit), 0) AS total_profit,
                COALESCE(AVG(revenue), 0) AS avg_order_value,
                MIN(order_date) AS first_order_date,
                MAX(order_date) AS last_order_date
            FROM core_sale
            WHERE {where_sql}
            """,
            params,
        )
        row = cursor.fetchone()
        return {
            "total_orders": row[0],
            "total_revenue": float(row[1]),
            "total_profit": float(row[2]),
            "avg_order_value": float(row[3]),
            "first_order_date": row[4].isoformat() if row[4] else None,
            "last_order_date": row[5].isoformat() if row[5] else None,
        }


def get_top_products(
    limit: int = 10,
    start_date: date | None = None,
    end_date: date | None = None,
    region: str | None = None,
    use_materialized: bool = True,
) -> list[dict[str, Any]]:
    if use_materialized and not (start_date or end_date or region) and limit <= 100:
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT product_id, category, total_revenue, total_profit, total_quantity
                    FROM mv_top_products
                    ORDER BY rank
                    LIMIT %s
                    """,
                    [limit],
                )
                return [
                    {
                        "rank": i + 1,
                        "product_id": row[0],
                        "category": row[1],
                        "total_revenue": float(row[2]),
                        "total_profit": float(row[3]),
                        "total_quantity": row[4],
                    }
                    for i, row in enumerate(cursor.fetchall())
                ]
        except Exception:
            pass

    params = []
    where_clauses = []
    if start_date:
        where_clauses.append("order_date >= %s")
        params.append(start_date)
    if end_date:
        where_clauses.append("order_date <= %s")
        params.append(end_date)
    if region:
        where_clauses.append("region = %s")
        params.append(region)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
    params.append(limit)

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT
                product_id,
                category,
                SUM(revenue) AS total_revenue,
                SUM(profit) AS total_profit,
                SUM(quantity) AS total_quantity
            FROM core_sale
            WHERE {where_sql}
            GROUP BY product_id, category
            ORDER BY total_revenue DESC
            LIMIT %s
            """,
            params,
        )
        return [
            {
                "rank": i + 1,
                "product_id": row[0],
                "category": row[1],
                "total_revenue": float(row[2]),
                "total_profit": float(row[3]),
                "total_quantity": row[4],
            }
            for i, row in enumerate(cursor.fetchall())
        ]


def get_monthly_trend(
    start_date: date | None = None,
    end_date: date | None = None,
    region: str | None = None,
    months: int = 12,
) -> list[dict[str, Any]]:
    params = []
    where_clauses = []
    if start_date:
        where_clauses.append("order_date >= %s")
        params.append(start_date)
    if end_date:
        where_clauses.append("order_date <= %s")
        params.append(end_date)
    if region:
        where_clauses.append("region = %s")
        params.append(region)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"
    params.append(months)

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT
                DATE_TRUNC('month', order_date)::date AS month,
                SUM(revenue) AS revenue,
                COUNT(DISTINCT order_id) AS orders
            FROM core_sale
            WHERE {where_sql}
            GROUP BY DATE_TRUNC('month', order_date)
            ORDER BY month DESC
            LIMIT %s
            """,
            params,
        )
        return [
            {
                "month": row[0].isoformat() if row[0] else None,
                "revenue": float(row[1]),
                "orders": row[2],
            }
            for row in cursor.fetchall()
        ]


def get_region_performance(
    start_date: date | None = None,
    end_date: date | None = None,
    use_materialized: bool = True,
) -> list[dict[str, Any]]:
    if use_materialized and not (start_date or end_date):
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT region, total_orders, total_revenue, total_profit, avg_order_value
                    FROM mv_region_performance
                    ORDER BY total_revenue DESC
                    """
                )
                return [
                    {
                        "region": row[0],
                        "total_orders": row[1],
                        "total_revenue": float(row[2]),
                        "total_profit": float(row[3]),
                        "avg_order_value": float(row[4]),
                    }
                    for row in cursor.fetchall()
                ]
        except Exception:
            pass

    params = []
    where_clauses = []
    if start_date:
        where_clauses.append("order_date >= %s")
        params.append(start_date)
    if end_date:
        where_clauses.append("order_date <= %s")
        params.append(end_date)

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            SELECT
                region,
                COUNT(DISTINCT order_id) AS total_orders,
                SUM(revenue) AS total_revenue,
                SUM(profit) AS total_profit,
                AVG(revenue) AS avg_order_value
            FROM core_sale
            WHERE {where_sql}
            GROUP BY region
            ORDER BY total_revenue DESC
            """,
            params,
        )
        return [
            {
                "region": row[0],
                "total_orders": row[1],
                "total_revenue": float(row[2]),
                "total_profit": float(row[3]),
                "avg_order_value": float(row[4]),
            }
            for row in cursor.fetchall()
        ]


def get_forecast(
    months_ahead: int = 3,
    region: str | None = None,
) -> list[dict[str, Any]]:
    params: list[Any] = []
    where_clause = ""
    if region:
        where_clause = " WHERE region = %s"
        params.append(region)
    params.append(months_ahead)

    with connection.cursor() as cursor:
        cursor.execute(
            f"""
            WITH monthly AS (
                SELECT
                    EXTRACT(EPOCH FROM DATE_TRUNC('month', order_date)) / 86400 / 30 AS x,
                    SUM(revenue) AS revenue
                FROM core_sale
                {where_clause}
                GROUP BY DATE_TRUNC('month', order_date)
            ),
            stats AS (
                SELECT
                    regr_slope(revenue, x) AS slope,
                    regr_intercept(revenue, x) AS intercept,
                    MAX(x) AS max_x
                FROM monthly
            )
            SELECT
                (max_x + n) * 86400 * 30 AS epoch,
                GREATEST(0, COALESCE(intercept, 0) + COALESCE(slope, 0) * (max_x + n)) AS forecast_revenue
            FROM stats, generate_series(1, %s) AS n
            """,
            params,
        )
        from datetime import datetime

        return [
            {
                "month": datetime.utcfromtimestamp(float(row[0])).strftime("%Y-%m") if row[0] else None,
                "forecast_revenue": float(row[1]) if row[1] else 0,
            }
            for row in cursor.fetchall()
        ]
