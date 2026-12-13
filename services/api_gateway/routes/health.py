"""Public gateway liveness with the latest cached speech service status."""

from typing import Annotated

from fastapi import APIRouter, Depends

from ..dependencies import get_service_health_manager
from ..service_health import ServiceHealthManager

router = APIRouter()


@router.get("/health")
async def health(
    service_health: Annotated[ServiceHealthManager, Depends(get_service_health_manager)],
):
    return {"services": service_health.public_health_status()}
