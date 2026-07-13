# Red Team Automation 系統管理員快速參考指南

## 緊急聯絡資訊

| 角色 | 聯絡方式 | 緊急聯絡 |
|------|----------|----------|
| 系統管理員 | admin@company.com | +886-xxx-xxxx |
| 安全團隊 | security@company.com | +886-xxx-xxxx |
| IT 支援 | support@company.com | +886-xxx-xxxx |

## 快速診斷命令

### 系統狀態檢查
```bash
# 一鍵健康檢查
python scripts/health-check.py

# 檢查所有容器狀態
docker-compose ps

# 檢查系統資源
docker stats --no-stream

# 快速診斷
python scripts/run_diagnostics.py --quick
```

### 服務管理
```bash
# 啟動系統
./START-SYSTEM.bat
# 或
docker-compose up -d

# 停止系統
docker-compose down

# 重啟特定服務
docker-compose restart [service_name]

# 查看服務日誌
docker-compose logs -f [service_name]
```

## 常見問題快速解決

### 1. 系統無法啟動
```bash
# 檢查端口衝突
netstat -tlnp | grep -E "(8000|27017|6379|9090|3000)"

# 檢查磁碟空間
df -h

# 清理 Docker 資源
docker system prune -f

# 重新啟動
docker-compose down && docker-compose up -d
```

### 2. API 服務無回應
```bash
# 檢查 API 健康狀態
curl http://localhost:8000/health

# 檢查 API 容器日誌
docker-compose logs redteam-api

# 重啟 API 服務
docker-compose restart redteam-api

# 檢查依賴服務
python scripts/test_database_connections.py
```

### 3. 資料庫連接失敗
```bash
# 檢查 MongoDB
docker-compose logs mongodb
mongo --eval "db.adminCommand('ismaster')"

# 檢查 Redis
docker-compose logs redis
redis-cli ping

# 重啟資料庫服務
docker-compose restart mongodb redis
```

### 4. 監控服務異常
```bash
# 檢查 Prometheus 配置
promtool check config docker/prometheus/prometheus.yml

# 重啟監控服務
docker-compose restart prometheus grafana

# 檢查監控目標
curl http://localhost:9090/api/v1/targets
```

## 緊急修復命令

### 自動修復
```bash
# 一鍵自動修復
python scripts/one_click_repair.py

# 修復特定問題
python src/core/repair/repair_cli.py fix --issue prometheus_unhealthy
python src/core/repair/repair_cli.py fix --issue api_unreachable
python src/core/repair/repair_cli.py fix --issue database_connection
```

### 緊急重啟
```bash
# 強制停止所有服務
docker-compose kill

# 清理並重啟
docker-compose down --remove-orphans
docker system prune -f
docker-compose up -d

# 等待服務就緒
python src/core/utils/dependency_waiter.py wait --timeout 300
```

## 備份和恢復

### 快速備份
```bash
# 創建緊急備份
python src/services/backup/backup_cli.py create --type full --priority emergency

# 備份配置檔案
python src/services/backup/config_backup_service.py backup-all
```

### 快速恢復
```bash
# 恢復最新備份
python src/services/backup/disaster_recovery_cli.py restore --backup-id latest

# 恢復特定備份
python src/services/backup/disaster_recovery_cli.py restore --backup-id [backup_id]
```

## 監控和告警

### 重要監控 URL
- **Grafana 儀表板**: http://localhost:3000 (admin/admin)
- **Prometheus 指標**: http://localhost:9090
- **API 健康檢查**: http://localhost:8000/health
- **MongoDB Express**: http://localhost:8081

### 告警處理
```bash
# 查看當前告警
python src/core/monitoring/alert_notification_system.py list-alerts

# 確認告警
python src/core/monitoring/alert_notification_system.py acknowledge --alert-id [id]

# 發送測試告警
python src/core/monitoring/alert_notification_system.py test-alert --type critical
```

## 使用者管理

### 快速使用者操作
```bash
# 新增使用者
python src/services/security/auth_service.py create-user \
  --username [username] --email [email] --role [role]

# 重設密碼
python src/services/security/auth_service.py reset-password --username [username]

# 鎖定/解鎖帳戶
python src/services/security/auth_service.py lock-account --username [username]
python src/services/security/auth_service.py unlock-account --username [username]

# 查看活躍會話
python src/services/security/auth_service.py list-active-sessions
```

## 效能監控

### 效能檢查命令
```bash
# 快速效能檢查
python tests/performance/run_performance_tests.py --quick

# 檢查系統負載
top
htop

# 檢查網路延遲
ping localhost
curl -w "@curl-format.txt" http://localhost:8000/health
```

### 資源清理
```bash
# 清理 Docker 資源
docker system prune -f --volumes

# 清理日誌檔案
python src/core/logging/log_rotation.py rotate --force

# 清理臨時檔案
find /tmp -type f -atime +7 -delete
```

## 安全檢查

### 快速安全掃描
```bash
# 系統安全檢查
python tests/security/test_system_security.py --quick

# 檢查異常登入
python src/core/security/security_monitoring.py check-suspicious-logins

# 查看安全事件
python src/core/security/audit_trail.py recent-events --hours 24
```

## 配置管理

### 配置驗證
```bash
# 驗證所有配置
python src/core/config/cli.py validate --all

# 修復配置問題
python src/core/config/repair.py fix-all

# 重載配置
python src/core/config/cli.py reload --service [service_name]
```

## 日誌管理

### 日誌查看
```bash
# 查看最新錯誤
grep -i error logs/*.log | tail -20

# 查看特定服務日誌
docker-compose logs --tail=100 [service_name]

# 即時監控日誌
tail -f logs/api.log | grep -i error

# 搜尋特定錯誤
python src/core/logging/log_aggregator.py search --pattern "error" --hours 24
```

## 網路診斷

### 網路連接測試
```bash
# 測試網路連接
python scripts/test_network_diagnostics.py

# 檢查端口可達性
telnet localhost 8000
nc -zv localhost 27017

# 檢查 DNS 解析
nslookup localhost
dig localhost
```

## 系統維護

### 定期維護命令
```bash
# 每日維護
python scripts/daily_maintenance.py

# 每週維護
python scripts/weekly_maintenance.py

# 系統更新檢查
python scripts/system_update_checker.py --check-all
```

## 故障排除流程圖

```
問題報告
    ↓
檢查系統狀態 (docker-compose ps)
    ↓
服務正常運行？
    ├─ 否 → 查看容器日誌 → 重啟服務
    └─ 是 → 檢查 API 回應
              ↓
          API 正常回應？
              ├─ 否 → 檢查網路連接 → 重啟 API
              └─ 是 → 檢查監控系統
                        ↓
                  監控正常？
                      ├─ 否 → 修復 Prometheus 配置
                      └─ 是 → 檢查效能指標
```

## 重要檔案位置

### 配置檔案
- Docker Compose: `docker-compose.yml`
- Prometheus: `docker/prometheus/prometheus.yml`
- Grafana: `docker/grafana/grafana.ini`
- Nginx: `docker/nginx/nginx.conf`
- 環境變數: `.env`

### 日誌檔案
- 應用程式日誌: `logs/`
- 容器日誌: `docker-compose logs`
- 系統日誌: `/var/log/`
- 審計日誌: `logs/audit.log`

### 備份位置
- 系統備份: `backups/`
- 配置備份: `backups/config/`
- 資料庫備份: `backups/mongodb/`, `backups/redis/`

## 預設帳號和密碼

| 服務 | 使用者名稱 | 預設密碼 | 存取 URL |
|------|------------|----------|----------|
| Grafana | admin | admin | http://localhost:3000 |
| MongoDB Express | admin | pass | http://localhost:8081 |
| Red Team API | admin | admin123 | http://localhost:8000 |

**⚠️ 重要**: 首次部署後請立即更改所有預設密碼！

## 緊急聯絡程序

### P0 緊急事件 (系統完全無法使用)
1. 立即聯絡系統管理員和安全團隊
2. 執行緊急診斷: `python scripts/run_diagnostics.py --emergency`
3. 嘗試自動修復: `python scripts/one_click_repair.py --emergency-mode`
4. 如無法修復，執行災難恢復程序

### P1 高優先級事件 (核心功能受影響)
1. 聯絡系統管理員
2. 執行標準診斷和修復程序
3. 1小時內必須解決或升級

### P2/P3 一般事件
1. 記錄問題詳情
2. 按標準流程處理
3. 在下個維護窗口解決

## 常用腳本位置

### 診斷腳本
- `scripts/health-check.py` - 系統健康檢查
- `scripts/run_diagnostics.py` - 完整系統診斷
- `scripts/test_network_diagnostics.py` - 網路診斷

### 修復腳本
- `scripts/one_click_repair.py` - 一鍵修復
- `src/core/repair/repair_cli.py` - 特定問題修復

### 維護腳本
- `scripts/daily_maintenance.py` - 每日維護
- `scripts/weekly_maintenance.py` - 每週維護
- `scripts/system_performance_tuning.py` - 效能調優

---

**📞 緊急支援熱線**: +886-xxx-xxxx  
**📧 技術支援信箱**: support@company.com  
**📖 完整文件**: [系統管理員操作手冊](user-operation-manual.md)

**最後更新**: 2024年10月  
**版本**: 1.0