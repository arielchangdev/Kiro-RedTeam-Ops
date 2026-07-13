# Red Team Automation 系統測試指南

這個文件說明如何打包和測試整個 Red Team Automation 系統。

## 快速開始

### Windows 用戶

```powershell
# 執行完整測試流程
.\scripts\quick-test.ps1

# 或者指定特定動作
.\scripts\quick-test.ps1 -Action build
.\scripts\quick-test.ps1 -Action test
.\scripts\quick-test.ps1 -Action start
```

### Linux/Mac 用戶

```bash
# 執行完整測試流程
./scripts/quick-test.sh

# 或者指定特定動作
./scripts/quick-test.sh build
./scripts/quick-test.sh test
./scripts/quick-test.sh start
```

## 手動測試步驟

如果你想要手動執行每個步驟：

### 1. 準備環境

```bash
# 複製環境設定檔
cp .env.example .env

# 編輯 .env 檔案設定你的環境變數（可選）
```

### 2. 建構系統

```bash
# 建構所有服務的 Docker 映像檔
docker-compose build
```

### 3. 執行測試

```bash
# 執行單元測試
docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm unit-tests

# 執行整合測試
docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm integration-tests

# 執行端到端測試
docker-compose -f docker-compose.yml -f docker-compose.test.yml --profile testing run --rm e2e-tests
```

### 4. 啟動完整系統

```bash
# 啟動所有服務
docker-compose up -d

# 檢查服務狀態
docker-compose ps

# 查看日誌
docker-compose logs -f
```

## 系統存取點

系統啟動後，你可以透過以下網址存取各個服務：

| 服務 | 網址 | 帳號/密碼 |
|------|------|-----------|
| **API 文件** | http://localhost:8000/docs | - |
| **API 健康檢查** | http://localhost:8000/api/v1/health | - |
| **Grafana 監控** | http://localhost:3000 | admin/admin123 |
| **MongoDB 管理** | http://localhost:8081 | admin/admin123 |
| **Prometheus** | http://localhost:9090 | - |
| **Alertmanager** | http://localhost:9093 | - |

## 測試功能

### API 測試

```bash
# 測試 API 健康狀態
curl http://localhost:8000/api/v1/health

# 查看 API 文件
open http://localhost:8000/docs
```

### 功能測試

1. **偵察模組測試**
   - 被動偵察
   - 主動偵察
   - OSINT 收集

2. **漏洞掃描測試**
   - 網路掃描
   - 服務掃描
   - 漏洞評估

3. **攻擊執行測試**
   - 攻擊選擇
   - 權限提升
   - 攻擊執行

4. **報告生成測試**
   - PDF 報告
   - 技術報告
   - 執行摘要

## 效能測試

```bash
# 執行效能測試
python tests/performance/run_performance_tests.py

# 負載測試
python tests/performance/test_load_testing.py
```

## 安全測試

```bash
# 執行安全測試套件
pytest tests/security/ -v

# 合規性驗證
pytest tests/security/test_compliance_verification.py -v
```

## 故障排除

### 常見問題

1. **Docker 建構失敗**
   ```bash
   # 清理 Docker 快取
   docker system prune -a
   
   # 重新建構
   docker-compose build --no-cache
   ```

2. **服務無法啟動**
   ```bash
   # 檢查日誌
   docker-compose logs [service-name]
   
   # 檢查連接埠是否被佔用
   netstat -tulpn | grep :8000
   ```

3. **測試失敗**
   ```bash
   # 檢查測試環境
   docker-compose -f docker-compose.test.yml ps
   
   # 重新執行特定測試
   pytest tests/specific_test.py -v
   ```

### 清理環境

```bash
# 停止所有服務
docker-compose down

# 清理所有資料（注意：會刪除所有資料）
docker-compose down -v

# 清理 Docker 系統
docker system prune -a
```

## 監控和日誌

### 查看即時日誌

```bash
# 所有服務日誌
docker-compose logs -f

# 特定服務日誌
docker-compose logs -f redteam-api
```

### 監控儀表板

- **Grafana**: http://localhost:3000
  - 系統監控儀表板
  - 應用程式效能監控
  - 紅隊活動概覽

- **Prometheus**: http://localhost:9090
  - 指標查詢
  - 告警規則
  - 目標狀態

## 開發模式

如果你想要在開發模式下執行：

```bash
# 啟動開發環境（包含 MongoDB Express）
docker-compose --profile development up -d

# 或者使用開發配置
docker-compose -f docker-compose.dev.yml up -d
```

## 生產部署

對於生產環境部署：

```bash
# 使用生產配置
docker-compose -f docker-compose.prod.yml up -d

# 或者使用生產 Dockerfile
docker build -f Dockerfile.prod -t redteam-automation:prod .
```

## 備份和恢復

```bash
# 執行備份測試
python scripts/test_backup_recovery_flow.py

# 手動備份
docker-compose exec mongodb mongodump --out /backup

# 恢復備份
docker-compose exec mongodb mongorestore /backup
```

這個測試指南應該能幫助你完整地測試和驗證 Red Team Automation 系統的所有功能。