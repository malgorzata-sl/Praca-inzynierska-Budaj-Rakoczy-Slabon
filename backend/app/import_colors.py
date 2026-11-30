import argparse
import csv
from pathlib import Path

import psycopg

from app.config import get_database_url
from app.import_functions import OFFICIAL_FUNCTIONS, load_ids

COLORS = ("green", "yellow", "orange")


def read_semicolon_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return [{key: value.strip() for key, value in row.items()} for row in csv.DictReader(file, delimiter=";")]


def read_function_colors(path: Path) -> list[tuple[str, str, bool]]:
    return [
        (row["funkcja"], row["kolor_zostawiane"], row["pielegnacyjna"] == "tak")
        for row in read_semicolon_csv(path)
    ]


def read_color_rules(path: Path) -> list[tuple[str, str, str, str]]:
    return [
        (row["skladnik"], row["kolor_zostawiane"], row["kolor_splukiwane"], row["uzasadnienie"])
        for row in read_semicolon_csv(path)
    ]


def check_function_colors(rows: list[tuple[str, str, bool]]) -> list[str]:
    official = {name.lower() for name in OFFICIAL_FUNCTIONS}
    seen = set()
    problems = []
    for name, color, _ in rows:
        if name.lower() not in official:
            problems.append(f"{name}: unknown function")
        if name.lower() in seen:
            problems.append(f"{name}: appears more than once")
        seen.add(name.lower())
        if color not in COLORS:
            problems.append(f"{name}: wrong color '{color}'")
    for name in OFFICIAL_FUNCTIONS:
        if name.lower() not in seen:
            problems.append(f"{name}: no color given")
    return problems


def check_color_rules(rows: list[tuple[str, str, str, str]]) -> list[str]:
    seen = set()
    problems = []
    for inci_name, color_leave_on, color_rinse_off, reason in rows:
        if inci_name.lower() in seen:
            problems.append(f"{inci_name}: appears more than once")
        seen.add(inci_name.lower())
        for color in (color_leave_on, color_rinse_off):
            if color not in COLORS:
                problems.append(f"{inci_name}: wrong color '{color}'")
        if not reason:
            problems.append(f"{inci_name}: no reason")
    return problems


def save_colors(
    connection: psycopg.Connection,
    function_rows: list[tuple[str, str, bool]],
    rule_rows: list[tuple[str, str, str, str]],
) -> int:
    updated = 0
    with connection.cursor() as cursor:
        for name, color, is_care in function_rows:
            cursor.execute(
                "UPDATE functions SET color = %s, is_care = %s WHERE lower(name) = lower(%s)",
                (color, is_care, name),
            )
            updated += cursor.rowcount
    if updated != len(function_rows):
        raise ValueError(f"{updated} of {len(function_rows)} functions were found in the database")

    ingredient_ids = load_ids(connection, "SELECT id, lower(inci_name) FROM ingredients")
    missing_names = [row[0] for row in rule_rows if row[0].lower() not in ingredient_ids]
    if missing_names:
        raise ValueError(f"{len(missing_names)} ingredient names are not in the database, for example: {missing_names[0]}")

    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO ingredient_color_rules (ingredient_id, color_leave_on, color_rinse_off, reason) "
            "VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (ingredient_id) DO UPDATE SET color_leave_on = EXCLUDED.color_leave_on, "
            "color_rinse_off = EXCLUDED.color_rinse_off, reason = EXCLUDED.reason",
            [(ingredient_ids[inci_name.lower()], *rest) for inci_name, *rest in rule_rows],
        )
    return updated


def run_import(functions_path: Path, rules_path: Path, dry_run: bool) -> bool:
    function_rows = read_function_colors(functions_path)
    rule_rows = read_color_rules(rules_path)
    problems = check_function_colors(function_rows) + check_color_rules(rule_rows)

    print(f"Functions in the file: {len(function_rows)}")
    print(f"Care functions: {sum(is_care for _, _, is_care in function_rows)}")
    print(f"Ingredient color rules in the file: {len(rule_rows)}")
    print(f"Errors: {len(problems)}")

    if problems:
        for problem in problems:
            print(f"  Error: {problem}")
        print("Import stopped: nothing was saved to the database")
        return False

    if dry_run:
        print("Dry run: nothing was saved to the database")
        return True

    try:
        with psycopg.connect(get_database_url(), connect_timeout=10) as connection:
            updated = save_colors(connection, function_rows, rule_rows)
    except ValueError as error:
        print(f"  Error: {error}")
        print("Import stopped: nothing was saved to the database")
        return False

    print(f"Functions with color: {updated}")
    print(f"Saved ingredient color rules: {len(rule_rows)}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Import function colors and ingredient color rules")
    parser.add_argument("functions_csv", type=Path)
    parser.add_argument("rules_csv", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not run_import(args.functions_csv, args.rules_csv, args.dry_run):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
