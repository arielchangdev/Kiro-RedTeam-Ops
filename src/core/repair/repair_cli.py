#!/usr/bin/env python3
"""
一鍵修復命令行介面
One-Click Repair CLI

提供一鍵修復的命令行介面，包括：
- 系統健康檢查
- 問題檢測和修復
- 修復會話管理
- 回滾功能

Provides command-line interface for one-click repair including:
- System health checking
- Issue detection and repair
- Repair session management
- Rollback functionality
"""

import os
import sys
import json
import asyncio
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.repair.one_click_repair import (
        OneClickRepair, RepairSession, RepairIssue, RepairSeverity,
        quick_repair, check_system_health, detect_issues
    )
except ImportError as e:
    print(f"錯誤: 無法導入修復模組: {e}")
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
    print_colored("🔧 Red Team Automation 一鍵修復系統", 'cyan')
    print_colored("   One-Click Repair System", 'cyan')
    print_colored("=" * 70, 'cyan')
    print()


async def repair_command(args):
    """執行修復命令"""
    if not args.quiet:
        print_banner()
    
    try:
        # 創建修復系統
        repair_system = OneClickRepair(
            interactive=not args.quiet,
            auto_confirm=args.auto_confirm
        )
        
        # 執行修復
        session = await repair_system.run_repair()
        
        # 保存報告
        if args.output:
            report_path = repair_system.save_session_report(args.output)
            if not args.quiet:
                print()
                print_colored(f"📄 修復報告已保存到: {report_path}", 'green')
        
        # 自動保存報告（非靜默模式）
        if not args.output and not args.quiet:
            report_path = repair_system.save_session_report()
            print()
            print_colored(f"📄 修復報告已自動保存到: {report_path}", 'blue')
        
        # 靜默模式輸出
        if args.quiet:
            print(f"SESSION_ID: {session.session_id}")
            print(f"TOTAL_ISSUES: {session.total_issues}")
            print(f"ISSUES_FIXED: {session.issues_fixed}")
            print(f"ISSUES_FAILED: {session.issues_failed}")
            print(f"ISSUES_SKIPPED: {session.issues_skipped}")
            
            if session.issues_failed == 0:
                return 0
            elif session.issues_fixed > session.issues_failed:
                return 1
            else:
                return 2
        
        # 返回適當的退出碼
        if session.issues_failed == 0:
            return 0
        elif session.issues_fixed > session.issues_failed:
            return 1
        else:
            return 2
            
    except Exception as e:
        if not args.quiet:
            print_colored(f"❌ 修復過程中發生錯誤: {e}", 'red')
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


async def check_command(args):
    """執行健康檢查命令"""
    if not args.quiet:
        print_colored("🔍 執行系統健康檢查", 'blue')
        print()
    
    try:
        health_status = await check_system_health()
        
        if not args.quiet:
            # 顯示詳細健康狀況
            print_colored("📊 系統健康狀況:", 'cyan')
            print_colored("-" * 40, 'cyan')
            
            # 整體狀態
            overall_healthy = health_status.get('overall_healthy', False)
            if overall_healthy:
                print_colored("✅ 整體狀態: 健康", 'green')
            else:
                print_colored("❌ 整體狀態: 異常", 'red')
            
            # 服務狀態
            services = health_status.get('services', {})
            if services and 'error' not in services:
                print()
                print_colored("🐳 容器服務:", 'blue')
                for service, info in services.items():
                    status = "✅" if info.get('healthy', False) else "❌"
                    print(f"  {status} {service}: {info.get('status', 'unknown')}")
            
            # 資源狀態
            resources = health_status.get('resources', {})
            if resources and 'error' not in resources:
                print()
                print_colored("💾 系統資源:", 'blue')
                
                if 'disk' in resources:
                    disk = resources['disk']
                    status = "✅" if disk.get('healthy', True) else "❌"
                    print(f"  {status} 磁碟空間: {disk.get('usage_percent', 'unknown')}")
                
                if 'memory' in resources:
                    memory = resources['memory']
                    status = "✅" if memory.get('healthy', True) else "❌"
                    print(f"  {status} 記憶體: {memory.get('used', 'unknown')}/{memory.get('total', 'unknown')}")
            
            # 網路狀態
            network = health_status.get('network', {})
            if network and 'error' not in network:
                print()
                print_colored("🌐 網路連接:", 'blue')
                for port_key, info in network.items():
                    if port_key.startswith('port_'):
                        port = info.get('port', 'unknown')
                        status = "✅" if info.get('accessible', False) else "❌"
                        print(f"  {status} 端口 {port}: {'可達' if info.get('accessible', False) else '不可達'}")
            
            # 服務端點
            endpoints = health_status.get('service_endpoints', {})
            if endpoints:
                print()
                print_colored("🔗 服務端點:", 'blue')
                for service, info in endpoints.items():
                    status = "✅" if info.get('healthy', False) else "❌"
                    status_code = info.get('status_code', 'N/A')
                    print(f"  {status} {service}: HTTP {status_code}")
            
            # 問題和警告
            issues = health_status.get('issues', [])
            warnings = health_status.get('warnings', [])
            
            if issues:
                print()
                print_colored("🚨 發現的問題:", 'red')
                for issue in issues:
                    print(f"  - {issue}")
            
            if warnings:
                print()
                print_colored("⚠️ 警告:", 'yellow')
                for warning in warnings:
                    print(f"  - {warning}")
        
        # 保存報告
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(health_status, f, indent=2, ensure_ascii=False)
            
            if not args.quiet:
                print()
                print_colored(f"📄 健康檢查報告已保存到: {args.output}", 'green')
        
        # 靜默模式輸出
        if args.quiet:
            overall_healthy = health_status.get('overall_healthy', False)
            print(f"HEALTHY: {overall_healthy}")
            print(f"ISSUES: {len(health_status.get('issues', []))}")
            print(f"WARNINGS: {len(health_status.get('warnings', []))}")
        
        # 返回適當的退出碼
        if health_status.get('overall_healthy', False):
            return 0
        elif health_status.get('warnings', []):
            return 1
        else:
            return 2
            
    except Exception as e:
        if not args.quiet:
            print_colored(f"❌ 健康檢查失敗: {e}", 'red')
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


async def detect_command(args):
    """執行問題檢測命令"""
    if not args.quiet:
        print_colored("🔍 檢測系統問題", 'blue')
        print()
    
    try:
        issues = await detect_issues()
        
        if not args.quiet:
            if not issues:
                print_colored("✅ 未發現需要修復的問題", 'green')
            else:
                print_colored(f"🔍 發現 {len(issues)} 個問題", 'yellow')
                print()
                
                # 按嚴重程度分組
                severity_groups = {}
                for issue in issues:
                    severity = issue.severity
                    if severity not in severity_groups:
                        severity_groups[severity] = []
                    severity_groups[severity].append(issue)
                
                # 顯示問題
                severity_order = [RepairSeverity.CRITICAL, RepairSeverity.HIGH, RepairSeverity.MEDIUM, RepairSeverity.LOW]
                severity_colors = {
                    RepairSeverity.CRITICAL: 'red',
                    RepairSeverity.HIGH: 'red',
                    RepairSeverity.MEDIUM: 'yellow',
                    RepairSeverity.LOW: 'blue'
                }
                
                severity_icons = {
                    RepairSeverity.CRITICAL: "💥",
                    RepairSeverity.HIGH: "🚨",
                    RepairSeverity.MEDIUM: "⚠️",
                    RepairSeverity.LOW: "ℹ️"
                }
                
                for severity in severity_order:
                    if severity in severity_groups:
                        color = severity_colors[severity]
                        icon = severity_icons[severity]
                        
                        print_colored(f"{icon} {severity.value.upper()} 嚴重程度問題:", color)
                        
                        for issue in severity_groups[severity]:
                            print(f"  • {issue.title}")
                            print(f"    組件: {issue.affected_component}")
                            print(f"    描述: {issue.description}")
                            print(f"    可自動修復: {'是' if issue.auto_fixable else '否'}")
                            if issue.requires_confirmation:
                                print(f"    需要確認: 是")
                            print()
        
        # 保存報告
        if args.output:
            issues_data = []
            for issue in issues:
                issue_data = {
                    'issue_id': issue.issue_id,
                    'category': issue.category.value,
                    'severity': issue.severity.value,
                    'title': issue.title,
                    'description': issue.description,
                    'affected_component': issue.affected_component,
                    'auto_fixable': issue.auto_fixable,
                    'requires_confirmation': issue.requires_confirmation,
                    'estimated_time': issue.estimated_time
                }
                issues_data.append(issue_data)
            
            report_data = {
                'timestamp': datetime.now().isoformat(),
                'total_issues': len(issues),
                'issues': issues_data
            }
            
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            
            if not args.quiet:
                print_colored(f"📄 問題檢測報告已保存到: {args.output}", 'green')
        
        # 靜默模式輸出
        if args.quiet:
            print(f"TOTAL_ISSUES: {len(issues)}")
            
            severity_counts = {}
            auto_fixable_count = 0
            
            for issue in issues:
                severity = issue.severity.value
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
                if issue.auto_fixable:
                    auto_fixable_count += 1
            
            for severity, count in severity_counts.items():
                print(f"{severity.upper()}_ISSUES: {count}")
            
            print(f"AUTO_FIXABLE: {auto_fixable_count}")
        
        # 返回適當的退出碼
        if not issues:
            return 0
        else:
            critical_high = len([i for i in issues if i.severity in [RepairSeverity.CRITICAL, RepairSeverity.HIGH]])
            if critical_high > 0:
                return 2
            else:
                return 1
                
    except Exception as e:
        if not args.quiet:
            print_colored(f"❌ 問題檢測失敗: {e}", 'red')
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


async def rollback_command(args):
    """執行回滾命令"""
    if not args.quiet:
        print_colored("🔄 執行修復回滾", 'yellow')
        print()
    
    if not args.force:
        if not args.quiet:
            confirm = input("這將回滾最近的修復操作，確定要繼續嗎？(y/N): ")
            if confirm.lower() not in ['y', 'yes']:
                print_colored("取消回滾操作", 'blue')
                return 0
    
    try:
        repair_system = OneClickRepair(interactive=not args.quiet)
        success = await repair_system.rollback_repairs(args.session_id)
        
        if success:
            if not args.quiet:
                print_colored("✅ 回滾操作完成", 'green')
            return 0
        else:
            if not args.quiet:
                print_colored("❌ 回滾操作失敗", 'red')
            return 1
            
    except Exception as e:
        if not args.quiet:
            print_colored(f"❌ 回滾過程中發生錯誤: {e}", 'red')
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


def status_command(args):
    """檢查修復系統狀態"""
    print_colored("📊 修復系統狀態", 'blue')
    print()
    
    try:
        # 檢查修復報告文件
        report_files = list(Path('.').glob('repair_session_*.json'))
        
        if report_files:
            print_colored(f"📄 找到 {len(report_files)} 個修復會話報告", 'blue')
            
            # 顯示最近的幾個會話
            recent_reports = sorted(report_files, key=lambda x: x.stat().st_mtime, reverse=True)[:5]
            
            for report_file in recent_reports:
                try:
                    with open(report_file, 'r', encoding='utf-8') as f:
                        session_data = json.load(f)
                    
                    session_id = session_data.get('session_id', 'unknown')
                    started_at = session_data.get('started_at', 'unknown')
                    total_issues = session_data.get('total_issues', 0)
                    issues_fixed = session_data.get('issues_fixed', 0)
                    issues_failed = session_data.get('issues_failed', 0)
                    
                    print(f"  📋 {session_id}")
                    print(f"     時間: {started_at}")
                    print(f"     問題: {total_issues} 總計, {issues_fixed} 修復, {issues_failed} 失敗")
                    print()
                    
                except Exception as e:
                    print(f"  ❌ 無法讀取報告: {report_file} - {e}")
        else:
            print_colored("📄 沒有找到修復會話報告", 'yellow')
        
        # 檢查備份文件
        backup_dir = Path('backups')
        if backup_dir.exists():
            backup_files = list(backup_dir.glob('**/*.backup'))
            if backup_files:
                print_colored(f"💾 找到 {len(backup_files)} 個備份文件", 'blue')
            else:
                print_colored("💾 沒有找到備份文件", 'yellow')
        else:
            print_colored("💾 備份目錄不存在", 'yellow')
        
        return 0
        
    except Exception as e:
        print_colored(f"❌ 狀態檢查失敗: {e}", 'red')
        return 1


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation 一鍵修復系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 執行一鍵修復
  python src/core/repair/repair_cli.py repair
  
  # 靜默修復並自動確認
  python src/core/repair/repair_cli.py repair --quiet --auto-confirm
  
  # 檢查系統健康狀況
  python src/core/repair/repair_cli.py check
  
  # 檢測問題但不修復
  python src/core/repair/repair_cli.py detect
  
  # 回滾最近的修復
  python src/core/repair/repair_cli.py rollback --force
  
  # 查看修復系統狀態
  python src/core/repair/repair_cli.py status
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 修復命令
    repair_parser = subparsers.add_parser('repair', help='執行一鍵修復')
    repair_parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    repair_parser.add_argument(
        '--auto-confirm',
        action='store_true',
        help='自動確認所有修復操作'
    )
    repair_parser.add_argument(
        '--output', '-o',
        type=str,
        help='保存修復報告到指定文件'
    )
    
    # 健康檢查命令
    check_parser = subparsers.add_parser('check', help='檢查系統健康狀況')
    check_parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    check_parser.add_argument(
        '--output', '-o',
        type=str,
        help='保存健康檢查報告到指定文件'
    )
    
    # 問題檢測命令
    detect_parser = subparsers.add_parser('detect', help='檢測系統問題')
    detect_parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    detect_parser.add_argument(
        '--output', '-o',
        type=str,
        help='保存問題檢測報告到指定文件'
    )
    
    # 回滾命令
    rollback_parser = subparsers.add_parser('rollback', help='回滾修復操作')
    rollback_parser.add_argument(
        '--session-id',
        type=str,
        help='指定要回滾的會話ID'
    )
    rollback_parser.add_argument(
        '--force',
        action='store_true',
        help='強制執行回滾，不詢問確認'
    )
    rollback_parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式'
    )
    
    # 狀態命令
    status_parser = subparsers.add_parser('status', help='查看修復系統狀態')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        if args.command == 'repair':
            return asyncio.run(repair_command(args))
        elif args.command == 'check':
            return asyncio.run(check_command(args))
        elif args.command == 'detect':
            return asyncio.run(detect_command(args))
        elif args.command == 'rollback':
            return asyncio.run(rollback_command(args))
        elif args.command == 'status':
            return status_command(args)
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