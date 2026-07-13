# 紅隊自動化平台 - 監控運維手冊

## 概述

本手冊提供紅隊自動化平台生產環境監控系統的完整運維指南，包括監控架構、告警處理、故障排除和維護程序。

## 監控架構

### 核心組件

1. **Prometheus** - 指標收集和儲存
   - 端口: 9090
   - 配置文件: `docker/prometheus/prometheus.yml`
   - 資料保留: 15天

2. **Grafana** - 視覺化儀表板
   - 端口: 3000
   - 預設帳號: admin/admin123
   - 儀表板配置: `docker/grafana/dashboards/`

3. **Alertmanager** - 告警管理
   - 端口: 9093
   - 配置文件: `docker/alertmanager/alertmanager.yml`

4. **Node Exporter** - 系統指標收集
   - 端口: 9100

5. **cAdvisor** - 容器指標收集
   - 端口: 8080

### 監控層級

- **BASIC**: 基本系統和服務監控
- **STANDARD**: 包含效能分析和日誌監控
- **COMPREHENSIVE**: 完整監控，包含安全監控和容量規劃

## 啟動監控系統

### 1. 使用Docker Compose啟動

```bash
# 啟動完整監控堆疊
docker-compose up -d prometheus grafana alertmanager node-exporter cadvisor

# 檢查服務狀態
docker-compose ps
```

### 2. 驗證服務

```bash
# 檢查Prometheus
curl http://localhost:9090/-/healthy

# 檢查Grafana
curl http://localhost:3000/api/health

# 檢查Alertmanager
curl http://localhost:9093/-/healthy
```

### 3. 啟動應用程式監控

```bash
# 透過API啟動監控
curl -X POST http://localhost:8000/api/v1/monitoring/start \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"interval_seconds": 30}'
```

## 監控指標

### 系統指標

- **CPU使用率**: `node_cpu_seconds_total`
- **記憶體使用率**: `node_memory_*`
- **磁碟使用率**: `node_filesystem_*`
- **網路流量**: `node_network_*`
- **系統負載**: `node_load*`

### 應用程式指標

- **API回應時間**: `redteam_api_response_time_seconds`
- **API請求率**: `redteam_api_requests_total`
- **服務可用性**: `redteam_service_up`
- **演練狀態**: `redteam_active_exercises`
- **錯誤率**: `redteam_api_requests_total{status=~"5.."}`

### 安全指標

- **安全違規**: `redteam_security_violations_total`
- **登入失敗**: `redteam_failed_logins_total`
- **未授權存取**: `redteam_unauthorized_access_total`

## 告警規則

### 嚴重告警 (Critical)

1. **服務停止**
   - 條件: `up{job="redteam-api"} == 0`
   - 持續時間: 1分鐘
   - 處理: 立即檢查服務狀態並重啟

2. **CPU使用率過高**
   - 條件: CPU使用率 > 90%
   - 持續時間: 5分鐘
   - 處理: 檢查系統負載，考慮擴容

3. **磁碟空間嚴重不足**
   - 條件: 磁碟使用率 > 95%
   - 持續時間: 1分鐘
   - 處理: 立即清理磁碟空間

4. **安全違規事件**
   - 條件: 檢測到安全違規
   - 持續時間: 立即
   - 處理: 立即調查安全事件

### 警告告警 (Warning)

1. **API回應時間過長**
   - 條件: 95%回應時間 > 500ms
   - 持續時間: 2分鐘
   - 處理: 檢查系統效能和資料庫

2. **記憶體使用率偏高**
   - 條件: 記憶體使用率 > 85%
   - 持續時間: 5分鐘
   - 處理: 監控記憶體洩漏

3. **錯誤率偏高**
   - 條件: 5xx錯誤率 > 5%
   - 持續時間: 2分鐘
   - 處理: 檢查應用程式日誌

## 儀表板使用

### 1. 總覽儀表板 (redteam-overview)

- **服務可用性**: 顯示所有服務的運行狀態
- **系統健康狀態**: 整體系統健康評分
- **API效能**: 回應時間和請求率趨勢
- **資源使用**: CPU和記憶體使用情況

### 2. 系統監控儀表板 (system-monitoring)

- **記憶體使用情況**: 總記憶體、可用記憶體、已使用記憶體
- **磁碟使用情況**: 各掛載點的磁碟使用率
- **網路流量**: 網路介面的收發流量
- **磁碟I/O**: 磁碟讀寫操作統計
- **系統負載**: 1分鐘、5分鐘、15分鐘負載平均值
- **進程狀態**: 運行中和阻塞的進程數量

### 3. 自定義儀表板

可以根據需要建立自定義儀表板：

1. 登入Grafana (http://localhost:3000)
2. 點擊 "+" -> "Dashboard"
3. 添加面板並配置查詢
4. 儲存儀表板

## 告警處理流程

### 1. 告警接收

告警通過以下管道發送：
- Email通知
- Slack通知 (如已配置)
- Webhook到API端點
- Grafana儀表板顯示

### 2. 告警分級處理

#### 嚴重告警 (Critical)
1. **立即回應** (5分鐘內)
2. **初步診斷** (10分鐘內)
3. **採取修復措施** (30分鐘內)
4. **確認修復** (60分鐘內)
5. **事後分析** (24小時內)

#### 警告告警 (Warning)
1. **確認告警** (30分鐘內)
2. **分析原因** (2小時內)
3. **制定修復計畫** (4小時內)
4. **執行修復** (工作時間內)

### 3. 告警確認和解除

```bash
# 確認告警
curl -X POST http://localhost:8000/api/v1/monitoring/alerts/{alert_id}/acknowledge \
  -H "Authorization: Bearer YOUR_TOKEN"

# 解除告警
curl -X DELETE http://localhost:8000/api/v1/monitoring/alerts/{alert_id} \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 故障排除指南

### 常見問題

#### 1. Prometheus無法收集指標

**症狀**: Grafana儀表板顯示"No data"

**排除步驟**:
```bash
# 檢查Prometheus狀態
curl http://localhost:9090/-/healthy

# 檢查目標狀態
curl http://localhost:9090/api/v1/targets

# 檢查Prometheus日誌
docker logs prometheus

# 重新載入配置
curl -X POST http://localhost:9090/-/reload
```

#### 2. Grafana無法連接Prometheus

**症狀**: Grafana顯示資料源錯誤

**排除步驟**:
```bash
# 檢查Grafana日誌
docker logs grafana

# 檢查網路連接
docker exec grafana ping prometheus

# 重啟Grafana
docker restart grafana
```

#### 3. 告警未發送

**症狀**: 滿足告警條件但未收到通知

**排除步驟**:
```bash
# 檢查Alertmanager狀態
curl http://localhost:9093/-/healthy

# 檢查告警規則
curl http://localhost:9090/api/v1/rules

# 檢查Alertmanager配置
docker exec alertmanager cat /etc/alertmanager/alertmanager.yml

# 檢查Alertmanager日誌
docker logs alertmanager
```

#### 4. 系統效能問題

**症狀**: 系統回應緩慢或資源使用率高

**排除步驟**:
```bash
# 檢查系統資源
htop
df -h
iostat -x 1

# 檢查容器資源使用
docker stats

# 檢查應用程式日誌
docker logs redteam-api

# 檢查資料庫效能
docker exec mongodb mongo --eval "db.stats()"
```

### 緊急處理程序

#### 1. 服務完全停止

```bash
# 快速重啟所有服務
docker-compose restart

# 檢查服務狀態
docker-compose ps

# 檢查日誌
docker-compose logs -f
```

#### 2. 磁碟空間不足

```bash
# 清理Docker映像檔
docker system prune -a

# 清理日誌檔案
find /var/log -name "*.log" -mtime +7 -delete

# 清理應用程式日誌
truncate -s 0 logs/*.log

# 清理Prometheus資料 (謹慎使用)
docker volume rm $(docker volume ls -q | grep prometheus)
```

#### 3. 記憶體洩漏

```bash
# 重啟有問題的服務
docker restart redteam-api

# 檢查記憶體使用
docker stats --no-stream

# 分析記憶體使用模式
docker exec redteam-api ps aux --sort=-%mem
```

## 維護程序

### 日常維護

#### 每日檢查
- [ ] 檢查所有服務狀態
- [ ] 檢查告警狀態
- [ ] 檢查磁碟空間使用
- [ ] 檢查系統負載

#### 每週維護
- [ ] 檢查日誌檔案大小
- [ ] 檢查備份狀態
- [ ] 更新安全補丁
- [ ] 檢查效能趨勢

#### 每月維護
- [ ] 檢查監控配置
- [ ] 更新告警規則
- [ ] 檢查容量規劃
- [ ] 進行災難恢復測試

### 配置更新

#### 更新Prometheus配置

```bash
# 編輯配置檔案
vim docker/prometheus/prometheus.yml

# 重新載入配置
curl -X POST http://localhost:9090/-/reload

# 驗證配置
curl http://localhost:9090/api/v1/targets
```

#### 更新告警規則

```bash
# 編輯告警規則
vim docker/prometheus/rules/redteam_alerts.yml

# 重新載入配置
curl -X POST http://localhost:9090/-/reload

# 檢查規則狀態
curl http://localhost:9090/api/v1/rules
```

#### 更新Grafana儀表板

1. 登入Grafana
2. 匯入新的儀表板JSON檔案
3. 或直接編輯現有儀表板
4. 儲存變更

### 備份和恢復

#### 備份監控資料

```bash
# 備份Prometheus資料
docker run --rm -v prometheus_data:/data -v $(pwd):/backup alpine tar czf /backup/prometheus-backup.tar.gz /data

# 備份Grafana資料
docker run --rm -v grafana_data:/data -v $(pwd):/backup alpine tar czf /backup/grafana-backup.tar.gz /data

# 備份配置檔案
tar czf monitoring-config-backup.tar.gz docker/prometheus docker/grafana docker/alertmanager
```

#### 恢復監控資料

```bash
# 恢復Prometheus資料
docker run --rm -v prometheus_data:/data -v $(pwd):/backup alpine tar xzf /backup/prometheus-backup.tar.gz -C /

# 恢復Grafana資料
docker run --rm -v grafana_data:/data -v $(pwd):/backup alpine tar xzf /backup/grafana-backup.tar.gz -C /

# 重啟服務
docker-compose restart prometheus grafana
```

## 效能調優

### Prometheus調優

```yaml
# prometheus.yml
global:
  scrape_interval: 15s  # 根據需要調整
  evaluation_interval: 15s

storage:
  tsdb:
    retention.time: 15d  # 根據磁碟空間調整
    retention.size: 10GB
    wal-compression: true  # 啟用壓縮
```

### Grafana調優

```ini
# grafana.ini
[database]
max_idle_conn = 2
max_open_conn = 0
conn_max_lifetime = 14400

[server]
enable_gzip = true

[alerting]
max_attempts = 3
```

### 系統調優

```bash
# 增加檔案描述符限制
echo "* soft nofile 65536" >> /etc/security/limits.conf
echo "* hard nofile 65536" >> /etc/security/limits.conf

# 調整核心參數
echo "vm.max_map_count=262144" >> /etc/sysctl.conf
sysctl -p
```

## 安全考量

### 存取控制

1. **Grafana認證**: 啟用LDAP或OAuth整合
2. **Prometheus安全**: 使用反向代理和認證
3. **網路隔離**: 使用防火牆限制存取
4. **TLS加密**: 啟用HTTPS

### 資料保護

1. **敏感資料遮罩**: 在日誌和指標中遮罩敏感資訊
2. **資料保留**: 設定適當的資料保留政策
3. **備份加密**: 加密備份檔案
4. **存取日誌**: 記錄所有存取活動

## 聯絡資訊

### 緊急聯絡

- **系統管理員**: admin@company.com
- **安全團隊**: security@company.com
- **運維團隊**: ops@company.com

### 支援資源

- **內部文件**: [內部Wiki連結]
- **Prometheus文件**: https://prometheus.io/docs/
- **Grafana文件**: https://grafana.com/docs/
- **Alertmanager文件**: https://prometheus.io/docs/alerting/latest/alertmanager/

## 附錄

### 常用查詢語句

```promql
# CPU使用率
100 - (avg by(instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)

# 記憶體使用率
(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100

# 磁碟使用率
(1 - (node_filesystem_avail_bytes / node_filesystem_size_bytes)) * 100

# API錯誤率
rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m])

# API 95%回應時間
histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))
```

### 告警範本

```yaml
# 自定義告警規則範本
- alert: CustomAlert
  expr: your_metric > threshold
  for: 5m
  labels:
    severity: warning
    service: your-service
  annotations:
    summary: "自定義告警摘要"
    description: "詳細描述: {{ $value }}"
```