"""
Taiwan-specific formatting utilities for dates, numbers, and other data types.
"""
from typing import Union, Optional
from datetime import datetime, date
from decimal import Decimal
import locale
import re


class TaiwanFormatter:
    """
    Formatter for Taiwan-specific date, number, and text formatting.
    """
    
    def __init__(self):
        """Initialize the Taiwan formatter."""
        # Try to set Taiwan locale, fallback to C if not available
        try:
            locale.setlocale(locale.LC_ALL, 'zh_TW.UTF-8')
        except locale.Error:
            try:
                locale.setlocale(locale.LC_ALL, 'Chinese_Taiwan.950')
            except locale.Error:
                # Fallback to C locale
                locale.setlocale(locale.LC_ALL, 'C')
    
    def format_date(self, value: Union[datetime, date, str], 
                   format_type: str = "datetime") -> str:
        """
        Format date/datetime according to Taiwan conventions.
        
        Args:
            value: Date/datetime value to format
            format_type: Format type (date, time, datetime, short, etc.)
            
        Returns:
            Formatted date string
        """
        if isinstance(value, str):
            # Try to parse string to datetime
            try:
                if 'T' in value:
                    value = datetime.fromisoformat(value.replace('Z', '+00:00'))
                else:
                    value = datetime.strptime(value, '%Y-%m-%d')
            except ValueError:
                return value  # Return original if parsing fails
        
        if isinstance(value, date) and not isinstance(value, datetime):
            value = datetime.combine(value, datetime.min.time())
        
        format_map = {
            "date": "%Y年%m月%d日",
            "time": "%H:%M:%S", 
            "datetime": "%Y年%m月%d日 %H:%M:%S",
            "short_date": "%m/%d",
            "short_time": "%H:%M",
            "short_datetime": "%m/%d %H:%M",
            "month_year": "%Y年%m月",
            "year": "%Y年",
            "iso": "%Y-%m-%dT%H:%M:%S"
        }
        
        format_str = format_map.get(format_type, format_map["datetime"])
        return value.strftime(format_str)
    
    def format_relative_time(self, value: Union[datetime, date, str]) -> str:
        """
        Format relative time in Traditional Chinese.
        
        Args:
            value: Date/datetime value
            
        Returns:
            Relative time string (e.g., "3分鐘前")
        """
        if isinstance(value, str):
            try:
                if 'T' in value:
                    value = datetime.fromisoformat(value.replace('Z', '+00:00'))
                else:
                    value = datetime.strptime(value, '%Y-%m-%d')
            except ValueError:
                return value
        
        if isinstance(value, date) and not isinstance(value, datetime):
            value = datetime.combine(value, datetime.min.time())
        
        now = datetime.now()
        diff = now - value
        
        if diff.days > 365:
            years = diff.days // 365
            return f"{years}年前"
        elif diff.days > 30:
            months = diff.days // 30
            return f"{months}個月前"
        elif diff.days > 7:
            weeks = diff.days // 7
            return f"{weeks}週前"
        elif diff.days > 0:
            return f"{diff.days}天前"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours}小時前"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes}分鐘前"
        else:
            return "剛剛"
    
    def format_number(self, value: Union[int, float, Decimal], 
                     format_type: str = "number") -> str:
        """
        Format number according to Taiwan conventions.
        
        Args:
            value: Number to format
            format_type: Format type (number, currency, percentage, bytes)
            
        Returns:
            Formatted number string
        """
        if format_type == "currency":
            return f"NT${value:,.0f}"
        elif format_type == "percentage":
            return f"{value:.1f}%"
        elif format_type == "bytes":
            return self.format_bytes(int(value))
        else:
            # Regular number formatting
            return f"{value:,}"
    
    def format_bytes(self, bytes_value: int) -> str:
        """
        Format bytes in Traditional Chinese units.
        
        Args:
            bytes_value: Number of bytes
            
        Returns:
            Formatted bytes string
        """
        if bytes_value == 0:
            return "0 位元組"
        
        units = ["位元組", "KB", "MB", "GB", "TB", "PB"]
        size = bytes_value
        unit_index = 0
        
        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1
        
        if unit_index == 0:
            return f"{size} {units[unit_index]}"
        else:
            return f"{size:.1f} {units[unit_index]}"
    
    def format_duration(self, seconds: int) -> str:
        """
        Format duration in Traditional Chinese.
        
        Args:
            seconds: Duration in seconds
            
        Returns:
            Formatted duration string
        """
        if seconds < 60:
            return f"{seconds}秒"
        elif seconds < 3600:
            minutes = seconds // 60
            remaining_seconds = seconds % 60
            if remaining_seconds > 0:
                return f"{minutes}分鐘{remaining_seconds}秒"
            else:
                return f"{minutes}分鐘"
        elif seconds < 86400:
            hours = seconds // 3600
            remaining_minutes = (seconds % 3600) // 60
            if remaining_minutes > 0:
                return f"{hours}小時{remaining_minutes}分鐘"
            else:
                return f"{hours}小時"
        else:
            days = seconds // 86400
            remaining_hours = (seconds % 86400) // 3600
            if remaining_hours > 0:
                return f"{days}天{remaining_hours}小時"
            else:
                return f"{days}天"
    
    def format_ip_address(self, ip: str) -> str:
        """
        Format IP address for Taiwan locale (no changes needed).
        
        Args:
            ip: IP address string
            
        Returns:
            Formatted IP address
        """
        return ip
    
    def format_port(self, port: Union[int, str]) -> str:
        """
        Format port number with Traditional Chinese label.
        
        Args:
            port: Port number
            
        Returns:
            Formatted port string
        """
        return f"連接埠 {port}"
    
    def format_severity(self, severity: str) -> str:
        """
        Format security severity in Traditional Chinese.
        
        Args:
            severity: Severity level (critical, high, medium, low, info)
            
        Returns:
            Localized severity string
        """
        severity_map = {
            "critical": "嚴重",
            "high": "高風險",
            "medium": "中風險",
            "low": "低風險",
            "info": "資訊",
            "informational": "資訊"
        }
        return severity_map.get(severity.lower(), severity)
    
    def format_cvss_score(self, score: float) -> str:
        """
        Format CVSS score with Traditional Chinese description.
        
        Args:
            score: CVSS score (0.0-10.0)
            
        Returns:
            Formatted CVSS score with description
        """
        if score >= 9.0:
            level = "嚴重"
        elif score >= 7.0:
            level = "高風險"
        elif score >= 4.0:
            level = "中風險"
        elif score >= 0.1:
            level = "低風險"
        else:
            level = "資訊"
        
        return f"{score:.1f} ({level})"
    
    def format_phone_number(self, phone: str) -> str:
        """
        Format Taiwan phone number.
        
        Args:
            phone: Phone number string
            
        Returns:
            Formatted phone number
        """
        # Remove all non-digit characters
        digits = re.sub(r'\D', '', phone)
        
        # Taiwan mobile number (10 digits starting with 09)
        if len(digits) == 10 and digits.startswith('09'):
            return f"{digits[:4]}-{digits[4:7]}-{digits[7:]}"
        
        # Taiwan landline with area code (9-10 digits)
        elif len(digits) >= 9:
            if len(digits) == 9:
                return f"{digits[:2]}-{digits[2:5]}-{digits[5:]}"
            else:
                return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
        
        # Return original if format not recognized
        return phone
    
    def format_taiwan_id(self, taiwan_id: str) -> str:
        """
        Format Taiwan national ID number.
        
        Args:
            taiwan_id: Taiwan ID string
            
        Returns:
            Formatted Taiwan ID
        """
        # Remove spaces and convert to uppercase
        clean_id = taiwan_id.replace(' ', '').upper()
        
        # Taiwan ID format: A123456789
        if len(clean_id) == 10 and clean_id[0].isalpha():
            return f"{clean_id[0]}{clean_id[1:4]}{clean_id[4:7]}{clean_id[7:]}"
        
        return taiwan_id
    
    def get_weekday_name(self, date_value: Union[datetime, date]) -> str:
        """
        Get weekday name in Traditional Chinese.
        
        Args:
            date_value: Date value
            
        Returns:
            Weekday name in Chinese
        """
        weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
        return weekdays[date_value.weekday()]
    
    def get_month_name(self, date_value: Union[datetime, date]) -> str:
        """
        Get month name in Traditional Chinese.
        
        Args:
            date_value: Date value
            
        Returns:
            Month name in Chinese
        """
        months = [
            "一月", "二月", "三月", "四月", "五月", "六月",
            "七月", "八月", "九月", "十月", "十一月", "十二月"
        ]
        return months[date_value.month - 1]