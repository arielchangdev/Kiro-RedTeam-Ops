# Red Team Automation 系統部署指南

## 概述

本指南提供 Red Team Automation 系統的完整部署流程，包括環境準備、系統安裝、配置設定和部署後驗證。適用於開發、測試和生產環境的部署需求。

## 系統需求

### 硬體需求

#### 最小配置
- **CPU**: 4 核心 (2.0 GHz 以上)
- **記憶體**: 8 GB RAM
- **儲存空間**: 50 GB 可用空間
- **網路**: 1 Gbps 網路介面

#### 建議配置
- **CPU**: 8 核心 (2.5 GHz 以上)
- **記憶體**: 16 GB RAM
- **儲存空間**: 200 GB SSD
- **網路**: 10 Gbps 網路介面

#### 生產環境配置
- **CPU**: 16 核心 (3.0 GHz 以上)
- **記憶體**: 32 GB RAM
- **儲存空間**: 500 GB NVMe SSD
- **網路**: 10 Gbps 網路介面
- **備援**: 雙電源供應、RAID 配置

### 軟體需求

#### 作業系統支援
- **Linux**: Ubuntu 20.04+ / CentOS 8+ / RHEL 8+
- **Windows**: Windows Server 2019+ / Windows 10+
- **macOS**: macOS 11+ (僅開發環境)

#### 必要軟體
- **Docker**: 20.10.0 或更新版本
- **Docker Compose**: 2.0.0 或更新版本
- **Python**: 3.9 或更新版本
- **Git**: 2.25 或更新版本

#### 可選軟體
- **Nginx**: 1.18+ (反向代理)
- **Certbot**: SSL 證書管理
- **Fail2ban**: 安全防護
- **Logrotate**: 日誌輪轉

## 環境準備

### 1. 系統更新

#### Ubuntu/Debian
```bash
# 更新套件清單
sudo apt update && sudo apt upgrade -y

# 安裝必要工具
sudo apt install -y curl wget git vim htop net-tools
```

#### CentOS/RHEL
```bash
# 更新系統
sudo yum update -y

# 安裝必要工具
sudo yum install -y curl wget git vim htop net-tools
```

#### Windows
```powershell
# 使用 Chocolatey 安裝工具
Set-ExecutionPolicy Bypass -Scope Process -Force
iex ((New-Object System.Net.WebClient).DownloadString('https://chocolatey.org/install.ps1'))

# 安裝必要軟體
choco install -y git docker-desktop python3
```

### 2. Docker 安裝

#### Linux 自動安裝
```bash
# 使用官方安裝腳本
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 將使用者加入 docker 群組
sudo usermod -aG docker $USER

# 啟動 Docker 服務
sudo systemctl enable docker
sudo systemctl start docker

# 安裝 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### Windows
```powershell
# 下載並安裝 Docker Desktop
# 從 https://www.docker.com/products/docker-desktop 下載
# 安裝後重啟系統
```

### 3. 防火牆配置

#### Ubuntu (UFW)
```bash
# 啟用防火牆
sudo ufw enable

# 允許必要端口
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw allow 8000/tcp    # API 服務
sudo ufw allow 3000/tcp    # Grafana
sudo ufw allow 9090/tcp    # Prometheus

# 檢查狀態
sudo ufw status
```

#### CentOS/RHEL (firewalld)
```bash
# 啟動防火牆
sudo systemctl enable firewalld
sudo systemctl start firewalld

# 允許必要端口
sudo firewall-cmd --permanent --add-port=22/tcp
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=443/tcp
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --permanent --add-port=3000/tcp
sudo firewall-cmd --permanent --add-port=9090/tcp

# 重新載入配置
sudo firewall-cmd --reload
```

## 部署流程

### 1. 取得原始碼

```bash
# 克隆專案
git clone https://github.com/your-org/red-team-automation.git
cd red-team-automation

# 切換到穩定版本
git checkout v1.0.1

# 檢查檔案完整性
ls -la
```

### 2. 環境配置

#### 建立環境變數檔案
```bash
# 複製範例配置
cp .env.example .env

# 編輯配置檔案
vim .env
```

#### 基本環境變數配置
```bash
# 應用程式配置
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=your-super-secret-key-at-least-32-characters-long
LOG_LEVEL=INFO

# 資料庫配置
MONGO_ROOT_USERNAME=admin
MONGO_ROOT_PASSWORD=your_secure_mongodb_password
MONGO_DATABASE=redteam_automation
MONGO_HOST=mongodb
MONGO_PORT=27017

# Redis 配置
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=your_secure_redis_password

# API 配置
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# 監控配置
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
GRAFANA_ADMIN_PASSWORD=your_secure_grafana_password

# 安全配置
JWT_SECRET_KEY=your-jwt-secret-key-at-least-32-characters
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# 郵件配置 (可選)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
```

#### 進階配置選項
```bash
# 效能調優
API_MAX_WORKERS=8
DB_POOL_SIZE=20
REDIS_MAX_CONNECTIONS=50

# 安全設定
CORS_ORIGINS=["https://yourdomain.com"]
RATE_LIMIT_PER_MINUTE=100
SESSION_TIMEOUT=3600

# 備份配置
BACKUP_ENABLED=true
BACKUP_SCHEDULE="0 2 * * *"
BACKUP_RETENTION_DAYS=30
BACKUP_S3_BUCKET=your-backup-bucket

# 監控配置
METRICS_ENABLED=true
ALERTING_ENABLED=true
ALERT_EMAIL=admin@yourdomain.com
```

### 3. 部署選項

#### 選項 A: 快速部署 (建議新手)
```bash
# 使用一鍵部署腳本
chmod +x scripts/one_click_deploy.py
python scripts/one_click_deploy.py

# 或使用批次檔 (Windows)
scripts\one_click_deploy.bat
```

#### 選項 B: 最小化部署
```bash
# 僅部署核心服務
docker-compose -f docker-compose.minimal.yml up -d

# 檢查服務狀態
docker-compose -f docker-compose.minimal.yml ps
```

#### 選項 C: 完整部署
```bash
# 部署所有服務
docker-compose up -d

# 檢查服務狀態
docker-compose ps
```

#### 選項 D: 生產環境部署
```bash
# 使用生產配置
docker-compose -f docker-compose.prod.yml up -d

# 檢查服務狀態
docker-compose -f docker-compose.prod.yml ps
```

### 4. 部署後驗證

#### 自動驗證
```bash
# 執行部署後測試
python scripts/post_deployment_test.py

# 或使用批次檔 (Windows)
scripts\post_deployment_test.bat
```

#### 手動驗證步驟

1. **檢查容器狀態**
```bash
# 檢查所有容器是否正常運行
docker ps

# 檢查容器健康狀態
docker-compose ps
```

2. **測試 API 端點**
```bash
# 健康檢查
curl http://localhost:8000/health

# API 文件
curl http://localhost:8000/docs

# 認證測試
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

3. **測試資料庫連接**
```bash
# MongoDB 連接測試
docker exec mongodb mongosh --eval "db.adminCommand('ping')"

# Redis 連接測試
docker exec redis redis-cli ping
```

4. **測試監控服務**
```bash
# Prometheus 指標
curl http://localhost:9090/metrics

# Grafana 存取
curl http://localhost:3000/api/health
```

## 多環境部署

### 開發環境

#### 特點
- 啟用除錯模式
- 熱重載支援
- 詳細日誌記錄
- 開發工具整合

#### 部署命令
```bash
# 設定開發環境
export ENVIRONMENT=development
export DEBUG=true
export LOG_LEVEL=DEBUG

# 啟動開發環境
docker-compose -f docker-compose.dev.yml up -d

# 啟用程式碼熱重載
docker-compose -f docker-compose.dev.yml -f docker-compose.override.yml up -d
```

### 測試環境

#### 特點
- 模擬生產環境
- 自動化測試整合
- 效能測試支援
- 資料隔離

#### 部署命令
```bash
# 設定測試環境
export ENVIRONMENT=testing
export DEBUG=false
export LOG_LEVEL=INFO

# 啟動測試環境
docker-compose -f docker-compose.test.yml up -d

# 執行整合測試
python -m pytest tests/integration/
```

### 預發布環境

#### 特點
- 生產環境配置
- 真實資料測試
- 使用者驗收測試
- 效能基準測試

#### 部署命令
```bash
# 設定預發布環境
export ENVIRONMENT=staging
export DEBUG=false
export LOG_LEVEL=WARNING

# 啟動預發布環境
docker-compose -f docker-compose.staging.yml up -d
```

### 生產環境

#### 特點
- 高可用性配置
- 安全性強化
- 監控和告警
- 備份和災難恢復

#### 部署命令
```bash
# 設定生產環境
export ENVIRONMENT=production
export DEBUG=false
export LOG_LEVEL=ERROR

# 啟動生產環境
docker-compose -f docker-compose.prod.yml up -d

# 啟用監控
docker-compose -f docker-compose.prod.yml -f docker-compose.monitoring.yml up -d
```

## 高可用性部署

### 負載平衡配置

#### Nginx 配置
```nginx
upstream redteam_api {
    server 127.0.0.1:8001;
    server 127.0.0.1:8002;
    server 127.0.0.1:8003;
}

server {
    listen 80;
    server_name yourdomain.com;
    
    location / {
        proxy_pass http://redteam_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### Docker Swarm 部署
```bash
# 初始化 Swarm
docker swarm init

# 部署堆疊
docker stack deploy -c docker-compose.swarm.yml redteam

# 擴展服務
docker service scale redteam_api=3
```

### 資料庫叢集

#### MongoDB 副本集
```bash
# 配置副本集
docker exec mongodb mongosh --eval "
rs.initiate({
  _id: 'rs0',
  members: [
    {_id: 0, host: 'mongodb-1:27017'},
    {_id: 1, host: 'mongodb-2:27017'},
    {_id: 2, host: 'mongodb-3:27017'}
  ]
})
"
```

#### Redis 叢集
```bash
# 建立 Redis 叢集
docker exec redis-1 redis-cli --cluster create \
  redis-1:6379 redis-2:6379 redis-3:6379 \
  redis-4:6379 redis-5:6379 redis-6:6379 \
  --cluster-replicas 1
```

## SSL/TLS 配置

### Let's Encrypt 證書

#### 自動配置
```bash
# 安裝 Certbot
sudo apt install certbot python3-certbot-nginx

# 取得證書
sudo certbot --nginx -d yourdomain.com

# 自動更新
sudo crontab -e
# 添加: 0 12 * * * /usr/bin/certbot renew --quiet
```

#### 手動配置
```bash
# 生成證書
sudo certbot certonly --standalone -d yourdomain.com

# 配置 Nginx
sudo vim /etc/nginx/sites-available/redteam
```

### 自簽證書 (開發環境)

```bash
# 生成私鑰
openssl genrsa -out server.key 2048

# 生成證書請求
openssl req -new -key server.key -out server.csr

# 生成自簽證書
openssl x509 -req -days 365 -in server.csr -signkey server.key -out server.crt
```

## 監控和日誌

### Prometheus 配置

#### 監控目標配置
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'redteam-api'
    static_configs:
      - targets: ['redteam-api:8000']
    metrics_path: '/metrics'
    
  - job_name: 'mongodb'
    static_configs:
      - targets: ['mongodb-exporter:9216']
      
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

### Grafana 儀表板

#### 匯入預設儀表板
```bash
# 複製儀表板配置
cp docker/grafana/dashboards/*.json /var/lib/grafana/dashboards/

# 重啟 Grafana
docker restart grafana
```

### 日誌聚合

#### ELK Stack 配置
```yaml
# docker-compose.elk.yml
version: '3.8'
services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:7.15.0
    environment:
      - discovery.type=single-node
    ports:
      - "9200:9200"
      
  logstash:
    image: docker.elastic.co/logstash/logstash:7.15.0
    volumes:
      - ./logstash/pipeline:/usr/share/logstash/pipeline
      
  kibana:
    image: docker.elastic.co/kibana/kibana:7.15.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
```

## 備份和災難恢復

### 自動備份配置

#### 資料庫備份
```bash
#!/bin/bash
# backup_database.sh

BACKUP_DIR="/backup/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR

# MongoDB 備份
docker exec mongodb mongodump --out $BACKUP_DIR/mongodb

# Redis 備份
docker exec redis redis-cli BGSAVE
docker cp redis:/data/dump.rdb $BACKUP_DIR/redis/

# 壓縮備份
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

# 上傳到雲端 (可選)
aws s3 cp $BACKUP_DIR.tar.gz s3://your-backup-bucket/
```

#### 配置備份
```bash
#!/bin/bash
# backup_config.sh

CONFIG_BACKUP_DIR="/backup/config/$(date +%Y%m%d)"
mkdir -p $CONFIG_BACKUP_DIR

# 備份配置檔案
cp -r config/ $CONFIG_BACKUP_DIR/
cp .env $CONFIG_BACKUP_DIR/
cp docker-compose*.yml $CONFIG_BACKUP_DIR/

# 壓縮備份
tar -czf $CONFIG_BACKUP_DIR.tar.gz $CONFIG_BACKUP_DIR
```

### 災難恢復程序

#### 快速恢復
```bash
#!/bin/bash
# disaster_recovery.sh

echo "開始災難恢復程序..."

# 停止所有服務
docker-compose down

# 恢復配置
tar -xzf /backup/config/latest.tar.gz -C /

# 恢復資料庫
tar -xzf /backup/database/latest.tar.gz -C /tmp/
docker-compose up -d mongodb redis
sleep 30

# 恢復 MongoDB
docker exec mongodb mongorestore /tmp/mongodb

# 恢復 Redis
docker cp /tmp/redis/dump.rdb redis:/data/
docker restart redis

# 啟動所有服務
docker-compose up -d

echo "災難恢復完成"
```

## 效能調優

### 系統層級調優

#### Linux 核心參數
```bash
# /etc/sysctl.conf
net.core.somaxconn = 65535
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_fin_timeout = 30
net.ipv4.tcp_keepalive_time = 1200
vm.swappiness = 10
vm.dirty_ratio = 15
```

#### 檔案描述符限制
```bash
# /etc/security/limits.conf
* soft nofile 65535
* hard nofile 65535
```

### 應用程式調優

#### Docker 資源限制
```yaml
# docker-compose.yml
services:
  redteam-api:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
```

#### 資料庫調優
```javascript
// MongoDB 配置
db.adminCommand({
  setParameter: 1,
  internalQueryMaxBlockingSortMemoryUsageBytes: 335544320
})

// 建立索引
db.exercises.createIndex({created_at: -1})
db.users.createIndex({email: 1}, {unique: true})
```

## 安全強化

### 系統安全

#### 防火牆規則
```bash
# 只允許必要端口
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.1.0/24 to any port 22
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

#### SSH 強化
```bash
# /etc/ssh/sshd_config
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
Port 2222
MaxAuthTries 3
```

### 應用程式安全

#### 環境變數加密
```bash
# 使用 sops 加密敏感配置
sops -e .env > .env.encrypted

# 部署時解密
sops -d .env.encrypted > .env
```

#### 容器安全
```yaml
# docker-compose.yml
services:
  redteam-api:
    user: "1000:1000"
    read_only: true
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
```

## 故障排除

### 常見部署問題

#### 端口衝突
```bash
# 檢查端口使用情況
sudo netstat -tlnp | grep :8000

# 終止佔用端口的進程
sudo kill -9 $(sudo lsof -t -i:8000)
```

#### 權限問題
```bash
# 修復 Docker 權限
sudo chown -R $USER:$USER /var/run/docker.sock

# 修復檔案權限
sudo chown -R $USER:$USER .
```

#### 記憶體不足
```bash
# 檢查記憶體使用
free -h
docker stats

# 清理 Docker 資源
docker system prune -f
docker volume prune -f
```

### 日誌分析

#### 收集診斷資訊
```bash
#!/bin/bash
# collect_logs.sh

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_DIR="logs_$TIMESTAMP"
mkdir -p $LOG_DIR

# 收集容器日誌
docker-compose logs > $LOG_DIR/docker_logs.txt

# 收集系統資訊
docker ps > $LOG_DIR/containers.txt
docker stats --no-stream > $LOG_DIR/stats.txt
df -h > $LOG_DIR/disk_usage.txt
free -h > $LOG_DIR/memory_usage.txt

# 壓縮日誌
tar -czf $LOG_DIR.tar.gz $LOG_DIR
echo "診斷資訊已收集到 $LOG_DIR.tar.gz"
```

## 維護計劃

### 日常維護

#### 每日檢查清單
```bash
#!/bin/bash
# daily_check.sh

echo "=== 每日系統檢查 $(date) ==="

# 檢查服務狀態
echo "1. 服務狀態檢查"
docker-compose ps

# 檢查系統資源
echo "2. 系統資源檢查"
df -h | grep -E "(/$|/var|/tmp)"
free -h

# 檢查錯誤日誌
echo "3. 錯誤日誌檢查"
docker-compose logs --since 24h | grep -i error | tail -10

# 檢查備份狀態
echo "4. 備份狀態檢查"
ls -la /backup/ | tail -5

echo "=== 檢查完成 ==="
```

#### 週期性維護
```bash
#!/bin/bash
# weekly_maintenance.sh

echo "=== 週期性維護開始 ==="

# 清理 Docker 資源
echo "清理 Docker 資源..."
docker system prune -f

# 更新映像檔
echo "更新 Docker 映像檔..."
docker-compose pull

# 重啟服務
echo "重啟服務..."
docker-compose restart

# 檢查更新
echo "檢查系統更新..."
sudo apt update && sudo apt list --upgradable

echo "=== 週期性維護完成 ==="
```

### 升級程序

#### 應用程式升級
```bash
#!/bin/bash
# upgrade_application.sh

VERSION=$1
if [ -z "$VERSION" ]; then
    echo "使用方式: $0 <version>"
    exit 1
fi

echo "升級到版本 $VERSION"

# 備份當前版本
echo "建立備份..."
./scripts/backup_config.sh

# 下載新版本
echo "下載新版本..."
git fetch --tags
git checkout $VERSION

# 更新配置
echo "更新配置..."
docker-compose pull

# 執行升級
echo "執行升級..."
docker-compose up -d

# 驗證升級
echo "驗證升級..."
python scripts/post_deployment_test.py

echo "升級完成"
```

## 附錄

### 配置範本

#### 生產環境 .env 範本
```bash
# 生產環境配置範本
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=CHANGE_THIS_TO_A_SECURE_32_CHAR_KEY
LOG_LEVEL=WARNING

# 資料庫配置
MONGO_ROOT_USERNAME=admin
MONGO_ROOT_PASSWORD=CHANGE_THIS_PASSWORD
MONGO_DATABASE=redteam_automation
MONGO_HOST=mongodb
MONGO_PORT=27017

# Redis 配置
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=CHANGE_THIS_PASSWORD

# API 配置
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# 安全配置
JWT_SECRET_KEY=CHANGE_THIS_TO_A_SECURE_JWT_KEY
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# 監控配置
PROMETHEUS_PORT=9090
GRAFANA_PORT=3000
GRAFANA_ADMIN_PASSWORD=CHANGE_THIS_PASSWORD

# 郵件配置
SMTP_HOST=smtp.yourdomain.com
SMTP_PORT=587
SMTP_USERNAME=noreply@yourdomain.com
SMTP_PASSWORD=CHANGE_THIS_PASSWORD

# 備份配置
BACKUP_ENABLED=true
BACKUP_SCHEDULE="0 2 * * *"
BACKUP_RETENTION_DAYS=30
```

### 部署檢查清單

#### 部署前檢查
```
□ 系統需求確認
□ 軟體依賴安裝
□ 網路配置完成
□ 防火牆規則設定
□ SSL 證書準備
□ 環境變數配置
□ 備份策略規劃
□ 監控系統準備
```

#### 部署後檢查
```
□ 所有容器正常運行
□ API 端點回應正常
□ 資料庫連接成功
□ 監控系統運作
□ 日誌記錄正常
□ 備份機制測試
□ 安全掃描通過
□ 效能基準測試
```

### 聯絡資訊

- **技術支援**: support@yourdomain.com
- **緊急聯絡**: +886-xxx-xxx-xxx
- **文件更新**: docs@yourdomain.com
- **安全問題**: security@yourdomain.com

---

**注意**: 本指南會定期更新，請確保使用最新版本。如有疑問或建議，請聯絡技術支援團隊。