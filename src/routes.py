from fastapi import APIRouter

from src.models.input import Tenant


router = APIRouter(
    prefix="/api/v1",
    tags=["moderation"],
)

@router.post("/tenant")
async def create_tenant(request: Tenant):
    ...

@router.get("/tenant/{tenant_id}")
async def get_tenant(tenant_id: str):
    ...