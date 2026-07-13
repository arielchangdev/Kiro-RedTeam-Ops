#!/bin/bash
# 部署前驗證檢查 - Shell腳本
# Pre-deployment Validation Check - Shell Script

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
    print_colored "$CYAN" "Red Team Automation 部署前驗證檢查"
    print_colored "$CYAN" "Pre-deployment Validation Check"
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
    local script_path="scripts/pre_deployment_check.py"
    
    if [ ! -f "$script_path" ]; then
        print_colored "$RED" "錯誤: 找不到驗證腳本"
        print_colored "$RED" "Error: Validation script not found"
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
    
    # 執行驗證檢查
    print_colored "$BLUE" "正在執行部署前驗證檢查..."
    print_colored "$BLUE" "Running pre-deployment validation check..."
    echo
    
    # 執行Python腳本，傳遞所有參數
    $PYTHON_CMD scripts/pre_deployment_check.py "$@"
    
    local exit_code=$?
    
    echo
    print_colored "$CYAN" "========================================"
    
    case $exit_code in
        0)
            print_colored "$GREEN" "✅ 驗證完成 - 系統準備就緒"
            print_colored "$GREEN" "✅ Validation completed - System ready"
            ;;
        1)
            print_colored "$YELLOW" "⚠️ 驗證完成 - 有警告"
            print_colored "$YELLOW" "⚠️ Validation completed - Warnings found"
            ;;
        2)
            print_colored "$RED" "❌ 驗證失敗 - 系統未準備好"
            print_colored "$RED" "❌ Validation failed - System not ready"
            ;;
        130)
            print_colored "$YELLOW" "⚠️ 驗證被用戶中斷"
            print_colored "$YELLOW" "⚠️ Validation interrupted by user"
            ;;
        *)
            print_colored "$RED" "❓ 驗證過程中發生錯誤"
            print_colored "$RED" "❓ Error occurred during validation"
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
    echo "  -v, --verbose  顯示詳細結果 Show detailed results"
    echo "  -q, --quiet    靜默模式 Quiet mode"
    echo "  -o, --output   保存報告到文件 Save report to file"
    echo "  -j, --json     保存JSON報告 Save JSON report"
    echo "  --fix          嘗試自動修復 Try auto-fix"
    echo
    echo "範例 Examples:"
    echo "  $0                    # 執行基本檢查 Run basic check"
    echo "  $0 --verbose          # 顯示詳細結果 Show detailed results"
    echo "  $0 --output report.txt # 保存報告 Save report"
    echo "  $0 --fix              # 自動修復 Auto-fix issues"
}

# 處理幫助參數
if [[ "$1" == "-h" || "$1" == "--help" ]]; then
    show_help
    exit 0
fi

# 執行主函數
main "$@"