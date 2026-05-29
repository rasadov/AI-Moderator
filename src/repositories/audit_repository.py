import json
import sqlite3
from datetime import UTC, datetime
from typing import Any

from src.models.audit import (
    AuditDetail,
    AuditIssue,
    AuditStatus,
    AuditSummary,
    Decision,
    PageFetchInfo,
)


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _parse_result_blob(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    data = json.loads(raw)
    if "dimensions" in data:
        return data
    return {
        "dimensions": data,
        "issues": [],
        "pages": [],
        "story_title": None,
        "tenant_name": None,
    }


class AuditRepository:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def create(self, tenant_id: str, story_id: str) -> int:
        now = _now()
        cur = self._conn.execute(
            """
            INSERT INTO audits (tenant_id, story_id, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (tenant_id, story_id, AuditStatus.PENDING, now, now),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def update_status(self, audit_id: int, status: AuditStatus) -> None:
        self._conn.execute(
            "UPDATE audits SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now(), audit_id),
        )
        self._conn.commit()

    def complete(
        self,
        audit_id: int,
        decision: Decision,
        overall_score: int,
        result: dict[str, Any],
        rationale: str,
    ) -> None:
        self._conn.execute(
            """
            UPDATE audits
            SET status = ?, decision = ?, overall_score = ?,
                scores_json = ?, rationale = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                AuditStatus.COMPLETED,
                decision,
                overall_score,
                json.dumps(result),
                rationale,
                _now(),
                audit_id,
            ),
        )
        self._conn.commit()

    def fail(self, audit_id: int, rationale: str) -> None:
        message = rationale[:500] if len(rationale) > 500 else rationale
        self._conn.execute(
            """
            UPDATE audits
            SET status = ?, rationale = ?, updated_at = ?
            WHERE id = ?
            """,
            (AuditStatus.FAILED, message, _now(), audit_id),
        )
        self._conn.commit()

    def list_recent(self, limit: int = 50) -> list[AuditSummary]:
        rows = self._conn.execute(
            """
            SELECT id, tenant_id, story_id, status, decision, overall_score,
                   scores_json, rationale, created_at, updated_at
            FROM audits
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [self._row_to_summary(row) for row in rows]

    def get(self, audit_id: int) -> AuditDetail | None:
        row = self._conn.execute(
            """
            SELECT id, tenant_id, story_id, status, decision, overall_score,
                   scores_json, rationale, created_at, updated_at
            FROM audits WHERE id = ?
            """,
            (audit_id,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_detail(row)

    def _row_to_summary(self, row: sqlite3.Row) -> AuditSummary:
        blob = _parse_result_blob(row["scores_json"])
        return AuditSummary(
            id=row["id"],
            tenant_id=row["tenant_id"],
            story_id=row["story_id"],
            tenant_name=blob.get("tenant_name"),
            story_title=blob.get("story_title"),
            status=AuditStatus(row["status"]),
            decision=Decision(row["decision"]) if row["decision"] else None,
            overall_score=row["overall_score"],
            rationale=row["rationale"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
        )

    def _row_to_detail(self, row: sqlite3.Row) -> AuditDetail:
        blob = _parse_result_blob(row["scores_json"])
        issues = [AuditIssue(**item) for item in blob.get("issues", [])]
        pages = [PageFetchInfo(**item) for item in blob.get("pages", [])]
        return AuditDetail(
            id=row["id"],
            tenant_id=row["tenant_id"],
            story_id=row["story_id"],
            tenant_name=blob.get("tenant_name"),
            story_title=blob.get("story_title"),
            status=AuditStatus(row["status"]),
            decision=Decision(row["decision"]) if row["decision"] else None,
            overall_score=row["overall_score"],
            rationale=row["rationale"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
            dimensions=blob.get("dimensions"),
            issues=issues,
            pages=pages,
        )
