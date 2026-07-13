"""
系統診斷命令行工具
System Diagnostics CLI Tool
"""

import argparse
import json
import sys
from pathlib import Path
from .system_diagnostics import SystemDiagnostics

def print_colored(text: str, color: str = 'white'):
    """打印彩色文字"""
    colors = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'magenta': '\033[95m',
        'cyan': '\033[96m',
        'white': '\033[97m',
        'reset': '\033[0m'
    }
    
    color_code = colors.get(color, colors['white'])
    reset_code = colors['reset']
    print(f"{color_code}{text}{reset_code}")

def print_report_summary(report):
    """打印報告摘要"""
    print("\n" + "="*60)
    print_colored("系統診斷報告摘要", 'cyan')
    print("="*60)
    
    # 整體狀態
    status_color = {
        'healthy': 'green',
        'warning': 'yellow',
        'error': 'red'
    }.get(report.overall_status, 'white')
    
    print_colored(f"整體狀態: {report.overall_status.upper()}", status_color)
    print(f"檢查總數: {report.total_checks}")
    print_colored(f"正常: {report.healthy_count}", 'green')
    print_colored(f"警告: {report.warning_count}", 'yellow')
    print_colored(f"錯誤: {report.error_count}", 'red')
    print(f"檢查時間: {report.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")

def print_detailed_results(report):
    """打印詳細結果"""
    print("\n" + "="*60)
    print_colored("詳細檢查結果", 'cyan')
    print("="*60)
    
    # 按組件分組顯示結果
    components = {}
    for result in report.results:
        if result.component not in components:
            components[result.component] = []
        components[result.component].append(result)
    
    for component, results in components.items():
        print(f"\n[{component.upper()}]")
        print("-" * 40)
        
        for result in results:
            status_symbol = {
                'healthy': '✓',
                'warning': '⚠',
                'error': '✗',
                'unknown': '?'
            }.get(result.status, '?')
            
            status_color = {
                'healthy': 'green',
                'warning': 'yellow',
                'error': 'red',
                'unknown': 'white'
            }.get(result.status, 'white')
            
            print_colored(f"  {status_symbol} {result.message}", status_color)
            
            # 顯示詳細信息（如果有錯誤）
            if result.status == 'error' and result.details:
                for key, value in result.details.items():
                    if key != 'error':
                        continue
                    print(f"    錯誤詳情: {value}")

def print_recommendations(report):
    """打印建議"""
    if not report.recommendations:
        return
    
    print("\n" + "="*60)
    print_colored("修復建議", 'cyan')
    print("="*60)
    
    for i, recommendation in enumerate(report.recommendations, 1):
        print_colored(f"{i}. {recommendation}", 'yellow')

def main():
    """主函數"""
    parser = argparse.ArgumentParser(description='Red Team Automation 系統診斷工具')
    parser.add_argument('--output', '-o', help='輸出報告文件路徑')
    parser.add_argument('--json', action='store_true', help='以JSON格式輸出')
    parser.add_argument('--quiet', '-q', action='store_true', help='靜默模式，只輸出錯誤')
    parser.add_argument('--verbose', '-v', action='store_true', help='詳細模式')
    
    args = parser.parse_args()
    
    try:
        # 執行診斷
        diagnostics = SystemDiagnostics()
        
        if not args.quiet:
            print_colored("開始執行系統診斷...", 'blue')
        
        report = diagnostics.run_full_diagnostics()
        
        # 輸出結果
        if args.json:
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        elif not args.quiet:
            print_report_summary(report)
            
            if args.verbose or report.error_count > 0 or report.warning_count > 0:
                print_detailed_results(report)
            
            print_recommendations(report)
        
        # 保存報告
        if args.output:
            output_path = diagnostics.save_report(report, args.output)
            if not args.quiet:
                print_colored(f"\n報告已保存到: {output_path}", 'green')
        
        # 設置退出碼
        if report.error_count > 0:
            sys.exit(1)
        elif report.warning_count > 0:
            sys.exit(2)
        else:
            sys.exit(0)
            
    except KeyboardInterrupt:
        print_colored("\n診斷被用戶中斷", 'yellow')
        sys.exit(130)
    except Exception as e:
        print_colored(f"診斷過程中發生錯誤: {e}", 'red')
        sys.exit(1)

if __name__ == '__main__':
    main()