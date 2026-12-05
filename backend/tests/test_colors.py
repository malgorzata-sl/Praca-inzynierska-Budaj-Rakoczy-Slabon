import pytest

from app.colors import ingredient_color, milder_color

GLYCERIN = [("Denaturant", "green", False), ("Humectant", "green", True), ("Solvent", "green", False)]
PARFUM = [("Deodorant", "green", False), ("Masking", "yellow", False)]
PRESERVATIVE = [("Preservative", "yellow", False)]
PRESERVATIVE_WITH_CARE = [("Preservative", "yellow", False), ("Humectant", "green", True)]
DEPILATORY = [("Depilatory", "orange", False)]
DEPILATORY_WITH_CARE = [("Depilatory", "orange", False), ("Emollient", "green", True)]

PARFUM_RULE = ("orange", "yellow", "parfum rule")
STRONG_DETERGENT_RULE = ("orange", "orange", "detergent rule")
GREEN_RULE = ("green", "green", "green rule")


@pytest.mark.parametrize(
    ("color", "expected"),
    [("orange", "yellow"), ("yellow", "green"), ("green", "green")],
)
def test_milder_color_goes_one_level_down(color, expected):
    assert milder_color(color) == expected


def test_glycerin_in_cream_is_green():
    assert ingredient_color(GLYCERIN, None, is_leave_on=True) == ("green", None)


def test_parfum_rule_gives_orange_in_cream_and_yellow_in_shampoo():
    assert ingredient_color(PARFUM, PARFUM_RULE, is_leave_on=True) == ("orange", "parfum rule")
    assert ingredient_color(PARFUM, PARFUM_RULE, is_leave_on=False) == ("yellow", "parfum rule")


def test_strong_detergent_rule_stays_orange_in_rinse_off_product():
    assert ingredient_color([], STRONG_DETERGENT_RULE, is_leave_on=False) == ("orange", "detergent rule")


def test_rule_wins_over_functions():
    assert ingredient_color(PRESERVATIVE, GREEN_RULE, is_leave_on=True) == ("green", "green rule")


@pytest.mark.parametrize("is_leave_on", [True, False])
def test_ingredient_without_data_is_grey(is_leave_on):
    assert ingredient_color([], None, is_leave_on) == ("grey", None)


def test_preservative_is_yellow_in_cream_and_green_in_shampoo():
    assert ingredient_color(PRESERVATIVE, None, is_leave_on=True) == ("yellow", "Preservative")
    assert ingredient_color(PRESERVATIVE, None, is_leave_on=False) == ("green", None)


def test_care_function_turns_yellow_into_green():
    assert ingredient_color(PRESERVATIVE_WITH_CARE, None, is_leave_on=True) == ("green", None)


def test_worst_function_color_is_used():
    functions = [("Solvent", "green", False), ("Antioxidant", "yellow", False)]

    assert ingredient_color(functions, None, is_leave_on=True) == ("yellow", "Antioxidant")


def test_orange_function_is_not_softened_by_care_function():
    assert ingredient_color(DEPILATORY_WITH_CARE, None, is_leave_on=True) == ("orange", "Depilatory")


def test_orange_function_is_yellow_in_rinse_off_product():
    assert ingredient_color(DEPILATORY, None, is_leave_on=False) == ("yellow", "Depilatory")
