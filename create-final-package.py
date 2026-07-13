#!/usr/bin/env python3
"""
創建 Red Team Automation 最終打包版本
清理歷史檔案，只保留必要的核心功能
"""

import os
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

def create_final_package():
    print("🎯 創建 Red Team Automation 最終版本...")
    
    # 創建最終版本目錄
    final_dir = Path("RedTeamAutomation-Final")
    if final_dir.exists():
        shutil.rmtree(final_dir)
    final_dir.mkdir()
    
    print("📁 複製核心檔案...")
    
    # 核心檔案
    core_files = [
        "docker-compose.yml",
        "docker-compose.prod.yml",
        "Dockerfile",
        "Dockerfile.prod", 
        "main.py",
        "pyproject.toml",
        "requirements.txt",
        ".env.example",
        ".dockerignore",
        "README.md"
    ]
    
    for file in core_files:
        if Path(file).exists():
            shutil.copy2(file, final_dir)
            print(f"  ✅ {file}")
    
    # 核心目錄
    core_dirs = [
        "src",
        "docker", 
        "scripts",
        "docs",
        "templates",
        "config"
    ]
    
    for dir_name in core_dirs:
        src_dir = Path(dir_name)
        if src_dir.exists():
            dst_dir = final_dir / dir_name
            shutil.copytree(src_dir, dst_dir)
            print(f"  ✅ {dir_name}/")
    
    # 複製 PoC 版本
    poc_src = Path("PoC-RedTeam")
    if poc_src.exists():
        poc_dst = final_dir / "PoC-RedTeam"
        shutil.copytree(poc_src, poc_dst)
        print(f"  ✅ PoC-RedTeam/")
    
    # 創建啟動腳本
    print("🚀 創建啟動腳本...")
    
    # Windows 啟動腳本
    start_bat = final_dir / "START-SYSTEM.bat"
    start_bat.write_text('''@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║                Red Team Automation 系統                      ║
echo ║                     快速啟動程式                             ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 選擇啟動模式:
echo 1. PoC 版本 (推薦 - 快速驗證)
echo 2. 完整版本
echo.
set /p choice="請選擇 (1 或 2): "

if "%choice%"=="1" (
    echo.
    echo 🚀 啟動 PoC 版本...
    cd PoC-RedTeam
    docker-compose -f docker-compose-simple.yml up -d --build
    if %ERRORLEVEL% EQU 0 (
        echo.
        echo ✅ PoC 系統啟動成功！
        echo 🌐 主頁: http://localhost:8000
        echo 📖 API 文件: http://localhost:8000/docs
        echo 📈 Grafana: http://localhost:3000 (admin/admin123)
    )
) else if "%choice%"=="2" (
    echo.
    echo 🚀 啟動完整版本...
    cd ..
    docker-compose up -d
    if %ERRORLEVEL% EQU 0 (
        echo.
        echo ✅ 完整系統啟動成功！
        echo 🌐 主頁: http://localhost:8000
        echo 📖 API 文件: http://localhost:8000/docs
        echo 📈 Grafana: http://localhost:3000
    )
) else (
    echo 無效選擇
)

echo.
pause
''', encoding='utf-8')
    
    # 停止腳本
    stop_bat = final_dir / "STOP-SYSTEM.bat"
    stop_bat.write_text('''@echo off
echo.
echo 🛑 停止 Red Team Automation 系統...
echo.

echo 選擇停止模式:
echo 1. PoC 版本
echo 2. 完整版本
echo.
set /p choice="請選擇 (1 或 2): "

if "%choice%"=="1" (
    cd PoC-RedTeam
    docker-compose -f docker-compose-simple.yml down
) else if "%choice%"=="2" (
    docker-compose down
) else (
    echo 無效選擇
)

echo.
pause
''', encoding='utf-8')
    
    # 創建使用指南
    print("📖 創建使用指南...")
    
    guide = final_dir / "使用指南.md"
    guide.write_text(f'''# Red Team Automation 系統使用指南

## 🎯 快速開始

### 1. 系統需求
- Windows 10/11 或 Linux/macOS
- Docker Desktop
- 8GB+ RAM (建議 16GB+)
- 20GB+ 可用磁碟空間

### 2. 安裝 Docker
下載並安裝 [Docker Desktop](https://www.docker.com/products/docker-desktop)

### 3. 啟動系統

#### 方式一：PoC 版本 (推薦新手)
```bash
# Windows
START-SYSTEM.bat (選擇 1)

# Linux/macOS
cd PoC-RedTeam
docker-compose -f docker-compose-simple.yml up -d --build
```

#### 方式二：完整版本
```bash
# Windows  
START-SYSTEM.bat (選擇 2)

# Linux/macOS
docker-compose up -d
```

## 🌐 系統存取

### PoC 版本
- **主頁**: http://localhost:8000
- **API 文件**: http://localhost:8000/docs
- **健康檢查**: http://localhost:8000/health
- **功能測試**: http://localhost:8000/api/v1/test
- **Grafana**: http://localhost:3000 (admin/admin123)

### 完整版本
- **API 文件**: http://localhost:8000/docs
- **Grafana 監控**: http://localhost:3000
- **MongoDB 管理**: http://localhost:8081
- **Prometheus**: http://localhost:9090

## 🧪 功能測試

1. 開啟 http://localhost:8000
2. 點擊 "功能測試" 連結
3. 檢查所有測試是否通過

## 🛑 停止系統

```bash
# Windows
STOP-SYSTEM.bat

# Linux/macOS (PoC)
cd PoC-RedTeam
docker-compose -f docker-compose-simple.yml down

# Linux/macOS (完整版)
docker-compose down
```

## 🔧 故障排除

### 常見問題
1. **端口衝突**: 確保端口 8000, 3000, 27017, 6379 未被佔用
2. **Docker 未啟動**: 檢查 Docker Desktop 是否運行
3. **記憶體不足**: 關閉其他應用程式或增加系統記憶體

### 檢查命令
```bash
# 查看容器狀態
docker-compose ps

# 查看日誌
docker-compose logs

# 重新啟動
docker-compose restart
```

## 📞 技術支援

如需協助，請查看：
1. `docs/` 目錄中的詳細文件
2. `PoC-RedTeam/README-PoC.md` PoC 版本說明
3. 系統日誌檔案

---

**版本**: 1.0.0-Final  
**建立時間**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**狀態**: 生產就緒
''', encoding='utf-8')
    
    # 創建版本資訊
    version_info = final_dir / "version.json"
    version_info.write_text(f'''{{
  "name": "Red Team Automation",
  "version": "1.0.0-Final",
  "build_date": "{datetime.now().isoformat()}",
  "description": "企業級紅隊自動化平台",
  "components": {{
    "api": "FastAPI 0.104.1",
    "database": "MongoDB 7.0",
    "cache": "Redis 7.2",
    "monitoring": "Grafana 10.1.0 + Prometheus 2.47.0"
  }},
  "features": [
    "自動化紅隊演練",
    "漏洞掃描和評估", 
    "攻擊路徑分析",
    "即時監控和告警",
    "詳細報告生成"
  ],
  "deployment_options": [
    "PoC 版本 (快速驗證)",
    "完整版本 (生產環境)"
  ]
}}''', encoding='utf-8')
    
    # 創建壓縮檔案
    print("📦 創建壓縮檔案...")
    zip_path = Path("RedTeamAutomation-Final.zip")
    if zip_path.exists():
        zip_path.unlink()
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(final_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(final_dir)
                zipf.write(file_path, arc_path)
    
    # 計算大小
    final_size = sum(f.stat().st_size for f in final_dir.rglob('*') if f.is_file())
    final_size_mb = round(final_size / (1024 * 1024), 2)
    
    zip_size = zip_path.stat().st_size
    zip_size_mb = round(zip_size / (1024 * 1024), 2)
    
    print("\n" + "=" * 60)
    print("🎉 Red Team Automation 最終版本創建完成！")
    print("=" * 60)
    print(f"📦 目錄: {final_dir} ({final_size_mb} MB)")
    print(f"🗜️  壓縮檔: {zip_path} ({zip_size_mb} MB)")
    print(f"📅 建立時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print(f"\n📁 包含內容:")
    print(f"  • PoC 版本 (快速驗證)")
    print(f"  • 完整系統 (生產環境)")
    print(f"  • 一鍵啟動腳本")
    print(f"  • 完整文件和指南")
    print(f"  • 所有核心功能")
    
    print(f"\n🚀 使用方式:")
    print(f"  1. 解壓縮 {zip_path}")
    print(f"  2. 執行 START-SYSTEM.bat")
    print(f"  3. 選擇 PoC 版本 (推薦)")
    print(f"  4. 開啟 http://localhost:8000")
    
    print(f"\n✅ 最終版本已準備就緒，可以交付使用！")

if __name__ == "__main__":
    create_final_package()