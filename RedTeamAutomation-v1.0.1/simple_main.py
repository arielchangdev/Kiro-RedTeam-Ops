"""
Simplified main application for Red Team Automation System.
"""
import os
import logging
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Red Team Automation API",
    version="1.0.1",
    description="Simplified Red Team Automation API",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Red Team Automation System API",
        "version": "1.0.1",
        "status": "running",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Simple health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.1",
        "environment": os.getenv("ENVIRONMENT", "development")
    }

@app.get("/api/v1/health")
async def detailed_health_check():
    """Detailed health check endpoint."""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.1",
        "environment": os.getenv("ENVIRONMENT", "development"),
        "services": {}
    }
    
    # Check MongoDB connectivity
    try:
        import pymongo
        mongodb_url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
        client = pymongo.MongoClient(mongodb_url, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        health_status["services"]["mongodb"] = {"status": "healthy", "type": "mongodb"}
        client.close()
    except Exception as e:
        health_status["services"]["mongodb"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    # Check Redis connectivity
    try:
        import redis
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        redis_client = redis.from_url(redis_url, socket_timeout=5)
        redis_client.ping()
        health_status["services"]["redis"] = {"status": "healthy", "type": "redis"}
        redis_client.close()
    except Exception as e:
        health_status["services"]["redis"] = {"status": "unhealthy", "error": str(e)}
        health_status["status"] = "degraded"
    
    return health_status

@app.get("/api/v1/metrics")
async def metrics():
    """Basic metrics endpoint for Prometheus."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "version": "1.0.1",
        "uptime": "running"
    }

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Handle HTTP exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    log_level = os.getenv("LOG_LEVEL", "info").lower()
    
    uvicorn.run(
        "simple_main:app",
        host=host,
        port=port,
        log_level=log_level,
        reload=False
    )