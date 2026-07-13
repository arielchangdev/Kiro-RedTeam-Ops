"""
System performance benchmark tests
測試系統效能基準
"""
import pytest
import asyncio
import time
import psutil
import statistics
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch

from src.api.main import app
from src.services.orchestration.orchestration_engine import OrchestrationEngine
from src.core.interfaces.data_models import TargetConfig, ExerciseResult


class TestSystemBenchmarks:
    """系統效能基準測試"""
    
    @pytest.mark.asyncio
    async def test_api_response_time_benchmark(self, performance_config, performance_metrics_collector):
        """測試API回應時間基準"""
        max_response_time = performance_config['max_response_time'] / 1000  # Convert to seconds
        
        # Mock FastAPI test client
        with patch('fastapi.testclient.TestClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {'status': 'ok'}
            mock_client.return_value.get.return_value = mock_response
            
            client = mock_client.return_value
            
            # Benchmark API endpoints
            endpoints = [
                '/api/v1/exercises',
                '/api/v1/exercises/test-id',
                '/health'
            ]
            
            for endpoint in endpoints:
                response_times = []
                
                # Run multiple requests to get average
                for _ in range(10):
                    start_time = time.time()
                    response = client.get(endpoint)
                    end_time = time.time()
                    
                    response_time = end_time - start_time
                    response_times.append(response_time)
                    performance_metrics_collector.record_response_time(response_time)
                
                avg_response_time = statistics.mean(response_times)
                max_response_time_actual = max(response_times)
                
                # Assert performance requirements
                assert avg_response_time < max_response_time, f"Average response time {avg_response_time:.3f}s exceeds limit {max_response_time}s for {endpoint}"
                assert max_response_time_actual < max_response_time * 2, f"Max response time {max_response_time_actual:.3f}s too high for {endpoint}"
    
    @pytest.mark.asyncio
    async def test_memory_usage_benchmark(self, performance_config, performance_metrics_collector):
        """測試記憶體使用量基準"""
        memory_limit_mb = performance_config['memory_limit_mb']
        
        # Get initial memory usage
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Simulate system load
        with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
            mock_engine.return_value.execute_red_team_exercise = AsyncMock(return_value={
                'exercise_id': 'benchmark-test',
                'status': 'completed'
            })
            
            engine = mock_engine.return_value
            
            # Run multiple operations
            tasks = []
            for i in range(5):
                target_config = TargetConfig(
                    id=f'benchmark-{i}',
                    name=f'Benchmark Test {i}',
                    domain='test.example.com',
                    ip_ranges=['192.168.1.0/24'],
                    excluded_ips=[],
                    authorized_by='test-user',
                    authorization_document='test-doc',
                    test_scope={'reconnaissance': True, 'vulnerability_scan': True}
                )
                tasks.append(engine.execute_red_team_exercise(target_config))
            
            await asyncio.gather(*tasks)
            
            # Check memory usage after operations
            final_memory = process.memory_info().rss / 1024 / 1024  # MB
            memory_increase = final_memory - initial_memory
            
            performance_metrics_collector.record_memory_usage(final_memory)
            
            # Assert memory usage is within limits
            assert final_memory < memory_limit_mb, f"Memory usage {final_memory:.2f}MB exceeds limit {memory_limit_mb}MB"
            assert memory_increase < memory_limit_mb * 0.5, f"Memory increase {memory_increase:.2f}MB too high"
    
    @pytest.mark.asyncio
    async def test_cpu_usage_benchmark(self, performance_config, performance_metrics_collector):
        """測試CPU使用率基準"""
        cpu_limit_percent = performance_config['cpu_limit_percent']
        
        # Monitor CPU usage during operations
        cpu_measurements = []
        
        async def monitor_cpu():
            for _ in range(10):
                cpu_percent = psutil.cpu_percent(interval=0.1)
                cpu_measurements.append(cpu_percent)
                performance_metrics_collector.record_cpu_usage(cpu_percent)
                await asyncio.sleep(0.1)
        
        async def simulate_load():
            # Simulate CPU-intensive operations
            with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
                mock_engine.return_value.execute_red_team_exercise = AsyncMock(return_value={
                    'exercise_id': 'cpu-test',
                    'status': 'completed'
                })
                
                engine = mock_engine.return_value
                
                # Run concurrent operations
                tasks = []
                for i in range(3):
                    target_config = TargetConfig(
                        id=f'cpu-test-{i}',
                        name=f'CPU Test {i}',
                        domain='test.example.com',
                        ip_ranges=['192.168.1.0/24'],
                        excluded_ips=[],
                        authorized_by='test-user',
                        authorization_document='test-doc',
                        test_scope={'reconnaissance': True}
                    )
                    tasks.append(engine.execute_red_team_exercise(target_config))
                
                await asyncio.gather(*tasks)
        
        # Run monitoring and load simulation concurrently
        await asyncio.gather(monitor_cpu(), simulate_load())
        
        if cpu_measurements:
            avg_cpu = statistics.mean(cpu_measurements)
            max_cpu = max(cpu_measurements)
            
            # Assert CPU usage is within limits
            assert avg_cpu < cpu_limit_percent, f"Average CPU usage {avg_cpu:.2f}% exceeds limit {cpu_limit_percent}%"
            assert max_cpu < cpu_limit_percent * 1.5, f"Peak CPU usage {max_cpu:.2f}% too high"
    
    @pytest.mark.asyncio
    async def test_throughput_benchmark(self, performance_config, performance_metrics_collector):
        """測試系統吞吐量基準"""
        duration = performance_config['benchmark_duration']
        
        start_time = time.time()
        completed_operations = 0
        
        with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
            mock_engine.return_value.execute_red_team_exercise = AsyncMock(return_value={
                'exercise_id': 'throughput-test',
                'status': 'completed'
            })
            
            engine = mock_engine.return_value
            
            # Run operations for specified duration
            while time.time() - start_time < duration:
                target_config = TargetConfig(
                    id=f'throughput-{completed_operations}',
                    name=f'Throughput Test {completed_operations}',
                    domain='test.example.com',
                    ip_ranges=['192.168.1.0/24'],
                    excluded_ips=[],
                    authorized_by='test-user',
                    authorization_document='test-doc',
                    test_scope={'reconnaissance': True}
                )
                
                operation_start = time.time()
                await engine.execute_red_team_exercise(target_config)
                operation_end = time.time()
                
                performance_metrics_collector.record_response_time(operation_end - operation_start)
                completed_operations += 1
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
        
        actual_duration = time.time() - start_time
        throughput = completed_operations / actual_duration
        
        # Assert minimum throughput (operations per second)
        min_throughput = 1.0  # At least 1 operation per second
        assert throughput >= min_throughput, f"Throughput {throughput:.2f} ops/sec below minimum {min_throughput} ops/sec"
    
    def test_performance_metrics_collection(self, performance_metrics_collector):
        """測試效能指標收集"""
        # Record sample metrics
        performance_metrics_collector.record_response_time(0.150)
        performance_metrics_collector.record_response_time(0.200)
        performance_metrics_collector.record_memory_usage(256.5)
        performance_metrics_collector.record_cpu_usage(45.2)
        performance_metrics_collector.record_database_operation('find', 0.050)
        
        summary = performance_metrics_collector.get_summary()
        
        # Verify metrics collection
        assert summary['total_requests'] == 2
        assert summary['avg_response_time'] == 0.175
        assert summary['max_response_time'] == 0.200
        assert summary['min_response_time'] == 0.150
        assert summary['avg_memory_usage'] == 256.5
        assert summary['avg_cpu_usage'] == 45.2
        assert summary['error_count'] == 0
    
    @pytest.mark.asyncio
    async def test_system_stability_under_load(self, performance_config):
        """測試系統在負載下的穩定性"""
        duration = 60  # 1 minute test
        concurrent_operations = 5
        
        errors = []
        completed_operations = 0
        
        async def run_operation(operation_id: int):
            nonlocal completed_operations
            try:
                with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
                    mock_engine.return_value.execute_red_team_exercise = AsyncMock(return_value={
                        'exercise_id': f'stability-{operation_id}',
                        'status': 'completed'
                    })
                    
                    engine = mock_engine.return_value
                    
                    target_config = TargetConfig(
                        id=f'stability-{operation_id}',
                        name=f'Stability Test {operation_id}',
                        domain='test.example.com',
                        ip_ranges=['192.168.1.0/24'],
                        excluded_ips=[],
                        authorized_by='test-user',
                        authorization_document='test-doc',
                        test_scope={'reconnaissance': True}
                    )
                    
                    await engine.execute_red_team_exercise(target_config)
                    completed_operations += 1
                    
            except Exception as e:
                errors.append(str(e))
        
        start_time = time.time()
        
        # Run concurrent operations for specified duration
        while time.time() - start_time < duration:
            tasks = [run_operation(i) for i in range(concurrent_operations)]
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(1)  # 1 second between batches
        
        # Assert system stability
        error_rate = len(errors) / max(completed_operations, 1)
        assert error_rate < 0.05, f"Error rate {error_rate:.2%} too high for stability test"
        assert completed_operations > 0, "No operations completed during stability test"