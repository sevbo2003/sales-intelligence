
from pathlib import Path

from celery import shared_task
from django.core.cache import cache
from django.db import connection

from .etl import dataframe_to_copy_buffer, get_copy_sql, load_and_clean_csv
from apps.core.models import Product

import polars as pl


@shared_task
def refresh_materialized_views() -> dict:
    views = ["mv_metrics", "mv_top_products", "mv_region_performance"]
    results = {}
    for view in views:
        try:
            with connection.cursor() as cursor:
                cursor.execute(f"REFRESH MATERIALIZED VIEW CONCURRENTLY {view}")
            results[view] = "ok"
        except Exception as e:
            results[view] = str(e)

    cache.delete_many(["api:metrics", "api:top_products", "api:region_performance"])
    return results


@shared_task
def import_sales_async(file_path: str) -> dict:
    path = Path(file_path)
    if not path.exists():
        return {"error": f"File not found: {path}"}

    df = load_and_clean_csv(path)
    if df.is_empty():
        return {"rows": 0, "products_created": 0}

    product_df = df.select(
        [c for c in ["product_id", "product_name", "category", "cost_price"] if c in df.columns]
    ).unique(subset=["product_id"], keep="first")

    if "cost_price" not in product_df.columns:
        product_df = product_df.with_columns(pl.lit(0.0).alias("cost_price"))
    if "product_name" not in product_df.columns:
        product_df = product_df.with_columns(pl.col("product_id").alias("product_name"))

    existing_ids = set(Product.objects.values_list("product_id", flat=True))
    products_to_create = []
    for row in product_df.iter_rows(named=True):
        pid = row["product_id"]
        if pid not in existing_ids:
            products_to_create.append(
                Product(
                    product_id=pid,
                    product_name=row.get("product_name", pid),
                    category=row.get("category", ""),
                    cost_price=row.get("cost_price", 0),
                )
            )
            existing_ids.add(pid)

    if products_to_create:
        Product.objects.bulk_create(products_to_create)

    valid_product_ids = set(Product.objects.values_list("product_id", flat=True))
    copy_columns = [
        "order_id", "product_id", "category", "price", "quantity",
        "revenue", "profit", "order_date", "region", "payment_type"
    ]
    copy_sql = get_copy_sql("core_sale", copy_columns)
    buffer = dataframe_to_copy_buffer(df, valid_product_ids)

    with connection.cursor() as cursor:
        with cursor.copy(copy_sql) as copy:
            copy.write(buffer.read())

    sale_count = len(df.filter(pl.col("product_id").is_in(valid_product_ids)))
    return {"rows": sale_count, "products_created": len(products_to_create)}
