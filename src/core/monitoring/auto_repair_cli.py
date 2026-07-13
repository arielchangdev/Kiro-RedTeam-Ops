#!/usr/bin/env python3
"""
Auto-repair system CLI tool
自動修復系統命令行工具
"""
import asyncio
import argparse
import json
import sys
from datetime import datetime
from typing import Optional

from .auto_repair_system import AutoRepairSystem
from .runtime_error_monitor import RuntimeErrorMonitor, ServiceAnomalyDetection, ErrorSeverityLevel


async def start_auto_repair(environment: str = "development", auto_approve: bool = False):
    """啟動自動修復系統"""
    print(f"Starting auto-repair system in {environment} environment")
    
    # 創建自動修復系統
    repair_system = AutoRepairSystem(environment=environment)
    repair_system.auto_approve_low_risk = auto_approve
    
    # 創建運行時監控
    monitor = RuntimeErrorMonitor()
    
    # 添加修復回調
    async def repair_callback(anomaly, classification):
        print(f"\n🔧 Auto-repair triggered for {anomaly.service_name}")
        print(f"   Issue: {anomaly.description}")
        print(f"   Severity: {anomaly.severity.value}")
        
        try:
            plan = await repair_system.handle_anomaly(anomaly, classification)
            if plan:
                print(f"   Repair plan created: {plan.plan_id}")
                print(f"   Actions: {len(plan.actions)}")
                
                if plan.plan_id in repair_system.pending_approvals:
                    print(f"   Status: Pending approval")
                elif plan.executed:
                    successful = len([r for r in plan.results if r.success])
                    total = len(plan.results)
                    print(f"   Status: Executed ({successful}/{total} successful)")
                else:
                    print(f"   Status: Approved, waiting for execution")
            else:
                print(f"   No repair strategy available")
        except Exception as e:
            print(f"   Error creating repair plan: {e}")
    
    # 添加審批回調
    async def approval_callback(plan):
        print(f"\n📋 Repair plan requires approval: {plan.plan_id}")
        print(f"   Service: {plan.anomaly.service_name}")
        print(f"   Issue: {plan.anomaly.description}")
        print(f"   Actions:")
        for action in plan.actions:
            approval_mark = " (requires approval)" if action.requires_approval else ""
            print(f"     - {action.description}{approval_mark}")
        print(f"   Use 'approve {plan.plan_id}' or 'reject {plan.plan_id}' to respond")
    
    # 添加完成回調
    async def completion_callback(plan):
        successful = len([r for r in plan.results if r.success])
        total = len(plan.results)
        print(f"\n✅ Repair plan completed: {plan.plan_id}")
        print(f"   Success rate: {successful}/{total}")
        
        if successful < total:
            failed_actions = [r for r in plan.results if not r.success]
            print(f"   Failed actions:")
            for result in failed_actions:
                print(f"     - {result.action_id}: {result.error_message}")
    
    repair_system.add_approval_callback(approval_callback)
    repair_system.add_completion_callback(completion_callback)
    monitor.add_alert_callback(repair_callback)
    
    print("Auto-repair system started. Monitoring for issues...")
    print("Commands: status, approvals, history, approve <plan_id>, reject <plan_id>, quit")
    
    try:
        # 啟動監控
        await monitor.start_monitoring()
        
        # 交互式命令循環
        while True:
            try:
                command = input("\n> ").strip().lower()
                
                if command == 'quit' or command == 'exit':
                    break
                elif command == 'status':
                    await show_repair_status(repair_system)
                elif command == 'approvals':
                    await show_pending_approvals(repair_system)
                elif command == 'history':
                    await show_repair_history(repair_system)
                elif command.startswith('approve '):
                    plan_id = command.split(' ', 1)[1]
                    await approve_plan(repair_system, plan_id, True)
                elif command.startswith('reject '):
                    plan_id = command.split(' ', 1)[1]
                    await approve_plan(repair_system, plan_id, False)
                elif command == 'help':
                    print("Available commands:")
                    print("  status    - Show repair system status")
                    print("  approvals - Show pending approvals")
                    print("  history   - Show repair history")
                    print("  approve <plan_id> - Approve a repair plan")
                    print("  reject <plan_id>  - Reject a repair plan")
                    print("  quit      - Exit the program")
                else:
                    print("Unknown command. Type 'help' for available commands.")
                    
            except EOFError:
                break
            except KeyboardInterrupt:
                break
    
    finally:
        print("\nStopping auto-repair system...")
        await monitor.stop_monitoring()
        print("Auto-repair system stopped.")


async def show_repair_status(repair_system: AutoRepairSystem):
    """顯示修復狀態"""
    status = repair_system.get_repair_status()
    
    print("=== Auto-Repair Status ===")
    print(f"Environment: {status['environment']}")
    print(f"Total Plans: {status['total_plans']}")
    print(f"Pending Approvals: {status['pending_approvals']}")
    print(f"Executed Plans: {status['executed_plans']}")
    print(f"Successful Repairs: {status['successful_repairs']}")
    print(f"Auto-approve Low Risk: {status['auto_approve_enabled']}")
    print(f"Auto-execute Approved: {status['auto_execute_enabled']}")


async def show_pending_approvals(repair_system: AutoRepairSystem):
    """顯示待審批計劃"""
    approvals = repair_system.get_pending_approvals()
    
    if not approvals:
        print("No pending approvals.")
        return
    
    print("=== Pending Approvals ===")
    for approval in approvals:
        print(f"\nPlan ID: {approval['plan_id']}")
        print(f"Service: {approval['service']}")
        print(f"Issue: {approval['anomaly_type']}")
        print(f"Severity: {approval['severity']}")
        print(f"Description: {approval['description']}")
        print(f"Created: {approval['created_at']}")
        print("Actions:")
        for action in approval['actions']:
            approval_mark = " (requires approval)" if action['requires_approval'] else ""
            print(f"  - {action['description']}{approval_mark}")


async def show_repair_history(repair_system: AutoRepairSystem, hours: int = 24):
    """顯示修復歷史"""
    history = repair_system.get_repair_history(hours)
    
    if not history:
        print(f"No repair history in the last {hours} hours.")
        return
    
    print(f"=== Repair History (last {hours} hours) ===")
    for item in history:
        status_icon = "✅" if item['successful_actions'] == item['actions'] else "⚠️" if item['successful_actions'] > 0 else "❌"
        print(f"\n{status_icon} {item['plan_id']}")
        print(f"   Service: {item['service']}")
        print(f"   Issue: {item['anomaly_type']}")
        print(f"   Severity: {item['severity']}")
        print(f"   Created: {item['created_at']}")
        print(f"   Actions: {item['successful_actions']}/{item['actions']} successful")
        print(f"   Status: {'Executed' if item['executed'] else 'Pending'}")


async def approve_plan(repair_system: AutoRepairSystem, plan_id: str, approved: bool):
    """審批修復計劃"""
    action = "approved" if approved else "rejected"
    
    success = await repair_system.approve_plan(plan_id, approved)
    if success:
        print(f"Plan {plan_id} has been {action}.")
    else:
        print(f"Plan {plan_id} not found or already processed.")


async def get_repair_status_json():
    """獲取修復狀態（JSON格式）"""
    repair_system = AutoRepairSystem()
    status = repair_system.get_repair_status()
    print(json.dumps(status, indent=2))


async def simulate_anomaly(service: str, anomaly_type: str, severity: str):
    """模擬異常（用於測試）"""
    print(f"Simulating {severity} {anomaly_type} anomaly for {service}")
    
    repair_system = AutoRepairSystem(environment="development")
    
    # 創建模擬異常
    severity_map = {
        'low': ErrorSeverityLevel.LOW,
        'medium': ErrorSeverityLevel.MEDIUM,
        'high': ErrorSeverityLevel.HIGH,
        'critical': ErrorSeverityLevel.CRITICAL
    }
    
    anomaly = ServiceAnomalyDetection(
        service_name=service,
        anomaly_type=anomaly_type,
        severity=severity_map.get(severity, ErrorSeverityLevel.MEDIUM),
        description=f"Simulated {anomaly_type} issue for testing",
        detected_at=datetime.now(),
        recommendations=["This is a simulated anomaly for testing purposes"]
    )
    
    # 創建分類
    from .runtime_error_monitor import ErrorClassifier
    classifier = ErrorClassifier()
    classification = classifier.classify_error(anomaly.description, {
        'service_name': service,
        'anomaly_type': anomaly_type
    })
    
    # 處理異常
    plan = await repair_system.handle_anomaly(anomaly, classification)
    
    if plan:
        print(f"Repair plan created: {plan.plan_id}")
        print(f"Actions: {len(plan.actions)}")
        for action in plan.actions:
            print(f"  - {action.description}")
        
        if plan.plan_id in repair_system.pending_approvals:
            print("Plan requires approval.")
        else:
            print("Plan was auto-approved and executed.")
    else:
        print("No repair strategy available for this anomaly.")


def main():
    """主函數"""
    parser = argparse.ArgumentParser(description="Auto-Repair System CLI Tool")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # 啟動自動修復命令
    start_parser = subparsers.add_parser('start', help='Start auto-repair system')
    start_parser.add_argument('--environment', choices=['development', 'production'], 
                             default='development', help='Environment mode')
    start_parser.add_argument('--auto-approve', action='store_true', 
                             help='Auto-approve low-risk repairs')
    
    # 狀態命令
    status_parser = subparsers.add_parser('status', help='Get repair system status')
    status_parser.add_argument('--json', action='store_true', help='Output in JSON format')
    
    # 模擬異常命令（用於測試）
    simulate_parser = subparsers.add_parser('simulate', help='Simulate an anomaly for testing')
    simulate_parser.add_argument('service', help='Service name')
    simulate_parser.add_argument('type', help='Anomaly type')
    simulate_parser.add_argument('severity', choices=['low', 'medium', 'high', 'critical'],
                                help='Severity level')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    try:
        if args.command == 'start':
            asyncio.run(start_auto_repair(args.environment, args.auto_approve))
        elif args.command == 'status':
            if args.json:
                asyncio.run(get_repair_status_json())
            else:
                repair_system = AutoRepairSystem()
                asyncio.run(show_repair_status(repair_system))
        elif args.command == 'simulate':
            asyncio.run(simulate_anomaly(args.service, args.type, args.severity))
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()