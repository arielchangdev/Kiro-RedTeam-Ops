#!/usr/bin/env python3
"""
Test script for minimal Red Team Automation configuration
Validates that core services are working properly
"""

import requests
import pymongo
import redis
import time
import sys
import json
from typing import Dict, List, Tuple

class MinimalConfigTester:
    def __init__(self):
        self.api_url = "http://localhost:8000"
        self.mongodb_url = "mongodb://admin:admin123@localhost:27017/redteam_automation?authSource=admin"
        self.redis_url = "redis://localhost:6379/0"
        self.test_results = []
        
    def log_test(self, test_name: str, success: bool, message: str = ""):
        """Log test result"""
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {test_name}")
        if message:
            print(f"    {message}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "message": message
        })
    
    def test_api_health(self) -> bool:
        """Test API health endpoint"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                self.log_test("API Health Check", True, f"Status: {data.get('status', 'unknown')}")
                return True
            else:
                self.log_test("API Health Check", False, f"HTTP {response.status_code}")
                return False
        except Exception as e:
            self.log_test("API Health Check", False, str(e))
            return False
    
    def test_api_endpoints(self) -> bool:
        """Test basic API endpoints"""
        endpoints = [
            ("/", "Root endpoint"),
            ("/docs", "API documentation"),
            ("/api/v1/", "API v1 root")
        ]
        
        all_passed = True
        for endpoint, description in endpoints:
            try:
                response = requests.get(f"{self.api_url}{endpoint}", timeout=10)
                if response.status_code in [200, 404]:  # 404 is acceptable for some endpoints
                    self.log_test(f"API Endpoint {endpoint}", True, description)
                else:
                    self.log_test(f"API Endpoint {endpoint}", False, f"HTTP {response.status_code}")
                    all_passed = False
            except Exception as e:
                self.log_test(f"API Endpoint {endpoint}", False, str(e))
                all_passed = False
        
        return all_passed
    
    def test_mongodb_connection(self) -> bool:
        """Test MongoDB connection"""
        try:
            client = pymongo.MongoClient(self.mongodb_url, serverSelectionTimeoutMS=5000)
            # Test connection
            client.admin.command('ping')
            
            # Test database operations
            db = client.redteam_automation
            test_collection = db.test_collection
            
            # Insert test document
            test_doc = {"test": "minimal_config_test", "timestamp": time.time()}
            result = test_collection.insert_one(test_doc)
            
            # Read test document
            found_doc = test_collection.find_one({"_id": result.inserted_id})
            
            # Clean up
            test_collection.delete_one({"_id": result.inserted_id})
            
            if found_doc:
                self.log_test("MongoDB Connection", True, "Read/Write operations successful")
                return True
            else:
                self.log_test("MongoDB Connection", False, "Document not found after insert")
                return False
                
        except Exception as e:
            self.log_test("MongoDB Connection", False, str(e))
            return False
    
    def test_redis_connection(self) -> bool:
        """Test Redis connection"""
        try:
            r = redis.Redis.from_url(self.redis_url, socket_timeout=5)
            
            # Test basic operations
            test_key = "minimal_config_test"
            test_value = "test_value"
            
            # Set value
            r.set(test_key, test_value, ex=60)  # Expire in 60 seconds
            
            # Get value
            retrieved_value = r.get(test_key)
            
            # Clean up
            r.delete(test_key)
            
            if retrieved_value and retrieved_value.decode() == test_value:
                self.log_test("Redis Connection", True, "Read/Write operations successful")
                return True
            else:
                self.log_test("Redis Connection", False, "Value mismatch after set/get")
                return False
                
        except Exception as e:
            self.log_test("Redis Connection", False, str(e))
            return False
    
    def test_service_integration(self) -> bool:
        """Test integration between services"""
        try:
            # Test if API can connect to databases
            response = requests.get(f"{self.api_url}/health", timeout=10)
            if response.status_code == 200:
                health_data = response.json()
                
                # Check if health endpoint reports database connections
                mongodb_status = health_data.get('mongodb', {}).get('status', 'unknown')
                redis_status = health_data.get('redis', {}).get('status', 'unknown')
                
                if mongodb_status == 'healthy' and redis_status == 'healthy':
                    self.log_test("Service Integration", True, "All database connections healthy")
                    return True
                else:
                    self.log_test("Service Integration", False, 
                                f"MongoDB: {mongodb_status}, Redis: {redis_status}")
                    return False
            else:
                self.log_test("Service Integration", False, "API health check failed")
                return False
                
        except Exception as e:
            self.log_test("Service Integration", False, str(e))
            return False
    
    def run_all_tests(self) -> bool:
        """Run all tests and return overall success"""
        print("=== Red Team Automation - Minimal Configuration Tests ===\n")
        
        tests = [
            ("API Health", self.test_api_health),
            ("API Endpoints", self.test_api_endpoints),
            ("MongoDB Connection", self.test_mongodb_connection),
            ("Redis Connection", self.test_redis_connection),
            ("Service Integration", self.test_service_integration)
        ]
        
        all_passed = True
        for test_name, test_func in tests:
            print(f"Running {test_name} tests...")
            try:
                result = test_func()
                all_passed = all_passed and result
            except Exception as e:
                self.log_test(test_name, False, f"Test execution error: {str(e)}")
                all_passed = False
            print()
        
        # Summary
        print("=== Test Summary ===")
        passed_tests = sum(1 for result in self.test_results if result['success'])
        total_tests = len(self.test_results)
        
        print(f"Passed: {passed_tests}/{total_tests}")
        
        if not all_passed:
            print("\nFailed tests:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  - {result['test']}: {result['message']}")
        
        return all_passed

def main():
    """Main function"""
    tester = MinimalConfigTester()
    
    # Wait a bit for services to be fully ready
    print("Waiting for services to be fully ready...")
    time.sleep(10)
    
    success = tester.run_all_tests()
    
    if success:
        print("\n✓ All tests passed! Minimal configuration is working correctly.")
        sys.exit(0)
    else:
        print("\n✗ Some tests failed. Please check the configuration and logs.")
        sys.exit(1)

if __name__ == "__main__":
    main()