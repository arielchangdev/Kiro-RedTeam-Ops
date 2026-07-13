#!/usr/bin/env python3
"""
配置備份和回滾命令行工具
"""

import asyncio
import argparse
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config_backup_service import ConfigBackupService
# from .rollback_manager import RollbackManager, RollbackType


class BackupCLI:
    """備份命令行介面"""
    
    def __init__(self):
        self.backup_service = ConfigBackupService()
        # self.rollback_manager = RollbackManager(self.backup_service)
    
    def create_parser(self) -> argparse.ArgumentParser:
        """建立命令行解析器"""
        parser = argparse.ArgumentParser(
            description="Red Team Automation 配置備份和回滾工具",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
使用範例:
  # 建立配置備份
  python -m src.services.backup.backup_cli backup create --description "部署前備份"
  
  # 列出所有備份
  python -m src.services.backup.backup_cli backup list
  
  # 驗證備份
  python -m src.services.backup.backup_cli backup validate <backup_id>
  
  # 還原備份
  python -m src.services.backup.backup_cli backup restore <backup_id>
  
  # 建立回滾點
  python -m src.services.backup.backup_cli rollback create --description "配置變更前"
  
  # 列出回滾點
  python -m src.services.backup.backup_cli rollback list
  
  # 執行回滾
  python -m src.services.backup.backup_cli rollback execute <rollback_id>
            """
        )
        
        subparsers = parser.add_subparsers(dest='command', help='可用命令')
        
        # 備份命令
        backup_parser = subparsers.add_parser('backup', help='配置備份管理')
        backup_subparsers = backup_parser.add_subparsers(dest='backup_action', help='備份操作')
        
        # 備份 - 建立
        create_parser = backup_subparsers.add_parser('create', help='建立配置備份')
        create_parser.add_argument('--description', '-d', help='備份描述')
        
        # 備份 - 列出
        list_parser = backup_subparsers.add_parser('list', help='列出配置備份')
        list_parser.add_argument('--limit', '-l', type=int, help='限制顯示數量')
        
        # 備份 - 驗證
        validate_parser = backup_subparsers.add_parser('validate', help='驗證配置備份')
        validate_parser.add_argument('backup_id', help='備份ID')
        
        # 備份 - 還原
        restore_parser = backup_subparsers.add_parser('restore', help='還原配置備份')
        restore_parser.add_argument('backup_id', help='備份ID')
        restore_parser.add_argument('--target-path', help='還原目標路徑')
        restore_parser.add_argument('--dry-run', action='store_true', help='乾跑模式')
        
        # 備份 - 刪除
        delete_parser = backup_subparsers.add_parser('delete', help='刪除配置備份')
        delete_parser.add_argument('backup_id', help='備份ID')
        delete_parser.add_argument('--force', action='store_true', help='強制刪除')
        
        # 備份 - 清理
        cleanup_parser = backup_subparsers.add_parser('cleanup', help='清理過期備份')
        cleanup_parser.add_argument('--retention-days', type=int, default=30, help='保留天數')
        
        # 回滾命令
        rollback_parser = subparsers.add_parser('rollback', help='回滾點管理')
        rollback_subparsers = rollback_parser.add_subparsers(dest='rollback_action', help='回滾操作')
        
        # 回滾 - 建立
        create_rollback_parser = rollback_subparsers.add_parser('create', help='建立回滾點')
        create_rollback_parser.add_argument('--description', '-d', required=True, help='回滾點描述')
        create_rollback_parser.add_argument('--type', choices=['config', 'full', 'selective'], 
                                          default='config', help='回滾類型')
        create_rollback_parser.add_argument('--created-by', default='cli', help='建立者')
        
        # 回滾 - 列出
        list_rollback_parser = rollback_subparsers.add_parser('list', help='列出回滾點')
        list_rollback_parser.add_argument('--limit', '-l', type=int, help='限制顯示數量')
        
        # 回滾 - 詳情
        info_rollback_parser = rollback_subparsers.add_parser('info', help='回滾點詳情')
        info_rollback_parser.add_argument('rollback_id', help='回滾點ID')
        
        # 回滾 - 驗證
        validate_rollback_parser = rollback_subparsers.add_parser('validate', help='驗證回滾點')
        validate_rollback_parser.add_argument('rollback_id', help='回滾點ID')
        
        # 回滾 - 執行
        execute_rollback_parser = rollback_subparsers.add_parser('execute', help='執行回滾')
        execute_rollback_parser.add_argument('rollback_id', help='回滾點ID')
        execute_rollback_parser.add_argument('--force', action='store_true', help='強制執行')
        execute_rollback_parser.add_argument('--no-backup', action='store_true', help='不建立預回滾備份')
        
        # 回滾 - 刪除
        delete_rollback_parser = rollback_subparsers.add_parser('delete', help='刪除回滾點')
        delete_rollback_parser.add_argument('rollback_id', help='回滾點ID')
        delete_rollback_parser.add_argument('--force', action='store_true', help='強制刪除')
        
        # 回滾 - 清理
        cleanup_rollback_parser = rollback_subparsers.add_parser('cleanup', help='清理過期回滾點')
        cleanup_rollback_parser.add_argument('--retention-days', type=int, default=30, help='保留天數')
        
        # 操作命令
        operation_parser = subparsers.add_parser('operation', help='回滾操作管理')
        operation_subparsers = operation_parser.add_subparsers(dest='operation_action', help='操作管理')
        
        # 操作 - 列出
        list_operation_parser = operation_subparsers.add_parser('list', help='列出回滾操作')
        list_operation_parser.add_argument('--limit', '-l', type=int, help='限制顯示數量')
        
        # 操作 - 詳情
        info_operation_parser = operation_subparsers.add_parser('info', help='操作詳情')
        info_operation_parser.add_argument('operation_id', help='操作ID')
        
        return parser
    
    async def handle_backup_create(self, args) -> int:
        """處理建立備份命令"""
        try:
            print("正在建立配置備份...")
            result = await self.backup_service.create_config_backup(args.description)
            
            if result.success:
                print(f"✅ 備份建立成功!")
                print(f"   備份ID: {result.backup_id}")
                print(f"   備份路徑: {result.backup_path}")
                print(f"   項目數量: {result.items_count}")
                print(f"   總大小: {result.total_size_bytes / 1024 / 1024:.2f} MB")
                print(f"   耗時: {result.duration_seconds:.2f} 秒")
                return 0
            else:
                print(f"❌ 備份建立失敗: {result.error_message}")
                return 1
                
        except Exception as e:
            print(f"❌ 建立備份時發生錯誤: {e}")
            return 1
    
    async def handle_backup_list(self, args) -> int:
        """處理列出備份命令"""
        try:
            backups = await self.backup_service.list_config_backups()
            
            if args.limit:
                backups = backups[:args.limit]
            
            if not backups:
                print("📝 沒有找到配置備份")
                return 0
            
            print(f"📋 配置備份列表 (共 {len(backups)} 個):")
            print("-" * 80)
            
            for backup in backups:
                timestamp = datetime.fromisoformat(backup['timestamp'])
                size_mb = backup['total_size_bytes'] / 1024 / 1024
                status = "✅" if backup['success'] else "❌"
                
                print(f"{status} {backup['backup_id']}")
                print(f"   時間: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   項目: {backup['items_count']} 個")
                print(f"   大小: {size_mb:.2f} MB")
                print(f"   路徑: {backup['backup_path']}")
                print()
            
            return 0
            
        except Exception as e:
            print(f"❌ 列出備份時發生錯誤: {e}")
            return 1
    
    async def handle_backup_validate(self, args) -> int:
        """處理驗證備份命令"""
        try:
            print(f"正在驗證備份: {args.backup_id}")
            result = await self.backup_service.validate_config_backup(args.backup_id)
            
            if result.success:
                print(f"✅ 備份驗證通過!")
                print(f"   有效項目: {result.valid_items}")
                print(f"   無效項目: {result.invalid_items}")
                print(f"   遺失項目: {result.missing_items}")
                print(f"   損毀項目: {result.corrupted_items}")
                
                if result.warnings:
                    print("⚠️  警告:")
                    for warning in result.warnings:
                        print(f"   - {warning}")
                
                return 0
            else:
                print(f"❌ 備份驗證失敗!")
                for error in result.errors:
                    print(f"   - {error}")
                return 1
                
        except Exception as e:
            print(f"❌ 驗證備份時發生錯誤: {e}")
            return 1
    
    async def handle_backup_restore(self, args) -> int:
        """處理還原備份命令"""
        try:
            if args.dry_run:
                print(f"正在執行乾跑還原: {args.backup_id}")
            else:
                print(f"正在還原備份: {args.backup_id}")
                
                # 確認操作
                if not args.dry_run:
                    confirm = input("⚠️  這將覆蓋現有配置檔案，確定要繼續嗎? (y/N): ")
                    if confirm.lower() != 'y':
                        print("操作已取消")
                        return 0
            
            result = await self.backup_service.restore_config_backup(
                args.backup_id,
                target_path=args.target_path,
                dry_run=args.dry_run
            )
            
            if result.success:
                if args.dry_run:
                    print(f"✅ 乾跑還原完成!")
                else:
                    print(f"✅ 備份還原成功!")
                
                print(f"   還原項目: {result.restored_items}")
                print(f"   失敗項目: {result.failed_items}")
                print(f"   耗時: {result.duration_seconds:.2f} 秒")
                
                if result.failed_files:
                    print("⚠️  失敗檔案:")
                    for file_path in result.failed_files:
                        print(f"   - {file_path}")
                
                return 0
            else:
                print(f"❌ 備份還原失敗: {result.error_message}")
                return 1
                
        except Exception as e:
            print(f"❌ 還原備份時發生錯誤: {e}")
            return 1
    
    async def handle_backup_delete(self, args) -> int:
        """處理刪除備份命令"""
        try:
            if not args.force:
                confirm = input(f"確定要刪除備份 {args.backup_id} 嗎? (y/N): ")
                if confirm.lower() != 'y':
                    print("操作已取消")
                    return 0
            
            success = await self.backup_service.delete_config_backup(args.backup_id)
            
            if success:
                print(f"✅ 備份已刪除: {args.backup_id}")
                return 0
            else:
                print(f"❌ 刪除備份失敗: {args.backup_id}")
                return 1
                
        except Exception as e:
            print(f"❌ 刪除備份時發生錯誤: {e}")
            return 1
    
    async def handle_backup_cleanup(self, args) -> int:
        """處理清理備份命令"""
        try:
            print(f"正在清理超過 {args.retention_days} 天的備份...")
            deleted_count = await self.backup_service.cleanup_old_config_backups(args.retention_days)
            
            print(f"✅ 清理完成，刪除了 {deleted_count} 個過期備份")
            return 0
            
        except Exception as e:
            print(f"❌ 清理備份時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_create(self, args) -> int:
        """處理建立回滾點命令"""
        try:
            # 轉換回滾類型
            rollback_type_map = {
                'config': RollbackType.CONFIGURATION,
                'full': RollbackType.FULL_SYSTEM,
                'selective': RollbackType.SELECTIVE
            }
            rollback_type = rollback_type_map[args.type]
            
            print("正在建立回滾點...")
            rollback_point = await self.rollback_manager.create_rollback_point(
                description=args.description,
                rollback_type=rollback_type,
                created_by=args.created_by
            )
            
            print(f"✅ 回滾點建立成功!")
            print(f"   回滾點ID: {rollback_point.rollback_id}")
            print(f"   描述: {rollback_point.description}")
            print(f"   類型: {rollback_point.rollback_type.value}")
            print(f"   備份ID: {rollback_point.backup_id}")
            print(f"   建立時間: {rollback_point.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   受影響組件: {', '.join(rollback_point.affected_components)}")
            
            return 0
            
        except Exception as e:
            print(f"❌ 建立回滾點時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_list(self, args) -> int:
        """處理列出回滾點命令"""
        try:
            rollback_points = self.rollback_manager.list_rollback_points(args.limit)
            
            if not rollback_points:
                print("📝 沒有找到回滾點")
                return 0
            
            print(f"📋 回滾點列表 (共 {len(rollback_points)} 個):")
            print("-" * 80)
            
            for point in rollback_points:
                print(f"🔄 {point.rollback_id}")
                print(f"   描述: {point.description}")
                print(f"   類型: {point.rollback_type.value}")
                print(f"   時間: {point.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   建立者: {point.created_by}")
                print(f"   備份ID: {point.backup_id}")
                print(f"   組件: {', '.join(point.affected_components)}")
                print()
            
            return 0
            
        except Exception as e:
            print(f"❌ 列出回滾點時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_info(self, args) -> int:
        """處理回滾點詳情命令"""
        try:
            rollback_point = self.rollback_manager.get_rollback_point(args.rollback_id)
            
            if not rollback_point:
                print(f"❌ 找不到回滾點: {args.rollback_id}")
                return 1
            
            print(f"🔄 回滾點詳情: {rollback_point.rollback_id}")
            print("-" * 50)
            print(f"描述: {rollback_point.description}")
            print(f"類型: {rollback_point.rollback_type.value}")
            print(f"建立時間: {rollback_point.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"建立者: {rollback_point.created_by}")
            print(f"備份ID: {rollback_point.backup_id}")
            
            if rollback_point.pre_rollback_backup_id:
                print(f"預回滾備份ID: {rollback_point.pre_rollback_backup_id}")
            
            print(f"受影響組件:")
            for component in rollback_point.affected_components:
                print(f"  - {component}")
            
            print(f"系統狀態快照:")
            if rollback_point.system_state:
                for key, value in rollback_point.system_state.items():
                    if key == 'environment_variables':
                        print(f"  {key}: {len(value)} 個環境變數")
                    elif isinstance(value, list):
                        print(f"  {key}: {len(value)} 個項目")
                    else:
                        print(f"  {key}: {value}")
            
            return 0
            
        except Exception as e:
            print(f"❌ 取得回滾點詳情時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_validate(self, args) -> int:
        """處理驗證回滾點命令"""
        try:
            print(f"正在驗證回滾點: {args.rollback_id}")
            result = await self.rollback_manager.validate_rollback(args.rollback_id)
            
            print(f"📊 驗證結果:")
            print(f"   有效: {'✅' if result.is_valid else '❌'}")
            print(f"   可回滾: {'✅' if result.can_rollback else '❌'}")
            print(f"   估算時間: {result.estimated_duration_minutes:.1f} 分鐘")
            print(f"   需要停機: {'是' if result.required_downtime else '否'}")
            
            if result.affected_services:
                print(f"   受影響服務: {', '.join(result.affected_services)}")
            
            if result.validation_errors:
                print("❌ 驗證錯誤:")
                for error in result.validation_errors:
                    print(f"   - {error}")
            
            if result.validation_warnings:
                print("⚠️  驗證警告:")
                for warning in result.validation_warnings:
                    print(f"   - {warning}")
            
            return 0 if result.can_rollback else 1
            
        except Exception as e:
            print(f"❌ 驗證回滾點時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_execute(self, args) -> int:
        """處理執行回滾命令"""
        try:
            if not args.force:
                # 先驗證回滾點
                validation = await self.rollback_manager.validate_rollback(args.rollback_id)
                
                if not validation.can_rollback:
                    print("❌ 回滾點驗證失敗，無法執行回滾:")
                    for error in validation.validation_errors:
                        print(f"   - {error}")
                    return 1
                
                # 顯示警告資訊
                if validation.validation_warnings:
                    print("⚠️  警告:")
                    for warning in validation.validation_warnings:
                        print(f"   - {warning}")
                
                print(f"📊 回滾資訊:")
                print(f"   估算時間: {validation.estimated_duration_minutes:.1f} 分鐘")
                print(f"   需要停機: {'是' if validation.required_downtime else '否'}")
                print(f"   受影響服務: {', '.join(validation.affected_services)}")
                
                confirm = input("⚠️  確定要執行回滾嗎? 這將改變系統配置 (y/N): ")
                if confirm.lower() != 'y':
                    print("操作已取消")
                    return 0
            
            print(f"正在執行回滾: {args.rollback_id}")
            
            operation = await self.rollback_manager.execute_rollback(
                args.rollback_id,
                force=args.force,
                create_pre_rollback_backup=not args.no_backup
            )
            
            if operation.status.value == "completed":
                print(f"✅ 回滾執行成功!")
                print(f"   操作ID: {operation.operation_id}")
                print(f"   耗時: {operation.duration_seconds:.2f} 秒")
                
                if operation.rollback_log:
                    print("📝 執行日誌:")
                    for log_entry in operation.rollback_log[-5:]:  # 顯示最後5條日誌
                        print(f"   {log_entry}")
                
                return 0
            else:
                print(f"❌ 回滾執行失敗!")
                print(f"   狀態: {operation.status.value}")
                print(f"   錯誤: {operation.error_message}")
                
                if operation.rollback_log:
                    print("📝 執行日誌:")
                    for log_entry in operation.rollback_log:
                        print(f"   {log_entry}")
                
                return 1
                
        except Exception as e:
            print(f"❌ 執行回滾時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_delete(self, args) -> int:
        """處理刪除回滾點命令"""
        try:
            if not args.force:
                confirm = input(f"確定要刪除回滾點 {args.rollback_id} 嗎? (y/N): ")
                if confirm.lower() != 'y':
                    print("操作已取消")
                    return 0
            
            success = await self.rollback_manager.delete_rollback_point(args.rollback_id)
            
            if success:
                print(f"✅ 回滾點已刪除: {args.rollback_id}")
                return 0
            else:
                print(f"❌ 刪除回滾點失敗: {args.rollback_id}")
                return 1
                
        except Exception as e:
            print(f"❌ 刪除回滾點時發生錯誤: {e}")
            return 1
    
    async def handle_rollback_cleanup(self, args) -> int:
        """處理清理回滾點命令"""
        try:
            print(f"正在清理超過 {args.retention_days} 天的回滾點...")
            deleted_count = await self.rollback_manager.cleanup_old_rollback_points(args.retention_days)
            
            print(f"✅ 清理完成，刪除了 {deleted_count} 個過期回滾點")
            return 0
            
        except Exception as e:
            print(f"❌ 清理回滾點時發生錯誤: {e}")
            return 1
    
    async def handle_operation_list(self, args) -> int:
        """處理列出操作命令"""
        try:
            operations = self.rollback_manager.list_rollback_operations(args.limit)
            
            if not operations:
                print("📝 沒有找到回滾操作")
                return 0
            
            print(f"📋 回滾操作列表 (共 {len(operations)} 個):")
            print("-" * 80)
            
            for operation in operations:
                status_icon = {
                    "completed": "✅",
                    "failed": "❌",
                    "in_progress": "🔄",
                    "pending": "⏳",
                    "cancelled": "🚫"
                }.get(operation.status.value, "❓")
                
                print(f"{status_icon} {operation.operation_id}")
                print(f"   回滾點: {operation.rollback_point_id}")
                print(f"   狀態: {operation.status.value}")
                print(f"   時間: {operation.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"   進度: {operation.progress_percentage:.1f}%")
                print(f"   耗時: {operation.duration_seconds:.2f} 秒")
                
                if operation.error_message:
                    print(f"   錯誤: {operation.error_message}")
                
                print()
            
            return 0
            
        except Exception as e:
            print(f"❌ 列出操作時發生錯誤: {e}")
            return 1
    
    async def handle_operation_info(self, args) -> int:
        """處理操作詳情命令"""
        try:
            operation = self.rollback_manager.get_rollback_operation(args.operation_id)
            
            if not operation:
                print(f"❌ 找不到操作: {args.operation_id}")
                return 1
            
            status_icon = {
                "completed": "✅",
                "failed": "❌",
                "in_progress": "🔄",
                "pending": "⏳",
                "cancelled": "🚫"
            }.get(operation.status.value, "❓")
            
            print(f"{status_icon} 操作詳情: {operation.operation_id}")
            print("-" * 50)
            print(f"回滾點ID: {operation.rollback_point_id}")
            print(f"狀態: {operation.status.value}")
            print(f"開始時間: {operation.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"當前步驟: {operation.current_step}")
            print(f"進度: {operation.completed_steps}/{operation.total_steps} ({operation.progress_percentage:.1f}%)")
            print(f"耗時: {operation.duration_seconds:.2f} 秒")
            
            if operation.error_message:
                print(f"錯誤訊息: {operation.error_message}")
            
            if operation.rollback_log:
                print("執行日誌:")
                for log_entry in operation.rollback_log:
                    print(f"  {log_entry}")
            
            return 0
            
        except Exception as e:
            print(f"❌ 取得操作詳情時發生錯誤: {e}")
            return 1
    
    async def run(self, args: Optional[list] = None) -> int:
        """執行命令行工具"""
        parser = self.create_parser()
        parsed_args = parser.parse_args(args)
        
        if not parsed_args.command:
            parser.print_help()
            return 1
        
        try:
            # 備份命令
            if parsed_args.command == 'backup':
                if parsed_args.backup_action == 'create':
                    return await self.handle_backup_create(parsed_args)
                elif parsed_args.backup_action == 'list':
                    return await self.handle_backup_list(parsed_args)
                elif parsed_args.backup_action == 'validate':
                    return await self.handle_backup_validate(parsed_args)
                elif parsed_args.backup_action == 'restore':
                    return await self.handle_backup_restore(parsed_args)
                elif parsed_args.backup_action == 'delete':
                    return await self.handle_backup_delete(parsed_args)
                elif parsed_args.backup_action == 'cleanup':
                    return await self.handle_backup_cleanup(parsed_args)
                else:
                    print("❌ 未知的備份操作")
                    return 1
            
            # 回滾命令
            elif parsed_args.command == 'rollback':
                if parsed_args.rollback_action == 'create':
                    return await self.handle_rollback_create(parsed_args)
                elif parsed_args.rollback_action == 'list':
                    return await self.handle_rollback_list(parsed_args)
                elif parsed_args.rollback_action == 'info':
                    return await self.handle_rollback_info(parsed_args)
                elif parsed_args.rollback_action == 'validate':
                    return await self.handle_rollback_validate(parsed_args)
                elif parsed_args.rollback_action == 'execute':
                    return await self.handle_rollback_execute(parsed_args)
                elif parsed_args.rollback_action == 'delete':
                    return await self.handle_rollback_delete(parsed_args)
                elif parsed_args.rollback_action == 'cleanup':
                    return await self.handle_rollback_cleanup(parsed_args)
                else:
                    print("❌ 未知的回滾操作")
                    return 1
            
            # 操作命令
            elif parsed_args.command == 'operation':
                if parsed_args.operation_action == 'list':
                    return await self.handle_operation_list(parsed_args)
                elif parsed_args.operation_action == 'info':
                    return await self.handle_operation_info(parsed_args)
                else:
                    print("❌ 未知的操作命令")
                    return 1
            
            else:
                print("❌ 未知的命令")
                return 1
                
        except KeyboardInterrupt:
            print("\n操作已中斷")
            return 130
        except Exception as e:
            print(f"❌ 執行命令時發生未預期的錯誤: {e}")
            return 1


async def main():
    """主函數"""
    cli = BackupCLI()
    exit_code = await cli.run()
    sys.exit(exit_code)


if __name__ == '__main__':
    asyncio.run(main())