"""
Etap 3: składniki z etykiety + rodzaj produktu -> raport (kolory z bazy + ocena produktu).

Kolor składnika liczy kod Oliwii (app.colors.ingredient_color oraz jej zapytania o funkcje i reguły),
żeby nie powstały dwie różne wersje tych samych reguł. Ocenę 0-100 liczy scorer.
"""
import psycopg

from app.colors import NO_DATA_COLOR, ingredient_color
from app.ocr.inci_parser import INCIParser
from app.ocr.scorer import evaluate_product
from app.routers.analysis import load_functions, load_rules

# kolor z bazy -> poziom używany na froncie (levels w sampleReport.js)
LEVELS = {"green": "safe", "yellow": "caution", "orange": "harmful"}
UNKNOWN_LEVEL = "unknown"


class ReportInputError(ValueError):
    """Błędne dane wejściowe raportu (nieznana kategoria, brak rodzaju produktu itp.)."""


def list_categories(connection: psycopg.Connection) -> list[dict]:
    rows = connection.execute("SELECT name, is_leave_on FROM product_categories ORDER BY name").fetchall()
    return [{"name": name, "is_leave_on": is_leave_on} for name, is_leave_on in rows]


def resolve_leave_on(connection: psycopg.Connection, is_leave_on: bool | None, category: str | None) -> bool:
    """Czy produkt zostaje na skórze (True) czy jest spłukiwany (False). Od tego zależą kolory składników."""
    if is_leave_on is not None:
        return is_leave_on
    if not category:
        raise ReportInputError("Podaj category (nazwa kategorii produktu) albo is_leave_on")
    row = connection.execute(
        "SELECT is_leave_on FROM product_categories WHERE lower(name) = lower(%s)", (category.strip(),)
    ).fetchone()
    if row is None:
        known = ", ".join(item["name"] for item in list_categories(connection)) or "brak kategorii w bazie"
        raise ReportInputError(f"Nieznana kategoria produktu: {category!r}. Dostępne: {known}")
    return row[0]


def complete_matches(items: list[dict | str], parser: INCIParser) -> list[dict]:
    """
    Składniki, które front dostał już z /api/ocr lub /api/match (mają matched_inci), zostają bez zmian,
    żeby nie dopasowywać ich drugi raz. Same nazwy i składniki bez dopasowania parser sprawdza jeszcze raz.
    """
    results = []
    to_match = []
    for item in items:
        entry = {"detected": item} if isinstance(item, str) else dict(item)
        if entry.get("matched_inci"):
            entry.setdefault("match_type", "exact")
            results.append(entry)
        else:
            results.append(None)
            to_match.append(entry["detected"])

    rematched = iter(parser.match_names(to_match))
    return [entry if entry is not None else next(rematched) for entry in results]


def _ingredient_ids(connection: psycopg.Connection, inci_names: list[str]) -> dict[str, int]:
    """nazwa INCI małymi literami -> id składnika w bazie."""
    if not inci_names:
        return {}
    rows = connection.execute(
        "SELECT lower(inci_name), id FROM ingredients WHERE lower(inci_name) = ANY(%s)",
        ([name.lower() for name in inci_names],),
    ).fetchall()
    return dict(rows)


def build_report(
    connection: psycopg.Connection,
    matched: list[dict],
    is_leave_on: bool,
    ocr_confidence: float | None = None,
) -> dict:
    """
    matched: składniki w kolejności z etykiety (kolejność wpływa na ocenę), każdy z polami
    detected, matched_inci, match_type. ocr_confidence: pewność OCR 0-1 albo None dla ręcznie wpisanego tekstu.
    """
    ids_by_name = _ingredient_ids(connection, [m["matched_inci"] for m in matched if m.get("matched_inci")])
    matched_ids = sorted(set(ids_by_name.values()))
    functions_by_id = load_functions(connection, matched_ids) if matched_ids else {}
    rules_by_id = load_rules(connection, matched_ids) if matched_ids else {}

    scored_input = []
    report_ingredients = []
    for item in matched:
        inci_name = item.get("matched_inci")
        ingredient_id = ids_by_name.get(inci_name.lower()) if inci_name else None
        functions = functions_by_id.get(ingredient_id, [])

        if ingredient_id is None:
            color, reason = NO_DATA_COLOR, None
        else:
            # funkcja bez koloru (jeszcze nie dopisanego przez import_colors) nie może wywrócić raportu
            colored_functions = [function for function in functions if function[1] is not None]
            color, reason = ingredient_color(colored_functions, rules_by_id.get(ingredient_id), is_leave_on)

        scored_input.append({"match_type": item.get("match_type", "exact"), "color": color})
        report_ingredients.append(
            {
                "name": inci_name or item["detected"],
                "namePl": None,
                "role": ", ".join(name for name, _, _ in functions) or None,
                "description": reason,
                "level": LEVELS.get(color, UNKNOWN_LEVEL),
                "active": any(is_care for _, _, is_care in functions),
                "labelName": item["detected"],
                "matched": ingredient_id is not None,
            }
        )

    evaluation = evaluate_product(scored_input, ocr_confidence)
    return {
        "score": evaluation["product_score"],
        "scoreLabel": evaluation["product_label"],
        "confidence": evaluation["analysis_accuracy"],
        "summary": None,  # podsumowanie z modelu językowego (zadanie Oliwii)
        "counts": evaluation["counts"],
        "ingredients": report_ingredients,
    }