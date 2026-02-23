import re
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Create materialized views from db/materialized_views.sql"

    def handle(self, *args, **options):
        sql_path = Path(__file__).resolve().parent.parent.parent.parent.parent / "db" / "materialized_views.sql"
        if not sql_path.exists():
            self.stderr.write(self.style.ERROR(f"SQL file not found: {sql_path}"))
            return

        sql = sql_path.read_text()
        sql_no_comments = re.sub(r"--[^\n]*", "", sql)
        statements = [s.strip() for s in sql_no_comments.split(";") if s.strip()]
        with connection.cursor() as cursor:
            for stmt in statements:
                cursor.execute(stmt)
        self.stdout.write(self.style.SUCCESS("Materialized views created"))
