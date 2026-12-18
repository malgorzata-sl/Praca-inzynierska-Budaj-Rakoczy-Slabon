from app import llm_summary

INGREDIENTS = [
    {"name": "Aqua", "role": "Rozpuszczalnik", "description": None, "level": "safe", "matched": True},
    {"name": "Parfum", "role": "Zapach", "description": "Może uczulać.", "level": "caution", "matched": True},
    {"name": "XYZ", "role": None, "description": None, "level": "unknown", "matched": False},
]


def test_build_prompt_contains_category_and_ingredients():
    prompt = llm_summary.build_prompt("Dezodorant", INGREDIENTS)
    assert "Dezodorant" in prompt
    assert "Aqua" in prompt
    assert "z ostrożnością" in prompt
    assert "brak danych" in prompt


def test_fallback_summary_counts_ingredients():
    text = llm_summary.fallback_summary(INGREDIENTS)
    assert "3 składników" in text
    assert "1 bezpiecznych" in text


def test_generate_summary_uses_fallback_when_model_fails(monkeypatch):
    def broken_model(prompt):
        raise RuntimeError("error")

    monkeypatch.setattr(llm_summary, "_call_model", broken_model)
    text = llm_summary.generate_summary("Krem", INGREDIENTS)
    assert text.startswith("Przeanalizowano")


def test_generate_summary_returns_model_text(monkeypatch):
    def fake_model(prompt):
        return "Tekst od modelu"

    monkeypatch.setattr(llm_summary, "_call_model", fake_model)
    text = llm_summary.generate_summary("Krem", INGREDIENTS)
    assert text == "Tekst od modelu"