#!/usr/bin/env python3
"""
部署後驗證測試腳本
Post-deployment validation test script

此腳本執行部署後的完整驗證測試，包括：
- 服務啟動和健康狀態驗證
- API端點和功能測試
- 監控和告警功能驗證
- 完整的部署驗證測試套件

This script performs comprehensive post-deployment validation including:
- Service startup and health status verification
- API endpoint and functionality testing
- Monitoring and alerting functionality verification
- Complete deployment validation test suite
"""

import os
import sys
import json
import time
import socket
import requests
import subprocess
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import asyncio
import aiohttp


class PostDeploymentTester:
    """部署後測試器"""
    
    def __init__(self):
        self.services = {
            'redteam-api': {
                'port': 8000,
                'health_endpoint': 'http://localhost:8000/health',
                'test_endpoints': [
                    'http://localhost:8000/api/v1/status',
                    'http://localhost:8000/api/v1/exercises'
                ]
            },
            'mongodb': {
                'port': 27017,
                'health_check': self._check_mongodb_health
            },
            'redis': {
                'port': 6379,
                'health_check': self._check_redis_health
            },
            'prometheus': {
                'port': 9090,
                'health_endpoint': 'http://localhost:9090/-/healthy',
                'test_endpoints': [
                    'http://localhost:9090/api/v1/query?query=up',
                    'http://localhost:9090/targets'
                ]
            },
            'grafana': {
                'port': 3000,
                'health_endpoint': 'http://localhost:3000/api/health',
                'test_endpoints': [
                    'http://localhost:3000/api/datasources'
                ]
            },
            'alertmanager': {
                'port': 9093,
                'health_endpoint': 'http://localhost:9093/-/healthy'
            },
            'mongo-express': {
                'port': 8081,
                'health_endpoint': 'http://localhost:8081'
            }
        }
        self.timeout = 10
        self.results = []
    
    def run_full_test_suite(self) -> Dict[str, Any]:
        """執行完整的測試套件"""
        print("🧪 執行部署後驗證測試...")
        print("=" * 60)
        
        start_time = time.time()
        
        # 1. 容器狀態檢查
        print("🐳 檢查容器狀態...")
        container_results = self._check_container_status()
        
        # 2. 服務健康檢查
        print("💓 檢查服務健康狀態...")
        health_results = self._check_service_health()
        
        # 3. API端點測試
        print("🔗 測試API端點...")
        api_results = self._test_api_endpoints()
        
        # 4. 資料庫連接測試
        print("🗄️ 測試資料庫連接...")
        db_results = self._test_database_connections()
        
        # 5. 監控功能測試
        print("📊 測試監控功能...")
        monitoring_results = self._test_monitoring_functionality()
        
        # 6. 端到端功能測試
        print("🔄 執行端到端測試...")
        e2e_results = self._run_end_to_end_tests()
        
        duration = time.time() - start_time
        
        # 彙總結果
        all_results = {
            'container_status': container_results,
            'service_health': health_results,
            'api_endpoints': api_results,
            'database_connections': db_results,
            'monitoring': monitoring_results,
            'end_to_end': e2e_results,
            'duration': duration,
            'timestamp': datetime.now().isoformat()
        }
        
        return all_results
    
    def _check_container_status(self) -> Dict[str, Any]:
        """檢查容器狀態"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        try:
            # 獲取容器狀態
            result = subprocess.run(['docker', 'ps', '--format', 'json'], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                results['failed'].append("無法獲取容器狀態")
                return results
            
            if not result.stdout.strip():
                results['failed'].append("沒有運行中的容器")
                return results
            
            containers = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        container_info = json.loads(line)
                        containers.append(container_info)
                    except json.JSONDecodeError:
                        continue
            
            # 檢查關鍵容器
            expected_containers = ['redteam-api', 'mongodb', 'redis', 'prometheus']
            running_containers = [c.get('Names', '') for c in containers]
            
            for expected in expected_containers:
                found = any(expected in name for name in running_containers)
                if found:
                    results['passed'].append(f"容器 {expected} 正在運行")
                else:
                    results['failed'].append(f"容器 {expected} 未運行")
            
            # 檢查容器健康狀態
            for container in containers:
                name = container.get('Names', 'unknown')
                status = container.get('Status', '')
                
                if 'healthy' in status.lower():
                    results['passed'].append(f"容器 {name} 健康狀態良好")
                elif 'unhealthy' in status.lower():
                    results['failed'].append(f"容器 {name} 健康狀態異常")
                elif 'up' in status.lower():
                    results['passed'].append(f"容器 {name} 正常運行")
                else:
                    results['warnings'].append(f"容器 {name} 狀態未知: {status}")
                    
        except subprocess.TimeoutExpired:
            results['failed'].append("容器狀態檢查超時")
        except Exception as e:
            results['failed'].append(f"容器狀態檢查失敗: {str(e)}")
        
        return results
    
    def _check_service_health(self) -> Dict[str, Any]:
        """檢查服務健康狀態"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        for service_name, config in self.services.items():
            port = config.get('port')
            health_endpoint = config.get('health_endpoint')
            health_check = config.get('health_check')
            
            # 檢查端口可達性
            if self._is_port_accessible(port):
                results['passed'].append(f"服務 {service_name} 端口 {port} 可達")
                
                # 檢查健康端點
                if health_endpoint:
                    try:
                        response = requests.get(health_endpoint, timeout=self.timeout)
                        if response.status_code == 200:
                            results['passed'].append(f"服務 {service_name} 健康檢查通過")
                        else:
                            results['failed'].append(f"服務 {service_name} 健康檢查失敗: HTTP {response.status_code}")
                    except requests.RequestException as e:
                        results['failed'].append(f"服務 {service_name} 健康檢查異常: {str(e)}")
                
                # 執行自定義健康檢查
                elif health_check:
                    try:
                        if health_check():
                            results['passed'].append(f"服務 {service_name} 自定義健康檢查通過")
                        else:
                            results['failed'].append(f"服務 {service_name} 自定義健康檢查失敗")
                    except Exception as e:
                        results['failed'].append(f"服務 {service_name} 自定義健康檢查異常: {str(e)}")
                
            else:
                results['failed'].append(f"服務 {service_name} 端口 {port} 不可達")
        
        return results
    
    def _test_api_endpoints(self) -> Dict[str, Any]:
        """測試API端點"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        for service_name, config in self.services.items():
            test_endpoints = config.get('test_endpoints', [])
            
            for endpoint in test_endpoints:
                try:
                    response = requests.get(endpoint, timeout=self.timeout)
                    
                    if response.status_code == 200:
                        results['passed'].append(f"API端點 {endpoint} 回應正常")
                    elif response.status_code == 401:
                        results['warnings'].append(f"API端點 {endpoint} 需要認證 (HTTP 401)")
                    elif response.status_code == 404:
                        results['warnings'].append(f"API端點 {endpoint} 未找到 (HTTP 404)")
                    else:
                        results['failed'].append(f"API端點 {endpoint} 回應異常: HTTP {response.status_code}")
                        
                except requests.RequestException as e:
                    results['failed'].append(f"API端點 {endpoint} 連接失敗: {str(e)}")
        
        # 測試Red Team API的特定功能
        try:
            # 測試狀態端點
            response = requests.get('http://localhost:8000/api/v1/status', timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'healthy':
                    results['passed'].append("Red Team API狀態檢查通過")
                else:
                    results['warnings'].append(f"Red Team API狀態異常: {data.get('status')}")
            
            # 測試演練列表端點
            response = requests.get('http://localhost:8000/api/v1/exercises', timeout=self.timeout)
            if response.status_code in [200, 401]:  # 200 或需要認證都是正常的
                results['passed'].append("Red Team API演練端點可用")
            else:
                results['failed'].append(f"Red Team API演練端點異常: HTTP {response.status_code}")
                
        except requests.RequestException as e:
            results['failed'].append(f"Red Team API功能測試失敗: {str(e)}")
        
        return results
    
    def _test_database_connections(self) -> Dict[str, Any]:
        """測試資料庫連接"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        # 測試MongoDB連接
        if self._check_mongodb_health():
            results['passed'].append("MongoDB連接正常")
            
            # 測試基本操作
            try:
                import pymongo
                client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=5000)
                
                # 測試連接
                client.server_info()
                results['passed'].append("MongoDB伺服器資訊獲取成功")
                
                # 測試資料庫操作
                db = client.test_db
                collection = db.test_collection
                
                # 插入測試文檔
                test_doc = {'test': True, 'timestamp': datetime.now()}
                insert_result = collection.insert_one(test_doc)
                
                if insert_result.inserted_id:
                    results['passed'].append("MongoDB寫入操作成功")
                    
                    # 讀取測試文檔
                    found_doc = collection.find_one({'_id': insert_result.inserted_id})
                    if found_doc:
                        results['passed'].append("MongoDB讀取操作成功")
                        
                        # 刪除測試文檔
                        delete_result = collection.delete_one({'_id': insert_result.inserted_id})
                        if delete_result.deleted_count > 0:
                            results['passed'].append("MongoDB刪除操作成功")
                
                client.close()
                
            except ImportError:
                results['warnings'].append("pymongo未安裝，跳過MongoDB詳細測試")
            except Exception as e:
                results['failed'].append(f"MongoDB操作測試失敗: {str(e)}")
        else:
            results['failed'].append("MongoDB連接失敗")
        
        # 測試Redis連接
        if self._check_redis_health():
            results['passed'].append("Redis連接正常")
            
            # 測試基本操作
            try:
                import redis
                r = redis.Redis(host='localhost', port=6379, db=0, socket_timeout=5)
                
                # 測試連接
                r.ping()
                results['passed'].append("Redis ping測試成功")
                
                # 測試基本操作
                test_key = 'test_key'
                test_value = 'test_value'
                
                # 設置值
                r.set(test_key, test_value, ex=60)  # 60秒過期
                results['passed'].append("Redis設置操作成功")
                
                # 獲取值
                retrieved_value = r.get(test_key)
                if retrieved_value and retrieved_value.decode() == test_value:
                    results['passed'].append("Redis獲取操作成功")
                
                # 刪除測試鍵
                r.delete(test_key)
                results['passed'].append("Redis刪除操作成功")
                
            except ImportError:
                results['warnings'].append("redis未安裝，跳過Redis詳細測試")
            except Exception as e:
                results['failed'].append(f"Redis操作測試失敗: {str(e)}")
        else:
            results['failed'].append("Redis連接失敗")
        
        return results
    
    def _test_monitoring_functionality(self) -> Dict[str, Any]:
        """測試監控功能"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        # 測試Prometheus
        try:
            # 檢查Prometheus指標
            response = requests.get('http://localhost:9090/api/v1/query?query=up', timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    results['passed'].append("Prometheus查詢API正常")
                    
                    # 檢查監控目標
                    metric_data = data.get('data', {}).get('result', [])
                    up_targets = len([m for m in metric_data if m.get('value', [None, '0'])[1] == '1'])
                    
                    if up_targets > 0:
                        results['passed'].append(f"Prometheus監控到 {up_targets} 個活躍目標")
                    else:
                        results['warnings'].append("Prometheus沒有監控到活躍目標")
                else:
                    results['failed'].append(f"Prometheus查詢失敗: {data.get('error')}")
            else:
                results['failed'].append(f"Prometheus API異常: HTTP {response.status_code}")
            
            # 檢查Prometheus目標狀態
            response = requests.get('http://localhost:9090/api/v1/targets', timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    targets = data.get('data', {}).get('activeTargets', [])
                    healthy_targets = len([t for t in targets if t.get('health') == 'up'])
                    total_targets = len(targets)
                    
                    if total_targets > 0:
                        results['passed'].append(f"Prometheus配置了 {total_targets} 個監控目標")
                        if healthy_targets == total_targets:
                            results['passed'].append("所有Prometheus監控目標健康")
                        else:
                            results['warnings'].append(f"Prometheus監控目標: {healthy_targets}/{total_targets} 健康")
                    else:
                        results['warnings'].append("Prometheus沒有配置監控目標")
                        
        except requests.RequestException as e:
            results['failed'].append(f"Prometheus監控測試失敗: {str(e)}")
        
        # 測試Grafana
        try:
            response = requests.get('http://localhost:3000/api/health', timeout=self.timeout)
            if response.status_code == 200:
                results['passed'].append("Grafana健康檢查通過")
                
                # 檢查資料源配置
                try:
                    response = requests.get('http://localhost:3000/api/datasources', timeout=self.timeout)
                    if response.status_code == 200:
                        datasources = response.json()
                        if datasources:
                            results['passed'].append(f"Grafana配置了 {len(datasources)} 個資料源")
                        else:
                            results['warnings'].append("Grafana沒有配置資料源")
                    elif response.status_code == 401:
                        results['warnings'].append("Grafana資料源檢查需要認證")
                    else:
                        results['warnings'].append(f"Grafana資料源檢查異常: HTTP {response.status_code}")
                except requests.RequestException:
                    results['warnings'].append("Grafana資料源檢查失敗")
            else:
                results['failed'].append(f"Grafana健康檢查失敗: HTTP {response.status_code}")
                
        except requests.RequestException as e:
            results['failed'].append(f"Grafana監控測試失敗: {str(e)}")
        
        # 測試Alertmanager
        try:
            response = requests.get('http://localhost:9093/-/healthy', timeout=self.timeout)
            if response.status_code == 200:
                results['passed'].append("Alertmanager健康檢查通過")
                
                # 檢查告警狀態
                try:
                    response = requests.get('http://localhost:9093/api/v1/alerts', timeout=self.timeout)
                    if response.status_code == 200:
                        alerts = response.json()
                        if isinstance(alerts, list):
                            active_alerts = len([a for a in alerts if a.get('status', {}).get('state') == 'active'])
                            results['passed'].append(f"Alertmanager當前有 {active_alerts} 個活躍告警")
                        else:
                            results['warnings'].append("Alertmanager告警格式異常")
                    else:
                        results['warnings'].append(f"Alertmanager告警檢查異常: HTTP {response.status_code}")
                except requests.RequestException:
                    results['warnings'].append("Alertmanager告警檢查失敗")
            else:
                results['failed'].append(f"Alertmanager健康檢查失敗: HTTP {response.status_code}")
                
        except requests.RequestException as e:
            results['failed'].append(f"Alertmanager監控測試失敗: {str(e)}")
        
        return results
    
    def _run_end_to_end_tests(self) -> Dict[str, Any]:
        """執行端到端測試"""
        results = {
            'passed': [],
            'failed': [],
            'warnings': []
        }
        
        # 測試完整的工作流程
        try:
            # 1. 測試系統狀態查詢
            response = requests.get('http://localhost:8000/api/v1/status', timeout=self.timeout)
            if response.status_code == 200:
                results['passed'].append("系統狀態查詢成功")
            else:
                results['failed'].append(f"系統狀態查詢失敗: HTTP {response.status_code}")
            
            # 2. 測試演練管理功能
            response = requests.get('http://localhost:8000/api/v1/exercises', timeout=self.timeout)
            if response.status_code in [200, 401]:  # 可能需要認證
                results['passed'].append("演練管理端點可用")
            else:
                results['failed'].append(f"演練管理端點異常: HTTP {response.status_code}")
            
            # 3. 測試監控數據流
            # 檢查是否有來自API的指標
            response = requests.get('http://localhost:9090/api/v1/query?query=up{job="redteam-api"}', timeout=self.timeout)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    metric_data = data.get('data', {}).get('result', [])
                    if metric_data:
                        results['passed'].append("監控數據流正常")
                    else:
                        results['warnings'].append("未檢測到API監控數據")
                else:
                    results['warnings'].append("監控數據查詢失敗")
            
            # 4. 測試資料庫到API的連接
            if self._check_mongodb_health():
                # 嘗試通過API創建測試數據（如果支持）
                test_data = {
                    'name': 'test_exercise',
                    'description': 'End-to-end test exercise',
                    'type': 'test'
                }
                
                try:
                    response = requests.post('http://localhost:8000/api/v1/exercises', 
                                           json=test_data, timeout=self.timeout)
                    
                    if response.status_code in [200, 201]:
                        results['passed'].append("API到資料庫寫入測試成功")
                        
                        # 嘗試讀取創建的數據
                        exercise_id = response.json().get('id')
                        if exercise_id:
                            response = requests.get(f'http://localhost:8000/api/v1/exercises/{exercise_id}', 
                                                  timeout=self.timeout)
                            if response.status_code == 200:
                                results['passed'].append("API到資料庫讀取測試成功")
                            
                            # 清理測試數據
                            requests.delete(f'http://localhost:8000/api/v1/exercises/{exercise_id}', 
                                          timeout=self.timeout)
                    elif response.status_code == 401:
                        results['warnings'].append("API寫入測試需要認證")
                    elif response.status_code == 405:
                        results['warnings'].append("API不支援POST操作")
                    else:
                        results['warnings'].append(f"API寫入測試異常: HTTP {response.status_code}")
                        
                except requests.RequestException as e:
                    results['warnings'].append(f"API到資料庫測試失敗: {str(e)}")
            
        except Exception as e:
            results['failed'].append(f"端到端測試異常: {str(e)}")
        
        return results
    
    def _is_port_accessible(self, port: int) -> bool:
        """檢查端口是否可達"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def _check_mongodb_health(self) -> bool:
        """檢查MongoDB健康狀態"""
        try:
            import pymongo
            client = pymongo.MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=5000)
            client.server_info()
            client.close()
            return True
        except:
            # 如果pymongo不可用，嘗試端口檢查
            return self._is_port_accessible(27017)
    
    def _check_redis_health(self) -> bool:
        """檢查Redis健康狀態"""
        try:
            import redis
            r = redis.Redis(host='localhost', port=6379, db=0, socket_timeout=5)
            r.ping()
            return True
        except:
            # 如果redis不可用，嘗試端口檢查
            return self._is_port_accessible(6379)
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """生成測試報告"""
        report_lines = []
        
        # 標題
        report_lines.append("=" * 70)
        report_lines.append("🧪 Red Team Automation 部署後驗證測試報告")
        report_lines.append("=" * 70)
        report_lines.append("")
        
        # 基本資訊
        report_lines.append(f"測試時間: {results['timestamp']}")
        report_lines.append(f"測試耗時: {results['duration']:.2f} 秒")
        report_lines.append("")
        
        # 統計所有結果
        total_passed = 0
        total_failed = 0
        total_warnings = 0
        
        test_categories = ['container_status', 'service_health', 'api_endpoints', 
                          'database_connections', 'monitoring', 'end_to_end']
        
        for category in test_categories:
            category_results = results.get(category, {})
            total_passed += len(category_results.get('passed', []))
            total_failed += len(category_results.get('failed', []))
            total_warnings += len(category_results.get('warnings', []))
        
        # 整體狀態
        if total_failed > 0:
            overall_status = "❌ FAILED"
            status_color = "red"
        elif total_warnings > 0:
            overall_status = "⚠️ WARNING"
            status_color = "yellow"
        else:
            overall_status = "✅ PASSED"
            status_color = "green"
        
        report_lines.append(f"整體狀態: {overall_status}")
        report_lines.append(f"測試統計:")
        report_lines.append(f"  ✅ 通過: {total_passed}")
        report_lines.append(f"  ⚠️ 警告: {total_warnings}")
        report_lines.append(f"  ❌ 失敗: {total_failed}")
        report_lines.append("")
        
        # 詳細結果
        category_names = {
            'container_status': '容器狀態檢查',
            'service_health': '服務健康檢查',
            'api_endpoints': 'API端點測試',
            'database_connections': '資料庫連接測試',
            'monitoring': '監控功能測試',
            'end_to_end': '端到端測試'
        }
        
        for category in test_categories:
            category_results = results.get(category, {})
            category_name = category_names.get(category, category)
            
            report_lines.append(f"📋 {category_name}:")
            report_lines.append("-" * 40)
            
            # 通過的測試
            for item in category_results.get('passed', []):
                report_lines.append(f"  ✅ {item}")
            
            # 警告的測試
            for item in category_results.get('warnings', []):
                report_lines.append(f"  ⚠️ {item}")
            
            # 失敗的測試
            for item in category_results.get('failed', []):
                report_lines.append(f"  ❌ {item}")
            
            report_lines.append("")
        
        # 建議
        report_lines.append("💡 建議:")
        report_lines.append("-" * 40)
        
        if total_failed > 0:
            report_lines.append("1. 檢查失敗的服務和組件")
            report_lines.append("2. 查看容器日誌: docker-compose logs [service_name]")
            report_lines.append("3. 重啟有問題的服務: docker-compose restart [service_name]")
            report_lines.append("4. 修復問題後重新執行測試")
        elif total_warnings > 0:
            report_lines.append("1. 檢查警告項目，確保不影響核心功能")
            report_lines.append("2. 考慮配置認證和權限設定")
            report_lines.append("3. 監控系統運行狀況")
        else:
            report_lines.append("✅ 所有測試通過，系統運行正常")
            report_lines.append("📊 建議定期執行此測試以監控系統健康")
        
        return "\n".join(report_lines)
    
    def save_report(self, results: Dict[str, Any], output_path: Optional[str] = None) -> str:
        """保存測試報告"""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"post_deployment_test_report_{timestamp}.txt"
        
        report_content = self.generate_report(results)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return output_path


def main():
    """主函數"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Red Team Automation 部署後驗證測試",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  python scripts/post_deployment_test.py                    # 執行完整測試
  python scripts/post_deployment_test.py --output report.txt # 保存報告到文件
  python scripts/post_deployment_test.py --json report.json  # 保存JSON格式報告
  python scripts/post_deployment_test.py --quick            # 快速測試模式
        """
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='保存文字報告到指定文件'
    )
    
    parser.add_argument(
        '--json', '-j',
        type=str,
        help='保存JSON格式報告到指定文件'
    )
    
    parser.add_argument(
        '--quick',
        action='store_true',
        help='快速測試模式，跳過詳細的端到端測試'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    
    args = parser.parse_args()
    
    try:
        tester = PostDeploymentTester()
        
        if not args.quiet:
            print("🚀 Red Team Automation 部署後驗證測試")
            print("=" * 50)
        
        # 執行測試
        results = tester.run_full_test_suite()
        
        # 計算統計
        total_passed = 0
        total_failed = 0
        total_warnings = 0
        
        test_categories = ['container_status', 'service_health', 'api_endpoints', 
                          'database_connections', 'monitoring', 'end_to_end']
        
        for category in test_categories:
            category_results = results.get(category, {})
            total_passed += len(category_results.get('passed', []))
            total_failed += len(category_results.get('failed', []))
            total_warnings += len(category_results.get('warnings', []))
        
        # 顯示結果
        if not args.quiet:
            print()
            print("=" * 50)
            print("📊 測試結果摘要")
            print("=" * 50)
            
            if total_failed > 0:
                status = "❌ FAILED"
            elif total_warnings > 0:
                status = "⚠️ WARNING"
            else:
                status = "✅ PASSED"
            
            print(f"整體狀態: {status}")
            print(f"測試耗時: {results['duration']:.2f} 秒")
            print(f"測試統計:")
            print(f"  ✅ 通過: {total_passed}")
            print(f"  ⚠️ 警告: {total_warnings}")
            print(f"  ❌ 失敗: {total_failed}")
        
        # 保存報告
        if args.output:
            report_path = tester.save_report(results, args.output)
            if not args.quiet:
                print(f"\n📄 文字報告已保存到: {report_path}")
        
        if args.json:
            with open(args.json, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            
            if not args.quiet:
                print(f"📊 JSON報告已保存到: {args.json}")
        
        # 如果沒有指定輸出文件，自動保存報告
        if not args.output and not args.json and not args.quiet:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            auto_output = f"post_deployment_test_report_{timestamp}.txt"
            report_path = tester.save_report(results, auto_output)
            print(f"\n📄 報告已自動保存到: {auto_output}")
        
        # 靜默模式下的簡單輸出
        if args.quiet:
            if total_failed > 0:
                status = "FAILED"
                exit_code = 2
            elif total_warnings > 0:
                status = "WARNING"
                exit_code = 1
            else:
                status = "PASSED"
                exit_code = 0
            
            print(f"STATUS: {status}")
            print(f"PASSED: {total_passed}")
            print(f"WARNINGS: {total_warnings}")
            print(f"FAILED: {total_failed}")
            
            return exit_code
        
        # 返回適當的退出碼
        if total_failed > 0:
            return 2
        elif total_warnings > 0:
            return 1
        else:
            return 0
            
    except KeyboardInterrupt:
        if not args.quiet:
            print("\n⚠️ 測試被用戶中斷")
        return 130
        
    except Exception as e:
        if not args.quiet:
            print(f"\n❌ 測試過程中發生錯誤: {e}")
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())