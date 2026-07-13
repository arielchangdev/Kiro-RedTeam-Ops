#!/usr/bin/env python3
"""
簡化監控系統測試
測試基礎監控配置的正確性和功能
"""

import pytest
import yaml
import json
import os
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.core.monitoring.simplified_monitoring_config import (
    SimplifiedMonitoringConfig,
    MonitoringValidationResult
)

class TestSimplifiedMonitoringConfig:
    """簡化監控配置測試類"""
    
    @pytest.fixture
    def config_manager(self, tmp_path):
        """創建測試用的配置管理器"""
        # 創建測試目錄結構
        docker_dir = tmp_path / "docker"
        prometheus_dir = docker_dir / "prometheus"
        rules_dir = prometheus_dir / "rules"
        alertmanager_dir = docker_dir / "alertmanager"
        grafana_dir = docker_dir / "grafana" / "dashboards"
        
        prometheus_dir.mkdir(parents=True)
        rules_dir.mkdir(parents=True)
        alertmanager_dir.mkdir(parents=True)
        grafana_dir.mkdir(parents=True)
        
        return SimplifiedMonitoringConfig(str(tmp_path))
    
    def test_validate_prometheus_config_missing_file(self, config_manager):
        """測試Prometheus配置檔案不存在的情況"""
        result = config_manager.validate_prometheus_config()
        
        assert not result.is_valid
        assert len(result.errors) > 0
        assert "不存在" in result.errors[0]
    
    def test_validate_prometheus_config_valid(self, config_manager):
        """測試有效的Prometheus配置"""
        # 創建有效的配置檔案
        config = {
            'global': {
                'scrape_interval': '60s',
                'evaluation_interval': '60s'
            },
            'rule_files': ['/etc/prometheus/rules/*.yml'],
            'scrape_configs': [
                {
                    'job_name': 'prometheus',
                    'static_configs': [{'targets': ['localhost:9090']}]
                },
                {
                    'job_name': 'redteam-api',
                    'static_configs': [{'targets': ['redteam-api:8000']}]
                }
            ],
            'storage': {
                'tsdb': {
                    'retention.time': '7d',
                    'retention.size': '5GB'
                }
            }
        }
        
        with open(config_manager.prometheus_config_path, 'w') as f:
            yaml.dump(config, f)
        
        result = config_manager.validate_prometheus_config()
        
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_prometheus_config_missing_required_job(self, config_manager):
        """測試缺少必要監控任務的配置"""
        config = {
            'global': {'scrape_interval': '60s'},
            'rule_files': [],
            'scrape_configs': [
                {
                    'job_name': 'prometheus',
                    'static_configs': [{'targets': ['localhost:9090']}]
                }
                # 缺少 redteam-api 任務
            ]
        }
        
        with open(config_manager.prometheus_config_path, 'w') as f:
            yaml.dump(config, f)
        
        result = config_manager.validate_prometheus_config()
        
        assert not result.is_valid
        assert any('redteam-api' in error for error in result.errors)
    
    def test_validate_alert_rules_valid(self, config_manager):
        """測試有效的告警規則配置"""
        rules = {
            'groups': [
                {
                    'name': 'core_service_alerts',
                    'rules': [
                        {
                            'alert': 'RedTeamAPIDown',
                            'expr': 'up{job="redteam-api"} == 0',
                            'for': '2m',
                            'labels': {'severity': 'critical'},
                            'annotations': {
                                'summary': 'API服務不可用',
                                'description': 'API服務已停止回應'
                            }
                        },
                        {
                            'alert': 'MongoDBDown',
                            'expr': 'up{job="mongodb"} == 0',
                            'for': '3m',
                            'labels': {'severity': 'critical'},
                            'annotations': {
                                'summary': 'MongoDB不可用',
                                'description': 'MongoDB服務已停止回應'
                            }
                        },
                        {
                            'alert': 'RedisDown',
                            'expr': 'up{job="redis"} == 0',
                            'for': '3m',
                            'labels': {'severity': 'critical'},
                            'annotations': {
                                'summary': 'Redis不可用',
                                'description': 'Redis服務已停止回應'
                            }
                        }
                    ]
                }
            ]
        }
        
        with open(config_manager.alerts_config_path, 'w') as f:
            yaml.dump(rules, f)
        
        result = config_manager.validate_alert_rules()
        
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_alert_rules_missing_required_alert(self, config_manager):
        """測試缺少必要告警規則的配置"""
        rules = {
            'groups': [
                {
                    'name': 'test_group',
                    'rules': [
                        {
                            'alert': 'RedTeamAPIDown',
                            'expr': 'up{job="redteam-api"} == 0',
                            'labels': {'severity': 'critical'},
                            'annotations': {'summary': 'API down', 'description': 'API is down'}
                        }
                        # 缺少 MongoDBDown 和 RedisDown
                    ]
                }
            ]
        }
        
        with open(config_manager.alerts_config_path, 'w') as f:
            yaml.dump(rules, f)
        
        result = config_manager.validate_alert_rules()
        
        assert not result.is_valid
        assert any('MongoDBDown' in error for error in result.errors)
        assert any('RedisDown' in error for error in result.errors)
    
    def test_validate_alertmanager_config_valid(self, config_manager):
        """測試有效的Alertmanager配置"""
        config = {
            'global': {'resolve_timeout': '5m'},
            'route': {
                'group_by': ['alertname'],
                'receiver': 'default-receiver'
            },
            'receivers': [
                {
                    'name': 'default-receiver',
                    'webhook_configs': [
                        {'url': 'http://localhost:8000/alerts'}
                    ]
                }
            ]
        }
        
        with open(config_manager.alertmanager_config_path, 'w') as f:
            yaml.dump(config, f)
        
        result = config_manager.validate_alertmanager_config()
        
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_grafana_dashboard_valid(self, config_manager):
        """測試有效的Grafana儀表板配置"""
        dashboard = {
            'title': '簡化監控儀表板',
            'panels': [
                {
                    'title': '服務狀態',
                    'targets': [
                        {'expr': 'up{job="redteam-api"}'}
                    ]
                },
                {
                    'title': '系統資源',
                    'targets': [
                        {'expr': 'node_memory_MemAvailable_bytes'}
                    ]
                }
            ]
        }
        
        with open(config_manager.grafana_dashboard_path, 'w') as f:
            json.dump(dashboard, f)
        
        result = config_manager.validate_grafana_dashboard()
        
        assert result.is_valid
        assert len(result.errors) == 0
    
    def test_validate_all_configs(self, config_manager):
        """測試驗證所有配置"""
        # 創建基本的配置檔案
        self._create_basic_configs(config_manager)
        
        results = config_manager.validate_all_configs()
        
        assert 'prometheus' in results
        assert 'alerts' in results
        assert 'alertmanager' in results
        assert 'grafana' in results
        
        # 檢查是否所有配置都有效
        all_valid = all(result.is_valid for result in results.values())
        assert all_valid
    
    def test_generate_monitoring_summary(self, config_manager):
        """測試生成監控摘要"""
        # 創建基本的配置檔案
        self._create_basic_configs(config_manager)
        
        summary = config_manager.generate_monitoring_summary()
        
        assert 'timestamp' in summary
        assert 'overall_status' in summary
        assert 'components' in summary
        assert 'recommendations' in summary
        
        # 檢查組件狀態
        for component in ['prometheus', 'alerts', 'alertmanager', 'grafana']:
            assert component in summary['components']
            assert 'status' in summary['components'][component]
            assert 'error_count' in summary['components'][component]
    
    def test_parse_duration(self, config_manager):
        """測試時間長度解析"""
        assert config_manager._parse_duration('30s') == 30
        assert config_manager._parse_duration('5m') == 300
        assert config_manager._parse_duration('2h') == 7200
        assert config_manager._parse_duration('1d') == 86400
    
    def test_parse_size(self, config_manager):
        """測試大小解析"""
        assert config_manager._parse_size('1KB') == 1024
        assert config_manager._parse_size('1MB') == 1024**2
        assert config_manager._parse_size('1GB') == 1024**3
    
    def _create_basic_configs(self, config_manager):
        """創建基本的測試配置檔案"""
        # Prometheus配置
        prometheus_config = {
            'global': {'scrape_interval': '60s'},
            'rule_files': ['/etc/prometheus/rules/*.yml'],
            'scrape_configs': [
                {'job_name': 'prometheus', 'static_configs': [{'targets': ['localhost:9090']}]},
                {'job_name': 'redteam-api', 'static_configs': [{'targets': ['redteam-api:8000']}]}
            ]
        }
        with open(config_manager.prometheus_config_path, 'w') as f:
            yaml.dump(prometheus_config, f)
        
        # 告警規則
        alert_rules = {
            'groups': [{
                'name': 'core_alerts',
                'rules': [
                    {
                        'alert': 'RedTeamAPIDown',
                        'expr': 'up{job="redteam-api"} == 0',
                        'labels': {'severity': 'critical'},
                        'annotations': {'summary': 'API down', 'description': 'API is down'}
                    },
                    {
                        'alert': 'MongoDBDown',
                        'expr': 'up{job="mongodb"} == 0',
                        'labels': {'severity': 'critical'},
                        'annotations': {'summary': 'MongoDB down', 'description': 'MongoDB is down'}
                    },
                    {
                        'alert': 'RedisDown',
                        'expr': 'up{job="redis"} == 0',
                        'labels': {'severity': 'critical'},
                        'annotations': {'summary': 'Redis down', 'description': 'Redis is down'}
                    }
                ]
            }]
        }
        with open(config_manager.alerts_config_path, 'w') as f:
            yaml.dump(alert_rules, f)
        
        # Alertmanager配置
        alertmanager_config = {
            'route': {'receiver': 'default-receiver'},
            'receivers': [{'name': 'default-receiver', 'webhook_configs': [{'url': 'http://localhost:8000/alerts'}]}]
        }
        with open(config_manager.alertmanager_config_path, 'w') as f:
            yaml.dump(alertmanager_config, f)
        
        # Grafana儀表板
        grafana_dashboard = {
            'title': 'Test Dashboard',
            'panels': [{'title': 'Test Panel', 'targets': [{'expr': 'up'}]}]
        }
        with open(config_manager.grafana_dashboard_path, 'w') as f:
            json.dump(grafana_dashboard, f)

class TestMonitoringIntegration:
    """監控系統整合測試"""
    
    def test_monitoring_config_files_exist(self):
        """測試監控配置檔案是否存在"""
        base_path = Path(".")
        
        config_files = [
            "docker/prometheus/prometheus-simplified.yml",
            "docker/prometheus/rules/simplified_alerts.yml",
            "docker/alertmanager/alertmanager-simplified.yml",
            "docker/grafana/dashboards/simplified-monitoring.json"
        ]
        
        for config_file in config_files:
            file_path = base_path / config_file
            assert file_path.exists(), f"配置檔案不存在: {config_file}"
    
    def test_prometheus_config_syntax(self):
        """測試Prometheus配置語法"""
        config_path = Path("docker/prometheus/prometheus-simplified.yml")
        
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 檢查基本結構
            assert 'global' in config
            assert 'scrape_configs' in config
            assert isinstance(config['scrape_configs'], list)
            assert len(config['scrape_configs']) > 0
    
    def test_alert_rules_syntax(self):
        """測試告警規則語法"""
        rules_path = Path("docker/prometheus/rules/simplified_alerts.yml")
        
        if rules_path.exists():
            with open(rules_path, 'r', encoding='utf-8') as f:
                rules = yaml.safe_load(f)
            
            # 檢查基本結構
            assert 'groups' in rules
            assert isinstance(rules['groups'], list)
            
            for group in rules['groups']:
                assert 'name' in group
                assert 'rules' in group
                assert isinstance(group['rules'], list)
    
    def test_grafana_dashboard_syntax(self):
        """測試Grafana儀表板語法"""
        dashboard_path = Path("docker/grafana/dashboards/simplified-monitoring.json")
        
        if dashboard_path.exists():
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                dashboard = json.load(f)
            
            # 檢查基本結構
            assert 'title' in dashboard
            assert 'panels' in dashboard
            assert isinstance(dashboard['panels'], list)

if __name__ == '__main__':
    pytest.main([__file__, '-v'])