from contextlib import nullcontext

from app import import_colors
from app.import_colors import (
    check_color_rules,
    check_function_colors,
    read_color_rules,
    read_function_colors,
    run_import,
)
from app.import_functions import OFFICIAL_FUNCTIONS


def write_functions_csv(path, overrides=None):
    colors = {name: ("green", "") for name in OFFICIAL_FUNCTIONS}
    colors.update(overrides or {})
    lines = ["funkcja;kolor_zostawiane;status;uzasadnienie;pielegnacyjna"]
    lines += [f"{name};{color};propozycja;opis;{care}" for name, (color, care) in colors.items()]
    path.write_text("\n".join(lines), encoding="utf-8-sig")
    return path


def write_rules_csv(path, lines):
    header = "skladnik;kolor_zostawiane;kolor_splukiwane;uzasadnienie;zrodlo;jest_w_bazie"
    path.write_text("\n".join([header, *lines]), encoding="utf-8-sig")
    return path


def block_database(monkeypatch):
    def fail_on_connect(*args, **kwargs):
        raise AssertionError("This test must not connect to the database")

    monkeypatch.setattr(import_colors.psycopg, "connect", fail_on_connect)


def test_read_function_colors_reads_color_and_care(tmp_path):
    path = write_functions_csv(tmp_path / "functions.csv", {"Preservative": ("yellow", ""), "Humectant": ("green", "tak")})

    rows = read_function_colors(path)

    assert len(rows) == 63
    assert ("Preservative", "yellow", False) in rows
    assert ("Humectant", "green", True) in rows


def test_read_color_rules_reads_both_colors_and_reason(tmp_path):
    path = write_rules_csv(tmp_path / "rules.csv", ["LINALOOL;orange;yellow;alergen zapachowy;Rozp. 1223/2009;tak"])

    assert read_color_rules(path) == [("LINALOOL", "orange", "yellow", "alergen zapachowy")]


def test_check_function_colors_accepts_all_63_functions():
    rows = [(name, "green", False) for name in OFFICIAL_FUNCTIONS]

    assert check_function_colors(rows) == []


def test_check_function_colors_reports_wrong_unknown_and_missing():
    rows = [(name, "green", False) for name in OFFICIAL_FUNCTIONS if name != "Solvent"]
    rows[0] = ("Abrasive", "red", False)
    rows.append(("Firming", "green", False))

    assert check_function_colors(rows) == [
        "Abrasive: wrong color 'red'",
        "Firming: unknown function",
        "Solvent: no color given",
    ]


def test_check_color_rules_accepts_correct_rules():
    rows = [("LINALOOL", "orange", "yellow", "alergen zapachowy")]

    assert check_color_rules(rows) == []


def test_check_color_rules_reports_repeated_name_wrong_color_and_empty_reason():
    rows = [
        ("LINALOOL", "orange", "yellow", "alergen zapachowy"),
        ("Linalool", "orange", "grey", ""),
    ]

    assert check_color_rules(rows) == [
        "Linalool: appears more than once",
        "Linalool: wrong color 'grey'",
        "Linalool: no reason",
    ]


def test_run_import_dry_run_prints_summary_without_database(tmp_path, capsys, monkeypatch):
    block_database(monkeypatch)
    functions = write_functions_csv(tmp_path / "functions.csv", {"Humectant": ("green", "tak")})
    rules = write_rules_csv(tmp_path / "rules.csv", ["LINALOOL;orange;yellow;alergen zapachowy;Rozp. 1223/2009;tak"])

    assert run_import(functions, rules, dry_run=True) is True

    output = capsys.readouterr().out
    assert "Functions in the file: 63" in output
    assert "Care functions: 1" in output
    assert "Ingredient color rules in the file: 1" in output
    assert "Errors: 0" in output
    assert "Dry run: nothing was saved to the database" in output


def test_run_import_stops_on_errors_without_database(tmp_path, capsys, monkeypatch):
    block_database(monkeypatch)
    functions = write_functions_csv(tmp_path / "functions.csv")
    rules = write_rules_csv(tmp_path / "rules.csv", ["LINALOOL;red;yellow;alergen zapachowy;Rozp. 1223/2009;tak"])

    assert run_import(functions, rules, dry_run=False) is False

    output = capsys.readouterr().out
    assert "Error: LINALOOL: wrong color 'red'" in output
    assert "Import stopped: nothing was saved to the database" in output


def test_run_import_stops_when_name_is_not_in_database(tmp_path, capsys, monkeypatch):
    def fail_on_missing_name(connection, function_rows, rule_rows):
        raise ValueError("1 ingredient names are not in the database, for example: LINALOOL")

    monkeypatch.setattr(import_colors.psycopg, "connect", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr(import_colors, "get_database_url", lambda: "postgresql://test")
    monkeypatch.setattr(import_colors, "save_colors", fail_on_missing_name)
    functions = write_functions_csv(tmp_path / "functions.csv")
    rules = write_rules_csv(tmp_path / "rules.csv", ["LINALOOL;orange;yellow;alergen zapachowy;Rozp. 1223/2009;tak"])

    assert run_import(functions, rules, dry_run=False) is False

    output = capsys.readouterr().out
    assert "Error: 1 ingredient names are not in the database, for example: LINALOOL" in output
    assert "Import stopped: nothing was saved to the database" in output
