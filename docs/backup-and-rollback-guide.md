# 配置備份和回滾系統使用指南

## 概述

Red Team Automation 系統的配置備份和回滾功能提供了完整的系統配置保護機制，確保在配置變更或系統故障時能夠快速恢復到穩定狀態。

## 功能特性

### 配置備份功能
- **自動備份**: 支援系統配置的自動備份
- **增量備份**: 只備份變更的配置檔案
- **壓縮存儲**: 使用 tar.gz 格式壓縮備份檔案
- **完整性驗證**: 提供 MD5 校驗和驗證備份完整性
- **元資料管理**: 記錄備份時間、大小、項目數量等資訊

### 回滾點管理
- **系統狀態快照**: 記錄建立回滾點時的完整系統狀態
- **多種回滾類型**: 支援配置回滾、全系統回滾和選擇性回滾
- **依賴關係追蹤**: 自動識別受影響的系統組件
- **回滾驗證**: 執行回滾前進行完整性和可行性驗證

## 系統架構

```
配置備份和回滾系統
├── ConfigBackupService (配置備份服務)
│   ├── 備份建立和管理
│   ├── 備份驗證和還原
│   └── 備份清理和維護
├── RollbackManager (回滾管理器)
│   ├── 回滾點建立和管理
│   ├── 系統狀態收集
│   └── 回滾執行和驗證
└── BackupCLI (命令行工具)
    ├── 備份操作命令
    ├── 回滾操作命令
    └── 系統狀態查詢
```

## 使用方法

### 命令行工具

#### 配置備份操作

```bash
# 建立配置備份
python -m src.services.backup.backup_cli backup create --description "部署前備份"

# 列出所有備份
python -m src.services.backup.backup_cli backup list

# 驗證備份完整性
python -m src.services.backup.backup_cli backup validate <backup_id>

# 還原配置備份
python -m src.services.backup.backup_cli backup restore <backup_id>

# 乾跑還原 (不實際修改檔案)
python -m src.services.backup.backup_cli backup restore <backup_id> --dry-run

# 還原到指定目錄
python -m src.services.backup.backup_cli backup restore <backup_id> --target-path /path/to/restore

# 刪除備份
python -m src.services.backup.backup_cli backup delete <backup_id>

# 清理過期備份
python -m src.services.backup.backup_cli backup cleanup --retention-days 30
```

#### 回滾點操作

```bash
# 建立回滾點
python -m src.services.backup.backup_cli rollback create --description "配置變更前" --type config

# 列出回滾點
python -m src.services.backup.backup_cli rollback list

# 查看回滾點詳情
python -m src.services.backup.backup_cli rollback info <rollback_id>

# 驗證回滾點
python -m src.services.backup.backup_cli rollback validate <rollback_id>

# 執行回滾
python -m src.services.backup.backup_cli rollback execute <rollback_id>

# 強制執行回滾 (跳過驗證)
python -m src.services.backup.backup_cli rollback execute <rollback_id> --force

# 刪除回滾點
python -m src.services.backup.backup_cli rollback delete <rollback_id>
```

### 程式化使用

#### 配置備份服務

```python
from src.services.backup.config_backup_service import ConfigBackupService

# 初始化服務
backup_service = ConfigBackupService()

# 建立備份
backup_result = await backup_service.create_config_backup("我的備份")
if backup_result.success:
    print(f"備份成功: {backup_result.backup_id}")

# 驗證備份
validation_result = await backup_service.validate_config_backup(backup_result.backup_id)
if validation_result.success:
    print("備份驗證通過")

# 還原備份
restore_result = await backup_service.restore_config_backup(backup_result.backup_id)
if restore_result.success:
    print(f"還原成功: {restore_result.restored_items} 個項目")
```

#### 回滾管理器

```python
from src.services.backup.rollback_manager import RollbackManager, RollbackType

# 初始化管理器
rollback_manager = RollbackManager()

# 建立回滾點
rollback_point = await rollback_manager.create_rollback_point(
    description="重要配置變更前",
    rollback_type=RollbackType.CONFIGURATION
)

# 驗證回滾點
validation = await rollback_manager.validate_rollback(rollback_point.rollback_id)
if validation.can_rollback:
    print("回滾點有效，可以執行回滾")

# 執行回滾
operation = await rollback_manager.execute_rollback(rollback_point.rollback_id)
if operation.status == RollbackStatus.COMPLETED:
    print("回滾執行成功")
```

## 配置說明

### 備份配置

系統會自動備份以下配置檔案和目錄：

- `config/` - 應用程式配置目錄
- `docker-compose.yml` - Docker Compose 配置
- `docker-compose.*.yml` - 環境特定的 Docker Compose 配置
- `.env` - 環境變數檔案
- `.env.*` - 環境特定的環境變數檔案
- `docker/` - Docker 相關配置
- `scripts/` - 腳本目錄
- `pyproject.toml` - Python 專案配置
- `requirements.txt` - Python 依賴
- `Dockerfile*` - Docker 映像檔配置
- `.kiro/` - Kiro 配置目錄
- `frontend/package.json` - 前端依賴配置
- `frontend/tsconfig.json` - TypeScript 配置

### 排除模式

以下檔案和目錄會被自動排除：

- `*.log` - 日誌檔案
- `*.tmp` - 臨時檔案
- `__pycache__` - Python 快取目錄
- `node_modules` - Node.js 依賴目錄
- `.git` - Git 版本控制目錄
- `*.pyc`, `*.pyo` - Python 編譯檔案
- `.DS_Store`, `Thumbs.db` - 系統檔案
- `*.swp`, `*.swo` - 編輯器暫存檔
- `.env.local` - 本地環境變數
- `*.secret` - 機密檔案

### 環境變數配置

```bash
# 備份目錄 (預設: ./data/backups)
BACKUP_DIR=/path/to/backups

# 其他相關設定
MONGODB_URL=mongodb://localhost:27017
SECRET_KEY=your-secret-key-here
```

## 最佳實踐

### 備份策略

1. **定期備份**: 建議在重要配置變更前建立備份
2. **版本標記**: 使用有意義的描述來標記備份
3. **驗證備份**: 定期驗證備份的完整性
4. **清理策略**: 定期清理過期的備份以節省空間

### 回滾策略

1. **預防性回滾點**: 在系統變更前建立回滾點
2. **驗證回滾**: 執行回滾前進行完整驗證
3. **測試環境**: 在測試環境中先測試回滾流程
4. **文件記錄**: 記錄回滾原因和結果

### 安全考量

1. **權限控制**: 確保備份檔案有適當的存取權限
2. **敏感資料**: 避免在備份中包含敏感資訊
3. **加密存儲**: 考慮對備份檔案進行加密
4. **存取日誌**: 記錄備份和回滾操作的存取日誌

## 故障排除

### 常見問題

#### 備份失敗

**問題**: 備份建立失敗
**解決方案**:
1. 檢查磁碟空間是否足夠
2. 確認備份目錄的寫入權限
3. 檢查是否有檔案被其他程序鎖定

#### 還原失敗

**問題**: 配置還原失敗
**解決方案**:
1. 確認備份檔案完整性
2. 檢查目標目錄的寫入權限
3. 確保沒有服務正在使用配置檔案

#### 回滾驗證失敗

**問題**: 回滾點驗證失敗
**解決方案**:
1. 檢查關聯的備份是否存在
2. 驗證系統狀態是否有重大變化
3. 確認所需的系統資源是否可用

### 日誌檢查

系統會在以下位置記錄相關日誌：

- 備份操作日誌: `logs/backup.log`
- 回滾操作日誌: `logs/rollback.log`
- 系統錯誤日誌: `logs/error.log`

### 診斷命令

```bash
# 檢查備份服務狀態
python -c "
import asyncio
from src.services.backup.config_backup_service import ConfigBackupService
async def check():
    service = ConfigBackupService()
    backups = await service.list_config_backups()
    print(f'總備份數量: {len(backups)}')
asyncio.run(check())
"

# 檢查系統狀態
python -m src.services.backup.backup_cli backup list
```

## API 參考

### ConfigBackupService

#### 主要方法

- `create_config_backup(description)` - 建立配置備份
- `validate_config_backup(backup_id)` - 驗證備份完整性
- `restore_config_backup(backup_id, target_path, dry_run)` - 還原配置備份
- `list_config_backups()` - 列出所有備份
- `delete_config_backup(backup_id)` - 刪除備份
- `cleanup_old_config_backups(retention_days)` - 清理過期備份

#### 資料結構

- `ConfigBackupResult` - 備份操作結果
- `ConfigRestoreResult` - 還原操作結果
- `ConfigValidationResult` - 驗證結果
- `ConfigBackupItem` - 備份項目資訊

### RollbackManager

#### 主要方法

- `create_rollback_point(description, rollback_type, created_by)` - 建立回滾點
- `validate_rollback(rollback_point_id)` - 驗證回滾點
- `execute_rollback(rollback_point_id, force, create_pre_rollback_backup)` - 執行回滾
- `list_rollback_points(limit)` - 列出回滾點
- `delete_rollback_point(rollback_point_id)` - 刪除回滾點

#### 資料結構

- `RollbackPoint` - 回滾點資訊
- `RollbackOperation` - 回滾操作記錄
- `RollbackValidationResult` - 回滾驗證結果
- `RollbackStatus` - 回滾狀態枚舉
- `RollbackType` - 回滾類型枚舉

## 版本歷史

### v1.0.0
- 初始版本
- 基本的配置備份和還原功能
- 命令行工具支援
- 備份完整性驗證

### 未來計劃
- 增量備份支援
- 自動化備份排程
- 備份加密功能
- 遠端備份存儲
- Web 管理介面