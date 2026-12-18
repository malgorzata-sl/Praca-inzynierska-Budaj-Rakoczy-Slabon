from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.llm_summary import generate_summary

router = APIRouter(prefix="/api")


class SummaryIngredient(BaseModel):
    name: str
    role: str | None = None
    description: str | None = None
    level: Literal["safe", "caution", "harmful", "unknown"] = "unknown"
    matched: bool = True


class SummaryRequest(BaseModel):
    category: str | None = None
    ingredients: list[SummaryIngredient] = Field(min_length=1, max_length=100)


class SummaryResponse(BaseModel):
    summary: str


@router.post("/summary")
def create_summary(request: SummaryRequest) -> SummaryResponse:
    """Podsumowanie raportu napisane przez model językowy"""
    ingredients = [ingredient.model_dump() for ingredient in request.ingredients]
    return SummaryResponse(summary=generate_summary(request.category, ingredients))