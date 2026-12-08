"""
Łączy OCR i parser w funkcje, które wołają endpointy API (/api/ocr, /api/match)
oraz skrypt test_pipeline.py. Nie zna FastAPI ani bazy: parser dostaje z zewnątrz,
więc całość da się testować bez serwera.
"""
import threading
from functools import lru_cache
from pathlib import Path

from app.ocr.inci_parser import INCIParser

# PaddleOCR nie gwarantuje bezpieczeństwa wątkowego, a FastAPI uruchamia zwykłe endpointy
# w wielu wątkach naraz, więc odczyty zdjęć ustawiamy w kolejkę.
_ocr_lock = threading.Lock()


@lru_cache(maxsize=1)
def get_ocr():
    """Model OCR tworzymy raz (start PaddleOCR trwa kilka sekund), import dopiero przy pierwszym użyciu."""
    from app.ocr.ocr_engine import CosmeticOCR

    return CosmeticOCR()


def extract_lines(image: bytes | str | Path) -> list[dict]:
    """Zdjęcie (bajty lub ścieżka) -> linie tekstu z pewnością odczytu."""
    with _ocr_lock:
        return get_ocr().extract_text(image)


def build_ingredients_response(matched: list[dict]) -> dict:
    """Lista składników w formie, którą dostaje front (bez wewnętrznego pola 'info')."""
    ingredients = [
        {
            "detected": item["detected"],
            "matched_inci": item["matched_inci"],
            "match_type": item["match_type"],
            "confidence": item["confidence"],
        }
        for item in matched
    ]
    return {
        "ingredients": ingredients,
        "matched_count": sum(1 for item in ingredients if item["matched_inci"]),
        "total_count": len(ingredients),
    }


def build_ocr_response(text: str, matched: list[dict], ocr_confidence: float) -> dict:
    return {
        "recognition_percent": round(ocr_confidence * 100, 1),
        "text": text,
        **build_ingredients_response(matched),
    }


def read_label(image: bytes | str | Path, parser: INCIParser) -> dict:
    """Etap 1: zdjęcie -> surowy tekst + rozpoznane składniki (dla /api/ocr)."""
    lines = extract_lines(image)
    names, ocr_confidence = parser.clean_and_split(lines)
    matched = parser.match_with_database(names)
    text = "\n".join(line["text"] for line in lines)
    return build_ocr_response(text, matched, ocr_confidence)


def match_text(text: str, parser: INCIParser) -> dict:
    """Etap 1 po edycji tekstu przez użytkownika: sam tekst -> rozpoznane składniki, bez OCR (dla /api/match)."""
    matched = parser.match_with_database(parser.parse_text(text))
    return build_ingredients_response(matched)