#!/usr/bin/env python3
"""
部署前自動化檢查腳本
Automated Pre-deployment Check Script

此腳本執行完整的部署前驗證檢查，包括：
- 系統資源和環境需求檢查
- 配置檔案完整性和語法驗證
- 端口衝突和服務衝突檢測
- 生成詳細的驗證報告

This script performs comprehensive pre-deployment validation including:
- System resource and environment requirements check
- Configuration file integrity and syntax validation
- Port conflict and service conflict detection
- Generate detailed validation report
"""

import os
import sys
import argparse
import json
from pathlib import Path
from datetime import datetime

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.deployment.pre_deployment_validator import PreDeploymentValidator, PreDeploymentResult
    from src.core.diagnostics.cli import print_colored
except ImportError as e:
    print(f"錯誤: 無法導入必要模組: {e}")
    print("請確保在項目根目錄執行此腳本")
    sys.exit(1)


def print_banner():
    """打印橫幅"""
    print_colored("=" * 70, 'cyan')
    print_colored("🚀 Red Team Automation 部署前驗證檢查", 'cyan')
    print_colored("   Pre-deployment Validation Check", 'cyan')
    print_colored("=" * 70, 'cyan')
    print()


def print_progress(message: str):
    """打印進度訊息"""
    print_colored(f"⏳ {message}", 'blue')


def print_summary(result: PreDeploymentResult):
    """打印驗證摘要"""
    print()
    print_colored("=" * 50, 'cyan')
    print_colored("📊 驗證結果摘要", 'cyan')
    print_colored("=" * 50, 'cyan')
    
    # 狀態顏色映射
    status_colors = {
        "ready": 'green',
        "warning": 'yellow',
        "not_ready": 'red'
    }
    
    status_emojis = {
        "ready": "✅",
        "warning": "⚠️",
        "not_ready": "❌"
    }
    
    # 整體狀態
    color = status_colors.get(result.overall_status, 'white')
    emoji = status_emojis.get(result.overall_status, "❓")
    
    print_colored(f"{emoji} 整體狀態: {result.overall_status.upper()}", color)
    print(f"⏱️ 檢查耗時: {result.duration:.2f} 秒")
    print(f"📋 檢查項目: {len(result.checks)}")
    
    # 統計
    passed = len([c for c in result.checks if c.status == "passed"])
    warnings = len([c for c in result.checks if c.status == "warning"])
    failed = len([c for c in result.checks if c.status == "failed"])
    
    print()
    print_colored("📈 檢查統計:", 'blue')
    print_colored(f"  ✅ 通過: {passed}", 'green')
    print_colored(f"  ⚠️ 警告: {warnings}", 'yellow')
    print_colored(f"  ❌ 失敗: {failed}", 'red')
    
    # 關鍵問題
    if result.critical_issues:
        print()
        print_colored("🚨 關鍵問題:", 'red')
        for i, issue in enumerate(result.critical_issues, 1):
            print_colored(f"  {i}. {issue}", 'red')
    
    # 建議
    if result.recommendations:
        print()
        print_colored("💡 主要建議:", 'yellow')
        for i, rec in enumerate(result.recommendations[:3], 1):
            print_colored(f"  {i}. {rec}", 'yellow')
        
        if len(result.recommendations) > 3:
            print_colored(f"  ... 還有 {len(result.recommendations) - 3} 個建議", 'yellow')


def print_detailed_results(result: PreDeploymentResult, show_passed: bool = False):
    """打印詳細結果"""
    print()
    print_colored("🔍 詳細檢查結果:", 'blue')
    print_colored("-" * 50, 'blue')
    
    # 按狀態分組
    failed_checks = [c for c in result.checks if c.status == "failed"]
    warning_checks = [c for c in result.checks if c.status == "warning"]
    passed_checks = [c for c in result.checks if c.status == "passed"]
    
    # 顯示失敗的檢查
    if failed_checks:
        print_colored("\n❌ 失敗的檢查:", 'red')
        for check in failed_checks:
            print_colored(f"  • {check.check_name}: {check.message}", 'red')
            if check.suggestions:
                for suggestion in check.suggestions[:2]:
                    print_colored(f"    💡 {suggestion}", 'yellow')
    
    # 顯示警告的檢查
    if warning_checks:
        print_colored("\n⚠️ 警告的檢查:", 'yellow')
        for check in warning_checks:
            print_colored(f"  • {check.check_name}: {check.message}", 'yellow')
            if check.suggestions:
                for suggestion in check.suggestions[:1]:
                    print_colored(f"    💡 {suggestion}", 'blue')
    
    # 顯示通過的檢查（可選）
    if show_passed and passed_checks:
        print_colored("\n✅ 通過的檢查:", 'green')
        for check in passed_checks:
            print_colored(f"  • {check.check_name}: {check.message}", 'green')


def print_next_steps(result: PreDeploymentResult):
    """打印下一步建議"""
    print()
    print_colored("🔧 下一步建議:", 'blue')
    print_colored("-" * 30, 'blue')
    
    if result.overall_status == "not_ready":
        print_colored("❌ 系統尚未準備好部署", 'red')
        print_colored("1. 解決上述所有關鍵問題", 'red')
        print_colored("2. 重新執行驗證檢查", 'yellow')
        print_colored("3. 確保所有檢查通過後再部署", 'yellow')
        print()
        print_colored("🔄 重新檢查命令:", 'blue')
        print_colored("   python scripts/pre_deployment_check.py", 'cyan')
        
    elif result.overall_status == "warning":
        print_colored("⚠️ 系統可以部署，但有警告", 'yellow')
        print_colored("1. 建議處理警告項目以獲得最佳體驗", 'yellow')
        print_colored("2. 可以繼續部署，但需要密切監控", 'yellow')
        print_colored("3. 部署後執行驗證測試", 'blue')
        print()
        print_colored("🚀 部署命令:", 'blue')
        print_colored("   docker-compose up -d", 'cyan')
        print_colored("🧪 部署後測試:", 'blue')
        print_colored("   python scripts/post_deployment_test.py", 'cyan')
        
    else:
        print_colored("✅ 系統準備就緒，可以開始部署！", 'green')
        print_colored("1. 執行部署命令", 'green')
        print_colored("2. 等待所有服務啟動", 'blue')
        print_colored("3. 執行部署後驗證測試", 'blue')
        print()
        print_colored("🚀 部署命令:", 'blue')
        print_colored("   docker-compose up -d", 'cyan')
        print_colored("🧪 部署後測試:", 'blue')
        print_colored("   python scripts/post_deployment_test.py", 'cyan')


def save_json_report(result: PreDeploymentResult, output_path: str):
    """保存JSON格式報告"""
    # 轉換為可序列化的字典
    report_data = {
        'overall_status': result.overall_status,
        'timestamp': result.timestamp,
        'duration': result.duration,
        'checks': [
            {
                'check_name': check.check_name,
                'severity': check.severity.value,
                'status': check.status,
                'message': check.message,
                'details': check.details,
                'suggestions': check.suggestions,
                'auto_fixable': check.auto_fixable
            }
            for check in result.checks
        ],
        'system_requirements': [
            {
                'name': req.name,
                'min_value': req.min_value,
                'current_value': req.current_value,
                'unit': req.unit,
                'is_met': req.is_met,
                'message': req.message
            }
            for req in result.system_requirements
        ],
        'recommendations': result.recommendations,
        'critical_issues': result.critical_issues
    }
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation 部署前驗證檢查",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  python scripts/pre_deployment_check.py                    # 執行基本檢查
  python scripts/pre_deployment_check.py --verbose          # 顯示詳細結果
  python scripts/pre_deployment_check.py --output report.txt # 保存報告到文件
  python scripts/pre_deployment_check.py --json report.json  # 保存JSON格式報告
  python scripts/pre_deployment_check.py --fix              # 嘗試自動修復問題
        """
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='顯示詳細的檢查結果，包括通過的項目'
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
        '--fix',
        action='store_true',
        help='嘗試自動修復可修復的問題'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='靜默模式，只顯示最終結果'
    )
    
    args = parser.parse_args()
    
    try:
        if not args.quiet:
            print_banner()
        
        # 創建驗證器並執行檢查
        validator = PreDeploymentValidator()
        
        if not args.quiet:
            print_progress("開始執行部署前驗證檢查...")
        
        result = validator.run_full_validation()
        
        # 嘗試自動修復（如果請求）
        if args.fix:
            if not args.quiet:
                print_progress("嘗試自動修復問題...")
            
            fixable_checks = [c for c in result.checks if c.auto_fixable and c.status != "passed"]
            
            if fixable_checks:
                for check in fixable_checks:
                    if check.check_name == "env_file" and not Path('.env').exists():
                        if Path('.env.example').exists():
                            import shutil
                            shutil.copy('.env.example', '.env')
                            if not args.quiet:
                                print_colored("✅ 已複製 .env.example 到 .env", 'green')
                
                # 重新執行檢查
                if not args.quiet:
                    print_progress("重新執行檢查...")
                result = validator.run_full_validation()
            else:
                if not args.quiet:
                    print_colored("ℹ️ 沒有可自動修復的問題", 'blue')
        
        # 顯示結果
        if not args.quiet:
            print_summary(result)
            print_detailed_results(result, show_passed=args.verbose)
            print_next_steps(result)
        
        # 保存報告
        if args.output:
            report_content = validator.generate_report(result)
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            if not args.quiet:
                print()
                print_colored(f"📄 文字報告已保存到: {args.output}", 'green')
        
        if args.json:
            save_json_report(result, args.json)
            
            if not args.quiet:
                print_colored(f"📊 JSON報告已保存到: {args.json}", 'green')
        
        # 如果沒有指定輸出文件，自動保存報告
        if not args.output and not args.json and not args.quiet:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            auto_output = f"pre_deployment_report_{timestamp}.txt"
            report_content = validator.generate_report(result)
            
            with open(auto_output, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print()
            print_colored(f"📄 報告已自動保存到: {auto_output}", 'blue')
        
        # 靜默模式下的簡單輸出
        if args.quiet:
            status_codes = {
                "ready": 0,
                "warning": 1,
                "not_ready": 2
            }
            
            print(f"STATUS: {result.overall_status}")
            print(f"CHECKS: {len(result.checks)}")
            print(f"PASSED: {len([c for c in result.checks if c.status == 'passed'])}")
            print(f"WARNINGS: {len([c for c in result.checks if c.status == 'warning'])}")
            print(f"FAILED: {len([c for c in result.checks if c.status == 'failed'])}")
            
            return status_codes.get(result.overall_status, 3)
        
        # 返回適當的退出碼
        if result.overall_status == "not_ready":
            return 2
        elif result.overall_status == "warning":
            return 1
        else:
            return 0
            
    except KeyboardInterrupt:
        if not args.quiet:
            print_colored("\n⚠️ 檢查被用戶中斷", 'yellow')
        return 130
        
    except Exception as e:
        if not args.quiet:
            print_colored(f"\n❌ 檢查過程中發生錯誤: {e}", 'red')
            import traceback
            traceback.print_exc()
        else:
            print(f"ERROR: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())