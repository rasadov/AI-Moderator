import sqlite3

from fastapi import Depends

from src.config import Settings, get_settings
from src.db import get_connection, init_db
from src.repositories.audit_repository import AuditRepository
from src.services.asset_service import AssetService
from src.services.decision_service import DecisionService
from src.services.moderation_service import ModerationService
from src.services.page_fetcher import PageFetcher
from src.services.scoring_service import ScoringService


_conn: sqlite3.Connection | None = None


def get_db(
    settings: Settings = Depends(get_settings),
) -> sqlite3.Connection:
    global _conn
    if _conn is None:
        init_db(settings)
        _conn = get_connection(settings)
    return _conn


def get_audit_repo(
    db: sqlite3.Connection = Depends(get_db),
) -> AuditRepository:
    return AuditRepository(db)


def get_page_fetcher(
    settings: Settings = Depends(get_settings),
) -> PageFetcher:
    return PageFetcher(settings.page_fetch_timeout_sec)


def get_asset_service(
    settings: Settings = Depends(get_settings),
) -> AssetService:
    return AssetService(settings.gemini_api_key, settings.gemini_model)


def get_scoring_service(
    settings: Settings = Depends(get_settings),
) -> ScoringService:
    return ScoringService(settings.gemini_api_key, settings.gemini_model)


def get_decision_service(
    settings: Settings = Depends(get_settings),
) -> DecisionService:
    return DecisionService(settings)


def get_moderation_service(
    repo: AuditRepository = Depends(get_audit_repo),
    page_fetcher: PageFetcher = Depends(get_page_fetcher),
    asset_service: AssetService = Depends(get_asset_service),
    scoring_service: ScoringService = Depends(get_scoring_service),
    decision_service: DecisionService = Depends(get_decision_service),
) -> ModerationService:
    return ModerationService(
        repo, page_fetcher, asset_service, scoring_service, decision_service
    )
