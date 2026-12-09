import pytest
from fastapi.testclient import TestClient

from app import summary
from app.db import get_connection
from app.main import app
from app.routers.scan import get_kb_parser
from test_scan import FakeConnection, make_parser


@pytest.fixture
def client():
    app.dependency_overrides[get_connection] = lambda: FakeConnection()
    app.dependency_overrides[get_kb_parser] = make_parser
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_describe_product():
    assert summary.describe_product("Krem do twarzy", True) == "Krem do twarzy (zostaje na skórze)"
    assert summary.describe_product(None, False) == "produkt spłukiwany"


def test_build_prompt_lists_functions_colors_and_reasons():
    prompt = summary.build_prompt(
        "Krem do twarzy (zostaje na skórze)",
        [
            {"name": "GLYCERIN", "role": "Humectant", "level": "safe", "description": None},
            {"name": "PARFUM", "role": "Perfuming", "level": "harmful", "description": "Potencjalny alergen"},
            {"name": "XYZ", "role": None, "level": "unknown", "description": None},
        ],
    )

    assert prompt.splitlines() == [
        "Rodzaj produktu: Krem do twarzy (zostaje na skórze)",
        "Składniki w kolejności z etykiety:",
        "- GLYCERIN; funkcje: Humectant; kolor: zielony (korzystny lub neutralny)",
        "- PARFUM; funkcje: Perfuming; kolor: pomarańczowy (potencjalnie problematyczny); powód koloru: Potencjalny alergen",
        "- XYZ; funkcje: brak danych; kolor: szary (brak danych)",
    ]


def test_generate_summary_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(summary.SummaryUnavailable):
        summary.generate_summary("prompt")


def test_summary_endpoint_sends_database_data_to_model(client, monkeypatch):
    prompts = []

    def fake_generate_summary(prompt):
        prompts.append(prompt)
        return "Produkt nawilżający."

    monkeypatch.setattr(summary, "generate_summary", fake_generate_summary)
    response = client.post(
        "/api/summary",
        json={"ingredients": ["Aqua", "Glycerin", "Parfum", "Xyz"], "category": "Krem do twarzy"},
    )

    assert response.status_code == 200
    assert response.json() == {"summary": "Produkt nawilżający."}
    assert prompts[0].splitlines()[0] == "Rodzaj produktu: Krem do twarzy (zostaje na skórze)"
    assert "- GLYCERIN; funkcje: Humectant" in prompts[0]
    assert "PARFUM; funkcje: Perfuming; kolor: pomarańczowy" in prompts[0]
    assert "- Xyz; funkcje: brak danych; kolor: szary" in prompts[0]


def test_summary_endpoint_uses_rinse_off_colors(client, monkeypatch):
    prompts = []
    monkeypatch.setattr(summary, "generate_summary", lambda prompt: prompts.append(prompt) or "Opis.")

    response = client.post("/api/summary", json={"ingredients": ["Parfum"], "category": "Żel do mycia"})

    assert response.status_code == 200
    assert "Żel do mycia (spłukiwany)" in prompts[0]
    assert "PARFUM; funkcje: Perfuming; kolor: żółty" in prompts[0]


def test_summary_endpoint_returns_503_when_model_is_unavailable(client, monkeypatch):
    def failing_generate_summary(prompt):
        raise summary.SummaryUnavailable("Gemini API error: 429")

    monkeypatch.setattr(summary, "generate_summary", failing_generate_summary)
    response = client.post("/api/summary", json={"ingredients": ["Aqua"], "is_leave_on": True})

    assert response.status_code == 503


def test_summary_endpoint_validation_errors(client):
    assert client.post("/api/summary", json={"ingredients": ["Aqua"]}).status_code == 422
    assert client.post("/api/summary", json={"ingredients": ["Aqua"], "category": "Nieistniejąca"}).status_code == 422
    assert client.post("/api/summary", json={"ingredients": [], "is_leave_on": True}).status_code == 422
