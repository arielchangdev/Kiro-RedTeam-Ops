# Red Team Automation 應用程式打包指南

## 🎯 概述

這個打包系統提供完整的 Red Team Automation 應用程式打包解決方案，可以創建包含所有必要檔案、文件和安裝腳本的部署包。

## 🚀 快速開始

### Windows 用戶
```batch
# 一鍵打包（推薦）
package-app.bat

# 或使用 PowerShell 腳本
powershell -ExecutionPolicy Bypass -File "scripts/package-application.ps1"
```

### Linux/macOS 用戶
```bash
# 設定執行權限
chmod +x package-app.sh

# 一鍵打包（推薦）
./package-app.sh

# 或直接使用 Python 腳本
python3 scripts/package-application.py
```

## 📦 打包工具選項

### Python 版本 (推薦)
```bash
# 基本打包
python3 scripts/package-application.py

# 指定版本號
python3 scripts/package-application.py --version "2.0.0"

# 包含原始碼
python3 scripts/package-application.py --include-source

# 不創建壓縮檔案
python3 scripts/package-application.py --no-zip

# 自訂輸出目錄
python3 scripts/package-application.py --output "release"

# 完整範例
python3 scripts/package-application.py \
  --version "2.1.0" \
  --output "release" \
  --include-source
```

### PowerShell 版本 (Windows)
```powershell
# 基本打包
.\scripts\package-application.ps1

# 指定版本號
.\scripts\package-application.ps1 -Version "2.0.0"

# 包含原始碼
.\scripts\package-application.ps1 -IncludeSource

# 不創建壓縮檔案
.\scripts\package-application.ps1 -NoZip

# 自訂輸出目錄
.\scripts\package-application.ps1 -OutputDir "release"

# 完整範例
.\scripts\package-application.ps1 `
  -Version "2.1.0" `
  -OutputDir "release" `
  -IncludeSource
```

## 📁 打包內容

### 核心檔案
- `docker-compose.yml` - 主要 Docker Compose 配置
- `docker-compose.prod.yml` - 生產環境配置
- `docker-compose.dev.yml` - 開發環境配置
- `Dockerfile` - 容器映像檔定義
- `main.py` - 應用程式入口點
- `requirements.txt` - Python 依賴套件
- `.env.example` - 環境變數範例

### 系統目錄
- `deploy/` - 部署腳本和安裝程式
- `scripts/` - 系統管理腳本
- `docker/` - Docker 相關配置檔案
- `templates/` - 報告模板
- `docs/` - 完整系統文件
- `config/` - 配置檔案

### 可選內容（使用 --include-source）
- `src/` - 應用程式原始碼
- `tests/` - 測試檔案
- `frontend/` - 前端原始碼
- `examples/` - 範例程式

### 自動生成檔案
- `啟動系統.bat` - Windows 啟動腳本
- `啟動系統.sh` - Linux/macOS 啟動腳本
- `快速指南.md` - 使用者快速指南
- `安裝檢查清單.md` - 安裝驗證清單
- `version.json` - 版本資訊
- `MANIFEST.json` - 打包清單
- `.env.production` - 生產環境配置
- `.env.development` - 開發環境配置

## 🎯 打包結果

### 目錄結構
```
dist/
└── RedTeamAutomation-v1.0.0/
    ├── 啟動系統.bat                 # Windows 啟動腳本
    ├── 啟動系統.sh                  # Linux/macOS 啟動腳本
    ├── 快速指南.md                  # 使用者快速指南
    ├── 安裝檢查清單.md              # 安裝驗證清單
    ├── version.json                # 版本資訊
    ├── MANIFEST.json               # 打包清單
    ├── docker-compose.yml          # Docker Compose 配置
    ├── .env.production             # 生產環境配置
    ├── .env.development            # 開發環境配置
    ├── deploy/                     # 部署腳本
    ├── scripts/                    # 管理腳本
    ├── docker/                     # Docker 配置
    ├── docs/                       # 系統文件
    └── ...                         # 其他檔案
```

### 壓縮檔案
- `RedTeamAutomation-v1.0.0.zip` - 完整部署包壓縮檔

## 🔧 自訂打包

### 修改打包內容
編輯 `scripts/package-application.py` 或 `scripts/package-application.ps1` 來自訂：

1. **核心檔案清單**
```python
core_files = [
    "docker-compose.yml",
    "main.py",
    # 添加其他檔案
]
```

2. **目錄清單**
```python
basic_dirs = [
    "deploy", "scripts", "docker",
    # 添加其他目錄
]
```

3. **版本資訊**
```python
version_info = {
    "version": self.version,
    "components": {
        # 更新組件版本
    }
}
```

### 添加自訂腳本
在打包腳本中添加自訂處理邏輯：

```python
def create_custom_files(self):
    """創建自訂檔案"""
    # 你的自訂邏輯
    pass
```

## 🧪 測試打包結果

### 驗證打包內容
```bash
# 檢查打包目錄
ls -la dist/RedTeamAutomation-v1.0.0/

# 檢查壓縮檔案
unzip -l dist/RedTeamAutomation-v1.0.0.zip

# 測試啟動腳本
cd dist/RedTeamAutomation-v1.0.0/
./啟動系統.sh  # Linux/macOS
# 或
啟動系統.bat   # Windows
```

### 驗證部署包
1. 解壓縮到測試環境
2. 執行啟動腳本
3. 驗證所有服務正常啟動
4. 測試 API 功能
5. 檢查監控系統

## 🚀 分發部署包

### 客戶交付清單
- [ ] `RedTeamAutomation-v1.0.0.zip` - 主要部署包
- [ ] `快速指南.md` - 使用者指南
- [ ] `安裝檢查清單.md` - 安裝驗證
- [ ] 技術支援聯絡資訊

### 客戶使用步驟
1. **下載部署包**
2. **解壓縮到目標系統**
3. **執行啟動腳本**
   - Windows: 雙擊 `啟動系統.bat`
   - Linux/macOS: 執行 `./啟動系統.sh`
4. **等待安裝完成**
5. **開啟瀏覽器訪問系統**

## 🛠️ 故障排除

### 常見問題

1. **Python 不可用**
   - 安裝 Python 3.7+
   - 使用 PowerShell 版本（Windows）

2. **權限問題**
   ```bash
   # Linux/macOS
   chmod +x package-app.sh
   chmod +x scripts/package-application.py
   ```

3. **磁碟空間不足**
   - 清理臨時檔案
   - 使用 `--no-zip` 選項

4. **打包失敗**
   - 檢查檔案路徑
   - 確認所有必要檔案存在
   - 查看錯誤訊息

### 除錯模式
```bash
# Python 版本除錯
python3 scripts/package-application.py --version "1.0.0" -v

# PowerShell 版本除錯
.\scripts\package-application.ps1 -Version "1.0.0" -Verbose
```

## 📞 技術支援

如需協助，請：
1. 檢查錯誤訊息
2. 確認系統需求
3. 查看日誌檔案
4. 聯繫開發團隊

---

**最後更新**: 2024年10月  
**維護者**: Red Team Automation 開發團隊

🎉 **開始打包你的 Red Team Automation 應用程式！**