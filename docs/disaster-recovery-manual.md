# 災難恢復操作手冊

## 概述

本手冊提供Red Team Automation系統災難恢復的完整操作指南，包括故障檢測、快速恢復腳本使用、完整災難恢復程序，以及系統重建步驟。

## 目錄

1. [災難恢復概述](#災難恢復概述)
2. [故障類型識別](#故障類型識別)
3. [快速恢復程序](#快速恢復程序)
4. [完整災難恢復](#完整災難恢復)
5. [系統重建程序](#系統重建程序)
6. [恢復驗證](#恢復驗證)
7. [預防措施](#預防措施)
8. [故障排除](#故障排除)

## 災難恢復概述

### 恢復目標

- **恢復時間目標 (RTO)**: 30分鐘內恢復核心服務
- **恢復點目標 (RPO)**: 最多丟失1小時的資料
- **可用性目標**: 99.9%系統可用性

### 恢復層級

1. **自動恢復**: 系統自動檢測並修復常見問題
2. **快速恢復**: 使用預定義腳本快速修復已知問題
3. **完整恢復**: 從備份完全恢復系統
4. **手動重建**: 在極端情況下手動重建系統

## 故障類型識別

### 容器故障 (Container Failure)

**症狀:**
- 容器狀態顯示為 "Exited" 或 "Restarting"
- Docker Compose 服務無法啟動
- 容器日誌顯示啟動錯誤

**檢測命令:**
```bash
docker-compose ps
docker logs <container_name>
```

**影響程度:** 中等
**預估恢復時間:** 2-5分鐘

### 資料庫損壞 (Database Corruption)

**症狀:**
- MongoDB 或 Redis 連接失敗
- 資料查詢返回錯誤
- 資料庫服務無法啟動

**檢測命令:**
```bash
docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')"
docker-compose exec redis redis-cli ping
```

**影響程度:** 高
**預估恢復時間:** 5-15分鐘

### 網路故障 (Network Failure)

**症狀:**
- 容器間無法通訊
- API 服務無法連接資料庫
- 外部網路連接失敗

**檢測命令:**
```bash
docker network ls
docker-compose exec api ping mongodb
```

**影響程度:** 高
**預估恢復時間:** 3-8分鐘

### 配置損壞 (Config Corruption)

**症狀:**
- 服務啟動時配置錯誤
- Docker Compose 配置無效
- 環境變數遺失或錯誤

**檢測命令:**
```bash
docker-compose config
python -c "from src.core.config import settings; print('Config OK')"
```

**影響程度:** 中等
**預估恢復時間:** 5-10分鐘

### 磁碟空間不足 (Disk Full)

**症狀:**
- 無法寫入檔案
- 容器啟動失敗
- 日誌記錄停止

**檢測命令:**
```bash
df -h
docker system df
```

**影響程度:** 中等
**預估恢復時間:** 2-5分鐘

### 服務無回應 (Service Unresponsive)

**症狀:**
- API 請求超時
- 健康檢查失敗
- 服務回應緩慢

**檢測命令:**
```bash
curl -f http://localhost:8000/health
docker-compose exec api ps aux
```

**影響程度:** 中等
**預估恢復時間:** 1-3分鐘

### 完整系統故障 (Complete System Failure)

**症狀:**
- 多個服務同時失敗
- 系統無法啟動
- 嚴重的硬體或軟體問題

**影響程度:** 極高
**預估恢復時間:** 15-30分鐘

## 快速恢復程序

### 自動故障檢測和恢復

系統提供自動故障檢測和恢復功能：

```bash
# 執行自動恢復
python -m src.services.backup.quick_recovery_scripts auto-recover

# 檢查恢復狀態
python -m src.services.backup.quick_recovery_scripts status
```

### 手動快速恢復

#### 1. 容器故障恢復

```bash
# 停止所有容器
docker-compose down

# 清理系統
docker system prune -f

# 重新啟動
docker-compose up -d

# 檢查狀態
docker-compose ps
```

#### 2. 資料庫故障恢復

```bash
# 停止API服務
docker-compose stop api

# 修復MongoDB (如果需要)
docker-compose exec mongodb mongod --repair

# 重啟資料庫服務
docker-compose restart mongodb redis

# 重啟API服務
docker-compose start api
```

#### 3. 網路故障恢復

```bash
# 停止所有服務
docker-compose down

# 清理網路
docker network prune -f

# 重新創建服務
docker-compose up -d
```

#### 4. 配置故障恢復

```bash
# 從備份恢復配置
python -m src.services.backup.config_backup_service restore-latest

# 重新載入配置
docker-compose down
docker-compose up -d
```

#### 5. 磁碟空間恢復

```bash
# 清理Docker系統
docker system prune -af

# 清理舊日誌
find ./logs -name "*.log" -mtime +7 -delete

# 清理臨時檔案
find /tmp -type f -mtime +1 -delete
```

#### 6. 服務無回應恢復

```bash
# 重啟API服務
docker-compose restart api

# 檢查服務狀態
docker-compose ps api
curl -f http://localhost:8000/health
```

## 完整災難恢復

### 前置條件檢查

在執行災難恢復前，請確認：

1. **備份可用性**
   ```bash
   python -m src.services.backup.backup_service list-backups
   ```

2. **系統資源**
   ```bash
   df -h  # 檢查磁碟空間
   free -h  # 檢查記憶體
   ```

3. **網路連接**
   ```bash
   ping -c 3 8.8.8.8
   ```

### 災難恢復步驟

#### 1. 使用Python災難恢復服務

```bash
# 列出可用的恢復計畫
python -m src.services.backup.disaster_recovery list-plans

# 測試恢復計畫
python -m src.services.backup.disaster_recovery test-plan full_system_recovery

# 執行完整系統恢復
python -m src.services.backup.disaster_recovery execute full_system_recovery --backup-id <backup_id>

# 監控恢復進度
python -m src.services.backup.disaster_recovery status <recovery_id>
```

#### 2. 使用Shell腳本恢復

```bash
# 列出可用備份
./docker/scripts/disaster_recovery.sh list

# 驗證備份
./docker/scripts/disaster_recovery.sh verify <backup_id>

# 執行恢復
./docker/scripts/disaster_recovery.sh restore <backup_id>

# 檢查系統狀態
./docker/scripts/disaster_recovery.sh status
```

### 恢復計畫類型

#### 1. 完整系統恢復 (full_system_recovery)

**適用情況:** 系統完全失效，需要從備份完全恢復

**步驟:**
1. 驗證備份完整性
2. 停止所有服務
3. 清理現有資料
4. 恢復資料庫
5. 恢復應用程式資料
6. 恢復配置檔案
7. 重啟所有服務
8. 驗證系統功能

**預估時間:** 15-30分鐘

#### 2. 資料庫恢復 (database_recovery)

**適用情況:** 僅資料庫損壞，其他組件正常

**步驟:**
1. 驗證備份
2. 停止API服務
3. 備份當前資料庫
4. 恢復資料庫備份
5. 驗證資料完整性
6. 重啟API服務

**預估時間:** 5-15分鐘

#### 3. 配置恢復 (config_recovery)

**適用情況:** 配置檔案損壞或遺失

**步驟:**
1. 停止服務
2. 備份當前配置
3. 恢復配置檔案
4. 驗證配置語法
5. 重啟服務

**預估時間:** 5-10分鐘

#### 4. 應用程式資料恢復 (application_data_recovery)

**適用情況:** 應用程式資料損壞，但資料庫正常

**步驟:**
1. 停止API服務
2. 恢復應用程式資料
3. 設定檔案權限
4. 重啟服務

**預估時間:** 3-8分鐘

## 系統重建程序

### 完全重建步驟

當災難恢復無法解決問題時，需要完全重建系統：

#### 1. 環境準備

```bash
# 清理現有環境
docker-compose down -v
docker system prune -af
docker volume prune -f

# 確保必要目錄存在
mkdir -p logs data storage
```

#### 2. 恢復配置

```bash
# 從備份恢復配置檔案
tar -xzf /path/to/config_backup.tar.gz -C ./

# 檢查配置語法
docker-compose config
```

#### 3. 重建資料庫

```bash
# 啟動資料庫服務
docker-compose up -d mongodb redis

# 等待服務就緒
sleep 30

# 恢復資料庫資料
mongorestore --host mongodb:27017 --drop /path/to/mongodb_backup/
```

#### 4. 重建應用程式

```bash
# 啟動應用程式服務
docker-compose up -d api

# 檢查服務狀態
docker-compose ps
```

#### 5. 重建監控

```bash
# 啟動監控服務
docker-compose up -d prometheus grafana

# 驗證監控功能
curl -f http://localhost:9090/-/healthy
curl -f http://localhost:3000/api/health
```

### 資料遷移

如果需要遷移到新環境：

#### 1. 資料匯出

```bash
# 匯出MongoDB資料
mongodump --host mongodb:27017 --out /backup/mongodb_export/

# 匯出Redis資料
redis-cli --rdb /backup/redis_dump.rdb

# 打包應用程式資料
tar -czf /backup/app_data.tar.gz ./data ./storage ./logs
```

#### 2. 資料匯入

```bash
# 匯入MongoDB資料
mongorestore --host new_mongodb:27017 --drop /backup/mongodb_export/

# 匯入Redis資料
redis-cli --rdb /backup/redis_dump.rdb

# 解壓應用程式資料
tar -xzf /backup/app_data.tar.gz -C ./
```

## 恢復驗證

### 自動驗證

系統提供自動驗證功能：

```bash
# 執行完整系統驗證
python -m src.services.backup.recovery_progress_tracker verify-system

# 檢查驗證結果
python -m src.services.backup.recovery_progress_tracker verification-status
```

### 手動驗證清單

#### 1. 服務狀態驗證

```bash
# 檢查所有容器狀態
docker-compose ps

# 檢查服務健康
curl -f http://localhost:8000/health
curl -f http://localhost:9090/-/healthy
curl -f http://localhost:3000/api/health
```

#### 2. 資料庫驗證

```bash
# MongoDB連接測試
docker-compose exec mongodb mongosh --eval "db.adminCommand('ping')"

# Redis連接測試
docker-compose exec redis redis-cli ping

# 資料完整性檢查
python -c "
from src.repositories.mongodb_base import MongoDBBase
db = MongoDBBase()
collections = db.list_collection_names()
print(f'Collections: {collections}')
for col in collections:
    count = db[col].count_documents({})
    print(f'{col}: {count} documents')
"
```

#### 3. 功能驗證

```bash
# API功能測試
curl -X GET http://localhost:8000/api/v1/exercises
curl -X GET http://localhost:8000/api/v1/findings

# 前端功能測試
curl -f http://localhost:3000/

# 監控功能測試
curl -f http://localhost:9090/api/v1/query?query=up
```

#### 4. 效能驗證

```bash
# 回應時間測試
time curl -f http://localhost:8000/health

# 資料庫效能測試
python -c "
import time
from src.repositories.mongodb_base import MongoDBBase
db = MongoDBBase()
start = time.time()
result = db.exercises.find().limit(100).to_list(100)
end = time.time()
print(f'Query time: {end - start:.2f}s')
"
```

## 預防措施

### 定期備份

```bash
# 設定自動備份 (crontab)
0 2 * * * /usr/local/bin/python -m src.services.backup.backup_service create-backup
0 6 * * 0 /usr/local/bin/python -m src.services.backup.backup_service cleanup-old-backups
```

### 監控設定

```bash
# 設定健康檢查監控
# 在 docker-compose.yml 中配置健康檢查

# 設定告警規則
# 在 prometheus 規則中配置故障告警
```

### 系統維護

```bash
# 定期清理
docker system prune -f
find ./logs -name "*.log" -mtime +30 -delete

# 定期更新
docker-compose pull
docker-compose up -d
```

## 故障排除

### 常見問題

#### 1. 恢復過程中斷

**問題:** 恢復過程意外中斷

**解決方案:**
```bash
# 檢查恢復狀態
python -m src.services.backup.recovery_progress_tracker status

# 繼續未完成的恢復
python -m src.services.backup.disaster_recovery resume <recovery_id>

# 如果無法繼續，執行回滾
python -m src.services.backup.disaster_recovery rollback <recovery_id>
```

#### 2. 備份檔案損壞

**問題:** 備份檔案無法使用

**解決方案:**
```bash
# 驗證備份完整性
python -m src.services.backup.backup_service verify <backup_id>

# 使用較舊的備份
python -m src.services.backup.backup_service list-backups
python -m src.services.backup.disaster_recovery execute full_system_recovery --backup-id <older_backup_id>
```

#### 3. 資料庫恢復失敗

**問題:** 資料庫恢復過程失敗

**解決方案:**
```bash
# 檢查資料庫服務狀態
docker-compose ps mongodb redis

# 手動修復資料庫
docker-compose exec mongodb mongod --repair

# 重新初始化資料庫
docker-compose down -v
docker-compose up -d mongodb redis
# 等待服務就緒後重新恢復
```

#### 4. 網路連接問題

**問題:** 恢復後網路連接異常

**解決方案:**
```bash
# 重建Docker網路
docker-compose down
docker network prune -f
docker-compose up -d

# 檢查防火牆設定
sudo ufw status
sudo iptables -L
```

#### 5. 權限問題

**問題:** 檔案權限導致服務無法啟動

**解決方案:**
```bash
# 修復檔案權限
sudo chown -R $USER:$USER ./data ./storage ./logs
chmod -R 755 ./data ./storage ./logs

# 重啟服務
docker-compose restart
```

### 聯絡支援

如果遇到無法解決的問題：

1. **收集診斷資訊**
   ```bash
   python -m src.core.diagnostics.system_diagnostics generate-report
   docker-compose logs > system_logs.txt
   ```

2. **記錄問題詳情**
   - 故障發生時間
   - 執行的操作
   - 錯誤訊息
   - 系統環境資訊

3. **聯絡技術支援**
   - 提供診斷報告
   - 描述問題現象
   - 說明已嘗試的解決方案

## 附錄

### 恢復腳本參考

#### A. 快速診斷腳本

```bash
#!/bin/bash
# quick_diagnosis.sh

echo "=== 系統快速診斷 ==="

echo "1. 容器狀態:"
docker-compose ps

echo "2. 磁碟空間:"
df -h

echo "3. 記憶體使用:"
free -h

echo "4. 網路連接:"
ping -c 1 8.8.8.8

echo "5. 服務健康:"
curl -f http://localhost:8000/health 2>/dev/null && echo "API: OK" || echo "API: FAILED"
curl -f http://localhost:9090/-/healthy 2>/dev/null && echo "Prometheus: OK" || echo "Prometheus: FAILED"
```

#### B. 緊急恢復腳本

```bash
#!/bin/bash
# emergency_recovery.sh

echo "=== 緊急恢復程序 ==="

echo "1. 停止所有服務..."
docker-compose down

echo "2. 清理系統..."
docker system prune -f

echo "3. 重啟核心服務..."
docker-compose up -d mongodb redis

echo "4. 等待資料庫就緒..."
sleep 30

echo "5. 啟動API服務..."
docker-compose up -d api

echo "6. 檢查服務狀態..."
docker-compose ps

echo "緊急恢復完成!"
```

### 聯絡資訊

- **技術支援郵箱**: support@redteam-automation.com
- **緊急聯絡電話**: +886-XXX-XXXX
- **文件更新**: 本手冊最後更新於 2024年10月

---

**注意**: 本手冊應定期更新以反映系統變更和最佳實踐。建議每季度檢查一次手冊內容的準確性。