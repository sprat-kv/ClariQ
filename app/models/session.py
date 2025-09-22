"""
Session models for G-SIA API.
"""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class SessionCreate(BaseModel):
    """Request model for creating a session."""
    user_id: str

class Session(BaseModel):
    """Session model."""
    session_id: str
    user_id: str
    created_at: datetime
    expires_at: datetime
    query_count: int = 0
    status: str = "active"

class SessionQuery(BaseModel):
    """Query model for session-based queries."""
    query: str
    context: Optional[str] = None
    metadata: Optional[dict] = None







