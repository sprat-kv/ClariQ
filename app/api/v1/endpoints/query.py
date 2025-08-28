"""
Query endpoint for processing user queries through the G-SIA workflow.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from slowapi.util import get_remote_address
from slowapi import Limiter

from app.models.requests import QueryRequest
from app.models.responses import QueryResponse
from app.services.query_service import query_service
from app.core.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.post(
    "/query",
    response_model=QueryResponse,
    summary="Process a user query",
    description="Process a natural language query through the G-SIA compliance workflow",
    responses={
        200: {"description": "Query processed successfully"},
        400: {"description": "Bad request"},
        401: {"description": "Unauthorized"},
        422: {"description": "Query processing failed"},
        429: {"description": "Rate limit exceeded"},
        500: {"description": "Internal server error"}
    }
)
@limiter.limit("100/minute")
async def process_query(
    request: QueryRequest,
    current_user: dict = Depends(get_current_user),
    limiter: Limiter = Depends(lambda: limiter)
):
    """
    Process a user query through the G-SIA compliance workflow.
    
    This endpoint:
    1. Validates the query against compliance policies
    2. Processes the query through the appropriate agents
    3. Returns results with compliance information
    4. Logs all interactions for audit purposes
    """
    try:
        logger.info(f"Processing query from user {current_user['username']}: {request.query}")
        
        # Process the query through the service
        result = await query_service.process_query(
            query=request.query,
            context=request.context,
            metadata=request.metadata,
            user=current_user
        )
        
        logger.info(f"Query processed successfully for user {current_user['username']}")
        return result
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your query"
        )


@router.get(
    "/query/status",
    summary="Get query processing status",
    description="Get the current status of query processing system"
)
async def get_query_status(current_user: dict = Depends(get_current_user)):
    """Get the current status of the query processing system."""
    try:
        status_info = query_service.get_system_status()
        return {
            "status": "success",
            "data": status_info,
            "user": current_user["username"]
        }
    except Exception as e:
        logger.error(f"Failed to get query status: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get system status"
        )

