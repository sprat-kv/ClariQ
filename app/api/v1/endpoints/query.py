"""
Query endpoint for processing user queries through the G-SIA workflow.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from app.models.requests import QueryRequest
from app.models.responses import QueryResponse
from app.models.session import SessionQuery
from app.services.query_service import query_service
try:
    from app.services.session_service import session_service
except ImportError:
    # Mock session service for testing
    class MockSessionService:
        async def get_session(self, session_id):
            return None
        async def increment_query_count(self, session_id):
            pass
    session_service = MockSessionService()
from app.core.security import get_conditional_current_user

logger = logging.getLogger(__name__)

router = APIRouter()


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
async def process_query(
    request: QueryRequest,
    current_user: dict = Depends(get_conditional_current_user)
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


@router.post(
    "/{session_id}/query",
    response_model=QueryResponse,
    summary="Process a query within a session",
    description="Process a natural language query within a specific session context",
    responses={
        200: {"description": "Query processed successfully"},
        400: {"description": "Bad request"},
        401: {"description": "Unauthorized"},
        404: {"description": "Session not found"},
        422: {"description": "Query processing failed"},
        429: {"description": "Rate limit exceeded"},
        500: {"description": "Internal server error"}
    }
)
async def process_query_with_session(
    session_id: str,
    request: SessionQuery,
    current_user: dict = Depends(get_conditional_current_user)
):
    """
    Process a query within a session context.
    
    This endpoint:
    1. Validates the session belongs to the user
    2. Processes the query through the G-SIA workflow
    3. Updates session query count
    4. Returns results with compliance information
    """
    try:
        # Validate session
        session = await session_service.get_session(session_id)
        if not session or session.user_id != current_user["username"]:
            raise HTTPException(status_code=404, detail="Invalid session")
        
        logger.info(f"Processing session query from user {current_user['username']} in session {session_id}: {request.query}")
        
        # Process the query through the service
        result = await query_service.process_query(
            query=request.query,
            context=request.context,
            metadata=request.metadata,
            user=current_user
        )
        
        # Update session query count
        await session_service.increment_query_count(session_id)
        
        logger.info(f"Session query processed successfully for user {current_user['username']} in session {session_id}")
        return result
        
    except HTTPException:
        # Re-raise HTTP exceptions
        raise
    except Exception as e:
        logger.error(f"Unexpected error processing session query: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while processing your query"
        )


@router.get(
    "/query/status",
    summary="Get query processing status",
    description="Get the current status of query processing system"
)
async def get_query_status(current_user: dict = Depends(get_conditional_current_user)):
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

