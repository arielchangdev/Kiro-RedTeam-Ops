"""
資料保護測試
測試資料加密、遮罩、備份和隱私保護機制
"""
import pytest
import hashlib
import base64
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from typing import Dict, List, Any

from src.core.config.security import SecurityTestingConfig
from src.core.security.security_logger import SecurityLogger


class TestDataEncryption:
    """資料加密測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_config = SecurityTestingConfig()
        self.security_logger = SecurityLogger()
    
    def test_data_encryption_at_rest(self):
        """測試靜態資料加密"""
        # 測試敏感資料是否被加密儲存
        sensitive_data = {
            'password': 'user_password_123',
            'api_key': 'sk-1234567890abcdef',
            'personal_info': {
                'name': '張三',
                'email': 'zhang.san@example.com',
                'phone': '0912345678'
            }
        }
        
        # 模擬加密過程
        encrypted_data = self.security_config.encrypt_sensitive_data(sensitive_data)
        
        # 檢查原始資料不應出現在加密結果中
        encrypted_str = json.dumps(encrypted_data)
        assert 'user_password_123' not in encrypted_str
        assert 'sk-1234567890abcdef' not in encrypted_str
        assert 'zhang.san@example.com' not in encrypted_str
        
        # 檢查是否可以正確解密
        decrypted_data = self.security_config.decrypt_sensitive_data(encrypted_data)
        assert decrypted_data['password'] == sensitive_data['password']
        assert decrypted_data['api_key'] == sensitive_data['api_key']
    
    def test_data_encryption_in_transit(self):
        """測試傳輸中資料加密"""
        # 測試API通訊是否使用HTTPS
        api_endpoints = [
            'https://api.example.com/v1/exercises',
            'https://api.example.com/v1/reports',
            'https://api.example.com/v1/users'
        ]
        
        for endpoint in api_endpoints:
            assert endpoint.startswith('https://'), f"端點未使用HTTPS: {endpoint}"
        
        # 測試TLS版本
        min_tls_version = self.security_config.get_min_tls_version()
        assert min_tls_version >= '1.2', "TLS版本過低"
    
    def test_password_hashing(self):
        """測試密碼雜湊"""
        passwords = [
            'SimplePassword123',
            'ComplexP@ssw0rd!',
            '中文密碼123',
            'VeryLongPasswordWithManyCharacters123!'
        ]
        
        for password in passwords:
            # 測試密碼雜湊
            hashed = self.security_config.hash_password(password)
            
            # 檢查雜湊結果
            assert hashed != password, "密碼未被雜湊"
            assert len(hashed) > 32, "雜湊長度不足"
            
            # 檢查雜湊驗證
            is_valid = self.security_config.verify_password(password, hashed)
            assert is_valid is True, "密碼驗證失敗"
            
            # 檢查錯誤密碼驗證
            is_invalid = self.security_config.verify_password('wrong_password', hashed)
            assert is_invalid is False, "錯誤密碼驗證通過"
    
    def test_api_key_encryption(self):
        """測試API金鑰加密"""
        api_keys = [
            'sk-1234567890abcdef',
            'ak-fedcba0987654321',
            'token-abcdef123456'
        ]
        
        for api_key in api_keys:
            # 加密API金鑰
            encrypted_key = self.security_config.encrypt_api_key(api_key)
            
            # 檢查加密結果
            assert encrypted_key != api_key, "API金鑰未被加密"
            assert api_key not in encrypted_key, "原始金鑰出現在加密結果中"
            
            # 檢查解密
            decrypted_key = self.security_config.decrypt_api_key(encrypted_key)
            assert decrypted_key == api_key, "API金鑰解密失敗"


class TestDataMasking:
    """資料遮罩測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_logger = SecurityLogger()
    
    def test_personal_data_masking(self):
        """測試個人資料遮罩"""
        personal_data = {
            'name': '張三',
            'email': 'zhang.san@example.com',
            'phone': '0912345678',
            'id_number': 'A123456789',
            'credit_card': '4111-1111-1111-1111'
        }
        
        masked_data = self.security_logger.mask_personal_data(personal_data)
        
        # 檢查遮罩結果
        assert masked_data['name'] == '張*'
        assert '@' in masked_data['email'] and 'zhang.san' not in masked_data['email']
        assert masked_data['phone'].endswith('***')
        assert masked_data['id_number'].endswith('***')
        assert '1111-1111' not in masked_data['credit_card']
    
    def test_log_data_sanitization(self):
        """測試日誌資料清理"""
        log_data = {
            'user_action': 'login',
            'username': 'test_user',
            'password': 'secret_password',
            'api_key': 'sk-1234567890abcdef',
            'session_token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...',
            'ip_address': '192.168.1.100'
        }
        
        sanitized_log = self.security_logger.sanitize_log_data(log_data)
        
        # 檢查敏感資料是否被移除或遮罩
        assert 'secret_password' not in str(sanitized_log)
        assert 'sk-1234567890abcdef' not in str(sanitized_log)
        assert sanitized_log.get('password') in [None, '[REDACTED]', '***']
        assert sanitized_log.get('api_key') in [None, '[REDACTED]', '***']
    
    def test_database_query_masking(self):
        """測試資料庫查詢遮罩"""
        sql_queries = [
            "SELECT * FROM users WHERE password = 'secret123'",
            "INSERT INTO api_keys (key) VALUES ('sk-abcdef123456')",
            "UPDATE users SET email = 'user@example.com' WHERE id = 1"
        ]
        
        for query in sql_queries:
            masked_query = self.security_logger.mask_sql_query(query)
            
            # 檢查敏感資料是否被遮罩
            assert 'secret123' not in masked_query
            assert 'sk-abcdef123456' not in masked_query
            assert '[MASKED]' in masked_query or '***' in masked_query


class TestDataBackup:
    """資料備份測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_config = SecurityTestingConfig()
    
    def test_backup_encryption(self):
        """測試備份加密"""
        # 模擬備份資料
        backup_data = {
            'exercises': [
                {'id': '1', 'name': 'Test Exercise', 'results': 'sensitive_results'},
                {'id': '2', 'name': 'Another Exercise', 'results': 'more_results'}
            ],
            'users': [
                {'id': '1', 'username': 'user1', 'email': 'user1@example.com'},
                {'id': '2', 'username': 'user2', 'email': 'user2@example.com'}
            ]
        }
        
        # 加密備份
        encrypted_backup = self.security_config.encrypt_backup(backup_data)
        
        # 檢查備份是否被加密
        backup_str = str(encrypted_backup)
        assert 'sensitive_results' not in backup_str
        assert 'user1@example.com' not in backup_str
        
        # 檢查是否可以解密
        decrypted_backup = self.security_config.decrypt_backup(encrypted_backup)
        assert decrypted_backup['exercises'][0]['results'] == 'sensitive_results'
    
    def test_backup_integrity(self):
        """測試備份完整性"""
        backup_data = {'test': 'data', 'timestamp': datetime.now().isoformat()}
        
        # 生成備份校驗和
        checksum = self.security_config.generate_backup_checksum(backup_data)
        assert checksum is not None
        assert len(checksum) > 0
        
        # 驗證備份完整性
        is_valid = self.security_config.verify_backup_integrity(backup_data, checksum)
        assert is_valid is True
        
        # 測試損壞的備份
        corrupted_data = {'test': 'corrupted_data', 'timestamp': datetime.now().isoformat()}
        is_corrupted = self.security_config.verify_backup_integrity(corrupted_data, checksum)
        assert is_corrupted is False
    
    def test_backup_retention_policy(self):
        """測試備份保留政策"""
        # 模擬不同時間的備份
        backups = [
            {'id': '1', 'created_at': datetime.now() - timedelta(days=1)},
            {'id': '2', 'created_at': datetime.now() - timedelta(days=30)},
            {'id': '3', 'created_at': datetime.now() - timedelta(days=90)},
            {'id': '4', 'created_at': datetime.now() - timedelta(days=400)}
        ]
        
        # 應用保留政策（假設保留90天）
        retained_backups = self.security_config.apply_retention_policy(backups, days=90)
        
        # 檢查過期備份是否被標記刪除
        assert len(retained_backups) == 3  # 前3個應該保留
        assert not any(b['id'] == '4' for b in retained_backups)


class TestPrivacyProtection:
    """隱私保護測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_config = SecurityTestingConfig()
    
    def test_pii_detection(self):
        """測試個人識別資訊檢測"""
        text_samples = [
            "我的電話是0912345678",
            "身分證字號：A123456789",
            "信用卡號碼：4111-1111-1111-1111",
            "電子郵件：user@example.com",
            "這是一般文字，沒有敏感資訊"
        ]
        
        for text in text_samples:
            pii_found = self.security_config.detect_pii(text)
            
            if any(keyword in text for keyword in ['電話', '身分證', '信用卡', '電子郵件']):
                assert len(pii_found) > 0, f"未檢測到PII: {text}"
            else:
                assert len(pii_found) == 0, f"誤檢測PII: {text}"
    
    def test_data_anonymization(self):
        """測試資料匿名化"""
        user_data = [
            {'name': '張三', 'age': 30, 'city': '台北'},
            {'name': '李四', 'age': 25, 'city': '高雄'},
            {'name': '王五', 'age': 35, 'city': '台中'}
        ]
        
        anonymized_data = self.security_config.anonymize_data(user_data)
        
        # 檢查姓名是否被匿名化
        for record in anonymized_data:
            assert record['name'] not in ['張三', '李四', '王五']
            assert 'user_' in record['name'] or record['name'].startswith('匿名')
            # 年齡和城市可以保留（取決於匿名化策略）
    
    def test_data_pseudonymization(self):
        """測試資料假名化"""
        user_identifiers = [
            'user123@example.com',
            'admin456@company.com',
            'test789@domain.org'
        ]
        
        pseudonym_mapping = {}
        for identifier in user_identifiers:
            pseudonym = self.security_config.pseudonymize(identifier)
            pseudonym_mapping[identifier] = pseudonym
            
            # 檢查假名化結果
            assert pseudonym != identifier
            assert '@' not in pseudonym  # 假名不應包含原始格式
        
        # 檢查一致性（相同輸入應產生相同假名）
        for identifier in user_identifiers:
            second_pseudonym = self.security_config.pseudonymize(identifier)
            assert second_pseudonym == pseudonym_mapping[identifier]
    
    def test_gdpr_compliance(self):
        """測試GDPR合規性"""
        # 測試資料主體權利
        user_id = 'test_user_123'
        
        # 1. 存取權（Right to Access）
        user_data = self.security_config.export_user_data(user_id)
        assert user_data is not None
        assert 'personal_data' in user_data
        assert 'processing_activities' in user_data
        
        # 2. 更正權（Right to Rectification）
        correction_result = self.security_config.correct_user_data(
            user_id, 
            {'email': 'new_email@example.com'}
        )
        assert correction_result is True
        
        # 3. 刪除權（Right to Erasure）
        deletion_result = self.security_config.delete_user_data(user_id)
        assert deletion_result is True
        
        # 4. 資料可攜權（Right to Data Portability）
        portable_data = self.security_config.export_portable_data(user_id)
        assert portable_data is not None
        assert isinstance(portable_data, (dict, str))  # JSON或CSV格式
    
    def test_consent_management(self):
        """測試同意管理"""
        user_id = 'test_user_123'
        
        # 記錄同意
        consent_result = self.security_config.record_consent(
            user_id,
            'data_processing',
            True,
            'User agreed to data processing for security analysis'
        )
        assert consent_result is True
        
        # 檢查同意狀態
        consent_status = self.security_config.get_consent_status(user_id, 'data_processing')
        assert consent_status is True
        
        # 撤回同意
        withdrawal_result = self.security_config.withdraw_consent(user_id, 'data_processing')
        assert withdrawal_result is True
        
        # 檢查撤回後狀態
        updated_status = self.security_config.get_consent_status(user_id, 'data_processing')
        assert updated_status is False


class TestDataLeakagePrevention:
    """資料洩露防護測試"""
    
    def setup_method(self):
        """測試設置"""
        self.security_config = SecurityTestingConfig()
    
    def test_outbound_data_monitoring(self):
        """測試出站資料監控"""
        # 模擬出站資料
        outbound_data = [
            {'type': 'email', 'content': '機密報告內容...', 'recipient': 'external@company.com'},
            {'type': 'file_transfer', 'content': 'user_database.csv', 'destination': 'ftp://external.com'},
            {'type': 'api_call', 'content': '{"users": [...]}', 'endpoint': 'https://external-api.com'}
        ]
        
        for data in outbound_data:
            # 檢查是否包含敏感資料
            contains_sensitive = self.security_config.scan_for_sensitive_data(data['content'])
            
            if contains_sensitive:
                # 應該被阻止或記錄
                action = self.security_config.handle_sensitive_data_transfer(data)
                assert action in ['blocked', 'logged', 'encrypted']
    
    def test_data_classification(self):
        """測試資料分類"""
        data_samples = [
            {'content': '一般業務資料', 'expected_level': 'public'},
            {'content': '內部會議記錄', 'expected_level': 'internal'},
            {'content': '客戶個人資料', 'expected_level': 'confidential'},
            {'content': '系統管理員密碼', 'expected_level': 'restricted'}
        ]
        
        for sample in data_samples:
            classification = self.security_config.classify_data(sample['content'])
            assert classification == sample['expected_level']
    
    def test_watermarking(self):
        """測試資料浮水印"""
        sensitive_document = {
            'title': '機密安全報告',
            'content': '這是一份包含敏感資訊的安全評估報告...',
            'author': 'security_analyst'
        }
        
        # 添加浮水印
        watermarked_doc = self.security_config.add_watermark(
            sensitive_document,
            user_id='analyst123',
            timestamp=datetime.now()
        )
        
        # 檢查浮水印是否存在
        watermark_info = self.security_config.extract_watermark(watermarked_doc)
        assert watermark_info is not None
        assert watermark_info['user_id'] == 'analyst123'
        assert 'timestamp' in watermark_info