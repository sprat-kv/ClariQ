"""
API v1 router configuration.
"""

from fastapi import APIRouter
from app.api.v1.endpoints import query, health, status
try:
    from app.api.v1.endpoints import session
except ImportError:
    # Mock session router for testing
    from fastapi import APIRouter
    session = APIRouter()

# Create the main v1 router
api_v1_router = APIRouter(prefix="/api/v1")

# Include all endpoint routers
api_v1_router.include_router(query.router, tags=["query"])
api_v1_router.include_router(health.router, tags=["health"])
api_v1_router.include_router(status.router, tags=["status"])
api_v1_router.include_router(session.router, prefix="/session", tags=["session"])
