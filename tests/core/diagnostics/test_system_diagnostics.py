"""
系統診斷測試
System Diagnostics Tests
"""

import pytest
import tempfile
import yaml
import json
import subprocess
import time
from pathlib import Path
from unittest.mock import patch, mock_open, MagicMock
from src.core.diagnostics.system_diagnostics import SystemDiagnostics, DiagnosticResult, SystemDiagnosticsReport

class TestSystemDiagnostics:
    """系統診斷測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.diagnostics = SystemDiagnostics()
    
    def test_diagnostic_result_creation(self):
        """測試診斷結果創建"""
        result = DiagnosticResult(
            component="test",
            status="healthy",
            message="Test message",
            details={"key": "value"},
            timestamp=self.diagnostics.results[0].timestamp if self.diagnostics.results else None
        )
        
        assert result.component == "test"
        assert result.status == "healthy"
        assert result.message == "Test message"
        assert result.details == {"key": "value"}
    
    def test_validate_compose_structure_missing_services(self):
        """測試Docker Compose結構驗證 - 缺少services"""
        config = {}
        issues = self.diagnostics._validate_compose_structure(config, "test.yml")
        assert "缺少services定義" in issues
    
    def test_validate_compose_structure_missing_required_services(self):
        """測試Docker Compose結構驗證 - 缺少必要服務"""
        config = {
            "services": {
                "some-service": {}
            }
        }
        issues = self.diagnostics._validate_compose_structure(config, "test.yml")
        
        required_services = ['redteam-api', 'mongodb', 'redis']
        for service in required_services:
            assert any(f"缺少必要服務: {service}" in issue for issue in issues)
    
    def test_validate_service_config_missing_healthcheck_test(self):
        """測試服務配置驗證 - 缺少健康檢查test"""
        config = {
            "healthcheck": {
                "interval": "30s"
                # 缺少test
            }
        }
        issues = self.diagnostics._validate_service_config("test-service", config)
        assert any("健康檢查缺少test命令" in issue for issue in issues)
    
    def test_validate_service_config_invalid_dependency_condition(self):
        """測試服務配置驗證 - 無效依賴條件"""
        config = {
            "depends_on": {
                "mongodb": {
                    "condition": "invalid_condition"
                }
            }
        }
        issues = self.diagnostics._validate_service_config("test-service", config)
        assert any("無效的依賴條件" in issue for issue in issues)
    
    def test_validate_prometheus_config_missing_global(self):
        """測試Prometheus配置驗證 - 缺少global配置"""
        config = {}
        issues = self.diagnostics._validate_prometheus_config(config)
        assert "缺少global配置段" in issues
    
    def test_validate_prometheus_config_missing_scrape_configs(self):
        """測試Prometheus配置驗證 - 缺少scrape_configs"""
        config = {
            "global": {
                "scrape_interval": "15s"
            }
        }
        issues = self.diagnostics._validate_prometheus_config(config)
        assert "缺少scrape_configs配置" in issues
    
    def test_find_dependency_cycles_no_cycle(self):
        """測試依賴循環檢測 - 無循環"""
        graph = {
            "api": ["db"],
            "db": [],
            "cache": []
        }
        cycles = self.diagnostics._find_dependency_cycles(graph)
        assert len(cycles) == 0
    
    def test_find_dependency_cycles_with_cycle(self):
        """測試依賴循環檢測 - 有循環"""
        graph = {
            "a": ["b"],
            "b": ["c"],
            "c": ["a"]
        }
        cycles = self.diagnostics._find_dependency_cycles(graph)
        assert len(cycles) > 0
    
    @patch('socket.socket')
    def test_is_port_in_use_true(self, mock_socket):
        """測試端口佔用檢查 - 端口被佔用"""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0
        mock_socket.return_value.__enter__.return_value = mock_sock
        
        result = self.diagnostics._is_port_in_use(8000)
        assert result is True
    
    @patch('socket.socket')
    def test_is_port_in_use_false(self, mock_socket):
        """測試端口佔用檢查 - 端口未被佔用"""
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1
        mock_socket.return_value.__enter__.return_value = mock_sock
        
        result = self.diagnostics._is_port_in_use(8000)
        assert result is False
    
    @patch('builtins.open', new_callable=mock_open, read_data='SECRET_KEY=test\nMONGODB_URL=test')
    def test_validate_env_file_missing_vars(self, mock_file):
        """測試環境變數文件驗證 - 缺少變數"""
        with patch('pathlib.Path.exists', return_value=True):
            self.diagnostics._validate_env_file(Path('.env'))
        
        # 檢查是否添加了警告結果
        warning_results = [r for r in self.diagnostics.results if r.status == 'warning']
        assert len(warning_results) > 0
    
    def test_generate_report_with_errors(self):
        """測試報告生成 - 有錯誤"""
        # 添加一些測試結果
        self.diagnostics._add_result('test', 'error', 'Test error', {})
        self.diagnostics._add_result('test', 'warning', 'Test warning', {})
        self.diagnostics._add_result('test', 'healthy', 'Test healthy', {})
        
        report = self.diagnostics._generate_report()
        
        assert report.overall_status == 'error'
        assert report.total_checks == 3
        assert report.error_count == 1
        assert report.warning_count == 1
        assert report.healthy_count == 1
    
    def test_generate_report_with_warnings_only(self):
        """測試報告生成 - 只有警告"""
        self.diagnostics._add_result('test', 'warning', 'Test warning', {})
        self.diagnostics._add_result('test', 'healthy', 'Test healthy', {})
        
        report = self.diagnostics._generate_report()
        
        assert report.overall_status == 'warning'
        assert report.total_checks == 2
        assert report.error_count == 0
        assert report.warning_count == 1
        assert report.healthy_count == 1
    
    def test_generate_report_all_healthy(self):
        """測試報告生成 - 全部正常"""
        self.diagnostics._add_result('test', 'healthy', 'Test healthy 1', {})
        self.diagnostics._add_result('test', 'healthy', 'Test healthy 2', {})
        
        report = self.diagnostics._generate_report()
        
        assert report.overall_status == 'healthy'
        assert report.total_checks == 2
        assert report.error_count == 0
        assert report.warning_count == 0
        assert report.healthy_count == 2
    
    def test_save_report(self):
        """測試保存報告"""
        # 創建測試報告
        self.diagnostics._add_result('test', 'healthy', 'Test', {})
        report = self.diagnostics._generate_report()
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            temp_path = f.name
        
        try:
            output_path = self.diagnostics.save_report(report, temp_path)
            
            # 驗證文件是否創建
            assert Path(output_path).exists()
            
            # 驗證文件內容
            with open(output_path, 'r', encoding='utf-8') as rf:
                saved_data = json.load(rf)
                assert saved_data['overall_status'] == 'healthy'
                assert saved_data['total_checks'] == 1
        finally:
            # 清理 - 添加重試機制
            try:
                time.sleep(0.1)  # 等待文件句柄釋放
                Path(temp_path).unlink()
            except (PermissionError, FileNotFoundError):
                pass  # 忽略清理錯誤

class TestSystemDiagnosticsIntegration:
    """系統診斷整合測試"""
    
    @patch('pathlib.Path.cwd')
    @patch('builtins.open', new_callable=mock_open)
    @patch('pathlib.Path.exists')
    def test_check_docker_compose_configuration_file_not_found(self, mock_exists, mock_file, mock_cwd):
        """測試Docker Compose配置檢查 - 文件不存在"""
        mock_cwd.return_value = Path('/test')
        mock_exists.return_value = False
        
        diagnostics = SystemDiagnostics()
        diagnostics._check_docker_compose_configuration()
        
        error_results = [r for r in diagnostics.results if r.status == 'error']
        assert len(error_results) > 0
        assert any('Docker Compose文件不存在' in r.message for r in error_results)
    
    @patch('pathlib.Path.cwd')
    @patch('builtins.open', new_callable=mock_open, read_data='invalid: yaml: content:')
    @patch('pathlib.Path.exists')
    def test_check_docker_compose_configuration_invalid_yaml(self, mock_exists, mock_file, mock_cwd):
        """測試Docker Compose配置檢查 - 無效YAML"""
        mock_cwd.return_value = Path('/test')
        mock_exists.return_value = True
        
        diagnostics = SystemDiagnostics()
        diagnostics._check_docker_compose_configuration()
        
        error_results = [r for r in diagnostics.results if r.status == 'error']
        assert len(error_results) > 0
        assert any('YAML語法錯誤' in r.message for r in error_results)
    
    @patch('subprocess.run')
    def test_check_container_health_docker_not_found(self, mock_run):
        """測試容器健康檢查 - Docker未安裝"""
        mock_run.side_effect = FileNotFoundError()
        
        diagnostics = SystemDiagnostics()
        diagnostics._check_container_health()
        
        error_results = [r for r in diagnostics.results if r.status == 'error']
        assert len(error_results) > 0
        assert any('Docker命令不存在' in r.message for r in error_results)
    
    @patch('subprocess.run')
    def test_check_container_health_docker_timeout(self, mock_run):
        """測試容器健康檢查 - Docker命令超時"""
        mock_run.side_effect = subprocess.TimeoutExpired('docker', 30)
        
        diagnostics = SystemDiagnostics()
        diagnostics._check_container_health()
        
        error_results = [r for r in diagnostics.results if r.status == 'error']
        assert len(error_results) > 0
        assert any('Docker命令執行超時' in r.message for r in error_results)