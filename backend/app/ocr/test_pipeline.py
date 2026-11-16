from ocr_engine import CosmeticOCR
from inci_parser import INCIParser

# Tymczasowa baza wiedzy
MOCK_DB = {
    "AQUA": {"funkcja": "Rozpuszczalnik", "ocena": "Bezpieczny"},
    "GLYCERIN": {"funkcja": "Humektant (nawilża)", "ocena": "Bezpieczny"},
    "NIACINAMIDE": {"funkcja": "Witamina B3, reguluje sebum", "ocena": "Bardzo dobry"},
    "PARFUM": {"funkcja": "Kompozycja zapachowa", "ocena": "Potencjalny alergen"}
}

if __name__ == "__main__":
    ocr = CosmeticOCR()
    parser = INCIParser(MOCK_DB)

    # Podmień na ścieżkę do swojego zdjęcia testowego
    sciezka_zdjecia = "zdjecie.jpg" 

    print("1. Skanowanie zdjęcia...")
    surowe_linie = ocr.extract_text(sciezka_zdjecia)

    print("2. Parsowanie tekstu...")
    skladniki, pewnosc_ocr = parser.clean_and_split(surowe_linie)
    print(f"Średnia pewność OCR: {pewnosc_ocr * 100:.1f}%")

    print("3. Wyszukiwanie w bazie...")
    wyniki = parser.match_with_database(skladniki)

    for w in wyniki:
        print(f"- Odczytano: {w['detected']} -> Baza: {w['matched_inci']} ({w['match_type']}) | Info: {w['info']}")