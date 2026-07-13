"""
Main FastAPI Application
Entry point for the Red Team Automation API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import os

from src.api.v1.routes import exercises, reports, websocket, monitoring
from src.core.config.settings import Settings

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize settings
settings = Settings()

# Create FastAPI app
app = FastAPI(
    title="Red Team Automation API",
    description="API for automated red team exercises and security assessments",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(exercises.router, prefix="/api/v1", tags=["exercises"])
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])
app.include_router(websocket.router, prefix="/ws", tags=["websocket"])
app.include_router(monitoring.router, prefix="/api/v1", tags=["monitoring"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Red Team Automation API", "version": "1.0.0"}

@app.get("/api/v1/health")
async def health_check():
    """Comprehensive health check endpoint with improved reliability"""
    from datetime import datetime
    import asyncio
    import os
    
    health_status = {
        "status": "healthy",
        "service": "redteam-automation-api",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0",
        "services": {}
    }
    
    # Get timeout settings from environment
    db_timeout = int(os.getenv('DB_CONNECTION_TIMEOUT', '15'))
    redis_timeout = int(os.getenv('REDIS_CONNECTION_TIMEOUT', '5'))
    
    # Check database connectivity with timeout
    try:
        from src.core.config.database import get_database
        db = await asyncio.wait_for(get_database(), timeout=db_timeout)
        await asyncio.wait_for(db.admin.command('ping'), timeout=db_timeout)
        health_status["services"]["database"] = {
            "status": "healthy", 
            "type": "mongodb",
            "response_time_ms": f"< {db_timeout * 1000}"
        }
    except asyncio.TimeoutError:
        health_status["services"]["database"] = {
            "status": "unhealthy", 
            "error": f"Connection timeout after {db_timeout}s"
        }
        health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["database"] = {
            "status": "unhealthy", 
            "error": str(e)[:100]  # Limit error message length
        }
        health_status["status"] = "degraded"
    
    # Check Redis connectivity with timeout
    try:
        import redis.asyncio as redis
        redis_client = redis.from_url(settings.redis_url)
        await asyncio.wait_for(redis_client.ping(), timeout=redis_timeout)
        await redis_client.close()
        health_status["services"]["cache"] = {
            "status": "healthy", 
            "type": "redis",
            "response_time_ms": f"< {redis_timeout * 1000}"
        }
    except asyncio.TimeoutError:
        health_status["services"]["cache"] = {
            "status": "unhealthy", 
            "error": f"Connection timeout after {redis_timeout}s"
        }
        health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["cache"] = {
            "status": "unhealthy", 
            "error": str(e)[:100]  # Limit error message length
        }
        health_status["status"] = "degraded"
    
    # Check disk space (simplified)
    try:
        import shutil
        total, used, free = shutil.disk_usage("/app")
        disk_usage_percent = (used / total) * 100
        health_status["services"]["disk"] = {
            "status": "healthy" if disk_usage_percent < 90 else "warning",
            "usage_percent": round(disk_usage_percent, 1),
            "free_gb": round(free / (1024**3), 1)
        }
        if disk_usage_percent >= 95:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["disk"] = {"status": "unknown", "error": "Unable to check disk"}
    
    return health_status

@app.get("/health")
async def simple_health_check():
    """Simple health check endpoint for basic monitoring - always returns quickly"""
    try:
        from datetime import datetime
        # Just check if the application is running
        return {"status": "healthy", "timestamp": datetime.utcnow().isoformat() + "Z"}
    except Exception:
        return {"status": "unhealthy"}

# Startup and shutdown events
@app.on_event("startup")
async def startup_event():
    """Application startup event - wait for dependencies"""
    logger.info("Starting Red Team Automation API...")
    
    try:
        from src.core.utils.dependency_waiter import DependencyWaiter, get_default_dependencies
        
        # Initialize dependency waiter
        waiter = DependencyWaiter()
        
        # Add default dependencies
        for dependency in get_default_dependencies():
            waiter.add_dependency(dependency)
        
        # Wait for dependencies with timeout
        startup_timeout = int(os.getenv('STARTUP_TIMEOUT', '180'))  # 3 minutes default
        success = await waiter.wait_for_dependencies(timeout=startup_timeout)
        
        if success:
            logger.info("All required dependencies are ready. API startup completed.")
        else:
            logger.warning("Some dependencies failed, but continuing startup...")
            
        # Log final status
        status = waiter.get_status_summary()
        logger.info(f"Dependency status: {status['summary']}")
        
    except Exception as e:
        logger.error(f"Error during startup dependency checks: {e}")
        logger.info("Continuing startup despite dependency check errors...")

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event"""
    logger.info("Shutting down Red Team Automation API...")

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)