# 系統管理員故障診斷流程圖

## 快速診斷決策樹

```mermaid
flowchart TD
    A[系統問題報告] --> B{服務是否運行?}
    
    B -->|否| C[檢查容器狀態]
    B -->|是| D{API 是否回應?}
    
    C --> C1[docker-compose ps]
    C1 --> C2{容器狀態異常?}
    C2 -->|是| C3[查看容器日誌]
    C2 -->|否| C4[檢查網路配置]
    
    C3 --> C5[docker-compose logs service]
    C5 --> C6{配置錯誤?}
    C6 -->|是| C7[修復配置檔案]
    C6 -->|否| C8[檢查資源限制]
    
    D -->|否| E[檢查 API 服務]
    D -->|是| F{監控正常?}
    
    E --> E1[curl localhost:8000/health]
    E1 --> E2{連接超時?}
    E2 -->|是| E3[檢查網路連接]
    E2 -->|否| E4[檢查服務依賴]
    
    F -->|否| G[檢查 Prometheus]
    F -->|是| H{效能問題?}
    
    G --> G1[檢查 Prometheus 配置]
    G1 --> G2[promtool check config]
    G2 --> G3[修復監控配置]
    
    H -->|是| I[效能分析]
    H -->|否| J[檢查業務邏輯]
    
    I --> I1[檢查資源使用率]
    I1 --> I2[分析慢查詢]
    I2 --> I3[優化系統配置]
    
    C7 --> K[重啟相關服務]
    C8 --> K
    E3 --> K
    E4 --> K
    G3 --> K
    I3 --> K
    
    K --> L[驗證修復結果]
    L --> M{問題解決?}
    M -->|是| N[記錄解決方案]
    M -->|否| O[升級到高級支援]
```

## 故障分類和處理優先級

### 緊急故障 (P0)
- **症狀**: 系統完全無法存取
- **處理時間**: 立即 (< 15分鐘)
- **處理流程**:
  1. 執行緊急診斷腳本
  2. 檢查基礎設施狀態
  3. 嘗試自動恢復
  4. 如失敗則手動介入

```bash
# 緊急診斷命令
python scripts/run_diagnostics.py --emergency
python scripts/one_click_repair.py --emergency-mode
```

### 高優先級故障 (P1)
- **症狀**: 核心功能受影響
- **處理時間**: 1小時內
- **處理流程**:
  1. 識別受影響的服務
  2. 執行服務特定診斷
  3. 應用標準修復程序
  4. 驗證功能恢復

### 中優先級故障 (P2)
- **症狀**: 部分功能異常
- **處理時間**: 4小時內
- **處理流程**:
  1. 收集詳細日誌
  2. 分析根本原因
  3. 制定修復計劃
  4. 執行修復並測試

### 低優先級問題 (P3)
- **症狀**: 輕微問題或改善需求
- **處理時間**: 下個維護窗口
- **處理流程**:
  1. 記錄問題詳情
  2. 評估影響範圍
  3. 規劃修復時程
  4. 在維護期間處理

## 常見故障模式和解決方案

### 1. 容器啟動失敗

#### 診斷步驟
```bash
# 檢查容器狀態
docker-compose ps

# 查看失敗容器日誌
docker-compose logs [service_name]

# 檢查映像檔完整性
docker images
docker image inspect [image_name]
```

#### 常見原因和解決方案
- **端口衝突**: 修改 docker-compose.yml 中的端口映射
- **資源不足**: 增加系統資源或調整容器限制
- **配置錯誤**: 驗證和修復配置檔案
- **依賴服務未就緒**: 調整啟動順序或增加等待時間

### 2. 網路連接問題

#### 診斷步驟
```bash
# 檢查 Docker 網路
docker network ls
docker network inspect redteam_default

# 測試服務間連接
docker exec redteam-api ping mongodb
docker exec redteam-api ping redis

# 檢查端口可達性
telnet localhost 8000
curl -I http://localhost:8000/health
```

#### 解決方案
- **網路隔離**: 確保服務在同一 Docker 網路中
- **DNS 解析**: 檢查服務名稱解析
- **防火牆**: 確認防火牆規則允許必要連接

### 3. 資料庫連接問題

#### 診斷步驟
```bash
# 測試 MongoDB 連接
python -c "
import pymongo
client = pymongo.MongoClient('mongodb://localhost:27017')
print(client.server_info())
"

# 測試 Redis 連接
python -c "
import redis
r = redis.Redis(host='localhost', port=6379)
print(r.ping())
"
```

#### 解決方案
- **認證問題**: 檢查使用者名稱和密碼
- **連接字串**: 驗證連接參數
- **資料庫服務**: 重啟資料庫容器

### 4. 效能問題

#### 診斷步驟
```bash
# 檢查系統資源
top
htop
docker stats

# 分析慢查詢
python src/core/monitoring/performance_monitor.py analyze

# 檢查網路延遲
ping localhost
curl -w "@curl-format.txt" http://localhost:8000/api/v1/health
```

#### 解決方案
- **資源擴展**: 增加 CPU 或記憶體
- **查詢優化**: 優化資料庫查詢
- **快取策略**: 實施或調整快取機制

## 自動化診斷工具使用指南

### 系統診斷工具
```bash
# 完整系統診斷
python src/core/diagnostics/cli.py diagnose --full

# 特定服務診斷
python src/core/diagnostics/cli.py diagnose --service redteam-api

# 網路診斷
python scripts/test_network_diagnostics.py

# 效能診斷
python tests/performance/run_performance_tests.py --quick
```

### 自動修復工具
```bash
# 一鍵修復
python scripts/one_click_repair.py

# 特定問題修復
python src/core/repair/repair_cli.py fix --issue prometheus_unhealthy
python src/core/repair/repair_cli.py fix --issue api_unreachable
python src/core/repair/repair_cli.py fix --issue database_connection

# 配置修復
python src/core/config/repair.py fix-all
```

## 日誌分析指南

### 重要日誌位置
- **應用程式日誌**: `logs/`
- **容器日誌**: `docker-compose logs`
- **系統日誌**: `/var/log/`
- **審計日誌**: `logs/audit.log`

### 日誌分析命令
```bash
# 查看最新錯誤
grep -i error logs/*.log | tail -20

# 分析特定時間範圍
grep "2024-10-25 14:" logs/api.log

# 統計錯誤類型
grep -i error logs/api.log | cut -d' ' -f4- | sort | uniq -c | sort -nr

# 監控即時日誌
tail -f logs/api.log | grep -i error
```

## 預防性維護檢查清單

### 每日檢查
- [ ] 系統健康狀態
- [ ] 服務可用性
- [ ] 資源使用率
- [ ] 錯誤日誌審查

### 每週檢查
- [ ] 備份完整性
- [ ] 安全更新
- [ ] 效能趨勢分析
- [ ] 容量規劃

### 每月檢查
- [ ] 系統更新
- [ ] 安全審計
- [ ] 災難恢復測試
- [ ] 文件更新

---

**使用說明**: 此流程圖應與系統監控告警整合，當收到告警時，管理員可依據此流程進行系統性的故障排除。