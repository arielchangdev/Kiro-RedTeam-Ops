# Red Team Automation 系統管理員操作手冊

## 目錄

1. [系統概述](#系統概述)
2. [系統管理員職責](#系統管理員職責)
3. [日常操作指南](#日常操作指南)
4. [故障診斷和修復流程](#故障診斷和修復流程)
5. [系統升級和維護程序](#系統升級和維護程序)
6. [安全最佳實踐](#安全最佳實踐)
7. [緊急應變程序](#緊急應變程序)
8. [常見問題解答](#常見問題解答)

## 系統概述

Red Team Automation 是一個企業級的紅隊演練自動化平台，提供完整的網路安全評估服務。系統採用微服務架構，包含以下核心組件：

### 核心服務
- **API 服務**: 提供 RESTful API 介面
- **Web 管理介面**: 使用者操作界面
- **資料庫服務**: MongoDB 和 Redis
- **監控系統**: Prometheus 和 Grafana

### 系統架構圖
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web 介面      │────│   API 服務      │────│   資料庫        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │   監控系統      │
                    └─────────────────┘
```

## 系統管理員職責

### 主要職責
1. **系統監控**: 持續監控系統健康狀態和效能指標
2. **故障處理**: 快速識別和解決系統問題
3. **安全管理**: 確保系統安全性和合規性
4. **備份管理**: 定期執行資料備份和驗證
5. **使用者管理**: 管理使用者帳戶和權限
6. **系統維護**: 執行定期維護和更新

### 技能要求
- Docker 容器管理經驗
- Linux/Windows 系統管理
- 網路和安全基礎知識
- 故障排除和問題解決能力

## 日常操作指南

### 系統啟動和停止

#### 啟動系統
```bash
# 使用一鍵啟動腳本
./START-SYSTEM.bat

# 或手動啟動
docker-compose up -d

# 檢查服務狀態
docker-compose ps
```

#### 停止系統
```bash
# 優雅停止所有服務
docker-compose down

# 強制停止（緊急情況）
docker-compose kill
```

### 系統健康檢查

#### 自動健康檢查
```bash
# 執行完整系統診斷
python scripts/health-check.py

# 快速狀態檢查
./CHECK-STATUS.bat
```

#### 手動檢查清單
1. **服務狀態檢查**
   ```bash
   docker-compose ps
   ```

2. **資源使用率檢查**
   ```bash
   docker stats
   ```

3. **日誌檢查**
   ```bash
   docker-compose logs --tail=50
   ```

4. **網路連接檢查**
   ```bash
   python scripts/test_network_diagnostics.py
   ```

### 監控和告警管理

#### 存取監控介面
- **Grafana 儀表板**: http://localhost:3000
  - 預設帳號: admin/admin
  - 主要儀表板: Red Team Overview

- **Prometheus 指標**: http://localhost:9090
  - 查看系統指標和告警狀態

#### 告警處理流程
1. **接收告警通知**
   - 檢查告警詳細資訊
   - 評估嚴重程度

2. **初步診斷**
   ```bash
   # 檢查相關服務狀態
   docker-compose logs [service_name]
   
   # 執行系統診斷
   python src/core/diagnostics/cli.py diagnose
   ```

3. **問題解決**
   - 參考故障診斷流程
   - 執行相應修復操作

### 使用者管理

#### 新增使用者
```bash
# 使用 API 新增使用者
curl -X POST http://localhost:8000/api/v1/users \
  -H "Content-Type: application/json" \
  -d '{"username": "newuser", "email": "user@example.com", "role": "analyst"}'
```

#### 權限管理
```bash
# 查看使用者權限
python src/services/security/rbac_service.py list-permissions

# 修改使用者角色
python src/services/security/rbac_service.py assign-role --user newuser --role admin
```

### 資料備份管理

#### 自動備份
```bash
# 執行完整備份
python src/services/backup/backup_cli.py create --type full

# 檢查備份狀態
python src/services/backup/backup_cli.py status
```

#### 備份驗證
```bash
# 驗證備份完整性
python scripts/test_backup_recovery_flow.py

# 測試恢復流程
python src/services/backup/backup_cli.py test-restore --backup-id latest
```

## 故障診斷和修復流程

### 故障分類和優先級

#### 嚴重程度分級
- **P0 - 緊急**: 系統完全無法使用
- **P1 - 高**: 核心功能受影響
- **P2 - 中**: 部分功能異常
- **P3 - 低**: 輕微問題或改善建議

### 常見故障診斷流程

#### 1. 服務無法啟動
```bash
# 步驟 1: 檢查容器狀態
docker-compose ps

# 步驟 2: 查看錯誤日誌
docker-compose logs [failed_service]

# 步驟 3: 檢查配置檔案
python src/core/config/cli.py validate

# 步驟 4: 檢查資源使用
docker system df
df -h

# 步驟 5: 嘗試重啟服務
docker-compose restart [service_name]
```

#### 2. API 服務回應緩慢
```bash
# 步驟 1: 檢查系統負載
top
htop

# 步驟 2: 檢查資料庫連接
python scripts/test_database_connections.py

# 步驟 3: 分析效能指標
python src/core/monitoring/performance_monitor.py analyze

# 步驟 4: 檢查網路延遲
ping localhost
curl -w "@curl-format.txt" http://localhost:8000/health
```

#### 3. 資料庫連接問題
```bash
# 步驟 1: 檢查資料庫服務狀態
docker-compose logs mongodb
docker-compose logs redis

# 步驟 2: 測試連接
python -c "
from src.core.config.database import get_database_connection
try:
    db = get_database_connection()
    print('Database connection successful')
except Exception as e:
    print(f'Connection failed: {e}')
"

# 步驟 3: 檢查網路配置
docker network ls
docker network inspect redteam_default
```

### 自動修復工具

#### 一鍵修復腳本
```bash
# 執行自動診斷和修復
python scripts/one_click_repair.py

# 修復特定問題
python src/core/repair/repair_cli.py fix --issue prometheus_unhealthy
python src/core/repair/repair_cli.py fix --issue api_unreachable
```

#### 手動修復步驟

**Prometheus 監控修復**
```bash
# 1. 停止 Prometheus 服務
docker-compose stop prometheus

# 2. 驗證配置檔案
promtool check config docker/prometheus/prometheus.yml

# 3. 修復配置問題
python src/core/config/repair.py fix-prometheus-config

# 4. 重啟服務
docker-compose start prometheus
```

**API 服務修復**
```bash
# 1. 檢查依賴服務
python src/core/utils/dependency_cli.py check --service redteam-api

# 2. 等待依賴就緒
python src/core/utils/dependency_waiter.py wait --services mongodb,redis

# 3. 重啟 API 服務
docker-compose restart redteam-api
```

## 系統升級和維護程序

### 升級前準備

#### 1. 系統備份
```bash
# 創建完整系統備份
python src/services/backup/backup_cli.py create --type full --description "Pre-upgrade backup"

# 備份配置檔案
python src/services/backup/config_backup_service.py backup-all
```

#### 2. 相容性檢查
```bash
# 檢查系統需求
python scripts/pre_deployment_check.py

# 驗證配置相容性
python src/core/config/cli.py validate --strict
```

### 升級執行流程

#### 1. 滾動升級（推薦）
```bash
# 步驟 1: 更新映像檔
docker-compose pull

# 步驟 2: 逐一重啟服務
docker-compose up -d --no-deps mongodb
docker-compose up -d --no-deps redis
docker-compose up -d --no-deps redteam-api
docker-compose up -d --no-deps prometheus
docker-compose up -d --no-deps grafana

# 步驟 3: 驗證每個服務
python scripts/post_deployment_test.py --service [service_name]
```

#### 2. 完整升級
```bash
# 步驟 1: 停止所有服務
docker-compose down

# 步驟 2: 更新系統
git pull origin main
docker-compose pull

# 步驟 3: 啟動系統
docker-compose up -d

# 步驟 4: 執行升級後測試
python scripts/post_deployment_test.py --full
```

### 維護任務

#### 每日維護
```bash
# 檢查系統健康狀態
python scripts/health-check.py

# 清理日誌檔案
python src/core/logging/log_rotation.py rotate

# 檢查磁碟空間
df -h
docker system prune -f
```

#### 每週維護
```bash
# 執行完整備份
python src/services/backup/backup_cli.py create --type full

# 更新安全掃描
python tests/security/test_system_security.py

# 效能分析
python tests/performance/run_performance_tests.py
```

#### 每月維護
```bash
# 系統更新檢查
docker-compose pull --dry-run

# 安全性審計
python src/core/security/audit_trail.py generate-report

# 容量規劃分析
python src/core/monitoring/performance_monitor.py capacity-analysis
```

## 安全最佳實踐

### 存取控制

#### 1. 使用者帳戶管理
- **最小權限原則**: 僅授予必要的最小權限
- **定期審查**: 每季度審查使用者權限
- **強密碼政策**: 要求複雜密碼和定期更換

```bash
# 檢查使用者權限
python src/services/security/rbac_service.py audit-permissions

# 強制密碼更新
python src/services/security/auth_service.py force-password-reset --user [username]
```

#### 2. 網路安全
- **防火牆配置**: 僅開放必要端口
- **SSL/TLS 加密**: 所有外部通訊使用加密
- **網路隔離**: 使用 Docker 網路隔離

```bash
# 檢查開放端口
netstat -tlnp
nmap localhost

# 驗證 SSL 憑證
openssl s_client -connect localhost:443 -servername localhost
```

### 資料保護

#### 1. 敏感資料處理
```bash
# 檢查敏感資料暴露
python tests/security/test_data_protection.py

# 加密敏感配置
python src/core/config/cli.py encrypt-secrets
```

#### 2. 審計日誌
```bash
# 啟用審計日誌
python src/core/security/audit_trail.py enable

# 查看安全事件
python src/core/security/security_logger.py view-events --level critical
```

### 合規性檢查

#### 定期合規性驗證
```bash
# 執行合規性檢查
python tests/security/test_compliance_verification.py

# 生成合規性報告
python src/core/security/audit_trail.py compliance-report
```

## 緊急應變程序

### 系統故障應變

#### 1. 服務中斷處理
```bash
# 緊急診斷
python scripts/run_diagnostics.py --emergency

# 快速恢復
python scripts/one_click_repair.py --emergency-mode

# 災難恢復
python scripts/test_disaster_recovery.py --execute
```

#### 2. 資料遺失應變
```bash
# 檢查備份可用性
python src/services/backup/backup_cli.py list --available

# 執行資料恢復
python src/services/backup/disaster_recovery_cli.py restore --backup-id [backup_id]

# 驗證恢復結果
python src/services/backup/backup_cli.py verify-restore
```

### 安全事件應變

#### 1. 安全威脅檢測
```bash
# 檢查異常活動
python src/core/security/security_monitoring.py scan-threats

# 查看安全告警
python src/core/security/security_alerting.py list-alerts --severity high
```

#### 2. 事件回應流程
1. **隔離受影響系統**
   ```bash
   docker-compose stop [compromised_service]
   ```

2. **收集證據**
   ```bash
   python src/core/security/audit_trail.py export-logs --timerange "last 24h"
   ```

3. **執行修復**
   ```bash
   python src/core/repair/repair_cli.py security-fix --issue [security_issue]
   ```

## 常見問題解答

### Q1: 系統啟動後無法存取 Web 介面
**A**: 檢查以下項目：
1. 確認所有容器正常運行: `docker-compose ps`
2. 檢查端口是否被佔用: `netstat -tlnp | grep 8000`
3. 查看 API 服務日誌: `docker-compose logs redteam-api`
4. 執行網路診斷: `python scripts/test_network_diagnostics.py`

### Q2: Prometheus 監控顯示異常
**A**: 執行以下修復步驟：
1. 驗證配置檔案: `promtool check config docker/prometheus/prometheus.yml`
2. 檢查目標可達性: `python src/core/monitoring/simplified_monitoring_config.py validate`
3. 重啟 Prometheus: `docker-compose restart prometheus`

### Q3: 資料庫連接失敗
**A**: 診斷和修復：
1. 檢查資料庫服務: `docker-compose logs mongodb redis`
2. 測試連接: `python scripts/test_database_connections.py`
3. 重啟資料庫服務: `docker-compose restart mongodb redis`

### Q4: 系統效能緩慢
**A**: 效能優化步驟：
1. 檢查資源使用: `docker stats`
2. 分析效能指標: `python src/core/monitoring/performance_monitor.py analyze`
3. 執行效能調優: `python scripts/system_performance_tuning.py`

### Q5: 備份失敗
**A**: 備份問題排除：
1. 檢查磁碟空間: `df -h`
2. 驗證備份配置: `python src/services/backup/backup_cli.py validate-config`
3. 手動執行備份: `python src/services/backup/backup_cli.py create --type incremental`

## 聯絡資訊和支援

### 技術支援
- **內部支援**: IT 部門
- **緊急聯絡**: [緊急聯絡電話]
- **文件更新**: 請聯絡系統管理團隊

### 相關文件
- [部署指南](deployment-guide.md)
- [維護操作指南](maintenance-operations-guide.md)
- [故障排除手冊](repair-guide.md)
- [災難恢復手冊](disaster-recovery-manual.md)

---

**文件版本**: 1.0  
**最後更新**: 2024年10月  
**維護者**: Red Team Automation 開發團隊