COLOR_SCORES = {
    "green": 100,
    "yellow": 50,
    "orange": 0,
}

MATCH_WEIGHTS = {
    "exact": 1.0,
    "fuzzy": 0.8,
    "unknown": 0.0,
}

# Kara odejmowana od oceny za każdy pomarańczowy składnik (0 = wyłączona).
# Bez niej jeden problematyczny składnik "rozpuszcza się" w długiej liście dobrych.
# Wartość (np. 4) do ustalenia w zespole.
ORANGE_PENALTY = 0

# Opis oceny pokazywany na froncie: (od ilu punktów, opis)
RATING_LABELS = (
    (80, "Bardzo dobry skład"),
    (60, "Dobry skład"),
    (40, "Przeciętny skład"),
    (0, "Słaby skład"),
)


def rating_label(score: int | None) -> str | None:
    if score is None:
        return None
    for threshold, label in RATING_LABELS:
        if score >= threshold:
            return label
    return RATING_LABELS[-1][1]


def _get_color(item: dict) -> str | None:
    """Kolor składnika: z pola 'color' (odpowiedź bazy/API) albo z 'info' (stary format z mikrobazy)."""
    color = item.get("color")
    if color is None:
        info = item.get("info")
        color = info.get("color") if isinstance(info, dict) else None
    return color


def evaluate_product(matched_results: list[dict], ocr_confidence: float | None = None) -> dict:
    """
    matched_results: składniki z polami 'match_type' i kolorem ('color' albo info['color']).
    ocr_confidence: pewność OCR 0-1 (None, gdy tekst był wpisany/poprawiony ręcznie).
    Gdy żaden składnik nie ma koloru, product_score to None (brak danych, a nie "0 punktów").
    """
    counts = {"green": 0, "yellow": 0, "orange": 0, "unknown": 0}

    if not matched_results:
        return {
            "product_score": None,
            "product_label": None,
            "analysis_accuracy": 0.0,
            "counts": counts,
            "ingredients_scored": [],
        }

    weighted_score_sum = 0.0
    total_position_weight = 0.0
    match_quality_sum = 0.0
    ingredients_scored = []

    for idx, item in enumerate(matched_results):
        match_quality_sum += MATCH_WEIGHTS.get(item.get("match_type", "exact"), 0.0)

        color = _get_color(item)
        if color in COLOR_SCORES:
            counts[color] += 1
            ing_points = COLOR_SCORES[color]
            pos_weight = 1.0 / (1.0 + 0.12 * idx)
            weighted_score_sum += ing_points * pos_weight
            total_position_weight += pos_weight
        else:
            # brak koloru w bazie albo kolor "grey" (brak danych)
            counts["unknown"] += 1
            color = None
            ing_points = None

        ingredients_scored.append({
            **item,
            "color": color,
            "points": ing_points,
        })

    if total_position_weight > 0:
        raw_score = weighted_score_sum / total_position_weight - ORANGE_PENALTY * counts["orange"]
        product_score = max(0, min(100, round(raw_score)))
    else:
        product_score = None

    db_match_ratio = match_quality_sum / len(matched_results)
    if ocr_confidence is None:
        analysis_accuracy = round(db_match_ratio * 100, 1)
    else:
        analysis_accuracy = round((0.4 * ocr_confidence + 0.6 * db_match_ratio) * 100, 1)

    return {
        "product_score": product_score,
        "product_label": rating_label(product_score),
        "analysis_accuracy": analysis_accuracy,
        "counts": counts,
        "ingredients_scored": ingredients_scored,
    }