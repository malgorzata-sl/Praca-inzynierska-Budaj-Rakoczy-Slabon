"""
Testy logiki skanowania (OCR -> parser -> raport) bez prawdziwej bazy i bez PaddleOCR:
połączenie z bazą i OCR są atrapami. Uruchomienie: python -m pytest tests/test_scan.py
"""
from app.ocr import knowledge_base, pipeline, report
from app.ocr.inci_parser import INCIParser
from app.ocr.knowledge_base import KnowledgeBaseUnavailable, load_knowledge_base


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeConnection:
    """Zwraca gotowe wiersze dla zapytań używanych przez kod skanowania i kod Oliwii."""

    INGREDIENTS = [
        (1, "AQUA"), (2, "GLYCERIN"), (3, "NIACINAMIDE"), (4, "PARFUM"),
        (5, "PHENOXYETHANOL"), (6, "CI 77891"), (7, "CETEARYL ALCOHOL"),
    ]
    ALIASES = [(1, "Water"), (2, "Glycerol"), (3, "AQUA")]  # ostatni alias koliduje z nazwą INCI
    # (ingredient_id, function name, function color, is_care)
    FUNCTIONS = [
        (1, "Solvent", "green", False),
        (2, "Humectant", "green", True),
        (3, "Skin conditioning", "green", True),
        (4, "Perfuming", "orange", False),
        (5, "Preservative", "yellow", False),
        (7, "Emollient", None, False),  # funkcja bez koloru (jeszcze nie dopisanego przez import_colors)
    ]
    # (ingredient_id, color_leave_on, color_rinse_off, reason)
    RULES = [(4, "orange", "yellow", "Potencjalny alergen zapachowy")]
    CATEGORIES = [("Krem do twarzy", True), ("Żel do mycia", False)]

    def execute(self, sql, params=None):
        text = " ".join(sql.split())
        if text.startswith("SELECT id, inci_name FROM ingredients"):
            return FakeResult(self.INGREDIENTS)
        if "FROM ingredient_aliases" in text:
            return FakeResult(self.ALIASES)
        if text.startswith("SELECT lower(inci_name), id FROM ingredients"):
            wanted = set(params[0])
            return FakeResult([(name.lower(), i) for i, name in self.INGREDIENTS if name.lower() in wanted])
        if "FROM ingredient_functions" in text:
            wanted = set(params[0])
            return FakeResult([row for row in self.FUNCTIONS if row[0] in wanted])
        if "FROM ingredient_color_rules" in text:
            wanted = set(params[0])
            return FakeResult([row for row in self.RULES if row[0] in wanted])
        if "FROM product_categories WHERE lower(name)" in text:
            name = params[0].lower()
            return FakeResult([(leave_on,) for n, leave_on in self.CATEGORIES if n.lower() == name])
        if "FROM product_categories" in text:
            return FakeResult(sorted(self.CATEGORIES))
        raise AssertionError(f"Nieoczekiwane zapytanie: {text}")


def make_parser() -> INCIParser:
    return INCIParser(load_knowledge_base(FakeConnection()))


# ---------------------------------------------------------------- baza w pamięci

def test_knowledge_base_contains_names_and_aliases():
    kb = load_knowledge_base(FakeConnection())
    assert kb["AQUA"] == {"ingredient_id": 1, "inci_name": "AQUA"}
    assert kb["WATER"] == {"ingredient_id": 1, "inci_name": "AQUA"}
    assert kb["GLYCEROL"]["inci_name"] == "GLYCERIN"


def test_inci_name_wins_over_colliding_alias():
    kb = load_knowledge_base(FakeConnection())
    assert kb["AQUA"]["ingredient_id"] == 1  # alias "AQUA" przypisany do składnika 3 jest ignorowany


def test_alias_match_returns_canonical_inci_name():
    results = make_parser().match_with_database(["WATER", "GLYCEROL", "AQUA"])
    assert [r["matched_inci"] for r in results] == ["AQUA", "GLYCERIN", "AQUA"]
    assert all(r["match_type"] == "exact" for r in results)


def test_parser_cache_builds_once_and_refreshes_after_ttl():
    original = (knowledge_base._build_parser, knowledge_base._parser, knowledge_base._loaded_at)
    calls = []

    def fake_build():
        calls.append(1)
        return make_parser()

    try:
        knowledge_base._build_parser = fake_build
        knowledge_base.reset_parser_cache()
        first = knowledge_base.get_parser()
        assert knowledge_base.get_parser() is first and len(calls) == 1

        knowledge_base._loaded_at -= knowledge_base.KB_TTL_SECONDS + 1  # cache się przeterminował
        assert knowledge_base.get_parser() is not first and len(calls) == 2
    finally:
        knowledge_base._build_parser, knowledge_base._parser, knowledge_base._loaded_at = original


def test_failed_refresh_keeps_old_parser_but_failed_first_load_raises():
    original = (knowledge_base._build_parser, knowledge_base._parser, knowledge_base._loaded_at)

    def broken_build():
        raise KnowledgeBaseUnavailable("baza niedostępna")

    try:
        knowledge_base._build_parser = broken_build
        knowledge_base.reset_parser_cache()
        try:
            knowledge_base.get_parser()
            raise AssertionError("pierwsze wczytanie bez bazy powinno zgłosić błąd")
        except KnowledgeBaseUnavailable:
            pass

        old = make_parser()
        knowledge_base._parser = old
        knowledge_base._loaded_at -= knowledge_base.KB_TTL_SECONDS + 1
        assert knowledge_base.get_parser() is old  # odświeżenie się nie udało, zostaje stara wersja
    finally:
        knowledge_base._build_parser, knowledge_base._parser, knowledge_base._loaded_at = original


# ---------------------------------------------------------------- etap 1: OCR i dopasowanie

def test_match_text_handles_header_brackets_aliases_and_unknowns():
    result = pipeline.match_text("Składniki: Water, Glycerin (Glycerol), Parfum (Fragrance, Limonene), Xyz Nieznany", make_parser())
    assert [i["matched_inci"] for i in result["ingredients"]] == ["AQUA", "GLYCERIN", "PARFUM", None]
    assert result["matched_count"] == 3 and result["total_count"] == 4
    assert result["ingredients"][3]["match_type"] == "unknown"


def test_read_label_uses_ocr_lines_and_reports_recognition_percent():
    fake_lines = [
        {"text": "INGREDIENTS: Aqua, Glycerin,", "confidence": 0.9},
        {"text": "Niacinamide.", "confidence": 0.8},
    ]
    original = pipeline.extract_lines
    try:
        pipeline.extract_lines = lambda image: fake_lines
        result = pipeline.read_label(b"nie-ma-znaczenia", make_parser())
    finally:
        pipeline.extract_lines = original
    assert result["recognition_percent"] == 85.0
    assert [i["matched_inci"] for i in result["ingredients"]] == ["AQUA", "GLYCERIN", "NIACINAMIDE"]
    assert "Aqua" in result["text"]


def test_match_names_accepts_any_case_and_keeps_order_and_blanks():
    names = ["Glycerol", "aqua", "", "   ", "Xyz Nieznany", "Niacinamyde"]
    results = make_parser().match_names(names)
    assert [r["detected"] for r in results] == names  # tyle samo elementów, w tej samej kolejności i formie
    assert [r["matched_inci"] for r in results] == ["GLYCERIN", "AQUA", None, None, None, "NIACINAMIDE"]
    assert [r["match_type"] for r in results] == ["exact", "exact", "unknown", "unknown", "unknown", "fuzzy"]


def test_complete_matches_survives_blank_names():
    result = report.complete_matches(["", {"detected": "  "}, "Aqua"], make_parser())
    assert [r["matched_inci"] for r in result] == [None, None, "AQUA"]


# ---------------------------------------------------------------- etap 3: raport

def test_resolve_leave_on_priority_and_errors():
    connection = FakeConnection()
    assert report.resolve_leave_on(connection, False, "Krem do twarzy") is False  # is_leave_on wygrywa
    assert report.resolve_leave_on(connection, None, "krem do twarzy") is True  # wielkość liter bez znaczenia
    assert report.resolve_leave_on(connection, None, "Żel do mycia") is False
    for category in ("Nieistniejąca", None, ""):
        try:
            report.resolve_leave_on(connection, None, category)
            raise AssertionError(f"kategoria {category!r} powinna zgłosić błąd")
        except report.ReportInputError as error:
            if category:
                assert "Krem do twarzy" in str(error)  # komunikat wymienia dostępne kategorie


def test_complete_matches_keeps_front_matches_and_rematches_the_rest():
    parser = make_parser()
    items = [
        {"detected": "AQUA (WATER)", "matched_inci": "AQUA", "match_type": "exact", "confidence": 1.0},
        "Glycerol",
        {"detected": "NIACINAMYDE", "matched_inci": None, "match_type": "unknown", "confidence": None},
        {"detected": "XYZ", "matched_inci": None},
    ]
    result = report.complete_matches(items, parser)
    assert [r["matched_inci"] for r in result] == ["AQUA", "GLYCERIN", "NIACINAMIDE", None]
    assert [r["detected"] for r in result] == ["AQUA (WATER)", "Glycerol", "NIACINAMYDE", "XYZ"]
    assert result[2]["match_type"] == "fuzzy"


def matched(*names):
    return [{"detected": n, "matched_inci": n, "match_type": "exact", "confidence": 1.0} for n in names]


def test_report_levels_follow_colors_and_leave_on():
    items = matched("AQUA", "GLYCERIN", "PARFUM", "PHENOXYETHANOL")
    on_skin = report.build_report(FakeConnection(), items, is_leave_on=True)
    assert [i["level"] for i in on_skin["ingredients"]] == ["safe", "safe", "harmful", "caution"]
    rinse_off = report.build_report(FakeConnection(), items, is_leave_on=False)
    # spłukiwany produkt: PARFUM łagodniejszy (reguła z bazy), konserwant bez reguły łagodnieje do zielonego
    assert [i["level"] for i in rinse_off["ingredients"]] == ["safe", "safe", "caution", "safe"]
    assert rinse_off["score"] > on_skin["score"]


def test_report_has_the_shape_the_frontend_expects():
    result = report.build_report(FakeConnection(), matched("GLYCERIN", "PARFUM"), is_leave_on=True, ocr_confidence=0.95)
    assert set(result) == {"score", "scoreLabel", "confidence", "summary", "counts", "ingredients"}
    glycerin, parfum = result["ingredients"]
    assert glycerin["name"] == "GLYCERIN" and glycerin["role"] == "Humectant" and glycerin["active"] is True
    assert glycerin["description"] is None  # zielony składnik nie ma uzasadnienia
    assert parfum["description"] == "Potencjalny alergen zapachowy" and parfum["active"] is False
    assert 0 <= result["score"] <= 100 and result["scoreLabel"]
    assert result["counts"] == {"green": 1, "yellow": 0, "orange": 1, "unknown": 0}


def test_report_unknown_ingredients_do_not_crash_and_are_marked_unknown():
    items = matched("AQUA") + [{"detected": "XYZ", "matched_inci": None, "match_type": "unknown", "confidence": None}]
    result = report.build_report(FakeConnection(), items, is_leave_on=True, ocr_confidence=0.9)
    assert result["ingredients"][1]["level"] == "unknown" and result["ingredients"][1]["matched"] is False
    assert result["ingredients"][1]["name"] == "XYZ"  # bez dopasowania pokazujemy to, co odczytano
    assert result["counts"]["unknown"] == 1


def test_report_with_no_colored_ingredient_has_no_score():
    items = [{"detected": "XYZ", "matched_inci": None, "match_type": "unknown", "confidence": None}]
    result = report.build_report(FakeConnection(), items, is_leave_on=True)
    assert result["score"] is None and result["scoreLabel"] is None


def test_function_without_color_does_not_break_the_report():
    # CETEARYL ALCOHOL ma tylko funkcję bez koloru: brak danych (unknown), ale rola nadal się wyświetla
    result = report.build_report(FakeConnection(), matched("CETEARYL ALCOHOL", "AQUA"), is_leave_on=True)
    cetearyl = result["ingredients"][0]
    assert cetearyl["level"] == "unknown" and cetearyl["role"] == "Emollient" and cetearyl["matched"] is True
    assert result["ingredients"][1]["level"] == "safe"


def test_ingredient_found_in_db_case_insensitively():
    items = [{"detected": "aqua", "matched_inci": "aqua", "match_type": "exact", "confidence": 1.0}]
    assert report.build_report(FakeConnection(), items, is_leave_on=True)["ingredients"][0]["matched"] is True