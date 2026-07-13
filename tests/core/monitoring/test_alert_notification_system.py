#!/usr/bin/env python3
"""
告警通知系統測試
測試告警通知系統的各種功能
"""

import pytest
import asyncio
import json
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock

from src.core.monitoring.alert_notification_system import (
    AlertNotificationSystem,
    Alert,
    NotificationChannel,
    NotificationResult
)

class TestAlertNotificationSystem:
    """告警通知系統測試類"""
    
    @pytest.fixture
    def temp_config_file(self, tmp_path):
        """創建臨時配置檔案"""
        config = {
            'channels': [
                {
                    'name': 'test_console',
                    'type': 'console',
                    'enabled': True,
                    'severity_filter': ['critical', 'warning'],
                    'config': {}
                },
                {
                    'name': 'test_webhook',
                    'type': 'webhook',
                    'enabled': True,
                    'severity_filter': ['critical'],
                    'config': {
                        'url': 'http://localhost:8000/test',
                        'timeout': 30
                    }
                }
            ],
            'suppression_rules': {
                'test_rule': {
                    'labels': {'service': 'test'},
                    'time_window': 5
                }
            },
            'grouping_rules': {
                'by_service': {
                    'group_by': ['service'],
                    'group_wait': '30s'
                }
            }
        }
        
        config_file = tmp_path / "test_config.yml"
        with open(config_file, 'w') as f:
            yaml.dump(config, f)
        
        return str(config_file)
    
    @pytest.fixture
    def notification_system(self, temp_config_file):
        """創建測試用的通知系統"""
        return AlertNotificationSystem(temp_config_file)
    
    @pytest.fixture
    def sample_alert_data(self):
        """創建範例告警數據"""
        return {
            'labels': {
                'alertname': 'TestAlert',
                'severity': 'critical',
                'service': 'test-service',
                'instance': 'localhost:8000'
            },
            'annotations': {
                'summary': '測試告警摘要',
                'description': '這是一個測試告警的詳細描述'
            },
            'status': 'firing',
            'startsAt': datetime.now().isoformat(),
            'fingerprint': 'test_alert_fingerprint'
        }
    
    def test_initialization_with_config(self, notification_system):
        """測試使用配置檔案初始化"""
        assert len(notification_system.channels) == 2
        assert 'test_console' in notification_system.channels
        assert 'test_webhook' in notification_system.channels
        
        console_channel = notification_system.channels['test_console']
        assert console_channel.type == 'console'
        assert console_channel.enabled is True
        assert 'critical' in console_channel.severity_filter
    
    def test_initialization_without_config(self, tmp_path):
        """測試沒有配置檔案時的初始化"""
        non_existent_config = str(tmp_path / "non_existent.yml")
        system = AlertNotificationSystem(non_existent_config)
        
        # 應該使用預設配置
        assert len(system.channels) >= 1
        assert 'console' in system.channels
    
    def test_parse_alert_data(self, notification_system, sample_alert_data):
        """測試告警數據解析"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        
        assert isinstance(alert, Alert)
        assert alert.name == 'TestAlert'
        assert alert.severity == 'critical'
        assert alert.status == 'firing'
        assert alert.summary == '測試告警摘要'
        assert alert.description == '這是一個測試告警的詳細描述'
        assert alert.fingerprint == 'test_alert_fingerprint'
    
    def test_parse_timestamp(self, notification_system):
        """測試時間戳解析"""
        # ISO格式時間戳
        iso_timestamp = "2023-10-25T12:00:00Z"
        parsed = notification_system._parse_timestamp(iso_timestamp)
        assert isinstance(parsed, datetime)
        
        # 無效時間戳
        invalid_timestamp = "invalid"
        parsed = notification_system._parse_timestamp(invalid_timestamp)
        assert parsed is None
        
        # 空時間戳
        parsed = notification_system._parse_timestamp(None)
        assert parsed is None
    
    def test_should_suppress_alert(self, notification_system, sample_alert_data):
        """測試告警抑制邏輯"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        
        # 正常情況下不應該被抑制
        assert not notification_system._should_suppress_alert(alert)
        
        # 修改標籤以匹配抑制規則
        alert.labels['service'] = 'test'
        assert notification_system._should_suppress_alert(alert)
    
    def test_is_duplicate_alert(self, notification_system, sample_alert_data):
        """測試重複告警檢測"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        
        # 第一次不是重複
        assert not notification_system._is_duplicate_alert(alert)
        
        # 添加到歷史記錄
        notification_system.alert_history.append(alert)
        
        # 現在應該被檢測為重複
        assert notification_system._is_duplicate_alert(alert)
    
    def test_group_alerts(self, notification_system):
        """測試告警分組"""
        alerts_data = [
            {
                'labels': {'alertname': 'Alert1', 'service': 'service1', 'severity': 'critical'},
                'annotations': {'summary': 'Alert 1'},
                'status': 'firing'
            },
            {
                'labels': {'alertname': 'Alert2', 'service': 'service1', 'severity': 'critical'},
                'annotations': {'summary': 'Alert 2'},
                'status': 'firing'
            },
            {
                'labels': {'alertname': 'Alert3', 'service': 'service2', 'severity': 'warning'},
                'annotations': {'summary': 'Alert 3'},
                'status': 'firing'
            }
        ]
        
        grouped = notification_system._group_alerts(alerts_data)
        
        # 應該有兩個分組
        assert len(grouped) == 2
        assert 'service1:critical' in grouped
        assert 'service2:warning' in grouped
        
        # 檢查分組內容
        assert len(grouped['service1:critical']) == 2
        assert len(grouped['service2:warning']) == 1
    
    def test_create_summary_alert(self, notification_system):
        """測試創建合併告警摘要"""
        alerts_data = [
            {
                'labels': {'alertname': 'Alert1', 'service': 'test', 'severity': 'critical'},
                'annotations': {'summary': 'First alert'},
                'status': 'firing'
            },
            {
                'labels': {'alertname': 'Alert2', 'service': 'test', 'severity': 'critical'},
                'annotations': {'summary': 'Second alert'},
                'status': 'firing'
            }
        ]
        
        summary_alert = notification_system._create_summary_alert('test:critical', alerts_data)
        
        assert isinstance(summary_alert, Alert)
        assert 'GroupedAlert_test:critical' in summary_alert.name
        assert '2 個告警' in summary_alert.summary
        assert 'Alert1' in summary_alert.description
        assert 'Alert2' in summary_alert.description
    
    @pytest.mark.asyncio
    async def test_send_console_notification(self, notification_system, sample_alert_data):
        """測試控制台通知"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        channel = notification_system.channels['test_console']
        
        with patch('builtins.print') as mock_print:
            success, message = await notification_system._send_console_notification(alert, channel)
            
            assert success is True
            assert '控制台通知發送成功' in message
            mock_print.assert_called()
    
    @pytest.mark.asyncio
    async def test_send_webhook_notification(self, notification_system, sample_alert_data):
        """測試Webhook通知"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        channel = notification_system.channels['test_webhook']
        
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.raise_for_status.return_value = None
            mock_post.return_value = mock_response
            
            success, message = await notification_system._send_webhook_notification(alert, channel)
            
            assert success is True
            assert 'Webhook發送成功' in message
            mock_post.assert_called_once()
            
            # 檢查調用參數
            call_args = mock_post.call_args
            assert call_args[1]['json']['alert']['name'] == 'TestAlert'
            assert call_args[1]['timeout'] == 30
    
    @pytest.mark.asyncio
    async def test_send_webhook_notification_failure(self, notification_system, sample_alert_data):
        """測試Webhook通知失敗"""
        alert = notification_system._parse_alert_data(sample_alert_data)
        channel = notification_system.channels['test_webhook']
        
        with patch('requests.post') as mock_post:
            mock_post.side_effect = Exception("Connection failed")
            
            success, message = await notification_system._send_webhook_notification(alert, channel)
            
            assert success is False
            assert 'Webhook發送失敗' in message
            assert 'Connection failed' in message
    
    @pytest.mark.asyncio
    async def test_process_alert(self, notification_system, sample_alert_data):
        """測試處理單個告警"""
        with patch.object(notification_system, '_send_notifications') as mock_send:
            mock_send.return_value = [
                NotificationResult(
                    channel_name='test_console',
                    success=True,
                    message='成功',
                    timestamp=datetime.now(),
                    alert_fingerprint='test'
                )
            ]
            
            results = await notification_system.process_alert(sample_alert_data)
            
            assert len(results) == 1
            assert results[0].success is True
            assert len(notification_system.alert_history) == 1
    
    @pytest.mark.asyncio
    async def test_process_alert_batch(self, notification_system):
        """測試批量處理告警"""
        alerts_data = [
            {
                'labels': {'alertname': 'Alert1', 'service': 'service1', 'severity': 'critical'},
                'annotations': {'summary': 'Alert 1'},
                'status': 'firing',
                'startsAt': datetime.now().isoformat()
            },
            {
                'labels': {'alertname': 'Alert2', 'service': 'service1', 'severity': 'critical'},
                'annotations': {'summary': 'Alert 2'},
                'status': 'firing',
                'startsAt': datetime.now().isoformat()
            }
        ]
        
        with patch.object(notification_system, '_send_notifications') as mock_send:
            mock_send.return_value = [
                NotificationResult(
                    channel_name='test_console',
                    success=True,
                    message='成功',
                    timestamp=datetime.now(),
                    alert_fingerprint='test'
                )
            ]
            
            results = await notification_system.process_alert_batch(alerts_data)
            
            assert len(results) >= 1
            # 由於分組，應該調用_send_notifications
            mock_send.assert_called()
    
    def test_get_notification_statistics(self, notification_system):
        """測試獲取通知統計信息"""
        # 添加一些測試數據
        notification_system.alert_history = [
            Alert(
                name='TestAlert1',
                severity='critical',
                status='firing',
                summary='Test 1',
                description='Description 1',
                labels={'service': 'test'},
                annotations={},
                starts_at=datetime.now()
            ),
            Alert(
                name='TestAlert2',
                severity='warning',
                status='firing',
                summary='Test 2',
                description='Description 2',
                labels={'service': 'test'},
                annotations={},
                starts_at=datetime.now()
            )
        ]
        
        notification_system.notification_history = [
            NotificationResult(
                channel_name='test_console',
                success=True,
                message='成功',
                timestamp=datetime.now(),
                alert_fingerprint='test1'
            ),
            NotificationResult(
                channel_name='test_webhook',
                success=False,
                message='失敗',
                timestamp=datetime.now(),
                alert_fingerprint='test2'
            )
        ]
        
        stats = notification_system.get_notification_statistics()
        
        assert stats['total_alerts'] == 2
        assert stats['total_notifications'] == 2
        assert stats['successful_notifications'] == 1
        assert stats['failure_rate'] == 0.5
        assert 'channel_statistics' in stats
        assert 'severity_statistics' in stats
        assert stats['severity_statistics']['critical'] == 1
        assert stats['severity_statistics']['warning'] == 1

class TestNotificationChannels:
    """通知管道測試"""
    
    def test_notification_channel_creation(self):
        """測試通知管道創建"""
        channel = NotificationChannel(
            name='test_channel',
            type='webhook',
            config={'url': 'http://test.com'},
            enabled=True,
            severity_filter=['critical']
        )
        
        assert channel.name == 'test_channel'
        assert channel.type == 'webhook'
        assert channel.enabled is True
        assert 'critical' in channel.severity_filter
        assert channel.config['url'] == 'http://test.com'

class TestAlertDataStructures:
    """告警數據結構測試"""
    
    def test_alert_creation(self):
        """測試告警創建"""
        alert = Alert(
            name='TestAlert',
            severity='critical',
            status='firing',
            summary='Test summary',
            description='Test description',
            labels={'service': 'test'},
            annotations={'runbook': 'http://runbook.com'},
            starts_at=datetime.now()
        )
        
        assert alert.name == 'TestAlert'
        assert alert.severity == 'critical'
        assert alert.status == 'firing'
        assert alert.labels['service'] == 'test'
        assert alert.annotations['runbook'] == 'http://runbook.com'
    
    def test_notification_result_creation(self):
        """測試通知結果創建"""
        result = NotificationResult(
            channel_name='test_channel',
            success=True,
            message='Success',
            timestamp=datetime.now(),
            alert_fingerprint='test_fingerprint'
        )
        
        assert result.channel_name == 'test_channel'
        assert result.success is True
        assert result.message == 'Success'
        assert result.alert_fingerprint == 'test_fingerprint'

class TestIntegration:
    """整合測試"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_notification_flow(self, tmp_path):
        """測試端到端通知流程"""
        # 創建配置
        config = {
            'channels': [
                {
                    'name': 'console_test',
                    'type': 'console',
                    'enabled': True,
                    'severity_filter': ['critical', 'warning'],
                    'config': {}
                }
            ]
        }
        
        config_file = tmp_path / "integration_test.yml"
        with open(config_file, 'w') as f:
            yaml.dump(config, f)
        
        # 創建通知系統
        system = AlertNotificationSystem(str(config_file))
        
        # 創建測試告警
        alert_data = {
            'labels': {
                'alertname': 'IntegrationTestAlert',
                'severity': 'critical',
                'service': 'integration-test'
            },
            'annotations': {
                'summary': '整合測試告警',
                'description': '這是一個整合測試告警'
            },
            'status': 'firing',
            'startsAt': datetime.now().isoformat(),
            'fingerprint': 'integration_test_alert'
        }
        
        # 處理告警
        with patch('builtins.print'):  # 抑制控制台輸出
            results = await system.process_alert(alert_data)
        
        # 驗證結果
        assert len(results) == 1
        assert results[0].channel_name == 'console_test'
        assert results[0].success is True
        
        # 驗證統計信息
        stats = system.get_notification_statistics()
        assert stats['total_alerts'] == 1
        assert stats['total_notifications'] == 1
        assert stats['successful_notifications'] == 1

if __name__ == '__main__':
    pytest.main([__file__, '-v'])