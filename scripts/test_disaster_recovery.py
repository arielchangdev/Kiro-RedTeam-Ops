#!/usr/bin/env python3
"""
災難恢復功能測試腳本
測試災難恢復系統的基本功能
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.services.backup.backup_service import DatabaseBackupService
from src.services.backup.quick_recovery_scripts import QuickRecoveryScripts, FailureType
from src.services.backup.recovery_progress_tracker import RecoveryProgressTracker


async def test_disaster_recovery_components():
    """測試災難恢復組件"""
    print("=== 災難恢復系統測試 ===")
    
    try:
        # 1. 測試備份服務初始化 (使用Mock)
        print("1. 初始化備份服務...")
        from unittest.mock import Mock
        backup_service = Mock(spec=DatabaseBackupService)
        backup_service.list_backups.return_value = []
        print("   ✓ 備份服務初始化成功 (Mock)")
        
        # 2. 測試災難恢復服務初始化
        print("2. 初始化災難恢復服務...")
        from src.services.backup.disaster_recovery import SystemConfigBackup, SystemBackupConfig
        system_backup_config = SystemBackupConfig(
            config_paths=["docker-compose.yml", ".env"],
            backup_path="./backups",
            include_logs=False,
            include_certificates=False,
            exclude_patterns=["*.tmp"]
        )
        system_backup = SystemConfigBackup(system_backup_config)
        disaster_recovery = DisasterRecoveryService(backup_service, system_backup)
        print("   ✓ 災難恢復服務初始化成功")
        
        # 3. 測試快速恢復腳本
        print("3. 初始化快速恢復腳本...")
        quick_recovery = QuickRecoveryScripts(disaster_recovery)
        print("   ✓ 快速恢復腳本初始化成功")
        
        # 4. 測試進度追蹤器
        print("4. 初始化進度追蹤器...")
        progress_tracker = RecoveryProgressTracker()
        print("   ✓ 進度追蹤器初始化成功")
        
        # 5. 測試恢復計畫列表
        print("5. 測試恢復計畫...")
        plans = disaster_recovery.get_recovery_plans()
        print(f"   ✓ 找到 {len(plans)} 個恢復計畫")
        for plan in plans:
            print(f"     - {plan.plan_id}: {plan.name}")
        
        # 6. 測試快速恢復腳本列表
        print("6. 測試快速恢復腳本...")
        scripts = quick_recovery.list_available_scripts()
        print(f"   ✓ 找到 {len(scripts)} 個快速恢復腳本")
        for script in scripts:
            print(f"     - {script['failure_type']}: {script['name']}")
        
        # 7. 測試恢復計畫測試功能
        print("7. 測試恢復計畫驗證...")
        test_result = await disaster_recovery.test_recovery_plan("database_recovery")
        print(f"   ✓ 計畫測試完成，結果: {test_result}")
        
        # 8. 測試進度追蹤
        print("8. 測試進度追蹤...")
        sample_steps = [
            {"name": "測試步驟1", "description": "第一個測試步驟"},
            {"name": "測試步驟2", "description": "第二個測試步驟"}
        ]
        recovery = progress_tracker.start_recovery_tracking("test_recovery", "test_plan", sample_steps)
        print(f"   ✓ 開始追蹤恢復: {recovery.recovery_id}")
        
        # 9. 測試故障檢測 (模擬)
        print("9. 測試故障檢測...")
        # 這裡只測試腳本資訊獲取，不實際執行檢測
        for failure_type in FailureType:
            info = quick_recovery.get_recovery_script_info(failure_type)
            print(f"   - {failure_type.value}: {info.get('name', 'Unknown')}")
        print("   ✓ 故障檢測腳本資訊獲取成功")
        
        print("\n=== 所有測試通過 ===")
        print("災難恢復系統組件初始化和基本功能測試成功！")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_progress_tracking_workflow():
    """測試進度追蹤工作流程"""
    print("\n=== 進度追蹤工作流程測試 ===")
    
    try:
        progress_tracker = RecoveryProgressTracker()
        
        # 創建測試恢復
        steps = [
            {"name": "驗證備份", "description": "檢查備份完整性"},
            {"name": "停止服務", "description": "停止相關服務"},
            {"name": "恢復資料", "description": "從備份恢復資料"},
            {"name": "啟動服務", "description": "重新啟動服務"}
        ]
        
        recovery = progress_tracker.start_recovery_tracking("workflow_test", "test_plan", steps)
        print(f"✓ 開始恢復追蹤: {recovery.recovery_id}")
        
        # 模擬恢復過程
        from src.services.backup.recovery_progress_tracker import ProgressStatus
        
        for i, step_info in enumerate(steps):
            step_id = f"step_{i+1}"
            print(f"  執行步驟 {i+1}: {step_info['name']}")
            
            # 開始步驟
            progress_tracker.update_step_progress(recovery.recovery_id, step_id, ProgressStatus.IN_PROGRESS)
            
            # 模擬進度更新
            for progress in [25, 50, 75, 100]:
                progress_tracker.update_step_progress(recovery.recovery_id, step_id, ProgressStatus.IN_PROGRESS, progress)
            
            # 完成步驟
            progress_tracker.update_step_progress(recovery.recovery_id, step_id, ProgressStatus.COMPLETED)
            print(f"    ✓ 步驟完成")
        
        # 完成恢復
        progress_tracker.complete_recovery(recovery.recovery_id, True)
        
        # 檢查最終狀態
        final_recovery = progress_tracker.get_recovery_progress(recovery.recovery_id)
        print(f"✓ 恢復完成，最終進度: {final_recovery.overall_progress:.1f}%")
        
        # 獲取統計資訊
        stats = progress_tracker.get_recovery_statistics()
        print(f"✓ 統計資訊: 總計 {stats['total_recoveries']} 次恢復，成功率 {stats['success_rate']:.1f}%")
        
        print("✓ 進度追蹤工作流程測試成功")
        return True
        
    except Exception as e:
        print(f"❌ 進度追蹤測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函數"""
    print("災難恢復系統測試開始...")
    
    # 運行測試
    success1 = asyncio.run(test_disaster_recovery_components())
    success2 = asyncio.run(test_progress_tracking_workflow())
    
    if success1 and success2:
        print("\n🎉 所有測試通過！災難恢復系統準備就緒。")
        return 0
    else:
        print("\n❌ 部分測試失敗，請檢查系統配置。")
        return 1


if __name__ == "__main__":
    sys.exit(main())