import os
# Wyłącza optymalizację OneDNN na poziomie środowiska, która powoduje błąd na Windowsie
os.environ["FLAGS_use_mkldnn"] = "0"

from paddleocr import PaddleOCR

class CosmeticOCR:
    def __init__(self):
        # Dodajemy enable_mkldnn=False, aby ominąć błąd ConvertPirAttribute2RuntimeAttribute
        self.ocr = PaddleOCR(use_angle_cls=True, lang='en', enable_mkldnn=False)

    def extract_text(self, image_path: str) -> list[dict]:
        """
        Zwraca listę wykrytych linii tekstu wraz z pewnością (confidence).
        """
        result = self.ocr.ocr(image_path)
        extracted_lines = []

        if not result or not result[0]:
            return extracted_lines

        first_page = result[0]

        # Obsługa nowego formatu PaddleOCR 3.x (słownik z rec_texts i rec_scores)
        if isinstance(first_page, dict) and 'rec_texts' in first_page:
            texts = first_page.get('rec_texts', [])
            scores = first_page.get('rec_scores', [])
            for text, confidence in zip(texts, scores):
                extracted_lines.append({
                    "text": text,
                    "confidence": round(float(confidence), 4)
                })
        # Obsługa klasycznego formatu (lista krotek)
        else:
            for line in first_page:
                text = line[1][0]
                confidence = line[1][1]
                extracted_lines.append({
                    "text": text,
                    "confidence": round(float(confidence), 4)
                })

        return extracted_lines