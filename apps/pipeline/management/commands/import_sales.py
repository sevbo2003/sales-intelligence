from pathlib import Path

import polars as pl
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection

from apps.core.models import Product
from apps.pipeline.etl import (
    dataframe_to_copy_buffer,
    get_copy_sql,
    load_and_clean_csv,
)


class Command(BaseCommand):
    help = "Import sales from CSV using Polars ETL and PostgreSQL COPY"

    def add_arguments(self, parser):
        default_raw = settings.RAW_DATA_PATH / "sales.csv"
        parser.add_argument(
            "--file",
            type=str,
            default=str(default_raw),
            help="Path to raw CSV file",
        )
        parser.add_argument(
            "--cleaned",
            nargs="?",
            const="sales_cleaned.csv",
            default=None,
            metavar="FILENAME",
            help="Write cleaned CSV to data/processed/ (default: sales_cleaned.csv)",
        )

    def handle(self, *args, **options):
        file_path = Path(options["file"])
        if not file_path.is_absolute():
            if str(file_path).startswith("data/raw/"):
                file_path = settings.RAW_DATA_PATH / file_path.name
            elif str(file_path).startswith("data/processed/"):
                file_path = settings.PROCESSED_DATA_PATH / file_path.name
            elif file_path.name == file_path or "data" not in str(file_path):
                file_path = settings.RAW_DATA_PATH / file_path.name
        cleaned_opt = options.get("cleaned")

        if not file_path.exists():
            self.stderr.write(self.style.ERROR(f"File not found: {file_path}"))
            return

        self.stdout.write("Loading and cleaning CSV with Polars...")
        df = load_and_clean_csv(file_path)

        if df.is_empty():
            self.stderr.write(self.style.WARNING("No valid rows after cleaning"))
            return

        self.stdout.write(f"Cleaned {len(df)} rows")

        if cleaned_opt:
            settings.PROCESSED_DATA_PATH.mkdir(parents=True, exist_ok=True)
            cleaned_path = settings.PROCESSED_DATA_PATH / cleaned_opt
            df.write_csv(cleaned_path)
            self.stdout.write(f"Wrote cleaned data to {cleaned_path}")

        # Upsert products
        product_cols = ["product_id", "product_name", "category", "cost_price"]
        product_df = df.select(
            [c for c in product_cols if c in df.columns]
        ).unique(subset=["product_id"], keep="first")

        if "cost_price" not in product_df.columns:
            product_df = product_df.with_columns(pl.lit(0.0).alias("cost_price"))
        if "product_name" not in product_df.columns:
            product_df = product_df.with_columns(pl.col("product_id").alias("product_name"))

        products_to_create = []
        existing_ids = set(Product.objects.values_list("product_id", flat=True))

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
            self.stdout.write(f"Created {len(products_to_create)} products")

        valid_product_ids = set(Product.objects.values_list("product_id", flat=True))

        copy_columns = [
            "order_id", "product_id", "category", "price", "quantity",
            "revenue", "profit", "order_date", "region", "payment_type"
        ]
        copy_sql = get_copy_sql("core_sale", copy_columns)

        buffer = dataframe_to_copy_buffer(df, valid_product_ids)
        sale_df = df.filter(pl.col("product_id").is_in(valid_product_ids))
        row_count = len(sale_df)

        with connection.cursor() as cursor:
            with cursor.copy(copy_sql) as copy:
                copy.write(buffer.read())

        self.stdout.write(self.style.SUCCESS(f"Imported {row_count} sales via COPY"))
