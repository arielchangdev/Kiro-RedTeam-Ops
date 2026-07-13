# 紅隊演練自動化系統 (Red Team Automation System)

專為台灣中小企業設計的網路安全評估工具，提供自動化紅隊演練功能。

## 專案結構

```
src/
├── core/                          # 核心模組
│   ├── interfaces/               # 系統介面定義
│   │   ├── base_module.py       # 基礎模組介面
│   │   ├── orchestration.py     # 編排引擎介面
│   │   ├── data_models.py       # 資料模型定義
│   │   └── __init__.py
│   ├── config/                   # 設定管理
│   │   ├── settings.py          # 應用程式設定
│   │   ├── database.py          # 資料庫設定
│   │   ├── security.py          # 安全設定
│   │   └── __init__.py
│   └── __init__.py
├── modules/                       # 功能模組
│   ├── reconnaissance/           # 偵察模組
│   ├── vulnerability/            # 漏洞掃描模組
│   ├── exploitation/             # 滲透測試模組
│   ├── persistence/              # 持久化模組
│   ├── exfiltration/            # 資料外洩模擬模組
│   └── __init__.py
├── services/                      # 服務層
│   ├── orchestration/           # 編排服務
│   ├── reporting/               # 報告服務
│   ├── security/                # 安全服務
│   └── __init__.py
├── repositories/                  # 資料存取層
│   ├── base.py                  # 基礎儲存庫介面
│   └── __init__.py
├── api/                          # API層
│   ├── v1/                      # API版本1
│   │   ├── routes/              # API路由
│   │   └── __init__.py
│   └── __init__.py
└── __init__.py
```

## 環境設定

1. 複製環境設定檔案：
```bash
cp .env.example .env
```

2. 編輯 `.env` 檔案，設定必要的環境變數：
   - `SECRET_KEY`: 應用程式密鑰 (至少32字元)
   - `MONGODB_URL`: MongoDB連線URL
   - 其他設定根據需求調整

3. 安裝相依套件：
```bash
pip install -r requirements.txt
```

## 核心介面

### BaseModule
所有功能模組的基礎介面，定義了模組執行、驗證和清理的標準方法。

### IOrchestrationEngine
編排引擎介面，負責協調各模組的執行順序和工作流程管理。

### ISecurityController
安全控制介面，確保所有操作都在授權範圍內進行，並防止破壞性操作。

## 安全特性

- 多層次授權驗證
- 操作範圍限制
- 破壞性操作防護
- 完整的審計日誌
- 資料加密保護

## 本地化支援

- 繁體中文介面
- 台灣法規遵循
- 本地化修復建議
- 台灣特定攻擊模組

## 開發指引

本專案採用模組化架構，每個模組都實作 `BaseModule` 介面。新增功能模組時，請遵循以下步驟：

1. 在 `src/modules/` 下建立新模組目錄
2. 實作 `BaseModule` 介面
3. 在編排引擎中註冊模組
4. 撰寫對應的單元測試

## 授權與合規

使用本系統前，請確保：
- 已獲得目標系統的書面授權
- 測試範圍明確定義
- 遵循相關法規要求
- 建立適當的安全控制措施