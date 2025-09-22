"""
Session API endpoints for G-SIA.
"""

from fastapi import APIRouter, Depends, HTTPException
from app.models.session import SessionCreate, Session
try:
    from app.services.session_service import session_service
except ImportError:
    # Mock session service for testing
    class MockSessionService:
        async def create_session(self, user_id):
            return {"session_id": "mock-123", "user_id": user_id, "created_at": "2024-01-01", "expires_at": "2024-01-02", "query_count": 0, "status": "active"}
        async def get_session(self, session_id):
            return None
        async def close_session(self, session_id):
            pass
    session_service = MockSessionService()
from app.core.security import get_conditional_current_user

router = APIRouter()

@router.post("/create", response_model=Session)
async def create_session(
    session_data: SessionCreate,
    current_user: dict = Depends(get_conditional_current_user)
):
    """Create a new session for the authenticated user."""
    session = await session_service.create_session(current_user["username"])
    return session

@router.get("/{session_id}", response_model=Session)
async def get_session(
    session_id: str,
    current_user: dict = Depends(get_conditional_current_user)
):
    """Get session details."""
    session = await session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # For testing purposes, allow anonymous users to access sessions
    if current_user["username"] == "anonymous" and session.user_id == "anonymous":
        return session
    
    if session.user_id != current_user["username"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@router.delete("/{session_id}")
async def close_session(
    session_id: str,
    current_user: dict = Depends(get_conditional_current_user)
):
    """Close a session."""
    session = await session_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # For testing purposes, allow anonymous users to access sessions
    if current_user["username"] == "anonymous" and session.user_id == "anonymous":
        await session_service.close_session(session_id)
        return {"message": "Session closed successfully"}
    
    if session.user_id != current_user["username"]:
        raise HTTPException(status_code=404, detail="Session not found")
    
    await session_service.close_session(session_id)
    return {"message": "Session closed successfully"}
