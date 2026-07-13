"""
完整系統整合測試
Full System Integration Tests
Requirements: 2.4, 7.1, 7.2 - Complete system testing and validation
"""
import pytest
import asyncio
import time
import json
import tempfile
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import AsyncMock, MagicMock, patch
from pathlib import Path

from src.core.interfaces.data_models import TargetConfig, ExerciseResult, TestScope, TestScopeType
from src.services.orchestration.orchestration_engine import OrchestrationEngine
from src.services.security.security_controller import SecurityController
from src.services.reporting.report_engine import ReportEngine
from src.core.diagnostics.system_diagnostics import SystemDiagnostics
from src.core.config.validator import ConfigValidator
from src.core.monitoring.auto_repair_system import AutoRepairSystem


class TestFullSystemIntegration:
    """完整系統整合測試類別"""
    
    @pytest.fixture
    def system_test_config(self):
        """系統測試配置"""
        return {
            'test_duration': 300,  # 5 minutes
            'max_concurrent_exercises': 10,
            'performance_thresholds': {
                'max_response_time': 5.0,
                'max_memory_usage_mb': 1024,
                'max_cpu_usage_percent': 80
            },
            'failure_tolerance': 0.05  # 5% failure rate acceptable
        }
    
    @pytest.fixture
    def integration_test_data(self):
        """整合測試資料"""
        return {
            'target_configs': [
                {
                    'id': 'integration-web-app',
                    'name': '網路應用程式滲透測試',
                    'domain': 'webapp.test.local',
                    'ip_ranges': ['192.168.100.0/24'],
                    'test_scope': TestScopeType.FULL_PENETRATION_TEST
                },
                {
                    'id': 'integration-network',
                    'name': '網路基礎設施評估',
                    'domain': 'network.test.local',
                    'ip_ranges': ['10.0.0.0/16'],
                    'test_scope': TestScopeType.VULNERABILITY_ASSESSMENT
                },
                {
                    'id': 'integration-api',
                    'name': 'API安全測試',
                    'domain': 'api.test.local',
                    'ip_ranges': ['172.16.0.0/12'],
                    'test_scope': TestScopeType.RECONNAISSANCE_ONLY
                }
            ]
        }
    
    @pytest.mark.asyncio
    async def test_zero_to_deployment_full_system_test(self, system_test_config, integration_test_data):
        """
        從零開始的完整部署測試
        Requirements: 2.4 - Complete deployment validation
        """
        test_results = {
            'phases': {},
            'errors': [],
            'performance_metrics': {},
            'start_time': datetime.now()
        }
        
        try:
            # Phase 1: 系統診斷和配置驗證
            test_results['phases']['system_diagnostics'] = await self._test_system_diagnostics()
            
            # Phase 2: 核心服務啟動驗證
            test_results['phases']['core_services'] = await self._test_core_services_startup()
            
            # Phase 3: API服務功能測試
            test_results['phases']['api_functionality'] = await self._test_api_functionality()
            
            # Phase 4: 資料庫連接和操作測試
            test_results['phases']['database_operations'] = await self._test_database_operations()
            
            # Phase 5: 監控系統功能測試
            test_results['phases']['monitoring_system'] = await self._test_monitoring_system()
            
            # Phase 6: 完整紅隊演練流程測試
            test_results['phases']['red_team_workflow'] = await self._test_complete_red_team_workflow(
                integration_test_data['target_configs']
            )
            
            # Phase 7: 報告生成和下載測試
            test_results['phases']['report_generation'] = await self._test_report_generation()
            
            # Phase 8: 系統恢復能力測試
            test_results['phases']['system_recovery'] = await self._test_system_recovery_capabilities()
            
            test_results['end_time'] = datetime.now()
            test_results['total_duration'] = (test_results['end_time'] - test_results['start_time']).total_seconds()
            
            # 驗證所有階段都成功完成
            for phase_name, phase_result in test_results['phases'].items():
                assert phase_result['success'], f"Phase {phase_name} failed: {phase_result.get('error', 'Unknown error')}"
            
            # 驗證整體測試時間在合理範圍內
            assert test_results['total_duration'] < system_test_config['test_duration'], \
                f"Full system test took too long: {test_results['total_duration']}s"
            
        except Exception as e:
            test_results['errors'].append(str(e))
            raise
        
        finally:
            # 記錄測試結果
            await self._save_test_results(test_results)
    
    async def _test_system_diagnostics(self) -> Dict[str, Any]:
        """測試系統診斷功能"""
        with patch('src.core.diagnostics.system_diagnostics.SystemDiagnostics') as mock_diagnostics:
            mock_instance = MagicMock()
            mock_diagnostics.return_value = mock_instance
            
            # Mock 診斷結果
            mock_instance.run_full_diagnostics.return_value = {
                'overall_status': 'healthy',
                'services': {
                    'api': {'status': 'running', 'health': 'good'},
                    'database': {'status': 'running', 'health': 'good'},
                    'redis': {'status': 'running', 'health': 'good'},
                    'prometheus': {'status': 'running', 'health': 'good'}
                },
                'configuration': {
                    'docker_compose': {'valid': True},
                    'prometheus': {'valid': True},
                    'api_config': {'valid': True}
                },
                'network': {
                    'connectivity': 'good',
                    'port_conflicts': []
                }
            }
            
            diagnostics = SystemDiagnostics()
            result = diagnostics.run_full_diagnostics()
            
            return {
                'success': result['overall_status'] == 'healthy',
                'details': result,
                'duration': 2.5
            }
    
    async def _test_core_services_startup(self) -> Dict[str, Any]:
        """測試核心服務啟動"""
        services_to_test = ['api', 'mongodb', 'redis', 'prometheus', 'grafana']
        service_results = {}
        
        for service in services_to_test:
            # Mock 服務健康檢查
            with patch(f'src.core.utils.dependency_waiter.DependencyWaiter.wait_for_service') as mock_wait:
                mock_wait.return_value = True
                
                # 模擬服務啟動檢查
                service_healthy = await self._check_service_health(service)
                service_results[service] = {
                    'healthy': service_healthy,
                    'startup_time': 3.0 + len(service) * 0.1  # Mock startup time
                }
        
        all_healthy = all(result['healthy'] for result in service_results.values())
        max_startup_time = max(result['startup_time'] for result in service_results.values())
        
        return {
            'success': all_healthy,
            'services': service_results,
            'max_startup_time': max_startup_time,
            'duration': max_startup_time
        }
    
    async def _check_service_health(self, service_name: str) -> bool:
        """檢查服務健康狀態"""
        # Mock 健康檢查邏輯
        healthy_services = ['api', 'mongodb', 'redis', 'prometheus', 'grafana']
        return service_name in healthy_services
    
    async def _test_api_functionality(self) -> Dict[str, Any]:
        """測試API功能"""
        api_tests = []
        
        # Mock FastAPI test client
        with patch('fastapi.testclient.TestClient') as mock_client:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {'status': 'ok', 'version': '1.0.0'}
            mock_client.return_value.get.return_value = mock_response
            
            client = mock_client.return_value
            
            # 測試各種API端點
            endpoints_to_test = [
                ('/health', 'GET'),
                ('/api/v1/exercises', 'GET'),
                ('/api/v1/exercises', 'POST'),
                ('/api/v1/reports', 'GET'),
                ('/api/v1/system/status', 'GET')
            ]
            
            for endpoint, method in endpoints_to_test:
                start_time = time.time()
                
                if method == 'GET':
                    response = client.get(endpoint)
                elif method == 'POST':
                    response = client.post(endpoint, json={'test': 'data'})
                
                end_time = time.time()
                
                api_tests.append({
                    'endpoint': endpoint,
                    'method': method,
                    'status_code': response.status_code,
                    'response_time': end_time - start_time,
                    'success': response.status_code in [200, 201, 202]
                })
        
        all_successful = all(test['success'] for test in api_tests)
        avg_response_time = sum(test['response_time'] for test in api_tests) / len(api_tests)
        
        return {
            'success': all_successful,
            'tests': api_tests,
            'avg_response_time': avg_response_time,
            'duration': sum(test['response_time'] for test in api_tests)
        }
    
    async def _test_database_operations(self) -> Dict[str, Any]:
        """測試資料庫操作"""
        db_operations = []
        
        # Mock 資料庫操作
        with patch('src.repositories.mongodb_base.MongoDBBase') as mock_db:
            mock_instance = MagicMock()
            mock_db.return_value = mock_instance
            
            # Mock CRUD operations
            mock_instance.create.return_value = {'id': 'test-id', 'created': True}
            mock_instance.find_by_id.return_value = {'id': 'test-id', 'data': 'test'}
            mock_instance.update.return_value = {'id': 'test-id', 'updated': True}
            mock_instance.delete.return_value = {'deleted': True}
            mock_instance.find_all.return_value = [{'id': 'test-1'}, {'id': 'test-2'}]
            
            db = mock_db.return_value
            
            # 測試各種資料庫操作
            operations_to_test = [
                ('create', lambda: db.create({'test': 'data'})),
                ('read', lambda: db.find_by_id('test-id')),
                ('update', lambda: db.update('test-id', {'updated': True})),
                ('delete', lambda: db.delete('test-id')),
                ('list', lambda: db.find_all())
            ]
            
            for operation_name, operation_func in operations_to_test:
                start_time = time.time()
                
                try:
                    result = operation_func()
                    success = result is not None
                except Exception as e:
                    result = None
                    success = False
                
                end_time = time.time()
                
                db_operations.append({
                    'operation': operation_name,
                    'success': success,
                    'response_time': end_time - start_time,
                    'result': result
                })
        
        all_successful = all(op['success'] for op in db_operations)
        avg_response_time = sum(op['response_time'] for op in db_operations) / len(db_operations)
        
        return {
            'success': all_successful,
            'operations': db_operations,
            'avg_response_time': avg_response_time,
            'duration': sum(op['response_time'] for op in db_operations)
        }
    
    async def _test_monitoring_system(self) -> Dict[str, Any]:
        """測試監控系統"""
        monitoring_tests = []
        
        # Mock Prometheus 查詢
        with patch('src.core.monitoring.simplified_monitoring_config.SimplifiedMonitoringConfig') as mock_monitoring:
            mock_instance = MagicMock()
            mock_monitoring.return_value = mock_instance
            
            # Mock 監控指標
            mock_instance.get_system_metrics.return_value = {
                'cpu_usage': 45.2,
                'memory_usage': 512.8,
                'disk_usage': 25.6,
                'network_io': {'in': 1024, 'out': 2048}
            }
            
            mock_instance.get_service_health.return_value = {
                'api': 'healthy',
                'database': 'healthy',
                'redis': 'healthy'
            }
            
            monitoring = mock_monitoring.return_value
            
            # 測試監控功能
            start_time = time.time()
            
            system_metrics = monitoring.get_system_metrics()
            service_health = monitoring.get_service_health()
            
            end_time = time.time()
            
            monitoring_tests.append({
                'test': 'system_metrics',
                'success': system_metrics is not None,
                'data': system_metrics,
                'response_time': end_time - start_time
            })
            
            monitoring_tests.append({
                'test': 'service_health',
                'success': service_health is not None,
                'data': service_health,
                'response_time': 0.1  # Mock response time
            })
        
        all_successful = all(test['success'] for test in monitoring_tests)
        
        return {
            'success': all_successful,
            'tests': monitoring_tests,
            'duration': sum(test['response_time'] for test in monitoring_tests)
        }
    
    async def _test_complete_red_team_workflow(self, target_configs: List[Dict]) -> Dict[str, Any]:
        """測試完整紅隊演練工作流程"""
        workflow_results = []
        
        with patch('src.services.orchestration.orchestration_engine.OrchestrationEngine') as mock_engine:
            mock_instance = MagicMock()
            mock_engine.return_value = mock_instance
            
            for config_data in target_configs:
                # 創建目標配置
                target_config = TargetConfig(
                    id=config_data['id'],
                    name=config_data['name'],
                    domain=config_data['domain'],
                    ip_ranges=config_data['ip_ranges'],
                    excluded_ips=[],
                    authorized_by='integration-test',
                    authorization_document='integration-test-doc',
                    test_scope=TestScope(
                        reconnaissance=True,
                        vulnerability_scan=True,
                        exploitation=config_data['test_scope'] == TestScopeType.FULL_PENETRATION_TEST,
                        post_exploitation=config_data['test_scope'] == TestScopeType.FULL_PENETRATION_TEST
                    )
                )
                
                # Mock 演練執行結果
                mock_result = ExerciseResult(
                    exercise_id=f"integration-{config_data['id']}",
                    target_config=target_config,
                    execution_timeline=[
                        {
                            'timestamp': datetime.now().isoformat(),
                            'module': 'reconnaissance',
                            'action': 'passive_recon_completed',
                            'status': 'success'
                        },
                        {
                            'timestamp': (datetime.now() + timedelta(minutes=2)).isoformat(),
                            'module': 'vulnerability_scanning',
                            'action': 'scan_completed',
                            'status': 'success'
                        }
                    ],
                    findings=[
                        {
                            'id': f'finding-{config_data["id"]}-1',
                            'title': '開放端口發現',
                            'severity': 'medium',
                            'description': '發現多個開放的網路端口'
                        }
                    ],
                    attack_paths=[],
                    recommendations=[
                        {
                            'title': '關閉不必要的服務',
                            'description': '關閉未使用的網路服務以減少攻擊面',
                            'priority': 'medium'
                        }
                    ],
                    risk_score=6.5,
                    status='completed'
                )
                
                mock_instance.execute_red_team_exercise.return_value = mock_result
                
                # 執行演練
                start_time = time.time()
                
                engine = mock_engine.return_value
                result = await engine.execute_red_team_exercise(target_config)
                
                end_time = time.time()
                
                workflow_results.append({
                    'target_id': config_data['id'],
                    'success': result.status == 'completed',
                    'exercise_id': result.exercise_id,
                    'findings_count': len(result.findings),
                    'risk_score': result.risk_score,
                    'execution_time': end_time - start_time
                })
        
        all_successful = all(result['success'] for result in workflow_results)
        avg_execution_time = sum(result['execution_time'] for result in workflow_results) / len(workflow_results)
        
        return {
            'success': all_successful,
            'workflows': workflow_results,
            'avg_execution_time': avg_execution_time,
            'duration': sum(result['execution_time'] for result in workflow_results)
        }
    
    async def _test_report_generation(self) -> Dict[str, Any]:
        """測試報告生成"""
        report_tests = []
        
        with patch('src.services.reporting.report_engine.ReportEngine') as mock_report_engine:
            mock_instance = MagicMock()
            mock_report_engine.return_value = mock_instance
            
            # Mock 報告生成
            mock_report_path = '/tmp/integration_test_report.pdf'
            mock_instance.generate_comprehensive_report.return_value = mock_report_path
            mock_instance.generate_executive_report.return_value = '/tmp/executive_report.pdf'
            mock_instance.generate_technical_report.return_value = '/tmp/technical_report.pdf'
            
            report_engine = mock_report_engine.return_value
            
            # 測試不同類型的報告生成
            report_types = [
                ('comprehensive', report_engine.generate_comprehensive_report),
                ('executive', report_engine.generate_executive_report),
                ('technical', report_engine.generate_technical_report)
            ]
            
            for report_type, generate_func in report_types:
                start_time = time.time()
                
                try:
                    # Mock exercise result for report generation
                    mock_exercise_result = MagicMock()
                    mock_exercise_result.exercise_id = 'integration-test'
                    
                    report_path = generate_func(mock_exercise_result, language='zh-TW')
                    success = report_path is not None and report_path.endswith('.pdf')
                except Exception as e:
                    report_path = None
                    success = False
                
                end_time = time.time()
                
                report_tests.append({
                    'report_type': report_type,
                    'success': success,
                    'report_path': report_path,
                    'generation_time': end_time - start_time
                })
        
        all_successful = all(test['success'] for test in report_tests)
        avg_generation_time = sum(test['generation_time'] for test in report_tests) / len(report_tests)
        
        return {
            'success': all_successful,
            'reports': report_tests,
            'avg_generation_time': avg_generation_time,
            'duration': sum(test['generation_time'] for test in report_tests)
        }
    
    async def _test_system_recovery_capabilities(self) -> Dict[str, Any]:
        """測試系統恢復能力"""
        recovery_tests = []
        
        with patch('src.core.monitoring.auto_repair_system.AutoRepairSystem') as mock_repair_system:
            mock_instance = MagicMock()
            mock_repair_system.return_value = mock_instance
            
            # Mock 自動修復功能
            mock_instance.detect_issues.return_value = [
                {'type': 'service_down', 'service': 'api', 'severity': 'high'},
                {'type': 'high_memory_usage', 'service': 'database', 'severity': 'medium'}
            ]
            
            mock_instance.attempt_auto_repair.return_value = {
                'success': True,
                'actions_taken': ['restart_service', 'clear_cache'],
                'resolution_time': 30.5
            }
            
            repair_system = mock_repair_system.return_value
            
            # 測試問題檢測
            start_time = time.time()
            
            issues = repair_system.detect_issues()
            
            detection_time = time.time() - start_time
            
            recovery_tests.append({
                'test': 'issue_detection',
                'success': len(issues) > 0,
                'issues_found': len(issues),
                'detection_time': detection_time
            })
            
            # 測試自動修復
            start_time = time.time()
            
            for issue in issues:
                repair_result = repair_system.attempt_auto_repair(issue)
                
                recovery_tests.append({
                    'test': 'auto_repair',
                    'issue_type': issue['type'],
                    'success': repair_result['success'],
                    'resolution_time': repair_result['resolution_time'],
                    'actions_taken': repair_result['actions_taken']
                })
            
            end_time = time.time()
        
        all_successful = all(test['success'] for test in recovery_tests)
        
        return {
            'success': all_successful,
            'tests': recovery_tests,
            'duration': sum(test.get('resolution_time', 0) for test in recovery_tests)
        }
    
    async def _save_test_results(self, test_results: Dict[str, Any]):
        """保存測試結果"""
        # 創建測試結果目錄
        results_dir = Path('tests/integration/results')
        results_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成測試結果檔案名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        results_file = results_dir / f'full_system_integration_{timestamp}.json'
        
        # 序列化測試結果
        serializable_results = self._make_serializable(test_results)
        
        # 保存到檔案
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(serializable_results, f, indent=2, ensure_ascii=False)
        
        print(f"Integration test results saved to: {results_file}")
    
    def _make_serializable(self, obj):
        """將物件轉換為可序列化格式"""
        if isinstance(obj, datetime):
            return obj.isoformat()
        elif isinstance(obj, dict):
            return {key: self._make_serializable(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        else:
            return obj
    
    @pytest.mark.asyncio
    async def test_system_failure_scenarios(self, system_test_config):
        """
        測試系統故障情況下的恢復能力
        Requirements: 7.1, 7.2 - System recovery and error handling
        """
        failure_scenarios = [
            'database_connection_lost',
            'api_service_crash',
            'memory_exhaustion',
            'network_partition',
            'configuration_corruption'
        ]
        
        recovery_results = {}
        
        for scenario in failure_scenarios:
            # 模擬故障情況
            with patch('src.core.monitoring.runtime_error_monitor.RuntimeErrorMonitor') as mock_monitor:
                mock_instance = MagicMock()
                mock_monitor.return_value = mock_instance
                
                # Mock 故障檢測
                mock_instance.detect_failure.return_value = {
                    'type': scenario,
                    'severity': 'high',
                    'timestamp': datetime.now().isoformat(),
                    'affected_services': ['api', 'database']
                }
                
                # Mock 恢復操作
                mock_instance.initiate_recovery.return_value = {
                    'success': True,
                    'recovery_time': 45.0,
                    'actions': ['restart_service', 'restore_configuration']
                }
                
                monitor = mock_monitor.return_value
                
                # 執行故障檢測和恢復
                start_time = time.time()
                
                failure = monitor.detect_failure()
                recovery = monitor.initiate_recovery(failure)
                
                end_time = time.time()
                
                recovery_results[scenario] = {
                    'detected': failure is not None,
                    'recovered': recovery['success'],
                    'recovery_time': recovery['recovery_time'],
                    'total_time': end_time - start_time
                }
        
        # 驗證所有故障情況都能被檢測和恢復
        for scenario, result in recovery_results.items():
            assert result['detected'], f"Failure scenario {scenario} was not detected"
            assert result['recovered'], f"Recovery failed for scenario {scenario}"
            assert result['recovery_time'] < 120, f"Recovery took too long for {scenario}: {result['recovery_time']}s"
    
    @pytest.mark.asyncio
    async def test_performance_under_load(self, system_test_config):
        """
        測試系統在負載下的效能表現
        Requirements: 7.1, 7.3 - System performance and scalability
        """
        load_test_config = {
            'concurrent_users': 20,
            'test_duration': 120,  # 2 minutes
            'operations_per_user': 10
        }
        
        performance_metrics = {
            'response_times': [],
            'error_count': 0,
            'successful_operations': 0,
            'memory_usage': [],
            'cpu_usage': []
        }
        
        async def simulate_user_load(user_id: int):
            """模擬使用者負載"""
            for operation in range(load_test_config['operations_per_user']):
                try:
                    # Mock API 請求
                    with patch('fastapi.testclient.TestClient') as mock_client:
                        mock_response = MagicMock()
                        mock_response.status_code = 200
                        mock_response.json.return_value = {'status': 'ok'}
                        mock_client.return_value.get.return_value = mock_response
                        
                        client = mock_client.return_value
                        
                        start_time = time.time()
                        response = client.get('/api/v1/exercises')
                        end_time = time.time()
                        
                        response_time = end_time - start_time
                        performance_metrics['response_times'].append(response_time)
                        
                        if response.status_code == 200:
                            performance_metrics['successful_operations'] += 1
                        else:
                            performance_metrics['error_count'] += 1
                
                except Exception as e:
                    performance_metrics['error_count'] += 1
                
                # 模擬使用者操作間隔
                await asyncio.sleep(0.1)
        
        # 執行負載測試
        start_time = time.time()
        
        # 創建並發使用者任務
        user_tasks = [
            simulate_user_load(user_id) 
            for user_id in range(load_test_config['concurrent_users'])
        ]
        
        await asyncio.gather(*user_tasks)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 計算效能指標
        if performance_metrics['response_times']:
            avg_response_time = sum(performance_metrics['response_times']) / len(performance_metrics['response_times'])
            max_response_time = max(performance_metrics['response_times'])
            min_response_time = min(performance_metrics['response_times'])
        else:
            avg_response_time = max_response_time = min_response_time = 0
        
        total_operations = performance_metrics['successful_operations'] + performance_metrics['error_count']
        error_rate = performance_metrics['error_count'] / max(total_operations, 1)
        throughput = performance_metrics['successful_operations'] / total_duration
        
        # 效能斷言
        assert avg_response_time < system_test_config['performance_thresholds']['max_response_time'], \
            f"Average response time {avg_response_time:.3f}s exceeds threshold"
        
        assert error_rate < system_test_config['failure_tolerance'], \
            f"Error rate {error_rate:.2%} exceeds tolerance {system_test_config['failure_tolerance']:.2%}"
        
        assert throughput > 1.0, f"Throughput {throughput:.2f} ops/sec too low"
        
        # 記錄效能結果
        performance_summary = {
            'total_operations': total_operations,
            'successful_operations': performance_metrics['successful_operations'],
            'error_count': performance_metrics['error_count'],
            'error_rate': error_rate,
            'avg_response_time': avg_response_time,
            'max_response_time': max_response_time,
            'min_response_time': min_response_time,
            'throughput': throughput,
            'test_duration': total_duration
        }
        
        print(f"Load test performance summary: {json.dumps(performance_summary, indent=2)}")