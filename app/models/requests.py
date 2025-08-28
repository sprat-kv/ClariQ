"""
Request models for the G-SIA API.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    
    query: str = Field(..., description="User's natural language query", min_length=1, max_length=1000)
    context: Optional[str] = Field(None, description="Additional context for the query")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "How many patients with diabetes are there?",
                "context": "For compliance reporting purposes",
                "metadata": {"source": "web_interface", "priority": "normal"}
            }
        }


class LoginRequest(BaseModel):
    """Request model for authentication."""
    
    username: str = Field(..., description="Username")
    password: str = Field(..., description="Password")
    
    class Config:
        json_schema_extra = {
            "example": {
                "username": "testuser",
                "password": "testpassword123"
            }
        }


class HealthCheckRequest(BaseModel):
    """Request model for health check endpoint."""
    
    detailed: bool = Field(False, description="Whether to include detailed health information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "detailed": True
            }
        }
