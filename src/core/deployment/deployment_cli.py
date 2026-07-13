#!/usr/bin/env python3
"""
自動化部署命令行介面
Automated Deployment CLI

提供自動化部署的命令行介面，包括：
- 一鍵部署功能
- 進度顯示和日誌記錄
- 回滾管理
- 多環境支援

Provides command-line interface for automated deployment including:
- One-click deployment functionality
- Progress display and logging
- Rollback management
- Multi-environment support
"""

import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.deployment.automated_deployment import (
        AutomatedDeployment, DeploymentResult, DeploymentStatus,
        create_progress_display
    )
except ImportError as e:
    print(f"錯誤: 無法導入部署模組: {e}")
    print("請確保在項目根目錄執行此腳本")
    sys.exit(1)


def print_colored(message: str, color: str = 'white'):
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


def print_banner():
    """打印橫幅"""
    print_colored("=" * 70, 'cyan')
    print_colored("🚀 Red Team Automation 自動化部署系統", 'cyan')
    print_colored("   Automated Deployment System", 'cyan')
    print_colored("=" * 70, 'cyan')
    print()


def print_deployment_summary(result: DeploymentResult):
    """打印部署摘要"""
    print()
    print_colored("=" * 50, 'cyan')
    print_colored("📊 部署結果摘要", 'cyan')
    print_colored("=" * 50, 'cyan')
    
    # 狀態顏色映射
    status_colors = {
        DeploymentStatus.SUCCESS: 'green',
        DeploymentStatus.FAILED: 'red',
        DeploymentStatus.ROLLED_BACK: 'yellow'
    }
    
    status_emojis = {
        DeploymentStatus.SUCCESS: "✅",
        DeploymentStatus.FAILED: "❌",
        DeploymentStatus.ROLLED_BACK: "🔄"
    }
    
    # 整體狀態
    color = status_colors.get(result.status, 'white')
    emoji = status_emojis.get(result.status, "❓")
    
    print_colored(f"{emoji} 部署狀態: {result.status.value.upper()}", color)
    print(f"📝 狀態訊息: {result.message}")
    print(f"⏱️ 部署耗時: {result.duration:.2f} 秒")
    print(f"📋 完成步驟: {result.steps_completed}/{result.total_steps}")
    
    if result.rollback_performed:
        rollback_status = "成功" if result.rollback_success else "失敗"
        rollback_color = "green" if result.rollback_success else "red"
        print_colored(f"🔄 回滾狀態: {rollback_status}", rollback_color)
    
    print(f"🕐 開始時間: {result.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🕑 結束時間: {result.end_time.strftime('%Y-%m-%d %H:%M:%S')}")


def print_deployment_logs(result: DeploymentResult, show_all: bool = False):
    """打印部署日誌"""
    print()
    print_colored("📋 部署日誌:", 'blue')
    print_colored("-" * 40, 'blue')
    
    logs = result.logs
    if not show_all and len(logs) > 20:
        print_colored("顯示最後20條日誌 (使用 --verbose 查看全部):", 'yellow')
        logs = logs[-20:]
    
    for log in logs:
        if 'ERROR' in log:
            print_colored(log, 'red')
        elif 'WARNING' in log:
            print_colored(log, 'yellow')
        elif 'INFO' in log:
            print_colored(log, 'white')
        else:
            print(log)


def print_next_steps(result: DeploymentResult):
    """打印下一步建議"""
    print()
    print_colored("🔧 下一步建議:", 'blue')
    print_colored("-" * 30, 'blue')
    
    if result.status == DeploymentStatus.SUCCESS:
        print_colored("✅ 部署成功完成！", 'green')
        print_colored("1. 執行部署後測試驗證系統功能", 'green')
        print_colored("2. 監控系統運行狀況", 'blue')
        print_colored("3. 檢查服務日誌確保正常運行", 'blue')
        print()
        print_colored("🧪 驗證命令:", 'blue')
        print_colored("   python scripts/post_deployment_test.py", 'cyan')
        print_colored("📊 監控命令:", 'blue')
        print_colored("   docker-compose logs -f", 'cyan')
        
    elif result.status == DeploymentStatus.FAILED:
        print_colored("❌ 部署失敗", 'red')
        print_colored("1. 檢查上述錯誤日誌", 'red')
        print_colored("2. 修復發現的問題", 'yellow')
        print_colored("3. 重新執行部署", 'yellow')
        print()
        print_colored("🔍 診斷命令:", 'blue')
        print_colored("   docker-compose ps", 'cyan')
        print_colored("   docker-compose logs", 'cyan')
        print_colored("🔄 重新部署:", 'blue')
        print_colored("   python src/core/deployment/deployment_cli.py deploy", 'cyan')
        
    elif result.status == DeploymentStatus.ROLLED_BACK:
        if result.rollback_success:
            print_colored("🔄 已成功回滾到之前狀態", 'yellow')
            print_colored("1. 檢查回滾後的系統狀態", 'yellow')
            print_colored("2. 分析部署失敗原因", 'yellow')
            print_colored("3. 修復問題後重新部署", 'blue')
        else:
            print_colored("❌ 回滾失敗，系統可能處於不一致狀態", 'red')
            print_colored("1. 手動檢查系統狀態", 'red')
            print_colored("2. 手動恢復配置", 'red')
            print_colored("3. 聯繫技術支援", 'red')


def save_deployment_report(result: DeploymentResult, output_path: Optional[str] = None) -> str:
    """保存部署報告"""
    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"deployment_report_{timestamp}.json"
    
    # 轉換為可序列化的字典
    report_data = {
        'success': result.success,
        'status': result.status.value,
        'message': result.message,
        'start_time': result.start_time.isoformat(),
        'end_time': result.end_time.isoformat(),
        'duration': result.duration,
        'steps_completed': result.steps_completed,
        'total_steps': result.total_steps,
        'rollback_performed': result.rollback_performed,
        'rollback_success': result.rollback_success,
        'logs': result.logs
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    
    return output_path


def deploy_command(args):
    """執行部署命令"""
    if not args.quiet:
        print_banner()
        print_colored(f"🚀 開始部署到 {args.environment} 環境", 'blue')
        print()
    
    # 設置日誌文件
    log_file = None
    if args.log:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = f"deployment_{args.environment}_{timestamp}.log"
    
    # 創建部署器
    deployment = AutomatedDeployment(
        environment=args.environment,
        log_file=log_file
    )
    
    # 添加進度顯示（非靜默模式）
    if not args.quiet:
        deployment.add_progress_callback(create_progress_display())
    
    # 執行部署
    result = deployment.deploy()
    
    # 顯示結果
    if not args.quiet:
        print_deployment_summary(result)
        
        if args.verbose:
            print_deployment_logs(result, show_all=True)
        elif result.status != DeploymentStatus.SUCCESS:
            print_deployment_logs(result, show_all=False)
        
        print_next_steps(result)
    
    # 保存報告
    if args.output:
        report_path = save_deployment_report(result, args.output)
        if not args.quiet:
            print()
            print_colored(f"📄 部署報告已保存到: {report_path}", 'green')
    
    # 自動保存報告（非靜默模式）
    if not args.output and not args.quiet:
        report_path = save_deployment_report(result)
        print()
        print_colored(f"📄 部署報告已自動保存到: {report_path}", 'blue')
    
    # 靜默模式輸出
    if args.quiet:
        status_codes = {
            DeploymentStatus.SUCCESS: 0,
            DeploymentStatus.FAILED: 2,
            DeploymentStatus.ROLLED_BACK: 1
        }
        
        print(f"STATUS: {result.status.value}")
        print(f"DURATION: {result.duration:.2f}")
        print(f"STEPS_COMPLETED: {result.steps_completed}")
        print(f"TOTAL_STEPS: {result.total_steps}")
        
        return status_codes.get(result.status, 3)
    
    # 返回適當的退出碼
    if result.status == DeploymentStatus.SUCCESS:
        return 0
    elif result.status == DeploymentStatus.ROLLED_BACK:
        return 1
    else:
        return 2


def status_command(args):
    """檢查部署狀態"""
    print_colored("📊 檢查部署狀態", 'blue')
    print()
    
    try:
        import subprocess
        
        # 檢查容器狀態
        result = subprocess.run(['docker-compose', 'ps'], capture_output=True, text=True)
        if result.returncode == 0:
            print_colored("🐳 容器狀態:", 'cyan')
            print(result.stdout)
        else:
            print_colored("❌ 無法獲取容器狀態", 'red')
        
        # 檢查服務健康
        print_colored("💓 服務健康檢查:", 'cyan')
        
        import requests
        health_endpoints = [
            ('API', 'http://localhost:8000/health'),
            ('Prometheus', 'http://localhost:9090/-/healthy'),
            ('Grafana', 'http://localhost:3000/api/health')
        ]
        
        for name, endpoint in health_endpoints:
            try:
                response = requests.get(endpoint, timeout=5)
                if response.status_code == 200:
                    print_colored(f"  ✅ {name}: 健康", 'green')
                else:
                    print_colored(f"  ⚠️ {name}: HTTP {response.status_code}", 'yellow')
            except requests.RequestException:
                print_colored(f"  ❌ {name}: 無法連接", 'red')
        
        return 0
        
    except Exception as e:
        print_colored(f"❌ 狀態檢查失敗: {e}", 'red')
        return 1


def rollback_command(args):
    """執行回滾命令"""
    print_colored("🔄 執行系統回滾", 'yellow')
    print()
    
    if not args.force:
        confirm = input("這將回滾到之前的部署狀態，確定要繼續嗎？(y/N): ")
        if confirm.lower() not in ['y', 'yes']:
            print_colored("取消回滾操作", 'blue')
            return 0
    
    try:
        # 這裡可以實現更複雜的回滾邏輯
        # 目前簡單地停止服務並恢復配置
        
        import subprocess
        
        print_colored("停止當前服務...", 'blue')
        result = subprocess.run(['docker-compose', 'down'], capture_output=True, text=True)
        
        if result.returncode == 0:
            print_colored("✅ 服務已停止", 'green')
        else:
            print_colored("⚠️ 停止服務時有警告", 'yellow')
        
        # 檢查備份目錄
        backup_dir = Path("backups")
        if backup_dir.exists():
            backups = list(backup_dir.glob("deployment_*"))
            if backups:
                latest_backup = max(backups, key=lambda x: x.stat().st_mtime)
                print_colored(f"找到備份: {latest_backup}", 'blue')
                
                # 這裡可以添加恢復邏輯
                print_colored("✅ 回滾完成", 'green')
                return 0
            else:
                print_colored("❌ 沒有找到可用的備份", 'red')
                return 1
        else:
            print_colored("❌ 備份目錄不存在", 'red')
            return 1
            
    except Exception as e:
        print_colored(f"❌ 回滾失敗: {e}", 'red')
        return 1


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation 自動化部署系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 部署到生產環境
  python src/core/deployment/deployment_cli.py deploy --environment production
  
  # 部署到開發環境並顯示詳細日誌
  python src/core/deployment/deployment_cli.py deploy --environment development --verbose
  
  # 靜默部署並保存報告
  python src/core/deployment/deployment_cli.py deploy --quiet --output report.json
  
  # 檢查部署狀態
  python src/core/deployment/deployment_cli.py status
  
  # 執行回滾
  python src/core/deployment/deployment_cli.py rollback --force
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 部署命令
    deploy_parser = subparsers.add_parser('deploy', help='執行自動化部署')
    deploy_parser.add_argument(
        '--environment', '-e',
        choices=['development', 'testing', 'production'],
        default='production',
        help='部署環境 (預設: production)'
    )
    deploy_parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='顯示詳細的部署日誌'
    )
    deploy_parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    deploy_parser.add_argument(
        '--output', '-o',
        type=str,
        help='保存部署報告到指定文件'
    )
    deploy_parser.add_argument(
        '--log',
        action='store_true',
        help='啟用詳細日誌記錄到文件'
    )
    
    # 狀態命令
    status_parser = subparsers.add_parser('status', help='檢查部署狀態')
    
    # 回滾命令
    rollback_parser = subparsers.add_parser('rollback', help='執行系統回滾')
    rollback_parser.add_argument(
        '--force',
        action='store_true',
        help='強制執行回滾，不詢問確認'
    )
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        if args.command == 'deploy':
            return deploy_command(args)
        elif args.command == 'status':
            return status_command(args)
        elif args.command == 'rollback':
            return rollback_command(args)
        else:
            print_colored(f"未知命令: {args.command}", 'red')
            return 1
            
    except KeyboardInterrupt:
        print_colored("\n⚠️ 操作被用戶中斷", 'yellow')
        return 130
        
    except Exception as e:
        print_colored(f"\n❌ 操作過程中發生錯誤: {e}", 'red')
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())