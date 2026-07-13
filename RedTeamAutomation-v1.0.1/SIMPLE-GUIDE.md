# 🚀 Red Team Automation - 簡化版使用指南

## 🎯 快速啟動

### 一鍵修復（推薦）
```cmd
雙擊 FINAL-FIX.bat
```

### 手動啟動
```cmd
# 啟動核心服務
docker-compose -f docker-compose-simple.yml up -d

# 啟動監控（可選）
docker-compose -f docker-compose-simple.yml --profile monitoring up -d
```

## 🌐 服務存取點

### 核心服務
- **API 健康檢查**: http://localhost:8000/health
- **API 文件**: http://localhost:8000/docs
- **資料庫管理**: http://localhost:8081 (admin/admin123)

### 監控服務（可選）
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin123)

## 🔧 管理指令

### 啟動服務
```cmd
docker-compose -f docker-compose-simple.yml up -d
```

### 停止服務
```cmd
docker-compose -f docker-compose-simple.yml down
```

### 查看日誌
```cmd
docker-compose -f docker-compose-simple.yml logs -f
```

### 查看狀態
```cmd
docker-compose -f docker-compose-simple.yml ps
```

## 🧪 測試指令

### 測試 API 健康狀態
```cmd
curl http://localhost:8000/health
```

### 測試詳細健康狀態
```cmd
curl http://localhost:8000/api/v1/health
```

### 測試 API 文件
```cmd
# 在瀏覽器中開啟
start http://localhost:8000/docs
```

## 🛠️ 故障排除

### 如果 API 無法啟動
```cmd
# 查看 API 日誌
docker-compose -f docker-compose-simple.yml logs redteam-api

# 重新建構 API
docker build -f Dockerfile.simple -t redteam-api-simple .
docker-compose -f docker-compose-simple.yml up -d redteam-api
```

### 如果資料庫無法連接
```cmd
# 重新啟動資料庫
docker-compose -f docker-compose-simple.yml restart mongodb redis
```

### 完全重置
```cmd
# 停止所有服務
docker-compose -f docker-compose-simple.yml down

# 清理 Docker
docker system prune -f

# 重新啟動
FINAL-FIX.bat
```

## ✅ 成功指標

系統正常運行時應該看到：

1. **容器狀態**: 所有容器顯示 "Up" 或 "healthy"
2. **API 健康檢查**: 返回 `{"status": "healthy"}`
3. **API 文件**: 可以正常訪問 Swagger UI
4. **資料庫管理**: 可以登入 MongoDB Express

## 📋 系統需求

- Docker Desktop (已安裝並運行)
- 至少 4GB RAM
- 至少 10GB 磁碟空間
- 連接埠 8000, 8081, 27017, 6379 未被佔用

---

**版本**: 1.0.1-SIMPLE  
**特點**: 簡化版本，移除了複雜的監控組件，專注於核心功能