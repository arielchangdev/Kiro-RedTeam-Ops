"""
Load testing integration tests
負載測試整合
"""
import pytest
import asyncio
import time
import statistics
from typing import List, Dict, Any
from unittest.mock import AsyncMock, MagicMock, patch
from concurrent.futures import ThreadPoolExecutor

from src.core.monitoring.performance_monitor import PerformanceMonitor, MetricType
from src.services.orchestration.orchestration_engine import OrchestrationEngine
from src.core.interfaces.data_models import TargetConfig


class TestLoadTesting:
    """負載測試"""
    
    @pytest.fixture
    def performance_monitor(self):
        """效能監控器"""
        return PerformanceMonitor()
    
    @pytest.mark.asyncio
    async def test_api_load_testing(self, load_test_scenarios, performance_monitor):
        """測試API負載"""
        scenario = load_test_scenarios['medium_load']
        concurrent_users = scenario['concurrent_users']
        duration = min(scenario['duration'], 30)  # 限制測試時間
        requests_per_second = scenario['requests_per_second']
        
        completed_requests = 0
        failed_requests = 0
        response_times = []
        
        async def api_request(request_id: int):
            """模擬API請求"""
            nonlocal completed_requests, failed_requests
            
            try:
                start_time = time.time()
                
                # 模擬API處理時間
                processing_time = 0.05 + (request_id % 10) * 0.01  # 50-150ms
                await asyncio.sleep(processing_time)
                
                end_time = time.time()
                response_time = end_time - start_time
                response_times.append(response_time)
                
                performance_monitor.record_metric(MetricType.RESPONSE_TIME, response_time)
                completed_requests += 1
                
            except Exception as e:
                failed_requests += 1
                performance_monitor.record_metric(MetricType.ERROR_RATE, 1.0)
        
        # 執行負載測試
        start_time = time.time()
        request_id = 0
        
        while time.time() - start_time < duration:
            # 批次發送請求
            batch_size = min(concurrent_users, requests_per_second // 10)
            tasks = []
            
            for _ in range(batch_size):
                tasks.append(api_request(request_id))
                request_id += 1
            
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(0.1)  # 控制請求頻率
        
        total_time = time.time() - start_time
        total_requests = completed_requests + failed_requests
        
        # 分析結果
        if response_times:
            avg_response_time = statistics.mean(response_times)
            p95_response_time = sorted(response_times)[int(len(response_times) * 0.95)]
            throughput = completed_requests / total_time
            error_rate = failed_requests / total_requests if total_requests > 0 else 0
            
            # 記錄負載測試指標
            performance_monitor.record_metric(MetricType.THROUGHPUT, throughput)
            performance_monitor.record_metric(MetricType.ERROR_RATE, error_rate)
            
            # 驗證負載測試結果
            assert avg_response_time < 0.5, f"Average response time {avg_response_time:.3f}s too high"
            assert p95_response_time < 1.0, f"95th percentile response time {p95_response_time:.3f}s too high"
            assert throughput >= 10, f"Throughput {throughput:.1f} req/sec too low"
            assert error_rate < 0.05, f"Error rate {error_rate:.2%} too high"
            assert completed_requests > 0, "No requests completed successfully"
    
    @pytest.mark.asyncio
    async def test_database_load_testing(self, performance_monitor):
        """測試資料庫負載"""
        concurrent_operations = 20
        operations_per_type = 50
        
        operation_times = {
            'create': [],
            'read': [],
            'update': [],
            'delete': []
        }
        
        async def database_operation(operation_type: str, operation_id: int):
            """模擬資料庫操作"""
            start_time = time.time()
            
            # 模擬不同操作的處理時間
            processing_times = {
                'create': 0.08,
                'read': 0.03,
                'update': 0.06,
                'delete': 0.05
            }
            
            await asyncio.sleep(processing_times[operation_type])
            
            end_time = time.time()
            operation_time = end_time - start_time
            operation_times[operation_type].append(operation_time)
            
            performance_monitor.record_metric(
                MetricType.DATABASE_OPERATION, 
                operation_time,
                {'operation': operation_type, 'id': operation_id}
            )
        
        # 執行並發資料庫操作
        all_tasks = []
        
        for operation_type in operation_times.keys():
            for i in range(operations_per_type):
                all_tasks.append(database_operation(operation_type, i))
        
        start_time = time.time()
        await asyncio.gather(*all_tasks)
        total_time = time.time() - start_time
        
        # 分析結果
        total_operations = sum(len(times) for times in operation_times.values())
        overall_throughput = total_operations / total_time
        
        performance_monitor.record_metric(MetricType.THROUGHPUT, overall_throughput)
        
        # 驗證各操作類型的效能
        for operation_type, times in operation_times.items():
            if times:
                avg_time = statistics.mean(times)
                max_time = max(times)
                
                # 根據操作類型設定不同的閾值
                thresholds = {
                    'create': 0.15,
                    'read': 0.08,
                    'update': 0.12,
                    'delete': 0.10
                }
                
                assert avg_time < thresholds[operation_type], \
                    f"{operation_type} average time {avg_time:.3f}s exceeds threshold {thresholds[operation_type]}s"
                assert max_time < thresholds[operation_type] * 2, \
                    f"{operation_type} max time {max_time:.3f}s too high"
        
        # 驗證整體吞吐量
        assert overall_throughput >= 100, f"Database throughput {overall_throughput:.1f} ops/sec too low"
    
    @pytest.mark.asyncio
    async def test_memory_stress_testing(self, performance_monitor):
        """測試記憶體壓力"""
        memory_allocations = []
        max_memory_mb = 100  # 限制測試記憶體使用
        
        try:
            # 逐步增加記憶體使用
            for i in range(10):
                # 分配記憶體（模擬）
                allocation_size = 10 * 1024 * 1024  # 10MB
                memory_data = bytearray(allocation_size)
                memory_allocations.append(memory_data)
                
                # 記錄記憶體使用量
                current_memory = (i + 1) * 10  # MB
                performance_monitor.record_metric(MetricType.MEMORY_USAGE, current_memory)
                
                # 檢查記憶體限制
                if current_memory >= max_memory_mb:
                    break
                
                await asyncio.sleep(0.1)
            
            # 驗證記憶體監控
            memory_metrics = performance_monitor.metrics[MetricType.MEMORY_USAGE]
            assert len(memory_metrics) > 0, "No memory metrics recorded"
            
            # 檢查記憶體使用趨勢
            memory_values = [m.value for m in memory_metrics]
            assert memory_values[-1] > memory_values[0], "Memory usage should increase"
            
            # 驗證記憶體告警
            if max(memory_values) > 512:  # 超過預設閾值
                assert len(performance_monitor.active_alerts) > 0, "Memory alert should be triggered"
        
        finally:
            # 清理記憶體
            memory_allocations.clear()
    
    @pytest.mark.asyncio
    async def test_cpu_stress_testing(self, performance_monitor):
        """測試CPU壓力"""
        cpu_intensive_tasks = []
        duration = 5  # 5秒測試
        
        def cpu_intensive_work(work_id: int):
            """CPU密集型工作"""
            start_time = time.time()
            result = 0
            
            # 執行計算密集型操作
            while time.time() - start_time < 0.5:  # 500ms工作
                for i in range(1000):
                    result += i ** 2
            
            return result
        
        # 使用線程池執行CPU密集型任務
        with ThreadPoolExecutor(max_workers=4) as executor:
            start_time = time.time()
            
            while time.time() - start_time < duration:
                # 提交CPU密集型任務
                future = executor.submit(cpu_intensive_work, len(cpu_intensive_tasks))
                cpu_intensive_tasks.append(future)
                
                # 模擬CPU使用率記錄
                elapsed = time.time() - start_time
                simulated_cpu = min(90, 20 + elapsed * 10)  # 逐漸增加到90%
                performance_monitor.record_metric(MetricType.CPU_USAGE, simulated_cpu)
                
                await asyncio.sleep(0.2)
            
            # 等待所有任務完成
            for future in cpu_intensive_tasks:
                future.result()
        
        # 驗證CPU監控
        cpu_metrics = performance_monitor.metrics[MetricType.CPU_USAGE]
        assert len(cpu_metrics) > 0, "No CPU metrics recorded"
        
        # 檢查CPU使用率趨勢
        cpu_values = [m.value for m in cpu_metrics]
        max_cpu = max(cpu_values)
        
        # 驗證CPU告警
        if max_cpu > 70:  # 超過預設警告閾值
            cpu_alerts = [a for a in performance_monitor.active_alerts.values() 
                         if a.metric_type == MetricType.CPU_USAGE]
            assert len(cpu_alerts) > 0, "CPU alert should be triggered"
    
    @pytest.mark.asyncio
    async def test_end_to_end_load_testing(self, load_test_scenarios, performance_monitor):
        """測試端到端負載"""
        scenario = load_test_scenarios['light_load']
        concurrent_exercises = scenario['concurrent_users']
        
        completed_exercises = []
        failed_exercises = []
        
        async def execute_full_exercise(exercise_id: int):
            """執行完整演練"""
            try:
                start_time = time.time()
                
                # 模擬完整演練流程
                phases = [
                    ('reconnaissance', 0.5),
                    ('vulnerability_scan', 0.8),
                    ('exploitation', 1.2),
                    ('persistence', 0.6),
                    ('exfiltration', 0.4),
                    ('reporting', 0.3)
                ]
                
                for phase_name, phase_duration in phases:
                    phase_start = time.time()
                    await asyncio.sleep(phase_duration * 0.1)  # 縮短測試時間
                    phase_end = time.time()
                    
                    performance_monitor.record_metric(
                        MetricType.RESPONSE_TIME,
                        phase_end - phase_start,
                        {'phase': phase_name, 'exercise_id': exercise_id}
                    )
                
                end_time = time.time()
                total_time = end_time - start_time
                
                completed_exercises.append({
                    'exercise_id': exercise_id,
                    'total_time': total_time,
                    'phases_completed': len(phases)
                })
                
                performance_monitor.record_metric(MetricType.RESPONSE_TIME, total_time)
                
            except Exception as e:
                failed_exercises.append({
                    'exercise_id': exercise_id,
                    'error': str(e)
                })
        
        # 執行並發演練
        start_time = time.time()
        tasks = [execute_full_exercise(i) for i in range(concurrent_exercises)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # 分析結果
        success_rate = len(completed_exercises) / concurrent_exercises
        avg_exercise_time = statistics.mean([ex['total_time'] for ex in completed_exercises]) if completed_exercises else 0
        throughput = len(completed_exercises) / total_time
        
        performance_monitor.record_metric(MetricType.THROUGHPUT, throughput)
        performance_monitor.record_metric(MetricType.ERROR_RATE, len(failed_exercises) / concurrent_exercises)
        
        # 驗證端到端效能
        assert success_rate >= 0.9, f"Success rate {success_rate:.2%} too low"
        assert avg_exercise_time < 10.0, f"Average exercise time {avg_exercise_time:.2f}s too high"
        assert throughput >= 0.5, f"Exercise throughput {throughput:.2f} exercises/sec too low"
        assert len(failed_exercises) == 0, f"Failed exercises: {failed_exercises}"
    
    @pytest.mark.asyncio
    async def test_performance_degradation_detection(self, performance_monitor):
        """測試效能降級檢測"""
        baseline_response_times = []
        degraded_response_times = []
        
        # 建立基準效能
        for i in range(20):
            response_time = 0.1 + (i % 5) * 0.01  # 100-140ms
            baseline_response_times.append(response_time)
            performance_monitor.record_metric(MetricType.RESPONSE_TIME, response_time)
            await asyncio.sleep(0.01)
        
        baseline_avg = statistics.mean(baseline_response_times)
        
        # 模擬效能降級
        await asyncio.sleep(0.1)
        
        for i in range(20):
            response_time = 0.3 + (i % 5) * 0.02  # 300-380ms (降級)
            degraded_response_times.append(response_time)
            performance_monitor.record_metric(MetricType.RESPONSE_TIME, response_time)
            await asyncio.sleep(0.01)
        
        degraded_avg = statistics.mean(degraded_response_times)
        
        # 驗證降級檢測
        assert degraded_avg > baseline_avg * 2, "Performance degradation not significant enough for test"
        
        # 檢查告警觸發
        response_time_alerts = [
            a for a in performance_monitor.active_alerts.values()
            if a.metric_type == MetricType.RESPONSE_TIME
        ]
        assert len(response_time_alerts) > 0, "Performance degradation alert should be triggered"
        
        # 驗證告警等級
        critical_alerts = [a for a in response_time_alerts if a.level.value == 'critical']
        warning_alerts = [a for a in response_time_alerts if a.level.value == 'warning']
        assert len(critical_alerts) > 0 or len(warning_alerts) > 0, "No appropriate alerts triggered"
    
    def test_load_test_report_generation(self, performance_monitor):
        """測試負載測試報告生成"""
        # 模擬負載測試資料
        test_metrics = [
            (MetricType.RESPONSE_TIME, [0.1, 0.15, 0.2, 0.18, 0.12]),
            (MetricType.THROUGHPUT, [25, 30, 28, 32, 29]),
            (MetricType.ERROR_RATE, [0.01, 0.02, 0.015, 0.008, 0.012]),
            (MetricType.MEMORY_USAGE, [256, 280, 290, 275, 260]),
            (MetricType.CPU_USAGE, [45, 52, 48, 55, 50])
        ]
        
        for metric_type, values in test_metrics:
            for value in values:
                performance_monitor.record_metric(metric_type, value)
        
        # 生成負載測試報告
        report = performance_monitor.get_performance_report(duration_hours=1)
        
        # 驗證報告內容
        assert 'report_timestamp' in report
        assert 'metrics_analysis' in report
        assert 'recommendations' in report
        
        # 驗證各指標分析
        for metric_type, _ in test_metrics:
            metric_key = metric_type.value
            assert metric_key in report['metrics_analysis']
            
            analysis = report['metrics_analysis'][metric_key]
            assert analysis['count'] == 5
            assert 'average' in analysis
            assert 'max' in analysis
            assert 'min' in analysis
        
        # 驗證系統健康狀態
        health = report['system_health']
        assert 'overall_status' in health
        assert 'active_alerts' in health
        assert 'metrics_summary' in health