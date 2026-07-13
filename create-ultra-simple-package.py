#!/usr/bin/env python3
"""
創建 Red Team Automation 超簡單版本
專注於驗證 Docker 環境是否正常運作
"""

import os
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

def create_ultra_simple_package():
    print("🎯 創建 Red Team Automation 超簡單版本...")
    
    # 創建最終版本目錄
    package_dir = Path("RedTeamAutomation-UltraSimple")
    if package_dir.exists():
        shutil.rmtree(package_dir)
    package_dir.mkdir()
    
    print("📁 複製超簡單版本...")
    
    # 複製 ULTRA-SIMPLE 目錄
    ultra_simple_src = Path("ULTRA-SIMPLE")
    if ultra_simple_src.exists():
        shutil.copytree(ultra_simple_src, package_dir, dirs_exist_ok=True)
        print("  ✅ 超簡單版本已複製")
    
    # 創建主要啟動腳本
    main_start = package_dir / "啟動系統.bat"
    main_start.write_text('''@echo off
chcp 65001 >nul
echo.
echo ╔══════════════════════════════════════════════════════════════╗
echo ║            Red Team Automation 超簡單版本                    ║
echo ║                 Docker 環境驗證工具                          ║
echo ╚══════════════════════════════════════════════════════════════╝
echo.

echo 🎯 這是最簡單的驗證版本，用於確認 Docker 環境正常運作
echo.

echo 🔍 檢查 Docker...
docker --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker 不可用
    echo.
    echo 📥 請先安裝 Docker Desktop:
    echo    https://www.docker.com/products/docker-desktop
    echo.
    echo 📋 安裝步驟:
    echo    1. 下載 Docker Desktop
    echo    2. 安裝並重新啟動電腦
    echo    3. 啟動 Docker Desktop
    echo    4. 再次執行此腳本
    echo.
    pause
    exit /b 1
)

docker info >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker 服務未啟動
    echo.
    echo 🔧 請啟動 Docker Desktop 後再試
    echo.
    pause
    exit /b 1
)

echo ✅ Docker 環境正常
echo.

echo 🚀 啟動超簡單驗證系統...
docker-compose up -d

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ✅ 系統啟動成功！
    echo.
    echo 🌐 請開啟瀏覽器訪問:
    echo ================================
    echo 🏠 主頁:     http://localhost:8080
    echo 📡 API:      http://localhost:8000
    echo 🏥 健康檢查: http://localhost:8000/health.json
    echo.
    echo 🎉 如果能正常訪問，表示 Docker 環境運作正常！
    echo.
    echo 💡 這只是驗證版本，完整功能請使用正式版本
    
    echo.
    echo 🔗 自動開啟瀏覽器...
    timeout /t 3 /nobreak >nul
    start http://localhost:8080
) else (
    echo ❌ 啟動失敗
    echo.
    echo 🔧 故障排除建議:
    echo 1. 確認 Docker Desktop 正在運行
    echo 2. 檢查端口 8080 和 8000 是否被佔用
    echo 3. 重新啟動 Docker Desktop
    echo 4. 以管理員身分執行此腳本
)

echo.
pause
''', encoding='utf-8')
    
    # 創建停止腳本
    main_stop = package_dir / "停止系統.bat"
    main_stop.write_text('''@echo off
echo.
echo 🛑 停止 Red Team Automation 超簡單版本...
echo.

docker-compose down

if %ERRORLEVEL% EQU 0 (
    echo ✅ 系統已停止
) else (
    echo ❌ 停止時發生錯誤
)

echo.
pause
''', encoding='utf-8')
    
    # 創建使用指南
    guide = package_dir / "使用指南.md"
    guide.write_text(f'''# Red Team Automation 超簡單版本使用指南

## 🎯 這是什麼？
這是 Red Team Automation 系統的**超簡單驗證版本**，專門用來確認你的 Docker 環境是否正常運作。

## 🚀 快速開始

### 步驟 1: 安裝 Docker
如果還沒安裝 Docker：
1. 下載 [Docker Desktop](https://www.docker.com/products/docker-desktop)
2. 安裝並重新啟動電腦
3. 啟動 Docker Desktop

### 步驟 2: 啟動系統
雙擊 `啟動系統.bat` 檔案

### 步驟 3: 驗證功能
如果看到以下畫面，表示成功：
- 瀏覽器自動開啟 http://localhost:8080
- 顯示 "Red Team Automation" 主頁
- 可以點擊 "測試連接" 按鈕

## 🌐 存取點

- **🏠 主頁**: http://localhost:8080
- **📡 API 服務**: http://localhost:8000  
- **🏥 健康檢查**: http://localhost:8000/health.json
- **📊 系統狀態**: http://localhost:8000/status.json

## 🛑 停止系統

雙擊 `停止系統.bat` 檔案

## ✅ 成功標準

如果你能看到以下內容，表示 Docker 環境完全正常：

1. ✅ 主頁正常顯示
2. ✅ "測試連接" 功能正常
3. ✅ API 服務回應正常
4. ✅ 健康檢查返回 JSON 資料

## 🔧 常見問題

### Q: Docker 不可用
**A**: 請安裝 Docker Desktop 並確保已啟動

### Q: 端口被佔用
**A**: 關閉佔用 8080 或 8000 端口的程式

### Q: 權限不足
**A**: 以管理員身分執行腳本

### Q: 啟動失敗
**A**: 
1. 重新啟動 Docker Desktop
2. 確認網路連線正常
3. 檢查防火牆設定

## 📞 下一步

如果這個超簡單版本運作正常，你可以：

1. ✅ **確認 Docker 環境正常** - 已完成！
2. 🚀 **使用完整版本** - 聯繫我們獲取完整功能版本
3. 📖 **學習更多** - 查看完整文件和教學

## 💡 重要提醒

- 這只是**驗證版本**，不包含完整的紅隊功能
- 主要目的是確認 Docker 環境正常
- 完整功能請使用正式版本

---

**版本**: Ultra-Simple v1.0  
**建立時間**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}  
**目的**: Docker 環境驗證

🎉 **如果這個版本運作正常，恭喜你的 Docker 環境已準備就緒！**
''', encoding='utf-8')
    
    # 創建版本資訊
    version_file = package_dir / "version.json"
    version_file.write_text(f'''{{
  "name": "Red Team Automation Ultra-Simple",
  "version": "Ultra-Simple v1.0",
  "build_date": "{datetime.now().isoformat()}",
  "purpose": "Docker 環境驗證",
  "description": "最簡單的驗證版本，確認 Docker 環境正常運作",
  "components": {{
    "web_server": "Nginx Alpine",
    "api_server": "Python HTTP Server"
  }},
  "ports": {{
    "web": 8080,
    "api": 8000
  }},
  "requirements": {{
    "docker": "Docker Desktop",
    "memory": "2GB RAM",
    "disk": "1GB 可用空間"
  }},
  "success_criteria": [
    "主頁正常顯示",
    "API 服務回應",
    "健康檢查正常",
    "測試連接成功"
  ]
}}''', encoding='utf-8')
    
    # 創建壓縮檔案
    print("📦 創建壓縮檔案...")
    zip_path = Path("RedTeamAutomation-UltraSimple.zip")
    if zip_path.exists():
        zip_path.unlink()
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(package_dir):
            for file in files:
                file_path = Path(root) / file
                arc_path = file_path.relative_to(package_dir)
                zipf.write(file_path, arc_path)
    
    # 計算大小
    package_size = sum(f.stat().st_size for f in package_dir.rglob('*') if f.is_file())
    package_size_kb = round(package_size / 1024, 2)
    
    zip_size = zip_path.stat().st_size
    zip_size_kb = round(zip_size / 1024, 2)
    
    print("\n" + "=" * 60)
    print("🎉 Red Team Automation 超簡單版本創建完成！")
    print("=" * 60)
    print(f"📦 目錄: {package_dir} ({package_size_kb} KB)")
    print(f"🗜️  壓縮檔: {zip_path} ({zip_size_kb} KB)")
    print(f"📅 建立時間: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    print(f"\n🎯 這個版本的目的:")
    print(f"  • 驗證 Docker 環境是否正常")
    print(f"  • 確認基本網路連接功能")
    print(f"  • 測試容器化部署流程")
    print(f"  • 提供簡單的成功/失敗指標")
    
    print(f"\n🚀 使用方式:")
    print(f"  1. 解壓縮 {zip_path}")
    print(f"  2. 雙擊 '啟動系統.bat'")
    print(f"  3. 等待瀏覽器自動開啟")
    print(f"  4. 測試各項功能")
    
    print(f"\n✅ 成功標準:")
    print(f"  • 主頁正常顯示")
    print(f"  • API 服務回應")
    print(f"  • 測試連接成功")
    
    print(f"\n🎉 超簡單版本已準備就緒！")
    print(f"💡 如果這個版本運作正常，表示 Docker 環境完全沒問題！")

if __name__ == "__main__":
    create_ultra_simple_package()