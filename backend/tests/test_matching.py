import pytest

from app.matching import (
    build_name_index,
    candidate_names,
    find_ingredient,
    match_ingredients,
    normalize_name,
    recognition_percent,
)

NAME_INDEX = build_name_index([
    "AQUA",
    "WATER",
    "PARFUM",
    "GLYCERIN",
    "CAPRYLIC/CAPRIC TRIGLYCERIDE",
    "ALCOHOL DENAT.",
    "CI 77891",
    "BIS(1,4-PHENYLENEDIAMINE)-BENZOQUINONE",
    "HELIANTHUS ANNUUS SEED OIL",
    "BUTYROSPERMUM PARKII BUTTER",
])


def test_normalize_name_unifies_case_spaces_slashes_and_final_dot():
    assert normalize_name("  Caprylic / Capric   Triglyceride. ") == "CAPRYLIC/CAPRIC TRIGLYCERIDE"


def test_candidate_names_are_checked_in_order():
    assert candidate_names("Water/Aqua (Eau)") == ["WATER/AQUA (EAU)", "WATER/AQUA", "EAU", "WATER", "AQUA"]


def test_candidate_names_removes_bracket_from_the_middle():
    assert candidate_names("Helianthus Annuus (Sunflower) Seed Oil") == [
        "HELIANTHUS ANNUUS (SUNFLOWER) SEED OIL",
        "HELIANTHUS ANNUUS SEED OIL",
    ]


@pytest.mark.parametrize(
    ("label_name", "expected"),
    [
        ("Glycerin", "GLYCERIN"),
        ("  glycerin ", "GLYCERIN"),
        ("Glycerin.", "GLYCERIN"),
        ("Aqua (Water)", "AQUA"),
        ("Fragrance (Parfum)", "PARFUM"),
        ("Eau/Water/Aqua", "WATER"),
        ("Eau / Aqua", "AQUA"),
        ("Caprylic / Capric Triglyceride", "CAPRYLIC/CAPRIC TRIGLYCERIDE"),
        ("Alcohol Denat.", "ALCOHOL DENAT."),
        ("Alcohol Denat", "ALCOHOL DENAT."),
        ("CI  77891", "CI 77891"),
        ("Bis(1,4-Phenylenediamine)-Benzoquinone", "BIS(1,4-PHENYLENEDIAMINE)-BENZOQUINONE"),
        ("Helianthus Annuus (Sunflower) Seed Oil", "HELIANTHUS ANNUUS SEED OIL"),
        ("BUTYROSPERMUM PARKII (SHEA) BUTTER", "BUTYROSPERMUM PARKII BUTTER"),
    ],
)
def test_find_ingredient_recognizes_label_name(label_name, expected):
    assert find_ingredient(label_name, NAME_INDEX) == expected


@pytest.mark.parametrize("label_name", ["Xyzol", "Fragrance", "Perfume (Fragrance)", ""])
def test_find_ingredient_returns_none_for_unknown_name(label_name):
    assert find_ingredient(label_name, NAME_INDEX) is None


def test_match_ingredients_keeps_label_names_and_order():
    assert match_ingredients(["Aqua (Water)", "Xyzol", "Glycerin"], NAME_INDEX) == [
        ("Aqua (Water)", "AQUA"),
        ("Xyzol", None),
        ("Glycerin", "GLYCERIN"),
    ]


def test_recognition_percent_counts_matched_names():
    matches = [("Aqua", "AQUA"), ("Xyzol", None), ("Glycerin", "GLYCERIN")]

    assert recognition_percent(matches) == 67


def test_recognition_percent_is_zero_for_empty_list():
    assert recognition_percent([]) == 0
