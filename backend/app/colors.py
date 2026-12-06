COLOR_ORDER = ("green", "yellow", "orange")
NO_DATA_COLOR = "grey"


def milder_color(color: str) -> str:
    return COLOR_ORDER[max(COLOR_ORDER.index(color) - 1, 0)]


def ingredient_color(
    functions: list[tuple[str, str, bool]],
    rule: tuple[str, str, str] | None,
    is_leave_on: bool,
) -> tuple[str, str | None]:
    if rule is not None:
        color_leave_on, color_rinse_off, reason = rule
        return (color_leave_on if is_leave_on else color_rinse_off), reason
    if not functions:
        return NO_DATA_COLOR, None
    function_name, color, _ = max(functions, key=lambda function: COLOR_ORDER.index(function[1]))
    if color == "yellow" and any(is_care for _, _, is_care in functions):
        color = "green"
    if not is_leave_on:
        color = milder_color(color)
    return color, (None if color == "green" else function_name)
