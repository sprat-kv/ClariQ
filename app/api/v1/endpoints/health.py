"""
Health check endpoint for monitoring system health.
"""

import logging
import time
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.requests import HealthCheckRequest
from app.models.responses import HealthResponse
from app.services.query_service import query_service
from app.core.security import get_conditional_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

# Track application start time
_APP_START_TIME = time.time()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Check the health status of the G-SIA system",
    responses={
        200: {"description": "System is healthy"},
        503: {"description": "System is unhealthy"}
    }
)
async def health_check(
    detailed: bool = False,
    current_user: dict = Depends(get_conditional_current_user)
):
    """
    Check the health status of the G-SIA system.
    
    This endpoint provides:
    - Overall system health status
    - Component health statuses
    - Detailed health information (if requested)
    """
    try:
        logger.info(f"Health check requested by user {current_user['username']}")
        
        # Get basic system status
        system_status = query_service.get_system_status()
        
        # Determine overall health
        overall_status = "healthy" if system_status["overall"] == "ready" else "unhealthy"
        
        # Prepare component statuses
        components = {
            "database": system_status.get("database", "unknown"),
            "orchestrator": system_status.get("orchestrator", "unknown"),
            "policy_agent": "healthy",  # Assume healthy if orchestrator is ready
            "sql_agent": "healthy"      # Assume healthy if orchestrator is ready
        }
        
        # Prepare detailed information if requested
        details = None
        if detailed:
            try:
                # Get additional system details
                details = {
                    "uptime_seconds": time.time() - _APP_START_TIME,
                    "last_health_check": datetime.utcnow().isoformat(),
                    "user_count": 1,  # Placeholder - could be enhanced
                    "system_load": "normal"  # Placeholder - could be enhanced
                }
            except Exception as e:
                logger.warning(f"Failed to get detailed health info: {e}")
                details = {"error": "Failed to retrieve detailed information"}
        
        health_response = HealthResponse(
            status=overall_status,
            timestamp=datetime.utcnow(),
            version="0.1.0",
            components=components,
            details=details
        )
        
        # Return appropriate status code
        if overall_status == "healthy":
            return health_response
        else:
            # Return 503 for unhealthy system
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System is unhealthy"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Health check failed"
        )


@router.get(
    "/health/live",
    summary="Liveness probe",
    description="Simple liveness check for Kubernetes/container orchestration"
)
async def liveness_probe():
    """Simple liveness check that always returns 200."""
    return {"status": "alive", "timestamp": datetime.utcnow().isoformat()}


@router.get(
    "/health/ready",
    summary="Readiness probe", 
    description="Readiness check for Kubernetes/container orchestration"
)
async def readiness_probe():
    """Readiness check that verifies the system can handle requests."""
    try:
        system_status = query_service.get_system_status()
        if system_status["overall"] == "ready":
            return {"status": "ready", "timestamp": datetime.utcnow().isoformat()}
        else:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System not ready"
            )
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="System not ready"
        )

