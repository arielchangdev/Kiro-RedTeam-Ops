#!/usr/bin/env python3
"""
告警通知系統命令行工具
提供告警通知系統的管理和測試功能
"""

import asyncio
import json
import sys
import argparse
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from alert_notification_system import AlertNotificationSystem, Alert

class AlertNotificationCLI:
    """告警通知系統CLI"""
    
    def __init__(self):
        self.notification_system = None
        self.setup_logging()
    
    def setup_logging(self):
        """設定日誌"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    async def initialize_system(self, config_path: str = None):
        """初始化通知系統"""
        try:
            self.notification_system = AlertNotificationSystem(config_path)
            self.logger.info("告警通知系統初始化成功")
        except Exception as e:
            self.logger.error(f"初始化告警通知系統失敗: {e}")
            sys.exit(1)
    
    async def send_test_alert(self, severity: str = "warning", service: str = "test"):
        """發送測試告警"""
        test_alert_data = {
            'labels': {
                'alertname': 'TestAlert',
                'severity': severity,
                'service': service,
                'instance': 'localhost:8000'
            },
            'annotations': {
                'summary': f'測試告警 - {severity.upper()}',
                'description': f'這是一個 {severity} 級別的測試告警，用於驗證通知系統功能',
                'runbook_url': 'https://docs.redteam-automation.com/alerts/test'
            },
            'status': 'firing',
            'startsAt': datetime.now().isoformat(),
            'generatorURL': 'http://localhost:9090/graph',
            'fingerprint': f'test_alert_{severity}_{service}'
        }
        
        print(f"發送測試告警: {severity} 級別")
        results = await self.notification_system.process_alert(test_alert_data)
        
        print(f"通知發送完成，共 {len(results)} 個結果:")
        for result in results:
            status = "✓ 成功" if result.success else "✗ 失敗"
            print(f"  {result.channel_name}: {status} - {result.message}")
        
        return results
    
    async def send_batch_test_alerts(self, count: int = 3):
        """發送批量測試告警"""
        alerts_data = []
        
        for i in range(count):
            severity = ["critical", "warning", "info"][i % 3]
            service = ["redteam-api", "mongodb", "redis"][i % 3]
            
            alert_data = {
                'labels': {
                    'alertname': f'BatchTestAlert{i+1}',
                    'severity': severity,
                    'service': service,
                    'instance': f'localhost:{8000+i}'
                },
                'annotations': {
                    'summary': f'批量測試告警 #{i+1}',
                    'description': f'批量測試中的第 {i+1} 個告警'
                },
                'status': 'firing',
                'startsAt': datetime.now().isoformat(),
                'fingerprint': f'batch_test_alert_{i}'
            }
            alerts_data.append(alert_data)
        
        print(f"發送 {count} 個批量測試告警...")
        results = await self.notification_system.process_alert_batch(alerts_data)
        
        print(f"批量通知發送完成，共 {len(results)} 個結果:")
        for result in results:
            status = "✓ 成功" if result.success else "✗ 失敗"
            print(f"  {result.channel_name}: {status} - {result.message}")
        
        return results
    
    def list_channels(self):
        """列出所有通知管道"""
        if not self.notification_system:
            print("錯誤: 通知系統未初始化")
            return
        
        channels = self.notification_system.channels
        
        print(f"配置的通知管道 ({len(channels)} 個):")
        print("-" * 60)
        
        for name, channel in channels.items():
            status = "啟用" if channel.enabled else "停用"
            severity_filter = ", ".join(channel.severity_filter) if channel.severity_filter else "全部"
            
            print(f"名稱: {name}")
            print(f"  類型: {channel.type}")
            print(f"  狀態: {status}")
            print(f"  嚴重程度過濾: {severity_filter}")
            print(f"  配置: {json.dumps(channel.config, indent=4, ensure_ascii=False)}")
            print()
    
    def show_statistics(self):
        """顯示通知統計信息"""
        if not self.notification_system:
            print("錯誤: 通知系統未初始化")
            return
        
        stats = self.notification_system.get_notification_statistics()
        
        print("告警通知統計信息:")
        print("-" * 40)
        print(f"總告警數: {stats['total_alerts']}")
        print(f"總通知數: {stats['total_notifications']}")
        print(f"成功通知數: {stats['successful_notifications']}")
        print(f"失敗率: {stats['failure_rate']:.2%}")
        print(f"活躍管道數: {stats['active_channels']}")
        
        print("\n按管道統計:")
        for channel, channel_stats in stats['channel_statistics'].items():
            success_rate = channel_stats['success'] / max(channel_stats['total'], 1)
            print(f"  {channel}: {channel_stats['total']} 總數, {success_rate:.2%} 成功率")
        
        print("\n按嚴重程度統計:")
        for severity, count in stats['severity_statistics'].items():
            print(f"  {severity}: {count} 個告警")
    
    def validate_config(self, config_path: str):
        """驗證配置檔案"""
        try:
            config_file = Path(config_path)
            if not config_file.exists():
                print(f"錯誤: 配置檔案不存在: {config_path}")
                return False
            
            # 嘗試載入配置
            test_system = AlertNotificationSystem(config_path)
            
            print(f"配置檔案驗證成功: {config_path}")
            print(f"載入了 {len(test_system.channels)} 個通知管道")
            
            # 顯示配置摘要
            enabled_channels = [name for name, channel in test_system.channels.items() if channel.enabled]
            disabled_channels = [name for name, channel in test_system.channels.items() if not channel.enabled]
            
            if enabled_channels:
                print(f"啟用的管道: {', '.join(enabled_channels)}")
            if disabled_channels:
                print(f"停用的管道: {', '.join(disabled_channels)}")
            
            return True
            
        except Exception as e:
            print(f"配置檔案驗證失敗: {e}")
            return False
    
    async def simulate_alert_scenario(self, scenario: str):
        """模擬告警場景"""
        scenarios = {
            'api_down': {
                'name': 'API服務停機',
                'alerts': [
                    {
                        'labels': {'alertname': 'RedTeamAPIDown', 'severity': 'critical', 'service': 'redteam-api'},
                        'annotations': {'summary': 'API服務不可用', 'description': 'Red Team API服務已停止回應超過2分鐘'},
                        'status': 'firing'
                    }
                ]
            },
            'database_issues': {
                'name': '資料庫問題',
                'alerts': [
                    {
                        'labels': {'alertname': 'MongoDBDown', 'severity': 'critical', 'service': 'mongodb'},
                        'annotations': {'summary': 'MongoDB不可用', 'description': 'MongoDB服務已停止回應'},
                        'status': 'firing'
                    },
                    {
                        'labels': {'alertname': 'RedisDown', 'severity': 'critical', 'service': 'redis'},
                        'annotations': {'summary': 'Redis不可用', 'description': 'Redis服務已停止回應'},
                        'status': 'firing'
                    }
                ]
            },
            'system_overload': {
                'name': '系統過載',
                'alerts': [
                    {
                        'labels': {'alertname': 'HighCPUUsage', 'severity': 'warning', 'service': 'system'},
                        'annotations': {'summary': 'CPU使用率過高', 'description': 'CPU使用率超過85%'},
                        'status': 'firing'
                    },
                    {
                        'labels': {'alertname': 'HighMemoryUsage', 'severity': 'warning', 'service': 'system'},
                        'annotations': {'summary': '記憶體使用率過高', 'description': '記憶體使用率超過90%'},
                        'status': 'firing'
                    },
                    {
                        'labels': {'alertname': 'DiskSpaceLow', 'severity': 'critical', 'service': 'system'},
                        'annotations': {'summary': '磁碟空間不足', 'description': '磁碟使用率超過95%'},
                        'status': 'firing'
                    }
                ]
            }
        }
        
        if scenario not in scenarios:
            print(f"錯誤: 未知的場景 '{scenario}'")
            print(f"可用場景: {', '.join(scenarios.keys())}")
            return
        
        scenario_data = scenarios[scenario]
        print(f"模擬場景: {scenario_data['name']}")
        
        # 準備告警數據
        alerts_data = []
        for alert_template in scenario_data['alerts']:
            alert_data = {
                **alert_template,
                'startsAt': datetime.now().isoformat(),
                'fingerprint': f"scenario_{scenario}_{alert_template['labels']['alertname']}"
            }
            alerts_data.append(alert_data)
        
        # 發送告警
        results = await self.notification_system.process_alert_batch(alerts_data)
        
        print(f"場景模擬完成，發送了 {len(alerts_data)} 個告警，產生 {len(results)} 個通知")
        
        # 顯示結果摘要
        success_count = sum(1 for r in results if r.success)
        print(f"通知成功率: {success_count}/{len(results)} ({success_count/max(len(results), 1):.2%})")

def main():
    """主函數"""
    parser = argparse.ArgumentParser(description='告警通知系統CLI工具')
    parser.add_argument('--config', '-c', help='配置檔案路徑', default='config/alert_notifications.yml')
    parser.add_argument('--verbose', '-v', action='store_true', help='詳細輸出')
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    # 測試告警命令
    test_parser = subparsers.add_parser('test', help='發送測試告警')
    test_parser.add_argument('--severity', choices=['critical', 'warning', 'info'], default='warning', help='告警嚴重程度')
    test_parser.add_argument('--service', default='test', help='服務名稱')
    
    # 批量測試命令
    batch_parser = subparsers.add_parser('batch-test', help='發送批量測試告警')
    batch_parser.add_argument('--count', type=int, default=3, help='告警數量')
    
    # 列出管道命令
    subparsers.add_parser('list-channels', help='列出所有通知管道')
    
    # 統計信息命令
    subparsers.add_parser('stats', help='顯示通知統計信息')
    
    # 驗證配置命令
    validate_parser = subparsers.add_parser('validate', help='驗證配置檔案')
    validate_parser.add_argument('config_file', help='要驗證的配置檔案路徑')
    
    # 場景模擬命令
    scenario_parser = subparsers.add_parser('simulate', help='模擬告警場景')
    scenario_parser.add_argument('scenario', choices=['api_down', 'database_issues', 'system_overload'], help='要模擬的場景')
    
    args = parser.parse_args()
    
    # 設定日誌級別
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 創建CLI實例
    cli = AlertNotificationCLI()
    
    async def run_command():
        if args.command in ['test', 'batch-test', 'list-channels', 'stats', 'simulate']:
            await cli.initialize_system(args.config)
        
        if args.command == 'test':
            await cli.send_test_alert(args.severity, args.service)
        elif args.command == 'batch-test':
            await cli.send_batch_test_alerts(args.count)
        elif args.command == 'list-channels':
            cli.list_channels()
        elif args.command == 'stats':
            cli.show_statistics()
        elif args.command == 'validate':
            cli.validate_config(args.config_file)
        elif args.command == 'simulate':
            await cli.simulate_alert_scenario(args.scenario)
        else:
            parser.print_help()
    
    # 執行命令
    try:
        asyncio.run(run_command())
    except KeyboardInterrupt:
        print("\n操作已取消")
    except Exception as e:
        print(f"執行錯誤: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()