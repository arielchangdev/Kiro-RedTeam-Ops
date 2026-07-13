"""
Database configuration and connection management.
"""
import asyncio
import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
import redis.asyncio as redis
from pymongo.errors import (
    ConnectionFailure, 
    ServerSelectionTimeoutError, 
    NetworkTimeout,
    OperationFailure
)
from .settings import get_settings


class DatabaseConfig(BaseModel):
    """Database configuration settings."""
    
    mongodb_url: str
    mongodb_database: str
    redis_url: str
    redis_db: int
    
    # Connection pool settings
    mongodb_max_connections: int = Field(default=100)
    mongodb_min_connections: int = Field(default=10)
    mongodb_connect_timeout_ms: int = Field(default=5000)
    mongodb_server_selection_timeout_ms: int = Field(default=5000)
    mongodb_max_idle_time_ms: int = Field(default=300000)  # 5 minutes
    
    # Redis connection settings
    redis_max_connections: int = Field(default=20)
    redis_socket_timeout: int = Field(default=5)
    redis_socket_connect_timeout: int = Field(default=5)
    redis_retry_on_timeout: bool = Field(default=True)
    
    # Retry settings
    max_retries: int = Field(default=3)
    retry_delay: float = Field(default=1.0)
    retry_backoff_factor: float = Field(default=2.0)


class DatabaseError(Exception):
    """Base database error."""
    pass


class ConnectionError(DatabaseError):
    """Database connection error."""
    pass


class RetryableError(DatabaseError):
    """Error that can be retried."""
    pass


class NonRetryableError(DatabaseError):
    """Error that should not be retried."""
    pass


class RetryManager:
    """Manages retry logic for database operations."""
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0, backoff_factor: float = 2.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.backoff_factor = backoff_factor
        self.logger = logging.getLogger(__name__)
    
    async def execute_with_retry(self, operation, *args, **kwargs):
        """
        Execute an operation with retry logic.
        
        Args:
            operation: The async function to execute
            *args: Arguments for the operation
            **kwargs: Keyword arguments for the operation
            
        Returns:
            The result of the operation
            
        Raises:
            DatabaseError: If all retries are exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return await operation(*args, **kwargs)
            except (ConnectionFailure, ServerSelectionTimeoutError, NetworkTimeout) as e:
                last_exception = e
                if attempt == self.max_retries:
                    self.logger.error(f"Operation failed after {self.max_retries} retries: {e}")
                    raise RetryableError(f"Operation failed after {self.max_retries} retries: {e}")
                
                delay = self.base_delay * (self.backoff_factor ** attempt)
                self.logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s...")
                await asyncio.sleep(delay)
            except OperationFailure as e:
                # Don't retry operation failures (authentication, authorization, etc.)
                self.logger.error(f"Non-retryable operation failure: {e}")
                raise NonRetryableError(f"Operation failure: {e}")
            except Exception as e:
                self.logger.error(f"Unexpected error: {e}")
                raise DatabaseError(f"Unexpected database error: {e}")
        
        # This should never be reached, but just in case
        raise RetryableError(f"Operation failed after {self.max_retries} retries: {last_exception}")


class DatabaseManager:
    """Enhanced database connection manager with retry logic and error handling."""
    
    def __init__(self):
        self.settings = get_settings()
        self.config = DatabaseConfig(
            mongodb_url=self.settings.mongodb_url,
            mongodb_database=self.settings.mongodb_database,
            redis_url=self.settings.redis_url,
            redis_db=self.settings.redis_db
        )
        self._mongodb_client: Optional[AsyncIOMotorClient] = None
        self._mongodb_database: Optional[AsyncIOMotorDatabase] = None
        self._redis_client: Optional[redis.Redis] = None
        self.retry_manager = RetryManager(
            max_retries=self.config.max_retries,
            base_delay=self.config.retry_delay,
            backoff_factor=self.config.retry_backoff_factor
        )
        self.logger = logging.getLogger(__name__)
        self._connection_lock = asyncio.Lock()
    
    async def connect_mongodb(self) -> AsyncIOMotorDatabase:
        """
        Connect to MongoDB and return database instance with retry logic.
        
        Returns:
            AsyncIOMotorDatabase: MongoDB database instance
            
        Raises:
            ConnectionError: If connection fails after retries
        """
        async with self._connection_lock:
            if self._mongodb_client is None:
                await self._create_mongodb_connection()
        
        return self._mongodb_database
    
    async def _create_mongodb_connection(self):
        """Create MongoDB connection with proper configuration."""
        try:
            self.logger.info("Creating MongoDB connection...")
            
            self._mongodb_client = AsyncIOMotorClient(
                self.config.mongodb_url,
                maxPoolSize=self.config.mongodb_max_connections,
                minPoolSize=self.config.mongodb_min_connections,
                connectTimeoutMS=self.config.mongodb_connect_timeout_ms,
                serverSelectionTimeoutMS=self.config.mongodb_server_selection_timeout_ms,
                maxIdleTimeMS=self.config.mongodb_max_idle_time_ms,
                retryWrites=True,
                retryReads=True
            )
            
            # Test the connection
            await self.retry_manager.execute_with_retry(
                self._test_mongodb_connection
            )
            
            self._mongodb_database = self._mongodb_client[self.config.mongodb_database]
            self.logger.info("MongoDB connection established successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create MongoDB connection: {e}")
            if self._mongodb_client:
                self._mongodb_client.close()
                self._mongodb_client = None
            raise ConnectionError(f"Failed to connect to MongoDB: {e}")
    
    async def _test_mongodb_connection(self):
        """Test MongoDB connection."""
        await self._mongodb_client.admin.command("ping")
    
    async def connect_redis(self) -> redis.Redis:
        """
        Connect to Redis and return client instance with retry logic.
        
        Returns:
            redis.Redis: Redis client instance
            
        Raises:
            ConnectionError: If connection fails after retries
        """
        async with self._connection_lock:
            if self._redis_client is None:
                await self._create_redis_connection()
        
        return self._redis_client
    
    async def _create_redis_connection(self):
        """Create Redis connection with proper configuration."""
        try:
            self.logger.info("Creating Redis connection...")
            
            self._redis_client = redis.from_url(
                self.config.redis_url,
                db=self.config.redis_db,
                max_connections=self.config.redis_max_connections,
                socket_timeout=self.config.redis_socket_timeout,
                socket_connect_timeout=self.config.redis_socket_connect_timeout,
                retry_on_timeout=self.config.redis_retry_on_timeout,
                decode_responses=True
            )
            
            # Test the connection
            await self.retry_manager.execute_with_retry(
                self._test_redis_connection
            )
            
            self.logger.info("Redis connection established successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to create Redis connection: {e}")
            if self._redis_client:
                await self._redis_client.close()
                self._redis_client = None
            raise ConnectionError(f"Failed to connect to Redis: {e}")
    
    async def _test_redis_connection(self):
        """Test Redis connection."""
        await self._redis_client.ping()
    
    async def disconnect(self):
        """Disconnect from all databases gracefully."""
        async with self._connection_lock:
            self.logger.info("Disconnecting from databases...")
            
            # Disconnect MongoDB
            if self._mongodb_client:
                try:
                    self._mongodb_client.close()
                    self.logger.info("MongoDB connection closed")
                except Exception as e:
                    self.logger.warning(f"Error closing MongoDB connection: {e}")
                finally:
                    self._mongodb_client = None
                    self._mongodb_database = None
            
            # Disconnect Redis
            if self._redis_client:
                try:
                    await self._redis_client.close()
                    self.logger.info("Redis connection closed")
                except Exception as e:
                    self.logger.warning(f"Error closing Redis connection: {e}")
                finally:
                    self._redis_client = None
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Check database connectivity and health with detailed metrics.
        
        Returns:
            dict: Health status for each database with metrics
        """
        health_status = {
            "mongodb": {
                "status": "unknown", 
                "error": None, 
                "response_time_ms": None,
                "connection_pool": None
            },
            "redis": {
                "status": "unknown", 
                "error": None, 
                "response_time_ms": None,
                "connection_pool": None
            }
        }
        
        # Check MongoDB
        try:
            import time
            start_time = time.time()
            
            db = await self.connect_mongodb()
            await db.command("ping")
            
            response_time = (time.time() - start_time) * 1000
            health_status["mongodb"]["status"] = "healthy"
            health_status["mongodb"]["response_time_ms"] = round(response_time, 2)
            
            # Get connection pool info
            if self._mongodb_client:
                pool_info = {
                    "max_pool_size": self.config.mongodb_max_connections,
                    "min_pool_size": self.config.mongodb_min_connections
                }
                health_status["mongodb"]["connection_pool"] = pool_info
                
        except Exception as e:
            health_status["mongodb"]["status"] = "unhealthy"
            health_status["mongodb"]["error"] = str(e)
            self.logger.error(f"MongoDB health check failed: {e}")
        
        # Check Redis
        try:
            import time
            start_time = time.time()
            
            redis_client = await self.connect_redis()
            await redis_client.ping()
            
            response_time = (time.time() - start_time) * 1000
            health_status["redis"]["status"] = "healthy"
            health_status["redis"]["response_time_ms"] = round(response_time, 2)
            
            # Get connection pool info
            if self._redis_client:
                pool_info = {
                    "max_connections": self.config.redis_max_connections
                }
                health_status["redis"]["connection_pool"] = pool_info
                
        except Exception as e:
            health_status["redis"]["status"] = "unhealthy"
            health_status["redis"]["error"] = str(e)
            self.logger.error(f"Redis health check failed: {e}")
        
        return health_status
    
    @asynccontextmanager
    async def get_mongodb_session(self):
        """
        Get MongoDB database with automatic connection management.
        
        Yields:
            AsyncIOMotorDatabase: MongoDB database instance
        """
        try:
            db = await self.connect_mongodb()
            yield db
        except Exception as e:
            self.logger.error(f"Error in MongoDB session: {e}")
            raise
    
    @asynccontextmanager
    async def get_redis_session(self):
        """
        Get Redis client with automatic connection management.
        
        Yields:
            redis.Redis: Redis client instance
        """
        try:
            client = await self.connect_redis()
            yield client
        except Exception as e:
            self.logger.error(f"Error in Redis session: {e}")
            raise
    
    async def execute_with_mongodb_retry(self, operation, *args, **kwargs):
        """
        Execute MongoDB operation with retry logic.
        
        Args:
            operation: The async function to execute
            *args: Arguments for the operation
            **kwargs: Keyword arguments for the operation
            
        Returns:
            The result of the operation
        """
        return await self.retry_manager.execute_with_retry(operation, *args, **kwargs)
    
    async def execute_with_redis_retry(self, operation, *args, **kwargs):
        """
        Execute Redis operation with retry logic.
        
        Args:
            operation: The async function to execute
            *args: Arguments for the operation
            **kwargs: Keyword arguments for the operation
            
        Returns:
            The result of the operation
        """
        return await self.retry_manager.execute_with_retry(operation, *args, **kwargs)


# Global database manager instance
db_manager = DatabaseManager()


# Convenience functions for backward compatibility and ease of use
async def get_database() -> AsyncIOMotorDatabase:
    """
    Get MongoDB database instance.
    
    Returns:
        AsyncIOMotorDatabase: MongoDB database instance
        
    Raises:
        ConnectionError: If connection fails
    """
    return await db_manager.connect_mongodb()


async def get_redis_client() -> redis.Redis:
    """
    Get Redis client instance.
    
    Returns:
        redis.Redis: Redis client instance
        
    Raises:
        ConnectionError: If connection fails
    """
    return await db_manager.connect_redis()


async def close_database_connections():
    """Close all database connections gracefully."""
    await db_manager.disconnect()


async def check_database_health() -> Dict[str, Any]:
    """
    Check health of all database connections.
    
    Returns:
        dict: Health status for all databases
    """
    return await db_manager.health_check()