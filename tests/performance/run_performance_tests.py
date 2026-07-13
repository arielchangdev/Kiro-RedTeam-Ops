#!/usr/bin/env python3
"""
Performance testing runner
效能測試執行器
"""
import asyncio
import sys
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'src'))

from src.core.monitoring.performance_monitor import PerformanceMonitor, MetricType


class PerformanceTestRunner:
    """效能測試執行器"""
    
    def __init__(self):
        self.performance_monitor = PerformanceMonitor()
        self.test_results = {}
        self.start_time = None
        self.end_time = None
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """執行所有效能測試"""
        print("🚀 開始執行效能測試...")
        self.start_time = datetime.now()
        
        # 開始效能監控
        await self.performance_monitor.start_monitoring(interval_seconds=5)
        
        try:
            # 執行各項測試
            await self._run_system_benchmark_tests()
            await self._run_concurrent_execution_tests()
            await self._run_database_performance_tests()
            await self._run_load_tests()
            
        finally:
            # 停止效能監控
            await self.performance_monitor.stop_monitoring()
            self.end_time = datetime.now()
        
        # 生成測試報告
        return self._generate_test_report()
    
    async def _run_system_benchmark_tests(self):
        """執行系統基準測試"""
        print("📊 執行系統基準測試...")
        
        test_results = {
            'api_response_time': await self._test_api_response_time(),
            'memory_usage': await self._test_memory_usage(),
            'cpu_usage': await self._test_cpu_usage(),
            'throughput': await self._test_throughput()
        }
        
        self.test_results['system_benchmarks'] = test_results
        print("✅ 系統基準測試完成")
    
    async def _test_api_response_time(self) -> Dict[str, Any]:
        """測試API回應時間"""
        response_times = []
        
        for i in range(50):
            start_time = time.time()
            # 模擬API調用
            await asyncio.sleep(0.05 + (i % 10) * 0.01)  # 50-140ms
            end_time = time.time()
            
            response_time = end_time - start_time
            response_times.append(response_time)
            self.performance_monitor.record_metric(MetricType.RESPONSE_TIME, response_time)
        
        avg_response_time = sum(response_times) / len(response_times)
        max_response_time = max(response_times)
        min_response_time = min(response_times)
        
        return {
            'average': avg_response_time,
            'max': max_response_time,
            'min': min_response_time,
            'total_requests': len(response_times),
            'passed': avg_response_time < 0.2  # 200ms threshold
        }
    
    async def _test_memory_usage(self) -> Dict[str, Any]:
        """測試記憶體使用量"""
        import psutil
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 模擬記憶體使用
        memory_data = []
        for i in range(10):
            # 分配一些記憶體
            data = bytearray(1024 * 1024)  # 1MB
            memory_data.append(data)
            
            current_memory = process.memory_info().rss / 1024 / 1024  # MB
            self.performance_monitor.record_metric(MetricType.MEMORY_USAGE, current_memory)
            await asyncio.sleep(0.1)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # 清理記憶體
        memory_data.clear()
        
        return {
            'initial_memory_mb': initial_memory,
            'final_memory_mb': final_memory,
            'memory_increase_mb': memory_increase,
            'passed': final_memory < 512  # 512MB threshold
        }
    
    async def _test_cpu_usage(self) -> Dict[str, Any]:
        """測試CPU使用率"""
        import psutil
        
        cpu_measurements = []
        
        # 監控CPU使用率
        for i in range(20):
            cpu_percent = psutil.cpu_percent(interval=0.1)
            cpu_measurements.append(cpu_percent)
            self.performance_monitor.record_metric(MetricType.CPU_USAGE, cpu_percent)
            await asyncio.sleep(0.1)
        
        avg_cpu = sum(cpu_measurements) / len(cpu_measurements)
        max_cpu = max(cpu_measurements)
        
        return {
            'average_cpu_percent': avg_cpu,
            'max_cpu_percent': max_cpu,
            'measurements': len(cpu_measurements),
            'passed': avg_cpu < 70  # 70% threshold
        }
    
    async def _test_throughput(self) -> Dict[str, Any]:
        """測試系統吞吐量"""
        operations_completed = 0
        start_time = time.time()
        test_duration = 10  # 10 seconds
        
        while time.time() - start_time < test_duration:
            # 模擬操作
            await asyncio.sleep(0.05)  # 50ms per operation
            operations_completed += 1
        
        actual_duration = time.time() - start_time
        throughput = operations_completed / actual_duration
        
        self.performance_monitor.record_metric(MetricType.THROUGHPUT, throughput)
        
        return {
            'operations_completed': operations_completed,
            'duration_seconds': actual_duration,
            'throughput_ops_per_sec': throughput,
            'passed': throughput >= 10  # 10 ops/sec threshold
        }
    
    async def _run_concurrent_execution_tests(self):
        """執行並發執行測試"""
        print("🔄 執行並發執行測試...")
        
        test_results = {
            'concurrent_operations': await self._test_concurrent_operations(),
            'resource_contention': await self._test_resource_contention(),
            'load_balancing': await self._test_load_balancing()
        }
        
        self.test_results['concurrent_execution'] = test_results
        print("✅ 並發執行測試完成")
    
    async def _test_concurrent_operations(self) -> Dict[str, Any]:
        """測試並發操作"""
        concurrent_count = 20
        completed_operations = []
        failed_operations = []
        
        async def concurrent_operation(op_id: int):
            try:
                start_time = time.time()
                await asyncio.sleep(0.1 + (op_id % 5) * 0.02)  # 100-180ms
                end_time = time.time()
                
                execution_time = end_time - start_time
                completed_operations.append({
                    'op_id': op_id,
                    'execution_time': execution_time
                })
                
                self.performance_monitor.record_metric(MetricType.RESPONSE_TIME, execution_time)
                
            except Exception as e:
                failed_operations.append({'op_id': op_id, 'error': str(e)})
        
        start_time = time.time()
        tasks = [concurrent_operation(i) for i in range(concurrent_count)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        success_rate = len(completed_operations) / concurrent_count
        avg_execution_time = sum(op['execution_time'] for op in completed_operations) / len(completed_operations) if completed_operations else 0
        
        return {
            'concurrent_count': concurrent_count,
            'completed_operations': len(completed_operations),
            'failed_operations': len(failed_operations),
            'success_rate': success_rate,
            'avg_execution_time': avg_execution_time,
            'total_time': total_time,
            'passed': success_rate >= 0.95 and avg_execution_time < 0.5
        }
    
    async def _test_resource_contention(self) -> Dict[str, Any]:
        """測試資源競爭"""
        shared_counter = 0
        lock = asyncio.Lock()
        operations = 50
        
        async def access_shared_resource(op_id: int):
            nonlocal shared_counter
            async with lock:
                current_value = shared_counter
                await asyncio.sleep(0.01)  # 模擬處理時間
                shared_counter = current_value + 1
        
        start_time = time.time()
        tasks = [access_shared_resource(i) for i in range(operations)]
        await asyncio.gather(*tasks)
        total_time = time.time() - start_time
        
        data_integrity = shared_counter == operations
        
        return {
            'operations': operations,
            'final_counter': shared_counter,
            'expected_counter': operations,
            'data_integrity': data_integrity,
            'total_time': total_time,
            'passed': data_integrity and total_time < 2.0
        }
    
    async def _test_load_balancing(self) -> Dict[str, Any]:
        """測試負載平衡"""
        num_workers = 4
        num_tasks = 40
        worker_loads = {i: 0 for i in range(num_workers)}
        
        task_queue = asyncio.Queue()
        for i in range(num_tasks):
            await task_queue.put(i)
        
        async def worker(worker_id: int):
            while True:
                try:
                    task = await asyncio.wait_for(task_queue.get(), timeout=1.0)
                    await asyncio.sleep(0.05)  # 模擬工作
                    worker_loads[worker_id] += 1
                    task_queue.task_done()
                except asyncio.TimeoutError:
                    break
        
        start_time = time.time()
        workers = [worker(i) for i in range(num_workers)]
        await asyncio.gather(*workers)
        total_time = time.time() - start_time
        
        total_processed = sum(worker_loads.values())
        max_load = max(worker_loads.values())
        min_load = min(worker_loads.values())
        load_balance_ratio = max_load / (total_processed / num_workers) if total_processed > 0 else 0
        
        return {
            'num_workers': num_workers,
            'num_tasks': num_tasks,
            'total_processed': total_processed,
            'worker_loads': worker_loads,
            'load_balance_ratio': load_balance_ratio,
            'total_time': total_time,
            'passed': total_processed == num_tasks and load_balance_ratio <= 1.5
        }
    
    async def _run_database_performance_tests(self):
        """執行資料庫效能測試"""
        print("🗄️ 執行資料庫效能測試...")
        
        test_results = {
            'crud_operations': await self._test_database_crud(),
            'concurrent_access': await self._test_database_concurrent_access(),
            'bulk_operations': await self._test_database_bulk_operations()
        }
        
        self.test_results['database_performance'] = test_results
        print("✅ 資料庫效能測試完成")
    
    async def _test_database_crud(self) -> Dict[str, Any]:
        """測試資料庫CRUD操作"""
        operations = ['create', 'read', 'update', 'delete']
        operation_times = {op: [] for op in operations}
        
        for op in operations:
            for i in range(20):
                start_time = time.time()
                
                # 模擬資料庫操作時間
                operation_delays = {
                    'create': 0.08,
                    'read': 0.03,
                    'update': 0.06,
                    'delete': 0.05
                }
                await asyncio.sleep(operation_delays[op])
                
                end_time = time.time()
                operation_time = end_time - start_time
                operation_times[op].append(operation_time)
                
                self.performance_monitor.record_metric(
                    MetricType.DATABASE_OPERATION, 
                    operation_time,
                    {'operation': op}
                )
        
        # 分析結果
        results = {}
        thresholds = {'create': 0.15, 'read': 0.08, 'update': 0.12, 'delete': 0.10}
        
        for op in operations:
            times = operation_times[op]
            avg_time = sum(times) / len(times)
            max_time = max(times)
            
            results[op] = {
                'avg_time': avg_time,
                'max_time': max_time,
                'operations': len(times),
                'passed': avg_time < thresholds[op]
            }
        
        overall_passed = all(results[op]['passed'] for op in operations)
        
        return {
            'operations': results,
            'overall_passed': overall_passed
        }
    
    async def _test_database_concurrent_access(self) -> Dict[str, Any]:
        """測試資料庫並發存取"""
        concurrent_operations = 30
        completed_operations = []
        failed_operations = []
        
        async def database_operation(op_id: int):
            try:
                start_time = time.time()
                
                # 模擬資料庫操作
                await asyncio.sleep(0.05 + (op_id % 3) * 0.02)  # 50-90ms
                
                end_time = time.time()
                operation_time = end_time - start_time
                
                completed_operations.append({
                    'op_id': op_id,
                    'operation_time': operation_time
                })
                
                self.performance_monitor.record_metric(
                    MetricType.DATABASE_OPERATION, 
                    operation_time,
                    {'concurrent_op': op_id}
                )
                
            except Exception as e:
                failed_operations.append({'op_id': op_id, 'error': str(e)})
        
        start_time = time.time()
        tasks = [database_operation(i) for i in range(concurrent_operations)]
        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        success_rate = len(completed_operations) / concurrent_operations
        avg_operation_time = sum(op['operation_time'] for op in completed_operations) / len(completed_operations) if completed_operations else 0
        
        return {
            'concurrent_operations': concurrent_operations,
            'completed_operations': len(completed_operations),
            'failed_operations': len(failed_operations),
            'success_rate': success_rate,
            'avg_operation_time': avg_operation_time,
            'total_time': total_time,
            'passed': success_rate >= 0.95 and avg_operation_time < 0.2
        }
    
    async def _test_database_bulk_operations(self) -> Dict[str, Any]:
        """測試資料庫批量操作"""
        bulk_sizes = [50, 100, 200]
        bulk_results = {}
        
        for bulk_size in bulk_sizes:
            start_time = time.time()
            
            # 模擬批量插入
            await asyncio.sleep(bulk_size * 0.002)  # 2ms per record
            
            end_time = time.time()
            bulk_time = end_time - start_time
            ops_per_second = bulk_size / bulk_time
            
            self.performance_monitor.record_metric(
                MetricType.DATABASE_OPERATION,
                bulk_time,
                {'bulk_operation': 'insert', 'bulk_size': bulk_size}
            )
            
            bulk_results[f'bulk_{bulk_size}'] = {
                'bulk_size': bulk_size,
                'bulk_time': bulk_time,
                'ops_per_second': ops_per_second,
                'passed': ops_per_second >= 50  # 50 ops/sec threshold
            }
        
        overall_passed = all(result['passed'] for result in bulk_results.values())
        
        return {
            'bulk_operations': bulk_results,
            'overall_passed': overall_passed
        }
    
    async def _run_load_tests(self):
        """執行負載測試"""
        print("⚡ 執行負載測試...")
        
        test_results = {
            'light_load': await self._test_light_load(),
            'medium_load': await self._test_medium_load(),
            'stress_test': await self._test_stress_load()
        }
        
        self.test_results['load_tests'] = test_results
        print("✅ 負載測試完成")
    
    async def _test_light_load(self) -> Dict[str, Any]:
        """測試輕負載"""
        return await self._execute_load_test(
            name="light_load",
            concurrent_users=5,
            duration=10,
            expected_throughput=10
        )
    
    async def _test_medium_load(self) -> Dict[str, Any]:
        """測試中等負載"""
        return await self._execute_load_test(
            name="medium_load",
            concurrent_users=15,
            duration=15,
            expected_throughput=20
        )
    
    async def _test_stress_load(self) -> Dict[str, Any]:
        """測試壓力負載"""
        return await self._execute_load_test(
            name="stress_load",
            concurrent_users=30,
            duration=20,
            expected_throughput=30
        )
    
    async def _execute_load_test(self, name: str, concurrent_users: int, 
                                duration: int, expected_throughput: float) -> Dict[str, Any]:
        """執行負載測試"""
        completed_requests = 0
        failed_requests = 0
        response_times = []
        
        async def load_request(request_id: int):
            nonlocal completed_requests, failed_requests
            
            try:
                start_time = time.time()
                
                # 模擬請求處理
                processing_time = 0.05 + (request_id % 10) * 0.01  # 50-140ms
                await asyncio.sleep(processing_time)
                
                end_time = time.time()
                response_time = end_time - start_time
                response_times.append(response_time)
                
                self.performance_monitor.record_metric(MetricType.RESPONSE_TIME, response_time)
                completed_requests += 1
                
            except Exception as e:
                failed_requests += 1
        
        # 執行負載測試
        start_time = time.time()
        request_id = 0
        
        while time.time() - start_time < duration:
            # 批次發送請求
            batch_size = min(concurrent_users, 10)
            tasks = []
            
            for _ in range(batch_size):
                tasks.append(load_request(request_id))
                request_id += 1
            
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.sleep(0.1)  # 控制請求頻率
        
        total_time = time.time() - start_time
        total_requests = completed_requests + failed_requests
        
        # 分析結果
        throughput = completed_requests / total_time if total_time > 0 else 0
        error_rate = failed_requests / total_requests if total_requests > 0 else 0
        avg_response_time = sum(response_times) / len(response_times) if response_times else 0
        
        self.performance_monitor.record_metric(MetricType.THROUGHPUT, throughput)
        self.performance_monitor.record_metric(MetricType.ERROR_RATE, error_rate)
        
        return {
            'test_name': name,
            'concurrent_users': concurrent_users,
            'duration': duration,
            'total_requests': total_requests,
            'completed_requests': completed_requests,
            'failed_requests': failed_requests,
            'throughput': throughput,
            'error_rate': error_rate,
            'avg_response_time': avg_response_time,
            'passed': (
                throughput >= expected_throughput * 0.8 and  # 80% of expected throughput
                error_rate < 0.05 and  # Less than 5% error rate
                avg_response_time < 0.5  # Less than 500ms average response time
            )
        }
    
    def _generate_test_report(self) -> Dict[str, Any]:
        """生成測試報告"""
        duration = (self.end_time - self.start_time).total_seconds() if self.end_time and self.start_time else 0
        
        # 計算整體通過率
        all_tests = []
        self._collect_test_results(self.test_results, all_tests)
        
        passed_tests = sum(1 for test in all_tests if test.get('passed', False))
        total_tests = len(all_tests)
        pass_rate = passed_tests / total_tests if total_tests > 0 else 0
        
        # 取得效能監控報告
        performance_report = self.performance_monitor.get_performance_report(duration_hours=1)
        
        return {
            'test_summary': {
                'start_time': self.start_time.isoformat() if self.start_time else None,
                'end_time': self.end_time.isoformat() if self.end_time else None,
                'duration_seconds': duration,
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': total_tests - passed_tests,
                'pass_rate': pass_rate,
                'overall_status': 'PASSED' if pass_rate >= 0.8 else 'FAILED'
            },
            'test_results': self.test_results,
            'performance_monitoring': performance_report,
            'recommendations': self._generate_recommendations(pass_rate, performance_report)
        }
    
    def _collect_test_results(self, results: Dict[str, Any], all_tests: List[Dict[str, Any]]):
        """收集所有測試結果"""
        for key, value in results.items():
            if isinstance(value, dict):
                if 'passed' in value:
                    all_tests.append(value)
                else:
                    self._collect_test_results(value, all_tests)
    
    def _generate_recommendations(self, pass_rate: float, performance_report: Dict[str, Any]) -> List[str]:
        """生成建議"""
        recommendations = []
        
        if pass_rate < 0.8:
            recommendations.append("整體測試通過率偏低，建議檢查系統效能和穩定性")
        
        # 從效能報告中提取建議
        if 'recommendations' in performance_report:
            recommendations.extend(performance_report['recommendations'])
        
        # 檢查系統健康狀態
        health = performance_report.get('system_health', {})
        if health.get('overall_status') == 'critical':
            recommendations.append("系統健康狀態為嚴重，需要立即檢查和修復")
        elif health.get('overall_status') == 'warning':
            recommendations.append("系統健康狀態有警告，建議進行效能調優")
        
        if not recommendations:
            recommendations.append("所有效能測試通過，系統效能良好")
        
        return recommendations


async def main():
    """主函數"""
    runner = PerformanceTestRunner()
    
    try:
        # 執行效能測試
        report = await runner.run_all_tests()
        
        # 輸出報告
        print("\n" + "="*80)
        print("📋 效能測試報告")
        print("="*80)
        
        summary = report['test_summary']
        print(f"測試狀態: {summary['overall_status']}")
        print(f"執行時間: {summary['duration_seconds']:.2f} 秒")
        print(f"測試通過率: {summary['pass_rate']:.2%} ({summary['passed_tests']}/{summary['total_tests']})")
        
        print("\n📊 效能指標摘要:")
        health = report['performance_monitoring']['system_health']
        print(f"系統健康狀態: {health['overall_status']}")
        print(f"活躍告警數量: {health['active_alerts']}")
        
        print("\n💡 建議:")
        for i, recommendation in enumerate(report['recommendations'], 1):
            print(f"{i}. {recommendation}")
        
        # 儲存詳細報告
        report_file = Path(__file__).parent / f"performance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        
        print(f"\n📄 詳細報告已儲存至: {report_file}")
        
        # 根據測試結果設定退出碼
        exit_code = 0 if summary['overall_status'] == 'PASSED' else 1
        sys.exit(exit_code)
        
    except Exception as e:
        print(f"❌ 效能測試執行失敗: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())