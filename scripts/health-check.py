#!/usr/bin/env python3
"""
一鍵系統健康檢查腳本
One-click System Health Check Script

這個腳本提供快速的系統健康檢查，包括：
- 容器狀態檢查
- 服務連接性測試
- 配置檔案驗證
- 資源使用情況
- 快速修復建議

This script provides quick system health checks including:
- Container status check
- Service connectivity test
- Configuration file validation
- Resource usage
- Quick repair suggestions
"""

import os
import sys
import json
import time
import subprocess
import socket
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.diagnostics.system_diagnostics import SystemDiagnostics
    from src.core.diagnostics.cli import print_colored
except ImportError:
    print("警告: 無法導入診斷模組，將使用基本檢查功能")
    SystemDiagnostics = None

class QuickHealthChecker:
    """快速健康檢查器"""
    
    def __init__(self):
        self.results = []
        self.recommendations = []
        self.critical_issues = []
        
    def run_quick_check(self) -> Dict:
        """執行快速健康檢查"""
        print_colored("🏥 Red Team Automation 快速健康檢查", 'cyan')
        print_colored("="*60, 'cyan')
        print()
        
        start_time = time.time()
        
        # 執行各項快速檢查
        self._check_docker_status()
        self._check_critical_services()
        self._check_basic_connectivity()
        self._check_disk_space()
        self._check_memory_usage()
        self._check_critical_files()
        
        end_time = time.time()
        duration = end_time - start_time
        
        # 生成快速報告
        report = self._generate_quick_report(duration)
        
        return report
    
    def _check_docker_status(self):
        """檢查Docker狀態"""
        print_colored("🐳 檢查Docker狀態...", 'blue')
        
        try:
            # 檢查Docker是否運行
            result = subprocess.run(['docker', 'info'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                self._add_result('docker', 'healthy', '✓ Docker服務正常運行')
                
                # 檢查容器狀態
                self._check_container_status()
            else:
                self._add_result('docker', 'error', '✗ Docker服務未運行')
                self.critical_issues.append('Docker服務未啟動，請執行: systemctl start docker')
                
        except subprocess.TimeoutExpired:
            self._add_result('docker', 'error', '✗ Docker命令執行超時')
            self.critical_issues.append('Docker響應緩慢，可能需要重啟Docker服務')
        except FileNotFoundError:
            self._add_result('docker', 'error', '✗ Docker未安裝')
            self.critical_issues.append('請安裝Docker: https://docs.docker.com/get-docker/')
        except Exception as e:
            self._add_result('docker', 'error', f'✗ Docker檢查失敗: {str(e)}')
    
    def _check_container_status(self):
        """檢查容器狀態"""
        try:
            result = subprocess.run(['docker', 'ps', '--format', 'json'], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                self._add_result('containers', 'error', '✗ 無法獲取容器狀態')
                return
            
            if not result.stdout.strip():
                self._add_result('containers', 'warning', '⚠ 沒有運行中的容器')
                self.recommendations.append('啟動系統容器: docker-compose up -d')
                return
            
            containers = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        container_info = json.loads(line)
                        containers.append(container_info)
                    except json.JSONDecodeError:
                        continue
            
            # 檢查關鍵容器
            critical_containers = ['redteam-api', 'mongodb', 'redis']
            running_containers = [c.get('Names', '') for c in containers]
            
            missing_containers = []
            for critical in critical_containers:
                found = any(critical in name for name in running_containers)
                if not found:
                    missing_containers.append(critical)
            
            if missing_containers:
                self._add_result('containers', 'error', 
                               f'✗ 關鍵容器未運行: {", ".join(missing_containers)}')
                self.critical_issues.append(f'啟動缺失的容器: docker-compose up -d {" ".join(missing_containers)}')
            else:
                self._add_result('containers', 'healthy', 
                               f'✓ 所有關鍵容器正在運行 ({len(containers)}個容器)')
                
        except Exception as e:
            self._add_result('containers', 'error', f'✗ 容器檢查失敗: {str(e)}')
    
    def _check_critical_services(self):
        """檢查關鍵服務"""
        print_colored("🔍 檢查關鍵服務...", 'blue')
        
        services = {
            'API服務': ('localhost', 8000),
            'MongoDB': ('localhost', 27017),
            'Redis': ('localhost', 6379),
            'Prometheus': ('localhost', 9090)
        }
        
        healthy_services = 0
        total_services = len(services)
        
        for service_name, (host, port) in services.items():
            if self._check_port_connectivity(host, port):
                self._add_result('services', 'healthy', f'✓ {service_name} 可達 ({port})')
                healthy_services += 1
            else:
                self._add_result('services', 'error', f'✗ {service_name} 不可達 ({port})')
                
                # 提供具體的修復建議
                if service_name == 'API服務':
                    self.recommendations.append('檢查API服務容器: docker logs redteam-api')
                elif service_name == 'MongoDB':
                    self.recommendations.append('檢查MongoDB容器: docker logs mongodb')
                elif service_name == 'Redis':
                    self.recommendations.append('檢查Redis容器: docker logs redis')
        
        if healthy_services == total_services:
            self._add_result('services', 'healthy', f'✓ 所有服務正常 ({healthy_services}/{total_services})')
        elif healthy_services > 0:
            self._add_result('services', 'warning', f'⚠ 部分服務異常 ({healthy_services}/{total_services})')
        else:
            self._add_result('services', 'error', f'✗ 所有服務都不可達')
            self.critical_issues.append('所有服務都無法連接，請檢查Docker Compose配置並重啟服務')
    
    def _check_port_connectivity(self, host: str, port: int, timeout: int = 3) -> bool:
        """檢查端口連接性"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def _check_basic_connectivity(self):
        """檢查基本連接性"""
        print_colored("🌐 檢查網路連接...", 'blue')
        
        # 檢查本地回環
        if self._check_port_connectivity('127.0.0.1', 80, 1):
            self._add_result('network', 'healthy', '✓ 本地網路正常')
        else:
            # 嘗試其他方式檢查網路
            try:
                import urllib.request
                urllib.request.urlopen('http://www.google.com', timeout=5)
                self._add_result('network', 'healthy', '✓ 網路連接正常')
            except:
                self._add_result('network', 'warning', '⚠ 網路連接可能有問題')
                self.recommendations.append('檢查網路連接和防火牆設定')
    
    def _check_disk_space(self):
        """檢查磁碟空間"""
        print_colored("💾 檢查磁碟空間...", 'blue')
        
        try:
            import shutil
            total, used, free = shutil.disk_usage('.')
            
            free_gb = free // (1024**3)
            total_gb = total // (1024**3)
            usage_percent = (used / total) * 100
            
            if usage_percent > 90:
                self._add_result('disk', 'error', f'✗ 磁碟空間不足: {usage_percent:.1f}% 已使用')
                self.critical_issues.append(f'磁碟空間不足，剩餘 {free_gb}GB，請清理磁碟空間')
            elif usage_percent > 80:
                self._add_result('disk', 'warning', f'⚠ 磁碟空間偏低: {usage_percent:.1f}% 已使用')
                self.recommendations.append(f'磁碟空間偏低，剩餘 {free_gb}GB，建議清理不必要的文件')
            else:
                self._add_result('disk', 'healthy', f'✓ 磁碟空間充足: {free_gb}GB 可用')
                
        except Exception as e:
            self._add_result('disk', 'warning', f'⚠ 無法檢查磁碟空間: {str(e)}')
    
    def _check_memory_usage(self):
        """檢查記憶體使用情況"""
        print_colored("🧠 檢查記憶體使用...", 'blue')
        
        try:
            if os.name == 'nt':  # Windows
                import psutil
                memory = psutil.virtual_memory()
                usage_percent = memory.percent
                available_gb = memory.available // (1024**3)
            else:  # Linux/Unix
                with open('/proc/meminfo', 'r') as f:
                    meminfo = f.read()
                
                mem_total = int([line for line in meminfo.split('\n') if 'MemTotal' in line][0].split()[1]) * 1024
                mem_available = int([line for line in meminfo.split('\n') if 'MemAvailable' in line][0].split()[1]) * 1024
                
                usage_percent = ((mem_total - mem_available) / mem_total) * 100
                available_gb = mem_available // (1024**3)
            
            if usage_percent > 90:
                self._add_result('memory', 'error', f'✗ 記憶體不足: {usage_percent:.1f}% 已使用')
                self.critical_issues.append(f'記憶體不足，可用 {available_gb}GB，請關閉不必要的程序')
            elif usage_percent > 80:
                self._add_result('memory', 'warning', f'⚠ 記憶體使用偏高: {usage_percent:.1f}% 已使用')
                self.recommendations.append(f'記憶體使用偏高，可用 {available_gb}GB，建議監控記憶體使用')
            else:
                self._add_result('memory', 'healthy', f'✓ 記憶體使用正常: {usage_percent:.1f}% 已使用')
                
        except Exception as e:
            self._add_result('memory', 'warning', f'⚠ 無法檢查記憶體使用: {str(e)}')
    
    def _check_critical_files(self):
        """檢查關鍵文件"""
        print_colored("📁 檢查關鍵文件...", 'blue')
        
        critical_files = [
            'docker-compose.yml',
            'docker/prometheus/prometheus.yml',
            '.env.example'
        ]
        
        missing_files = []
        for file_path in critical_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            self._add_result('files', 'error', f'✗ 關鍵文件缺失: {", ".join(missing_files)}')
            self.critical_issues.append('關鍵配置文件缺失，請檢查項目完整性')
        else:
            self._add_result('files', 'healthy', '✓ 所有關鍵文件存在')
    
    def _add_result(self, category: str, status: str, message: str):
        """添加檢查結果"""
        self.results.append({
            'category': category,
            'status': status,
            'message': message,
            'timestamp': datetime.now().isoformat()
        })
    
    def _generate_quick_report(self, duration: float) -> Dict:
        """生成快速報告"""
        # 統計結果
        healthy_count = len([r for r in self.results if r['status'] == 'healthy'])
        warning_count = len([r for r in self.results if r['status'] == 'warning'])
        error_count = len([r for r in self.results if r['status'] == 'error'])
        total_count = len(self.results)
        
        # 確定整體狀態
        if error_count > 0:
            overall_status = 'error'
            status_emoji = '🔴'
        elif warning_count > 0:
            overall_status = 'warning'
            status_emoji = '🟡'
        else:
            overall_status = 'healthy'
            status_emoji = '🟢'
        
        report = {
            'overall_status': overall_status,
            'status_emoji': status_emoji,
            'total_checks': total_count,
            'healthy_count': healthy_count,
            'warning_count': warning_count,
            'error_count': error_count,
            'duration': round(duration, 2),
            'results': self.results,
            'recommendations': self.recommendations,
            'critical_issues': self.critical_issues,
            'timestamp': datetime.now().isoformat()
        }
        
        return report

def print_quick_report(report: Dict):
    """打印快速報告"""
    print()
    print_colored("="*60, 'cyan')
    print_colored(f"{report['status_emoji']} 快速健康檢查結果", 'cyan')
    print_colored("="*60, 'cyan')
    
    # 整體狀態
    status_color = {
        'healthy': 'green',
        'warning': 'yellow',
        'error': 'red'
    }.get(report['overall_status'], 'white')
    
    print_colored(f"整體狀態: {report['overall_status'].upper()}", status_color)
    print(f"檢查耗時: {report['duration']}秒")
    print(f"檢查項目: {report['total_checks']}")
    print_colored(f"✓ 正常: {report['healthy_count']}", 'green')
    print_colored(f"⚠ 警告: {report['warning_count']}", 'yellow')
    print_colored(f"✗ 錯誤: {report['error_count']}", 'red')
    
    # 顯示結果
    print("\n" + "詳細結果:")
    print("-" * 40)
    for result in report['results']:
        color = {
            'healthy': 'green',
            'warning': 'yellow',
            'error': 'red'
        }.get(result['status'], 'white')
        print_colored(f"  {result['message']}", color)
    
    # 顯示關鍵問題
    if report['critical_issues']:
        print()
        print_colored("🚨 關鍵問題 (需要立即處理):", 'red')
        print("-" * 40)
        for i, issue in enumerate(report['critical_issues'], 1):
            print_colored(f"  {i}. {issue}", 'red')
    
    # 顯示建議
    if report['recommendations']:
        print()
        print_colored("💡 建議:", 'yellow')
        print("-" * 40)
        for i, rec in enumerate(report['recommendations'], 1):
            print_colored(f"  {i}. {rec}", 'yellow')
    
    # 下一步建議
    print()
    print_colored("🔧 下一步:", 'blue')
    print("-" * 40)
    if report['error_count'] > 0:
        print_colored("  1. 優先處理上述關鍵問題", 'blue')
        print_colored("  2. 執行完整診斷: python scripts/run_diagnostics.py", 'blue')
        print_colored("  3. 查看詳細日誌: docker-compose logs", 'blue')
    elif report['warning_count'] > 0:
        print_colored("  1. 處理警告項目以優化系統", 'blue')
        print_colored("  2. 定期執行健康檢查", 'blue')
    else:
        print_colored("  ✓ 系統運行良好，建議定期執行健康檢查", 'green')

def main():
    """主函數"""
    try:
        # 執行快速健康檢查
        checker = QuickHealthChecker()
        report = checker.run_quick_check()
        
        # 顯示報告
        print_quick_report(report)
        
        # 如果有SystemDiagnostics可用，提供完整診斷選項
        if SystemDiagnostics and (report['error_count'] > 0 or report['warning_count'] > 0):
            print()
            response = input("是否執行完整系統診斷? (y/N): ").strip().lower()
            if response in ['y', 'yes', '是']:
                print()
                print_colored("正在執行完整系統診斷...", 'blue')
                
                diagnostics = SystemDiagnostics()
                full_report = diagnostics.run_full_diagnostics()
                
                # 保存完整報告
                output_path = diagnostics.save_report(full_report)
                print_colored(f"完整診斷報告已保存到: {output_path}", 'green')
        
        # 返回適當的退出碼
        if report['error_count'] > 0:
            return 1
        elif report['warning_count'] > 0:
            return 2
        else:
            return 0
            
    except KeyboardInterrupt:
        print_colored("\n健康檢查被用戶中斷", 'yellow')
        return 130
    except Exception as e:
        print_colored(f"健康檢查過程中發生錯誤: {e}", 'red')
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    sys.exit(main())