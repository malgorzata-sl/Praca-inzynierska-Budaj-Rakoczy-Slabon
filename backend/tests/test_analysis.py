import os

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not set in backend/.env")

client = TestClient(app)


def analyze(ingredients, is_leave_on=True):
    response = client.post("/analysis", json={"ingredients": ingredients, "is_leave_on": is_leave_on})
    assert response.status_code == 200
    return response.json()


def test_analysis_returns_colors_and_functions():
    aqua, glycerin, parfum, unknown = analyze(["Aqua (Water)", "Glycerin", "Parfum", "Xyzol"])["ingredients"]

    assert aqua["label_name"] == "Aqua (Water)"
    assert aqua["inci"] == "AQUA"
    assert glycerin["color"] == "green"
    assert "Humectant" in glycerin["functions"]
    assert glycerin["reason"] is None
    assert parfum["color"] == "orange"
    assert parfum["reason"]
    assert unknown == {
        "label_name": "Xyzol",
        "inci": None,
        "matched": False,
        "functions": [],
        "color": "grey",
        "reason": None,
    }


def test_analysis_uses_milder_colors_for_rinse_off_product():
    parfum, phenoxyethanol = analyze(["Parfum", "Phenoxyethanol"], is_leave_on=False)["ingredients"]

    assert parfum["color"] == "yellow"
    assert phenoxyethanol["color"] == "green"


def test_analysis_recognizes_alias():
    fragrance = analyze(["Fragrance"])["ingredients"][0]

    assert fragrance["inci"] == "PARFUM"
    assert fragrance["color"] == "orange"


def test_analysis_of_empty_list():
    assert analyze([]) == {"ingredients": []}


def test_analysis_rejects_request_without_product_type():
    response = client.post("/analysis", json={"ingredients": ["Glycerin"]})

    assert response.status_code == 422
