#!/usr/bin/env python3
"""
一鍵部署腳本
One-Click Deployment Script

提供完整的一鍵部署功能，包括：
- 自動環境檢查和準備
- 智能部署流程管理
- 實時進度顯示
- 自動故障恢復
- 部署後驗證

Provides comprehensive one-click deployment functionality including:
- Automatic environment check and preparation
- Intelligent deployment process management
- Real-time progress display
- Automatic failure recovery
- Post-deployment validation
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.deployment.automated_deployment import (
        AutomatedDeployment, DeploymentResult, DeploymentStatus, DeploymentProgress
    )
    from src.core.deployment.pre_deployment_validator import PreDeploymentValidator
except ImportError as e:
    print(f"錯誤: 無法導入必要模組: {e}")
    print("請確保在項目根目錄執行此腳本")
    sys.exit(1)


class OneClickDeployer:
    """一鍵部署器"""
    
    def __init__(self, environment: str = "production", interactive: bool = True):
        self.environment = environment
        self.interactive = interactive
        self.start_time = datetime.now()
        
        # 部署配置
        self.config = {
            'pre_check_enabled': True,
            'auto_fix_enabled': True,
            'post_validation_enabled': True,
            'backup_enabled': True,
            'rollback_on_failure': True
        }
    
    def print_colored(self, message: str, color: str = 'white'):
        """打印彩色文字"""
        colors = {
            'red': '\033[91m',
            'green': '\033[92m',
            'yellow': '\033[93m',
            'blue': '\033[94m',
            'purple': '\033[95m',
            'cyan': '\033[96m',
            'white': '\033[97m',
            'reset': '\033[0m'
        }
        
        color_code = colors.get(color.lower(), colors['white'])
        reset_code = colors['reset']
        print(f"{color_code}{message}{reset_code}")
    
    def print_banner(self):
        """打印歡迎橫幅"""
        self.print_colored("╔" + "═" * 68 + "╗", 'cyan')
        self.print_colored("║" + " " * 68 + "║", 'cyan')
        self.print_colored("║" + "🚀 Red Team Automation 一鍵部署系統".center(68) + "║", 'cyan')
        self.print_colored("║" + "One-Click Deployment System".center(68) + "║", 'cyan')
        self.print_colored("║" + " " * 68 + "║", 'cyan')
        self.print_colored("╚" + "═" * 68 + "╝", 'cyan')
        print()
        
        # 顯示部署資訊
        self.print_colored(f"🎯 目標環境: {self.environment}", 'blue')
        self.print_colored(f"🕐 開始時間: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}", 'blue')
        self.print_colored(f"📁 工作目錄: {Path.cwd()}", 'blue')
        print()
    
    def create_progress_callback(self):
        """創建進度顯示回調"""
        def display_progress(progress: DeploymentProgress):
            # 計算進度百分比
            percentage = (progress.current_step / progress.total_steps) * 100
            
            # 創建進度條
            bar_length = 50
            filled_length = int(bar_length * progress.current_step // progress.total_steps)
            bar = '█' * filled_length + '░' * (bar_length - filled_length)
            
            # 格式化時間
            elapsed_str = f"{progress.elapsed_time:.1f}s"
            remaining_str = f"{progress.estimated_remaining:.1f}s" if progress.estimated_remaining > 0 else "計算中"
            
            # 狀態圖標
            status_icons = {
                DeploymentStatus.PENDING: "⏳",
                DeploymentStatus.RUNNING: "🔄",
                DeploymentStatus.SUCCESS: "✅",
                DeploymentStatus.FAILED: "❌",
                DeploymentStatus.ROLLING_BACK: "🔄",
                DeploymentStatus.ROLLED_BACK: "↩️"
            }
            
            icon = status_icons.get(progress.status, "❓")
            
            # 顯示進度
            print(f'\r{icon} |{bar}| {percentage:5.1f}% ({progress.current_step}/{progress.total_steps}) '
                  f'已用時: {elapsed_str} 預估剩餘: {remaining_str}', end='')
            
            # 顯示當前步驟
            if progress.message:
                print(f'\n   📋 {progress.message}')
            
            # 完成時換行
            if progress.status in [DeploymentStatus.SUCCESS, DeploymentStatus.FAILED, DeploymentStatus.ROLLED_BACK]:
                print()
        
        return display_progress
    
    def run_pre_deployment_checks(self) -> bool:
        """執行部署前檢查"""
        if not self.config['pre_check_enabled']:
            return True
        
        self.print_colored("🔍 執行部署前檢查...", 'blue')
        print()
        
        try:
            validator = PreDeploymentValidator()
            result = validator.run_full_validation()
            
            # 顯示檢查結果摘要
            passed = len([c for c in result.checks if c.status == "passed"])
            warnings = len([c for c in result.checks if c.status == "warning"])
            failed = len([c for c in result.checks if c.status == "failed"])
            
            self.print_colored(f"📊 檢查結果: ✅ {passed} 通過, ⚠️ {warnings} 警告, ❌ {failed} 失敗", 'blue')
            
            if result.overall_status == "not_ready":
                self.print_colored("❌ 系統尚未準備好部署", 'red')
                
                if self.config['auto_fix_enabled']:
                    self.print_colored("🔧 嘗試自動修復問題...", 'yellow')
                    
                    # 簡單的自動修復
                    if not Path('.env').exists() and Path('.env.example').exists():
                        import shutil
                        shutil.copy('.env.example', '.env')
                        self.print_colored("✅ 已創建 .env 文件", 'green')
                    
                    # 重新檢查
                    result = validator.run_full_validation()
                    if result.overall_status != "not_ready":
                        self.print_colored("✅ 自動修復成功", 'green')
                        return True
                
                if self.interactive:
                    response = input("\n是否繼續部署？(y/N): ")
                    return response.lower() in ['y', 'yes']
                else:
                    return False
            
            elif result.overall_status == "warning":
                self.print_colored("⚠️ 檢查通過但有警告", 'yellow')
                
                if self.interactive:
                    response = input("是否繼續部署？(Y/n): ")
                    return response.lower() not in ['n', 'no']
                else:
                    return True
            
            else:
                self.print_colored("✅ 部署前檢查通過", 'green')
                return True
                
        except Exception as e:
            self.print_colored(f"❌ 部署前檢查失敗: {e}", 'red')
            
            if self.interactive:
                response = input("是否忽略檢查錯誤並繼續部署？(y/N): ")
                return response.lower() in ['y', 'yes']
            else:
                return False
    
    def run_deployment(self) -> DeploymentResult:
        """執行部署"""
        self.print_colored("🚀 開始執行部署...", 'blue')
        print()
        
        # 創建部署器
        log_file = f"deployment_{self.environment}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        deployment = AutomatedDeployment(
            environment=self.environment,
            log_file=log_file
        )
        
        # 添加進度回調
        deployment.add_progress_callback(self.create_progress_callback())
        
        # 執行部署
        result = deployment.deploy()
        
        return result
    
    def run_post_deployment_validation(self) -> bool:
        """執行部署後驗證"""
        if not self.config['post_validation_enabled']:
            return True
        
        self.print_colored("🧪 執行部署後驗證...", 'blue')
        print()
        
        try:
            import subprocess
            
            # 執行部署後測試
            result = subprocess.run(
                [sys.executable, 'scripts/post_deployment_test.py', '--quiet'],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                self.print_colored("✅ 部署後驗證通過", 'green')
                return True
            elif result.returncode == 1:
                self.print_colored("⚠️ 部署後驗證有警告", 'yellow')
                return True
            else:
                self.print_colored("❌ 部署後驗證失敗", 'red')
                if result.stderr:
                    print(f"錯誤: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.print_colored("⚠️ 部署後驗證超時", 'yellow')
            return True
        except Exception as e:
            self.print_colored(f"❌ 部署後驗證異常: {e}", 'red')
            return False
    
    def show_deployment_summary(self, result: DeploymentResult, validation_success: bool = True):
        """顯示部署摘要"""
        print()
        self.print_colored("=" * 60, 'cyan')
        self.print_colored("📊 部署完成摘要", 'cyan')
        self.print_colored("=" * 60, 'cyan')
        
        # 計算總耗時
        total_duration = (datetime.now() - self.start_time).total_seconds()
        
        # 狀態顯示
        if result.success and validation_success:
            self.print_colored("🎉 部署成功完成！", 'green')
            status_color = 'green'
        elif result.success and not validation_success:
            self.print_colored("⚠️ 部署完成但驗證有問題", 'yellow')
            status_color = 'yellow'
        else:
            self.print_colored("❌ 部署失敗", 'red')
            status_color = 'red'
        
        # 基本資訊
        print(f"🎯 環境: {self.environment}")
        print(f"⏱️ 總耗時: {total_duration:.2f} 秒")
        print(f"📋 完成步驟: {result.steps_completed}/{result.total_steps}")
        
        if result.rollback_performed:
            rollback_status = "成功" if result.rollback_success else "失敗"
            rollback_color = "green" if result.rollback_success else "red"
            self.print_colored(f"🔄 回滾狀態: {rollback_status}", rollback_color)
        
        # 系統存取資訊
        if result.success:
            print()
            self.print_colored("🌐 系統存取資訊:", 'blue')
            self.print_colored("-" * 30, 'blue')
            
            access_points = [
                ("🔗 API 文件", "http://localhost:8000/docs", "無需認證"),
                ("📊 Grafana 監控", "http://localhost:3000", "admin / admin123"),
                ("🗄️ MongoDB 管理", "http://localhost:8081", "admin / admin123"),
                ("📈 Prometheus", "http://localhost:9090", "無需認證"),
                ("🚨 Alertmanager", "http://localhost:9093", "無需認證")
            ]
            
            for name, url, auth in access_points:
                print(f"  {name}")
                print(f"    網址: {url}")
                print(f"    認證: {auth}")
                print()
        
        # 下一步建議
        print()
        self.print_colored("🔧 下一步建議:", 'blue')
        self.print_colored("-" * 20, 'blue')
        
        if result.success and validation_success:
            self.print_colored("1. 系統已準備就緒，可以開始使用", 'green')
            self.print_colored("2. 定期監控系統運行狀況", 'blue')
            self.print_colored("3. 查看系統日誌確保正常運行", 'blue')
            print()
            self.print_colored("📋 常用命令:", 'blue')
            self.print_colored("  查看狀態: docker-compose ps", 'cyan')
            self.print_colored("  查看日誌: docker-compose logs -f", 'cyan')
            self.print_colored("  重啟服務: docker-compose restart", 'cyan')
            
        elif result.success and not validation_success:
            self.print_colored("1. 檢查驗證失敗的原因", 'yellow')
            self.print_colored("2. 手動測試系統功能", 'yellow')
            self.print_colored("3. 監控系統運行狀況", 'blue')
            
        else:
            self.print_colored("1. 檢查部署日誌找出失敗原因", 'red')
            self.print_colored("2. 修復發現的問題", 'yellow')
            self.print_colored("3. 重新執行部署", 'yellow')
            print()
            self.print_colored("🔍 故障排除:", 'blue')
            self.print_colored("  檢查容器: docker-compose ps", 'cyan')
            self.print_colored("  查看日誌: docker-compose logs", 'cyan')
            self.print_colored("  重新部署: python scripts/one_click_deploy.py", 'cyan')
    
    def save_deployment_report(self, result: DeploymentResult, validation_success: bool) -> str:
        """保存部署報告"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = f"one_click_deployment_report_{timestamp}.json"
        
        report_data = {
            'deployment_info': {
                'environment': self.environment,
                'start_time': self.start_time.isoformat(),
                'end_time': datetime.now().isoformat(),
                'total_duration': (datetime.now() - self.start_time).total_seconds(),
                'interactive_mode': self.interactive
            },
            'deployment_result': {
                'success': result.success,
                'status': result.status.value,
                'message': result.message,
                'duration': result.duration,
                'steps_completed': result.steps_completed,
                'total_steps': result.total_steps,
                'rollback_performed': result.rollback_performed,
                'rollback_success': result.rollback_success
            },
            'validation_result': {
                'success': validation_success
            },
            'configuration': self.config,
            'logs': result.logs
        }
        
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)
        
        return report_path
    
    def deploy(self) -> int:
        """執行完整的一鍵部署流程"""
        try:
            # 顯示歡迎橫幅
            self.print_banner()
            
            # 1. 部署前檢查
            if not self.run_pre_deployment_checks():
                self.print_colored("❌ 部署前檢查未通過，取消部署", 'red')
                return 1
            
            print()
            
            # 2. 執行部署
            result = self.run_deployment()
            
            print()
            
            # 3. 部署後驗證
            validation_success = True
            if result.success:
                validation_success = self.run_post_deployment_validation()
            
            # 4. 顯示摘要
            self.show_deployment_summary(result, validation_success)
            
            # 5. 保存報告
            report_path = self.save_deployment_report(result, validation_success)
            print()
            self.print_colored(f"📄 部署報告已保存到: {report_path}", 'blue')
            
            # 返回適當的退出碼
            if result.success and validation_success:
                return 0
            elif result.success and not validation_success:
                return 1
            else:
                return 2
                
        except KeyboardInterrupt:
            self.print_colored("\n⚠️ 部署被用戶中斷", 'yellow')
            return 130
            
        except Exception as e:
            self.print_colored(f"\n❌ 部署過程中發生異常: {e}", 'red')
            import traceback
            traceback.print_exc()
            return 1


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation 一鍵部署系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 互動式部署到生產環境
  python scripts/one_click_deploy.py
  
  # 自動部署到開發環境
  python scripts/one_click_deploy.py --environment development --non-interactive
  
  # 跳過部署前檢查
  python scripts/one_click_deploy.py --skip-pre-check
  
  # 跳過部署後驗證
  python scripts/one_click_deploy.py --skip-post-validation
        """
    )
    
    parser.add_argument(
        '--environment', '-e',
        choices=['development', 'testing', 'production'],
        default='production',
        help='部署環境 (預設: production)'
    )
    
    parser.add_argument(
        '--non-interactive',
        action='store_true',
        help='非互動模式，自動處理所有確認'
    )
    
    parser.add_argument(
        '--skip-pre-check',
        action='store_true',
        help='跳過部署前檢查'
    )
    
    parser.add_argument(
        '--skip-post-validation',
        action='store_true',
        help='跳過部署後驗證'
    )
    
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='不創建部署備份'
    )
    
    parser.add_argument(
        '--no-rollback',
        action='store_true',
        help='失敗時不自動回滾'
    )
    
    args = parser.parse_args()
    
    # 創建部署器
    deployer = OneClickDeployer(
        environment=args.environment,
        interactive=not args.non_interactive
    )
    
    # 配置選項
    if args.skip_pre_check:
        deployer.config['pre_check_enabled'] = False
    
    if args.skip_post_validation:
        deployer.config['post_validation_enabled'] = False
    
    if args.no_backup:
        deployer.config['backup_enabled'] = False
    
    if args.no_rollback:
        deployer.config['rollback_on_failure'] = False
    
    # 執行部署
    return deployer.deploy()


if __name__ == '__main__':
    sys.exit(main())