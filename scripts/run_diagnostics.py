#!/usr/bin/env python3
"""
系統診斷執行腳本
System Diagnostics Execution Script
"""

import sys
import os
from pathlib import Path

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.diagnostics.system_diagnostics import SystemDiagnostics
from src.core.diagnostics.cli import print_colored, print_report_summary, print_detailed_results, print_recommendations

def main():
    """執行系統診斷"""
    try:
        print_colored("Red Team Automation 系統診斷工具", 'cyan')
        print_colored("="*50, 'cyan')
        
        # 創建診斷實例
        diagnostics = SystemDiagnostics()
        
        print_colored("正在執行系統診斷...", 'blue')
        
        # 執行診斷
        report = diagnostics.run_full_diagnostics()
        
        # 顯示結果
        print_report_summary(report)
        print_detailed_results(report)
        print_recommendations(report)
        
        # 保存報告
        output_path = diagnostics.save_report(report)
        print_colored(f"\n完整診斷報告已保存到: {output_path}", 'green')
        
        # 返回適當的退出碼
        if report.error_count > 0:
            print_colored(f"\n發現 {report.error_count} 個錯誤，需要立即修復", 'red')
            return 1
        elif report.warning_count > 0:
            print_colored(f"\n發現 {report.warning_count} 個警告，建議進行優化", 'yellow')
            return 2
        else:
            print_colored("\n系統診斷完成，所有檢查都通過", 'green')
            return 0
            
    except Exception as e:
        print_colored(f"診斷過程中發生錯誤: {e}", 'red')
        import traceback
        traceback.print_exc()
        return 1

if __name__ == '__main__':
    sys.exit(main())