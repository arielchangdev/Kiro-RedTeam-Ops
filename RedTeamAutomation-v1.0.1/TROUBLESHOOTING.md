# 🔧 Red Team Automation - 故障排除指南

## 🚨 常見問題與解決方案

### 1. Prometheus 容器錯誤

**症狀**: Prometheus 容器顯示 "Error" 狀態

**解決方案**:
```cmd
# 使用簡化配置重新啟動
docker-compose down
docker-compose up -d mongodb redis redteam-api
# 等待 API 啟動後再啟動 Prometheus
docker-compose up -d prometheus
```

### 2. API 文件無法存取 (Internal Server Error)

**症狀**: 訪問 http://localhost:8000/docs 顯示錯誤

**解決方案**:
```cmd
# 檢查 API 日誌
docker-compose logs redteam-api

# 重新建構 API 容器
docker-compose build --no-cache redteam-api
docker-compose up -d redteam-api
```

### 3. 資料庫連接問題

**症狀**: API 無法連接到 MongoDB 或 Redis

**解決方案**:
```cmd
# 檢查資料庫狀態
docker-compose ps mongodb redis

# 重新啟動資料庫
docker-compose restart mongodb redis

# 等待資料庫完全啟動
timeout /t 30 /nobreak
```

### 4. 批次檔案亂碼問題

**症狀**: .bat 檔案顯示亂碼

**解決方案**:
- 使用 `DIAGNOSE.bat` 進行診斷
- 使用 `QUICK-FIX.bat` 進行快速修復
- 使用 `TEST-MINIMAL-FIXED.bat` 進行最小化測試

## 🛠️ 診斷工具

### 快速診斷
```cmd
DIAGNOSE.bat
```

### 快速修復
```cmd
QUICK-FIX.bat
```

### 最小化測試
```cmd
TEST-MINIMAL-FIXED.bat
```

## 📋 檢查清單

### 系統需求檢查
- [ ] Docker Desktop 已安裝並運行
- [ ] 至少 8GB RAM 可用
- [ ] 至少 20GB 磁碟空間
- [ ] 連接埠 8000, 3000, 8081, 9090 未被佔用

### 服務狀態檢查
```cmd
# 檢查所有容器狀態
docker-compose ps

# 檢查特定服務日誌
docker-compose logs redteam-api
docker-compose logs mongodb
docker-compose logs redis
docker-compose logs prometheus
```

### 網路連接檢查
```cmd
# 測試 API 健康狀態
curl http://localhost:8000/health

# 測試資料庫管理介面
curl http://localhost:8081

# 測試監控面板
curl http://localhost:3000
```

## 🔄 重置步驟

### 完全重置
```cmd
# 停止所有服務
docker-compose down

# 清理所有 Docker 資源
docker system prune -a

# 重新啟動
docker-compose up -d
```

### 保留資料重置
```cmd
# 停止所有服務
docker-compose down

# 只清理容器和網路
docker container prune -f
docker network prune -f

# 重新啟動
docker-compose up -d
```

## 📞 技術支援

如果問題仍然存在：

1. **收集日誌**:
   ```cmd
   docker-compose logs > system-logs.txt
   ```

2. **檢查系統資源**:
   ```cmd
   docker system df
   docker stats --no-stream
   ```

3. **查看詳細錯誤**:
   ```cmd
   docker-compose up --no-deps redteam-api
   ```

## 🎯 成功指標

系統正常運行時應該看到：

- ✅ 所有容器狀態為 "Started" 或 "Healthy"
- ✅ API 健康檢查返回 `{"status": "healthy"}`
- ✅ 可以訪問 http://localhost:8000/docs
- ✅ 可以訪問 http://localhost:8081 (資料庫管理)
- ✅ 可以訪問 http://localhost:3000 (監控面板)

---

**版本**: 1.0.1-BUGFIXED  
**更新日期**: 2024-10-24