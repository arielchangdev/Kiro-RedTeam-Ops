#!/bin/bash
# Red Team Automation - 快速測試腳本
# 這個腳本會打包並測試整個系統

set -e

ACTION=${1:-all}
CLEAN=${2:-false}

echo "🚀 Red Team Automation 系統測試"
echo "================================="

# 設定環境變數
if [ ! -f ".env" ]; then
    echo "📝 建立環境設定檔..."
    cp .env.example .env
fi

# 清理舊的容器和映像檔
if [ "$CLEAN" = "true" ] || [ "$2" = "--clean" ]; then
    echo "🧹 清理舊的 Docker 資源..."
    docker-compose down -v --remove-orphans 2>/dev/null || true
    docker system prune -f 2>/dev/null || true
fi

case "$ACTION" in
    "build")
        echo "🔨 建構 Docker 映像檔..."
        docker-compose build --no-cache
        echo "✅ 建構完成！"
        ;;
    
    "test")
        echo "🧪 執行測試套件..."
        
        # 啟動測試環境
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing up -d mongodb-test redis-test
        
        # 等待服務啟動
        echo "⏳ 等待測試服務啟動..."
        sleep 10
        
        # 執行單元測試
        echo "🔬 執行單元測試..."
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm unit-tests
        
        # 執行整合測試
        echo "🔗 執行整合測試..."
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm integration-tests
        
        # 清理測試環境
        docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing down -v
        
        echo "✅ 測試完成！"
        ;;
    
    "start")
        echo "🚀 啟動完整系統..."
        docker-compose up -d
        
        echo "⏳ 等待服務啟動..."
        sleep 30
        
        # 檢查服務狀態
        echo "🔍 檢查服務狀態..."
        docker-compose ps
        
        echo ""
        echo "🌐 系統已啟動！可以透過以下網址存取："
        echo "   • API 文件: http://localhost:8000/docs"
        echo "   • Grafana 監控: http://localhost:3000 (admin/admin123)"
        echo "   • MongoDB 管理: http://localhost:8081 (admin/admin123)"
        echo "   • Prometheus: http://localhost:9090"
        ;;
    
    "stop")
        echo "🛑 停止系統..."
        docker-compose down
        echo "✅ 系統已停止！"
        ;;
    
    "logs")
        echo "📋 顯示系統日誌..."
        docker-compose logs -f --tail=100
        ;;
    
    "health")
        echo "🏥 檢查系統健康狀態..."
        
        services=(
            "API:http://localhost:8000/api/v1/health"
            "Grafana:http://localhost:3000/api/health"
            "Prometheus:http://localhost:9090/-/healthy"
        )
        
        for service in "${services[@]}"; do
            name=$(echo $service | cut -d: -f1)
            url=$(echo $service | cut -d: -f2-)
            
            if curl -f -s "$url" > /dev/null 2>&1; then
                echo "✅ $name: 健康"
            else
                echo "❌ $name: 無法連接"
            fi
        done
        ;;
    
    "all")
        echo "🔄 執行完整測試流程..."
        
        # 建構
        $0 build
        
        # 測試
        $0 test
        
        # 啟動系統
        $0 start
        
        # 健康檢查
        sleep 10
        $0 health
        
        echo ""
        echo "🎉 完整測試流程完成！"
        echo "系統已準備就緒，可以開始使用。"
        ;;
    
    *)
        echo "❓ 使用方式:"
        echo "  ./scripts/quick-test.sh [action] [--clean]"
        echo ""
        echo "可用的動作:"
        echo "  build   - 建構 Docker 映像檔"
        echo "  test    - 執行測試套件"
        echo "  start   - 啟動完整系統"
        echo "  stop    - 停止系統"
        echo "  logs    - 顯示系統日誌"
        echo "  health  - 檢查系統健康狀態"
        echo "  all     - 執行完整測試流程 (預設)"
        echo ""
        echo "選項:"
        echo "  --clean - 清理舊的 Docker 資源"
        exit 1
        ;;
esac