"""
Stress test configuration and fixtures
壓力測試配置和固定裝置
"""
import pytest
import time
import statistics
from typing import Dict, Any, List
from datetime import datetime


@pytest.fixture
def performance_config():
    """效能測試配置"""
    return {
        'max_response_time': 2000,  # milliseconds
        'memory_limit_mb': 1024,
        'cpu_limit_percent': 80,
        'benchmark_duration': 60  # seconds
    }


@pytest.fixture
def performance_metrics_collector():
    """效能指標收集器"""
    class PerformanceMetricsCollector:
        def __init__(self):
            self.metrics = {
                'response_times': [],
                'memory_usage': [],
                'cpu_usage': [],
                'database_operations': [],
                'error_count': 0,
                'success_count': 0
            }
            self.start_time = time.time()
        
        def record_response_time(self, response_time: float):
            """記錄回應時間"""
            self.metrics['response_times'].append(response_time)
        
        def record_memory_usage(self, memory_mb: float):
            """記錄記憶體使用量"""
            self.metrics['memory_usage'].append(memory_mb)
        
        def record_cpu_usage(self, cpu_percent: float):
            """記錄CPU使用率"""
            self.metrics['cpu_usage'].append(cpu_percent)
        
        def record_database_operation(self, operation_type: str, duration: float):
            """記錄資料庫操作"""
            self.metrics['database_operations'].append({
                'type': operation_type,
                'duration': duration,
                'timestamp': time.time()
            })
        
        def record_error(self):
            """記錄錯誤"""
            self.metrics['error_count'] += 1
        
        def record_success(self):
            """記錄成功"""
            self.metrics['success_count'] += 1
        
        def get_summary(self) -> Dict[str, Any]:
            """獲取指標摘要"""
            total_requests = len(self.metrics['response_times'])
            
            if total_requests > 0:
                avg_response_time = statistics.mean(self.metrics['response_times'])
                max_response_time = max(self.metrics['response_times'])
                min_response_time = min(self.metrics['response_times'])
            else:
                avg_response_time = max_response_time = min_response_time = 0
            
            if self.metrics['memory_usage']:
                avg_memory_usage = statistics.mean(self.metrics['memory_usage'])
            else:
                avg_memory_usage = 0
            
            if self.metrics['cpu_usage']:
                avg_cpu_usage = statistics.mean(self.metrics['cpu_usage'])
            else:
                avg_cpu_usage = 0
            
            return {
                'total_requests': total_requests,
                'avg_response_time': avg_response_time,
                'max_response_time': max_response_time,
                'min_response_time': min_response_time,
                'avg_memory_usage': avg_memory_usage,
                'avg_cpu_usage': avg_cpu_usage,
                'error_count': self.metrics['error_count'],
                'success_count': self.metrics['success_count'],
                'test_duration': time.time() - self.start_time
            }
    
    return PerformanceMetricsCollector()


@pytest.fixture
def stress_test_environment():
    """壓力測試環境"""
    return {
        'max_concurrent_operations': 50,
        'test_duration_minutes': 30,
        'resource_monitoring_interval': 5,
        'failure_threshold_percent': 5
    }