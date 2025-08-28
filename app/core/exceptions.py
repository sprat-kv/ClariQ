"""
Custom exception handlers for the FastAPI application.
"""

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.requests import Request
from typing import Union
import logging

logger = logging.getLogger(__name__)


class G_SIAAPIException(HTTPException):
    """Base exception for G-SIA API errors."""
    
    def __init__(
        self,
        status_code: int,
        detail: str,
        error_code: str = None,
        compliance_info: dict = None
    ):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code
        self.compliance_info = compliance_info or {}


class ComplianceViolationException(G_SIAAPIException):
    """Exception raised when a query violates compliance policies."""
    
    def __init__(self, detail: str, policy_reason: str, regulation: str):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail,
            error_code="COMPLIANCE_VIOLATION",
            compliance_info={
                "policy_reason": policy_reason,
                "regulation": regulation,
                "blocked": True
            }
        )


class QueryProcessingException(G_SIAAPIException):
    """Exception raised when query processing fails."""
    
    def __init__(self, detail: str, workflow_step: str):
        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=detail,
            error_code="QUERY_PROCESSING_ERROR",
            compliance_info={
                "workflow_step": workflow_step,
                "processing_failed": True
            }
        )


class SystemUnavailableException(G_SIAAPIException):
    """Exception raised when the system is unavailable."""
    
    def __init__(self, detail: str, component: str):
        super().__init__(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
            error_code="SYSTEM_UNAVAILABLE",
            compliance_info={
                "component": component,
                "system_status": "unavailable"
            }
        )


async def g_sia_exception_handler(request: Request, exc: G_SIAAPIException) -> JSONResponse:
    """Handle G-SIA specific exceptions."""
    logger.error(f"G-SIA API Exception: {exc.detail} (Code: {exc.error_code})")
    
    error_response = {
        "error": {
            "type": exc.error_code or "API_ERROR",
            "message": exc.detail,
            "status_code": exc.status_code,
            "compliance_info": exc.compliance_info
        }
    }
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle standard HTTP exceptions."""
    logger.error(f"HTTP Exception: {exc.detail} (Status: {exc.status_code})")
    
    error_response = {
        "error": {
            "type": "HTTP_ERROR",
            "message": exc.detail,
            "status_code": exc.status_code
        }
    }
    
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response
    )


async def validation_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle validation exceptions."""
    logger.error(f"Validation Exception: {str(exc)}")
    
    error_response = {
        "error": {
            "type": "VALIDATION_ERROR",
            "message": "Request validation failed",
            "status_code": status.HTTP_422_UNPROCESSABLE_ENTITY,
            "details": str(exc)
        }
    }
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response
    )


def setup_exception_handlers(app):
    """Setup all exception handlers."""
    app.add_exception_handler(G_SIAAPIException, g_sia_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, validation_exception_handler)
