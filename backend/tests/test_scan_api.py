"""
Testy endpointów /api/* przez prawdziwy FastAPI (TestClient), ale bez prawdziwej bazy i bez PaddleOCR:
połączenie z bazą, parser i odczyt zdjęcia są podmienione na atrapy z test_scan.py.
Uruchomienie: python -m pytest tests/test_scan_api.py
"""
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app
from app.ocr import pipeline
from app.routers.scan import get_kb_parser
from test_scan import FakeConnection, make_parser

FAKE_LINES = [
    {"text": "Ingredients: Water, Glycerin, Parfum (Fragrance, Limonene),", "confidence": 0.9},
    {"text": "Niacinamyde, Xyz.", "confidence": 0.9},
]


def run_with_fakes(test):
    """Podmienia bazę, parser i OCR na atrapy na czas jednego testu i zawsze przywraca stan."""
    original_extract = pipeline.extract_lines
    app.dependency_overrides[get_connection] = lambda: FakeConnection()
    app.dependency_overrides[get_kb_parser] = make_parser
    pipeline.extract_lines = lambda image: FAKE_LINES
    try:
        # TestClient użyty bez "with" nie uruchamia rozgrzewki (lifespan), więc nie ładuje PaddleOCR
        test(TestClient(app))
    finally:
        pipeline.extract_lines = original_extract
        app.dependency_overrides.clear()


def test_ocr_accepts_uploaded_file_in_field_named_file():
    def check(client):
        response = client.post("/api/ocr", files={"file": ("label.jpg", b"to-nie-ma-znaczenia", "image/jpeg")})
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["recognition_percent"] == 90.0 and body["total_count"] == 5
        assert [i["matched_inci"] for i in body["ingredients"]] == ["AQUA", "GLYCERIN", "PARFUM", "NIACINAMIDE", None]

    run_with_fakes(check)


def test_ocr_rejects_empty_file_and_missing_field():
    def check(client):
        assert client.post("/api/ocr", files={"file": ("label.jpg", b"", "image/jpeg")}).status_code == 400
        assert client.post("/api/ocr", files={"zle_pole": ("label.jpg", b"abc", "image/jpeg")}).status_code == 422

    run_with_fakes(check)


def test_match_endpoint():
    def check(client):
        response = client.post("/api/match", json={"text": "Składniki: Aqua, Glycerol (Glycerin), Xyz"})
        assert response.status_code == 200, response.text
        assert [i["matched_inci"] for i in response.json()["ingredients"]] == ["AQUA", "GLYCERIN", None]

    run_with_fakes(check)


def test_categories_endpoint():
    def check(client):
        response = client.get("/api/categories")
        assert response.status_code == 200
        assert response.json() == [{"name": "Krem do twarzy", "is_leave_on": True}, {"name": "Żel do mycia", "is_leave_on": False}]

    run_with_fakes(check)


def test_analyze_roundtrip_from_ocr_to_report():
    def check(client):
        ocr = client.post("/api/ocr", files={"file": ("label.jpg", b"abc", "image/jpeg")}).json()
        response = client.post(
            "/api/analyze",
            json={
                "ingredients": ocr["ingredients"],  # dokładnie to, co front dostał z /api/ocr
                "category": "Krem do twarzy",
                "recognition_percent": ocr["recognition_percent"],
            },
        )
        assert response.status_code == 200, response.text
        report = response.json()
        assert [i["level"] for i in report["ingredients"]] == ["safe", "safe", "harmful", "safe", "unknown"]
        assert 0 <= report["score"] <= 100 and report["scoreLabel"]
        assert set(report) == {"score", "scoreLabel", "confidence", "summary", "counts", "ingredients"}

    run_with_fakes(check)


def test_analyze_validation_errors():
    def check(client):
        unknown_category = client.post("/api/analyze", json={"ingredients": ["Aqua"], "category": "Nieistniejąca"})
        assert unknown_category.status_code == 422 and "Krem do twarzy" in unknown_category.json()["detail"]
        assert client.post("/api/analyze", json={"ingredients": ["Aqua"]}).status_code == 422  # brak rodzaju produktu
        assert client.post("/api/analyze", json={"ingredients": [], "is_leave_on": True}).status_code == 422

    run_with_fakes(check)