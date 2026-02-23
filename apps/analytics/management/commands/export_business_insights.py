"""
Bazadagi so'rovlarni ishlatib, BUSINESS_INSIGHTS.md ni natijalar bilan yangilaydi.
Ishlatish: python manage.py export_business_insights
"""
import re
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import connection


QUERIES = [
    {
        "sql": """
SELECT
    category,
    SUM(profit)::float AS total_profit,
    SUM(revenue)::float AS total_revenue,
    COUNT(DISTINCT order_id) AS orders
FROM core_sale
GROUP BY category
ORDER BY total_profit DESC
LIMIT 10;
        """.strip(),
        "columns": ["category", "total_profit", "total_revenue", "orders"],
    },
    {
        "sql": """
SELECT
    region,
    SUM(profit)::float AS total_profit,
    SUM(revenue)::float AS total_revenue,
    SUM(quantity) AS quantity_sold
FROM core_sale
GROUP BY region
HAVING SUM(profit) < 0
ORDER BY total_profit ASC;
        """.strip(),
        "columns": ["region", "total_profit", "total_revenue", "quantity_sold"],
    },
    {
        "sql": """
SELECT
    EXTRACT(ISODOW FROM order_date)::int AS day_of_week,
    TRIM(TO_CHAR(order_date, 'Day')) AS day_name,
    SUM(revenue)::float AS revenue,
    COUNT(DISTINCT order_id) AS orders
FROM core_sale
GROUP BY EXTRACT(ISODOW FROM order_date), TO_CHAR(order_date, 'Day')
ORDER BY revenue DESC;
        """.strip(),
        "columns": ["day_of_week", "day_name", "revenue", "orders"],
    },
    {
        "sql": """
SELECT
    product_id,
    category,
    SUM(quantity)::int AS total_quantity,
    SUM(profit)::float AS total_profit,
    ROUND((SUM(profit) / NULLIF(SUM(quantity), 0))::numeric, 2)::float AS profit_per_unit
FROM core_sale
GROUP BY product_id, category
ORDER BY profit_per_unit DESC NULLS LAST, total_quantity ASC
LIMIT 15;
        """.strip(),
        "columns": ["product_id", "category", "total_quantity", "total_profit", "profit_per_unit"],
    },
]


def _row_to_str(val):
    if val is None:
        return "-"
    if isinstance(val, float):
        return f"{val:,.2f}"
    return str(val)


def _results_to_markdown(rows, columns):
    if not rows:
        return "*Ma'lumot yo'q*"
    header = "| " + " | ".join(columns) + " |"
    sep = "| " + " | ".join(["---"] * len(columns)) + " |"
    lines = [header, sep]
    for row in rows:
        lines.append("| " + " | ".join(_row_to_str(v) for v in row) + " |")
    return "\n".join(lines)


class Command(BaseCommand):
    help = "BUSINESS_INSIGHTS.md dagi natijalarni bazadan yangilaydi"

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parent.parent.parent.parent.parent
        out_path = base_dir / "docs" / "BUSINESS_INSIGHTS.md"

        content = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
        results_list = []

        with connection.cursor() as cursor:
            for q in QUERIES:
                try:
                    cursor.execute(q["sql"])
                    rows = cursor.fetchall()
                    results_list.append(_results_to_markdown(rows, q["columns"]))
                except Exception as e:
                    results_list.append(f"*Xato: {e}*")

        # Replace each **Natija:** block (until next ** or ## or ---)
        pattern = r"(\*\*Natija:\*\*\s*\n\n)(.+?)(?=\n\*\*|\n##|\n---)"
        replacer = lambda m: m.group(1) + (results_list.pop(0) if results_list else m.group(2))
        output = re.sub(pattern, replacer, content, count=4, flags=re.DOTALL)

        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Yangilandi: {out_path}"))
