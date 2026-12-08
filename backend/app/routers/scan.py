import logging

import psycopg
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.db import get_connection
from app.models.scan_models import (
    AnalyzeRequest,
    CategoryResponse,
    MatchRequest,
    IngredientsResponse,
    OcrResponse,
    ReportResponse,
)
from app.ocr import pipeline, report
from app.ocr.inci_parser import INCIParser
from app.ocr.knowledge_base import KnowledgeBaseUnavailable, get_parser

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def get_kb_parser() -> INCIParser:
    try:
        return get_parser()
    except KnowledgeBaseUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error))


@router.post("/ocr")
def ocr_label(
    file: UploadFile = File(...),
    parser: INCIParser = Depends(get_kb_parser),
) -> OcrResponse:
    """Etap 1: zdjęcie etykiety (pole formularza 'file') -> surowy tekst i rozpoznane składniki."""
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if not data:
        raise HTTPException(status_code=400, detail="Przesłany plik jest pusty")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Zdjęcie jest za duże (limit 10 MB)")
    try:
        return OcrResponse(**pipeline.read_label(data, parser))
    except ValueError as error:  # plik nie jest obrazem
        raise HTTPException(status_code=422, detail=str(error))
    except ImportError:
        logger.exception("Brak biblioteki OCR")
        raise HTTPException(status_code=503, detail="Silnik OCR nie jest dostępny na serwerze")


@router.post("/match")
def match_ingredients_text(
    request: MatchRequest,
    parser: INCIParser = Depends(get_kb_parser),
) -> IngredientsResponse:
    """Etap 1 po ręcznej edycji tekstu: sam tekst (cały, nie podzielony przez front) -> rozpoznane składniki."""
    return IngredientsResponse(**pipeline.match_text(request.text, parser))


@router.get("/categories")
def get_categories(connection: psycopg.Connection = Depends(get_connection)) -> list[CategoryResponse]:
    """Kategorie produktów z bazy (z informacją, czy produkt zostaje na skórze)."""
    return [CategoryResponse(**category) for category in report.list_categories(connection)]


@router.post("/analyze")
def analyze_product(
    request: AnalyzeRequest,
    connection: psycopg.Connection = Depends(get_connection),
    parser: INCIParser = Depends(get_kb_parser),
) -> ReportResponse:
    """Etap 3: składniki z etykiety + kategoria produktu -> kolory, ocena 0-100 i pewność analizy."""
    try:
        is_leave_on = report.resolve_leave_on(connection, request.is_leave_on, request.category)
    except report.ReportInputError as error:
        raise HTTPException(status_code=422, detail=str(error))

    items = [item if isinstance(item, str) else item.model_dump() for item in request.ingredients]
    matched = report.complete_matches(items, parser)
    ocr_confidence = None if request.recognition_percent is None else request.recognition_percent / 100
    return ReportResponse(**report.build_report(connection, matched, is_leave_on, ocr_confidence))