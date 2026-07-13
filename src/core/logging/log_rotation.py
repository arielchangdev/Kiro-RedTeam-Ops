"""
日誌輪轉管理器
處理日誌檔案的自動輪轉、壓縮和清理
"""

import os
import gzip
import shutil
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Callable
import logging
import glob
import json

from .log_config import LogConfig, LogCategory


class LogRotationManager:
    """日誌輪轉管理器"""
    
    def __init__(self, config: LogConfig):
        self.config = config
        self.running = False
        self.rotation_thread: Optional[threading.Thread] = None
        self.rotation_callbacks: List[Callable] = []
        
    def start(self) -> None:
        """啟動自動輪轉"""
        if not self.running:
            self.running = True
            self.rotation_thread = threading.Thread(target=self._rotation_loop, daemon=True)
            self.rotation_thread.start()
    
    def stop(self) -> None:
        """停止自動輪轉"""
        self.running = False
        if self.rotation_thread:
            self.rotation_thread.join(timeout=5.0)
    
    def add_rotation_callback(self, callback: Callable) -> None:
        """添加輪轉回調函數"""
        self.rotation_callbacks.append(callback)
    
    def _rotation_loop(self) -> None:
        """輪轉循環"""
        while self.running:
            try:
                # 檢查每個分類的日誌檔案
                for category in LogCategory:
                    self._check_and_rotate_category(category)
                
                # 清理舊檔案
                self._cleanup_old_files()
                
                # 等待下次檢查（每小時檢查一次）
                time.sleep(3600)
                
            except Exception as e:
                print(f"日誌輪轉錯誤: {e}")
                time.sleep(60)  # 錯誤時等待1分鐘再重試
    
    def _check_and_rotate_category(self, category: LogCategory) -> None:
        """檢查並輪轉特定分類的日誌"""
        if not self.config.is_rotation_enabled(category):
            return
        
        log_file = self.config.get_log_file_path(category)
        if not os.path.exists(log_file):
            return
        
        # 檢查檔案大小
        file_size = os.path.getsize(log_file)
        if file_size >= self.config.rotation_config.max_bytes:
            self._rotate_file(log_file, category)
        
        # 檢查時間輪轉
        if self._should_rotate_by_time(log_file):
            self._rotate_file(log_file, category)
    
    def _should_rotate_by_time(self, log_file: str) -> bool:
        """檢查是否應該按時間輪轉"""
        if not os.path.exists(log_file):
            return False
        
        # 取得檔案修改時間
        mtime = datetime.fromtimestamp(os.path.getmtime(log_file))
        now = datetime.now()
        
        # 根據輪轉配置檢查
        when = self.config.rotation_config.when
        interval = self.config.rotation_config.interval
        
        if when == "midnight":
            # 每日午夜輪轉
            if mtime.date() < now.date():
                return True
        elif when == "H":
            # 每小時輪轉
            if (now - mtime).total_seconds() >= interval * 3600:
                return True
        elif when == "D":
            # 每日輪轉
            if (now - mtime).days >= interval:
                return True
        elif when.startswith("W"):
            # 每週輪轉
            weekday = int(when[1])
            if mtime.weekday() == weekday and (now - mtime).days >= 7 * interval:
                return True
        
        return False
    
    def _rotate_file(self, log_file: str, category: LogCategory) -> None:
        """輪轉日誌檔案"""
        try:
            # 生成輪轉檔案名
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            rotated_file = f"{log_file}.{timestamp}"
            
            # 移動當前檔案
            shutil.move(log_file, rotated_file)
            
            # 壓縮檔案
            compressed_file = f"{rotated_file}.gz"
            with open(rotated_file, 'rb') as f_in:
                with gzip.open(compressed_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # 刪除未壓縮檔案
            os.remove(rotated_file)
            
            # 呼叫回調函數
            for callback in self.rotation_callbacks:
                try:
                    callback(category, compressed_file)
                except Exception as e:
                    print(f"輪轉回調錯誤: {e}")
            
            print(f"日誌輪轉完成: {category.value} -> {compressed_file}")
            
        except Exception as e:
            print(f"日誌輪轉失敗 {log_file}: {e}")
    
    def _cleanup_old_files(self) -> None:
        """清理舊的日誌檔案"""
        for category in LogCategory:
            self._cleanup_category_files(category)
    
    def _cleanup_category_files(self, category: LogCategory) -> None:
        """清理特定分類的舊檔案"""
        log_file = self.config.get_log_file_path(category)
        log_dir = os.path.dirname(log_file)
        base_name = os.path.basename(log_file)
        
        # 找到所有相關的輪轉檔案
        pattern = f"{log_file}.*"
        rotated_files = glob.glob(pattern)
        
        # 按修改時間排序
        rotated_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        
        # 保留指定數量的檔案
        max_files = self.config.rotation_config.backup_count
        if len(rotated_files) > max_files:
            files_to_delete = rotated_files[max_files:]
            for file_path in files_to_delete:
                try:
                    os.remove(file_path)
                    print(f"刪除舊日誌檔案: {file_path}")
                except Exception as e:
                    print(f"刪除檔案失敗 {file_path}: {e}")
        
        # 根據保留天數清理（如果配置了）
        category_config = self.config.category_configs.get(category, {})
        retention_days = category_config.get('retention_days')
        if retention_days:
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            for file_path in rotated_files:
                try:
                    mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    if mtime < cutoff_date:
                        os.remove(file_path)
                        print(f"刪除過期日誌檔案: {file_path}")
                except Exception as e:
                    print(f"刪除過期檔案失敗 {file_path}: {e}")
    
    def force_rotate_all(self) -> None:
        """強制輪轉所有日誌檔案"""
        for category in LogCategory:
            if self.config.is_rotation_enabled(category):
                log_file = self.config.get_log_file_path(category)
                if os.path.exists(log_file):
                    self._rotate_file(log_file, category)
    
    def get_rotation_stats(self) -> Dict[str, any]:
        """取得輪轉統計資訊"""
        stats = {
            'running': self.running,
            'categories': {}
        }
        
        for category in LogCategory:
            log_file = self.config.get_log_file_path(category)
            log_dir = os.path.dirname(log_file)
            
            # 統計檔案
            pattern = f"{log_file}.*"
            rotated_files = glob.glob(pattern)
            
            total_size = 0
            file_count = len(rotated_files)
            
            for file_path in rotated_files:
                if os.path.exists(file_path):
                    total_size += os.path.getsize(file_path)
            
            # 當前檔案資訊
            current_size = 0
            if os.path.exists(log_file):
                current_size = os.path.getsize(log_file)
            
            stats['categories'][category.value] = {
                'current_file_size': current_size,
                'rotated_file_count': file_count,
                'total_rotated_size': total_size,
                'rotation_enabled': self.config.is_rotation_enabled(category)
            }
        
        return stats


class LogArchiver:
    """日誌歸檔器"""
    
    def __init__(self, config: LogConfig, archive_dir: str = "logs/archive"):
        self.config = config
        self.archive_dir = archive_dir
        os.makedirs(archive_dir, exist_ok=True)
    
    def archive_logs(self, 
                    start_date: datetime,
                    end_date: datetime,
                    categories: Optional[List[LogCategory]] = None) -> str:
        """歸檔指定時間範圍的日誌"""
        if categories is None:
            categories = list(LogCategory)
        
        # 建立歸檔檔案名
        archive_name = f"logs_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.tar.gz"
        archive_path = os.path.join(self.archive_dir, archive_name)
        
        import tarfile
        
        with tarfile.open(archive_path, 'w:gz') as tar:
            for category in categories:
                log_file = self.config.get_log_file_path(category)
                log_dir = os.path.dirname(log_file)
                
                # 找到時間範圍內的檔案
                pattern = f"{log_file}.*"
                files = glob.glob(pattern)
                
                for file_path in files:
                    if self._is_file_in_range(file_path, start_date, end_date):
                        arcname = os.path.relpath(file_path, self.config.log_dir)
                        tar.add(file_path, arcname=arcname)
        
        return archive_path
    
    def _is_file_in_range(self, file_path: str, start_date: datetime, end_date: datetime) -> bool:
        """檢查檔案是否在指定時間範圍內"""
        try:
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            return start_date <= mtime <= end_date
        except:
            return False
    
    def list_archives(self) -> List[Dict[str, any]]:
        """列出所有歸檔檔案"""
        archives = []
        pattern = os.path.join(self.archive_dir, "logs_*.tar.gz")
        
        for archive_path in glob.glob(pattern):
            stat = os.stat(archive_path)
            archives.append({
                'name': os.path.basename(archive_path),
                'path': archive_path,
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat()
            })
        
        return sorted(archives, key=lambda x: x['created'], reverse=True)
    
    def extract_archive(self, archive_name: str, extract_dir: str) -> None:
        """解壓縮歸檔檔案"""
        archive_path = os.path.join(self.archive_dir, archive_name)
        
        import tarfile
        
        with tarfile.open(archive_path, 'r:gz') as tar:
            tar.extractall(extract_dir)


class LogMonitor:
    """日誌監控器 - 監控日誌檔案的變化和異常"""
    
    def __init__(self, config: LogConfig):
        self.config = config
        self.monitoring = False
        self.monitor_thread: Optional[threading.Thread] = None
        self.alert_callbacks: List[Callable] = []
        self.last_sizes: Dict[str, int] = {}
    
    def start_monitoring(self) -> None:
        """開始監控"""
        if not self.monitoring:
            self.monitoring = True
            self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
            self.monitor_thread.start()
    
    def stop_monitoring(self) -> None:
        """停止監控"""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5.0)
    
    def add_alert_callback(self, callback: Callable) -> None:
        """添加警報回調"""
        self.alert_callbacks.append(callback)
    
    def _monitor_loop(self) -> None:
        """監控循環"""
        while self.monitoring:
            try:
                for category in LogCategory:
                    self._check_log_file(category)
                
                time.sleep(60)  # 每分鐘檢查一次
                
            except Exception as e:
                print(f"日誌監控錯誤: {e}")
                time.sleep(30)
    
    def _check_log_file(self, category: LogCategory) -> None:
        """檢查日誌檔案"""
        log_file = self.config.get_log_file_path(category)
        
        if not os.path.exists(log_file):
            return
        
        current_size = os.path.getsize(log_file)
        last_size = self.last_sizes.get(log_file, 0)
        
        # 檢查檔案大小異常增長
        if current_size > last_size:
            growth = current_size - last_size
            if growth > 10 * 1024 * 1024:  # 10MB
                self._trigger_alert(
                    'rapid_growth',
                    f"日誌檔案快速增長: {category.value} (+{growth/1024/1024:.1f}MB)"
                )
        
        # 檢查檔案大小是否接近限制
        max_size = self.config.rotation_config.max_bytes
        if current_size > max_size * 0.9:  # 90%
            self._trigger_alert(
                'size_warning',
                f"日誌檔案接近大小限制: {category.value} ({current_size/1024/1024:.1f}MB)"
            )
        
        self.last_sizes[log_file] = current_size
    
    def _trigger_alert(self, alert_type: str, message: str) -> None:
        """觸發警報"""
        alert_data = {
            'type': alert_type,
            'message': message,
            'timestamp': datetime.now().isoformat()
        }
        
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                print(f"警報回調錯誤: {e}")