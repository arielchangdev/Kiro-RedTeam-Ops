"""
Performance testing configuration and fixtures
"""
import pytest
import asyncio
import time
from typing import Dict, Any, List
from unittest.mock import AsyncMock, MagicMock
from src.core.config.database import DatabaseConfig
from src.repositories.mongodb_base import MongoDBBase
from src.services.orchestration.orchestration_engine import OrchestrationEngine


@pytest.fixture
def performance_config():
    """Performance testing configuration"""
    return {
        'benchmark_duration': 30,  # seconds
        'concurrent_users': 10,
        'max_response_time': 200,  # milliseconds
        'database_operations_per_second': 100,
        'memory_limit_mb': 512,
        'cpu_limit_percent': 80
    }


@pytest.fixture
def mock_database():
    """Mock database for performance testing"""
    mock_db = MagicMock()
    mock_collection = MagicMock()
    mock_db.__getitem__.return_value = mock_collection
    
    # Mock async operations
    mock_collection.find_one = AsyncMock(return_value={'_id': 'test', 'data': 'test'})
    mock_collection.insert_one = AsyncMock(return_value=MagicMock(inserted_id='test'))
    mock_collection.update_one = AsyncMock(return_value=MagicMock(modified_count=1))
    mock_collection.delete_one = AsyncMock(return_value=MagicMock(deleted_count=1))
    mock_collection.find = MagicMock(return_value=AsyncMock())
    
    return mock_db


@pytest.fixture
def mock_orchestration_engine():
    """Mock orchestration engine for load testing"""
    engine = MagicMock(spec=OrchestrationEngine)
    engine.execute_red_team_exercise = AsyncMock(return_value={
        'exercise_id': 'test-exercise',
        'status': 'completed',
        'duration': 120,
        'findings': []
    })
    return engine


@pytest.fixture
def performance_metrics_collector():
    """Fixture for collecting performance metrics"""
    class MetricsCollector:
        def __init__(self):
            self.metrics = {
                'response_times': [],
                'memory_usage': [],
                'cpu_usage': [],
                'database_operations': [],
                'errors': []
            }
        
        def record_response_time(self, duration: float):
            self.metrics['response_times'].append(duration)
        
        def record_memory_usage(self, usage_mb: float):
            self.metrics['memory_usage'].append(usage_mb)
        
        def record_cpu_usage(self, usage_percent: float):
            self.metrics['cpu_usage'].append(usage_percent)
        
        def record_database_operation(self, operation: str, duration: float):
            self.metrics['database_operations'].append({
                'operation': operation,
                'duration': duration
            })
        
        def record_error(self, error: str):
            self.metrics['errors'].append(error)
        
        def get_summary(self) -> Dict[str, Any]:
            response_times = self.metrics['response_times']
            return {
                'avg_response_time': sum(response_times) / len(response_times) if response_times else 0,
                'max_response_time': max(response_times) if response_times else 0,
                'min_response_time': min(response_times) if response_times else 0,
                'total_requests': len(response_times),
                'error_count': len(self.metrics['errors']),
                'avg_memory_usage': sum(self.metrics['memory_usage']) / len(self.metrics['memory_usage']) if self.metrics['memory_usage'] else 0,
                'avg_cpu_usage': sum(self.metrics['cpu_usage']) / len(self.metrics['cpu_usage']) if self.metrics['cpu_usage'] else 0
            }
    
    return MetricsCollector()


@pytest.fixture
def load_test_scenarios():
    """Load testing scenarios"""
    return {
        'light_load': {
            'concurrent_users': 5,
            'duration': 30,
            'requests_per_second': 10
        },
        'medium_load': {
            'concurrent_users': 20,
            'duration': 60,
            'requests_per_second': 50
        },
        'heavy_load': {
            'concurrent_users': 50,
            'duration': 120,
            'requests_per_second': 100
        },
        'stress_test': {
            'concurrent_users': 100,
            'duration': 300,
            'requests_per_second': 200
        }
    }