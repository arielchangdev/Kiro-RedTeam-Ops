"""
部署前驗證檢查工具
Pre-deployment validation checks for Red Team Automation system
"""

import os
import sys
import json
import shutil
import socket
import subprocess
import platform
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent.parent.parent
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)


class CheckSeverity(Enum):
    """檢查嚴重程度"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class PreDeploymentCheck:
    """部署前檢查結果"""
    check_name: str
    severity: CheckSeverity
    status: str  # passed, failed, warning
    message: str
    details: Optional[Dict[str, Any]] = None
    suggestions: List[str] = field(default_factory=list)
    auto_fixable: bool = False


@dataclass
class PreDeploymentResult:
    """部署前驗證結果"""
    overall_status: str  # ready, warning, not_ready
    timestamp: str
    duration: float
    checks: List[PreDeploymentCheck] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    critical_issues: List[str] = field(default_factory=list)
    
    def add_check(self, check: PreDeploymentCheck):
        """添加檢查結果"""
        self.checks.append(check)
        
        if check.severity == CheckSeverity.CRITICAL and check.status == "failed":
            self.critical_issues.append(check.message)
        elif check.status == "warning" or check.severity == CheckSeverity.WARNING:
            self.recommendations.extend(check.suggestions)


class SystemResourceChecker:
    """系統資源檢查器"""
    
    def __init__(self):
        self.requirements = {
            'min_memory_gb': 4.0,
            'min_disk_gb': 10.0,
            'min_cpu_cores': 2
        }
    
    def check_system_resources(self) -> List[PreDeploymentCheck]:
        """檢查系統資源"""
        checks = []
        
        # 檢查記憶體
        memory_check = self._check_memory()
        checks.append(memory_check)
        
        # 檢查磁碟空間
        disk_check = self._check_disk_space()
        checks.append(disk_check)
        
        # 檢查CPU
        cpu_check = self._check_cpu()
        checks.append(cpu_check)
        
        # 檢查作業系統
        os_check = self._check_operating_system()
        checks.append(os_check)
        
        return checks
    
    def _check_memory(self) -> PreDeploymentCheck:
        """檢查記憶體"""
        try:
            if platform.system() == "Windows":
                import psutil
                memory = psutil.virtual_memory()
                total_gb = memory.total / (1024**3)
                available_gb = memory.available / (1024**3)
            else:
                # Linux/Unix
                with open('/proc/meminfo', 'r') as f:
                    meminfo = f.read()
                
                mem_total = int([line for line in meminfo.split('\n') if 'MemTotal' in line][0].split()[1]) * 1024
                mem_available = int([line for line in meminfo.split('\n') if 'MemAvailable' in line][0].split()[1]) * 1024
                
                total_gb = mem_total / (1024**3)
                available_gb = mem_available / (1024**3)
            
            min_required = self.requirements['min_memory_gb']
            
            if total_gb >= min_required:
                return PreDeploymentCheck(
                    check_name="memory_check",
                    severity=CheckSeverity.INFO,
                    status="passed",
                    message=f"記憶體充足: {total_gb:.1f}GB 總計, {available_gb:.1f}GB 可用",
                    details={'total_gb': total_gb, 'available_gb': available_gb}
                )
            else:
                return PreDeploymentCheck(
                    check_name="memory_check",
                    severity=CheckSeverity.CRITICAL,
                    status="failed",
                    message=f"記憶體不足: {total_gb:.1f}GB (需要至少 {min_required}GB)",
                    details={'total_gb': total_gb, 'required_gb': min_required},
                    suggestions=[f"增加系統記憶體至少 {min_required}GB", "關閉不必要的程序釋放記憶體"]
                )
                
        except Exception as e:
            return PreDeploymentCheck(
                check_name="memory_check",
                severity=CheckSeverity.WARNING,
                status="warning",
                message=f"無法檢查記憶體: {str(e)}",
                suggestions=["手動檢查系統記憶體是否足夠"]
            )
    
    def _check_disk_space(self) -> PreDeploymentCheck:
        """檢查磁碟空間"""
        try:
            total, used, free = shutil.disk_usage('.')
            
            free_gb = free / (1024**3)
            total_gb = total / (1024**3)
            used_percent = (used / total) * 100
            
            min_required = self.requirements['min_disk_gb']
            
            if free_gb >= min_required:
                return PreDeploymentCheck(
                    check_name="disk_space_check",
                    severity=CheckSeverity.INFO,
                    status="passed",
                    message=f"磁碟空間充足: {free_gb:.1f}GB 可用 ({used_percent:.1f}% 已使用)",
                    details={'free_gb': free_gb, 'total_gb': total_gb, 'used_percent': used_percent}
                )
            else:
                severity = CheckSeverity.CRITICAL if free_gb < min_required / 2 else CheckSeverity.ERROR
                return PreDeploymentCheck(
                    check_name="disk_space_check",
                    severity=severity,
                    status="failed",
                    message=f"磁碟空間不足: {free_gb:.1f}GB 可用 (需要至少 {min_required}GB)",
                    details={'free_gb': free_gb, 'required_gb': min_required},
                    suggestions=[
                        "清理不必要的文件和目錄",
                        "移除舊的Docker映像: docker system prune -a",
                        "檢查日誌文件大小並清理"
                    ]
                )
                
        except Exception as e:
            return PreDeploymentCheck(
                check_name="disk_space_check",
                severity=CheckSeverity.WARNING,
                status="warning",
                message=f"無法檢查磁碟空間: {str(e)}",
                suggestions=["手動檢查磁碟空間是否足夠"]
            )
    
    def _check_cpu(self) -> PreDeploymentCheck:
        """檢查CPU"""
        try:
            cpu_count = os.cpu_count()
            min_required = self.requirements['min_cpu_cores']
            
            if cpu_count >= min_required:
                return PreDeploymentCheck(
                    check_name="cpu_check",
                    severity=CheckSeverity.INFO,
                    status="passed",
                    message=f"CPU核心數充足: {cpu_count} 核心",
                    details={'cpu_cores': cpu_count}
                )
            else:
                return PreDeploymentCheck(
                    check_name="cpu_check",
                    severity=CheckSeverity.WARNING,
                    status="warning",
                    message=f"CPU核心數較少: {cpu_count} 核心 (建議至少 {min_required} 核心)",
                    details={'cpu_cores': cpu_count, 'recommended': min_required},
                    suggestions=["系統可能運行較慢，建議使用更多CPU核心的機器"]
                )
                
        except Exception as e:
            return PreDeploymentCheck(
                check_name="cpu_check",
                severity=CheckSeverity.WARNING,
                status="warning",
                message=f"無法檢查CPU: {str(e)}",
                suggestions=["手動檢查CPU核心數是否足夠"]
            )
    
    def _check_operating_system(self) -> PreDeploymentCheck:
        """檢查作業系統"""
        try:
            system = platform.system()
            release = platform.release()
            version = platform.version()
            
            supported_systems = ['Linux', 'Darwin', 'Windows']
            
            if system in supported_systems:
                return PreDeploymentCheck(
                    check_name="os_check",
                    severity=CheckSeverity.INFO,
                    status="passed",
                    message=f"作業系統支援: {system} {release}",
                    details={'system': system, 'release': release, 'version': version}
                )
            else:
                return PreDeploymentCheck(
                    check_name="os_check",
                    severity=CheckSeverity.ERROR,
                    status="failed",
                    message=f"不支援的作業系統: {system}",
                    details={'system': system},
                    suggestions=["使用支援的作業系統: Linux, macOS, 或 Windows"]
                )
                
        except Exception as e:
            return PreDeploymentCheck(
                check_name="os_check",
                severity=CheckSeverity.WARNING,
                status="warning",
                message=f"無法檢查作業系統: {str(e)}"
            )


class PreDeploymentValidator:
    """部署前驗證器主類"""
    
    def __init__(self):
        self.system_checker = SystemResourceChecker()
    
    def run_full_validation(self) -> PreDeploymentResult:
        """執行完整的部署前驗證"""
        start_time = time.time()
        timestamp = datetime.now().isoformat()
        
        result = PreDeploymentResult(
            overall_status="ready",
            timestamp=timestamp,
            duration=0.0
        )
        
        print("🔍 執行部署前驗證檢查...")
        print("=" * 50)
        
        # 1. 系統資源檢查
        print("📊 檢查系統資源...")
        system_checks = self.system_checker.check_system_resources()
        for check in system_checks:
            result.add_check(check)
        
        # 計算整體狀態
        result.overall_status = self._calculate_overall_status(result.checks)
        result.duration = time.time() - start_time
        
        return result
    
    def _calculate_overall_status(self, checks: List[PreDeploymentCheck]) -> str:
        """計算整體狀態"""
        critical_failed = any(
            check.severity == CheckSeverity.CRITICAL and check.status == "failed"
            for check in checks
        )
        
        error_failed = any(
            check.severity == CheckSeverity.ERROR and check.status == "failed"
            for check in checks
        )
        
        has_warnings = any(
            check.status == "warning" or check.severity == CheckSeverity.WARNING
            for check in checks
        )
        
        if critical_failed or error_failed:
            return "not_ready"
        elif has_warnings:
            return "warning"
        else:
            return "ready"
    
    def generate_report(self, result: PreDeploymentResult) -> str:
        """生成驗證報告"""
        report_lines = []
        
        # 標題
        report_lines.append("=" * 60)
        report_lines.append("🚀 Red Team Automation 部署前驗證報告")
        report_lines.append("=" * 60)
        report_lines.append("")
        
        # 基本資訊
        status_emoji = {
            "ready": "✅",
            "warning": "⚠️",
            "not_ready": "❌"
        }
        
        report_lines.append(f"整體狀態: {status_emoji.get(result.overall_status, '❓')} {result.overall_status.upper()}")
        report_lines.append(f"檢查時間: {result.timestamp}")
        report_lines.append(f"檢查耗時: {result.duration:.2f} 秒")
        report_lines.append(f"檢查項目: {len(result.checks)}")
        report_lines.append("")
        
        # 統計
        passed = len([c for c in result.checks if c.status == "passed"])
        warnings = len([c for c in result.checks if c.status == "warning"])
        failed = len([c for c in result.checks if c.status == "failed"])
        
        report_lines.append("檢查結果統計:")
        report_lines.append(f"  ✅ 通過: {passed}")
        report_lines.append(f"  ⚠️ 警告: {warnings}")
        report_lines.append(f"  ❌ 失敗: {failed}")
        report_lines.append("")
        
        # 詳細結果
        report_lines.append("詳細檢查結果:")
        report_lines.append("-" * 40)
        
        for check in result.checks:
            status_symbol = {
                "passed": "✅",
                "warning": "⚠️",
                "failed": "❌"
            }.get(check.status, "❓")
            
            report_lines.append(f"{status_symbol} {check.check_name}: {check.message}")
            
            if check.suggestions:
                for suggestion in check.suggestions[:2]:  # 限制顯示的建議數量
                    report_lines.append(f"    💡 {suggestion}")
        
        report_lines.append("")
        
        return "\n".join(report_lines)
    
    def save_report(self, result: PreDeploymentResult, output_path: Optional[str] = None) -> str:
        """保存驗證報告"""
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"pre_deployment_validation_report_{timestamp}.txt"
        
        report_content = self.generate_report(result)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return output_path