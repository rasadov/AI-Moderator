import json
import sqlite3
from datetime import UTC, datetime

from src.models.audit import AuditDetail, AuditStatus, AuditSummary, Decision


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _parse_dt(value: str) -> datetime:
    return datetime.fromisoformat(value)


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
        scores: dict[str, int],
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
                json.dumps(scores),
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
                   rationale, created_at, updated_at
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
        scores = json.loads(row["scores_json"]) if row["scores_json"] else None
        return AuditDetail(
            id=row["id"],
            tenant_id=row["tenant_id"],
            story_id=row["story_id"],
            status=AuditStatus(row["status"]),
            decision=Decision(row["decision"]) if row["decision"] else None,
            overall_score=row["overall_score"],
            scores_json=scores,
            rationale=row["rationale"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
        )

    def _row_to_summary(self, row: sqlite3.Row) -> AuditSummary:
        return AuditSummary(
            id=row["id"],
            tenant_id=row["tenant_id"],
            story_id=row["story_id"],
            status=AuditStatus(row["status"]),
            decision=Decision(row["decision"]) if row["decision"] else None,
            overall_score=row["overall_score"],
            rationale=row["rationale"],
            created_at=_parse_dt(row["created_at"]),
            updated_at=_parse_dt(row["updated_at"]),
        )
