"""
API V1 Router
=============

Main router for API v1 endpoints.
"""

from fastapi import APIRouter
from .endpoints import calls, health, media, realtime
from .realtime import realtime_router as gpt4o_realtime_router

# Create v1 router
v1_router = APIRouter(prefix="/api/v1")

# Include endpoint routers with specific tags for better organization
# see the api/swagger_docs.py for the swagger tags configuration
v1_router.include_router(health.router, tags=["health"])
v1_router.include_router(calls.router, prefix="/calls", tags=["Call Management"])
v1_router.include_router(
    media.router, prefix="/media", tags=["ACS Media Session", "WebSocket"]
)
v1_router.include_router(
    realtime.router, prefix="/realtime", tags=["Real-time Communication", "WebSocket"]
)

# Include new GPT-4o Realtime API router with different prefix
v1_router.include_router(
    gpt4o_realtime_router, prefix="/gpt4o", tags=["GPT-4o Realtime API", "WebSocket"]
)
