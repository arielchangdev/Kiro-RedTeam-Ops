"""
Security configuration and settings.
"""
import os
import re
import json
import hashlib
import secrets
import base64
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator
from cryptography.fernet import Fernet
from .settings import get_settings


class SecuritySettings(BaseModel):
    """Security configuration settings."""
    
    # JWT settings
    SECRET_KEY: str = Field(default_factory=lambda: os.getenv("SECRET_KEY", "your-secret-key-here"))
    ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=7)
    
    # Password reset and email verification
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = Field(default=1)
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = Field(default=24)
    
    # Account security
    MAX_LOGIN_ATTEMPTS: int = Field(default=5)
    ACCOUNT_LOCKOUT_DURATION_MINUTES: int = Field(default=30)
    
    # MFA settings
    MFA_ISSUER_NAME: str = Field(default="Red Team Automation")
    MFA_BACKUP_CODES_COUNT: int = Field(default=10)
    
    # Session settings
    MAX_CONCURRENT_SESSIONS: int = Field(default=5)
    SESSION_CLEANUP_INTERVAL_MINUTES: int = Field(default=60)


class SecurityConfig(BaseModel):
    """Legacy security configuration settings."""
    
    # JWT settings
    secret_key: str
    jwt_algorithm: str = Field(default="HS256")
    jwt_expiration_hours: int = Field(default=24)
    
    # Password requirements
    min_password_length: int = Field(default=12)
    require_uppercase: bool = Field(default=True)
    require_lowercase: bool = Field(default=True)
    require_numbers: bool = Field(default=True)
    require_special_chars: bool = Field(default=True)
    
    # Rate limiting
    api_rate_limit_per_minute: int = Field(default=60)
    login_rate_limit_per_hour: int = Field(default=5)
    
    # Session settings
    session_timeout_minutes: int = Field(default=30)
    max_concurrent_sessions: int = Field(default=3)
    
    # File upload security
    allowed_file_extensions: List[str] = Field(default=[".pdf", ".txt", ".json", ".xml"])
    max_file_size_mb: int = Field(default=10)
    scan_uploaded_files: bool = Field(default=True)
    
    # Network security
    allowed_target_networks: List[str] = Field(default=[])
    blocked_target_networks: List[str] = Field(default=["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])
    
    # Audit settings
    log_all_api_requests: bool = Field(default=True)
    log_security_events: bool = Field(default=True)
    retain_audit_logs_days: int = Field(default=90)
    
    # Encryption settings
    encryption_algorithm: str = Field(default="AES-256-GCM")
    key_rotation_days: int = Field(default=90)
    
    @field_validator('jwt_algorithm')
    @classmethod
    def validate_jwt_algorithm(cls, v):
        """Validate JWT algorithm."""
        allowed_algorithms = ['HS256', 'HS384', 'HS512', 'RS256', 'RS384', 'RS512']
        if v not in allowed_algorithms:
            raise ValueError(f'JWT algorithm must be one of: {allowed_algorithms}')
        return v
    
    @field_validator('allowed_file_extensions')
    @classmethod
    def validate_file_extensions(cls, v):
        """Validate file extensions start with dot."""
        for ext in v:
            if not ext.startswith('.'):
                raise ValueError(f'File extension must start with dot: {ext}')
        return v


class SecurityConstraints:
    """Security constraints and validation rules."""
    
    def __init__(self, config: SecurityConfig):
        self.config = config
    
    def is_target_allowed(self, target: str) -> bool:
        """
        Check if target is allowed for testing.
        
        Args:
            target: Target IP or domain to check
            
        Returns:
            bool: True if target is allowed
        """
        # Implementation would check against allowed/blocked networks
        # This is a placeholder for the actual network validation logic
        return True
    
    def is_operation_destructive(self, operation: str) -> bool:
        """
        Check if operation is potentially destructive.
        
        Args:
            operation: Operation to check
            
        Returns:
            bool: True if operation is destructive
        """
        destructive_operations = [
            'format', 'delete', 'rm', 'rmdir', 'drop', 'truncate',
            'shutdown', 'reboot', 'halt', 'kill', 'killall'
        ]
        
        return any(dangerous in operation.lower() for dangerous in destructive_operations)
    
    def validate_authorization_document(self, document_path: str) -> bool:
        """
        Validate authorization document exists and is valid.
        
        Args:
            document_path: Path to authorization document
            
        Returns:
            bool: True if document is valid
        """
        # Implementation would validate document format and signatures
        # This is a placeholder for actual document validation
        return True
    
    def get_security_headers(self) -> Dict[str, str]:
        """
        Get security headers for HTTP responses.
        
        Returns:
            Dict[str, str]: Security headers
        """
        return {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'",
            "Referrer-Policy": "strict-origin-when-cross-origin"
        }


class SecurityTestingConfig:
    """Security testing and validation configuration."""
    
    def __init__(self):
        self.min_password_length = 8
        self.password_complexity_required = True
        self.session_timeout = 3600  # 1小時
        self.max_login_attempts = 5
        self.lockout_duration = 900  # 15分鐘
        self.jwt_secret_key = os.getenv('JWT_SECRET_KEY', self._generate_secret_key())
        self.jwt_expiration = 3600  # 1小時
        self.encryption_key = os.getenv('ENCRYPTION_KEY', self._generate_encryption_key())
        
        # Initialize Fernet for encryption
        if isinstance(self.encryption_key, str):
            # If it's a string, encode it properly for Fernet
            key_bytes = base64.urlsafe_b64encode(self.encryption_key.encode()[:32].ljust(32, b'0'))
        else:
            key_bytes = self.encryption_key
        self.fernet = Fernet(key_bytes)
    
    def _generate_secret_key(self) -> str:
        """生成安全密鑰"""
        return secrets.token_urlsafe(32)
    
    def _generate_encryption_key(self) -> str:
        """生成加密密鑰"""
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode()
    
    def validate_password_strength(self, password: str) -> bool:
        """驗證密碼強度"""
        if len(password) < self.min_password_length:
            return False
        
        if not self.password_complexity_required:
            return True
        
        # 檢查複雜度要求
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    def hash_password(self, password: str) -> str:
        """雜湊密碼"""
        salt = secrets.token_hex(16)
        password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        return f"{salt}:{password_hash.hex()}"
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """驗證密碼"""
        try:
            salt, stored_hash = hashed.split(':')
            password_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
            return password_hash.hex() == stored_hash
        except ValueError:
            return False
    
    def validate_input(self, input_data: str) -> bool:
        """驗證輸入是否安全"""
        # 檢查SQL注入
        sql_patterns = [
            r"('|(\\')|(;)|(\\;))",
            r"((\%27)|(\'))((\%6F)|o|(\%4F))((\%72)|r|(\%52))",
            r"((\%27)|(\'))union",
            r"exec(\s|\+)+(s|x)p\w+",
            r"drop\s+table",
            r"insert\s+into",
            r"delete\s+from"
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, input_data, re.IGNORECASE):
                return False
        
        # 檢查XSS
        xss_patterns = [
            r"<script[^>]*>.*?</script>",
            r"javascript:",
            r"on\w+\s*=",
            r"<iframe",
            r"<object",
            r"<embed"
        ]
        
        for pattern in xss_patterns:
            if re.search(pattern, input_data, re.IGNORECASE):
                return False
        
        # 檢查路徑遍歷
        if "../" in input_data or "..\\" in input_data:
            return False
        
        # 檢查LDAP注入
        if "${jndi:" in input_data:
            return False
        
        # 檢查模板注入
        if "{{" in input_data and "}}" in input_data:
            return False
        
        return True
    
    def validate_session(self, session_data: Dict[str, Any]) -> bool:
        """驗證會話是否有效"""
        if not session_data:
            return False
        
        # 檢查會話是否過期
        if 'last_activity' in session_data:
            try:
                last_activity = datetime.fromisoformat(session_data['last_activity'])
                if datetime.now() - last_activity > timedelta(seconds=self.session_timeout):
                    return False
            except (ValueError, TypeError):
                return False
        
        return True
    
    def validate_file_upload(self, filename: str, content_type: str) -> bool:
        """驗證檔案上傳是否安全"""
        # 危險的檔案副檔名
        dangerous_extensions = [
            '.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js',
            '.jar', '.php', '.asp', '.aspx', '.jsp', '.py', '.rb', '.pl'
        ]
        
        # 檢查副檔名
        for ext in dangerous_extensions:
            if filename.lower().endswith(ext):
                return False
        
        # 危險的MIME類型
        dangerous_mime_types = [
            'application/x-executable',
            'application/x-php',
            'application/x-jsp',
            'application/x-asp',
            'text/x-php',
            'application/java-archive'
        ]
        
        if content_type in dangerous_mime_types:
            return False
        
        return True
    
    def check_rate_limit(self, user_id: str, endpoint: str, limit: int = 100) -> bool:
        """檢查速率限制"""
        # 這裡應該實作實際的速率限制邏輯
        # 為了測試目的，模擬超過限制的情況
        # 實際實作會使用Redis或記憶體快取
        return True  # 簡化實作
    
    def sanitize_error_message(self, error_message: str) -> str:
        """清理錯誤訊息中的敏感資訊"""
        # 移除密碼
        error_message = re.sub(r'password=\w+', 'password=[REDACTED]', error_message, flags=re.IGNORECASE)
        
        # 移除API金鑰
        error_message = re.sub(r'(api_key|token)=[\w-]+', r'\1=[REDACTED]', error_message, flags=re.IGNORECASE)
        
        # 移除內部主機名
        error_message = re.sub(r'host=[\w.-]+', 'host=[REDACTED]', error_message, flags=re.IGNORECASE)
        
        # 移除使用者名稱
        error_message = re.sub(r'user=\w+', 'user=[REDACTED]', error_message, flags=re.IGNORECASE)
        
        return error_message
    
    def get_min_tls_version(self) -> str:
        """獲取最小TLS版本"""
        return "1.2"
    
    def encrypt_sensitive_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """加密敏感資料"""
        encrypted_data = {}
        sensitive_fields = ['password', 'api_key', 'personal_info']
        
        for key, value in data.items():
            if key in sensitive_fields:
                if isinstance(value, dict):
                    encrypted_data[key] = self.fernet.encrypt(json.dumps(value).encode()).decode()
                else:
                    encrypted_data[key] = self.fernet.encrypt(str(value).encode()).decode()
            else:
                encrypted_data[key] = value
        
        return encrypted_data
    
    def decrypt_sensitive_data(self, encrypted_data: Dict[str, Any]) -> Dict[str, Any]:
        """解密敏感資料"""
        decrypted_data = {}
        sensitive_fields = ['password', 'api_key', 'personal_info']
        
        for key, value in encrypted_data.items():
            if key in sensitive_fields and isinstance(value, str):
                try:
                    decrypted_value = self.fernet.decrypt(value.encode()).decode()
                    if key == 'personal_info':
                        decrypted_data[key] = json.loads(decrypted_value)
                    else:
                        decrypted_data[key] = decrypted_value
                except:
                    decrypted_data[key] = value
            else:
                decrypted_data[key] = value
        
        return decrypted_data
    
    def encrypt_api_key(self, api_key: str) -> str:
        """加密API金鑰"""
        return self.fernet.encrypt(api_key.encode()).decode()
    
    def decrypt_api_key(self, encrypted_key: str) -> str:
        """解密API金鑰"""
        return self.fernet.decrypt(encrypted_key.encode()).decode()
    
    def encrypt_backup(self, backup_data: Dict[str, Any]) -> str:
        """加密備份資料"""
        backup_json = json.dumps(backup_data)
        return self.fernet.encrypt(backup_json.encode()).decode()
    
    def decrypt_backup(self, encrypted_backup: str) -> Dict[str, Any]:
        """解密備份資料"""
        decrypted_json = self.fernet.decrypt(encrypted_backup.encode()).decode()
        return json.loads(decrypted_json)
    
    def generate_backup_checksum(self, backup_data: Dict[str, Any]) -> str:
        """生成備份校驗和"""
        backup_json = json.dumps(backup_data, sort_keys=True)
        return hashlib.sha256(backup_json.encode()).hexdigest()
    
    def verify_backup_integrity(self, backup_data: Dict[str, Any], checksum: str) -> bool:
        """驗證備份完整性"""
        calculated_checksum = self.generate_backup_checksum(backup_data)
        return calculated_checksum == checksum
    
    def apply_retention_policy(self, backups: List[Dict[str, Any]], days: int = 90) -> List[Dict[str, Any]]:
        """應用備份保留政策"""
        cutoff_date = datetime.now() - timedelta(days=days)
        return [backup for backup in backups if backup['created_at'] > cutoff_date]
    
    def detect_pii(self, text: str) -> List[str]:
        """檢測個人識別資訊"""
        pii_patterns = {
            'phone': r'\b09\d{8}\b',
            'id_number': r'\b[A-Z]\d{9}\b',
            'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        }
        
        found_pii = []
        for pii_type, pattern in pii_patterns.items():
            if re.search(pattern, text):
                found_pii.append(pii_type)
        
        return found_pii
    
    def anonymize_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """匿名化資料"""
        anonymized_data = []
        for i, record in enumerate(data):
            anonymized_record = record.copy()
            if 'name' in anonymized_record:
                anonymized_record['name'] = f'匿名使用者_{i+1}'
            anonymized_data.append(anonymized_record)
        return anonymized_data
    
    def pseudonymize(self, identifier: str) -> str:
        """假名化資料"""
        # 使用一致的雜湊來生成假名
        hash_value = hashlib.sha256(identifier.encode()).hexdigest()
        return f"pseudo_{hash_value[:8]}"
    
    def export_user_data(self, user_id: str) -> Dict[str, Any]:
        """匯出使用者資料（GDPR存取權）"""
        return {
            'personal_data': {'user_id': user_id, 'exported_at': datetime.now().isoformat()},
            'processing_activities': ['security_analysis', 'report_generation']
        }
    
    def correct_user_data(self, user_id: str, corrections: Dict[str, Any]) -> bool:
        """更正使用者資料（GDPR更正權）"""
        # 模擬更正操作
        return True
    
    def delete_user_data(self, user_id: str) -> bool:
        """刪除使用者資料（GDPR刪除權）"""
        # 模擬刪除操作
        return True
    
    def export_portable_data(self, user_id: str) -> str:
        """匯出可攜資料（GDPR資料可攜權）"""
        data = {'user_id': user_id, 'exported_at': datetime.now().isoformat()}
        return json.dumps(data)
    
    def record_consent(self, user_id: str, purpose: str, granted: bool, details: str) -> bool:
        """記錄同意"""
        # 模擬同意記錄
        return True
    
    def get_consent_status(self, user_id: str, purpose: str) -> bool:
        """獲取同意狀態"""
        # 模擬同意狀態查詢
        return True
    
    def withdraw_consent(self, user_id: str, purpose: str) -> bool:
        """撤回同意"""
        # 模擬同意撤回
        return True
    
    def scan_for_sensitive_data(self, content: str) -> bool:
        """掃描敏感資料"""
        sensitive_keywords = ['機密', '密碼', 'password', 'secret', 'confidential']
        return any(keyword in content.lower() for keyword in sensitive_keywords)
    
    def handle_sensitive_data_transfer(self, data: Dict[str, Any]) -> str:
        """處理敏感資料傳輸"""
        if self.scan_for_sensitive_data(data.get('content', '')):
            return 'blocked'
        return 'allowed'
    
    def classify_data(self, content: str) -> str:
        """資料分類"""
        if any(keyword in content for keyword in ['系統管理員', '密碼', 'password']):
            return 'restricted'
        elif any(keyword in content for keyword in ['客戶', '個人資料']):
            return 'confidential'
        elif any(keyword in content for keyword in ['內部', '會議']):
            return 'internal'
        else:
            return 'public'
    
    def add_watermark(self, document: Dict[str, Any], user_id: str, timestamp: datetime) -> Dict[str, Any]:
        """添加浮水印"""
        watermarked_doc = document.copy()
        watermarked_doc['_watermark'] = {
            'user_id': user_id,
            'timestamp': timestamp.isoformat(),
            'hash': hashlib.sha256(f"{user_id}{timestamp.isoformat()}".encode()).hexdigest()[:16]
        }
        return watermarked_doc
    
    def extract_watermark(self, document: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """提取浮水印"""
        return document.get('_watermark')


def get_security_config() -> SecurityConfig:
    """
    Get security configuration instance.
    
    Returns:
        SecurityConfig: Security configuration
    """
    settings = get_settings()
    return SecurityConfig(
        secret_key=settings.secret_key,
        jwt_algorithm=settings.jwt_algorithm,
        jwt_expiration_hours=settings.jwt_expiration_hours,
        max_file_size_mb=settings.max_file_size_mb
    )