#!/usr/bin/env python3
"""
Runtime monitoring CLI tool
運行時監控命令行工具
"""
import asyncio
import argparse
import json
import sys
from datetime import datetime
from typing import Optional

from .runtime_error_monitor import RuntimeErrorMonitor


async def start_monitoring(container_names: Optional[list] = None, duration: Optional[int] = None):
    """啟動運行時監控"""
    monitor = RuntimeErrorMonitor()
    
    print(f"Starting runtime monitoring at {datetime.now()}")
    if container_names:
        print(f"Monitoring containers: {', '.join(container_names)}")
    else:
        print("Monitoring all Red Team containers")
    
    # 添加告警回調
    async def alert_callback(anomaly, classification):
        print(f"\n🚨 ALERT: {anomaly.service_name}")
        print(f"   Type: {anomaly.anomaly_type}")
        print(f"   Severity: {anomaly.severity.value}")
        print(f"   Description: {anomaly.description}")
        print(f"   Classification: {classification.error_type}")
        print(f"   Time: {anomaly.detected_at}")
        
        if anomaly.recommendations:
            print("   Recommendations:")
            for rec in anomaly.recommendations:
                print(f"     - {rec}")
        print()
    
    monitor.add_alert_callback(alert_callback)
    
    try:
        await monitor.start_monitoring(container_names)
        
        if duration:
            print(f"Monitoring for {duration} seconds...")
            await asyncio.sleep(duration)
        else:
            print("Monitoring indefinitely. Press Ctrl+C to stop.")
            while True:
                await asyncio.sleep(60)
                # 每分鐘顯示狀態
                status = monitor.get_monitoring_status()
                print(f"Status: {status['monitored_containers']} containers, "
                      f"{status['unhealthy_containers']} unhealthy, "
                      f"{status['recent_anomalies']} recent anomalies")
    
    except KeyboardInterrupt:
        print("\nStopping monitoring...")
    finally:
        await monitor.stop_monitoring()
        print("Monitoring stopped.")


async def get_status():
    """獲取監控狀態"""
    monitor = RuntimeErrorMonitor()
    
    # 獲取系統健康摘要
    summary = monitor.get_system_health_summary()
    
    print("=== System Health Summary ===")
    print(f"Overall Status: {summary['overall_status'].upper()}")
    print(f"Timestamp: {summary['timestamp']}")
    
    print(f"\nContainers:")
    print(f"  Total: {summary['containers']['total']}")
    print(f"  Healthy: {summary['containers']['healthy']}")
    print(f"  Unhealthy: {summary['containers']['unhealthy']}")
    print(f"  Degraded: {summary['containers']['degraded']}")
    
    print(f"\nAnomalies (last hour):")
    print(f"  Total: {summary['anomalies']['last_hour']}")
    print(f"  Critical: {summary['anomalies']['critical']}")
    print(f"  High: {summary['anomalies']['high']}")
    
    if summary['unhealthy_containers']:
        print(f"\nUnhealthy Containers:")
        for container in summary['unhealthy_containers']:
            print(f"  - {container['name']}: {container['status']} "
                  f"(health: {container['health_status']}, "
                  f"restarts: {container['restart_count']})")
    
    # 獲取監控狀態
    status = monitor.get_monitoring_status()
    
    print(f"\nMonitoring Status:")
    print(f"  Active: {status['monitoring_active']}")
    print(f"  Container Monitoring: {status['container_monitoring']}")
    print(f"  Monitored Containers: {status['monitored_containers']}")
    
    # 獲取異常統計
    stats = status.get('anomaly_statistics', {})
    if stats.get('total_anomalies', 0) > 0:
        print(f"\nAnomaly Statistics:")
        print(f"  Total: {stats['total_anomalies']}")
        
        if stats.get('anomalies_by_severity'):
            print("  By Severity:")
            for severity, count in stats['anomalies_by_severity'].items():
                if count > 0:
                    print(f"    {severity}: {count}")
        
        if stats.get('most_common_anomalies'):
            print("  Most Common:")
            for anomaly_type, count in stats['most_common_anomalies'][:3]:
                print(f"    {anomaly_type}: {count}")


async def get_anomaly_history(hours: int = 24, format_json: bool = False):
    """獲取異常歷史"""
    monitor = RuntimeErrorMonitor()
    anomalies = monitor.anomaly_detector.get_anomaly_history(hours)
    
    if format_json:
        anomaly_data = []
        for anomaly in anomalies:
            anomaly_data.append({
                'service_name': anomaly.service_name,
                'anomaly_type': anomaly.anomaly_type,
                'severity': anomaly.severity.value,
                'description': anomaly.description,
                'detected_at': anomaly.detected_at.isoformat(),
                'metrics': anomaly.metrics,
                'recommendations': anomaly.recommendations
            })
        print(json.dumps(anomaly_data, indent=2))
    else:
        print(f"=== Anomaly History (last {hours} hours) ===")
        if not anomalies:
            print("No anomalies found.")
            return
        
        for anomaly in sorted(anomalies, key=lambda x: x.detected_at, reverse=True):
            print(f"\n[{anomaly.detected_at}] {anomaly.service_name}")
            print(f"  Type: {anomaly.anomaly_type}")
            print(f"  Severity: {anomaly.severity.value}")
            print(f"  Description: {anomaly.description}")
            
            if anomaly.metrics:
                print("  Metrics:")
                for key, value in anomaly.metrics.items():
                    print(f"    {key}: {value}")
            
            if anomaly.recommendations:
                print("  Recommendations:")
                for rec in anomaly.recommendations:
                    print(f"    - {rec}")


def main():
    """主函數"""
    parser = argparse.ArgumentParser(description="Runtime Monitoring CLI Tool")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # 啟動監控命令
    monitor_parser = subparsers.add_parser('monitor', help='Start runtime monitoring')
    monitor_parser.add_argument('--containers', nargs='+', help='Container names to monitor')
    monitor_parser.add_argument('--duration', type=int, help='Monitoring duration in seconds')
    
    # 狀態命令
    subparsers.add_parser('status', help='Get current system status')
    
    # 歷史命令
    history_parser = subparsers.add_parser('history', help='Get anomaly history')
    history_parser.add_argument('--hours', type=int, default=24, help='Hours to look back')
    history_parser.add_argument('--json', action='store_true', help='Output in JSON format')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'monitor':
            asyncio.run(start_monitoring(args.containers, args.duration))
        elif args.command == 'status':
            asyncio.run(get_status())
        elif args.command == 'history':
            asyncio.run(get_anomaly_history(args.hours, args.json))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()