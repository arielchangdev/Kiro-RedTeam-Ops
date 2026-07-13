#!/bin/bash
# 部署後驗證測試 - Shell腳本
# Post-deployment Validation Test - Shell Script

set -e

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 打印彩色文字
print_colored() {
    local color=$1
    local message=$2
    echo -e "${color}${message}${NC}"
}

# 打印橫幅
print_banner() {
    echo
    print_colored "$CYAN" "========================================"
    print_colored "$CYAN" "Red Team Automation 部署後驗證測試"
    print_colored "$CYAN" "Post-deployment Validation Test"
    print_colored "$CYAN" "========================================"
    echo
}

# 檢查Python
check_python() {
    if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
        print_colored "$RED" "錯誤: Python未安裝或不在PATH中"
        print_colored "$RED" "Error: Python is not installed or not in PATH"
        print_colored "$YELLOW" "請安裝Python 3.7或更高版本"
        print_colored "$YELLOW" "Please install Python 3.7 or higher"
        exit 1
    fi
    
    # 優先使用python3
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    else
        PYTHON_CMD="python"
    fi
}

# 檢查腳本文件
check_script() {
    local script_path="scripts/post_deployment_test.py"
    
    if [ ! -f "$script_path" ]; then
        print_colored "$RED" "錯誤: 找不到測試腳本"
        print_colored "$RED" "Error: Test script not found"
        print_colored "$YELLOW" "請確保在正確的項目目錄中執行此腳本"
        print_colored "$YELLOW" "Please ensure you are running this script in the correct project directory"
        exit 1
    fi
}

# 主函數
main() {
    print_banner
    
    # 切換到腳本所在目錄的上級目錄（項目根目錄）
    cd "$(dirname "$0")/.."
    
    # 檢查依賴
    check_python
    check_script
    
    # 執行部署後測試
    print_colored "$BLUE" "正在執行部署後驗證測試..."
    print_colored "$BLUE" "Running post-deployment validation test..."
    echo
    
    # 執行Python腳本，傳遞所有參數
    $PYTHON_CMD scripts/post_deployment_test.py "$@"
    
    local exit_code=$?
    
    echo
    print_colored "$CYAN" "========================================"
    
    case $exit_code in
        0)
            print_colored "$GREEN" "✅ 測試完成 - 所有測試通過"
            print_colored "$GREEN" "✅ Test completed - All tests passed"
            ;;
        1)
            print_colored "$YELLOW" "⚠️ 測試完成 - 有警告"
            print_colored "$YELLOW" "⚠️ Test completed - Warnings found"
            ;;
        2)
            print_colored "$RED" "❌ 測試失敗 - 發現問題"
            print_colored "$RED" "❌ Test failed - Issues found"
            ;;
        130)
            print_colored "$YELLOW" "⚠️ 測試被用戶中斷"
            print_colored "$YELLOW" "⚠️ Test interrupted by user"
            ;;
        *)
            print_colored "$RED" "❓ 測試過程中發生錯誤"
            print_colored "$RED" "❓ Error occurred during testing"
            ;;
    esac
    
    print_colored "$CYAN" "========================================"
    echo
    
    exit $exit_code
}

# 顯示幫助
show_help() {
    echo "用法: $0 [選項]"
    echo "Usage: $0 [options]"
    echo
    echo "選項 Options:"
    echo "  -h, --help     顯示此幫助訊息 Show this help message"
    echo "  -o, --output   保存報告到文件 Save report to file"
    echo "  -j, --json     保存JSON報告 Save JSON report"
    echo "  -q, --quiet    靜默模式 Quiet mode"
    echo "  --quick        快速測試模式 Quick test mode"
    echo
    echo "範例 Examples:"
    echo "  $0                    # 執行完整測試 Run full test"
    echo "  $0 --output report.txt # 保存報告 Save report"
    echo "  $0 --quick            # 快速測試 Quick test"
}

# 處理幫助參數
if [[ "$1" == "-h" || "$1" == "--help" ]]; then
    show_help
    exit 0
fi

# 執行主函數
main "$@"