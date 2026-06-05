from fastapi import FastAPI

from resume_agent_api.api.v1.router import api_v1_router
from resume_agent_api.api.health import health_router

app = FastAPI(
    title="Resume Agent API",
    description="HR resume screening agent backend",
    version="0.1.0",
)

app.include_router(health_router)
app.include_router(api_v1_router, prefix="/api/v1")
