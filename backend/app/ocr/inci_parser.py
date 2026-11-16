import re
from difflib import get_close_matches

class INCIParser:
    def __init__(self, knowledge_base: dict):
        """
        knowledge_base: słownik gdzie kluczem jest nazwa INCI (wielkimi literami),
        a wartością dane o składniku.
        """
        self.kb = {k.upper(): v for k, v in knowledge_base.items()}
        self.known_ingredients = list(self.kb.keys())

    def clean_and_split(self, ocr_lines: list[dict]) -> tuple[list[str], float]:
        """
        Łączy linie, odcina tekst przed 'INGREDIENTS:' i dzieli po przecinkach.
        Zwraca listę surowych składników oraz średnią pewność OCR.
        """
        if not ocr_lines:
            return [], 0.0

        avg_conf = sum(item["confidence"] for item in ocr_lines) / len(ocr_lines)
        full_text = " ".join(item["text"] for item in ocr_lines)

        # Szukamy słowa kluczowego rozpoczynającego skład
        match = re.search(r'(ingredients|składniki|skład)\s*[:\-]?\s*(.*)', full_text, re.IGNORECASE)
        if match:
            ingredients_text = match.group(2)
        else:
            ingredients_text = full_text

        # Czyszczenie ze zbędnych znaków (np. gwiazdek, kropek na końcu)
        ingredients_text = re.sub(r'[\*\[\]\(\)]', '', ingredients_text)
        
        # Dzielenie po przecinkach lub średnikach
        raw_list = [item.strip().upper() for item in re.split(r'[,;]', ingredients_text) if len(item.strip()) > 1]
        
        return raw_list, round(avg_conf, 4)

    def match_with_database(self, raw_ingredients: list[str]) -> list[dict]:
        """
        Dopasowuje rozpoznane nazwy do bazy wiedzy (z tolerancją na literówki z OCR).
        """
        matched_results = []

        for raw in raw_ingredients:
            # 1. Dokładne dopasowanie
            if raw in self.kb:
                matched_results.append({
                    "detected": raw,
                    "matched_inci": raw,
                    "match_type": "exact",
                    "info": self.kb[raw]
                })
            else:
                # 2. Szukanie najbliższego dopasowania (np. gdy OCR przeczytał 'AQUA' jako 'AOUA')
                close = get_close_matches(raw, self.known_ingredients, n=1, cutoff=0.8)
                if close:
                    best_match = close[0]
                    matched_results.append({
                        "detected": raw,
                        "matched_inci": best_match,
                        "match_type": "fuzzy",
                        "info": self.kb[best_match]
                    })
                else:
                    matched_results.append({
                        "detected": raw,
                        "matched_inci": None,
                        "match_type": "unknown",
                        "info": "Brak składnika w bazie wiedzy"
                    })

        return matched_results