import re

NAME_WITH_BRACKET = re.compile(r"(.+?)\s*\((.+)\)")
BRACKET_PART = re.compile(r"\([^()]*\)")


def normalize_name(name: str) -> str:
    name = " ".join(name.upper().split())
    name = re.sub(r"\s*/\s*", "/", name)
    return name.rstrip(". ")


def build_name_index(inci_names: list[str]) -> dict[str, str]:
    return {normalize_name(inci_name): inci_name for inci_name in inci_names}


def candidate_names(label_name: str) -> list[str]:
    name = normalize_name(label_name)
    candidates = [name]
    without_brackets = normalize_name(BRACKET_PART.sub(" ", name))
    if without_brackets != name:
        candidates.append(without_brackets)
    bracket = NAME_WITH_BRACKET.fullmatch(name)
    if bracket:
        candidates.append(bracket.group(2))
    if "/" in without_brackets:
        candidates += without_brackets.split("/")
    return [normalize_name(candidate) for candidate in candidates]


def find_ingredient(label_name: str, name_index: dict[str, str]) -> str | None:
    for candidate in candidate_names(label_name):
        if candidate in name_index:
            return name_index[candidate]
    return None


def match_ingredients(label_names: list[str], name_index: dict[str, str]) -> list[tuple[str, str | None]]:
    return [(label_name, find_ingredient(label_name, name_index)) for label_name in label_names]


def recognition_percent(matches: list[tuple[str, str | None]]) -> int:
    if not matches:
        return 0
    matched = sum(1 for _, inci_name in matches if inci_name is not None)
    return round(100 * matched / len(matches))
