#!/usr/bin/env python3
"""
告警通知系統
實作多種通知管道的告警處理機制
"""

import asyncio
import json
import logging
import smtplib
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import yaml

try:
    from email.mime.text import MimeText
    from email.mime.multipart import MimeMultipart
except ImportError:
    # Fallback for systems without email support
    MimeText = None
    MimeMultipart = None

logger = logging.getLogger(__name__)

@dataclass
class Alert:
    """告警數據結構"""
    name: str
    severity: str
    status: str  # firing, resolved
    summary: str
    description: str
    labels: Dict[str, str]
    annotations: Dict[str, str]
    starts_at: datetime
    ends_at: Optional[datetime] = None
    generator_url: Optional[str] = None
    fingerprint: Optional[str] = None

@dataclass
class NotificationChannel:
    """通知管道配置"""
    name: str
    type: str  # email, webhook, slack, teams
    config: Dict[str, Any]
    enabled: bool = True
    severity_filter: List[str] = None  # 只處理特定嚴重程度的告警

@dataclass
class NotificationResult:
    """通知結果"""
    channel_name: str
    success: bool
    message: str
    timestamp: datetime
    alert_fingerprint: str

class AlertNotificationSystem:
    """告警通知系統主類"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or "config/alert_notifications.yml"
        self.channels: Dict[str, NotificationChannel] = {}
        self.alert_history: List[Alert] = []
        self.notification_history: List[NotificationResult] = []
        self.suppression_rules: Dict[str, Dict] = {}
        self.grouping_rules: Dict[str, Dict] = {}
        
        # 載入配置
        self._load_config()
        
        # 初始化通知處理器
        self.notification_handlers = {
            'email': self._send_email_notification,
            'webhook': self._send_webhook_notification,
            'slack': self._send_slack_notification,
            'teams': self._send_teams_notification,
            'console': self._send_console_notification
        }
    
    def _load_config(self):
        """載入通知配置"""
        try:
            config_file = Path(self.config_path)
            if config_file.exists():
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                # 載入通知管道
                for channel_config in config.get('channels', []):
                    channel = NotificationChannel(**channel_config)
                    self.channels[channel.name] = channel
                
                # 載入抑制規則
                self.suppression_rules = config.get('suppression_rules', {})
                
                # 載入分組規則
                self.grouping_rules = config.get('grouping_rules', {})
                
                logger.info(f"載入了 {len(self.channels)} 個通知管道")
            else:
                logger.warning(f"通知配置檔案不存在: {self.config_path}")
                self._create_default_config()
        except Exception as e:
            logger.error(f"載入通知配置失敗: {e}")
            self._create_default_config()
    
    def _create_default_config(self):
        """創建預設配置"""
        default_channels = [
            NotificationChannel(
                name="console",
                type="console",
                config={},
                enabled=True,
                severity_filter=["critical", "warning"]
            ),
            NotificationChannel(
                name="webhook",
                type="webhook",
                config={
                    "url": "http://localhost:8000/api/v1/alerts/webhook",
                    "timeout": 30,
                    "headers": {
                        "Content-Type": "application/json",
                        "Authorization": "Bearer webhook-token"
                    }
                },
                enabled=True,
                severity_filter=["critical"]
            )
        ]
        
        for channel in default_channels:
            self.channels[channel.name] = channel
        
        logger.info("使用預設通知配置")
    
    async def process_alert(self, alert_data: Dict[str, Any]) -> List[NotificationResult]:
        """處理單個告警"""
        try:
            # 解析告警數據
            alert = self._parse_alert_data(alert_data)
            
            # 檢查是否應該抑制此告警
            if self._should_suppress_alert(alert):
                logger.info(f"告警被抑制: {alert.name}")
                return []
            
            # 添加到歷史記錄
            self.alert_history.append(alert)
            
            # 發送通知
            results = await self._send_notifications(alert)
            
            # 記錄通知結果
            self.notification_history.extend(results)
            
            return results
            
        except Exception as e:
            logger.error(f"處理告警失敗: {e}")
            return []
    
    async def process_alert_batch(self, alerts_data: List[Dict[str, Any]]) -> List[NotificationResult]:
        """批量處理告警"""
        all_results = []
        
        # 按分組規則對告警進行分組
        grouped_alerts = self._group_alerts(alerts_data)
        
        # 處理每個分組
        for group_key, alerts in grouped_alerts.items():
            if len(alerts) == 1:
                # 單個告警直接處理
                results = await self.process_alert(alerts[0])
                all_results.extend(results)
            else:
                # 多個告警合併處理
                results = await self._process_grouped_alerts(group_key, alerts)
                all_results.extend(results)
        
        return all_results
    
    def _parse_alert_data(self, alert_data: Dict[str, Any]) -> Alert:
        """解析告警數據"""
        # 處理Alertmanager格式的告警數據
        labels = alert_data.get('labels', {})
        annotations = alert_data.get('annotations', {})
        
        alert = Alert(
            name=labels.get('alertname', 'Unknown'),
            severity=labels.get('severity', 'warning'),
            status=alert_data.get('status', 'firing'),
            summary=annotations.get('summary', ''),
            description=annotations.get('description', ''),
            labels=labels,
            annotations=annotations,
            starts_at=self._parse_timestamp(alert_data.get('startsAt')),
            ends_at=self._parse_timestamp(alert_data.get('endsAt')),
            generator_url=alert_data.get('generatorURL'),
            fingerprint=alert_data.get('fingerprint')
        )
        
        return alert
    
    def _parse_timestamp(self, timestamp_str: Optional[str]) -> Optional[datetime]:
        """解析時間戳"""
        if not timestamp_str:
            return None
        
        try:
            # 處理ISO格式時間戳
            if 'T' in timestamp_str:
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            else:
                return datetime.fromisoformat(timestamp_str)
        except Exception:
            return None
    
    def _should_suppress_alert(self, alert: Alert) -> bool:
        """檢查是否應該抑制告警"""
        # 檢查抑制規則
        for rule_name, rule in self.suppression_rules.items():
            if self._matches_suppression_rule(alert, rule):
                logger.debug(f"告警 {alert.name} 匹配抑制規則: {rule_name}")
                return True
        
        # 檢查重複告警
        if self._is_duplicate_alert(alert):
            logger.debug(f"告警 {alert.name} 是重複告警")
            return True
        
        return False
    
    def _matches_suppression_rule(self, alert: Alert, rule: Dict) -> bool:
        """檢查告警是否匹配抑制規則"""
        # 檢查標籤匹配
        if 'labels' in rule:
            for key, value in rule['labels'].items():
                if alert.labels.get(key) != value:
                    return False
        
        # 檢查嚴重程度
        if 'severity' in rule:
            if alert.severity not in rule['severity']:
                return False
        
        # 檢查時間窗口
        if 'time_window' in rule:
            window_minutes = rule['time_window']
            cutoff_time = datetime.now() - timedelta(minutes=window_minutes)
            if alert.starts_at < cutoff_time:
                return False
        
        return True
    
    def _is_duplicate_alert(self, alert: Alert) -> bool:
        """檢查是否為重複告警"""
        # 在最近的告警中查找相同的告警
        recent_cutoff = datetime.now() - timedelta(minutes=5)
        
        for historical_alert in reversed(self.alert_history[-100:]):  # 只檢查最近100個告警
            if historical_alert.starts_at < recent_cutoff:
                break
            
            if (historical_alert.name == alert.name and
                historical_alert.fingerprint == alert.fingerprint and
                historical_alert.status == alert.status):
                return True
        
        return False
    
    def _group_alerts(self, alerts_data: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """按分組規則對告警進行分組"""
        groups = {}
        
        for alert_data in alerts_data:
            group_key = self._get_group_key(alert_data)
            if group_key not in groups:
                groups[group_key] = []
            groups[group_key].append(alert_data)
        
        return groups
    
    def _get_group_key(self, alert_data: Dict[str, Any]) -> str:
        """獲取告警的分組鍵"""
        labels = alert_data.get('labels', {})
        
        # 預設分組規則：按服務和嚴重程度分組
        service = labels.get('service', 'unknown')
        severity = labels.get('severity', 'unknown')
        
        return f"{service}:{severity}"
    
    async def _process_grouped_alerts(self, group_key: str, alerts_data: List[Dict[str, Any]]) -> List[NotificationResult]:
        """處理分組的告警"""
        logger.info(f"處理分組告警: {group_key}, 數量: {len(alerts_data)}")
        
        # 創建合併的告警摘要
        summary_alert = self._create_summary_alert(group_key, alerts_data)
        
        # 發送合併通知
        results = await self._send_notifications(summary_alert)
        
        return results
    
    def _create_summary_alert(self, group_key: str, alerts_data: List[Dict[str, Any]]) -> Alert:
        """創建合併告警摘要"""
        first_alert = alerts_data[0]
        labels = first_alert.get('labels', {})
        
        summary = f"分組告警: {group_key} ({len(alerts_data)} 個告警)"
        description = f"以下 {len(alerts_data)} 個告警被分組處理:\n"
        
        for i, alert_data in enumerate(alerts_data[:5], 1):  # 最多顯示5個
            alert_labels = alert_data.get('labels', {})
            alert_annotations = alert_data.get('annotations', {})
            description += f"{i}. {alert_labels.get('alertname', 'Unknown')}: {alert_annotations.get('summary', '')}\n"
        
        if len(alerts_data) > 5:
            description += f"... 還有 {len(alerts_data) - 5} 個告警"
        
        return Alert(
            name=f"GroupedAlert_{group_key}",
            severity=labels.get('severity', 'warning'),
            status='firing',
            summary=summary,
            description=description,
            labels=labels,
            annotations={'summary': summary, 'description': description},
            starts_at=datetime.now(),
            fingerprint=f"grouped_{group_key}_{len(alerts_data)}"
        )
    
    async def _send_notifications(self, alert: Alert) -> List[NotificationResult]:
        """發送通知到所有適用的管道"""
        results = []
        
        for channel_name, channel in self.channels.items():
            if not channel.enabled:
                continue
            
            # 檢查嚴重程度過濾
            if channel.severity_filter and alert.severity not in channel.severity_filter:
                continue
            
            # 發送通知
            try:
                handler = self.notification_handlers.get(channel.type)
                if handler:
                    success, message = await handler(alert, channel)
                    result = NotificationResult(
                        channel_name=channel_name,
                        success=success,
                        message=message,
                        timestamp=datetime.now(),
                        alert_fingerprint=alert.fingerprint or alert.name
                    )
                    results.append(result)
                else:
                    logger.warning(f"不支援的通知類型: {channel.type}")
            except Exception as e:
                logger.error(f"發送通知失敗 ({channel_name}): {e}")
                result = NotificationResult(
                    channel_name=channel_name,
                    success=False,
                    message=str(e),
                    timestamp=datetime.now(),
                    alert_fingerprint=alert.fingerprint or alert.name
                )
                results.append(result)
        
        return results
    
    async def _send_email_notification(self, alert: Alert, channel: NotificationChannel) -> tuple[bool, str]:
        """發送電子郵件通知"""
        try:
            if MimeText is None or MimeMultipart is None:
                return False, "電子郵件功能不可用：缺少email.mime模組"
            
            config = channel.config
            
            # 創建郵件內容
            msg = MimeMultipart()
            msg['From'] = config.get('from_email', 'alerts@redteam-automation.com')
            msg['To'] = config.get('to_email', 'admin@company.com')
            msg['Subject'] = f"[{alert.severity.upper()}] {alert.summary}"
            
            # 郵件正文
            body = f"""
告警詳情:
名稱: {alert.name}
嚴重程度: {alert.severity}
狀態: {alert.status}
摘要: {alert.summary}
描述: {alert.description}
開始時間: {alert.starts_at}
結束時間: {alert.ends_at or '進行中'}

標籤:
{json.dumps(alert.labels, indent=2, ensure_ascii=False)}

註解:
{json.dumps(alert.annotations, indent=2, ensure_ascii=False)}
"""
            
            msg.attach(MimeText(body, 'plain', 'utf-8'))
            
            # 發送郵件
            smtp_server = config.get('smtp_server', 'localhost')
            smtp_port = config.get('smtp_port', 587)
            username = config.get('username')
            password = config.get('password')
            
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                if username and password:
                    server.starttls()
                    server.login(username, password)
                
                server.send_message(msg)
            
            return True, "郵件發送成功"
            
        except Exception as e:
            return False, f"郵件發送失敗: {e}"
    
    async def _send_webhook_notification(self, alert: Alert, channel: NotificationChannel) -> tuple[bool, str]:
        """發送Webhook通知"""
        try:
            config = channel.config
            url = config.get('url')
            timeout = config.get('timeout', 30)
            headers = config.get('headers', {})
            
            # 準備payload
            alert_dict = asdict(alert)
            # 轉換datetime對象為字符串
            if 'starts_at' in alert_dict and alert_dict['starts_at']:
                alert_dict['starts_at'] = alert_dict['starts_at'].isoformat()
            if 'ends_at' in alert_dict and alert_dict['ends_at']:
                alert_dict['ends_at'] = alert_dict['ends_at'].isoformat()
            
            payload = {
                'alert': alert_dict,
                'timestamp': datetime.now().isoformat(),
                'channel': channel.name
            }
            
            # 發送請求
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=timeout
            )
            
            response.raise_for_status()
            
            return True, f"Webhook發送成功: {response.status_code}"
            
        except Exception as e:
            return False, f"Webhook發送失敗: {e}"
    
    async def _send_slack_notification(self, alert: Alert, channel: NotificationChannel) -> tuple[bool, str]:
        """發送Slack通知"""
        try:
            config = channel.config
            webhook_url = config.get('webhook_url')
            
            # 準備Slack消息
            color = {
                'critical': 'danger',
                'warning': 'warning',
                'info': 'good'
            }.get(alert.severity, 'warning')
            
            payload = {
                'attachments': [{
                    'color': color,
                    'title': f"{alert.severity.upper()}: {alert.name}",
                    'text': alert.summary,
                    'fields': [
                        {'title': '描述', 'value': alert.description, 'short': False},
                        {'title': '狀態', 'value': alert.status, 'short': True},
                        {'title': '開始時間', 'value': str(alert.starts_at), 'short': True}
                    ],
                    'footer': 'Red Team Automation',
                    'ts': int(alert.starts_at.timestamp())
                }]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=30)
            response.raise_for_status()
            
            return True, "Slack通知發送成功"
            
        except Exception as e:
            return False, f"Slack通知發送失敗: {e}"
    
    async def _send_teams_notification(self, alert: Alert, channel: NotificationChannel) -> tuple[bool, str]:
        """發送Microsoft Teams通知"""
        try:
            config = channel.config
            webhook_url = config.get('webhook_url')
            
            # 準備Teams消息
            color = {
                'critical': 'FF0000',
                'warning': 'FFA500',
                'info': '00FF00'
            }.get(alert.severity, 'FFA500')
            
            payload = {
                '@type': 'MessageCard',
                '@context': 'http://schema.org/extensions',
                'themeColor': color,
                'summary': f"{alert.severity.upper()}: {alert.name}",
                'sections': [{
                    'activityTitle': f"告警: {alert.name}",
                    'activitySubtitle': alert.summary,
                    'facts': [
                        {'name': '嚴重程度', 'value': alert.severity},
                        {'name': '狀態', 'value': alert.status},
                        {'name': '開始時間', 'value': str(alert.starts_at)},
                        {'name': '描述', 'value': alert.description}
                    ]
                }]
            }
            
            response = requests.post(webhook_url, json=payload, timeout=30)
            response.raise_for_status()
            
            return True, "Teams通知發送成功"
            
        except Exception as e:
            return False, f"Teams通知發送失敗: {e}"
    
    async def _send_console_notification(self, alert: Alert, channel: NotificationChannel) -> tuple[bool, str]:
        """發送控制台通知"""
        try:
            # 格式化輸出
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            severity_color = {
                'critical': '\033[91m',  # 紅色
                'warning': '\033[93m',   # 黃色
                'info': '\033[92m'       # 綠色
            }.get(alert.severity, '\033[0m')
            
            reset_color = '\033[0m'
            
            message = f"""
{severity_color}[{timestamp}] {alert.severity.upper()} ALERT{reset_color}
告警名稱: {alert.name}
摘要: {alert.summary}
描述: {alert.description}
狀態: {alert.status}
開始時間: {alert.starts_at}
{'=' * 50}
"""
            
            print(message)
            logger.info(f"控制台告警: {alert.name} ({alert.severity})")
            
            return True, "控制台通知發送成功"
            
        except Exception as e:
            return False, f"控制台通知發送失敗: {e}"
    
    def get_notification_statistics(self) -> Dict[str, Any]:
        """獲取通知統計信息"""
        total_notifications = len(self.notification_history)
        successful_notifications = sum(1 for n in self.notification_history if n.success)
        
        # 按管道統計
        channel_stats = {}
        for result in self.notification_history:
            channel = result.channel_name
            if channel not in channel_stats:
                channel_stats[channel] = {'total': 0, 'success': 0, 'failure': 0}
            
            channel_stats[channel]['total'] += 1
            if result.success:
                channel_stats[channel]['success'] += 1
            else:
                channel_stats[channel]['failure'] += 1
        
        # 按嚴重程度統計
        severity_stats = {}
        for alert in self.alert_history:
            severity = alert.severity
            if severity not in severity_stats:
                severity_stats[severity] = 0
            severity_stats[severity] += 1
        
        return {
            'total_alerts': len(self.alert_history),
            'total_notifications': total_notifications,
            'successful_notifications': successful_notifications,
            'failure_rate': (total_notifications - successful_notifications) / max(total_notifications, 1),
            'channel_statistics': channel_stats,
            'severity_statistics': severity_stats,
            'active_channels': len([c for c in self.channels.values() if c.enabled])
        }

def main():
    """主函數 - 用於測試"""
    import argparse
    
    parser = argparse.ArgumentParser(description='告警通知系統測試')
    parser.add_argument('--config', help='配置檔案路徑')
    parser.add_argument('--test-alert', action='store_true', help='發送測試告警')
    
    args = parser.parse_args()
    
    # 設定日誌
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # 創建通知系統
    notification_system = AlertNotificationSystem(args.config)
    
    if args.test_alert:
        # 發送測試告警
        test_alert_data = {
            'labels': {
                'alertname': 'TestAlert',
                'severity': 'warning',
                'service': 'test-service'
            },
            'annotations': {
                'summary': '這是一個測試告警',
                'description': '用於測試告警通知系統的功能'
            },
            'status': 'firing',
            'startsAt': datetime.now().isoformat()
        }
        
        async def send_test():
            results = await notification_system.process_alert(test_alert_data)
            print(f"測試告警發送完成，結果: {len(results)} 個通知")
            for result in results:
                status = "成功" if result.success else "失敗"
                print(f"  {result.channel_name}: {status} - {result.message}")
        
        asyncio.run(send_test())
    
    # 顯示統計信息
    stats = notification_system.get_notification_statistics()
    print(f"通知統計: {json.dumps(stats, indent=2, ensure_ascii=False)}")

if __name__ == '__main__':
    main()