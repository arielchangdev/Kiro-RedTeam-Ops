#!/usr/bin/env python3
"""
Red Team Automation 應用程式打包工具
自動化創建完整的部署包，包含所有必要檔案和文件
"""

import os
import sys
import json
import shutil
import zipfile
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

class ApplicationPackager:
    def __init__(self, version: str = "1.0.0", output_dir: str = "dist"):
        self.version = version
        self.output_dir = Path(output_dir)
        self.package_name = f"RedTeamAutomation-v{version}"
        self.package_path = self.output_dir / self.package_name
        self.build_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
    def create_package_structure(self):
        """創建打包目錄結構"""
        print(f"🏗️  創建打包目錄: {self.package_path}")
        
        # 清理並創建輸出目錄
        if self.output_dir.exists():
            shutil.rmtree(self.output_dir)
        self.package_path.mkdir(parents=True, exist_ok=True)
        
        # 創建子目錄
        subdirs = [
            "docs", "scripts", "docker", "templates", 
            "config", "data", "logs", "backups"
        ]
        
        for subdir in subdirs:
            (self.package_path / subdir).mkdir(exist_ok=True)
            
    def copy_core_files(self):
        """複製核心系統檔案"""
        print("📁 複製核心系統檔案...")
        
        core_files = [
            "docker-compose.yml",
            "docker-compose.prod.yml", 
            "docker-compose.dev.yml",
            "docker-compose.test.yml",
            "docker-compose.minimal.yml",
            "docker-compose.optimized.yml",
            "Dockerfile",
            "Dockerfile.prod",
            "main.py",
            "pyproject.toml",
            "requirements.txt",
            ".env.example",
            ".dockerignore",
            "README.md",
            "README-TESTING.md"
        ]
        
        copied_files = []
        for file in core_files:
            if Path(file).exists():
                shutil.copy2(file, self.package_path)
                copied_files.append(file)
                print(f"  ✅ {file}")
            else:
                print(f"  ⚠️  {file} (檔案不存在)")
                
        return copied_files
        
    def copy_directories(self, include_source: bool = False):
        """複製必要目錄"""
        print("📂 複製系統目錄...")
        
        # 基本目錄
        basic_dirs = [
            "deploy", "scripts", "docker", "templates", 
            "config", "data", "docs"
        ]
        
        # 原始碼目錄（可選）
        source_dirs = ["src", "tests", "frontend", "examples"]
        
        dirs_to_copy = basic_dirs
        if include_source:
            dirs_to_copy.extend(source_dirs)
            
        copied_dirs = []
        for dir_name in dirs_to_copy:
            src_dir = Path(dir_name)
            if src_dir.exists():
                dst_dir = self.package_path / dir_name
                shutil.copytree(src_dir, dst_dir, dirs_exist_ok=True)
                copied_dirs.append(dir_name)
                print(f"  ✅ {dir_name}/")
            else:
                print(f"  ⚠️  {dir_name}/ (目錄不存在)")
                
        return copied_dirs
        
    def create_startup_scripts(self):
        """創建啟動腳本"""
        print("🚀 創建啟動腳本...")
        
        # Windows 啟動腳本
        windows_script = f'''@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                Red Team Automation 系統                      ║
echo ║                     快速啟動程式                             ║
echo ║                     版本 {self.version}                              ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🚀 正在啟動 Red Team Automation 系統...
echo.

REM 檢查 PowerShell 執行原則
powershell -Command "if ((Get-ExecutionPolicy) -eq 'Restricted') {{ Write-Host '⚙️  設定 PowerShell 執行原則...' -ForegroundColor Yellow; Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force }}"

REM 執行安裝程式
echo 📦 執行系統安裝程式...
powershell -ExecutionPolicy Bypass -File "deploy\\RedTeamAutomation-Installer.ps1"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ 系統啟動成功！
    echo 🌐 請開啟瀏覽器訪問: http://localhost:8000/docs
    echo.
) else (
    echo.
    echo ❌ 系統啟動失敗，請檢查錯誤訊息
    echo.
)

pause
'''
        
        with open(self.package_path / "啟動系統.bat", "w", encoding="utf-8") as f:
            f.write(windows_script)
            
        # Linux/macOS 啟動腳本
        linux_script = f'''#!/bin/bash

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║                Red Team Automation 系統                      ║"
echo "║                     快速啟動程式                             ║"
echo "║                     版本 {self.version}                              ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

echo "🚀 正在啟動 Red Team Automation 系統..."
echo ""

# 設定執行權限
chmod +x deploy/RedTeamAutomation-Installer.sh

# 執行安裝程式
echo "📦 執行系統安裝程式..."
./deploy/RedTeamAutomation-Installer.sh

if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 系統啟動成功！"
    echo "🌐 請開啟瀏覽器訪問: http://localhost:8000/docs"
    echo ""
else
    echo ""
    echo "❌ 系統啟動失敗，請檢查錯誤訊息"
    echo ""
fi

echo "按任意鍵繼續..."
read -n 1
'''
        
        linux_script_path = self.package_path / "啟動系統.sh"
        with open(linux_script_path, "w", encoding="utf-8") as f:
            f.write(linux_script)
        os.chmod(linux_script_path, 0o755)
        
        print("  ✅ 啟動系統.bat")
        print("  ✅ 啟動系統.sh")
        
    def create_version_info(self):
        """創建版本資訊檔案"""
        print("📋 創建版本資訊...")
        
        version_info = {
            "version": self.version,
            "buildDate": self.build_date,
            "packageName": self.package_name,
            "components": {
                "api": "FastAPI 0.104.1",
                "database": "MongoDB 7.0",
                "cache": "Redis 7.2",
                "monitoring": "Grafana 10.1.0 + Prometheus 2.47.0",
                "frontend": "React 18.2.0",
                "containerization": "Docker 24.0+"
            },
            "requirements": {
                "memory": "8GB RAM (建議 16GB+)",
                "disk": "20GB 可用空間 (建議 50GB+)",
                "network": "穩定的網際網路連線",
                "os": [
                    "Windows 10/11",
                    "Windows Server 2019/2022", 
                    "Ubuntu 20.04+",
                    "CentOS 8+",
                    "RHEL 8+",
                    "macOS 10.15+"
                ]
            },
            "features": [
                "自動化紅隊演練",
                "漏洞掃描和評估",
                "攻擊路徑分析",
                "即時監控和告警",
                "詳細報告生成",
                "多環境部署支援",
                "一鍵安裝部署",
                "完整備份恢復"
            ],
            "ports": {
                "api": 8000,
                "frontend": 3000,
                "grafana": 3000,
                "prometheus": 9090,
                "mongodb": 27017,
                "redis": 6379,
                "mongodb_express": 8081
            }
        }
        
        with open(self.package_path / "version.json", "w", encoding="utf-8") as f:
            json.dump(version_info, f, indent=2, ensure_ascii=False)
            
        print("  ✅ version.json")
        
    def create_quick_guide(self):
        """創建快速指南"""
        print("📖 創建快速指南...")
        
        quick_guide = f'''# Red Team Automation 系統 - 快速指南

## 🚀 快速啟動

### Windows 用戶
1. 雙擊 `啟動系統.bat`
2. 等待安裝完成（約 5-10 分鐘）
3. 開啟瀏覽器訪問 http://localhost:8000/docs

### Linux/macOS 用戶
1. 執行 `./啟動系統.sh`
2. 等待安裝完成（約 5-10 分鐘）
3. 開啟瀏覽器訪問 http://localhost:8000/docs

## 📋 系統需求

### 硬體需求
- **記憶體**: 8GB RAM (建議 16GB+)
- **磁碟**: 20GB 可用空間 (建議 50GB+)
- **網路**: 穩定的網際網路連線

### 軟體需求
- Docker Desktop (Windows/macOS) 或 Docker Engine (Linux)
- Docker Compose v2.0+

## 🌐 系統存取點

| 服務 | 網址 | 帳號/密碼 | 說明 |
|------|------|-----------|------|
| **🔗 API 文件** | http://localhost:8000/docs | 無需認證 | Swagger API 文件 |
| **🎯 Web 介面** | http://localhost:8000 | admin/admin123 | 主要操作介面 |
| **📊 Grafana 監控** | http://localhost:3000 | admin/admin123 | 系統監控儀表板 |
| **🗄️ MongoDB 管理** | http://localhost:8081 | admin/admin123 | 資料庫管理介面 |
| **📈 Prometheus** | http://localhost:9090 | 無需認證 | 指標收集系統 |

## 🎯 主要功能

### 1. 偵察模組
- **被動偵察**: OSINT 資訊收集
- **主動偵察**: 網路掃描和服務探測
- **社交工程**: 目標資訊分析

### 2. 漏洞掃描
- **網路掃描**: 端口和服務掃描
- **漏洞評估**: 已知漏洞檢測
- **風險評估**: 漏洞風險分析

### 3. 攻擊執行
- **攻擊選擇**: 自動化攻擊路徑選擇
- **權限提升**: 系統權限獲取
- **橫向移動**: 網路內部滲透

### 4. 報告生成
- **技術報告**: 詳細技術分析
- **執行摘要**: 高層管理報告
- **修復建議**: 安全改善建議

## 🔧 基本操作

### 啟動系統
```bash
# Windows
啟動系統.bat

# Linux/macOS
./啟動系統.sh
```

### 停止系統
```bash
docker-compose down
```

### 查看系統狀態
```bash
docker-compose ps
```

### 查看日誌
```bash
# 查看所有服務日誌
docker-compose logs -f

# 查看特定服務日誌
docker-compose logs -f redteam-api
```

## 🧪 快速測試

### 1. API 測試
1. 開啟 http://localhost:8000/docs
2. 測試 `/api/v1/health` 端點
3. 查看 API 文件和測試介面

### 2. 功能測試
1. 登入系統 (admin/admin123)
2. 創建測試目標
3. 執行基本掃描
4. 查看結果報告

### 3. 監控測試
1. 開啟 Grafana (http://localhost:3000)
2. 查看系統監控儀表板
3. 檢查系統指標和告警

## 🔒 安全注意事項

### 生產環境部署
1. **變更預設密碼**
2. **設定防火牆規則**
3. **啟用 HTTPS**
4. **定期更新系統**

### 使用限制
- 僅用於授權的安全測試
- 遵守相關法律法規
- 不得用於惡意攻擊

## 🛠️ 故障排除

### 常見問題

1. **Docker 無法啟動**
   - 檢查 Docker 服務狀態
   - 確認系統資源充足
   - 重新啟動 Docker 服務

2. **連接埠衝突**
   - 檢查連接埠使用情況
   - 修改 docker-compose.yml 中的連接埠設定

3. **記憶體不足**
   - 關閉不必要的應用程式
   - 增加系統記憶體
   - 調整 Docker 資源限制

### 獲取協助
- 查看 `docs/` 目錄中的詳細文件
- 檢查系統日誌檔案
- 聯繫技術支援團隊

## 📞 技術支援

如需協助，請：
1. 查看完整文件 (`docs/` 目錄)
2. 檢查系統日誌
3. 聯繫技術支援

---

**版本**: {self.version}  
**建立日期**: {self.build_date.split()[0]}  
**支援**: Red Team Automation 開發團隊

🎉 **開始使用 Red Team Automation 系統！**
'''
        
        with open(self.package_path / "快速指南.md", "w", encoding="utf-8") as f:
            f.write(quick_guide)
            
        print("  ✅ 快速指南.md")
        
    def create_installation_checklist(self):
        """創建安裝檢查清單"""
        print("📝 創建安裝檢查清單...")
        
        checklist = f'''# Red Team Automation 安裝檢查清單

## 安裝前檢查

### 系統需求確認
- [ ] 記憶體: 8GB+ RAM 可用
- [ ] 磁碟: 20GB+ 可用空間
- [ ] 網路: 穩定的網際網路連線
- [ ] 作業系統: Windows 10+/Ubuntu 20.04+/macOS 10.15+

### 軟體需求確認
- [ ] Docker Desktop 已安裝並運行
- [ ] Docker Compose v2.0+ 已安裝
- [ ] PowerShell 5.0+ (Windows)
- [ ] Bash shell (Linux/macOS)

### 網路需求確認
- [ ] 連接埠 8000 可用 (API 服務)
- [ ] 連接埠 3000 可用 (Grafana)
- [ ] 連接埠 9090 可用 (Prometheus)
- [ ] 連接埠 27017 可用 (MongoDB)
- [ ] 連接埠 6379 可用 (Redis)

## 安裝過程檢查

### 自動安裝步驟
- [ ] 執行啟動腳本
- [ ] 系統需求檢查通過
- [ ] Docker 映像檔下載完成
- [ ] 容器服務啟動成功
- [ ] 資料庫初始化完成
- [ ] 系統健康檢查通過

### 手動驗證步驟
- [ ] API 服務回應正常: http://localhost:8000/health
- [ ] Swagger 文件可存取: http://localhost:8000/docs
- [ ] Grafana 可登入: http://localhost:3000 (admin/admin123)
- [ ] MongoDB Express 可存取: http://localhost:8081
- [ ] 所有 Docker 容器運行正常: `docker-compose ps`

## 安裝後設定

### 安全設定
- [ ] 變更預設管理員密碼
- [ ] 設定防火牆規則
- [ ] 檢查日誌記錄設定
- [ ] 確認備份策略

### 功能測試
- [ ] 執行基本 API 測試
- [ ] 測試偵察功能
- [ ] 測試漏洞掃描
- [ ] 測試報告生成
- [ ] 驗證監控告警

### 效能調優
- [ ] 檢查系統資源使用
- [ ] 調整容器資源限制
- [ ] 設定日誌輪轉
- [ ] 配置監控閾值

## 故障排除檢查

### 常見問題檢查
- [ ] Docker 服務運行正常
- [ ] 所有容器狀態健康
- [ ] 網路連接正常
- [ ] 磁碟空間充足
- [ ] 記憶體使用正常

### 日誌檢查
- [ ] 應用程式日誌無錯誤
- [ ] 資料庫連接正常
- [ ] 網路通訊正常
- [ ] 監控系統正常

## 完成確認

### 系統就緒確認
- [ ] 所有服務正常運行
- [ ] Web 介面可正常存取
- [ ] API 功能正常
- [ ] 監控系統正常
- [ ] 備份機制正常

### 使用者培訓
- [ ] 管理員培訓完成
- [ ] 操作手冊已提供
- [ ] 緊急聯絡方式已建立
- [ ] 維護計劃已制定

---

**安裝日期**: _______________  
**安裝人員**: _______________  
**驗證人員**: _______________  
**版本**: {self.version}

✅ **安裝完成確認**

管理員簽名: _______________  
日期: _______________
'''
        
        with open(self.package_path / "安裝檢查清單.md", "w", encoding="utf-8") as f:
            f.write(checklist)
            
        print("  ✅ 安裝檢查清單.md")
        
    def create_deployment_configs(self):
        """創建部署配置檔案"""
        print("⚙️  創建部署配置檔案...")
        
        # 創建生產環境配置
        prod_env = '''# Red Team Automation 生產環境配置

# 應用程式設定
DEBUG=false
ENVIRONMENT=production
LOG_LEVEL=INFO
SECRET_KEY=change-this-in-production
JWT_SECRET_KEY=change-this-jwt-secret-in-production

# 資料庫設定
MONGODB_URL=mongodb://mongodb:27017/redteam_automation
MONGODB_USERNAME=admin
MONGODB_PASSWORD=change-this-password
REDIS_URL=redis://redis:6379
REDIS_PASSWORD=change-this-redis-password

# API 設定
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=4

# 監控設定
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3000
GRAFANA_ADMIN_PASSWORD=change-this-grafana-password

# 安全設定
CORS_ORIGINS=["http://localhost:3000", "http://localhost:8000"]
ALLOWED_HOSTS=["localhost", "127.0.0.1"]

# 日誌設定
LOG_FILE_PATH=/app/logs/app.log
LOG_MAX_SIZE=100MB
LOG_BACKUP_COUNT=5

# 備份設定
BACKUP_ENABLED=true
BACKUP_SCHEDULE=0 2 * * *
BACKUP_RETENTION_DAYS=30
'''
        
        with open(self.package_path / ".env.production", "w", encoding="utf-8") as f:
            f.write(prod_env)
            
        # 創建開發環境配置
        dev_env = '''# Red Team Automation 開發環境配置

# 應用程式設定
DEBUG=true
ENVIRONMENT=development
LOG_LEVEL=DEBUG
SECRET_KEY=dev-secret-key
JWT_SECRET_KEY=dev-jwt-secret-key

# 資料庫設定
MONGODB_URL=mongodb://mongodb:27017/redteam_automation_dev
MONGODB_USERNAME=admin
MONGODB_PASSWORD=admin123
REDIS_URL=redis://redis:6379

# API 設定
API_HOST=0.0.0.0
API_PORT=8000
API_WORKERS=1

# 監控設定
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_URL=http://grafana:3000
GRAFANA_ADMIN_PASSWORD=admin123

# 安全設定
CORS_ORIGINS=["*"]
ALLOWED_HOSTS=["*"]

# 日誌設定
LOG_FILE_PATH=/app/logs/app.log
LOG_MAX_SIZE=50MB
LOG_BACKUP_COUNT=3

# 備份設定
BACKUP_ENABLED=false
'''
        
        with open(self.package_path / ".env.development", "w", encoding="utf-8") as f:
            f.write(dev_env)
            
        print("  ✅ .env.production")
        print("  ✅ .env.development")
        
    def create_zip_archive(self):
        """創建壓縮檔案"""
        print("📦 創建壓縮檔案...")
        
        zip_path = self.output_dir / f"{self.package_name}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(self.package_path):
                for file in files:
                    file_path = Path(root) / file
                    arc_path = file_path.relative_to(self.package_path)
                    zipf.write(file_path, arc_path)
                    
        # 計算檔案大小
        zip_size = zip_path.stat().st_size
        zip_size_mb = round(zip_size / (1024 * 1024), 2)
        
        print(f"  ✅ {zip_path.name} ({zip_size_mb} MB)")
        return zip_path, zip_size_mb
        
    def generate_package_manifest(self):
        """生成打包清單"""
        print("📋 生成打包清單...")
        
        manifest = {
            "packageInfo": {
                "name": self.package_name,
                "version": self.version,
                "buildDate": self.build_date,
                "packageType": "complete"
            },
            "contents": {
                "coreFiles": [],
                "directories": [],
                "scripts": [],
                "documentation": []
            },
            "checksums": {},
            "requirements": {
                "docker": "24.0+",
                "dockerCompose": "2.0+",
                "memory": "8GB+",
                "disk": "20GB+"
            }
        }
        
        # 掃描打包內容
        for item in self.package_path.iterdir():
            if item.is_file():
                if item.suffix in ['.bat', '.sh', '.ps1']:
                    manifest["contents"]["scripts"].append(item.name)
                elif item.suffix in ['.md', '.txt', '.json']:
                    manifest["contents"]["documentation"].append(item.name)
                else:
                    manifest["contents"]["coreFiles"].append(item.name)
            elif item.is_dir():
                manifest["contents"]["directories"].append(item.name)
                
        with open(self.package_path / "MANIFEST.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
            
        print("  ✅ MANIFEST.json")
        
    def create_package(self, include_source: bool = False, create_zip: bool = True):
        """創建完整的部署包"""
        print(f"🎯 開始創建 Red Team Automation 部署包 v{self.version}")
        print("=" * 60)
        
        try:
            # 1. 創建目錄結構
            self.create_package_structure()
            
            # 2. 複製核心檔案
            copied_files = self.copy_core_files()
            
            # 3. 複製目錄
            copied_dirs = self.copy_directories(include_source)
            
            # 4. 創建啟動腳本
            self.create_startup_scripts()
            
            # 5. 創建版本資訊
            self.create_version_info()
            
            # 6. 創建快速指南
            self.create_quick_guide()
            
            # 7. 創建安裝檢查清單
            self.create_installation_checklist()
            
            # 8. 創建部署配置
            self.create_deployment_configs()
            
            # 9. 生成打包清單
            self.generate_package_manifest()
            
            # 10. 創建壓縮檔案
            zip_info = None
            if create_zip:
                zip_info = self.create_zip_archive()
            
            # 計算打包大小
            package_size = sum(f.stat().st_size for f in self.package_path.rglob('*') if f.is_file())
            package_size_mb = round(package_size / (1024 * 1024), 2)
            
            print("\n" + "=" * 60)
            print("🎉 部署包創建完成！")
            print("=" * 60)
            print(f"📦 包名稱: {self.package_name}")
            print(f"📍 位置: {self.package_path}")
            print(f"📏 大小: {package_size_mb} MB")
            print(f"📅 建立時間: {self.build_date}")
            
            if zip_info:
                print(f"🗜️  壓縮檔: {zip_info[0].name} ({zip_info[1]} MB)")
            
            print(f"\n📁 包含內容:")
            print(f"  • 核心檔案: {len(copied_files)} 個")
            print(f"  • 系統目錄: {len(copied_dirs)} 個")
            print(f"  • 啟動腳本: Windows + Linux/macOS")
            print(f"  • 完整文件: 快速指南、安裝清單、操作手冊")
            print(f"  • 配置檔案: 生產和開發環境")
            
            if include_source:
                print(f"  • 原始碼: 包含完整原始碼")
            
            print(f"\n🚀 使用方式:")
            print(f"  1. 解壓縮到目標系統")
            print(f"  2. 執行 '啟動系統.bat' (Windows) 或 './啟動系統.sh' (Linux/macOS)")
            print(f"  3. 等待安裝完成")
            print(f"  4. 開啟瀏覽器訪問 http://localhost:8000/docs")
            
            print(f"\n✅ 部署包已準備就緒，可以分發給客戶！")
            
            return {
                "success": True,
                "package_path": str(self.package_path),
                "package_size_mb": package_size_mb,
                "zip_path": str(zip_info[0]) if zip_info else None,
                "zip_size_mb": zip_info[1] if zip_info else None
            }
            
        except Exception as e:
            print(f"\n❌ 打包過程中發生錯誤: {e}")
            return {"success": False, "error": str(e)}

def main():
    parser = argparse.ArgumentParser(description="Red Team Automation 應用程式打包工具")
    parser.add_argument("--version", "-v", default="1.0.0", help="版本號 (預設: 1.0.0)")
    parser.add_argument("--output", "-o", default="dist", help="輸出目錄 (預設: dist)")
    parser.add_argument("--include-source", "-s", action="store_true", help="包含原始碼")
    parser.add_argument("--no-zip", action="store_true", help="不創建壓縮檔案")
    
    args = parser.parse_args()
    
    packager = ApplicationPackager(args.version, args.output)
    result = packager.create_package(
        include_source=args.include_source,
        create_zip=not args.no_zip
    )
    
    sys.exit(0 if result["success"] else 1)

if __name__ == "__main__":
    main()