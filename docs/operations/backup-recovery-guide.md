# 備份與災難恢復指南

## 概述

本指南提供紅隊演練自動化系統的完整備份與災難恢復程序。系統包含自動化備份機制、災難恢復計畫和測試流程，確保在各種故障情況下能夠快速恢復服務。

## 系統架構

### 備份組件
- **資料庫備份服務** (`BackupService`): 負責MongoDB和Redis的備份
- **系統配置備份** (`SystemConfigBackup`): 備份配置檔案和環境設定
- **災難恢復服務** (`DisasterRecoveryService`): 執行恢復計畫
- **備份測試服務** (`BackupTestingService`): 自動化測試備份完整性

### 備份類型
1. **完整備份** (Full Backup): 包含所有資料庫、配置和應用程式資料
2. **資料庫備份** (Database Backup): 僅備份MongoDB和Redis資料
3. **配置備份** (Configuration Backup): 僅備份系統配置檔案
4. **應用程式資料備份** (Application Data Backup): 備份上傳檔案和日誌

## 備份策略

### 自動備份排程
- **每日完整備份**: 每天凌晨2:00執行
- **每6小時增量備份**: 備份變更的資料
- **即時配置備份**: 配置變更時自動觸發

### 保留政策
- **每日備份**: 保留30天
- **每週備份**: 保留12週
- **每月備份**: 保留12個月
- **年度備份**: 永久保留

### 備份位置
- **本地備份**: `/app/data/backups/`
- **遠端備份**: 可配置至雲端儲存或網路儲存
- **離線備份**: 定期複製至離線媒體

## 災難恢復計畫

### RTO/RPO 目標
- **恢復時間目標 (RTO)**: 
  - 資料庫恢復: 30分鐘
  - 完整系統恢復: 2小時
- **恢復點目標 (RPO)**:
  - 關鍵資料: 1小時
  - 一般資料: 6小時

### 恢復計畫類型

#### 1. 完整系統恢復 (Full System Recovery)
適用於完整系統故障的情況。

**步驟**:
1. 評估損害範圍
2. 準備恢復環境
3. 恢復系統配置
4. 恢復資料庫
5. 恢復應用程式資料
6. 驗證系統功能
7. 切換至生產環境

**預估時間**: 90-120分鐘

#### 2. 資料庫恢復 (Database Recovery)
適用於資料庫損毀但系統其他部分正常的情況。

**步驟**:
1. 停止應用程式服務
2. 備份當前資料庫狀態
3. 恢復資料庫備份
4. 驗證資料完整性
5. 重啟應用程式服務

**預估時間**: 30-45分鐘

#### 3. 配置恢復 (Configuration Recovery)
適用於配置檔案損毀的情況。

**步驟**:
1. 識別損毀的配置檔案
2. 從備份恢復配置
3. 驗證配置正確性
4. 重啟相關服務

**預估時間**: 15-20分鐘

#### 4. 應用程式資料恢復 (Application Data Recovery)
適用於應用程式資料遺失的情況。

**步驟**:
1. 停止相關服務
2. 恢復應用程式資料
3. 設定正確權限
4. 重啟服務

**預估時間**: 20-30分鐘

## 操作程序

### 建立備份

#### 使用命令列工具
```bash
# 建立完整備份
python scripts/backup_management.py backup create --type full

# 建立資料庫備份
python scripts/backup_management.py backup create --type database

# 建立配置備份
python scripts/backup_management.py backup create --type config
```

#### 使用PowerShell (Windows)
```powershell
# 建立完整備份
python scripts/backup_management.py backup create --type full

# 查看備份狀態
python scripts/backup_management.py backup status
```

### 列出備份
```bash
# 列出所有備份
python scripts/backup_management.py backup list

# 列出最近10個備份
python scripts/backup_management.py backup list --limit 10
```

### 驗證備份
```bash
# 驗證特定備份
python scripts/backup_management.py backup verify backup_20241014_120000

# 執行完整性測試
python scripts/backup_management.py test run integrity --backup-id backup_20241014_120000
```

### 恢復備份

#### 資料庫恢復
```bash
# 恢復特定備份 (乾跑模式)
python scripts/backup_management.py backup restore backup_20241014_120000 --dry-run

# 實際恢復
python scripts/backup_management.py backup restore backup_20241014_120000
```

#### 使用災難恢復計畫
```bash
# 列出可用的恢復計畫
python scripts/backup_management.py recovery list-plans

# 測試恢復計畫
python scripts/backup_management.py recovery test-plan database_recovery

# 執行恢復計畫
python scripts/backup_management.py recovery execute database_recovery --backup-id backup_20241014_120000
```

### 使用Docker腳本
```bash
# 使用Docker災難恢復腳本
docker/scripts/disaster_recovery.sh list
docker/scripts/disaster_recovery.sh verify backup_20241014_120000
docker/scripts/disaster_recovery.sh restore backup_20241014_120000 --dry-run
```

## 測試程序

### 自動化測試

#### 完整測試套件
```bash
# Python測試腳本
python scripts/test_backup_recovery_flow.py --mode comprehensive

# PowerShell測試腳本 (Windows)
.\scripts\backup_recovery_test.ps1 -TestMode comprehensive
```

#### 快速測試
```bash
# 快速驗證測試
python scripts/test_backup_recovery_flow.py --mode quick

# PowerShell快速測試
.\scripts\backup_recovery_test.ps1 -TestMode quick
```

#### 特定測試
```bash
# 完整性測試
python scripts/backup_management.py test run integrity

# 恢復測試
python scripts/backup_management.py test run restore

# 災難恢復計畫測試
python scripts/backup_management.py test run recovery
```

### 測試排程
系統會自動執行以下測試:
- **每日**: 備份完整性檢查
- **每週**: 恢復測試
- **每月**: 災難恢復計畫測試

### 測試報告
測試結果會儲存在 `data/backup_tests/` 目錄中:
- `test_results_YYYYMMDD_HHMMSS.json`: 詳細測試結果
- `comprehensive_test_results.json`: 最新完整測試結果
- `flow_test.log`: 測試執行日誌

## 監控與告警

### 備份監控
- **備份成功率**: 監控備份作業成功率
- **備份大小**: 監控備份檔案大小變化
- **備份時間**: 監控備份執行時間
- **儲存空間**: 監控備份儲存空間使用率

### 告警條件
- 備份失敗
- 備份檔案損毀
- 儲存空間不足 (< 10%)
- 備份時間過長 (> 2小時)
- 測試失敗

### 告警通知
- **電子郵件**: 發送給系統管理員
- **Slack/Teams**: 即時通知
- **系統日誌**: 記錄至安全日誌
- **監控儀表板**: 顯示告警狀態

## 安全考量

### 備份加密
- **傳輸加密**: 使用TLS 1.3加密備份傳輸
- **靜態加密**: 使用AES-256加密備份檔案
- **金鑰管理**: 使用專用金鑰管理系統

### 存取控制
- **角色權限**: 僅授權人員可存取備份
- **多因子認證**: 恢復操作需要MFA
- **審計日誌**: 記錄所有備份和恢復操作

### 資料保護
- **敏感資料遮罩**: 備份中的敏感資料進行遮罩
- **資料分類**: 根據敏感程度分類備份
- **合規性**: 符合資料保護法規要求

## 故障排除

### 常見問題

#### 備份失敗
**症狀**: 備份作業失敗或不完整
**可能原因**:
- 磁碟空間不足
- 資料庫連線問題
- 權限不足
- 網路問題

**解決方案**:
1. 檢查磁碟空間: `df -h`
2. 檢查資料庫狀態: `docker-compose ps`
3. 檢查日誌: `tail -f logs/backup.log`
4. 手動執行備份測試

#### 恢復失敗
**症狀**: 恢復過程中斷或失敗
**可能原因**:
- 備份檔案損毀
- 目標系統問題
- 權限問題
- 相依性問題

**解決方案**:
1. 驗證備份完整性
2. 檢查系統狀態
3. 執行乾跑模式測試
4. 檢查恢復日誌

#### 測試失敗
**症狀**: 自動化測試失敗
**可能原因**:
- 測試環境問題
- 備份檔案問題
- 配置錯誤
- 相依服務問題

**解決方案**:
1. 檢查測試環境
2. 驗證備份檔案
3. 檢查配置設定
4. 重新執行測試

### 日誌位置
- **備份日誌**: `logs/backup.log`
- **恢復日誌**: `logs/disaster_recovery.log`
- **測試日誌**: `data/backup_tests/flow_test.log`
- **系統日誌**: `logs/security.log`

### 聯絡資訊
- **系統管理員**: admin@company.com
- **緊急聯絡**: +886-xxx-xxx-xxx
- **技術支援**: support@company.com

## 最佳實務

### 備份最佳實務
1. **定期測試**: 定期測試備份和恢復程序
2. **多重備份**: 維護多個備份副本
3. **離線備份**: 定期建立離線備份
4. **文件更新**: 保持程序文件最新
5. **人員訓練**: 定期訓練操作人員

### 恢復最佳實務
1. **事前規劃**: 制定詳細的恢復計畫
2. **優先順序**: 根據業務重要性排定恢復優先順序
3. **溝通協調**: 建立清楚的溝通機制
4. **變更控制**: 恢復過程中的變更需要審批
5. **事後檢討**: 恢復完成後進行檢討改善

### 安全最佳實務
1. **最小權限**: 僅授予必要的存取權限
2. **定期審查**: 定期審查存取權限和程序
3. **加密保護**: 對備份資料進行加密保護
4. **審計追蹤**: 維護完整的審計追蹤記錄
5. **合規檢查**: 定期檢查合規性要求

## 附錄

### A. 備份檔案格式
```
backup_YYYYMMDD_HHMMSS.tar.gz
├── mongodb/                 # MongoDB備份
│   ├── redteam_automation/
│   └── ...
├── redis_dump.rdb          # Redis備份
├── configuration.tar.gz    # 配置檔案備份
├── application_data.tar.gz # 應用程式資料備份
└── backup_manifest.json    # 備份清單
```

### B. 恢復計畫範本
詳細的恢復計畫範本請參考 `data/backup_tests/test_scenarios.json`

### C. 測試案例
完整的測試案例請參考 `tests/services/backup/` 目錄

### D. 配置範例
```yaml
# 備份配置範例
backup:
  retention_days: 30
  max_backups: 100
  compression_level: 6
  enable_encryption: true
  schedule: "0 2 * * *"  # 每日凌晨2點
  
disaster_recovery:
  rto_minutes: 120
  rpo_hours: 6
  test_frequency_days: 7
```

---

**版本**: 1.0  
**最後更新**: 2024-10-14  
**負責人**: 系統管理團隊