from fastapi import APIRouter

from resume_agent_api.schemas.health import HealthResponse
from resume_agent_api.services.health import HealthService

health_router = APIRouter(tags=["health"])
_health_service = HealthService()


@health_router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return _health_service.get_status()
