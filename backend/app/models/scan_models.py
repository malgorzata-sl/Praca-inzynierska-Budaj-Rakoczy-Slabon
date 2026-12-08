from typing import Literal

from pydantic import BaseModel, Field

MatchType = Literal["exact", "fuzzy", "unknown"]


class MatchedIngredient(BaseModel):
    """Składnik z etykiety po dopasowaniu do bazy (odpowiedź /api/ocr i /api/match)."""

    detected: str
    matched_inci: str | None
    match_type: MatchType
    confidence: float | None


class IngredientsResponse(BaseModel):
    ingredients: list[MatchedIngredient]
    matched_count: int
    total_count: int


class OcrResponse(IngredientsResponse):
    recognition_percent: float
    text: str


class MatchRequest(BaseModel):
    text: str


class AnalyzeIngredient(BaseModel):
    """Składnik wysyłany do /api/analyze: najlepiej dokładnie to, co front dostał z /api/ocr lub /api/match."""

    detected: str
    matched_inci: str | None = None
    match_type: MatchType = "unknown"
    confidence: float | None = None


class AnalyzeRequest(BaseModel):
    # Dopuszczamy też same nazwy (string). Takie składniki parser dopasowuje jeszcze raz po stronie serwera.
    ingredients: list[AnalyzeIngredient | str] = Field(min_length=1)
    # Podaj category (nazwa z product_categories) albo is_leave_on. Gdy są oba, wygrywa is_leave_on.
    category: str | None = None
    is_leave_on: bool | None = None
    # Pewność OCR z kroku 1 (0-100), jeśli składniki pochodzą ze zdjęcia. Przy samym tekście: None.
    recognition_percent: float | None = Field(default=None, ge=0, le=100)


class ReportIngredient(BaseModel):
    """Kształt zgodny z sampleReport.js na froncie."""

    name: str
    namePl: str | None
    role: str | None
    description: str | None
    level: Literal["safe", "caution", "harmful", "unknown"]
    active: bool
    labelName: str
    matched: bool


class ReportCounts(BaseModel):
    green: int
    yellow: int
    orange: int
    unknown: int


class ReportResponse(BaseModel):
    score: int | None
    scoreLabel: str | None
    confidence: float
    summary: str | None
    counts: ReportCounts
    ingredients: list[ReportIngredient]


class CategoryResponse(BaseModel):
    name: str
    is_leave_on: bool