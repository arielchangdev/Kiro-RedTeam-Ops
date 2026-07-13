"""
Unit tests for database connection management.
"""
import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError, OperationFailure

from src.core.config.database import (
    DatabaseManager, 
    RetryManager, 
    DatabaseError, 
    ConnectionError, 
    RetryableError, 
    NonRetryableError
)


class TestRetryManager:
    """Test retry manager functionality."""
    
    @pytest.fixture
    def retry_manager(self):
        return RetryManager(max_retries=2, base_delay=0.1, backoff_factor=2.0)
    
    @pytest.mark.asyncio
    async def test_successful_operation(self, retry_manager):
        """Test successful operation without retries."""
        async def successful_operation():
            return "success"
        
        result = await retry_manager.execute_with_retry(successful_operation)
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_retry_on_connection_failure(self, retry_manager):
        """Test retry logic on connection failures."""
        call_count = 0
        
        async def failing_operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ConnectionFailure("Connection failed")
            return "success"
        
        result = await retry_manager.execute_with_retry(failing_operation)
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_max_retries_exceeded(self, retry_manager):
        """Test behavior when max retries are exceeded."""
        async def always_failing_operation():
            raise ConnectionFailure("Always fails")
        
        with pytest.raises(RetryableError):
            await retry_manager.execute_with_retry(always_failing_operation)
    
    @pytest.mark.asyncio
    async def test_non_retryable_error(self, retry_manager):
        """Test that operation failures are not retried."""
        async def operation_failure():
            raise OperationFailure("Authentication failed")
        
        with pytest.raises(NonRetryableError):
            await retry_manager.execute_with_retry(operation_failure)
    
    @pytest.mark.asyncio
    async def test_unexpected_error(self, retry_manager):
        """Test handling of unexpected errors."""
        async def unexpected_error():
            raise ValueError("Unexpected error")
        
        with pytest.raises(DatabaseError):
            await retry_manager.execute_with_retry(unexpected_error)


class TestDatabaseManager:
    """Test database manager functionality."""
    
    @pytest.fixture
    def db_manager(self):
        with patch('src.core.config.database.get_settings') as mock_settings:
            mock_settings.return_value = MagicMock(
                mongodb_url="mongodb://localhost:27017",
                mongodb_database="test_db",
                redis_url="redis://localhost:6379",
                redis_db=0
            )
            return DatabaseManager()
    
    @pytest.mark.asyncio
    async def test_mongodb_connection_success(self, db_manager):
        """Test successful MongoDB connection."""
        with patch('src.core.config.database.AsyncIOMotorClient') as mock_client:
            mock_instance = AsyncMock()
            mock_client.return_value = mock_instance
            mock_instance.admin.command = AsyncMock(return_value={"ok": 1})
            
            db = await db_manager.connect_mongodb()
            
            assert db is not None
            mock_client.assert_called_once()
            mock_instance.admin.command.assert_called_with("ping")
    
    @pytest.mark.asyncio
    async def test_mongodb_connection_failure(self, db_manager):
        """Test MongoDB connection failure."""
        with patch('src.core.config.database.AsyncIOMotorClient') as mock_client:
            mock_instance = AsyncMock()
            mock_client.return_value = mock_instance
            mock_instance.admin.command = AsyncMock(
                side_effect=ConnectionFailure("Connection failed")
            )
            
            with pytest.raises(ConnectionError):
                await db_manager.connect_mongodb()
    
    @pytest.mark.asyncio
    async def test_redis_connection_success(self, db_manager):
        """Test successful Redis connection."""
        with patch('src.core.config.database.redis.from_url') as mock_redis:
            mock_instance = AsyncMock()
            mock_redis.return_value = mock_instance
            mock_instance.ping = AsyncMock(return_value=True)
            
            client = await db_manager.connect_redis()
            
            assert client is not None
            mock_redis.assert_called_once()
            mock_instance.ping.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_redis_connection_failure(self, db_manager):
        """Test Redis connection failure."""
        with patch('src.core.config.database.redis.from_url') as mock_redis:
            mock_instance = AsyncMock()
            mock_redis.return_value = mock_instance
            mock_instance.ping = AsyncMock(
                side_effect=ConnectionFailure("Connection failed")
            )
            
            with pytest.raises(ConnectionError):
                await db_manager.connect_redis()
    
    @pytest.mark.asyncio
    async def test_health_check_all_healthy(self, db_manager):
        """Test health check when all databases are healthy."""
        with patch.object(db_manager, 'connect_mongodb') as mock_mongo, \
             patch.object(db_manager, 'connect_redis') as mock_redis:
            
            mock_db = AsyncMock()
            mock_db.command = AsyncMock(return_value={"ok": 1})
            mock_mongo.return_value = mock_db
            
            mock_client = AsyncMock()
            mock_client.ping = AsyncMock(return_value=True)
            mock_redis.return_value = mock_client
            
            health = await db_manager.health_check()
            
            assert health["mongodb"]["status"] == "healthy"
            assert health["redis"]["status"] == "healthy"
            assert "response_time_ms" in health["mongodb"]
            assert "response_time_ms" in health["redis"]
    
    @pytest.mark.asyncio
    async def test_health_check_mongodb_unhealthy(self, db_manager):
        """Test health check when MongoDB is unhealthy."""
        with patch.object(db_manager, 'connect_mongodb') as mock_mongo, \
             patch.object(db_manager, 'connect_redis') as mock_redis:
            
            mock_mongo.side_effect = ConnectionFailure("MongoDB down")
            
            mock_client = AsyncMock()
            mock_client.ping = AsyncMock(return_value=True)
            mock_redis.return_value = mock_client
            
            health = await db_manager.health_check()
            
            assert health["mongodb"]["status"] == "unhealthy"
            assert health["redis"]["status"] == "healthy"
            assert "MongoDB down" in health["mongodb"]["error"]
    
    @pytest.mark.asyncio
    async def test_disconnect(self, db_manager):
        """Test graceful disconnection."""
        # Set up mock connections
        mock_mongo_client = MagicMock()
        mock_redis_client = AsyncMock()
        
        db_manager._mongodb_client = mock_mongo_client
        db_manager._redis_client = mock_redis_client
        
        await db_manager.disconnect()
        
        mock_mongo_client.close.assert_called_once()
        mock_redis_client.close.assert_called_once()
        assert db_manager._mongodb_client is None
        assert db_manager._redis_client is None
    
    @pytest.mark.asyncio
    async def test_mongodb_session_context_manager(self, db_manager):
        """Test MongoDB session context manager."""
        with patch.object(db_manager, 'connect_mongodb') as mock_connect:
            mock_db = AsyncMock()
            mock_connect.return_value = mock_db
            
            async with db_manager.get_mongodb_session() as db:
                assert db == mock_db
            
            mock_connect.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_redis_session_context_manager(self, db_manager):
        """Test Redis session context manager."""
        with patch.object(db_manager, 'connect_redis') as mock_connect:
            mock_client = AsyncMock()
            mock_connect.return_value = mock_client
            
            async with db_manager.get_redis_session() as client:
                assert client == mock_client
            
            mock_connect.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_with_mongodb_retry(self, db_manager):
        """Test MongoDB operation with retry."""
        async def test_operation():
            return "success"
        
        with patch.object(db_manager.retry_manager, 'execute_with_retry') as mock_retry:
            mock_retry.return_value = "success"
            
            result = await db_manager.execute_with_mongodb_retry(test_operation)
            
            assert result == "success"
            mock_retry.assert_called_once_with(test_operation)
    
    @pytest.mark.asyncio
    async def test_execute_with_redis_retry(self, db_manager):
        """Test Redis operation with retry."""
        async def test_operation():
            return "success"
        
        with patch.object(db_manager.retry_manager, 'execute_with_retry') as mock_retry:
            mock_retry.return_value = "success"
            
            result = await db_manager.execute_with_redis_retry(test_operation)
            
            assert result == "success"
            mock_retry.assert_called_once_with(test_operation)


@pytest.mark.asyncio
async def test_concurrent_connections():
    """Test concurrent connection handling."""
    with patch('src.core.config.database.get_settings') as mock_settings:
        mock_settings.return_value = MagicMock(
            mongodb_url="mongodb://localhost:27017",
            mongodb_database="test_db",
            redis_url="redis://localhost:6379",
            redis_db=0
        )
        
        db_manager = DatabaseManager()
        
        # Mock the actual connection creation to simulate successful connection
        with patch('src.core.config.database.AsyncIOMotorClient') as mock_client:
            mock_instance = AsyncMock()
            mock_client.return_value = mock_instance
            mock_instance.admin.command = AsyncMock(return_value={"ok": 1})
            
            # Simulate concurrent connection attempts
            tasks = [db_manager.connect_mongodb() for _ in range(5)]
            results = await asyncio.gather(*tasks)
            
            # All should return the same database instance
            assert all(db == results[0] for db in results)
            # Client should only be created once due to the connection check
            assert mock_client.call_count <= 1