import psycopg
from fastapi import APIRouter, Depends, HTTPException

from app import summary
from app.db import get_connection
from app.models.summary import SummaryRequest, SummaryResponse
from app.ocr import report
from app.ocr.inci_parser import INCIParser
from app.routers.scan import get_kb_parser

router = APIRouter(prefix="/api")


@router.post("/summary")
def summarize_product(
    request: SummaryRequest,
    connection: psycopg.Connection = Depends(get_connection),
    parser: INCIParser = Depends(get_kb_parser),
) -> SummaryResponse:
    try:
        is_leave_on = report.resolve_leave_on(connection, request.is_leave_on, request.category)
    except report.ReportInputError as error:
        raise HTTPException(status_code=422, detail=str(error))

    matched = report.complete_matches(request.ingredients, parser)
    ingredients = report.build_report(connection, matched, is_leave_on)["ingredients"]
    prompt = summary.build_prompt(summary.describe_product(request.category, is_leave_on), ingredients)
    try:
        text = summary.generate_summary(prompt)
    except summary.SummaryUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error))
    return SummaryResponse(summary=text)
