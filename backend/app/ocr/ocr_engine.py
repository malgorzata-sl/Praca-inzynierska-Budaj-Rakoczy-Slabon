import os
os.environ["FLAGS_use_mkldnn"] = "0"

from pathlib import Path

import cv2
import numpy as np
from paddleocr import PaddleOCR


MIN_SIDE = 1200   # mniejsze zdjęcia powiększamy (drobne znaki, np. przecinki, giną przy małej rozdzielczości)
MAX_SIDE = 2400   # większe (typowe zdjęcia z telefonu) zmniejszamy, bo bardzo spowalniają OCR


class CosmeticOCR:
    def __init__(self):
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang="en",
            enable_mkldnn=False,
        )

    def _preprocess_image(self, source: str | Path | bytes) -> np.ndarray:
        """Przyjmuje ścieżkę do pliku ALBO surowe bajty obrazu (plik przesłany z frontu)."""
        if isinstance(source, (bytes, bytearray)):
            if not source:
                raise ValueError("Przesłany plik jest pusty")
            img_bytes = np.frombuffer(source, dtype=np.uint8)
            label = "przesłany obraz"
        else:
            path = Path(source)
            if not path.is_file():
                raise FileNotFoundError(
                    f"Nie znaleziono pliku: {path.resolve()}\n"
                    f"Pliki w tym folderze: {[f.name for f in path.parent.iterdir()]}"
                )
            img_bytes = np.fromfile(str(path), dtype=np.uint8)
            label = str(path)

        img = cv2.imdecode(img_bytes, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError(f"Nie udało się odczytać obrazu: {label}")

        h, w = img.shape[:2]
        longest = max(h, w)
        if longest < MIN_SIDE:
            scale = MIN_SIDE / longest
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        elif longest > MAX_SIDE:
            scale = MAX_SIDE / longest
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

        return img

    def extract_text(self, source: str | Path | bytes) -> list[dict]:
        """source: ścieżka do pliku albo bajty obrazu."""
        processed_img = self._preprocess_image(source)
        result = self.ocr.ocr(processed_img)
        extracted_lines = []

        if not result or not result[0]:
            return extracted_lines

        first_page = result[0]

        if isinstance(first_page, dict) and "rec_texts" in first_page:
            texts = first_page.get("rec_texts", [])
            scores = first_page.get("rec_scores", [])
            polys = first_page.get("rec_polys") or first_page.get("dt_polys") or [None] * len(texts)

            for text, confidence, poly in zip(texts, scores, polys):
                y_pos = float(poly[0][1]) if poly is not None else 0.0
                x_pos = float(poly[0][0]) if poly is not None else 0.0
                extracted_lines.append({
                    "text": str(text).strip(),
                    "confidence": round(float(confidence), 4),
                    "y": y_pos,
                    "x": x_pos,
                })
        else:
            for line in first_page:
                box = line[0]
                text = line[1][0]
                confidence = line[1][1]
                extracted_lines.append({
                    "text": str(text).strip(),
                    "confidence": round(float(confidence), 4),
                    "y": float(box[0][1]),
                    "x": float(box[0][0]),
                })

        extracted_lines.sort(key=lambda item: (round(item["y"] / 15), item["x"]))
        return extracted_lines