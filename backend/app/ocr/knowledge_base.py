"""
Baza składników z Supabase w pamięci + cache parsera.

Tabela `ingredients` ma ok. 30 tysięcy nazw, więc nie można jej wczytywać przy każdym zapytaniu.
Parser (razem z bazą) budujemy raz i trzymamy w pamięci, a po KB_TTL_SECONDS odświeżamy,
żeby zmiany w bazie (np. nowe aliasy od Oliwii) były widoczne bez restartu serwera.
"""
import logging
import threading
import time

import psycopg

from app.config import get_database_url
from app.db import CONNECT_TIMEOUT_SECONDS
from app.ocr.inci_parser import INCIParser

logger = logging.getLogger(__name__)

KB_TTL_SECONDS = 600


class KnowledgeBaseUnavailable(Exception):
    """Nie udało się wczytać bazy składników (brak połączenia, brak .env, pusta baza)."""


def load_knowledge_base(connection: psycopg.Connection) -> dict[str, dict]:
    """
    Zwraca słownik {NAZWA WIELKIMI LITERAMI: {"ingredient_id": id, "inci_name": nazwa INCI z bazy}}.
    Kluczami są nazwy INCI i aliasy z tabeli ingredient_aliases. Alias wskazuje na swój
    składnik, a nazwa INCI ma pierwszeństwo, gdy alias i nazwa są takie same.
    """
    ingredient_rows = connection.execute("SELECT id, inci_name FROM ingredients").fetchall()
    knowledge_base = {}
    inci_name_by_id = {}
    for ingredient_id, inci_name in ingredient_rows:
        inci_name_by_id[ingredient_id] = inci_name
        knowledge_base[inci_name.upper()] = {"ingredient_id": ingredient_id, "inci_name": inci_name}

    alias_rows = connection.execute("SELECT ingredient_id, alias FROM ingredient_aliases").fetchall()
    for ingredient_id, alias in alias_rows:
        inci_name = inci_name_by_id.get(ingredient_id)
        if inci_name is not None:
            knowledge_base.setdefault(alias.upper(), {"ingredient_id": ingredient_id, "inci_name": inci_name})
    return knowledge_base


def _build_parser() -> INCIParser:
    try:
        with psycopg.connect(get_database_url(), connect_timeout=CONNECT_TIMEOUT_SECONDS) as connection:
            knowledge_base = load_knowledge_base(connection)
    except RuntimeError as error:  # brak DATABASE_URL
        raise KnowledgeBaseUnavailable(str(error)) from error
    except psycopg.Error as error:
        raise KnowledgeBaseUnavailable("Nie można wczytać bazy składników (baza niedostępna)") from error
    if not knowledge_base:
        raise KnowledgeBaseUnavailable("Baza składników jest pusta")
    logger.info("Wczytano %d nazw składników z bazy", len(knowledge_base))
    return INCIParser(knowledge_base)


_lock = threading.Lock()
_parser: INCIParser | None = None
_loaded_at = 0.0


def get_parser() -> INCIParser:
    """Parser z bazą w pamięci. Gdy odświeżenie się nie uda, używamy poprzedniej wersji."""
    global _parser, _loaded_at
    with _lock:
        expired = time.monotonic() - _loaded_at > KB_TTL_SECONDS
        if _parser is None or expired:
            try:
                _parser = _build_parser()
                _loaded_at = time.monotonic()
            except KnowledgeBaseUnavailable:
                if _parser is None:
                    raise
                logger.warning("Odświeżenie bazy składników nie powiodło się, używam wersji z pamięci")
        return _parser


def reset_parser_cache() -> None:
    """Czyści cache (do testów albo gdy po zmianie w bazie nie chcesz czekać na odświeżenie)."""
    global _parser, _loaded_at
    with _lock:
        _parser = None
        _loaded_at = 0.0