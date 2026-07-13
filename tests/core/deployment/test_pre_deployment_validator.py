"""
部署前驗證器測試
Tests for pre-deployment validator
"""

import os
import sys
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock, mock_open

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.deployment.pre_deployment_validator import (
    PreDeploymentValidator,
    SystemResourceChecker,
    DockerEnvironmentChecker,
    PortConflictChecker,
    CheckSeverity,
    PreDeploymentCheck,
    PreDeploymentResult
)


class TestSystemResourceChecker(unittest.TestCase):
    """系統資源檢查器測試"""
    
    def setUp(self):
        self.checker = SystemResourceChecker()
    
    def test_check_system_resources(self):
        """測試系統資源檢查"""
        checks = self.checker.check_system_resources()
        
        # 應該有4個檢查項目：記憶體、磁碟、CPU、作業系統
        self.assertEqual(len(checks), 4)
        
        # 檢查每個項目都是PreDeploymentCheck實例
        for check in checks:
            self.assertIsInstance(check, PreDeploymentCheck)
            self.assertIn(check.check_name, [
                'memory_check', 'disk_space_check', 'cpu_check', 'os_check'
            ])
    
    @patch('shutil.disk_usage')
    def test_check_disk_space_sufficient(self, mock_disk_usage):
        """測試磁碟空間充足的情況"""
        # 模擬20GB可用空間
        mock_disk_usage.return_value = (100 * 1024**3, 80 * 1024**3, 20 * 1024**3)
        
        check = self.checker._check_disk_space()
        
        self.assertEqual(check.check_name, 'disk_space_check')
        self.assertEqual(check.status, 'passed')
        self.assertEqual(check.severity, CheckSeverity.INFO)
    
    @patch('shutil.disk_usage')
    def test_check_disk_space_insufficient(self, mock_disk_usage):
        """測試磁碟空間不足的情況"""
        # 模擬5GB可用空間
        mock_disk_usage.return_value = (100 * 1024**3, 95 * 1024**3, 5 * 1024**3)
        
        check = self.checker._check_disk_space()
        
        self.assertEqual(check.check_name, 'disk_space_check')
        self.assertEqual(check.status, 'failed')
        self.assertIn(check.severity, [CheckSeverity.ERROR, CheckSeverity.CRITICAL])
    
    @patch('os.cpu_count')
    def test_check_cpu_sufficient(self, mock_cpu_count):
        """測試CPU核心數充足的情況"""
        mock_cpu_count.return_value = 4
        
        check = self.checker._check_cpu()
        
        self.assertEqual(check.check_name, 'cpu_check')
        self.assertEqual(check.status, 'passed')
        self.assertEqual(check.severity, CheckSeverity.INFO)
    
    @patch('os.cpu_count')
    def test_check_cpu_insufficient(self, mock_cpu_count):
        """測試CPU核心數不足的情況"""
        mock_cpu_count.return_value = 1
        
        check = self.checker._check_cpu()
        
        self.assertEqual(check.check_name, 'cpu_check')
        self.assertEqual(check.status, 'warning')
        self.assertEqual(check.severity, CheckSeverity.WARNING)


class TestDockerEnvironmentChecker(unittest.TestCase):
    """Docker環境檢查器測試"""
    
    def setUp(self):
        self.checker = DockerEnvironmentChecker()
    
    @patch('subprocess.run')
    def test_check_docker_installation_success(self, mock_run):
        """測試Docker安裝檢查成功"""
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="Docker version 20.10.8, build 3967b7d"
        )
        
        check = self.checker._check_docker_installation()
        
        self.assertEqual(check.check_name, 'docker_installation')
        self.assertEqual(check.status, 'passed')
        self.assertEqual(check.severity, CheckSeverity.INFO)
    
    @patch('subprocess.run')
    def test_check_docker_installation_not_found(self, mock_run):
        """測試Docker未安裝"""
        mock_run.side_effect = FileNotFoundError()
        
        check = self.checker._check_docker_installation()
        
        self.assertEqual(check.check_name, 'docker_installation')
        self.assertEqual(check.status, 'failed')
        self.assertEqual(check.severity, CheckSeverity.CRITICAL)
    
    @patch('subprocess.run')
    def test_check_docker_service_running(self, mock_run):
        """測試Docker服務運行"""
        mock_run.return_value = MagicMock(returncode=0)
        
        check = self.checker._check_docker_service()
        
        self.assertEqual(check.check_name, 'docker_service')
        self.assertEqual(check.status, 'passed')
        self.assertEqual(check.severity, CheckSeverity.INFO)
    
    @patch('subprocess.run')
    def test_check_docker_service_not_running(self, mock_run):
        """測試Docker服務未運行"""
        mock_run.return_value = MagicMock(returncode=1)
        
        check = self.checker._check_docker_service()
        
        self.assertEqual(check.check_name, 'docker_service')
        self.assertEqual(check.status, 'failed')
        self.assertEqual(check.severity, CheckSeverity.CRITICAL)


class TestPortConflictChecker(unittest.TestCase):
    """端口衝突檢查器測試"""
    
    def setUp(self):
        self.checker = PortConflictChecker()
    
    @patch('socket.socket')
    def test_check_port_conflicts_no_conflicts(self, mock_socket):
        """測試無端口衝突"""
        # 模擬所有端口都不可用（connect_ex返回非0）
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1
        mock_socket.return_value = mock_sock
        
        checks = self.checker.check_port_conflicts()
        
        self.assertEqual(len(checks), 1)
        check = checks[0]
        self.assertEqual(check.check_name, 'port_conflicts')
        self.assertEqual(check.status, 'passed')
        self.assertEqual(check.severity, CheckSeverity.INFO)
    
    @patch('socket.socket')
    def test_check_port_conflicts_has_conflicts(self, mock_socket):
        """測試有端口衝突"""
        # 模擬某些端口被占用（connect_ex返回0）
        mock_sock = MagicMock()
        mock_sock.connect_ex.side_effect = lambda addr: 0 if addr[1] == 8000 else 1
        mock_socket.return_value = mock_sock
        
        checks = self.checker.check_port_conflicts()
        
        self.assertEqual(len(checks), 1)
        check = checks[0]
        self.assertEqual(check.check_name, 'port_conflicts')
        self.assertEqual(check.status, 'failed')
        self.assertEqual(check.severity, CheckSeverity.ERROR)


class TestPreDeploymentValidator(unittest.TestCase):
    """部署前驗證器主類測試"""
    
    def setUp(self):
        self.validator = PreDeploymentValidator()
    
    def test_calculate_overall_status_ready(self):
        """測試計算整體狀態 - 準備就緒"""
        checks = [
            PreDeploymentCheck(
                check_name="test1",
                severity=CheckSeverity.INFO,
                status="passed",
                message="Test passed"
            ),
            PreDeploymentCheck(
                check_name="test2",
                severity=CheckSeverity.INFO,
                status="passed",
                message="Test passed"
            )
        ]
        
        status = self.validator._calculate_overall_status(checks)
        self.assertEqual(status, "ready")
    
    def test_calculate_overall_status_warning(self):
        """測試計算整體狀態 - 有警告"""
        checks = [
            PreDeploymentCheck(
                check_name="test1",
                severity=CheckSeverity.INFO,
                status="passed",
                message="Test passed"
            ),
            PreDeploymentCheck(
                check_name="test2",
                severity=CheckSeverity.WARNING,
                status="warning",
                message="Test warning"
            )
        ]
        
        status = self.validator._calculate_overall_status(checks)
        self.assertEqual(status, "warning")
    
    def test_calculate_overall_status_not_ready(self):
        """測試計算整體狀態 - 未準備好"""
        checks = [
            PreDeploymentCheck(
                check_name="test1",
                severity=CheckSeverity.INFO,
                status="passed",
                message="Test passed"
            ),
            PreDeploymentCheck(
                check_name="test2",
                severity=CheckSeverity.CRITICAL,
                status="failed",
                message="Critical failure"
            )
        ]
        
        status = self.validator._calculate_overall_status(checks)
        self.assertEqual(status, "not_ready")
    
    def test_check_file_integrity_all_present(self):
        """測試檔案完整性檢查 - 所有文件存在"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 創建必要文件
            required_files = [
                'docker-compose.yml',
                'docker/prometheus/prometheus.yml',
                '.env.example',
                'Dockerfile',
                'requirements.txt'
            ]
            
            for file_path in required_files:
                full_path = Path(temp_dir) / file_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                full_path.touch()
            
            # 暫時改變工作目錄
            original_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                checks = self.validator._check_file_integrity()
                
                # 應該有一個通過的檢查
                required_check = next(c for c in checks if c.check_name == 'required_files')
                self.assertEqual(required_check.status, 'passed')
                
            finally:
                os.chdir(original_cwd)
    
    def test_check_file_integrity_missing_files(self):
        """測試檔案完整性檢查 - 缺少文件"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 不創建任何文件
            original_cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                checks = self.validator._check_file_integrity()
                
                # 應該有一個失敗的檢查
                required_check = next(c for c in checks if c.check_name == 'required_files')
                self.assertEqual(required_check.status, 'failed')
                self.assertEqual(required_check.severity, CheckSeverity.CRITICAL)
                
            finally:
                os.chdir(original_cwd)
    
    @patch.dict(os.environ, {'SECRET_KEY': 'test_secret', 'MONGODB_URL': 'mongodb://localhost'})
    def test_check_environment_variables_all_set(self):
        """測試環境變數檢查 - 所有變數已設定"""
        checks = self.validator._check_environment_variables()
        
        env_var_check = next(c for c in checks if c.check_name == 'environment_variables')
        self.assertEqual(env_var_check.status, 'passed')
    
    @patch.dict(os.environ, {}, clear=True)
    def test_check_environment_variables_missing(self):
        """測試環境變數檢查 - 缺少變數"""
        checks = self.validator._check_environment_variables()
        
        env_var_check = next(c for c in checks if c.check_name == 'environment_variables')
        self.assertEqual(env_var_check.status, 'failed')
        self.assertEqual(env_var_check.severity, CheckSeverity.ERROR)
    
    def test_generate_report(self):
        """測試生成報告"""
        result = PreDeploymentResult(
            overall_status="ready",
            timestamp="2023-01-01T00:00:00",
            duration=5.0
        )
        
        result.add_check(PreDeploymentCheck(
            check_name="test_check",
            severity=CheckSeverity.INFO,
            status="passed",
            message="Test passed"
        ))
        
        report = self.validator.generate_report(result)
        
        self.assertIsInstance(report, str)
        self.assertIn("Red Team Automation 部署前驗證報告", report)
        self.assertIn("READY", report)
        self.assertIn("test_check", report)
    
    def test_save_report(self):
        """測試保存報告"""
        result = PreDeploymentResult(
            overall_status="ready",
            timestamp="2023-01-01T00:00:00",
            duration=5.0
        )
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as temp_file:
            temp_path = temp_file.name
        
        try:
            saved_path = self.validator.save_report(result, temp_path)
            
            self.assertEqual(saved_path, temp_path)
            self.assertTrue(Path(temp_path).exists())
            
            # 檢查文件內容
            with open(temp_path, 'r', encoding='utf-8') as f:
                content = f.read()
                self.assertIn("Red Team Automation 部署前驗證報告", content)
                
        finally:
            if Path(temp_path).exists():
                Path(temp_path).unlink()


class TestPreDeploymentResult(unittest.TestCase):
    """部署前驗證結果測試"""
    
    def test_add_check_critical_failure(self):
        """測試添加關鍵失敗檢查"""
        result = PreDeploymentResult(
            overall_status="ready",
            timestamp="2023-01-01T00:00:00",
            duration=0.0
        )
        
        critical_check = PreDeploymentCheck(
            check_name="critical_test",
            severity=CheckSeverity.CRITICAL,
            status="failed",
            message="Critical failure"
        )
        
        result.add_check(critical_check)
        
        self.assertEqual(len(result.checks), 1)
        self.assertEqual(len(result.critical_issues), 1)
        self.assertIn("Critical failure", result.critical_issues)
    
    def test_add_check_warning(self):
        """測試添加警告檢查"""
        result = PreDeploymentResult(
            overall_status="ready",
            timestamp="2023-01-01T00:00:00",
            duration=0.0
        )
        
        warning_check = PreDeploymentCheck(
            check_name="warning_test",
            severity=CheckSeverity.WARNING,
            status="warning",
            message="Warning message",
            suggestions=["Fix this", "Do that"]
        )
        
        result.add_check(warning_check)
        
        self.assertEqual(len(result.checks), 1)
        self.assertEqual(len(result.critical_issues), 0)
        self.assertEqual(len(result.recommendations), 2)


if __name__ == '__main__':
    unittest.main()