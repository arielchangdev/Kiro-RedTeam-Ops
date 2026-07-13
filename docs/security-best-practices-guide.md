# Red Team Automation 安全最佳實踐指南

## 目錄

1. [安全概述](#安全概述)
2. [存取控制管理](#存取控制管理)
3. [網路安全配置](#網路安全配置)
4. [資料保護策略](#資料保護策略)
5. [容器安全](#容器安全)
6. [監控和審計](#監控和審計)
7. [事件回應程序](#事件回應程序)
8. [合規性要求](#合規性要求)

## 安全概述

Red Team Automation 系統處理敏感的安全評估資料，必須實施嚴格的安全控制措施。本指南提供全面的安全最佳實踐，確保系統符合企業安全標準和法規要求。

### 安全原則
1. **最小權限原則**: 僅授予執行任務所需的最小權限
2. **深度防禦**: 實施多層安全控制
3. **零信任架構**: 驗證所有存取請求
4. **持續監控**: 即時監控安全事件
5. **定期審計**: 定期檢查安全配置和權限

## 存取控制管理

### 使用者帳戶管理

#### 帳戶建立流程
```bash
# 1. 建立新使用者帳戶
python src/services/security/auth_service.py create-user \
  --username "john.doe" \
  --email "john.doe@company.com" \
  --role "analyst" \
  --department "security"

# 2. 設定初始密碼（強制首次登入更改）
python src/services/security/auth_service.py set-temp-password \
  --username "john.doe" \
  --force-change

# 3. 分配適當權限
python src/services/security/rbac_service.py assign-permissions \
  --username "john.doe" \
  --permissions "read_reports,execute_scans"
```

#### 密碼安全政策
```python
# 密碼要求配置
PASSWORD_POLICY = {
    "min_length": 12,
    "require_uppercase": True,
    "require_lowercase": True,
    "require_numbers": True,
    "require_special_chars": True,
    "password_history": 12,
    "max_age_days": 90,
    "lockout_attempts": 5,
    "lockout_duration_minutes": 30
}
```

#### 多因素認證 (MFA)
```bash
# 啟用 MFA
python src/services/security/auth_service.py enable-mfa \
  --username "john.doe" \
  --method "totp"

# 驗證 MFA 設定
python src/services/security/auth_service.py verify-mfa \
  --username "john.doe" \
  --token "123456"
```

### 角色和權限管理

#### 預定義角色
```yaml
roles:
  admin:
    description: "系統管理員"
    permissions:
      - system_admin
      - user_management
      - security_config
      - audit_access
  
  security_analyst:
    description: "安全分析師"
    permissions:
      - execute_scans
      - view_reports
      - manage_targets
  
  viewer:
    description: "唯讀使用者"
    permissions:
      - view_reports
      - view_dashboards
```

#### 權限審計
```bash
# 定期權限審計
python src/services/security/rbac_service.py audit-permissions \
  --output-format json \
  --save-to "audit_reports/permissions_$(date +%Y%m%d).json"

# 檢查過度權限
python src/services/security/rbac_service.py check-excessive-permissions

# 檢查未使用權限
python src/services/security/rbac_service.py check-unused-permissions \
  --days 90
```

### 會話管理

#### 會話安全配置
```python
SESSION_CONFIG = {
    "timeout_minutes": 30,
    "absolute_timeout_hours": 8,
    "secure_cookies": True,
    "httponly_cookies": True,
    "samesite": "Strict",
    "session_rotation": True
}
```

#### 會話監控
```bash
# 監控活躍會話
python src/services/security/auth_service.py list-active-sessions

# 強制登出可疑會話
python src/services/security/auth_service.py terminate-session \
  --session-id "suspicious_session_id"

# 批量登出使用者
python src/services/security/auth_service.py logout-user \
  --username "compromised_user"
```

## 網路安全配置

### 防火牆規則

#### Docker 網路安全
```yaml
# docker-compose.yml 網路配置
networks:
  redteam_internal:
    driver: bridge
    internal: true
  redteam_external:
    driver: bridge

services:
  redteam-api:
    networks:
      - redteam_internal
      - redteam_external
    ports:
      - "127.0.0.1:8000:8000"  # 僅本地存取
```

#### 系統防火牆配置
```bash
# Ubuntu/Debian 防火牆設定
sudo ufw enable
sudo ufw default deny incoming
sudo ufw default allow outgoing

# 允許必要端口
sudo ufw allow from 10.0.0.0/8 to any port 8000
sudo ufw allow from 192.168.0.0/16 to any port 8000

# 拒絕外部直接存取資料庫
sudo ufw deny 27017
sudo ufw deny 6379
```

### SSL/TLS 配置

#### HTTPS 強制執行
```nginx
# nginx SSL 配置
server {
    listen 80;
    server_name redteam.company.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name redteam.company.com;
    
    ssl_certificate /etc/ssl/certs/redteam.crt;
    ssl_certificate_key /etc/ssl/private/redteam.key;
    
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;
    
    add_header Strict-Transport-Security "max-age=63072000" always;
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
}
```

#### 憑證管理
```bash
# 生成自簽憑證（開發環境）
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout docker/nginx/ssl/redteam.key \
  -out docker/nginx/ssl/redteam.crt

# 檢查憑證有效期
openssl x509 -in docker/nginx/ssl/redteam.crt -text -noout | grep "Not After"

# 自動更新 Let's Encrypt 憑證
certbot renew --nginx --quiet
```

## 資料保護策略

### 敏感資料分類

#### 資料分類標準
```python
DATA_CLASSIFICATION = {
    "PUBLIC": {
        "description": "公開資料",
        "examples": ["系統文件", "公開報告"],
        "protection": "基本"
    },
    "INTERNAL": {
        "description": "內部資料",
        "examples": ["配置檔案", "內部報告"],
        "protection": "存取控制"
    },
    "CONFIDENTIAL": {
        "description": "機密資料",
        "examples": ["漏洞資料", "攻擊結果"],
        "protection": "加密 + 存取控制"
    },
    "RESTRICTED": {
        "description": "限制資料",
        "examples": ["認證資訊", "私鑰"],
        "protection": "強加密 + 嚴格存取控制"
    }
}
```

### 資料加密

#### 靜態資料加密
```bash
# 加密敏感配置檔案
python src/core/config/cli.py encrypt-secrets \
  --input .env \
  --output .env.encrypted \
  --key-file encryption.key

# 加密資料庫備份
python src/services/backup/backup_cli.py create \
  --type full \
  --encrypt \
  --key-file backup_encryption.key
```

#### 傳輸中資料加密
```python
# API 通訊加密配置
ENCRYPTION_CONFIG = {
    "api_encryption": {
        "algorithm": "AES-256-GCM",
        "key_rotation_days": 30,
        "enforce_https": True
    },
    "database_encryption": {
        "mongodb_tls": True,
        "redis_tls": True,
        "cert_verification": True
    }
}
```

### 資料遮罩和匿名化

#### 敏感資料遮罩
```python
# 日誌中的敏感資料遮罩
def mask_sensitive_data(log_entry):
    patterns = {
        'password': r'password["\s]*[:=]["\s]*([^"\s,}]+)',
        'api_key': r'api[_-]?key["\s]*[:=]["\s]*([^"\s,}]+)',
        'token': r'token["\s]*[:=]["\s]*([^"\s,}]+)',
        'ip_address': r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b'
    }
    
    for field, pattern in patterns.items():
        log_entry = re.sub(pattern, f'{field}=***MASKED***', log_entry, flags=re.IGNORECASE)
    
    return log_entry
```

## 容器安全

### 容器映像安全

#### 安全掃描
```bash
# 使用 Trivy 掃描容器映像
trivy image redteam-automation:latest

# 使用 Docker Scout 掃描
docker scout cves redteam-automation:latest

# 自動化安全掃描
python scripts/security_scan.py --image redteam-automation:latest --format json
```

#### 基礎映像安全
```dockerfile
# 使用最小化基礎映像
FROM python:3.11-slim-bullseye

# 建立非 root 使用者
RUN groupadd -r redteam && useradd -r -g redteam redteam

# 設定檔案權限
COPY --chown=redteam:redteam . /app
USER redteam

# 移除不必要的套件
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    required-package && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*
```

### 容器運行時安全

#### 安全配置
```yaml
# docker-compose.yml 安全配置
services:
  redteam-api:
    security_opt:
      - no-new-privileges:true
      - apparmor:docker-default
    cap_drop:
      - ALL
    cap_add:
      - NET_BIND_SERVICE
    read_only: true
    tmpfs:
      - /tmp:noexec,nosuid,size=100m
    user: "1000:1000"
```

#### 資源限制
```yaml
services:
  redteam-api:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 512M
    ulimits:
      nproc: 65535
      nofile: 65535
```

## 監控和審計

### 安全事件監控

#### 監控配置
```python
SECURITY_MONITORING = {
    "failed_logins": {
        "threshold": 5,
        "window_minutes": 15,
        "action": "lock_account"
    },
    "privilege_escalation": {
        "monitor": True,
        "alert_immediately": True
    },
    "data_access": {
        "log_all": True,
        "alert_bulk_access": True
    },
    "configuration_changes": {
        "require_approval": True,
        "log_all_changes": True
    }
}
```

#### 即時告警
```bash
# 設定安全告警
python src/core/security/security_alerting.py configure \
  --alert-type failed_login \
  --threshold 5 \
  --window 15 \
  --action lock_account

# 測試告警系統
python src/core/security/security_alerting.py test-alert \
  --type security_breach \
  --severity critical
```

### 審計日誌

#### 審計事件記錄
```python
# 審計事件類型
AUDIT_EVENTS = {
    "authentication": ["login", "logout", "failed_login", "password_change"],
    "authorization": ["permission_granted", "permission_denied", "role_change"],
    "data_access": ["read", "write", "delete", "export"],
    "system_changes": ["config_change", "user_creation", "service_restart"],
    "security": ["security_scan", "vulnerability_found", "incident_response"]
}
```

#### 審計報告生成
```bash
# 生成每日審計報告
python src/core/security/audit_trail.py generate-report \
  --period daily \
  --date $(date +%Y-%m-%d) \
  --format pdf

# 生成合規性報告
python src/core/security/audit_trail.py compliance-report \
  --standard iso27001 \
  --period monthly
```

## 事件回應程序

### 安全事件分類

#### 事件嚴重程度
```python
INCIDENT_SEVERITY = {
    "CRITICAL": {
        "description": "系統遭受攻擊或資料外洩",
        "response_time": "立即 (< 15分鐘)",
        "escalation": "CISO + 法務"
    },
    "HIGH": {
        "description": "安全控制失效或可疑活動",
        "response_time": "1小時內",
        "escalation": "安全團隊主管"
    },
    "MEDIUM": {
        "description": "安全政策違反",
        "response_time": "4小時內",
        "escalation": "安全分析師"
    },
    "LOW": {
        "description": "安全配置問題",
        "response_time": "24小時內",
        "escalation": "系統管理員"
    }
}
```

### 事件回應流程

#### 自動化回應
```bash
# 自動隔離可疑帳戶
python src/core/security/incident_response.py isolate-account \
  --username suspicious_user \
  --reason "Multiple failed login attempts"

# 自動阻止可疑 IP
python src/core/security/incident_response.py block-ip \
  --ip 192.168.1.100 \
  --duration 24h \
  --reason "Brute force attack detected"

# 緊急系統隔離
python src/core/security/incident_response.py emergency-isolation \
  --service redteam-api \
  --reason "Security breach detected"
```

#### 證據收集
```bash
# 收集系統狀態
python src/core/security/forensics.py collect-evidence \
  --type system_state \
  --output evidence_$(date +%Y%m%d_%H%M%S)

# 匯出審計日誌
python src/core/security/audit_trail.py export-logs \
  --start-time "2024-10-25 00:00:00" \
  --end-time "2024-10-25 23:59:59" \
  --format json

# 記憶體轉儲（如需要）
python src/core/security/forensics.py memory-dump \
  --container redteam-api \
  --output memory_dump_$(date +%Y%m%d_%H%M%S)
```

## 合規性要求

### 法規遵循

#### ISO 27001 要求
```yaml
iso27001_controls:
  A.9.1.1: "存取控制政策"
  A.9.2.1: "使用者註冊和註銷"
  A.9.2.2: "使用者存取佈建"
  A.9.4.1: "資訊存取限制"
  A.12.4.1: "事件日誌記錄"
  A.12.4.2: "日誌資訊保護"
  A.12.4.3: "管理員和操作員日誌"
  A.16.1.1: "責任和程序"
```

#### GDPR 合規
```python
GDPR_COMPLIANCE = {
    "data_minimization": True,
    "purpose_limitation": True,
    "storage_limitation": True,
    "accuracy": True,
    "integrity_confidentiality": True,
    "accountability": True,
    "right_to_erasure": True,
    "data_portability": True
}
```

### 合規性檢查

#### 自動合規性驗證
```bash
# 執行 ISO 27001 合規性檢查
python tests/security/test_compliance_verification.py --standard iso27001

# 執行 GDPR 合規性檢查
python tests/security/test_compliance_verification.py --standard gdpr

# 生成合規性報告
python src/core/security/compliance_checker.py generate-report \
  --standards iso27001,gdpr \
  --output compliance_report_$(date +%Y%m%d).pdf
```

## 安全培訓和意識

### 管理員安全培訓

#### 必修課程
1. **系統安全基礎**
   - 威脅模型和攻擊向量
   - 安全控制措施
   - 事件回應程序

2. **技術安全實作**
   - 安全配置管理
   - 日誌分析和監控
   - 漏洞管理

3. **合規性要求**
   - 相關法規和標準
   - 審計準備
   - 文件管理

#### 定期安全演練
```bash
# 模擬安全事件
python scripts/security_drill.py --scenario data_breach

# 災難恢復演練
python scripts/test_disaster_recovery.py --scenario complete_system_failure

# 滲透測試演練
python scripts/penetration_test_simulation.py --target internal
```

---

**重要提醒**: 
- 定期更新此安全指南以反映最新威脅和最佳實踐
- 所有安全配置變更必須經過適當審批
- 定期進行安全評估和滲透測試
- 保持安全意識培訓的持續性

**文件版本**: 1.0  
**最後更新**: 2024年10月  
**下次審查**: 2025年1月