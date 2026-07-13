#!/bin/bash
# Red Team Automation 系統 - 超級簡單一鍵安裝
# 版本: v1.0.1

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m'

function print_color() {
    echo -e "${1}${2}${NC}"
}

function show_header() {
    clear
    print_color $PURPLE "╔══════════════════════════════════════════════════════════════╗"
    print_color $PURPLE "║            Red Team Automation 系統 - 一鍵安裝               ║"
    print_color $PURPLE "║                        版本 v1.0.1                          ║"
    print_color $PURPLE "╚══════════════════════════════════════════════════════════════╝"
    echo ""
}

function check_docker() {
    print_color $CYAN "🔍 檢查 Docker 環境..."
    
    if ! command -v docker &> /dev/null; then
        print_color $RED "❌ Docker 未安裝"
        print_color $CYAN "📥 正在自動安裝 Docker..."
        
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Ubuntu/Debian
            if command -v apt &> /dev/null; then
                sudo apt update
                sudo apt install -y docker.io docker-compose
                sudo systemctl start docker
                sudo systemctl enable docker
                sudo usermod -aG docker $USER
            # CentOS/RHEL
            elif command -v yum &> /dev/null; then
                sudo yum install -y docker docker-compose
                sudo systemctl start docker
                sudo systemctl enable docker
                sudo usermod -aG docker $USER
            fi
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            if command -v brew &> /dev/null; then
                brew install --cask docker
                print_color $YELLOW "⚠️  請啟動 Docker Desktop 應用程式"
            else
                print_color $RED "❌ 請先安裝 Homebrew 或手動安裝 Docker Desktop"
                exit 1
            fi
        fi
        
        print_color $YELLOW "⚠️  請重新登入或執行: newgrp docker"
        print_color $YELLOW "然後重新執行此安裝程式"
        exit 0
    fi
    
    if ! docker info &> /dev/null; then
        print_color $RED "❌ Docker daemon 未運行"
        print_color $CYAN "🔧 正在啟動 Docker..."
        sudo systemctl start docker 2>/dev/null || true
        sleep 5
        
        if ! docker info &> /dev/null; then
            print_color $RED "❌ 無法啟動 Docker，請手動啟動"
            exit 1
        fi
    fi
    
    print_color $GREEN "✅ Docker 環境正常"
}

function install_system() {
    print_color $CYAN "🚀 開始安裝 Red Team Automation 系統..."
    
    # 建立環境設定檔
    if [ ! -f ".env" ]; then
        cp ".env.example" ".env"
        print_color $GREEN "✅ 建立環境設定檔"
    fi
    
    # 清理舊的容器和網路
    print_color $CYAN "🧹 清理舊的容器和網路..."
    docker-compose down &>/dev/null || true
    docker network prune -f &>/dev/null || true
    
    # 啟動系統
    print_color $CYAN "🔨 建構並啟動系統 (這可能需要 5-15 分鐘)..."
    if docker-compose up -d; then
        print_color $GREEN "✅ 系統啟動成功"
        
        print_color $CYAN "⏳ 等待服務完全啟動..."
        sleep 60
        
        # 檢查服務狀態
        print_color $CYAN "📊 服務狀態:"
        docker-compose ps
        
        # 測試連接
        print_color $CYAN "🧪 測試系統連接..."
        if curl -f -s http://localhost:8000/api/v1/health &>/dev/null; then
            print_color $GREEN "✅ API 服務正常"
        else
            print_color $YELLOW "⚠️  API 服務可能還在啟動中"
        fi
        
        show_success_info
    else
        print_color $RED "❌ 系統啟動失敗"
        print_color $CYAN "🔍 請檢查錯誤日誌: docker-compose logs"
        exit 1
    fi
}

function show_success_info() {
    echo ""
    print_color $PURPLE "╔══════════════════════════════════════════════════════════════╗"
    print_color $PURPLE "║                    🎉 安裝完成！                             ║"
    print_color $PURPLE "╚══════════════════════════════════════════════════════════════╝"
    echo ""
    
    print_color $CYAN "🌐 系統存取點:"
    print_color $WHITE "   • API 文件: http://localhost:8000/docs"
    print_color $WHITE "   • 系統監控: http://localhost:3000 (admin/admin123)"
    print_color $WHITE "   • 資料庫管理: http://localhost:8081 (admin/admin123)"
    echo ""
    
    print_color $CYAN "📋 常用指令:"
    print_color $WHITE "   • 查看狀態: docker-compose ps"
    print_color $WHITE "   • 查看日誌: docker-compose logs -f"
    print_color $WHITE "   • 停止系統: docker-compose down"
    print_color $WHITE "   • 重新啟動: docker-compose restart"
    echo ""
    
    print_color $CYAN "📚 更多說明請查看:"
    print_color $WHITE "   • 一鍵安裝指南.md"
    print_color $WHITE "   • 開始使用.md"
    print_color $WHITE "   • 使用指南.md"
    echo ""
    
    # 詢問是否開啟瀏覽器
    read -p "是否要開啟瀏覽器查看 API 文件？(Y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
        if command -v xdg-open &> /dev/null; then
            xdg-open http://localhost:8000/docs
        elif command -v open &> /dev/null; then
            open http://localhost:8000/docs
        else
            print_color $CYAN "請手動開啟: http://localhost:8000/docs"
        fi
    fi
}

# 主程式
show_header
check_docker
install_system

print_color $GREEN "🎉 Red Team Automation 系統安裝完成！"