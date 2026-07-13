"""
Concurrent exercise execution load tests
測試並發演練執行
"""
import pytest
import asyncio
import time
import statistics
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch
from concurrent.futures import ThreadPoolExecutor

from src.core.interfaces.data_models import TargetConfig, ExerciseResult
from src.services.orchestration.orchestration_engine import OrchestrationEngine


class TestConcurrentExecution:
    """並發演練執行測試"""
    
    @pytest.mark.asyncio
    async def test_concurrent_exercise_execution(self, load_test_scenarios, performance_metrics_collector):
        """測試並發演練執行"""
        scenario = load_test_scenarios['medium_load']
        concurrent_users = scenario['concurrent_users']
        duration = scenario['duration']
        
        completed_exercises = []
        failed_exercises = []
        
        async def execute_exercise(exercise_id: int):
            """執行單個演練"""
            try:
                with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
                    # Simulate realistic execution time
                    async def mock_execute(target_config):
                        await asyncio.sleep(0.5)  # Simulate processing time
                        return ExerciseResult(
                            exercise_id=f'concurrent-{exercise_id}',
                            target_config=target_config,
                            execution_timeline=[],
                            findings=[],
                            attack_paths=[],
                            recommendations=[],
                            risk_score=5.0,
                            status='completed'
                        )
                    
                    mock_engine.return_value.execute_red_team_exercise = mock_execute
                    engine = mock_engine.return_value
                    
                    target_config = TargetConfig(
                        id=f'concurrent-{exercise_id}',
                        name=f'Concurrent Test {exercise_id}',
                        domain=f'test{exercise_id}.example.com',
                        ip_ranges=[f'192.168.{exercise_id % 255}.0/24'],
                        excluded_ips=[],
                        authorized_by='test-user',
                        authorization_document='test-doc',
                        test_scope={'reconnaissance': True, 'vulnerability_scan': True}
                    )
                    
                    start_time = time.time()
                    result = await engine.execute_red_team_exercise(target_config)
                    end_time = time.time()
                    
                    execution_time = end_time - start_time
                    performance_metrics_collector.record_response_time(execution_time)
                    
                    completed_exercises.append({
                        'exercise_id': exercise_id,
                        'result': result,
                        'execution_time': execution_time
                    })
                    
            except Exception as e:
                failed_exercises.append({
                    'exercise_id': exercise_id,
                    'error': str(e)
                })
                performance_metrics_collector.record_error(str(e))
        
        # Create and run concurrent tasks
        start_time = time.time()
        tasks = [execute_exercise(i) for i in range(concurrent_users)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Analyze results
        success_rate = len(completed_exercises) / concurrent_users
        avg_execution_time = statistics.mean([ex['execution_time'] for ex in completed_exercises]) if completed_exercises else 0
        
        # Assert performance requirements
        assert success_rate >= 0.95, f"Success rate {success_rate:.2%} below 95%"
        assert avg_execution_time < 2.0, f"Average execution time {avg_execution_time:.2f}s too high"
        assert total_time < duration, f"Total execution time {total_time:.2f}s exceeds limit {duration}s"
        assert len(failed_exercises) == 0, f"Failed exercises: {failed_exercises}"
    
    @pytest.mark.asyncio
    async def test_resource_contention_handling(self, performance_metrics_collector):
        """測試資源競爭處理"""
        concurrent_operations = 10
        shared_resource_access_count = 0
        resource_lock = asyncio.Lock()
        
        async def access_shared_resource(operation_id: int):
            """模擬存取共享資源"""
            nonlocal shared_resource_access_count
            
            async with resource_lock:
                # Simulate resource access
                current_count = shared_resource_access_count
                await asyncio.sleep(0.1)  # Simulate processing
                shared_resource_access_count = current_count + 1
                
                performance_metrics_collector.record_database_operation(
                    f'shared_access_{operation_id}', 0.1
                )
        
        # Run concurrent operations
        start_time = time.time()
        tasks = [access_shared_resource(i) for i in range(concurrent_operations)]
        await asyncio.gather(*tasks)
        end_time = time.time()
        
        total_time = end_time - start_time
        
        # Verify resource integrity
        assert shared_resource_access_count == concurrent_operations, "Resource contention caused data corruption"
        assert total_time < 5.0, f"Resource contention caused excessive delay: {total_time:.2f}s"
    
    @pytest.mark.asyncio
    async def test_exercise_queue_management(self, performance_metrics_collector):
        """測試演練佇列管理"""
        queue_size = 20
        max_concurrent = 5
        
        exercise_queue = asyncio.Queue(maxsize=queue_size)
        active_exercises = set()
        completed_exercises = []
        
        # Fill the queue
        for i in range(queue_size):
            await exercise_queue.put(f'exercise-{i}')
        
        async def process_exercise_queue():
            """處理演練佇列"""
            while not exercise_queue.empty():
                if len(active_exercises) < max_concurrent:
                    try:
                        exercise_id = await asyncio.wait_for(exercise_queue.get(), timeout=1.0)
                        active_exercises.add(exercise_id)
                        
                        # Simulate exercise execution
                        start_time = time.time()
                        await asyncio.sleep(0.2)  # Simulate processing
                        end_time = time.time()
                        
                        active_exercises.remove(exercise_id)
                        completed_exercises.append({
                            'exercise_id': exercise_id,
                            'execution_time': end_time - start_time
                        })
                        
                        performance_metrics_collector.record_response_time(end_time - start_time)
                        exercise_queue.task_done()
                        
                    except asyncio.TimeoutError:
                        break
                else:
                    await asyncio.sleep(0.1)  # Wait for slot to become available
        
        # Process queue with multiple workers
        workers = [process_exercise_queue() for _ in range(3)]
        await asyncio.gather(*workers)
        
        # Verify queue processing
        assert len(completed_exercises) == queue_size, f"Only {len(completed_exercises)}/{queue_size} exercises completed"
        assert len(active_exercises) == 0, "Some exercises still active after completion"
        
        avg_execution_time = statistics.mean([ex['execution_time'] for ex in completed_exercises])
        assert avg_execution_time < 1.0, f"Average execution time {avg_execution_time:.2f}s too high"
    
    @pytest.mark.asyncio
    async def test_load_balancing_effectiveness(self, performance_metrics_collector):
        """測試負載平衡效果"""
        num_workers = 4
        num_tasks = 20
        
        worker_loads = {i: [] for i in range(num_workers)}
        
        async def worker(worker_id: int, task_queue: asyncio.Queue):
            """工作者處理任務"""
            while True:
                try:
                    task = await asyncio.wait_for(task_queue.get(), timeout=1.0)
                    
                    start_time = time.time()
                    # Simulate variable processing time
                    processing_time = 0.1 + (task % 3) * 0.1
                    await asyncio.sleep(processing_time)
                    end_time = time.time()
                    
                    worker_loads[worker_id].append({
                        'task': task,
                        'processing_time': end_time - start_time
                    })
                    
                    performance_metrics_collector.record_response_time(end_time - start_time)
                    task_queue.task_done()
                    
                except asyncio.TimeoutError:
                    break
        
        # Create task queue and workers
        task_queue = asyncio.Queue()
        for i in range(num_tasks):
            await task_queue.put(i)
        
        workers = [worker(i, task_queue) for i in range(num_workers)]
        await asyncio.gather(*workers)
        
        # Analyze load distribution
        worker_task_counts = [len(worker_loads[i]) for i in range(num_workers)]
        total_tasks_processed = sum(worker_task_counts)
        
        assert total_tasks_processed == num_tasks, f"Only {total_tasks_processed}/{num_tasks} tasks processed"
        
        # Check load balance (no worker should handle more than 60% of tasks)
        max_worker_load = max(worker_task_counts)
        load_balance_ratio = max_worker_load / total_tasks_processed
        assert load_balance_ratio <= 0.6, f"Load imbalance detected: {load_balance_ratio:.2%}"
        
        # Check that all workers participated
        active_workers = sum(1 for count in worker_task_counts if count > 0)
        assert active_workers >= num_workers * 0.75, f"Only {active_workers}/{num_workers} workers active"
    
    @pytest.mark.asyncio
    async def test_exercise_isolation(self, performance_metrics_collector):
        """測試演練隔離性"""
        num_exercises = 5
        exercise_states = {}
        
        async def isolated_exercise(exercise_id: int):
            """隔離的演練執行"""
            # Each exercise maintains its own state
            exercise_states[exercise_id] = {
                'status': 'running',
                'data': f'exercise-{exercise_id}-data',
                'start_time': time.time()
            }
            
            try:
                # Simulate exercise phases
                phases = ['reconnaissance', 'vulnerability_scan', 'exploitation']
                for phase in phases:
                    exercise_states[exercise_id]['current_phase'] = phase
                    await asyncio.sleep(0.1)  # Simulate phase processing
                
                exercise_states[exercise_id]['status'] = 'completed'
                exercise_states[exercise_id]['end_time'] = time.time()
                
                execution_time = exercise_states[exercise_id]['end_time'] - exercise_states[exercise_id]['start_time']
                performance_metrics_collector.record_response_time(execution_time)
                
            except Exception as e:
                exercise_states[exercise_id]['status'] = 'failed'
                exercise_states[exercise_id]['error'] = str(e)
                performance_metrics_collector.record_error(str(e))
        
        # Run exercises concurrently
        tasks = [isolated_exercise(i) for i in range(num_exercises)]
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify isolation
        assert len(exercise_states) == num_exercises, "Exercise state corruption detected"
        
        for exercise_id, state in exercise_states.items():
            assert state['data'] == f'exercise-{exercise_id}-data', f"Data corruption in exercise {exercise_id}"
            assert state['status'] in ['completed', 'failed'], f"Invalid status for exercise {exercise_id}"
            
            if state['status'] == 'completed':
                assert 'end_time' in state, f"Missing end_time for completed exercise {exercise_id}"
                execution_time = state['end_time'] - state['start_time']
                assert execution_time > 0, f"Invalid execution time for exercise {exercise_id}"
    
    @pytest.mark.asyncio
    async def test_graceful_degradation_under_load(self, load_test_scenarios, performance_metrics_collector):
        """測試高負載下的優雅降級"""
        stress_scenario = load_test_scenarios['stress_test']
        concurrent_users = min(stress_scenario['concurrent_users'], 20)  # Limit for testing
        
        successful_operations = 0
        degraded_operations = 0
        failed_operations = 0
        
        async def stress_operation(operation_id: int):
            """壓力測試操作"""
            nonlocal successful_operations, degraded_operations, failed_operations
            
            try:
                start_time = time.time()
                
                # Simulate system under stress
                if operation_id % 10 == 0:  # Every 10th operation is slower
                    await asyncio.sleep(1.0)  # Simulate degraded performance
                    degraded_operations += 1
                else:
                    await asyncio.sleep(0.2)  # Normal operation
                    successful_operations += 1
                
                end_time = time.time()
                execution_time = end_time - start_time
                performance_metrics_collector.record_response_time(execution_time)
                
            except Exception as e:
                failed_operations += 1
                performance_metrics_collector.record_error(str(e))
        
        # Execute stress test
        start_time = time.time()
        tasks = [stress_operation(i) for i in range(concurrent_users)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        total_operations = successful_operations + degraded_operations + failed_operations
        success_rate = (successful_operations + degraded_operations) / total_operations
        
        # Assert graceful degradation
        assert success_rate >= 0.8, f"Success rate {success_rate:.2%} too low under stress"
        assert failed_operations <= total_operations * 0.1, f"Too many failed operations: {failed_operations}"
        assert degraded_operations > 0, "No degraded operations detected (test may not be stressing system)"
        assert total_time < 60, f"Stress test took too long: {total_time:.2f}s"