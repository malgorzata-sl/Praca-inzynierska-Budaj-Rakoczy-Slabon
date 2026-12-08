import psycopg
from fastapi import APIRouter, Depends

from app.colors import ingredient_color
from app.db import get_connection
from app.matching import build_name_index, match_ingredients
from app.models.analysis import AnalysisRequest, AnalysisResponse, IngredientResult

router = APIRouter()


def load_ingredient_ids(connection: psycopg.Connection) -> dict[str, int]:
    rows = connection.execute("SELECT inci_name, id FROM ingredients").fetchall()
    return dict(rows)


def load_aliases(connection: psycopg.Connection) -> list[tuple[str, str]]:
    return connection.execute(
        """
        SELECT ingredient_aliases.alias, ingredients.inci_name
        FROM ingredient_aliases
        JOIN ingredients ON ingredients.id = ingredient_aliases.ingredient_id
        """
    ).fetchall()


def load_functions(connection: psycopg.Connection, ingredient_ids: list[int]) -> dict[int, list[tuple[str, str, bool]]]:
    rows = connection.execute(
        """
        SELECT ingredient_functions.ingredient_id, functions.name, functions.color, functions.is_care
        FROM ingredient_functions
        JOIN functions ON functions.id = ingredient_functions.function_id
        WHERE ingredient_functions.ingredient_id = ANY(%s)
        ORDER BY functions.name
        """,
        (ingredient_ids,),
    ).fetchall()
    functions = {}
    for ingredient_id, name, color, is_care in rows:
        functions.setdefault(ingredient_id, []).append((name, color, is_care))
    return functions


def load_rules(connection: psycopg.Connection, ingredient_ids: list[int]) -> dict[int, tuple[str, str, str]]:
    rows = connection.execute(
        """
        SELECT ingredient_id, color_leave_on, color_rinse_off, reason
        FROM ingredient_color_rules
        WHERE ingredient_id = ANY(%s)
        """,
        (ingredient_ids,),
    ).fetchall()
    return {ingredient_id: (color_leave_on, color_rinse_off, reason) for ingredient_id, color_leave_on, color_rinse_off, reason in rows}


@router.post("/analysis")
def analyze_ingredients(
    request: AnalysisRequest,
    connection: psycopg.Connection = Depends(get_connection),
) -> AnalysisResponse:
    ingredient_ids = load_ingredient_ids(connection)
    name_index = build_name_index(list(ingredient_ids), load_aliases(connection))
    matches = match_ingredients(request.ingredients, name_index)
    matched_ids = [ingredient_ids[inci_name] for _, inci_name in matches if inci_name is not None]
    functions = load_functions(connection, matched_ids)
    rules = load_rules(connection, matched_ids)

    results = []
    for label_name, inci_name in matches:
        ingredient_id = ingredient_ids.get(inci_name)
        ingredient_functions = functions.get(ingredient_id, [])
        color, reason = ingredient_color(ingredient_functions, rules.get(ingredient_id), request.is_leave_on)
        results.append(
            IngredientResult(
                label_name=label_name,
                inci=inci_name,
                matched=inci_name is not None,
                functions=[name for name, _, _ in ingredient_functions],
                color=color,
                reason=reason,
            )
        )
    return AnalysisResponse(ingredients=results)
