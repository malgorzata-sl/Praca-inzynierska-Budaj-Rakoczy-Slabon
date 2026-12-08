"""
Ręczny test na zdjęciu: OCR -> parser -> kolory -> ocena (to nie jest część aplikacji).

Uruchamiaj z folderu backend, przy aktywnym (.venv):
    python -m app.ocr.test_pipeline                  # zdjęcie proba4.jpg.jpg z folderu app/ocr, baza z Supabase
    python -m app.ocr.test_pipeline moje_zdjecie.jpg # inne zdjęcie (ścieżka albo nazwa pliku w app/ocr)
    python -m app.ocr.test_pipeline --rinse-off      # produkt spłukiwany (domyślnie: zostaje na skórze)
    python -m app.ocr.test_pipeline --mock           # bez bazy: mała lista składników na sztywno

Bez połączenia z bazą (brak .env, brak sieci) skrypt sam przełącza się na tryb --mock.
"""
import argparse
import json
from pathlib import Path

from app.ocr import pipeline, report
from app.ocr.inci_parser import INCIParser
from app.ocr.knowledge_base import KnowledgeBaseUnavailable, get_parser
from app.ocr.scorer import evaluate_product

OCR_DIR = Path(__file__).resolve().parent

# Mikrobaza do testów bez internetu: kolor i opis podane na sztywno.
MOCK_DB = {
    "AQUA": {"color": "green", "functions": "Solvent", "reason": None},
    "GLYCERIN": {"color": "green", "functions": "Humectant", "reason": None},
    "NIACINAMIDE": {"color": "green", "functions": "Skin conditioning", "reason": None},
    "CETEARYL ALCOHOL": {"color": "green", "functions": "Emollient", "reason": None},
    "SODIUM HYALURONATE": {"color": "green", "functions": "Humectant", "reason": None},
    "PHENOXYETHANOL": {"color": "yellow", "functions": "Preservative", "reason": "Konserwant"},
    "CETYL PALMITATE": {"color": "yellow", "functions": "Emollient", "reason": "Test"},
    "PARFUM": {"color": "orange", "functions": "Perfuming", "reason": "Potencjalny alergen zapachowy"},
}


def load_parser(use_mock: bool) -> tuple[INCIParser, bool]:
    """Zwraca parser i informację, czy działa na prawdziwej bazie."""
    if not use_mock:
        try:
            return get_parser(), True
        except KnowledgeBaseUnavailable as error:
            print(f"(!) Brak połączenia z bazą: {error}\n    Używam mikrobazy MOCK_DB.\n")
    return INCIParser(MOCK_DB), False


def print_report_from_database(matched: list[dict], is_leave_on: bool, ocr_confidence: float) -> dict:
    from app.config import get_database_url
    import psycopg

    with psycopg.connect(get_database_url(), connect_timeout=10) as connection:
        result = report.build_report(connection, matched, is_leave_on, ocr_confidence)
    for item in result["ingredients"]:
        print(f"- {item['labelName']} -> {item['name']} | poziom: {item['level']} | rola: {item['role']} | {item['description'] or ''}")
    return result


def print_report_from_mock(matched: list[dict], ocr_confidence: float) -> dict:
    evaluation = evaluate_product(matched, ocr_confidence)
    for item in evaluation["ingredients_scored"]:
        print(f"- {item['detected']} -> {item['matched_inci']} ({item['match_type']}) | kolor: {item['color'] or 'brak'}")
    return {
        "score": evaluation["product_score"],
        "scoreLabel": evaluation["product_label"],
        "confidence": evaluation["analysis_accuracy"],
        "counts": evaluation["counts"],
    }


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("image", nargs="?", default="proba4.jpg.jpg")
    cli.add_argument("--mock", action="store_true", help="nie łącz się z bazą")
    cli.add_argument("--rinse-off", action="store_true", help="produkt spłukiwany")
    args = cli.parse_args()

    image_path = Path(args.image)
    if not image_path.is_absolute() and not image_path.exists():
        image_path = OCR_DIR / image_path

    parser, from_database = load_parser(args.mock)

    print("1. Skanowanie zdjęcia...")
    lines = pipeline.extract_lines(image_path)
    names, ocr_confidence = parser.clean_and_split(lines)
    matched = parser.match_with_database(names)

    print("\n2. Surowy tekst odczytany przez OCR:")
    print([line["text"] for line in lines])

    print("\n3. Składniki po parserze:")
    for item in matched:
        print(f"- {item['detected']} -> {item['matched_inci']} ({item['match_type']}, pewność: {item['confidence']})")

    print("\n4. Kolory i ocena:")
    if from_database:
        result = print_report_from_database(matched, not args.rinse_off, ocr_confidence)
    else:
        result = print_report_from_mock(matched, ocr_confidence)
    print(f"\nOcena produktu: {result['score']}/100 ({result['scoreLabel']})")
    print(f"Pewność analizy: {result['confidence']}%")
    print(f"Rozkład kolorów: {result['counts']}")

    print("\n5. Tak wyglądałaby odpowiedź /api/ocr dla frontu:")
    text = "\n".join(line["text"] for line in lines)
    print(json.dumps(pipeline.build_ocr_response(text, matched, ocr_confidence), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()