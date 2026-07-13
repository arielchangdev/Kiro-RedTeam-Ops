"""
Main application entry point for Red Team Automation System.
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from src.core.config import get_settings, get_security_config
from src.core.config.database import db_manager


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting Red Team Automation System...")
    
    # Initialize database connections
    try:
        await db_manager.connect_mongodb()
        await db_manager.connect_redis()
        logger.info("Database connections established")
    except Exception as e:
        logger.error(f"Failed to connect to databases: {e}")
        raise
    
    # Check database health
    health_status = await db_manager.health_check()
    logger.info(f"Database health status: {health_status}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Red Team Automation System...")
    await db_manager.disconnect()
    logger.info("Database connections closed")


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Returns:
        FastAPI: Configured application instance
    """
    settings = get_settings()
    security_config = get_security_config()
    
    # Create FastAPI app
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Automated red team exercise platform for cybersecurity assessment",
        lifespan=lifespan,
        debug=settings.debug
    )
    
    # Add security middleware
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"] if settings.debug else ["localhost", "127.0.0.1"]
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add security headers middleware
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        security_headers = security_config.get_security_headers()
        for header, value in security_headers.items():
            response.headers[header] = value
        return response
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        db_health = await db_manager.health_check()
        return {
            "status": "healthy",
            "version": settings.app_version,
            "environment": settings.environment,
            "databases": db_health
        }
    
    # Include API routes
    from src.api.v1.routes import exercises, websocket, reports
    
    app.include_router(exercises.router, prefix="/api/v1")
    app.include_router(websocket.router, prefix="/api/v1")
    app.include_router(reports.router, prefix="/api/v1")
    
    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Red Team Automation System API",
            "version": settings.app_version,
            "docs": "/docs"
        }
    
    return app


# Create application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )