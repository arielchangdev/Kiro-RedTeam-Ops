"""
Main FastAPI Application
Entry point for the Red Team Automation API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging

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
    """Comprehensive health check endpoint"""
    from datetime import datetime
    import asyncio
    
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.0",
        "services": {}
    }
    
    # Check database connectivity
    try:
        from src.core.config.database import get_database
        db = await get_database()
        await db.admin.command('ping')
        health_status["services"]["database"] = {"status": "healthy", "type": "mongodb"}
    except Exception as e:
        health_status["services"]["database"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check Redis connectivity
    try:
        import redis.asyncio as redis
        redis_client = redis.from_url(settings.redis_url)
        await redis_client.ping()
        await redis_client.close()
        health_status["services"]["cache"] = {"status": "healthy", "type": "redis"}
    except Exception as e:
        health_status["services"]["cache"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check disk space
    try:
        import shutil
        total, used, free = shutil.disk_usage("/app")
        disk_usage_percent = (used / total) * 100
        health_status["services"]["disk"] = {
            "status": "healthy" if disk_usage_percent < 90 else "warning",
            "usage_percent": round(disk_usage_percent, 2),
            "free_gb": round(free / (1024**3), 2)
        }
        if disk_usage_percent >= 95:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["disk"] = {"status": "unknown", "error": str(e)}
    
    # Check memory usage
    try:
        import psutil
        memory = psutil.virtual_memory()
        health_status["services"]["memory"] = {
            "status": "healthy" if memory.percent < 90 else "warning",
            "usage_percent": memory.percent,
            "available_gb": round(memory.available / (1024**3), 2)
        }
        if memory.percent >= 95:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["memory"] = {"status": "unknown", "error": str(e)}
    
    return health_status

@app.get("/health")
async def simple_health_check():
    """Simple health check endpoint for basic monitoring"""
    return {"status": "healthy"}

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