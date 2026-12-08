import argparse
from pathlib import Path

import psycopg

from app.config import get_database_url
from app.import_colors import read_semicolon_csv
from app.import_functions import load_ids


def read_aliases(path: Path) -> list[tuple[str, str]]:
    return [(row["alias"], row["inci_name"]) for row in read_semicolon_csv(path)]


def check_aliases(rows: list[tuple[str, str]]) -> list[str]:
    seen = set()
    problems = []
    for alias, inci_name in rows:
        if not alias or not inci_name:
            problems.append(f"{alias or inci_name}: empty name")
            continue
        if alias.lower() in seen:
            problems.append(f"{alias}: appears more than once")
        seen.add(alias.lower())
        if alias.lower() == inci_name.lower():
            problems.append(f"{alias}: alias is the same as the INCI name")
    return problems


def count_aliases(connection: psycopg.Connection) -> int:
    return connection.execute("SELECT count(*) FROM ingredient_aliases").fetchone()[0]


def save_aliases(connection: psycopg.Connection, rows: list[tuple[str, str]]) -> int:
    ingredient_ids = load_ids(connection, "SELECT id, lower(inci_name) FROM ingredients")
    missing_names = [inci_name for _, inci_name in rows if inci_name.lower() not in ingredient_ids]
    if missing_names:
        raise ValueError(f"{len(missing_names)} INCI names are not in the database, for example: {missing_names[0]}")
    real_names = [alias for alias, _ in rows if alias.lower() in ingredient_ids]
    if real_names:
        raise ValueError(f"{len(real_names)} aliases are already INCI names, for example: {real_names[0]}")

    count_before = count_aliases(connection)
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO ingredient_aliases (ingredient_id, alias) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            [(ingredient_ids[inci_name.lower()], alias) for alias, inci_name in rows],
        )
    return count_aliases(connection) - count_before


def run_import(path: Path, dry_run: bool) -> bool:
    rows = read_aliases(path)
    problems = check_aliases(rows)

    print(f"Aliases in the file: {len(rows)}")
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
            added = save_aliases(connection, rows)
    except ValueError as error:
        print(f"  Error: {error}")
        print("Import stopped: nothing was saved to the database")
        return False

    print(f"Added aliases: {added}")
    print(f"Aliases already in the database: {len(rows) - added}")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Import alternative ingredient names (aliases)")
    parser.add_argument("csv_file", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not run_import(args.csv_file, args.dry_run):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
