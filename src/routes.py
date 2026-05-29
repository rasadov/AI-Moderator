from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from src.dependencies import get_audit_repo, get_moderation_service
from src.models.audit import AuditDetail, AuditSummary
from src.models.input import Tenant
from src.repositories.audit_repository import AuditRepository
from src.services.moderation_service import ModerationService

router = APIRouter(prefix="/api/v1", tags=["moderation"])


@router.post("/tenant")
async def ingest_tenant(
    tenant: Tenant,
    background_tasks: BackgroundTasks,
    moderation: ModerationService = Depends(get_moderation_service),
) -> dict:
    queued = moderation.enqueue_tenant(tenant)
    background_tasks.add_task(moderation.process_queue, queued)
    return {
        "queued": len(queued),
        "audit_ids": [item[0] for item in queued],
    }


@router.get("/audits", response_model=list[AuditSummary])
async def list_audits(
    repo: AuditRepository = Depends(get_audit_repo),
) -> list[AuditSummary]:
    return repo.list_recent()


@router.get("/audits/{audit_id}", response_model=AuditDetail)
async def get_audit(
    audit_id: int,
    repo: AuditRepository = Depends(get_audit_repo),
) -> AuditDetail:
    audit = repo.get(audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit
