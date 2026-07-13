#!/usr/bin/env python3
"""
Database connection test script
測試資料庫連接腳本
"""
import asyncio
import logging
import sys
import os
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.core.config.database import db_manager, check_database_health
from src.core.config.settings import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def test_mongodb_connection():
    """測試MongoDB連接"""
    logger.info("Testing MongoDB connection...")
    
    try:
        db = await db_manager.connect_mongodb()
        
        # Test basic operations
        await db.admin.command('ping')
        logger.info("✓ MongoDB ping successful")
        
        # Test database operations
        test_collection = db.test_connection
        test_doc = {
            "test": True,
            "timestamp": datetime.utcnow(),
            "message": "Database connection test"
        }
        
        # Insert test document
        result = await test_collection.insert_one(test_doc)
        logger.info(f"✓ MongoDB insert successful: {result.inserted_id}")
        
        # Find test document
        found_doc = await test_collection.find_one({"_id": result.inserted_id})
        if found_doc:
            logger.info("✓ MongoDB find successful")
        
        # Delete test document
        await test_collection.delete_one({"_id": result.inserted_id})
        logger.info("✓ MongoDB delete successful")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ MongoDB connection failed: {e}")
        return False


async def test_redis_connection():
    """測試Redis連接"""
    logger.info("Testing Redis connection...")
    
    try:
        redis_client = await db_manager.connect_redis()
        
        # Test basic operations
        await redis_client.ping()
        logger.info("✓ Redis ping successful")
        
        # Test set/get operations
        test_key = "test_connection"
        test_value = f"test_value_{datetime.utcnow().timestamp()}"
        
        # Set value
        await redis_client.set(test_key, test_value, ex=60)  # Expire in 60 seconds
        logger.info("✓ Redis set successful")
        
        # Get value
        retrieved_value = await redis_client.get(test_key)
        if retrieved_value == test_value:
            logger.info("✓ Redis get successful")
        
        # Delete test key
        await redis_client.delete(test_key)
        logger.info("✓ Redis delete successful")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Redis connection failed: {e}")
        return False


async def test_health_check():
    """測試健康檢查功能"""
    logger.info("Testing database health check...")
    
    try:
        health_status = await check_database_health()
        
        logger.info("Health check results:")
        for db_name, status in health_status.items():
            status_symbol = "✓" if status["status"] == "healthy" else "✗"
            response_time = status.get("response_time_ms", "N/A")
            logger.info(f"  {status_symbol} {db_name}: {status['status']} ({response_time}ms)")
            
            if status.get("error"):
                logger.error(f"    Error: {status['error']}")
        
        # Check if all databases are healthy
        all_healthy = all(status["status"] == "healthy" for status in health_status.values())
        return all_healthy
        
    except Exception as e:
        logger.error(f"✗ Health check failed: {e}")
        return False


async def main():
    """主測試函數"""
    logger.info("Starting database connection tests...")
    logger.info("=" * 50)
    
    # Load settings
    try:
        settings = get_settings()
        logger.info(f"MongoDB URL: {settings.mongodb_url}")
        logger.info(f"Redis URL: {settings.redis_url}")
        logger.info("=" * 50)
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")
        return False
    
    # Run tests
    tests = [
        ("MongoDB Connection", test_mongodb_connection),
        ("Redis Connection", test_redis_connection),
        ("Health Check", test_health_check)
    ]
    
    results = []
    for test_name, test_func in tests:
        logger.info(f"\n--- {test_name} ---")
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"Test {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    logger.info("\n" + "=" * 50)
    logger.info("TEST SUMMARY")
    logger.info("=" * 50)
    
    passed = 0
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        symbol = "✓" if result else "✗"
        logger.info(f"{symbol} {test_name}: {status}")
        if result:
            passed += 1
    
    logger.info(f"\nPassed: {passed}/{len(results)}")
    
    # Cleanup
    try:
        await db_manager.disconnect()
        logger.info("Database connections closed")
    except Exception as e:
        logger.warning(f"Error closing connections: {e}")
    
    # Return success if all tests passed
    success = passed == len(results)
    if success:
        logger.info("🎉 All database tests passed!")
    else:
        logger.error("❌ Some database tests failed!")
    
    return success


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)