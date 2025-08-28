"""
Response models for the G-SIA API.
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List, Union
from datetime import datetime


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    
    success: bool = Field(..., description="Whether the query was successful")
    query: str = Field(..., description="Original user query")
    result: Optional[Dict[str, Any]] = Field(None, description="Query results")
    compliance_status: str = Field(..., description="Compliance status (ALLOWED/REWRITTEN/BLOCKED)")
    policy_reasoning: Optional[str] = Field(None, description="Policy reasoning for the decision")
    workflow_id: str = Field(..., description="Unique workflow identifier")
    processing_time: float = Field(..., description="Total processing time in seconds")
    timestamp: datetime = Field(..., description="Response timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "query": "How many patients with diabetes are there?",
                "result": {
                    "count": 156,
                    "data": [{"condition": "diabetes", "patient_count": 156}]
                },
                "compliance_status": "ALLOWED",
                "policy_reasoning": "Query requests aggregated data without PII, compliant with HIPAA regulations.",
                "workflow_id": "uuid-12345",
                "processing_time": 2.34,
                "timestamp": "2024-01-15T10:30:00Z"
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response model."""
    
    error: Dict[str, Any] = Field(..., description="Error details")
    timestamp: datetime = Field(..., description="Error timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": {
                    "type": "COMPLIANCE_VIOLATION",
                    "message": "Query violates HIPAA privacy regulations",
                    "status_code": 403,
                    "compliance_info": {
                        "policy_reason": "Direct access to patient identifiers not allowed",
                        "regulation": "HIPAA",
                        "blocked": True
                    }
                },
                "timestamp": "2024-01-15T10:30:00Z"
            }
        }


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    
    status: str = Field(..., description="Overall health status")
    timestamp: datetime = Field(..., description="Health check timestamp")
    version: str = Field(..., description="API version")
    components: Dict[str, str] = Field(..., description="Component health statuses")
    details: Optional[Dict[str, Any]] = Field(None, description="Detailed health information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "timestamp": "2024-01-15T10:30:00Z",
                "version": "0.1.0",
                "components": {
                    "database": "healthy",
                    "vector_store": "healthy",
                    "policy_agent": "healthy",
                    "sql_agent": "healthy"
                },
                "details": {
                    "database_connections": 5,
                    "vector_store_collections": 1,
                    "last_policy_update": "2024-01-15T09:00:00Z"
                }
            }
        }


class StatusResponse(BaseModel):
    """Response model for status endpoint."""
    
    system_status: str = Field(..., description="Overall system status")
    timestamp: datetime = Field(..., description="Status timestamp")
    version: str = Field(..., description="System version")
    uptime: float = Field(..., description="System uptime in seconds")
    active_workflows: int = Field(..., description="Number of active workflows")
    total_queries_processed: int = Field(..., description="Total queries processed")
    compliance_stats: Dict[str, int] = Field(..., description="Compliance decision statistics")
    
    class Config:
        json_schema_extra = {
            "example": {
                "system_status": "operational",
                "timestamp": "2024-01-15T10:30:00Z",
                "version": "0.1.0",
                "uptime": 86400.0,
                "active_workflows": 3,
                "total_queries_processed": 1250,
                "compliance_stats": {
                    "allowed": 980,
                    "rewritten": 245,
                    "blocked": 25
                }
            }
        }


class LoginResponse(BaseModel):
    """Response model for authentication."""
    
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(..., description="Token type (Bearer)")
    expires_in: int = Field(..., description="Token expiration time in minutes")
    user: Dict[str, Any] = Field(..., description="User information")
    
    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "token_type": "Bearer",
                "expires_in": 30,
                "user": {
                    "username": "testuser",
                    "role": "user",
                    "email": "test@example.com"
                }
            }
        }
