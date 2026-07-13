#!/usr/bin/env python3
"""
簡化監控配置管理器
負責管理和驗證簡化版本的監控系統配置
"""

import os
import yaml
import json
import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class MonitoringValidationResult:
    """監控配置驗證結果"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    suggestions: List[str]

class SimplifiedMonitoringConfig:
    """簡化監控配置管理器"""
    
    def __init__(self, base_path: str = "."):
        self.base_path = Path(base_path)
        self.prometheus_config_path = self.base_path / "docker/prometheus/prometheus-simplified.yml"
        self.alerts_config_path = self.base_path / "docker/prometheus/rules/simplified_alerts.yml"
        self.alertmanager_config_path = self.base_path / "docker/alertmanager/alertmanager-simplified.yml"
        self.grafana_dashboard_path = self.base_path / "docker/grafana/dashboards/simplified-monitoring.json"
        
    def validate_prometheus_config(self) -> MonitoringValidationResult:
        """驗證Prometheus配置"""
        errors = []
        warnings = []
        suggestions = []
        
        try:
            if not self.prometheus_config_path.exists():
                errors.append(f"Prometheus配置檔案不存在: {self.prometheus_config_path}")
                return MonitoringValidationResult(False, errors, warnings, suggestions)
            
            with open(self.prometheus_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 檢查必要的配置項
            required_sections = ['global', 'scrape_configs', 'rule_files']
            for section in required_sections:
                if section not in config:
                    errors.append(f"缺少必要配置段: {section}")
            
            # 檢查scrape配置
            if 'scrape_configs' in config:
                scrape_jobs = [job.get('job_name') for job in config['scrape_configs']]
                required_jobs = ['prometheus', 'redteam-api']
                
                for job in required_jobs:
                    if job not in scrape_jobs:
                        errors.append(f"缺少必要的監控任務: {job}")
                
                # 檢查超時設定
                for job_config in config['scrape_configs']:
                    scrape_timeout = job_config.get('scrape_timeout', '30s')
                    scrape_interval = job_config.get('scrape_interval', '60s')
                    
                    if self._parse_duration(scrape_timeout) >= self._parse_duration(scrape_interval):
                        warnings.append(f"任務 {job_config.get('job_name')} 的超時時間應小於抓取間隔")
            
            # 檢查存儲配置
            if 'storage' in config and 'tsdb' in config['storage']:
                retention_time = config['storage']['tsdb'].get('retention.time', '15d')
                retention_size = config['storage']['tsdb'].get('retention.size', '10GB')
                
                if self._parse_duration(retention_time) > 7 * 24 * 3600:  # 7天
                    suggestions.append("建議將數據保留時間設為7天以節省存儲空間")
                
                if self._parse_size(retention_size) > 5 * 1024**3:  # 5GB
                    suggestions.append("建議將數據保留大小設為5GB以節省存儲空間")
            
        except yaml.YAMLError as e:
            errors.append(f"Prometheus配置檔案語法錯誤: {e}")
        except Exception as e:
            errors.append(f"驗證Prometheus配置時發生錯誤: {e}")
        
        is_valid = len(errors) == 0
        return MonitoringValidationResult(is_valid, errors, warnings, suggestions)
    
    def validate_alert_rules(self) -> MonitoringValidationResult:
        """驗證告警規則配置"""
        errors = []
        warnings = []
        suggestions = []
        
        try:
            if not self.alerts_config_path.exists():
                errors.append(f"告警規則檔案不存在: {self.alerts_config_path}")
                return MonitoringValidationResult(False, errors, warnings, suggestions)
            
            with open(self.alerts_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            if 'groups' not in config:
                errors.append("告警規則檔案缺少groups配置")
                return MonitoringValidationResult(False, errors, warnings, suggestions)
            
            # 檢查告警規則
            required_alerts = ['RedTeamAPIDown', 'MongoDBDown', 'RedisDown']
            found_alerts = []
            
            for group in config['groups']:
                if 'rules' not in group:
                    warnings.append(f"告警組 {group.get('name', 'unknown')} 沒有規則")
                    continue
                
                for rule in group['rules']:
                    if 'alert' in rule:
                        alert_name = rule['alert']
                        found_alerts.append(alert_name)
                        
                        # 檢查必要欄位
                        required_fields = ['expr', 'labels', 'annotations']
                        for field in required_fields:
                            if field not in rule:
                                errors.append(f"告警 {alert_name} 缺少必要欄位: {field}")
                        
                        # 檢查嚴重程度
                        if 'labels' in rule and 'severity' not in rule['labels']:
                            warnings.append(f"告警 {alert_name} 沒有設定嚴重程度")
                        
                        # 檢查註解
                        if 'annotations' in rule:
                            required_annotations = ['summary', 'description']
                            for annotation in required_annotations:
                                if annotation not in rule['annotations']:
                                    warnings.append(f"告警 {alert_name} 缺少註解: {annotation}")
            
            # 檢查是否包含必要的告警
            for required_alert in required_alerts:
                if required_alert not in found_alerts:
                    errors.append(f"缺少必要的告警規則: {required_alert}")
            
        except yaml.YAMLError as e:
            errors.append(f"告警規則檔案語法錯誤: {e}")
        except Exception as e:
            errors.append(f"驗證告警規則時發生錯誤: {e}")
        
        is_valid = len(errors) == 0
        return MonitoringValidationResult(is_valid, errors, warnings, suggestions)
    
    def validate_alertmanager_config(self) -> MonitoringValidationResult:
        """驗證Alertmanager配置"""
        errors = []
        warnings = []
        suggestions = []
        
        try:
            if not self.alertmanager_config_path.exists():
                errors.append(f"Alertmanager配置檔案不存在: {self.alertmanager_config_path}")
                return MonitoringValidationResult(False, errors, warnings, suggestions)
            
            with open(self.alertmanager_config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            # 檢查必要配置
            required_sections = ['route', 'receivers']
            for section in required_sections:
                if section not in config:
                    errors.append(f"Alertmanager配置缺少必要段: {section}")
            
            # 檢查路由配置
            if 'route' in config:
                route = config['route']
                if 'receiver' not in route:
                    errors.append("路由配置缺少預設接收器")
                
                # 檢查分組配置
                if 'group_by' not in route:
                    warnings.append("建議配置告警分組以減少通知數量")
            
            # 檢查接收器配置
            if 'receivers' in config:
                receiver_names = [r.get('name') for r in config['receivers']]
                if 'default-receiver' not in receiver_names:
                    warnings.append("建議配置預設接收器")
                
                # 檢查是否有實際的通知配置
                has_notification = False
                for receiver in config['receivers']:
                    if any(key.endswith('_configs') for key in receiver.keys() if key != 'name'):
                        has_notification = True
                        break
                
                if not has_notification:
                    warnings.append("沒有配置任何通知方式")
            
        except yaml.YAMLError as e:
            errors.append(f"Alertmanager配置檔案語法錯誤: {e}")
        except Exception as e:
            errors.append(f"驗證Alertmanager配置時發生錯誤: {e}")
        
        is_valid = len(errors) == 0
        return MonitoringValidationResult(is_valid, errors, warnings, suggestions)
    
    def validate_grafana_dashboard(self) -> MonitoringValidationResult:
        """驗證Grafana儀表板配置"""
        errors = []
        warnings = []
        suggestions = []
        
        try:
            if not self.grafana_dashboard_path.exists():
                errors.append(f"Grafana儀表板檔案不存在: {self.grafana_dashboard_path}")
                return MonitoringValidationResult(False, errors, warnings, suggestions)
            
            with open(self.grafana_dashboard_path, 'r', encoding='utf-8') as f:
                dashboard = json.load(f)
            
            # 檢查基本結構
            required_fields = ['panels', 'title']
            for field in required_fields:
                if field not in dashboard:
                    errors.append(f"儀表板缺少必要欄位: {field}")
            
            # 檢查面板配置
            if 'panels' in dashboard:
                if len(dashboard['panels']) == 0:
                    warnings.append("儀表板沒有任何面板")
                
                for i, panel in enumerate(dashboard['panels']):
                    if 'targets' not in panel:
                        warnings.append(f"面板 {i+1} 沒有數據源配置")
                    elif len(panel['targets']) == 0:
                        warnings.append(f"面板 {i+1} 沒有查詢目標")
                    
                    if 'title' not in panel:
                        warnings.append(f"面板 {i+1} 沒有標題")
            
        except json.JSONDecodeError as e:
            errors.append(f"Grafana儀表板檔案格式錯誤: {e}")
        except Exception as e:
            errors.append(f"驗證Grafana儀表板時發生錯誤: {e}")
        
        is_valid = len(errors) == 0
        return MonitoringValidationResult(is_valid, errors, warnings, suggestions)
    
    def validate_all_configs(self) -> Dict[str, MonitoringValidationResult]:
        """驗證所有監控配置"""
        results = {}
        
        logger.info("開始驗證簡化監控配置...")
        
        results['prometheus'] = self.validate_prometheus_config()
        results['alerts'] = self.validate_alert_rules()
        results['alertmanager'] = self.validate_alertmanager_config()
        results['grafana'] = self.validate_grafana_dashboard()
        
        # 統計結果
        total_errors = sum(len(result.errors) for result in results.values())
        total_warnings = sum(len(result.warnings) for result in results.values())
        
        logger.info(f"監控配置驗證完成: {total_errors} 個錯誤, {total_warnings} 個警告")
        
        return results
    
    def generate_monitoring_summary(self) -> Dict[str, Any]:
        """生成監控配置摘要"""
        validation_results = self.validate_all_configs()
        
        summary = {
            'timestamp': self._get_current_timestamp(),
            'overall_status': 'healthy' if all(r.is_valid for r in validation_results.values()) else 'unhealthy',
            'components': {},
            'recommendations': []
        }
        
        for component, result in validation_results.items():
            summary['components'][component] = {
                'status': 'healthy' if result.is_valid else 'unhealthy',
                'error_count': len(result.errors),
                'warning_count': len(result.warnings),
                'errors': result.errors,
                'warnings': result.warnings
            }
            
            # 收集建議
            summary['recommendations'].extend(result.suggestions)
        
        return summary
    
    def _parse_duration(self, duration_str: str) -> int:
        """解析時間長度字符串為秒數"""
        if duration_str.endswith('s'):
            return int(duration_str[:-1])
        elif duration_str.endswith('m'):
            return int(duration_str[:-1]) * 60
        elif duration_str.endswith('h'):
            return int(duration_str[:-1]) * 3600
        elif duration_str.endswith('d'):
            return int(duration_str[:-1]) * 86400
        else:
            return int(duration_str)
    
    def _parse_size(self, size_str: str) -> int:
        """解析大小字符串為字節數"""
        size_str = size_str.upper()
        if size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024**3
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024**2
        elif size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        else:
            return int(size_str)
    
    def _get_current_timestamp(self) -> str:
        """獲取當前時間戳"""
        from datetime import datetime
        return datetime.now().isoformat()

def main():
    """主函數 - 用於命令行執行"""
    import argparse
    
    parser = argparse.ArgumentParser(description='簡化監控配置驗證工具')
    parser.add_argument('--base-path', default='.', help='項目根目錄路徑')
    parser.add_argument('--output', help='輸出結果到檔案')
    parser.add_argument('--verbose', '-v', action='store_true', help='詳細輸出')
    
    args = parser.parse_args()
    
    # 設定日誌級別
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # 創建配置管理器
    config_manager = SimplifiedMonitoringConfig(args.base_path)
    
    # 驗證配置
    results = config_manager.validate_all_configs()
    
    # 生成摘要
    summary = config_manager.generate_monitoring_summary()
    
    # 輸出結果
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        print(f"驗證結果已保存到: {args.output}")
    else:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    
    # 返回適當的退出碼
    exit_code = 0 if summary['overall_status'] == 'healthy' else 1
    return exit_code

if __name__ == '__main__':
    exit(main())