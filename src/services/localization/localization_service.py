"""
Main localization service for handling Taiwan-specific formatting and translations.
"""
from typing import Dict, Any, Optional, Union
from datetime import datetime, date
from decimal import Decimal
import json
import os
from pathlib import Path

from .taiwan_formatter import TaiwanFormatter
from .message_translator import MessageTranslator


class LocalizationService:
    """
    Main service for handling localization in the red team automation system.
    Provides Taiwan-specific formatting and Traditional Chinese translations.
    """
    
    def __init__(self, default_locale: str = "zh-TW"):
        """
        Initialize the localization service.
        
        Args:
            default_locale: Default locale to use (default: zh-TW)
        """
        self.default_locale = default_locale
        self.formatter = TaiwanFormatter()
        self.translator = MessageTranslator()
        self._load_translations()
    
    def _load_translations(self) -> None:
        """Load translation files."""
        translations_dir = Path(__file__).parent / "translations"
        translations_dir.mkdir(exist_ok=True)
        
        # Load Traditional Chinese translations
        zh_tw_file = translations_dir / "zh-TW.json"
        if zh_tw_file.exists():
            with open(zh_tw_file, 'r', encoding='utf-8') as f:
                self.translator.load_translations("zh-TW", json.load(f))
        else:
            # Create default translations if file doesn't exist
            self._create_default_translations(zh_tw_file)
    
    def _create_default_translations(self, file_path: Path) -> None:
        """Create default Traditional Chinese translations."""
        default_translations = {
            "api": {
                "responses": {
                    "success": "操作成功",
                    "created": "建立成功",
                    "updated": "更新成功",
                    "deleted": "刪除成功",
                    "not_found": "找不到資源",
                    "unauthorized": "未授權存取",
                    "forbidden": "存取被拒絕",
                    "bad_request": "請求格式錯誤",
                    "internal_error": "內部系統錯誤",
                    "service_unavailable": "服務暫時無法使用",
                    "validation_error": "資料驗證錯誤",
                    "duplicate_resource": "資源已存在",
                    "operation_failed": "操作失敗",
                    "timeout": "請求逾時",
                    "rate_limit_exceeded": "請求頻率超過限制"
                },
                "fields": {
                    "name": "名稱",
                    "description": "描述",
                    "status": "狀態",
                    "created_at": "建立時間",
                    "updated_at": "更新時間",
                    "target": "目標",
                    "domain": "網域",
                    "ip_address": "IP 位址",
                    "port": "連接埠",
                    "protocol": "通訊協定",
                    "severity": "嚴重程度",
                    "risk_score": "風險評分",
                    "cvss_score": "CVSS 評分",
                    "vulnerability": "漏洞",
                    "exploit": "攻擊程式",
                    "payload": "攻擊載荷",
                    "result": "結果",
                    "evidence": "證據",
                    "recommendation": "建議",
                    "remediation": "修復方案"
                }
            },
            "exercise": {
                "status": {
                    "pending": "待執行",
                    "running": "執行中",
                    "paused": "已暫停",
                    "completed": "已完成",
                    "failed": "執行失敗",
                    "cancelled": "已取消"
                },
                "phases": {
                    "reconnaissance": "偵察階段",
                    "vulnerability_scanning": "漏洞掃描階段",
                    "exploitation": "滲透測試階段",
                    "persistence": "持久化階段",
                    "exfiltration": "資料外洩模擬階段",
                    "cleanup": "清理階段"
                },
                "messages": {
                    "started": "演練已開始執行",
                    "completed": "演練執行完成",
                    "failed": "演練執行失敗",
                    "paused": "演練已暫停",
                    "resumed": "演練已恢復執行",
                    "cancelled": "演練已取消",
                    "phase_started": "{{phase}}已開始",
                    "phase_completed": "{{phase}}已完成",
                    "phase_failed": "{{phase}}執行失敗",
                    "target_authorized": "目標已授權",
                    "target_unauthorized": "目標未授權",
                    "security_violation": "安全違規檢測",
                    "cleanup_completed": "清理作業完成"
                }
            },
            "security": {
                "findings": {
                    "critical": "嚴重",
                    "high": "高風險",
                    "medium": "中風險", 
                    "low": "低風險",
                    "info": "資訊"
                },
                "categories": {
                    "network": "網路安全",
                    "web_application": "網頁應用程式",
                    "system": "系統安全",
                    "database": "資料庫安全",
                    "authentication": "身份驗證",
                    "authorization": "授權控制",
                    "encryption": "加密",
                    "configuration": "設定安全",
                    "social_engineering": "社交工程",
                    "physical": "實體安全"
                },
                "compliance": {
                    "pdpa": "個人資料保護法",
                    "cybersecurity_act": "資通安全管理法",
                    "financial_regulations": "金融業資安規範",
                    "government_regulations": "政府資安規範",
                    "iso27001": "ISO 27001",
                    "iso27002": "ISO 27002",
                    "nist_framework": "NIST 網路安全框架"
                }
            },
            "reports": {
                "types": {
                    "executive": "執行摘要報告",
                    "technical": "技術詳細報告",
                    "comprehensive": "綜合報告"
                },
                "sections": {
                    "executive_summary": "執行摘要",
                    "methodology": "測試方法",
                    "findings": "安全發現",
                    "attack_paths": "攻擊路徑",
                    "recommendations": "修復建議",
                    "technical_details": "技術細節",
                    "appendix": "附錄"
                },
                "status": {
                    "generating": "報告生成中",
                    "completed": "報告已完成",
                    "failed": "報告生成失敗"
                }
            },
            "taiwan": {
                "regions": {
                    "taipei": "台北市",
                    "new_taipei": "新北市",
                    "taoyuan": "桃園市",
                    "taichung": "台中市",
                    "tainan": "台南市",
                    "kaohsiung": "高雄市",
                    "keelung": "基隆市",
                    "hsinchu": "新竹市",
                    "chiayi": "嘉義市",
                    "hsinchu_county": "新竹縣",
                    "miaoli_county": "苗栗縣",
                    "changhua_county": "彰化縣",
                    "nantou_county": "南投縣",
                    "yunlin_county": "雲林縣",
                    "chiayi_county": "嘉義縣",
                    "pingtung_county": "屏東縣",
                    "yilan_county": "宜蘭縣",
                    "hualien_county": "花蓮縣",
                    "taitung_county": "台東縣",
                    "penghu_county": "澎湖縣",
                    "kinmen_county": "金門縣",
                    "lienchiang_county": "連江縣"
                },
                "industries": {
                    "manufacturing": "製造業",
                    "technology": "科技業",
                    "finance": "金融業",
                    "healthcare": "醫療保健業",
                    "education": "教育業",
                    "retail": "零售業",
                    "hospitality": "餐旅業",
                    "construction": "營建業",
                    "transportation": "運輸業",
                    "telecommunications": "電信業",
                    "energy": "能源業",
                    "agriculture": "農業",
                    "government": "政府機關",
                    "nonprofit": "非營利組織"
                }
            }
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(default_translations, f, ensure_ascii=False, indent=2)
        
        self.translator.load_translations("zh-TW", default_translations)
    
    def translate(self, key: str, locale: Optional[str] = None, **kwargs) -> str:
        """
        Translate a message key to the specified locale.
        
        Args:
            key: Translation key (e.g., "api.responses.success")
            locale: Target locale (defaults to default_locale)
            **kwargs: Variables for string interpolation
            
        Returns:
            Translated message
        """
        locale = locale or self.default_locale
        return self.translator.translate(key, locale, **kwargs)
    
    def format_date(self, value: Union[datetime, date, str], 
                   format_type: str = "datetime", 
                   locale: Optional[str] = None) -> str:
        """
        Format date/datetime value according to Taiwan conventions.
        
        Args:
            value: Date/datetime value to format
            format_type: Format type (date, time, datetime, short, etc.)
            locale: Target locale
            
        Returns:
            Formatted date string
        """
        locale = locale or self.default_locale
        return self.formatter.format_date(value, format_type)
    
    def format_number(self, value: Union[int, float, Decimal], 
                     format_type: str = "number",
                     locale: Optional[str] = None) -> str:
        """
        Format number according to Taiwan conventions.
        
        Args:
            value: Number to format
            format_type: Format type (number, currency, percentage, bytes)
            locale: Target locale
            
        Returns:
            Formatted number string
        """
        locale = locale or self.default_locale
        return self.formatter.format_number(value, format_type)
    
    def format_duration(self, seconds: int, locale: Optional[str] = None) -> str:
        """
        Format duration in Traditional Chinese.
        
        Args:
            seconds: Duration in seconds
            locale: Target locale
            
        Returns:
            Formatted duration string
        """
        locale = locale or self.default_locale
        return self.formatter.format_duration(seconds)
    
    def get_api_response(self, message_key: str, 
                        data: Optional[Dict[str, Any]] = None,
                        locale: Optional[str] = None) -> Dict[str, Any]:
        """
        Get localized API response.
        
        Args:
            message_key: Message key for the response
            data: Additional data to include
            locale: Target locale
            
        Returns:
            Localized API response dictionary
        """
        locale = locale or self.default_locale
        message = self.translate(f"api.responses.{message_key}", locale)
        
        response = {
            "message": message,
            "locale": locale,
            "timestamp": self.format_date(datetime.now(), "datetime", locale)
        }
        
        if data:
            response["data"] = data
            
        return response
    
    def localize_exercise_status(self, status: str, 
                                locale: Optional[str] = None) -> str:
        """
        Localize exercise status.
        
        Args:
            status: Exercise status
            locale: Target locale
            
        Returns:
            Localized status string
        """
        locale = locale or self.default_locale
        return self.translate(f"exercise.status.{status}", locale)
    
    def localize_security_finding(self, finding: Dict[str, Any],
                                 locale: Optional[str] = None) -> Dict[str, Any]:
        """
        Localize security finding data.
        
        Args:
            finding: Security finding dictionary
            locale: Target locale
            
        Returns:
            Localized finding dictionary
        """
        locale = locale or self.default_locale
        localized = finding.copy()
        
        # Localize severity
        if "severity" in localized:
            localized["severity_localized"] = self.translate(
                f"security.findings.{localized['severity'].lower()}", locale
            )
        
        # Localize category
        if "category" in localized:
            localized["category_localized"] = self.translate(
                f"security.categories.{localized['category'].lower()}", locale
            )
        
        # Format dates
        for date_field in ["created_at", "updated_at", "discovered_at"]:
            if date_field in localized and localized[date_field]:
                localized[f"{date_field}_formatted"] = self.format_date(
                    localized[date_field], "datetime", locale
                )
        
        # Format CVSS score
        if "cvss_score" in localized and localized["cvss_score"]:
            localized["cvss_score_formatted"] = self.format_number(
                localized["cvss_score"], "number", locale
            )
        
        return localized