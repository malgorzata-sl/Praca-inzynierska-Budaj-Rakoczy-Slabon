import os

import psycopg
import pytest

from app.config import get_database_url

pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not set in backend/.env")

EXPECTED_TABLES = {
    "ingredients",
    "ingredient_aliases",
    "functions",
    "ingredient_functions",
    "product_categories",
    "ingredient_color_rules",
}


def get_public_tables() -> dict[str, bool]:
    with psycopg.connect(get_database_url(), connect_timeout=10) as connection:
        rows = connection.execute(
            "SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public'"
        ).fetchall()
    return {table_name: row_security for table_name, row_security in rows}


def get_columns(table_name: str) -> set[str]:
    with psycopg.connect(get_database_url(), connect_timeout=10) as connection:
        rows = connection.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = 'public' AND table_name = %s",
            (table_name,),
        ).fetchall()
    return {column_name for (column_name,) in rows}


EXPECTED_CATEGORIES = {
    ("Krem do twarzy", True),
    ("Serum", True),
    ("Tonik / Esencja", True),
    ("Żel do mycia", False),
    ("SPF", True),
    ("Inne", True),
}


def test_product_categories_are_loaded():
    with psycopg.connect(get_database_url(), connect_timeout=10) as connection:
        rows = connection.execute("SELECT name, is_leave_on FROM product_categories").fetchall()

    assert EXPECTED_CATEGORIES <= set(rows)


def test_color_columns_exist():
    assert {"color", "is_care"} <= get_columns("functions")
    assert {"ingredient_id", "color_leave_on", "color_rinse_off", "reason"} <= get_columns(
        "ingredient_color_rules"
    )


def test_all_tables_exist():
    tables = get_public_tables()

    assert EXPECTED_TABLES <= tables.keys()


def test_row_level_security_is_enabled_on_all_tables():
    tables = get_public_tables()

    for table_name in EXPECTED_TABLES:
        assert tables.get(table_name) is True, f"RLS is not enabled on {table_name}"
