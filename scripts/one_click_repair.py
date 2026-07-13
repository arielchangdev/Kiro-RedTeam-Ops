#!/usr/bin/env python3
"""
一鍵修復快速啟動腳本
One-Click Repair Quick Start Script

提供簡化的一鍵修復入口，包括：
- 快速修復模式
- 健康檢查模式
- 問題檢測模式

Provides simplified one-click repair entry including:
- Quick repair mode
- Health check mode
- Issue detection mode
"""

import os
import sys
import asyncio
import argparse
from pathlib import Path

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.repair.one_click_repair import OneClickRepair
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


def print_welcome():
    """打印歡迎訊息"""
    print_colored("╔" + "═" * 68 + "╗", 'cyan')
    print_colored("║" + " " * 68 + "║", 'cyan')
    print_colored("║" + "🔧 Red Team Automation 一鍵修復".center(68) + "║", 'cyan')
    print_colored("║" + "One-Click Repair System".center(68) + "║", 'cyan')
    print_colored("║" + " " * 68 + "║", 'cyan')
    print_colored("╚" + "═" * 68 + "╝", 'cyan')
    print()


async def interactive_mode():
    """互動模式"""
    print_welcome()
    
    while True:
        print_colored("請選擇操作:", 'blue')
        print("1. 🔧 執行一鍵修復")
        print("2. 🔍 檢查系統健康")
        print("3. 🔎 檢測系統問題")
        print("4. 🔄 回滾修復操作")
        print("5. 📊 查看系統狀態")
        print("0. 🚪 退出")
        print()
        
        try:
            choice = input("請輸入選項 (0-5): ").strip()
            
            if choice == '0':
                print_colored("👋 再見！", 'green')
                break
            elif choice == '1':
                await run_repair()
            elif choice == '2':
                await run_health_check()
            elif choice == '3':
                await run_detect()
            elif choice == '4':
                await run_rollback()
            elif choice == '5':
                run_status()
            else:
                print_colored("❌ 無效選項，請重新選擇", 'red')
            
            print()
            input("按 Enter 鍵繼續...")
            print()
            
        except KeyboardInterrupt:
            print_colored("\n👋 再見！", 'green')
            break
        except Exception as e:
            print_colored(f"❌ 發生錯誤: {e}", 'red')


async def run_repair():
    """執行修復"""
    print_colored("🔧 開始執行一鍵修復...", 'blue')
    print()
    
    try:
        repair_system = OneClickRepair(interactive=True, auto_confirm=False)
        session = await repair_system.run_repair()
        
        # 保存報告
        report_path = repair_system.save_session_report()
        print()
        print_colored(f"📄 修復報告已保存到: {report_path}", 'blue')
        
        return session.issues_failed == 0
        
    except Exception as e:
        print_colored(f"❌ 修復過程中發生錯誤: {e}", 'red')
        return False


async def run_health_check():
    """執行健康檢查"""
    print_colored("🔍 執行系統健康檢查...", 'blue')
    print()
    
    try:
        from src.core.repair.one_click_repair import check_system_health
        
        health_status = await check_system_health()
        
        # 顯示結果
        overall_healthy = health_status.get('overall_healthy', False)
        if overall_healthy:
            print_colored("✅ 系統整體健康", 'green')
        else:
            print_colored("❌ 系統存在問題", 'red')
        
        # 顯示詳細資訊
        services = health_status.get('services', {})
        if services and 'error' not in services:
            print()
            print_colored("🐳 服務狀態:", 'blue')
            for service, info in services.items():
                status = "✅" if info.get('healthy', False) else "❌"
                print(f"  {status} {service}: {info.get('status', 'unknown')}")
        
        issues = health_status.get('issues', [])
        if issues:
            print()
            print_colored("🚨 發現的問題:", 'red')
            for issue in issues[:5]:  # 只顯示前5個
                print(f"  - {issue}")
        
        return overall_healthy
        
    except Exception as e:
        print_colored(f"❌ 健康檢查失敗: {e}", 'red')
        return False


async def run_detect():
    """執行問題檢測"""
    print_colored("🔎 檢測系統問題...", 'blue')
    print()
    
    try:
        from src.core.repair.one_click_repair import detect_issues
        
        issues = await detect_issues()
        
        if not issues:
            print_colored("✅ 未發現需要修復的問題", 'green')
            return True
        
        print_colored(f"🔍 發現 {len(issues)} 個問題", 'yellow')
        print()
        
        # 按嚴重程度分組顯示
        from src.core.repair.one_click_repair import RepairSeverity
        
        severity_groups = {}
        for issue in issues:
            severity = issue.severity
            if severity not in severity_groups:
                severity_groups[severity] = []
            severity_groups[severity].append(issue)
        
        severity_order = [RepairSeverity.CRITICAL, RepairSeverity.HIGH, RepairSeverity.MEDIUM, RepairSeverity.LOW]
        severity_colors = {
            RepairSeverity.CRITICAL: 'red',
            RepairSeverity.HIGH: 'red',
            RepairSeverity.MEDIUM: 'yellow',
            RepairSeverity.LOW: 'blue'
        }
        
        for severity in severity_order:
            if severity in severity_groups:
                color = severity_colors[severity]
                print_colored(f"{severity.value.upper()} 嚴重程度問題:", color)
                
                for issue in severity_groups[severity][:3]:  # 只顯示前3個
                    print(f"  • {issue.title}")
                    print(f"    組件: {issue.affected_component}")
                
                if len(severity_groups[severity]) > 3:
                    print(f"  ... 還有 {len(severity_groups[severity]) - 3} 個問題")
                print()
        
        return len([i for i in issues if i.severity in [RepairSeverity.CRITICAL, RepairSeverity.HIGH]]) == 0
        
    except Exception as e:
        print_colored(f"❌ 問題檢測失敗: {e}", 'red')
        return False


async def run_rollback():
    """執行回滾"""
    print_colored("🔄 執行修復回滾", 'yellow')
    print()
    
    confirm = input("這將回滾最近的修復操作，確定要繼續嗎？(y/N): ")
    if confirm.lower() not in ['y', 'yes']:
        print_colored("取消回滾操作", 'blue')
        return True
    
    try:
        repair_system = OneClickRepair(interactive=True)
        success = await repair_system.rollback_repairs()
        
        if success:
            print_colored("✅ 回滾操作完成", 'green')
        else:
            print_colored("❌ 回滾操作失敗", 'red')
        
        return success
        
    except Exception as e:
        print_colored(f"❌ 回滾過程中發生錯誤: {e}", 'red')
        return False


def run_status():
    """查看狀態"""
    print_colored("📊 修復系統狀態", 'blue')
    print()
    
    try:
        import json
        
        # 檢查修復報告文件
        report_files = list(Path('.').glob('repair_session_*.json'))
        
        if report_files:
            print_colored(f"📄 找到 {len(report_files)} 個修復會話報告", 'blue')
            
            # 顯示最近的會話
            recent_reports = sorted(report_files, key=lambda x: x.stat().st_mtime, reverse=True)[:3]
            
            for report_file in recent_reports:
                try:
                    with open(report_file, 'r', encoding='utf-8') as f:
                        session_data = json.load(f)
                    
                    session_id = session_data.get('session_id', 'unknown')
                    started_at = session_data.get('started_at', 'unknown')
                    total_issues = session_data.get('total_issues', 0)
                    issues_fixed = session_data.get('issues_fixed', 0)
                    
                    print(f"  📋 {session_id}")
                    print(f"     時間: {started_at}")
                    print(f"     修復: {issues_fixed}/{total_issues}")
                    
                except Exception:
                    print(f"  ❌ 無法讀取: {report_file.name}")
        else:
            print_colored("📄 沒有找到修復會話報告", 'yellow')
        
        # 檢查備份
        backup_dir = Path('backups')
        if backup_dir.exists():
            backup_files = list(backup_dir.glob('**/*'))
            if backup_files:
                print()
                print_colored(f"💾 找到 {len(backup_files)} 個備份文件", 'blue')
        
        return True
        
    except Exception as e:
        print_colored(f"❌ 狀態檢查失敗: {e}", 'red')
        return False


async def quick_mode(mode: str):
    """快速模式"""
    if mode == 'repair':
        print_colored("🔧 快速修復模式", 'blue')
        repair_system = OneClickRepair(interactive=False, auto_confirm=True)
        session = await repair_system.run_repair()
        return session.issues_failed == 0
    
    elif mode == 'check':
        print_colored("🔍 快速健康檢查", 'blue')
        return await run_health_check()
    
    elif mode == 'detect':
        print_colored("🔎 快速問題檢測", 'blue')
        return await run_detect()
    
    else:
        print_colored(f"❌ 未知模式: {mode}", 'red')
        return False


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation 一鍵修復快速啟動",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  # 互動模式
  python scripts/one_click_repair.py
  
  # 快速修復
  python scripts/one_click_repair.py --mode repair
  
  # 快速健康檢查
  python scripts/one_click_repair.py --mode check
  
  # 快速問題檢測
  python scripts/one_click_repair.py --mode detect
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['repair', 'check', 'detect'],
        help='快速模式：repair=修復, check=健康檢查, detect=問題檢測'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode:
            # 快速模式
            success = asyncio.run(quick_mode(args.mode))
            return 0 if success else 1
        else:
            # 互動模式
            asyncio.run(interactive_mode())
            return 0
            
    except KeyboardInterrupt:
        print_colored("\n⚠️ 操作被用戶中斷", 'yellow')
        return 130
        
    except Exception as e:
        print_colored(f"\n❌ 操作過程中發生錯誤: {e}", 'red')
        return 1


if __name__ == '__main__':
    sys.exit(main())