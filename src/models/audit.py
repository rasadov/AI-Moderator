from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel


class AuditStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Decision(StrEnum):
    AUTO_PUBLISH = "auto_publish"
    MONITOR = "monitor"
    HUMAN_REVIEW = "human_review"
    BLOCK = "block"


MetadataFetchStatus = Literal["fetched", "fallback_slug", "fallback_unavailable"]
IssueSeverity = Literal["critical", "warn", "info"]


class AuditIssue(BaseModel):
    page_id: str | None = None
    dimension: str
    severity: IssueSeverity
    description: str
    metadata_fetch_status: MetadataFetchStatus | None = None


class PageFetchInfo(BaseModel):
    page_id: str
    url: str
    metadata_fetch_status: MetadataFetchStatus


class AuditSummary(BaseModel):
    id: int
    tenant_id: str
    story_id: str
    tenant_name: str | None = None
    story_title: str | None = None
    status: AuditStatus
    decision: Decision | None
    overall_score: int | None
    rationale: str | None
    created_at: datetime
    updated_at: datetime


class AuditDetail(AuditSummary):
    dimensions: dict[str, int] | None = None
    issues: list[AuditIssue] = []
    pages: list[PageFetchInfo] = []
