"""
日誌聚合器
收集、查詢和分析來自多個來源的日誌
"""

import os
import json
import gzip
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Iterator, Union
from pathlib import Path
import re
import glob
from dataclasses import dataclass
from enum import Enum

from .log_config import LogConfig, LogLevel, LogCategory


@dataclass
class LogQuery:
    """日誌查詢條件"""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    levels: Optional[List[LogLevel]] = None
    categories: Optional[List[LogCategory]] = None
    keywords: Optional[List[str]] = None
    regex_pattern: Optional[str] = None
    limit: int = 1000
    offset: int = 0
    sort_desc: bool = True


@dataclass
class LogEntry:
    """日誌條目"""
    timestamp: datetime
    level: LogLevel
    category: LogCategory
    logger: str
    message: str
    module: Optional[str] = None
    function: Optional[str] = None
    line_number: Optional[int] = None
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    exercise_id: Optional[str] = None
    extra_data: Optional[Dict[str, Any]] = None
    tags: Optional[List[str]] = None
    file_path: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典"""
        return {
            'timestamp': self.timestamp.isoformat(),
            'level': self.level.value,
            'category': self.category.value,
            'logger': self.logger,
            'message': self.message,
            'module': self.module,
            'function': self.function,
            'line_number': self.line_number,
            'request_id': self.request_id,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'exercise_id': self.exercise_id,
            'extra_data': self.extra_data,
            'tags': self.tags,
            'file_path': self.file_path
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LogEntry':
        """從字典建立"""
        if isinstance(data.get('timestamp'), str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        if isinstance(data.get('level'), str):
            data['level'] = LogLevel(data['level'])
        if isinstance(data.get('category'), str):
            data['category'] = LogCategory(data['category'])
        
        return cls(**data)


class LogParser:
    """日誌解析器"""
    
    def __init__(self):
        # JSON格式的正則表達式
        self.json_pattern = re.compile(r'^\s*\{.*\}\s*$')
        
        # 標準格式的正則表達式
        self.standard_pattern = re.compile(
            r'(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d{3})?)\s*-\s*'
            r'(?P<logger>[^\s]+)\s*-\s*'
            r'(?P<level>[A-Z]+)\s*-\s*'
            r'(?:\[(?P<category>[^\]]+)\]\s*-\s*)?'
            r'(?P<message>.*)'
        )
    
    def parse_line(self, line: str, file_path: Optional[str] = None) -> Optional[LogEntry]:
        """解析日誌行"""
        line = line.strip()
        if not line:
            return None
        
        # 嘗試解析JSON格式
        if self.json_pattern.match(line):
            return self._parse_json_line(line, file_path)
        
        # 嘗試解析標準格式
        return self._parse_standard_line(line, file_path)
    
    def _parse_json_line(self, line: str, file_path: Optional[str] = None) -> Optional[LogEntry]:
        """解析JSON格式的日誌行"""
        try:
            data = json.loads(line)
            
            # 轉換時間戳
            timestamp_str = data.get('timestamp', '')
            if timestamp_str:
                timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                timestamp = datetime.now()
            
            # 轉換級別
            level_str = data.get('level', 'INFO')
            try:
                level = LogLevel(level_str)
            except ValueError:
                level = LogLevel.INFO
            
            # 轉換分類
            category_str = data.get('category', 'system')
            try:
                category = LogCategory(category_str)
            except ValueError:
                category = LogCategory.SYSTEM
            
            return LogEntry(
                timestamp=timestamp,
                level=level,
                category=category,
                logger=data.get('logger', ''),
                message=data.get('message', ''),
                module=data.get('module'),
                function=data.get('function'),
                line_number=data.get('line'),
                request_id=data.get('request_id'),
                user_id=data.get('user_id'),
                session_id=data.get('session_id'),
                exercise_id=data.get('exercise_id'),
                extra_data=data.get('extra'),
                tags=data.get('tags'),
                file_path=file_path
            )
            
        except (json.JSONDecodeError, ValueError) as e:
            return None
    
    def _parse_standard_line(self, line: str, file_path: Optional[str] = None) -> Optional[LogEntry]:
        """解析標準格式的日誌行"""
        match = self.standard_pattern.match(line)
        if not match:
            return None
        
        try:
            # 解析時間戳
            timestamp_str = match.group('timestamp')
            timestamp = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
            
            # 解析級別
            level_str = match.group('level')
            try:
                level = LogLevel(level_str)
            except ValueError:
                level = LogLevel.INFO
            
            # 解析分類
            category_str = match.group('category') or 'system'
            try:
                category = LogCategory(category_str)
            except ValueError:
                category = LogCategory.SYSTEM
            
            return LogEntry(
                timestamp=timestamp,
                level=level,
                category=category,
                logger=match.group('logger'),
                message=match.group('message'),
                file_path=file_path
            )
            
        except ValueError:
            return None


class LogAggregator:
    """日誌聚合器"""
    
    def __init__(self, config: LogConfig):
        self.config = config
        self.parser = LogParser()
    
    def query_logs(self, query: LogQuery) -> List[LogEntry]:
        """查詢日誌"""
        entries = []
        
        # 取得要查詢的檔案列表
        files_to_search = self._get_files_to_search(query)
        
        # 解析每個檔案
        for file_path in files_to_search:
            file_entries = self._parse_log_file(file_path, query)
            entries.extend(file_entries)
        
        # 排序
        entries.sort(key=lambda x: x.timestamp, reverse=query.sort_desc)
        
        # 應用分頁
        start_idx = query.offset
        end_idx = start_idx + query.limit
        
        return entries[start_idx:end_idx]
    
    def _get_files_to_search(self, query: LogQuery) -> List[str]:
        """取得要搜尋的檔案列表"""
        files = []
        
        # 確定要搜尋的分類
        categories = query.categories or list(LogCategory)
        
        for category in categories:
            # 當前日誌檔案
            current_file = self.config.get_log_file_path(category)
            if os.path.exists(current_file):
                files.append(current_file)
            
            # 輪轉的日誌檔案
            pattern = f"{current_file}.*"
            rotated_files = glob.glob(pattern)
            files.extend(rotated_files)
        
        # 根據時間範圍過濾檔案
        if query.start_time or query.end_time:
            files = self._filter_files_by_time(files, query.start_time, query.end_time)
        
        return files
    
    def _filter_files_by_time(self, 
                             files: List[str], 
                             start_time: Optional[datetime], 
                             end_time: Optional[datetime]) -> List[str]:
        """根據時間範圍過濾檔案"""
        filtered_files = []
        
        for file_path in files:
            if not os.path.exists(file_path):
                continue
            
            # 取得檔案修改時間
            mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
            
            # 檢查時間範圍
            if start_time and mtime < start_time:
                continue
            if end_time and mtime > end_time:
                continue
            
            filtered_files.append(file_path)
        
        return filtered_files
    
    def _parse_log_file(self, file_path: str, query: LogQuery) -> List[LogEntry]:
        """解析日誌檔案"""
        entries = []
        
        try:
            # 判斷是否為壓縮檔案
            if file_path.endswith('.gz'):
                file_obj = gzip.open(file_path, 'rt', encoding='utf-8')
            else:
                file_obj = open(file_path, 'r', encoding='utf-8')
            
            with file_obj:
                for line in file_obj:
                    entry = self.parser.parse_line(line, file_path)
                    if entry and self._matches_query(entry, query):
                        entries.append(entry)
                        
        except Exception as e:
            print(f"解析日誌檔案失敗 {file_path}: {e}")
        
        return entries
    
    def _matches_query(self, entry: LogEntry, query: LogQuery) -> bool:
        """檢查日誌條目是否符合查詢條件"""
        # 檢查時間範圍
        if query.start_time and entry.timestamp < query.start_time:
            return False
        if query.end_time and entry.timestamp > query.end_time:
            return False
        
        # 檢查級別
        if query.levels and entry.level not in query.levels:
            return False
        
        # 檢查分類
        if query.categories and entry.category not in query.categories:
            return False
        
        # 檢查關鍵字
        if query.keywords:
            message_lower = entry.message.lower()
            for keyword in query.keywords:
                if keyword.lower() not in message_lower:
                    return False
        
        # 檢查正則表達式
        if query.regex_pattern:
            if not re.search(query.regex_pattern, entry.message, re.IGNORECASE):
                return False
        
        return True
    
    def get_critical_events(self, hours: int = 24) -> List[LogEntry]:
        """取得關鍵事件日誌"""
        start_time = datetime.now() - timedelta(hours=hours)
        
        # 搜尋關鍵事件關鍵字
        critical_keywords = [
            'CRITICAL EVENT', 'SECURITY ALERT', 'SYSTEM ERROR',
            'DATABASE FAILURE', 'AUTHENTICATION FAILURE', 'UNAUTHORIZED ACCESS'
        ]
        
        all_entries = []
        for keyword in critical_keywords:
            entries = self.search_logs(keyword, limit=50)
            # 過濾時間範圍
            filtered_entries = [entry for entry in entries if entry.timestamp >= start_time]
            all_entries.extend(filtered_entries)
        
        # 去重並排序
        unique_entries = {}
        for entry in all_entries:
            key = f"{entry.timestamp}_{entry.message[:50]}"
            if key not in unique_entries:
                unique_entries[key] = entry
        
        return sorted(unique_entries.values(), key=lambda x: x.timestamp, reverse=True)
    
    def get_service_health_summary(self) -> Dict[str, Any]:
        """取得服務健康狀況摘要"""
        # 取得最近1小時的日誌
        start_time = datetime.now() - timedelta(hours=1)
        query = LogQuery(start_time=start_time, limit=5000)
        entries = self.query_logs(query)
        
        summary = {
            'timestamp': datetime.now().isoformat(),
            'services': {},
            'overall_health': 'healthy',
            'alerts': []
        }
        
        # 按服務分組統計
        service_stats = {}
        for entry in entries:
            service = getattr(entry, 'logger', 'unknown').split('.')[0]
            if service not in service_stats:
                service_stats[service] = {
                    'total_logs': 0,
                    'error_count': 0,
                    'warning_count': 0,
                    'last_error': None,
                    'health_status': 'healthy'
                }
            
            service_stats[service]['total_logs'] += 1
            
            if entry.level == LogLevel.ERROR:
                service_stats[service]['error_count'] += 1
                service_stats[service]['last_error'] = entry.timestamp
                service_stats[service]['health_status'] = 'unhealthy'
            elif entry.level == LogLevel.WARNING:
                service_stats[service]['warning_count'] += 1
                if service_stats[service]['health_status'] == 'healthy':
                    service_stats[service]['health_status'] = 'warning'
        
        summary['services'] = service_stats
        
        # 計算整體健康狀況
        unhealthy_services = [s for s, stats in service_stats.items() 
                            if stats['health_status'] == 'unhealthy']
        warning_services = [s for s, stats in service_stats.items() 
                          if stats['health_status'] == 'warning']
        
        if unhealthy_services:
            summary['overall_health'] = 'unhealthy'
            summary['alerts'].append(f"服務異常: {', '.join(unhealthy_services)}")
        elif warning_services:
            summary['overall_health'] = 'warning'
            summary['alerts'].append(f"服務警告: {', '.join(warning_services)}")
        
        return summary
    
    def get_log_statistics(self, 
                          start_time: Optional[datetime] = None,
                          end_time: Optional[datetime] = None) -> Dict[str, Any]:
        """取得日誌統計資訊"""
        if not start_time:
            start_time = datetime.now() - timedelta(days=1)
        if not end_time:
            end_time = datetime.now()
        
        query = LogQuery(start_time=start_time, end_time=end_time, limit=10000)
        entries = self.query_logs(query)
        
        stats = {
            'total_entries': len(entries),
            'time_range': {
                'start': start_time.isoformat(),
                'end': end_time.isoformat()
            },
            'by_level': {},
            'by_category': {},
            'by_hour': {},
            'top_loggers': {},
            'error_summary': []
        }
        
        # 按級別統計
        for level in LogLevel:
            count = sum(1 for entry in entries if entry.level == level)
            stats['by_level'][level.value] = count
        
        # 按分類統計
        for category in LogCategory:
            count = sum(1 for entry in entries if entry.category == category)
            stats['by_category'][category.value] = count
        
        # 按小時統計
        for entry in entries:
            hour_key = entry.timestamp.strftime('%Y-%m-%d %H:00')
            stats['by_hour'][hour_key] = stats['by_hour'].get(hour_key, 0) + 1
        
        # 記錄器統計
        logger_counts = {}
        for entry in entries:
            logger_counts[entry.logger] = logger_counts.get(entry.logger, 0) + 1
        
        stats['top_loggers'] = dict(sorted(logger_counts.items(), 
                                         key=lambda x: x[1], 
                                         reverse=True)[:10])
        
        # 錯誤摘要
        error_entries = [entry for entry in entries 
                        if entry.level in [LogLevel.ERROR, LogLevel.CRITICAL]]
        
        error_summary = {}
        for entry in error_entries:
            # 簡化錯誤訊息作為鍵
            error_key = entry.message[:100] + "..." if len(entry.message) > 100 else entry.message
            if error_key not in error_summary:
                error_summary[error_key] = {
                    'count': 0,
                    'first_seen': entry.timestamp,
                    'last_seen': entry.timestamp,
                    'level': entry.level.value
                }
            
            error_summary[error_key]['count'] += 1
            if entry.timestamp < error_summary[error_key]['first_seen']:
                error_summary[error_key]['first_seen'] = entry.timestamp
            if entry.timestamp > error_summary[error_key]['last_seen']:
                error_summary[error_key]['last_seen'] = entry.timestamp
        
        # 轉換為列表並排序
        stats['error_summary'] = sorted(
            [{'message': k, **v, 
              'first_seen': v['first_seen'].isoformat(),
              'last_seen': v['last_seen'].isoformat()} 
             for k, v in error_summary.items()],
            key=lambda x: x['count'],
            reverse=True
        )[:20]  # 只取前20個
        
        return stats
    
    def search_logs(self, 
                   search_term: str,
                   categories: Optional[List[LogCategory]] = None,
                   levels: Optional[List[LogLevel]] = None,
                   limit: int = 100) -> List[LogEntry]:
        """搜尋日誌"""
        query = LogQuery(
            categories=categories,
            levels=levels,
            keywords=[search_term],
            limit=limit
        )
        
        return self.query_logs(query)
    
    def get_recent_errors(self, hours: int = 24, limit: int = 50) -> List[LogEntry]:
        """取得最近的錯誤日誌"""
        start_time = datetime.now() - timedelta(hours=hours)
        
        query = LogQuery(
            start_time=start_time,
            levels=[LogLevel.ERROR, LogLevel.CRITICAL],
            limit=limit
        )
        
        return self.query_logs(query)
    
    def get_user_activity(self, user_id: str, hours: int = 24) -> List[LogEntry]:
        """取得使用者活動日誌"""
        start_time = datetime.now() - timedelta(hours=hours)
        
        # 這需要自定義查詢，因為user_id不在標準查詢條件中
        all_entries = []
        files = self._get_files_to_search(LogQuery(start_time=start_time))
        
        for file_path in files:
            entries = self._parse_log_file(file_path, LogQuery())
            user_entries = [entry for entry in entries 
                          if entry.user_id == user_id and entry.timestamp >= start_time]
            all_entries.extend(user_entries)
        
        return sorted(all_entries, key=lambda x: x.timestamp, reverse=True)
    
    def export_logs(self, 
                   query: LogQuery,
                   output_file: str,
                   format: str = 'json') -> None:
        """匯出日誌"""
        entries = self.query_logs(query)
        
        if format.lower() == 'json':
            self._export_json(entries, output_file)
        elif format.lower() == 'csv':
            self._export_csv(entries, output_file)
        else:
            raise ValueError(f"不支援的格式: {format}")
    
    def _export_json(self, entries: List[LogEntry], output_file: str) -> None:
        """匯出為JSON格式"""
        data = [entry.to_dict() for entry in entries]
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def _export_csv(self, entries: List[LogEntry], output_file: str) -> None:
        """匯出為CSV格式"""
        import csv
        
        fieldnames = ['timestamp', 'level', 'category', 'logger', 'message', 
                     'module', 'function', 'request_id', 'user_id']
        
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for entry in entries:
                row = {field: getattr(entry, field, '') for field in fieldnames}
                row['timestamp'] = entry.timestamp.isoformat()
                row['level'] = entry.level.value
                row['category'] = entry.category.value
                writer.writerow(row)