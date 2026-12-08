"""
Testy samej oceny produktu (scorer), bez OCR, bez parsera i bez bazy.
Uruchomienie z folderu backend, przy aktywnym (.venv):
    python -m pytest tests/test_scorer.py
"""
from app.ocr import scorer
from app.ocr.scorer import evaluate_product, rating_label


def items(*colors, match_type="exact"):
    """Składniki w kolejności z etykiety; None oznacza składnik bez koloru w bazie."""
    return [{"match_type": match_type, "color": color} for color in colors]


# ------------------------------------------------------------------ skala ocen

def test_same_zielone_daja_100_a_same_pomaranczowe_0():
    assert evaluate_product(items("green", "green", "green"), 1.0)["product_score"] == 100
    assert evaluate_product(items("orange", "orange", "orange"), 1.0)["product_score"] == 0


def test_zolty_wypada_posrodku_skali():
    score = evaluate_product(items("yellow", "yellow"), 1.0)["product_score"]
    assert score == 50


def test_ocena_zawsze_miesci_sie_w_zakresie_0_100():
    for colors in (["green"] * 30, ["orange"] * 30, ["green", "orange"] * 15, ["yellow"]):
        score = evaluate_product(items(*colors), 1.0)["product_score"]
        assert 0 <= score <= 100


def test_kolejnosc_ma_znaczenie_wczesniejszy_skladnik_wazy_wiecej():
    # ten sam skład, inna kolejność: pomarańczowy na początku listy obniża ocenę mocniej
    na_poczatku = evaluate_product(items("orange", *["green"] * 9), 1.0)["product_score"]
    na_koncu = evaluate_product(items(*["green"] * 9, "orange"), 1.0)["product_score"]
    assert na_poczatku < na_koncu


# ------------------------------------------------------------------ brak danych

def test_skladniki_bez_koloru_nie_wchodza_do_oceny_ale_sa_zliczane():
    result = evaluate_product(items("green", "green", None, "grey"), 1.0)
    assert result["product_score"] == 100  # dwa zielone decydują o ocenie
    assert result["counts"] == {"green": 2, "yellow": 0, "orange": 0, "unknown": 2}


def test_bez_zadnego_koloru_nie_ma_oceny_zamiast_zera():
    for matched in (items(None, None), items("grey"), []):
        result = evaluate_product(matched, 1.0)
        assert result["product_score"] is None
        assert result["product_label"] is None


# ------------------------------------------------------------------ pewność analizy

def test_pewnosc_spada_gdy_dopasowania_sa_rozmyte_lub_nieudane():
    pewne = evaluate_product(items("green", "green"), 1.0)["analysis_accuracy"]
    rozmyte = evaluate_product(items("green", "green", match_type="fuzzy"), 1.0)["analysis_accuracy"]
    nieznane = evaluate_product(items("green", "green", match_type="unknown"), 1.0)["analysis_accuracy"]
    assert pewne == 100.0
    assert nieznane < rozmyte < pewne


def test_slaby_odczyt_ocr_obniza_pewnosc_ale_nie_ocene():
    dobry = evaluate_product(items("green", "green"), 0.99)
    slaby = evaluate_product(items("green", "green"), 0.50)
    assert slaby["analysis_accuracy"] < dobry["analysis_accuracy"]
    assert slaby["product_score"] == dobry["product_score"]  # ocena zależy od składu, nie od jakości zdjęcia


def test_tekst_wpisany_recznie_nie_ma_pewnosci_ocr():
    # ocr_confidence=None: tekst poprawiony przez użytkownika, liczy się samo dopasowanie do bazy
    assert evaluate_product(items("green"), None)["analysis_accuracy"] == 100.0
    assert evaluate_product(items("green", match_type="fuzzy"), None)["analysis_accuracy"] == 80.0


# ------------------------------------------------------------------ opis oceny

def test_opis_oceny_zmienia_sie_na_progach():
    assert [rating_label(s) for s in (100, 80)] == ["Bardzo dobry skład"] * 2
    assert [rating_label(s) for s in (79, 60)] == ["Dobry skład"] * 2
    assert [rating_label(s) for s in (59, 40)] == ["Przeciętny skład"] * 2
    assert [rating_label(s) for s in (39, 0)] == ["Słaby skład"] * 2
    assert rating_label(None) is None


def test_opis_pasuje_do_wyliczonej_oceny():
    result = evaluate_product(items("green", "green", "yellow"), 1.0)
    assert result["product_label"] == rating_label(result["product_score"])


# ------------------------------------------------------------------ kara za pomarańczowe

def test_kara_za_pomaranczowe_obniza_ocene_gdy_jest_wlaczona():
    sklad = items(*["green"] * 18, "orange", "orange")
    bez_kary = evaluate_product(sklad, 1.0)["product_score"]
    original = scorer.ORANGE_PENALTY
    try:
        scorer.ORANGE_PENALTY = 4
        z_kara = evaluate_product(sklad, 1.0)["product_score"]
    finally:
        scorer.ORANGE_PENALTY = original
    assert z_kara == bez_kary - 8  # dwa pomarańczowe po 4 punkty


# ------------------------------------------------------------------ zgodność ze starym formatem

def test_dziala_tez_ze_starym_formatem_info_color():
    stary = [{"match_type": "exact", "info": {"color": "green"}}, {"match_type": "exact", "info": None}]
    result = evaluate_product(stary, 1.0)
    assert result["product_score"] == 100 and result["counts"]["unknown"] == 1


def test_skladniki_wracaja_z_kolorem_i_punktami():
    result = evaluate_product(items("green", "orange", None), 1.0)
    assert [i["color"] for i in result["ingredients_scored"]] == ["green", "orange", None]
    assert [i["points"] for i in result["ingredients_scored"]] == [100, 0, None]