from pydantic import BaseModel


class AnalysisRequest(BaseModel):
    ingredients: list[str]
    is_leave_on: bool


class IngredientResult(BaseModel):
    label_name: str
    inci: str | None
    matched: bool
    functions: list[str]
    color: str
    reason: str | None


class AnalysisResponse(BaseModel):
    recognition_percent: int
    ingredients: list[IngredientResult]
