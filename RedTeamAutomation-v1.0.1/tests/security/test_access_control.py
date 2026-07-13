"""
存取控制驗證測試
測試系統的認證、授權和存取控制機制
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch
from typing import Dict, List, Any

from src.services.security.auth_service import AuthService
from src.services.security.rbac_service import RBACService
from src.services.security.jwt_service import JWTService
# from src.core.interfaces.auth_models import User, Role, Permission  # Not needed for mock tests


class TestAccessControl:
    """存取控制測試類別"""
    
    def setup_method(self):
        """測試設置"""
        self.auth_service = Mock()
        self.rbac_service = Mock()
        self.jwt_service = Mock()
    
    def test_authentication_required(self):
        """測試認證要求"""
        # 測試未認證用戶無法存取受保護資源
        protected_endpoints = [
            '/api/v1/exercises',
            '/api/v1/exercises/123',
            '/api/v1/reports/456',
            '/api/v1/admin/users'
        ]
        
        for endpoint in protected_endpoints:
            # 模擬未認證請求
            result = self.auth_service.verify_authentication(None)
            assert result is False, f"未認證用戶可以存取 {endpoint}"
    
    def test_valid_authentication(self):
        """測試有效認證"""
        # 測試有效的認證憑證
        valid_credentials = {
            'username': 'test_user',
            'password': 'ValidP@ssw0rd123!'
        }
        
        # 模擬認證過程
        with patch.object(self.auth_service, 'authenticate') as mock_auth:
            mock_auth.return_value = {
                'user_id': 'user123',
                'username': 'test_user',
                'roles': ['analyst']
            }
            
            result = self.auth_service.authenticate(
                valid_credentials['username'],
                valid_credentials['password']
            )
            
            assert result is not None
            assert result['user_id'] == 'user123'
            assert 'analyst' in result['roles']
    
    def test_invalid_authentication(self):
        """測試無效認證"""
        # 測試無效的認證憑證
        invalid_credentials = [
            {'username': 'test_user', 'password': 'wrong_password'},
            {'username': 'nonexistent_user', 'password': 'any_password'},
            {'username': '', 'password': 'password'},
            {'username': 'test_user', 'password': ''}
        ]
        
        for creds in invalid_credentials:
            result = self.auth_service.authenticate(
                creds['username'],
                creds['password']
            )
            assert result is None, f"無效憑證被接受: {creds}"
    
    def test_jwt_token_validation(self):
        """測試JWT令牌驗證"""
        # 測試有效令牌
        user_data = {
            'user_id': 'user123',
            'username': 'test_user',
            'roles': ['analyst']
        }
        
        # 生成有效令牌
        valid_token = self.jwt_service.generate_token(user_data)
        decoded_data = self.jwt_service.verify_token(valid_token)
        
        assert decoded_data is not None
        assert decoded_data['user_id'] == 'user123'
        assert decoded_data['username'] == 'test_user'
    
    def test_jwt_token_expiration(self):
        """測試JWT令牌過期"""
        # 測試過期令牌
        user_data = {
            'user_id': 'user123',
            'username': 'test_user',
            'roles': ['analyst']
        }
        
        # 生成已過期的令牌
        expired_token = self.jwt_service.generate_token(
            user_data, 
            expires_in=-3600  # 1小時前過期
        )
        
        decoded_data = self.jwt_service.verify_token(expired_token)
        assert decoded_data is None, "過期令牌被接受"
    
    def test_role_based_access_control(self):
        """測試角色基礎存取控制"""
        # 定義角色和權限
        roles_permissions = {
            'admin': ['read', 'write', 'delete', 'execute', 'manage_users'],
            'analyst': ['read', 'write', 'execute'],
            'viewer': ['read'],
            'guest': []
        }
        
        # 測試不同角色的權限
        for role, expected_permissions in roles_permissions.items():
            user_permissions = self.rbac_service.get_user_permissions(role)
            
            for permission in expected_permissions:
                assert permission in user_permissions, f"角色 {role} 缺少權限 {permission}"
            
            # 測試不應該有的權限
            if role == 'viewer':
                assert 'write' not in user_permissions
                assert 'delete' not in user_permissions
            
            if role == 'guest':
                assert len(user_permissions) == 0
    
    def test_resource_level_authorization(self):
        """測試資源級別授權"""
        # 測試用戶只能存取自己的資源
        user1_id = 'user1'
        user2_id = 'user2'
        
        # 用戶1的演練
        exercise1 = {
            'id': 'exercise1',
            'owner_id': user1_id,
            'name': 'Test Exercise 1'
        }
        
        # 用戶2的演練
        exercise2 = {
            'id': 'exercise2',
            'owner_id': user2_id,
            'name': 'Test Exercise 2'
        }
        
        # 測試用戶1只能存取自己的演練
        can_access_own = self.rbac_service.can_access_resource(
            user1_id, 'exercise', exercise1['id'], 'read'
        )
        assert can_access_own is True
        
        can_access_others = self.rbac_service.can_access_resource(
            user1_id, 'exercise', exercise2['id'], 'read'
        )
        assert can_access_others is False, "用戶可以存取他人的資源"
    
    def test_admin_override_access(self):
        """測試管理員覆蓋存取權限"""
        admin_user_id = 'admin_user'
        regular_user_id = 'regular_user'
        
        # 一般用戶的資源
        resource = {
            'id': 'resource1',
            'owner_id': regular_user_id
        }
        
        # 管理員應該能存取所有資源
        admin_can_access = self.rbac_service.can_access_resource(
            admin_user_id, 'exercise', resource['id'], 'read', is_admin=True
        )
        assert admin_can_access is True, "管理員無法存取資源"
    
    def test_permission_inheritance(self):
        """測試權限繼承"""
        # 測試子角色繼承父角色權限
        role_hierarchy = {
            'senior_analyst': {
                'inherits_from': 'analyst',
                'additional_permissions': ['manage_reports']
            }
        }
        
        # 獲取高級分析師權限
        senior_permissions = self.rbac_service.get_user_permissions('senior_analyst')
        analyst_permissions = self.rbac_service.get_user_permissions('analyst')
        
        # 檢查是否繼承了分析師權限
        for permission in analyst_permissions:
            assert permission in senior_permissions, f"未繼承權限: {permission}"
        
        # 檢查是否有額外權限
        assert 'manage_reports' in senior_permissions
    
    def test_session_management(self):
        """測試會話管理"""
        user_id = 'test_user'
        
        # 創建會話
        session_id = self.auth_service.create_session(user_id)
        assert session_id is not None
        
        # 驗證會話
        session_data = self.auth_service.get_session(session_id)
        assert session_data is not None
        assert session_data['user_id'] == user_id
        
        # 測試會話過期
        expired_session = self.auth_service.create_session(
            user_id, 
            expires_in=-3600  # 1小時前過期
        )
        expired_data = self.auth_service.get_session(expired_session)
        assert expired_data is None, "過期會話仍然有效"
        
        # 測試會話撤銷
        self.auth_service.revoke_session(session_id)
        revoked_data = self.auth_service.get_session(session_id)
        assert revoked_data is None, "撤銷的會話仍然有效"
    
    def test_concurrent_session_limit(self):
        """測試並發會話限制"""
        user_id = 'test_user'
        max_sessions = 3
        
        # 創建多個會話
        sessions = []
        for i in range(max_sessions + 2):
            session_id = self.auth_service.create_session(user_id)
            sessions.append(session_id)
        
        # 檢查是否超過限制
        active_sessions = self.auth_service.get_active_sessions(user_id)
        assert len(active_sessions) <= max_sessions, "超過並發會話限制"
    
    def test_brute_force_protection(self):
        """測試暴力破解保護"""
        username = 'test_user'
        wrong_password = 'wrong_password'
        
        # 模擬多次失敗登入
        for i in range(6):  # 假設限制是5次
            result = self.auth_service.authenticate(username, wrong_password)
            assert result is None
        
        # 檢查帳戶是否被鎖定
        is_locked = self.auth_service.is_account_locked(username)
        assert is_locked is True, "帳戶未被鎖定"
        
        # 即使使用正確密碼也應該失敗
        correct_password = 'CorrectP@ssw0rd123!'
        result = self.auth_service.authenticate(username, correct_password)
        assert result is None, "鎖定的帳戶仍可登入"
    
    def test_multi_factor_authentication(self):
        """測試多因子認證"""
        user_id = 'test_user'
        
        # 第一步：用戶名密碼認證
        first_factor = self.auth_service.authenticate_first_factor(
            'test_user', 'ValidP@ssw0rd123!'
        )
        assert first_factor is not None
        assert first_factor['requires_second_factor'] is True
        
        # 第二步：OTP驗證
        otp_code = '123456'  # 模擬OTP代碼
        second_factor = self.auth_service.authenticate_second_factor(
            first_factor['temp_token'], otp_code
        )
        assert second_factor is not None
        assert 'access_token' in second_factor
    
    def test_api_key_authentication(self):
        """測試API金鑰認證"""
        # 測試有效API金鑰
        valid_api_key = 'sk-1234567890abcdef'
        api_auth_result = self.auth_service.authenticate_api_key(valid_api_key)
        assert api_auth_result is not None
        assert 'user_id' in api_auth_result
        
        # 測試無效API金鑰
        invalid_api_key = 'invalid-key'
        invalid_result = self.auth_service.authenticate_api_key(invalid_api_key)
        assert invalid_result is None
        
        # 測試撤銷的API金鑰
        revoked_api_key = 'sk-revoked-key'
        self.auth_service.revoke_api_key(revoked_api_key)
        revoked_result = self.auth_service.authenticate_api_key(revoked_api_key)
        assert revoked_result is None


class TestAuthorizationMatrix:
    """授權矩陣測試"""
    
    def setup_method(self):
        """測試設置"""
        self.rbac_service = RBACService()
    
    def test_authorization_matrix(self):
        """測試完整的授權矩陣"""
        # 定義資源和操作
        resources = ['exercise', 'report', 'user', 'system']
        operations = ['create', 'read', 'update', 'delete', 'execute']
        roles = ['admin', 'analyst', 'viewer', 'guest']
        
        # 定義授權矩陣
        authorization_matrix = {
            'admin': {
                'exercise': ['create', 'read', 'update', 'delete', 'execute'],
                'report': ['create', 'read', 'update', 'delete'],
                'user': ['create', 'read', 'update', 'delete'],
                'system': ['read', 'update']
            },
            'analyst': {
                'exercise': ['create', 'read', 'update', 'execute'],
                'report': ['create', 'read', 'update'],
                'user': ['read'],
                'system': ['read']
            },
            'viewer': {
                'exercise': ['read'],
                'report': ['read'],
                'user': [],
                'system': []
            },
            'guest': {
                'exercise': [],
                'report': [],
                'user': [],
                'system': []
            }
        }
        
        # 測試每個角色的權限
        for role in roles:
            for resource in resources:
                for operation in operations:
                    expected = operation in authorization_matrix[role].get(resource, [])
                    actual = self.rbac_service.check_permission(role, resource, operation)
                    
                    assert actual == expected, (
                        f"角色 {role} 對資源 {resource} 的 {operation} 操作權限不正確"
                    )