"""
FastAPI middleware for CORS, rate limiting, and logging.
"""

import time
import logging
from typing import Callable
from fastapi import Request, Response
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.core.config import get_fastapi_settings

logger = logging.getLogger(__name__)


def setup_cors_middleware(app):
    """Setup CORS middleware."""
    settings = get_fastapi_settings()
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )


def setup_rate_limiting(app):
    """Setup rate limiting middleware."""
    settings = get_fastapi_settings()
    
    # Create limiter
    limiter = Limiter(key_func=get_remote_address)
    app.state.limiter = limiter
    
    # Add rate limit exceeded handler
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    
    return limiter


async def logging_middleware(request: Request, call_next: Callable) -> Response:
    """Log all requests and responses."""
    start_time = time.time()
    
    # Log request
    logger.info(
        f"Request: {request.method} {request.url.path} "
        f"from {request.client.host if request.client else 'unknown'}"
    )
    
    # Process request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(
        f"Response: {response.status_code} "
        f"took {process_time:.4f}s for {request.method} {request.url.path}"
    )
    
    # Add timing header
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


def setup_middleware(app):
    """Setup all middleware."""
    setup_cors_middleware(app)
    limiter = setup_rate_limiting(app)
    
    # Add custom logging middleware
    app.middleware("http")(logging_middleware)
    
    return limiter
