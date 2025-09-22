"""
Main FastAPI application for G-SIA.
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import get_fastapi_settings
from app.core.middleware import setup_middleware
from app.core.exceptions import setup_exception_handlers
from app.api.v1.router import api_v1_router
from app.core.security import create_test_user
try:
    from app.services.session_service import session_service
except ImportError:
    # Mock session service for testing
    class MockSessionService:
        async def cleanup_expired_sessions(self):
            pass
    session_service = MockSessionService()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting G-SIA FastAPI application...")
    
    # Create test user for development
    try:
        test_user = create_test_user()
        logger.info(f"Test user created: {test_user['username']}")
        logger.info("Use these credentials for testing:")
        logger.info(f"Username: {test_user['username']}")
        logger.info(f"Password: testpassword123")
    except Exception as e:
        logger.warning(f"Failed to create test user: {e}")
    
    # Start session cleanup job
    import asyncio
    asyncio.create_task(session_cleanup_job())
    logger.info("Session cleanup job started")
    
    logger.info("G-SIA FastAPI application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down G-SIA FastAPI application...")


async def session_cleanup_job():
    """Clean up expired sessions every hour."""
    import asyncio
    while True:
        try:
            await session_service.cleanup_expired_sessions()
            await asyncio.sleep(3600)  # 1 hour
        except Exception as e:
            logger.error(f"Session cleanup failed: {e}")
            await asyncio.sleep(3600)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_fastapi_settings()
    
    # Create FastAPI app
    app = FastAPI(
        title=settings.title,
        description=settings.description,
        version=settings.version,
        debug=settings.debug,
        lifespan=lifespan
    )
    
    # Setup middleware
    limiter = setup_middleware(app)
    
    # Setup exception handlers
    setup_exception_handlers(app)
    
    # Add rate limit exceeded handler
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    
    # Include API routes
    app.include_router(api_v1_router)
    
    # Root endpoint
    @app.get("/", tags=["root"])
    async def root():
        """Root endpoint with API information."""
        return {
            "message": "Welcome to G-SIA API",
            "version": settings.version,
            "description": settings.description,
            "docs": "/docs",
            "health": "/api/v1/health",
            "status": "/api/v1/status"
        }
    
    # Health check at root level
    @app.get("/health", tags=["health"])
    async def root_health():
        """Root level health check."""
        return {"status": "healthy", "service": "G-SIA API"}
    
    # API info endpoint
    @app.get("/api/info", tags=["info"])
    async def api_info():
        """Get API information."""
        return {
            "name": settings.title,
            "version": settings.version,
            "description": settings.description,
            "endpoints": {
                "query": "/api/v1/query",
                "health": "/api/v1/health",
                "status": "/api/v1/status"
            }
        }
    
    return app


# Create the application instance
app = create_app()


# Global exception handler for unhandled exceptions
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled exceptions."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
                "status_code": 500
            }
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    settings = get_fastapi_settings()
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="info"
    )

