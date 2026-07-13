#!/bin/bash

# 紅隊自動化平台 - 監控系統啟動腳本
# Red Team Automation Platform - Monitoring System Startup Script

set -e

echo "=== 紅隊自動化平台監控系統啟動 ==="
echo "Starting Red Team Automation Platform Monitoring System"
echo "Date: $(date)"
echo

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日誌函數
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 檢查Docker是否運行
check_docker() {
    log_info "檢查Docker服務狀態..."
    if ! docker info >/dev/null 2>&1; then
        log_error "Docker未運行或無法存取"
        exit 1
    fi
    log_success "Docker服務正常"
}

# 檢查Docker Compose是否可用
check_docker_compose() {
    log_info "檢查Docker Compose..."
    if ! command -v docker-compose >/dev/null 2>&1; then
        log_error "Docker Compose未安裝"
        exit 1
    fi
    log_success "Docker Compose可用"
}

# 檢查配置檔案
check_config_files() {
    log_info "檢查配置檔案..."
    
    local config_files=(
        "docker/prometheus/prometheus.yml"
        "docker/grafana/provisioning/datasources/prometheus.yml"
        "docker/alertmanager/alertmanager.yml"
        "docker-compose.yml"
    )
    
    for file in "${config_files[@]}"; do
        if [[ ! -f "$file" ]]; then
            log_error "配置檔案不存在: $file"
            exit 1
        fi
    done
    
    log_success "所有配置檔案存在"
}

# 建立必要的目錄
create_directories() {
    log_info "建立必要的目錄..."
    
    local directories=(
        "logs"
        "storage"
        "data"
        "docker/prometheus/rules"
        "docker/grafana/dashboards"
        "docker/alertmanager"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
        log_info "建立目錄: $dir"
    done
    
    log_success "目錄建立完成"
}

# 設定檔案權限
set_permissions() {
    log_info "設定檔案權限..."
    
    # Grafana需要寫入權限
    if [[ -d "docker/grafana" ]]; then
        chmod -R 755 docker/grafana
    fi
    
    # 日誌目錄權限
    if [[ -d "logs" ]]; then
        chmod -R 755 logs
    fi
    
    log_success "檔案權限設定完成"
}

# 檢查環境變數
check_environment() {
    log_info "檢查環境變數..."
    
    # 檢查.env檔案
    if [[ ! -f ".env" ]]; then
        log_warning ".env檔案不存在，使用預設值"
        if [[ -f ".env.example" ]]; then
            cp .env.example .env
            log_info "已複製.env.example到.env"
        fi
    fi
    
    # 載入環境變數
    if [[ -f ".env" ]]; then
        source .env
        log_success "環境變數載入完成"
    fi
}

# 啟動基礎服務
start_base_services() {
    log_info "啟動基礎服務..."
    
    # 啟動資料庫和快取
    docker-compose up -d mongodb redis
    
    # 等待服務啟動
    log_info "等待基礎服務啟動..."
    sleep 10
    
    # 檢查服務狀態
    if docker-compose ps mongodb | grep -q "Up"; then
        log_success "MongoDB啟動成功"
    else
        log_error "MongoDB啟動失敗"
        exit 1
    fi
    
    if docker-compose ps redis | grep -q "Up"; then
        log_success "Redis啟動成功"
    else
        log_error "Redis啟動失敗"
        exit 1
    fi
}

# 啟動監控服務
start_monitoring_services() {
    log_info "啟動監控服務..."
    
    # 啟動Prometheus
    docker-compose up -d prometheus
    sleep 5
    
    # 啟動Node Exporter和cAdvisor
    docker-compose up -d node-exporter cadvisor
    sleep 5
    
    # 啟動資料庫監控器
    docker-compose up -d mongodb-exporter redis-exporter
    sleep 5
    
    # 啟動Alertmanager
    docker-compose up -d alertmanager
    sleep 5
    
    # 啟動Grafana
    docker-compose up -d grafana
    sleep 10
    
    log_success "監控服務啟動完成"
}

# 啟動應用程式
start_application() {
    log_info "啟動應用程式..."
    
    # 啟動API服務
    docker-compose up -d redteam-api
    sleep 10
    
    # 啟動日誌聚合
    docker-compose up -d fluentd
    
    log_success "應用程式啟動完成"
}

# 驗證服務狀態
verify_services() {
    log_info "驗證服務狀態..."
    
    local services=(
        "prometheus:9090:-/healthy"
        "grafana:3000:/api/health"
        "alertmanager:9093:-/healthy"
        "redteam-api:8000:/api/v1/health"
    )
    
    for service_info in "${services[@]}"; do
        IFS=':' read -r service port path <<< "$service_info"
        
        log_info "檢查 $service..."
        
        # 等待服務啟動
        local max_attempts=30
        local attempt=1
        
        while [[ $attempt -le $max_attempts ]]; do
            if curl -s -f "http://localhost:$port$path" >/dev/null 2>&1; then
                log_success "$service 服務正常"
                break
            fi
            
            if [[ $attempt -eq $max_attempts ]]; then
                log_error "$service 服務檢查失敗"
                return 1
            fi
            
            log_info "等待 $service 啟動... (嘗試 $attempt/$max_attempts)"
            sleep 5
            ((attempt++))
        done
    done
    
    log_success "所有服務驗證完成"
}

# 顯示存取資訊
show_access_info() {
    echo
    echo "=== 服務存取資訊 ==="
    echo
    echo "🔍 Prometheus (指標收集):"
    echo "   URL: http://localhost:9090"
    echo
    echo "📊 Grafana (視覺化儀表板):"
    echo "   URL: http://localhost:3000"
    echo "   預設帳號: admin"
    echo "   預設密碼: ${GRAFANA_ADMIN_PASSWORD:-admin123}"
    echo
    echo "🚨 Alertmanager (告警管理):"
    echo "   URL: http://localhost:9093"
    echo
    echo "🔧 紅隊自動化API:"
    echo "   URL: http://localhost:8000"
    echo "   文件: http://localhost:8000/docs"
    echo "   健康檢查: http://localhost:8000/api/v1/health"
    echo "   監控端點: http://localhost:8000/api/v1/monitoring/health"
    echo
    echo "📈 系統指標:"
    echo "   Node Exporter: http://localhost:9100"
    echo "   cAdvisor: http://localhost:8080"
    echo "   MongoDB Exporter: http://localhost:9216"
    echo "   Redis Exporter: http://localhost:9121"
    echo
}

# 顯示後續步驟
show_next_steps() {
    echo "=== 後續步驟 ==="
    echo
    echo "1. 存取Grafana儀表板查看監控資料"
    echo "2. 檢查Prometheus目標狀態: http://localhost:9090/targets"
    echo "3. 設定告警通知 (編輯 docker/alertmanager/alertmanager.yml)"
    echo "4. 自定義監控儀表板"
    echo "5. 檢視運維手冊: docs/operations/monitoring-guide.md"
    echo
    echo "如需停止監控系統，執行: docker-compose down"
    echo "如需查看日誌，執行: docker-compose logs -f [service_name]"
    echo
}

# 主函數
main() {
    echo "開始啟動監控系統..."
    echo
    
    # 執行檢查和啟動步驟
    check_docker
    check_docker_compose
    check_config_files
    create_directories
    set_permissions
    check_environment
    
    echo
    log_info "開始啟動服務..."
    echo
    
    start_base_services
    start_monitoring_services
    start_application
    
    echo
    log_info "驗證服務狀態..."
    echo
    
    if verify_services; then
        echo
        log_success "🎉 監控系統啟動成功！"
        show_access_info
        show_next_steps
    else
        echo
        log_error "❌ 部分服務啟動失敗，請檢查日誌"
        echo
        echo "檢查服務狀態: docker-compose ps"
        echo "查看日誌: docker-compose logs [service_name]"
        exit 1
    fi
}

# 處理中斷信號
trap 'echo; log_warning "啟動過程被中斷"; exit 1' INT TERM

# 執行主函數
main "$@"