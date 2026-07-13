# Red Team Automation - 更新日誌

## v1.0.1 (2024-10-18)

### 🐛 錯誤修正
- 修正 `get_security_config` 函數的 import 錯誤
- 移除 docker-compose.yml 中過時的版本宣告
- 修正 API 服務啟動問題

### ✨ 新增功能
- 新增 `docker-compose-minimal.yml` 用於快速測試
- 新增 `TEST-SIMPLE.bat` 用於基礎服務測試
- 新增 `TEST-MINIMAL-FIXED.bat` 用於完整 API 測試
- 改進測試指南和文件

### 📚 文件更新
- 更新快速測試指南
- 新增選擇指南幫助用戶選擇測試方式
- 改進開始使用指南
- 新增詳細的使用指南

### 🔧 改進
- 優化 Docker 建構流程
- 改進錯誤處理和日誌輸出
- 增強系統穩定性

## v1.0.0 (2024-10-18)

### 🎉 初始版本
- 完整的紅隊自動化系統
- 偵察、漏洞掃描、攻擊執行、報告生成模組
- Docker 容器化部署
- 監控和管理介面
- 完整的測試套件