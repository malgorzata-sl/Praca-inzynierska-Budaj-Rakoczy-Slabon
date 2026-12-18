from contextlib import nullcontext

from app import import_aliases
from app.import_aliases import check_aliases, read_aliases, run_import


def write_aliases_csv(path, lines):
    path.write_text("\n".join(["alias;inci_name;uzasadnienie", *lines]), encoding="utf-8-sig")
    return path


def block_database(monkeypatch):
    def fail_on_connect(*args, **kwargs):
        raise AssertionError("This test must not connect to the database")

    monkeypatch.setattr(import_aliases.psycopg, "connect", fail_on_connect)


def test_read_aliases_reads_alias_and_inci_name(tmp_path):
    path = write_aliases_csv(tmp_path / "aliases.csv", ["FRAGRANCE;PARFUM;nazwa amerykańska", " EAU ; AQUA ;woda"])

    assert read_aliases(path) == [("FRAGRANCE", "PARFUM"), ("EAU", "AQUA")]


def test_check_aliases_accepts_correct_rows():
    assert check_aliases([("FRAGRANCE", "PARFUM"), ("PERFUME", "PARFUM")]) == []


def test_check_aliases_reports_empty_repeated_and_same_name():
    rows = [
        ("FRAGRANCE", "PARFUM"),
        ("Fragrance", "PARFUM"),
        ("AQUA", "aqua"),
        ("", "GLYCERIN"),
    ]

    assert check_aliases(rows) == [
        "Fragrance: appears more than once",
        "AQUA: alias is the same as the INCI name",
        "GLYCERIN: empty name",
    ]


def test_run_import_dry_run_prints_summary_without_database(tmp_path, capsys, monkeypatch):
    block_database(monkeypatch)
    path = write_aliases_csv(tmp_path / "aliases.csv", ["FRAGRANCE;PARFUM;nazwa amerykańska"])

    assert run_import(path, dry_run=True) is True

    output = capsys.readouterr().out
    assert "Aliases in the file: 1" in output
    assert "Errors: 0" in output
    assert "Dry run: nothing was saved to the database" in output


def test_run_import_stops_on_errors_without_database(tmp_path, capsys, monkeypatch):
    block_database(monkeypatch)
    path = write_aliases_csv(tmp_path / "aliases.csv", ["FRAGRANCE;PARFUM;a", "FRAGRANCE;PARFUM;b"])

    assert run_import(path, dry_run=False) is False

    output = capsys.readouterr().out
    assert "Error: FRAGRANCE: appears more than once" in output
    assert "Import stopped: nothing was saved to the database" in output


def test_run_import_stops_when_name_is_not_in_database(tmp_path, capsys, monkeypatch):
    def fail_on_missing_name(connection, rows):
        raise ValueError("1 INCI names are not in the database, for example: PARFUMM")

    monkeypatch.setattr(import_aliases.psycopg, "connect", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr(import_aliases, "get_database_url", lambda: "postgresql://test")
    monkeypatch.setattr(import_aliases, "save_aliases", fail_on_missing_name)
    path = write_aliases_csv(tmp_path / "aliases.csv", ["FRAGRANCE;PARFUMM;literówka"])

    assert run_import(path, dry_run=False) is False

    output = capsys.readouterr().out
    assert "Error: 1 INCI names are not in the database, for example: PARFUMM" in output
    assert "Import stopped: nothing was saved to the database" in output
