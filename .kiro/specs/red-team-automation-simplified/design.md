# 紅隊自動化系統 - 簡化版設計

## 概述

簡化版紅隊自動化系統採用單體架構設計，專注於核心功能的實現。系統將整合必要的安全工具，提供簡潔的Web介面和自動化工作流程。設計原則：簡單、實用、可靠。

## 架構

### 系統架構圖

```mermaid
graph TB
    UI[Web介面] --> API[FastAPI後端]
    API --> Core[核心引擎]
    
    Core --> Recon[偵察模組]
    Core --> Vuln[漏洞掃描模組] 
    Core --> Attack[攻擊測試模組]
    Core --> Report[報告生成模組]
    
    Recon --> Nmap[Nmap掃描]
    Vuln --> CVE[CVE資料庫]
    Attack --> Exploit[基本攻擊腳本]
    Report --> HTML[HTML/PDF報告]
    
    Core --> DB[(SQLite資料庫)]
    Core --> Files[檔案儲存]
```

### 技術棧

- **後端**: Python + FastAPI
- **前端**: HTML + JavaScript (無框架)
- **資料庫**: SQLite (簡單檔案資料庫)
- **工具整合**: Nmap, Python-nmap, CVE API
- **部署**: Docker + Docker Compose

## 元件與介面

### 核心元件

#### 1. 主要應用程式
```python
# main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import uvicorn

app = FastAPI(title="Red Team Automation - Simplified")

# 靜態檔案服務
app.mount("/static", StaticFiles(directory="static"), name="static")

# API路由
app.include_router(target_router, prefix="/api/targets")
app.include_router(exercise_router, prefix="/api/exercises") 
app.include_router(report_router, prefix="/api/reports")
```

#### 2. 核心引擎
```python
class RedTeamEngine:
    def __init__(self):
        self.db = SQLiteDatabase()
        self.recon_module = ReconModule()
        self.vuln_module = VulnModule()
        self.attack_module = AttackModule()
        self.report_module = ReportModule()
    
    def run_exercise(self, target_config: dict) -> str:
        """執行完整的紅隊演練"""
        exercise_id = self.create_exercise(target_config)
        
        # 1. 偵察階段
        recon_results = self.recon_module.scan(target_config)
        
        # 2. 漏洞掃描
        vuln_results = self.vuln_module.scan(recon_results)
        
        # 3. 攻擊測試
        attack_results = self.attack_module.test(vuln_results)
        
        # 4. 生成報告
        report_path = self.report_module.generate(
            exercise_id, recon_results, vuln_results, attack_results
        )
        
        return exercise_id
```

#### 3. 偵察模組
```python
class ReconModule:
    def __init__(self):
        self.nmap_scanner = nmap.PortScanner()
    
    def scan(self, target_config: dict) -> dict:
        """執行目標偵察"""
        target = target_config['target']
        
        # 基本端口掃描
        scan_result = self.nmap_scanner.scan(
            target, 
            '1-1000',  # 掃描常用端口
            '-sV -sC'  # 服務版本檢測
        )
        
        return self.parse_scan_results(scan_result)
```

#### 4. 漏洞掃描模組
```python
class VulnModule:
    def __init__(self):
        self.cve_database = CVEDatabase()
    
    def scan(self, recon_results: dict) -> dict:
        """基於偵察結果檢查漏洞"""
        vulnerabilities = []
        
        for service in recon_results['services']:
            # 查詢已知漏洞
            cves = self.cve_database.search_by_service(
                service['name'], 
                service['version']
            )
            vulnerabilities.extend(cves)
        
        return {'vulnerabilities': vulnerabilities}
```

### API介面設計

#### RESTful API端點
```python
# 目標管理
POST /api/targets          # 創建新目標
GET  /api/targets          # 獲取目標列表
GET  /api/targets/{id}     # 獲取特定目標

# 演練管理  
POST /api/exercises        # 開始新演練
GET  /api/exercises        # 獲取演練列表
GET  /api/exercises/{id}   # 獲取演練狀態

# 報告管理
GET  /api/reports/{id}     # 獲取報告
GET  /api/reports/{id}/pdf # 下載PDF報告
```

## 資料模型

### 資料庫設計 (SQLite)

```sql
-- 目標表
CREATE TABLE targets (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    target TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 演練表
CREATE TABLE exercises (
    id INTEGER PRIMARY KEY,
    target_id INTEGER,
    status TEXT DEFAULT 'running',
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    results TEXT, -- JSON格式儲存結果
    FOREIGN KEY (target_id) REFERENCES targets (id)
);

-- 發現表
CREATE TABLE findings (
    id INTEGER PRIMARY KEY,
    exercise_id INTEGER,
    type TEXT, -- 'vulnerability', 'service', 'exploit'
    severity TEXT, -- 'low', 'medium', 'high', 'critical'
    title TEXT,
    description TEXT,
    recommendation TEXT,
    FOREIGN KEY (exercise_id) REFERENCES exercises (id)
);
```

### 資料結構

```python
# 目標配置
@dataclass
class TargetConfig:
    name: str
    target: str  # IP或域名
    description: str = ""

# 演練結果
@dataclass  
class ExerciseResult:
    exercise_id: str
    target_config: TargetConfig
    recon_results: dict
    vulnerabilities: list
    attack_results: list
    risk_score: float
    recommendations: list
```

## 錯誤處理

### 簡化的錯誤處理策略

```python
class ErrorHandler:
    @staticmethod
    def handle_scan_error(error: Exception) -> dict:
        """處理掃描錯誤"""
        return {
            'status': 'error',
            'message': f'掃描失敗: {str(error)}',
            'suggestion': '請檢查目標是否可達或重試'
        }
    
    @staticmethod
    def handle_network_error(error: Exception) -> dict:
        """處理網路錯誤"""
        return {
            'status': 'error', 
            'message': '網路連接失敗',
            'suggestion': '請檢查網路連接或目標可達性'
        }
```

## 測試策略

### 簡化測試方法

1. **單元測試**: 核心功能模組測試
2. **整合測試**: API端點測試  
3. **手動測試**: Web介面功能測試

```python
# 測試範例
def test_recon_module():
    recon = ReconModule()
    result = recon.scan({'target': '127.0.0.1'})
    assert 'services' in result
    assert isinstance(result['services'], list)
```

## 部署方案

### Docker部署

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

# 安裝nmap
RUN apt-get update && apt-get install -y nmap

COPY . .
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# docker-compose.yml
version: '3.8'
services:
  redteam-app:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./reports:/app/reports
    environment:
      - DATABASE_PATH=/app/data/redteam.db
```

### 一鍵啟動腳本

```bash
#!/bin/bash
# start.sh

echo "🚀 啟動紅隊自動化系統..."

# 檢查Docker
if ! command -v docker &> /dev/null; then
    echo "❌ 請先安裝Docker"
    exit 1
fi

# 啟動服務
docker-compose up -d --build

echo "✅ 系統啟動完成!"
echo "📖 Web介面: http://localhost:8000"
echo "📊 API文件: http://localhost:8000/docs"
```

## 安全考量

### 基本安全措施

1. **輸入驗證**: 所有使用者輸入都進行格式驗證
2. **目標限制**: 僅允許掃描授權的目標
3. **安全掃描**: 避免破壞性操作
4. **日誌記錄**: 記錄所有操作以供審計

```python
def validate_target(target: str) -> bool:
    """驗證目標是否為有效IP或域名"""
    import ipaddress
    import re
    
    # 檢查IP格式
    try:
        ipaddress.ip_address(target)
        return True
    except ValueError:
        pass
    
    # 檢查域名格式
    domain_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
    return bool(re.match(domain_pattern, target))
```

## 使用者介面

### 簡潔的Web介面

```html
<!-- 主頁面 -->
<!DOCTYPE html>
<html>
<head>
    <title>紅隊自動化系統</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .container { max-width: 800px; margin: 0 auto; }
        .form-group { margin: 15px 0; }
        .btn { padding: 10px 20px; background: #007bff; color: white; border: none; border-radius: 5px; }
        .result { margin: 20px 0; padding: 15px; background: #f8f9fa; border-radius: 5px; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 紅隊自動化系統</h1>
        
        <div class="form-group">
            <label>目標 (IP或域名):</label>
            <input type="text" id="target" placeholder="例如: 192.168.1.1 或 example.com">
        </div>
        
        <div class="form-group">
            <button class="btn" onclick="startScan()">開始掃描</button>
        </div>
        
        <div id="results" class="result" style="display:none;">
            <!-- 結果顯示區域 -->
        </div>
    </div>
    
    <script>
        async function startScan() {
            const target = document.getElementById('target').value;
            // 呼叫API開始掃描
            // 顯示結果
        }
    </script>
</body>
</html>
```

這個簡化版本專注於核心功能，避免了過度複雜的架構，更符合實際使用需求。