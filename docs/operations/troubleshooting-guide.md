# 紅隊自動化平台 - 故障排除指南

## 概述

本指南提供紅隊自動化平台常見問題的診斷和解決方案，幫助運維人員快速定位和修復系統問題。

## 故障排除流程

### 1. 問題識別
- 收集告警資訊
- 檢查系統狀態
- 分析日誌檔案
- 確認問題範圍

### 2. 初步診斷
- 檢查服務狀態
- 檢查資源使用
- 檢查網路連接
- 檢查配置檔案

### 3. 深入分析
- 分析效能指標
- 檢查資料庫狀態
- 分析應用程式日誌
- 檢查系統日誌

### 4. 問題修復
- 執行修復措施
- 驗證修復結果
- 監控系統穩定性
- 記錄解決方案

## 常見問題分類

### A. 服務可用性問題

#### A1. API服務無法存取

**症狀**:
- HTTP 502/503錯誤
- 連接超時
- 服務健康檢查失敗

**診斷步驟**:
```bash
# 檢查容器狀態
docker ps | grep redteam-api

# 檢查容器日誌
docker logs redteam-api --tail 100

# 檢查端口監聽
netstat -tlnp | grep 8000

# 檢查健康檢查端點
curl -v http://localhost:8000/api/v1/health
```

**常見原因和解決方案**:

1. **容器停止運行**
   ```bash
   # 重啟容器
   docker restart redteam-api
   
   # 檢查重啟原因
   docker logs redteam-api --since 1h
   ```

2. **記憶體不足導致OOM**
   ```bash
   # 檢查記憶體使用
   docker stats redteam-api --no-stream
   
   # 增加記憶體限制
   # 在docker-compose.yml中添加:
   # deploy:
   #   resources:
   #     limits:
   #       memory: 2G
   ```

3. **資料庫連接失敗**
   ```bash
   # 檢查MongoDB狀態
   docker exec mongodb mongosh --eval "db.adminCommand('ping')"
   
   # 檢查Redis狀態
   docker exec redis redis-cli ping
   ```

#### A2. 資料庫服務問題

**MongoDB問題**:

**症狀**:
- 連接被拒絕
- 查詢超時
- 資料不一致

**診斷步驟**:
```bash
# 檢查MongoDB狀態
docker exec mongodb mongosh --eval "db.runCommand({serverStatus: 1})"

# 檢查資料庫連接
docker exec mongodb mongosh --eval "db.adminCommand('listConnections')"

# 檢查磁碟空間
docker exec mongodb df -h

# 檢查日誌
docker logs mongodb --tail 100
```

**解決方案**:

1. **連接數過多**
   ```bash
   # 檢查當前連接數
   docker exec mongodb mongosh --eval "db.serverStatus().connections"
   
   # 調整連接池設定
   # 在應用程式配置中調整max_pool_size
   ```

2. **磁碟空間不足**
   ```bash
   # 清理舊資料
   docker exec mongodb mongosh --eval "
   db.exercises.deleteMany({created_at: {\$lt: new Date(Date.now() - 30*24*60*60*1000)}})
   "
   
   # 壓縮資料庫
   docker exec mongodb mongosh --eval "db.runCommand({compact: 'collection_name'})"
   ```

**Redis問題**:

**症狀**:
- 記憶體使用過高
- 連接超時
- 資料遺失

**診斷步驟**:
```bash
# 檢查Redis資訊
docker exec redis redis-cli info

# 檢查記憶體使用
docker exec redis redis-cli info memory

# 檢查連接數
docker exec redis redis-cli info clients
```

**解決方案**:

1. **記憶體不足**
   ```bash
   # 清理過期鍵
   docker exec redis redis-cli --scan --pattern "*" | xargs docker exec redis redis-cli del
   
   # 設定記憶體限制
   docker exec redis redis-cli config set maxmemory 512mb
   docker exec redis redis-cli config set maxmemory-policy allkeys-lru
   ```

### B. 效能問題

#### B1. API回應時間過長

**症狀**:
- 回應時間 > 500ms
- 請求排隊
- 超時錯誤

**診斷步驟**:
```bash
# 檢查API效能指標
curl http://localhost:8000/api/v1/monitoring/performance

# 檢查系統負載
top
htop

# 檢查資料庫查詢效能
docker exec mongodb mongosh --eval "db.setProfilingLevel(2)"
```

**解決方案**:

1. **資料庫查詢最佳化**
   ```bash
   # 檢查慢查詢
   docker exec mongodb mongosh --eval "db.system.profile.find().sort({ts: -1}).limit(5)"
   
   # 添加索引
   docker exec mongodb mongosh --eval "db.exercises.createIndex({created_at: -1})"
   ```

2. **增加資源配置**
   ```yaml
   # docker-compose.yml
   redteam-api:
     deploy:
       resources:
         limits:
           cpus: '2.0'
           memory: 4G
   ```

#### B2. 高CPU使用率

**症狀**:
- CPU使用率 > 80%
- 系統回應緩慢
- 負載平均值過高

**診斷步驟**:
```bash
# 檢查CPU使用情況
top -p $(pgrep -f "python.*main.py")

# 檢查進程CPU使用
ps aux --sort=-%cpu | head -10

# 檢查系統負載
uptime
```

**解決方案**:

1. **最佳化應用程式**
   ```python
   # 使用異步處理
   import asyncio
   
   # 添加快取
   from functools import lru_cache
   
   @lru_cache(maxsize=128)
   def expensive_function():
       pass
   ```

2. **水平擴展**
   ```yaml
   # docker-compose.yml
   redteam-api:
     deploy:
       replicas: 3
   ```

#### B3. 記憶體洩漏

**症狀**:
- 記憶體使用持續增長
- OOM錯誤
- 系統變慢

**診斷步驟**:
```bash
# 檢查記憶體使用趨勢
docker stats redteam-api --no-stream

# 檢查Python記憶體使用
docker exec redteam-api python -c "
import psutil
import os
process = psutil.Process(os.getpid())
print(f'Memory: {process.memory_info().rss / 1024 / 1024:.2f} MB')
"
```

**解決方案**:

1. **記憶體分析**
   ```python
   # 使用memory_profiler
   from memory_profiler import profile
   
   @profile
   def function_to_profile():
       pass
   ```

2. **定期重啟**
   ```bash
   # 設定定期重啟
   # 在crontab中添加:
   # 0 2 * * * docker restart redteam-api
   ```

### C. 網路問題

#### C1. 服務間通訊失敗

**症狀**:
- 連接被拒絕
- DNS解析失敗
- 網路超時

**診斷步驟**:
```bash
# 檢查容器網路
docker network ls
docker network inspect redteam-network

# 檢查服務發現
docker exec redteam-api nslookup mongodb
docker exec redteam-api ping mongodb

# 檢查端口連通性
docker exec redteam-api telnet mongodb 27017
```

**解決方案**:

1. **網路配置問題**
   ```bash
   # 重建網路
   docker network rm redteam-network
   docker-compose up -d
   ```

2. **防火牆問題**
   ```bash
   # 檢查防火牆規則
   iptables -L
   
   # 允許Docker網路
   iptables -A INPUT -i docker0 -j ACCEPT
   ```

#### C2. 外部API存取問題

**症狀**:
- 外部服務無法存取
- SSL證書錯誤
- 代理設定問題

**診斷步驟**:
```bash
# 檢查外部連接
curl -v https://api.external-service.com

# 檢查DNS解析
nslookup api.external-service.com

# 檢查代理設定
echo $HTTP_PROXY
echo $HTTPS_PROXY
```

**解決方案**:

1. **代理配置**
   ```bash
   # 設定代理環境變數
   export HTTP_PROXY=http://proxy.company.com:8080
   export HTTPS_PROXY=http://proxy.company.com:8080
   ```

2. **SSL證書問題**
   ```bash
   # 更新CA證書
   apt-get update && apt-get install -y ca-certificates
   ```

### D. 資料問題

#### D1. 資料不一致

**症狀**:
- 查詢結果不正確
- 資料遺失
- 重複資料

**診斷步驟**:
```bash
# 檢查資料完整性
docker exec mongodb mongosh --eval "
db.exercises.aggregate([
  {\$group: {_id: null, count: {\$sum: 1}}}
])
"

# 檢查索引狀態
docker exec mongodb mongosh --eval "db.exercises.getIndexes()"
```

**解決方案**:

1. **資料修復**
   ```bash
   # 重建索引
   docker exec mongodb mongosh --eval "db.exercises.reIndex()"
   
   # 資料驗證
   docker exec mongodb mongosh --eval "db.exercises.validate()"
   ```

2. **從備份恢復**
   ```bash
   # 恢復資料庫
   docker exec mongodb mongorestore --drop /backup/dump
   ```

#### D2. 備份失敗

**症狀**:
- 備份檔案不存在
- 備份檔案損壞
- 備份過程中斷

**診斷步驟**:
```bash
# 檢查備份腳本
cat scripts/backup.sh

# 檢查備份日誌
tail -f logs/backup.log

# 檢查磁碟空間
df -h /backup
```

**解決方案**:

1. **修復備份腳本**
   ```bash
   #!/bin/bash
   # 添加錯誤處理
   set -e
   
   # 檢查磁碟空間
   if [ $(df /backup | tail -1 | awk '{print $4}') -lt 1000000 ]; then
       echo "Insufficient disk space"
       exit 1
   fi
   ```

### E. 安全問題

#### E1. 未授權存取

**症狀**:
- 異常登入嘗試
- 權限錯誤
- 安全告警

**診斷步驟**:
```bash
# 檢查存取日誌
docker logs redteam-api | grep "401\|403"

# 檢查安全事件
curl http://localhost:8000/api/v1/monitoring/alerts

# 檢查使用者活動
docker exec mongodb mongosh --eval "
db.audit_logs.find({action: 'login_failed'}).sort({timestamp: -1}).limit(10)
"
```

**解決方案**:

1. **加強認證**
   ```python
   # 啟用多因子認證
   MFA_ENABLED = True
   
   # 設定密碼複雜度
   PASSWORD_MIN_LENGTH = 12
   ```

2. **IP白名單**
   ```bash
   # 在nginx配置中添加
   allow 192.168.1.0/24;
   deny all;
   ```

#### E2. 資料洩露風險

**症狀**:
- 敏感資料暴露
- 日誌包含敏感資訊
- 不安全的傳輸

**診斷步驟**:
```bash
# 檢查日誌中的敏感資料
grep -r "password\|token\|secret" logs/

# 檢查HTTPS配置
curl -I https://localhost:8000

# 檢查檔案權限
ls -la config/
```

**解決方案**:

1. **資料遮罩**
   ```python
   import re
   
   def mask_sensitive_data(text):
       # 遮罩密碼
       text = re.sub(r'password["\s]*[:=]["\s]*([^"]+)', 'password": "***"', text)
       return text
   ```

2. **加密傳輸**
   ```bash
   # 強制HTTPS
   # 在nginx配置中添加
   return 301 https://$server_name$request_uri;
   ```

## 監控和告警

### 關鍵指標監控

1. **服務可用性**
   - 目標: 99.9%
   - 告警閾值: < 99%

2. **API回應時間**
   - 目標: < 200ms (95%)
   - 告警閾值: > 500ms

3. **錯誤率**
   - 目標: < 1%
   - 告警閾值: > 5%

4. **資源使用率**
   - CPU: < 70%
   - 記憶體: < 80%
   - 磁碟: < 85%

### 告警處理

1. **嚴重告警** (5分鐘內回應)
   - 服務停止
   - 安全事件
   - 資料遺失

2. **警告告警** (30分鐘內回應)
   - 效能下降
   - 資源使用偏高
   - 配置問題

## 預防措施

### 1. 定期維護

```bash
# 每日檢查腳本
#!/bin/bash
echo "=== Daily Health Check ==="
echo "Date: $(date)"

# 檢查服務狀態
docker-compose ps

# 檢查磁碟空間
df -h

# 檢查記憶體使用
free -h

# 檢查系統負載
uptime

# 檢查錯誤日誌
echo "Recent errors:"
docker logs redteam-api --since 24h | grep -i error | tail -5
```

### 2. 容量規劃

```bash
# 容量監控腳本
#!/bin/bash
# 檢查資源使用趨勢
echo "=== Capacity Planning ==="

# CPU使用趨勢
echo "CPU usage trend (last 7 days):"
# 從監控系統獲取資料

# 記憶體使用趨勢
echo "Memory usage trend (last 7 days):"
# 從監控系統獲取資料

# 磁碟使用趨勢
echo "Disk usage trend (last 7 days):"
# 從監控系統獲取資料
```

### 3. 災難恢復準備

```bash
# 災難恢復檢查清單
echo "=== Disaster Recovery Checklist ==="
echo "[ ] 備份檔案完整性檢查"
echo "[ ] 恢復程序測試"
echo "[ ] 緊急聯絡人清單更新"
echo "[ ] 文件和程序更新"
echo "[ ] 備用環境準備"
```

## 工具和資源

### 診斷工具

1. **系統監控**
   - htop, top
   - iostat, iotop
   - netstat, ss
   - tcpdump, wireshark

2. **容器監控**
   - docker stats
   - docker logs
   - docker exec
   - docker inspect

3. **應用程式監控**
   - curl, wget
   - jq (JSON處理)
   - python -m json.tool

### 日誌分析

```bash
# 常用日誌分析命令
# 查找錯誤
grep -i error logs/app.log

# 統計錯誤類型
grep -i error logs/app.log | awk '{print $5}' | sort | uniq -c

# 分析存取模式
awk '{print $1}' logs/access.log | sort | uniq -c | sort -nr

# 查找慢請求
awk '$10 > 1000 {print $0}' logs/access.log
```

### 效能分析

```bash
# 系統效能分析
# CPU分析
top -bn1 | grep "Cpu(s)" | awk '{print $2}' | awk -F'%' '{print $1}'

# 記憶體分析
free | grep Mem | awk '{printf "%.2f%%\n", $3/$2 * 100.0}'

# 磁碟I/O分析
iostat -x 1 5

# 網路分析
iftop -t -s 10
```

## 聯絡和升級

### 升級路徑

1. **Level 1**: 運維工程師
   - 基本問題診斷和修復
   - 常見問題處理

2. **Level 2**: 系統管理員
   - 複雜系統問題
   - 效能調優

3. **Level 3**: 開發團隊
   - 應用程式問題
   - 程式碼修復

4. **Level 4**: 架構師
   - 架構設計問題
   - 重大系統變更

### 緊急聯絡

- **24/7 On-call**: +886-xxx-xxx-xxx
- **系統管理員**: admin@company.com
- **開發團隊**: dev@company.com
- **安全團隊**: security@company.com

### 文件和資源

- **運維手冊**: docs/operations/
- **API文件**: http://localhost:8000/docs
- **監控儀表板**: http://localhost:3000
- **日誌聚合**: http://localhost:5601 (如使用ELK)

## 附錄

### 常用命令速查

```bash
# Docker相關
docker ps                           # 查看運行中的容器
docker logs <container>             # 查看容器日誌
docker exec -it <container> bash    # 進入容器
docker stats                        # 查看容器資源使用

# 系統監控
htop                               # 互動式進程監控
iostat -x 1                       # I/O統計
netstat -tlnp                      # 網路連接狀態
df -h                              # 磁碟使用情況

# 服務管理
systemctl status <service>         # 查看服務狀態
systemctl restart <service>        # 重啟服務
journalctl -u <service> -f         # 查看服務日誌

# 網路診斷
ping <host>                        # 連通性測試
telnet <host> <port>               # 端口連通性測試
nslookup <domain>                  # DNS查詢
curl -v <url>                      # HTTP請求測試
```

### 故障排除檢查清單

```
□ 檢查服務狀態
□ 檢查資源使用情況
□ 檢查網路連接
□ 檢查日誌檔案
□ 檢查配置檔案
□ 檢查磁碟空間
□ 檢查權限設定
□ 檢查防火牆規則
□ 檢查DNS解析
□ 檢查時間同步
```