"""
System status endpoint for monitoring and observability.
"""

import logging
import time
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.responses import StatusResponse
from app.services.query_service import query_service
from app.core.security import get_conditional_current_user

logger = logging.getLogger(__name__)

router = APIRouter()

# Track application start time and statistics
_APP_START_TIME = time.time()
_QUERY_COUNTER = 0
_COMPLIANCE_STATS = {"allowed": 0, "rewritten": 0, "blocked": 0}


@router.get(
    "/status",
    response_model=StatusResponse,
    summary="System status",
    description="Get comprehensive system status and statistics",
    responses={
        200: {"description": "System status retrieved successfully"},
        500: {"description": "Failed to retrieve system status"}
    }
)
async def get_system_status(current_user: dict = Depends(get_conditional_current_user)):
    """
    Get comprehensive system status and statistics.
    
    This endpoint provides:
    - Overall system status
    - System uptime and version
    - Query processing statistics
    - Compliance decision statistics
    - Active workflow information
    """
    try:
        logger.info(f"System status requested by user {current_user['username']}")
        
        # Get system health status
        health_status = query_service.get_system_status()
        
        # Determine overall system status
        if health_status["overall"] == "ready":
            system_status = "operational"
        elif health_status["overall"] == "not_ready":
            system_status = "degraded"
        else:
            system_status = "unavailable"
        
        # Calculate uptime
        uptime = time.time() - _APP_START_TIME
        
        # Get active workflows (placeholder - could be enhanced)
        active_workflows = 0  # This could be enhanced to track actual active workflows
        
        # Prepare compliance statistics
        compliance_stats = _COMPLIANCE_STATS.copy()
        
        status_response = StatusResponse(
            system_status=system_status,
            timestamp=datetime.utcnow(),
            version="0.1.0",
            uptime=uptime,
            active_workflows=active_workflows,
            total_queries_processed=_QUERY_COUNTER,
            compliance_stats=compliance_stats
        )
        
        return status_response
        
    except Exception as e:
        logger.error(f"Failed to get system status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system status"
        )


@router.get(
    "/status/metrics",
    summary="System metrics",
    description="Get detailed system metrics for monitoring"
)
async def get_system_metrics(current_user: dict = Depends(get_conditional_current_user)):
    """Get detailed system metrics for monitoring and observability."""
    try:
        logger.info(f"System metrics requested by user {current_user['username']}")
        
        # Get system health status
        health_status = query_service.get_system_status()
        
        # Calculate uptime
        uptime = time.time() - _APP_START_TIME
        
        # Prepare metrics
        metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime,
            "uptime_hours": uptime / 3600,
            "uptime_days": uptime / 86400,
            "system_health": health_status,
            "query_statistics": {
                "total_queries": _QUERY_COUNTER,
                "compliance_decisions": _COMPLIANCE_STATS.copy(),
                "average_queries_per_hour": _QUERY_COUNTER / max(uptime / 3600, 1)
            },
            "performance_metrics": {
                "system_load": "normal",  # Placeholder - could be enhanced
                "memory_usage": "normal",  # Placeholder - could be enhanced
                "database_connections": "stable"  # Placeholder - could be enhanced
            }
        }
        
        return {
            "status": "success",
            "data": metrics
        }
        
    except Exception as e:
        logger.error(f"Failed to get system metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system metrics"
        )


@router.get(
    "/status/performance",
    summary="Performance metrics",
    description="Get system performance metrics"
)
async def get_performance_metrics(current_user: dict = Depends(get_conditional_current_user)):
    """Get system performance metrics."""
    try:
        logger.info(f"Performance metrics requested by user {current_user['username']}")
        
        # This could be enhanced with actual performance monitoring
        # For now, return placeholder metrics
        performance_metrics = {
            "timestamp": datetime.utcnow().isoformat(),
            "cpu_usage": "low",  # Placeholder
            "memory_usage": "normal",  # Placeholder
            "disk_usage": "low",  # Placeholder
            "network_latency": "good",  # Placeholder
            "database_performance": "optimal",  # Placeholder
            "agent_response_times": {
                "policy_agent": "fast",
                "query_rewriter": "fast", 
                "sql_agent": "fast"
            }
        }
        
        return {
            "status": "success",
            "data": performance_metrics
        }
        
    except Exception as e:
        logger.error(f"Failed to get performance metrics: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve performance metrics"
        )


# Function to update statistics (called by query service)
def update_query_statistics(compliance_status: str):
    """Update query processing statistics."""
    global _QUERY_COUNTER, _COMPLIANCE_STATS
    
    _QUERY_COUNTER += 1
    
    if compliance_status in _COMPLIANCE_STATS:
        _COMPLIANCE_STATS[compliance_status] += 1
    else:
        # Handle unknown status
        logger.warning(f"Unknown compliance status: {compliance_status}")

