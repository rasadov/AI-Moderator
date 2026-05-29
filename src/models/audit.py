from datetime import datetime
from enum import StrEnum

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


class AuditSummary(BaseModel):
    id: int
    tenant_id: str
    story_id: str
    status: AuditStatus
    decision: Decision | None
    overall_score: int | None
    rationale: str | None
    created_at: datetime
    updated_at: datetime


class AuditDetail(AuditSummary):
    scores_json: dict[str, int] | None
