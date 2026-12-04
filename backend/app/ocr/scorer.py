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


def evaluate_product(matched_results: list[dict], ocr_confidence: float) -> dict:
    if not matched_results:
        return {
            "product_score": 0,
            "analysis_accuracy": 0.0,
            "counts": {"green": 0, "yellow": 0, "orange": 0, "unknown": 0},
            "ingredients_scored": [],
        }

    counts = {"green": 0, "yellow": 0, "orange": 0, "unknown": 0}
    weighted_score_sum = 0.0
    total_position_weight = 0.0
    match_quality_sum = 0.0
    ingredients_scored = []

    for idx, item in enumerate(matched_results):
        match_type = item.get("match_type", "unknown")
        match_quality_sum += MATCH_WEIGHTS.get(match_type, 0.0)

        info = item.get("info")
        color = info.get("color") if isinstance(info, dict) else None

        if color in COLOR_SCORES:
            counts[color] += 1
            ing_points = COLOR_SCORES[color]
            pos_weight = 1.0 / (1.0 + 0.12 * idx)
            weighted_score_sum += ing_points * pos_weight
            total_position_weight += pos_weight
        else:
            counts["unknown"] += 1
            ing_points = None

        ingredients_scored.append({
            **item,
            "color": color,
            "points": ing_points,
        })

    if total_position_weight > 0:
        raw_score = weighted_score_sum / total_position_weight
        product_score = max(0, min(100, round(raw_score)))
    else:
        product_score = 0

    db_match_ratio = match_quality_sum / len(matched_results)
    analysis_accuracy = round((0.4 * ocr_confidence + 0.6 * db_match_ratio) * 100, 1)

    return {
        "product_score": product_score,
        "analysis_accuracy": analysis_accuracy,
        "counts": counts,
        "ingredients_scored": ingredients_scored,
    }