
import io
from pathlib import Path

import polars as pl


def load_and_clean_csv(file_path: str | Path) -> pl.DataFrame:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    # Lazy scan - doesn't load until collect
    lf = pl.scan_csv(
        path,
        infer_schema_length=10000,
        ignore_errors=False,
    )
    df = lf.collect()

    if df.is_empty():
        return df

    # Normalize column names (snake_case) - required before filtering
    df = df.rename({c: c.lower().replace(" ", "_") for c in df.columns})

    # Clean: drop nulls, remove duplicates, filter invalid, normalize dates
    df = (
        df.drop_nulls(subset=["product_id", "order_id", "order_date", "price", "quantity"])
        .unique(subset=["order_id", "product_id"], keep="first")
        .filter(pl.col("price") > 0)
        .filter(pl.col("quantity") > 0)
        .with_columns(
            pl.col("order_date").str.to_date(strict=False).alias("order_date"),
        )
        .drop_nulls("order_date")
    )

    if "revenue" not in df.columns:
        df = df.with_columns((pl.col("price") * pl.col("quantity")).alias("revenue"))
    if "profit" not in df.columns and "cost_price" in df.columns:
        df = df.with_columns(
            (pl.col("revenue") - pl.col("cost_price") * pl.col("quantity")).alias("profit")
        )
    elif "profit" not in df.columns:
        df = df.with_columns(pl.lit(0.0).alias("profit"))

    # Fill missing optional columns
    if "region" not in df.columns:
        df = df.with_columns(pl.lit("").alias("region"))
    if "payment_type" not in df.columns:
        df = df.with_columns(pl.lit("").alias("payment_type"))
    if "category" not in df.columns:
        df = df.with_columns(pl.lit("").alias("category"))

    return df


def dataframe_to_copy_buffer(
    df: pl.DataFrame, valid_product_ids: set[str] | None = None
) -> io.BytesIO:
    required = [
        "order_id", "product_id", "category", "price", "quantity",
        "revenue", "profit", "order_date", "region", "payment_type"
    ]

    for col in required:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")

    if valid_product_ids is not None:
        df = df.filter(pl.col("product_id").is_in(valid_product_ids))

    df = df.select(required)

    buffer = io.BytesIO()
    df.write_csv(buffer, include_header=False, separator="\t")
    buffer.seek(0)
    return buffer


def get_copy_sql(table: str, columns: list[str]) -> str:
    cols = ", ".join(f'"{c}"' for c in columns)
    return f"COPY {table} ({cols}) FROM STDIN WITH (FORMAT csv, DELIMITER E'\\t', NULL '\\N')"
