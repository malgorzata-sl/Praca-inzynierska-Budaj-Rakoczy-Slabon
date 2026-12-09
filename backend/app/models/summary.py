from pydantic import BaseModel, Field


class SummaryRequest(BaseModel):
    ingredients: list[str] = Field(min_length=1)
    category: str | None = None
    is_leave_on: bool | None = None


class SummaryResponse(BaseModel):
    summary: str
