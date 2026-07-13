"""
災難恢復命令行介面
提供災難恢復功能的CLI操作介面
"""

import asyncio
import click
import json
import sys
from datetime import datetime
from typing import Optional

from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.services.backup.backup_service import DatabaseBackupService
from src.services.backup.quick_recovery_scripts import QuickRecoveryScripts, FailureType
from src.services.backup.recovery_progress_tracker import RecoveryProgressTracker, ProgressStatus


@click.group()
def cli():
    """災難恢復命令行工具"""
    pass


@cli.command()
def list_plans():
    """列出所有可用的恢復計畫"""
    try:
        backup_service = DatabaseBackupService()
        disaster_recovery = DisasterRecoveryService(backup_service)
        
        plans = disaster_recovery.list_recovery_plans()
        
        click.echo("可用的恢復計畫:")
        click.echo("=" * 50)
        
        for plan in plans:
            click.echo(f"計畫ID: {plan.plan_id}")
            click.echo(f"名稱: {plan.name}")
            click.echo(f"描述: {plan.description}")
            click.echo(f"預估時間: {plan.estimated_duration_minutes} 分鐘")
            click.echo(f"步驟數量: {len(plan.steps)}")
            click.echo("-" * 30)
            
    except Exception as e:
        click.echo(f"錯誤: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('plan_id')
def test_plan(plan_id: str):
    """測試恢復計畫"""
    async def _test_plan():
        try:
            backup_service = DatabaseBackupService()
            disaster_recovery = DisasterRecoveryService(backup_service)
            
            click.echo(f"測試恢復計畫: {plan_id}")
            
            result = await disaster_recovery.test_recovery_plan(plan_id)
            
            click.echo(f"測試結果: {result['status']}")
            click.echo(f"計畫名稱: {result['plan_name']}")
            click.echo(f"預估時間: {result['estimated_duration']} 分鐘")
            
            click.echo("\n先決條件檢查:")
            for prereq in result['prerequisites_check']:
                status = "✓" if prereq['passed'] else "✗"
                click.echo(f"  {status} {prereq['prerequisite']}")
            
            click.echo("\n步驟驗證:")
            for step in result['steps_validation']:
                status = "✓" if step['valid'] else "✗"
                click.echo(f"  {status} 步驟 {step['step']}: {step['name']}")
            
            if result['status'] != 'success':
                click.echo(f"\n警告/錯誤: {result.get('message', '')}")
                
        except Exception as e:
            click.echo(f"錯誤: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(_test_plan())


@cli.command()
@click.argument('plan_id')
@click.option('--backup-id', help='指定備份ID')
@click.option('--dry-run', is_flag=True, help='乾跑模式，不實際執行')
def execute(plan_id: str, backup_id: Optional[str], dry_run: bool):
    """執行恢復計畫"""
    async def _execute():
        try:
            backup_service = DatabaseBackupService()
            disaster_recovery = DisasterRecoveryService(backup_service)
            
            if dry_run:
                click.echo(f"[乾跑模式] 將執行恢復計畫: {plan_id}")
                if backup_id:
                    click.echo(f"[乾跑模式] 使用備份: {backup_id}")
                click.echo("[乾跑模式] 實際執行時將開始恢復程序")
                return
            
            click.echo(f"開始執行恢復計畫: {plan_id}")
            
            if backup_id:
                click.echo(f"使用備份: {backup_id}")
            
            # 確認執行
            if not click.confirm("確定要執行恢復計畫嗎？這將影響系統運行"):
                click.echo("取消執行")
                return
            
            execution = await disaster_recovery.execute_recovery(plan_id, backup_id)
            
            click.echo(f"恢復執行ID: {execution.execution_id}")
            click.echo(f"狀態: {execution.status.value}")
            
            if execution.status == ProgressStatus.COMPLETED:
                click.echo("✓ 恢復成功完成")
            elif execution.status == ProgressStatus.FAILED:
                click.echo(f"✗ 恢復失敗: {execution.error_message}")
            else:
                click.echo("恢復正在進行中...")
                click.echo(f"使用 'disaster-recovery status {execution.execution_id}' 查看進度")
                
        except Exception as e:
            click.echo(f"錯誤: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(_execute())


@cli.command()
@click.argument('execution_id', required=False)
def status(execution_id: Optional[str]):
    """查看恢復狀態"""
    try:
        backup_service = DatabaseBackupService()
        disaster_recovery = DisasterRecoveryService(backup_service)
        
        if execution_id:
            # 查看特定執行的狀態
            execution = disaster_recovery.get_recovery_status(execution_id)
            
            if not execution:
                click.echo(f"未找到執行記錄: {execution_id}")
                return
            
            click.echo(f"執行ID: {execution.execution_id}")
            click.echo(f"計畫: {execution.plan_id}")
            click.echo(f"狀態: {execution.status.value}")
            click.echo(f"進度: {execution.overall_progress:.1f}%")
            click.echo(f"開始時間: {execution.start_time}")
            
            if execution.end_time:
                duration = execution.end_time - execution.start_time
                click.echo(f"結束時間: {execution.end_time}")
                click.echo(f"持續時間: {duration}")
            
            if execution.current_step:
                click.echo(f"當前步驟: {execution.current_step}")
            
            if execution.error_message:
                click.echo(f"錯誤訊息: {execution.error_message}")
            
            # 顯示步驟詳情
            click.echo("\n步驟詳情:")
            for step in execution.steps:
                status_icon = {
                    ProgressStatus.PENDING: "⏳",
                    ProgressStatus.IN_PROGRESS: "🔄",
                    ProgressStatus.COMPLETED: "✓",
                    ProgressStatus.FAILED: "✗",
                    ProgressStatus.SKIPPED: "⏭"
                }.get(step.status, "?")
                
                click.echo(f"  {status_icon} {step.step_id}: {step.name} ({step.progress_percentage:.1f}%)")
                
                if step.error_message:
                    click.echo(f"    錯誤: {step.error_message}")
        else:
            # 列出所有活躍的恢復
            executions = disaster_recovery.list_recovery_executions()
            
            if not executions:
                click.echo("沒有找到恢復記錄")
                return
            
            click.echo("恢復執行記錄:")
            click.echo("=" * 80)
            
            for execution in executions[:10]:  # 只顯示最近10個
                status_icon = {
                    ProgressStatus.PENDING: "⏳",
                    ProgressStatus.IN_PROGRESS: "🔄",
                    ProgressStatus.COMPLETED: "✓",
                    ProgressStatus.FAILED: "✗"
                }.get(execution.status, "?")
                
                click.echo(f"{status_icon} {execution.execution_id}")
                click.echo(f"   計畫: {execution.plan_id}")
                click.echo(f"   狀態: {execution.status.value}")
                click.echo(f"   進度: {execution.overall_progress:.1f}%")
                click.echo(f"   時間: {execution.start_time}")
                click.echo("-" * 40)
                
    except Exception as e:
        click.echo(f"錯誤: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('execution_id')
def rollback(execution_id: str):
    """回滾失敗的恢復"""
    async def _rollback():
        try:
            backup_service = DatabaseBackupService()
            disaster_recovery = DisasterRecoveryService(backup_service)
            
            click.echo(f"開始回滾恢復: {execution_id}")
            
            # 確認回滾
            if not click.confirm("確定要回滾恢復嗎？"):
                click.echo("取消回滾")
                return
            
            success = await disaster_recovery.rollback_recovery(execution_id)
            
            if success:
                click.echo("✓ 回滾成功完成")
            else:
                click.echo("✗ 回滾失敗")
                
        except Exception as e:
            click.echo(f"錯誤: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(_rollback())


@cli.command()
def quick_recovery():
    """執行快速恢復"""
    async def _quick_recovery():
        try:
            backup_service = DatabaseBackupService()
            disaster_recovery = DisasterRecoveryService(backup_service)
            quick_recovery = QuickRecoveryScripts(disaster_recovery)
            
            click.echo("開始自動故障檢測...")
            
            result = await quick_recovery.detect_and_recover()
            
            click.echo(f"恢復ID: {result.recovery_id}")
            click.echo(f"故障類型: {result.failure_type.value}")
            click.echo(f"執行時間: {result.duration_seconds:.2f} 秒")
            
            if result.success:
                click.echo("✓ 快速恢復成功")
                click.echo("執行的操作:")
                for action in result.actions_taken:
                    click.echo(f"  - {action}")
            else:
                click.echo("✗ 快速恢復失敗")
                if result.error_message:
                    click.echo(f"錯誤: {result.error_message}")
                    
        except Exception as e:
            click.echo(f"錯誤: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(_quick_recovery())


@cli.command()
@click.argument('failure_type')
def quick_fix(failure_type: str):
    """執行特定類型的快速修復"""
    async def _quick_fix():
        try:
            # 驗證故障類型
            try:
                failure_enum = FailureType(failure_type)
            except ValueError:
                click.echo(f"無效的故障類型: {failure_type}")
                click.echo("可用的故障類型:")
                for ft in FailureType:
                    click.echo(f"  - {ft.value}")
                return
            
            backup_service = DatabaseBackupService()
            disaster_recovery = DisasterRecoveryService(backup_service)
            quick_recovery = QuickRecoveryScripts(disaster_recovery)
            
            # 獲取腳本資訊
            script_info = quick_recovery.get_recovery_script_info(failure_enum)
            
            click.echo(f"快速修復: {script_info['name']}")
            click.echo(f"描述: {script_info['description']}")
            click.echo(f"預估時間: {script_info['estimated_time']}")
            click.echo(f"風險等級: {script_info['risk_level']}")
            
            # 確認執行
            if not click.confirm("確定要執行快速修復嗎？"):
                click.echo("取消執行")
                return
            
            result = await quick_recovery.execute_quick_recovery(failure_enum)
            
            click.echo(f"恢復ID: {result.recovery_id}")
            click.echo(f"執行時間: {result.duration_seconds:.2f} 秒")
            
            if result.success:
                click.echo("✓ 快速修復成功")
                click.echo("執行的操作:")
                for action in result.actions_taken:
                    click.echo(f"  - {action}")
            else:
                click.echo("✗ 快速修復失敗")
                if result.error_message:
                    click.echo(f"錯誤: {result.error_message}")
                    
        except Exception as e:
            click.echo(f"錯誤: {e}", err=True)
            sys.exit(1)
    
    asyncio.run(_quick_fix())


@cli.command()
def list_scripts():
    """列出所有可用的快速恢復腳本"""
    try:
        backup_service = DatabaseBackupService()
        disaster_recovery = DisasterRecoveryService(backup_service)
        quick_recovery = QuickRecoveryScripts(disaster_recovery)
        
        scripts = quick_recovery.list_available_scripts()
        
        click.echo("可用的快速恢復腳本:")
        click.echo("=" * 60)
        
        for script in scripts:
            click.echo(f"故障類型: {script['failure_type']}")
            click.echo(f"名稱: {script['name']}")
            click.echo(f"描述: {script['description']}")
            click.echo(f"預估時間: {script['estimated_time']}")
            click.echo(f"風險等級: {script['risk_level']}")
            click.echo("-" * 40)
            
    except Exception as e:
        click.echo(f"錯誤: {e}", err=True)
        sys.exit(1)


@cli.command()
def progress():
    """查看恢復進度統計"""
    try:
        progress_tracker = RecoveryProgressTracker()
        stats = progress_tracker.get_recovery_statistics()
        
        click.echo("恢復統計資訊:")
        click.echo("=" * 40)
        click.echo(f"總恢復次數: {stats['total_recoveries']}")
        click.echo(f"成功恢復: {stats['successful_recoveries']}")
        click.echo(f"失敗恢復: {stats['failed_recoveries']}")
        click.echo(f"進行中恢復: {stats['active_recoveries']}")
        click.echo(f"成功率: {stats['success_rate']:.1f}%")
        
        if stats['average_recovery_time_seconds']:
            avg_time = stats['average_recovery_time_seconds']
            click.echo(f"平均恢復時間: {avg_time:.1f} 秒")
        
        # 顯示活躍的恢復
        active_recoveries = progress_tracker.list_active_recoveries()
        if active_recoveries:
            click.echo(f"\n進行中的恢復 ({len(active_recoveries)}):")
            for recovery in active_recoveries:
                click.echo(f"  - {recovery.recovery_id}: {recovery.overall_progress:.1f}%")
                
    except Exception as e:
        click.echo(f"錯誤: {e}", err=True)
        sys.exit(1)


@cli.command()
def cleanup():
    """清理舊的恢復記錄"""
    try:
        progress_tracker = RecoveryProgressTracker()
        
        click.echo("清理30天前的恢復記錄...")
        progress_tracker.cleanup_old_records(days=30)
        click.echo("✓ 清理完成")
        
    except Exception as e:
        click.echo(f"錯誤: {e}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    cli()