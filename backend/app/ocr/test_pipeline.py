import sys
from pathlib import Path

OCR_DIR = Path(__file__).resolve().parent
if str(OCR_DIR) not in sys.path:
    sys.path.insert(0, str(OCR_DIR))

from inci_parser import INCIParser
from ocr_engine import CosmeticOCR
from scorer import evaluate_product

# Tymczasowa mikrobaza
MOCK_DB = {
    "AQUA": {
        "color": "green",
        "functions": "Solvent",
        "reason": "Bezpieczny rozpuszczalnik",
    },
    "CETYL PALMITATE":{
        "color": "yellow",
        "functions": "Bez znaczenia to test",
        "reason": "Bo nie ma dżemu",
    },

    "GLYCERIN": {
        "color": "green",
        "functions": "Humectant, Moisturising",
        "reason": "Nawilża skórę",
    },
    "NIACINAMIDE": {
        "color": "green",
        "functions": "Skin conditioning, Smoothing",
        "reason": "Wzmacnia barierę hydrolipidową",
    },
    "CETEARYL ALCOHOL": {
        "color": "green",
        "functions": "Emollient, Emulsifying",
        "reason": "Bezpieczny alkohol tłuszczowy",
    },
    "PHENOXYETHANOL": {
        "color": "yellow",
        "functions": "Preservative",
        "reason": "Dozwolony konserwant w ograniczonym stężeniu",
    },
    "PARFUM": {
        "color": "orange",
        "functions": "Masking",
        "reason": "Potencjalny alergen zapachowy",
    },
}


def analyze_image(image_path: str | Path) -> dict:
    ocr = CosmeticOCR()
    parser = INCIParser(MOCK_DB)

    raw_lines = ocr.extract_text(image_path)
    ingredients, ocr_confidence = parser.clean_and_split(raw_lines)
    matched = parser.match_with_database(ingredients)
    evaluation = evaluate_product(matched, ocr_confidence)

    return {
        "raw_lines": [line["text"] for line in raw_lines],
        "ocr_confidence": ocr_confidence,
        **evaluation,
    }


if __name__ == "__main__":
    sciezka_zdjecia = OCR_DIR / "proba4.jpg.jpg"

    print("1. Skanowanie zdjęcia...")
    wynik = analyze_image(sciezka_zdjecia)

    print("\n2. Surowy tekst odczytany przez OCR:")
    print(wynik["raw_lines"])

    print("\n3. Dopasowane składniki:")
    for item in wynik["ingredients_scored"]:
        info = item["info"] or {}
        pkt = f"{item['points']} pkt" if item["points"] is not None else "brak"
        kolor = item["color"] or "unknown"
        funkcje = info.get("functions", "-")
        print(
            f"- Odczytano: {item['detected']} -> Baza: {item['matched_inci']} ({item['match_type']}) "
            f"| Kolor: {kolor} ({pkt}) | Funkcje: {funkcje}"
        )

    print("\n4. Podsumowanie produktu:")
    print(f"Ocena produktu: {wynik['product_score']}/100 pkt")
    print(f"Poprawność analizy: {wynik['analysis_accuracy']}%")
    print(f"Rozkład kolorów: {wynik['counts']}")