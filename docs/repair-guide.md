# Red Team Automation 一鍵修復系統使用指南

## 概述

一鍵修復系統是 Red Team Automation 的核心維護工具，提供自動化的系統診斷、問題檢測和修復功能。系統能夠智能識別常見問題並提供安全的自動修復方案。

## 主要功能

### 🔍 系統診斷
- 容器服務狀態檢查
- 系統資源監控
- 網路連接診斷
- 服務端點健康檢查
- 配置文件驗證

### 🔧 自動修復
- 服務重啟和恢復
- 配置文件修復
- 資源清理和優化
- 網路連接修復
- 資料庫連接恢復

### 🛡️ 安全機制
- 操作前安全確認
- 自動備份和回滾
- 修復操作日誌記錄
- 分級權限控制

## 快速開始

### 基本使用

```bash
# 執行完整的一鍵修復
python src/core/repair/repair_cli.py repair

# 檢查系統健康狀況
python src/core/repair/repair_cli.py check

# 檢測問題但不修復
python src/core/repair/repair_cli.py detect
```

### 自動化模式

```bash
# 靜默修復，自動確認所有操作
python src/core/repair/repair_cli.py repair --quiet --auto-confirm

# 保存修復報告
python src/core/repair/repair_cli.py repair --output repair_report.json
```

## 詳細功能說明

### 1. 系統健康檢查 (check)

系統健康檢查會全面評估系統狀態：

```bash
python src/core/repair/repair_cli.py check
```

**檢查項目：**
- **容器服務**：檢查所有 Docker 容器的運行狀態
- **系統資源**：監控磁碟空間、記憶體使用情況
- **網路連接**：驗證關鍵端口的可達性
- **服務端點**：測試 API、監控服務的健康狀態

**輸出範例：**
```
📊 系統健康狀況:
----------------------------------------
✅ 整體狀態: 健康

🐳 容器服務:
  ✅ redteam-api: Up 2 hours
  ✅ mongodb: Up 2 hours
  ✅ redis: Up 2 hours
  ❌ prometheus: Exited (1) 5 minutes ago

💾 系統資源:
  ✅ 磁碟空間: 45%
  ✅ 記憶體: 2.1G/8.0G

🌐 網路連接:
  ✅ 端口 8000: 可達
  ✅ 端口 27017: 可達
  ❌ 端口 9090: 不可達
```

### 2. 問題檢測 (detect)

問題檢測功能會識別系統中的潛在問題：

```bash
python src/core/repair/repair_cli.py detect
```

**檢測類別：**
- **關鍵服務問題**：服務未運行或狀態異常
- **資源問題**：磁碟空間不足、記憶體使用過高
- **網路問題**：端口不可達、連接超時
- **配置問題**：配置文件缺失或語法錯誤

**輸出範例：**
```
🔍 發現 3 個問題

💥 CRITICAL 嚴重程度問題:
  • 關鍵服務未運行: prometheus
    組件: prometheus
    描述: 關鍵服務 prometheus 未在運行中
    可自動修復: 是

⚠️ MEDIUM 嚴重程度問題:
  • Prometheus端點異常
    組件: prometheus
    描述: Prometheus健康檢查失敗
    可自動修復: 是

ℹ️ LOW 嚴重程度問題:
  • 配置文件缺失: 環境變數配置
    組件: configuration
    描述: 關鍵配置文件不存在: .env
    可自動修復: 是
```

### 3. 一鍵修復 (repair)

一鍵修復是系統的核心功能，會自動檢測並修復發現的問題：

```bash
python src/core/repair/repair_cli.py repair
```

**修復流程：**

1. **系統診斷**：全面檢查系統狀態
2. **問題檢測**：識別需要修復的問題
3. **修復確認**：顯示修復計劃並請求確認
4. **執行修復**：按優先級執行修復操作
5. **結果驗證**：驗證修復效果
6. **生成報告**：記錄修復過程和結果

**互動式修復範例：**
```
🔧 Red Team Automation 一鍵修復系統
====================================================================

🔍 開始系統診斷...
🔍 發現 3 個問題

發現的問題:
--------------------------------------------------
 1. 💥 關鍵服務未運行: prometheus
     類別: services | 嚴重程度: high
     描述: 關鍵服務 prometheus 未在運行中
     組件: prometheus
     可自動修復: 是

 2. ⚠️ Prometheus端點異常
     類別: services | 嚴重程度: medium
     描述: Prometheus健康檢查失敗
     組件: prometheus
     可自動修復: 是

 3. ℹ️ 配置文件缺失: 環境變數配置
     類別: configuration | 嚴重程度: low
     描述: 關鍵配置文件不存在: .env
     組件: configuration
     可自動修復: 是

修復摘要:
  總問題數: 3
  可自動修復: 3
  需要確認: 0

是否繼續執行修復？(Y/n): Y

🔧 開始執行修復...
[1/3] 修復: 關鍵服務未運行: prometheus
  ✅ 修復成功
[2/3] 修復: Prometheus端點異常
  ✅ 修復成功
[3/3] 修復: 配置文件缺失: 環境變數配置
  ✅ 修復成功

🧪 驗證修復結果...
✅ 系統健康檢查通過

🔧 修復完成摘要
============================================================
🎉 所有問題修復成功！
⏱️ 修復耗時: 45.2 秒
📊 問題統計:
  總計: 3
  ✅ 修復成功: 3

💡 下一步建議:
  ✅ 系統已修復，建議重新啟動服務以確保所有更改生效
  📊 定期執行系統健康檢查

📋 常用命令:
  查看服務狀態: docker-compose ps
  查看服務日誌: docker-compose logs -f
  重啟所有服務: docker-compose restart
  重新執行修復: python src/core/repair/repair_cli.py
```

### 4. 回滾功能 (rollback)

如果修復操作導致問題，可以使用回滾功能恢復到修復前的狀態：

```bash
# 回滾最近的修復操作
python src/core/repair/repair_cli.py rollback

# 強制回滾，不詢問確認
python src/core/repair/repair_cli.py rollback --force

# 回滾指定會話的修復
python src/core/repair/repair_cli.py rollback --session-id repair_1640995200
```

### 5. 狀態查看 (status)

查看修復系統的狀態和歷史記錄：

```bash
python src/core/repair/repair_cli.py status
```

**輸出範例：**
```
📊 修復系統狀態

📄 找到 5 個修復會話報告
  📋 repair_1640995200
     時間: 2024-01-01T10:00:00
     問題: 3 總計, 3 修復, 0 失敗

  📋 repair_1640991600
     時間: 2024-01-01T09:00:00
     問題: 1 總計, 1 修復, 0 失敗

💾 找到 8 個備份文件
```

## 高級功能

### 自動化集成

一鍵修復系統可以集成到自動化流程中：

```bash
#!/bin/bash
# 自動化修復腳本

# 檢查系統健康
if ! python src/core/repair/repair_cli.py check --quiet; then
    echo "系統健康檢查失敗，執行自動修復"
    
    # 執行自動修復
    python src/core/repair/repair_cli.py repair --quiet --auto-confirm
    
    # 再次檢查
    if python src/core/repair/repair_cli.py check --quiet; then
        echo "修復成功"
    else
        echo "修復失敗，需要人工介入"
        exit 1
    fi
fi
```

### 定時健康檢查

設置定時任務定期檢查系統健康：

```bash
# 添加到 crontab
# 每小時執行一次健康檢查
0 * * * * /path/to/project/scripts/health_check.sh

# 每天凌晨執行一次完整修復
0 2 * * * /path/to/project/scripts/daily_repair.sh
```

### 監控集成

將修復系統與監控系統集成：

```python
# 監控腳本範例
import asyncio
from src.core.repair.one_click_repair import check_system_health

async def monitor_system():
    health_status = await check_system_health()
    
    if not health_status.get('overall_healthy', False):
        # 發送告警
        send_alert("系統健康檢查失敗", health_status)
        
        # 觸發自動修復
        trigger_auto_repair()

if __name__ == '__main__':
    asyncio.run(monitor_system())
```

## 安全考量

### 操作確認

對於可能影響系統穩定性的操作，系統會要求確認：

- **關鍵服務重啟**：重啟資料庫、API 等關鍵服務
- **配置文件修改**：修改系統配置文件
- **資源清理**：刪除日誌文件、清理磁碟空間
- **網路重置**：重置網路連接

### 備份機制

系統會自動創建備份：

- **配置備份**：修改配置文件前自動備份
- **狀態備份**：記錄服務狀態以便回滾
- **操作日誌**：詳細記錄所有修復操作

### 權限控制

- **最小權限原則**：只執行必要的修復操作
- **安全命令檢查**：防止執行危險命令
- **環境隔離**：生產環境有額外的安全限制

## 故障排除

### 常見問題

**1. Docker 服務不可用**
```
錯誤: 無法連接到Docker服務
解決: 確保 Docker 服務正在運行
sudo systemctl start docker
```

**2. 權限不足**
```
錯誤: Permission denied
解決: 確保用戶有 Docker 操作權限
sudo usermod -aG docker $USER
```

**3. 端口被佔用**
```
錯誤: 端口 8000 已被佔用
解決: 檢查並停止佔用端口的進程
sudo lsof -i :8000
sudo kill -9 <PID>
```

**4. 配置文件損壞**
```
錯誤: 配置文件語法錯誤
解決: 使用備份恢復配置文件
python src/core/repair/repair_cli.py rollback
```

### 日誌分析

修復系統會生成詳細的日誌：

```bash
# 查看修復日誌
tail -f deployment_production_*.log

# 查看 Docker 日誌
docker-compose logs -f

# 查看系統日誌
journalctl -u docker -f
```

### 手動修復

如果自動修復失敗，可以手動執行修復步驟：

```bash
# 重啟所有服務
docker-compose restart

# 重建容器
docker-compose down
docker-compose up -d --build

# 清理系統
docker system prune -f
docker volume prune -f

# 檢查配置
docker-compose config
```

## 最佳實踐

### 定期維護

1. **每日健康檢查**：設置自動化健康檢查
2. **週期性修復**：定期執行完整修復
3. **備份驗證**：定期驗證備份的完整性
4. **日誌清理**：定期清理舊的日誌文件

### 監控集成

1. **告警設置**：配置系統健康告警
2. **指標收集**：收集修復操作的指標
3. **趨勢分析**：分析問題發生的趨勢
4. **預防性維護**：根據趨勢進行預防性維護

### 團隊協作

1. **操作記錄**：記錄所有手動操作
2. **知識分享**：分享修復經驗和最佳實踐
3. **流程標準化**：建立標準的修復流程
4. **培訓計劃**：定期進行系統維護培訓

## API 參考

### Python API

```python
from src.core.repair.one_click_repair import (
    OneClickRepair, quick_repair, check_system_health, detect_issues
)

# 快速修復
session = await quick_repair(interactive=False, auto_confirm=True)

# 檢查系統健康
health_status = await check_system_health()

# 檢測問題
issues = await detect_issues()

# 創建修復系統實例
repair_system = OneClickRepair(interactive=True, auto_confirm=False)
session = await repair_system.run_repair()
```

### 命令行 API

```bash
# 基本命令
repair_cli.py repair [--quiet] [--auto-confirm] [--output FILE]
repair_cli.py check [--quiet] [--output FILE]
repair_cli.py detect [--quiet] [--output FILE]
repair_cli.py rollback [--session-id ID] [--force] [--quiet]
repair_cli.py status

# 退出碼
# 0: 成功
# 1: 警告或部分失敗
# 2: 失敗或嚴重問題
# 130: 用戶中斷
```

## 更新日誌

### v1.0.0
- 初始版本發布
- 基本的健康檢查和修復功能
- 自動備份和回滾機制
- 命令行介面

### 未來計劃
- Web 管理介面
- 更多的修復策略
- 機器學習驅動的問題預測
- 分散式系統支援

## 支援和反饋

如果您在使用過程中遇到問題或有改進建議，請：

1. 查看本文檔的故障排除部分
2. 檢查系統日誌和修復報告
3. 提交 Issue 或聯繫技術支援
4. 參與社區討論和經驗分享

---

**注意**：一鍵修復系統是一個強大的工具，請在充分理解其功能和影響後使用。在生產環境中使用前，建議先在測試環境中驗證修復效果。