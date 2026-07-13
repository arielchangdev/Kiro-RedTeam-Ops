"""
依賴管理命令行介面
Dependency management command line interface
"""
import asyncio
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import List, Optional

from .smart_dependency_manager import (
    SmartDependencyManager, 
    ManagerConfig, 
    DependencyTimeout, 
    FailureStrategy
)
from .dependency_graph import create_redteam_dependency_graph, ServiceStatus


def setup_logging(level: str = "INFO"):
    """設置日誌"""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('dependency_manager.log')
        ]
    )


async def start_services_command(args):
    """啟動服務命令"""
    print("🚀 Starting Red Team Automation services...")
    
    # 創建配置
    timeout_config = DependencyTimeout(
        service_startup=args.startup_timeout,
        health_check=args.health_timeout,
        dependency_wait=args.dependency_timeout,
        retry_interval=args.retry_interval
    )
    
    config = ManagerConfig(
        max_parallel_starts=args.parallel,
        failure_strategy=FailureStrategy(args.failure_strategy),
        timeout_config=timeout_config,
        enable_health_monitoring=args.enable_monitoring,
        health_check_interval=args.monitoring_interval
    )
    
    # 創建管理器
    manager = SmartDependencyManager(config)
    
    # 使用預定義的依賴圖或從文件加載
    if args.config_file and Path(args.config_file).exists():
        print(f"📄 Loading configuration from {args.config_file}")
        manager = load_configuration(args.config_file)
    else:
        print("📊 Using default Red Team dependency graph")
        manager.dependency_graph = create_redteam_dependency_graph()
    
    try:
        # 確定要啟動的服務
        services_to_start = args.services if args.services else None
        
        if services_to_start:
            print(f"🎯 Starting specific services: {', '.join(services_to_start)}")
        else:
            print("🌐 Starting all services")
        
        # 顯示啟動計劃
        startup_order = manager.dependency_graph.get_startup_order()
        print("\n📋 Startup plan:")
        for i, level in enumerate(startup_order, 1):
            services_in_level = [s for s in level if not services_to_start or s in services_to_start]
            if services_in_level:
                print(f"  Level {i}: {', '.join(services_in_level)}")
        
        # 啟動服務
        print("\n⏳ Starting services...")
        results = await manager.start_services(services_to_start)
        
        # 顯示結果
        print("\n📊 Startup Results:")
        print("-" * 60)
        
        successful = []
        failed = []
        
        for service_name, result in results.items():
            status_emoji = {
                ServiceStatus.HEALTHY: "✅",
                ServiceStatus.FAILED: "❌",
                ServiceStatus.TIMEOUT: "⏰",
                ServiceStatus.UNHEALTHY: "⚠️"
            }.get(result.status, "❓")
            
            duration = f"{result.duration:.1f}s" if result.duration else "N/A"
            retry_info = f" (retries: {result.retry_count})" if result.retry_count > 0 else ""
            
            print(f"{status_emoji} {service_name:<20} {result.status.value:<10} {duration:<8} {retry_info}")
            
            if result.status == ServiceStatus.HEALTHY:
                successful.append(service_name)
            else:
                failed.append(service_name)
                if result.error_message:
                    print(f"   Error: {result.error_message}")
        
        print("-" * 60)
        print(f"✅ Successful: {len(successful)}")
        print(f"❌ Failed: {len(failed)}")
        
        if failed:
            print(f"\n⚠️  Failed services: {', '.join(failed)}")
            return 1
        else:
            print("\n🎉 All services started successfully!")
            
            # 保存狀態
            if args.save_state:
                save_state(manager, args.save_state)
            
            return 0
            
    except Exception as e:
        print(f"\n💥 Error during startup: {e}")
        logging.exception("Startup failed")
        return 1


async def stop_services_command(args):
    """停止服務命令"""
    print("🛑 Stopping services...")
    
    # 這裡需要從狀態文件或其他方式獲取管理器實例
    # 簡化實現，直接創建新的管理器
    manager = SmartDependencyManager()
    manager.dependency_graph = create_redteam_dependency_graph()
    
    try:
        services_to_stop = args.services if args.services else None
        
        if services_to_stop:
            print(f"🎯 Stopping specific services: {', '.join(services_to_stop)}")
        else:
            print("🌐 Stopping all services")
        
        results = await manager.stop_services(services_to_stop)
        
        print("\n📊 Stop Results:")
        print("-" * 40)
        
        for service_name, success in results.items():
            status_emoji = "✅" if success else "❌"
            print(f"{status_emoji} {service_name}")
        
        successful = sum(1 for success in results.values() if success)
        print(f"\n✅ Successfully stopped: {successful}/{len(results)}")
        
        return 0
        
    except Exception as e:
        print(f"\n💥 Error during shutdown: {e}")
        logging.exception("Shutdown failed")
        return 1


async def status_command(args):
    """狀態查詢命令"""
    print("📊 Checking service status...")
    
    # 創建管理器並檢查狀態
    manager = SmartDependencyManager()
    
    if args.config_file and Path(args.config_file).exists():
        manager = load_configuration(args.config_file)
    else:
        manager.dependency_graph = create_redteam_dependency_graph()
    
    # 獲取狀態摘要
    summary = manager.get_status_summary()
    
    print("\n🔧 Manager Configuration:")
    config = summary["manager_config"]
    print(f"  Max parallel starts: {config['max_parallel_starts']}")
    print(f"  Failure strategy: {config['failure_strategy']}")
    print(f"  Health monitoring: {config['health_monitoring']}")
    
    print("\n📈 Dependency Graph:")
    graph = summary["dependency_graph"]
    print(f"  Total services: {graph['total_services']}")
    print(f"  Required services: {graph['required_services']}")
    print(f"  Optional services: {graph['optional_services']}")
    print(f"  Startup levels: {graph['startup_levels']}")
    print(f"  Graph valid: {graph['is_valid']}")
    
    if graph['validation_errors']:
        print(f"  ⚠️  Validation errors: {', '.join(graph['validation_errors'])}")
    
    print("\n🏥 Service Status:")
    print("-" * 40)
    
    for service_name, status in graph["service_status"].items():
        status_emoji = {
            "healthy": "✅",
            "failed": "❌",
            "timeout": "⏰",
            "unhealthy": "⚠️",
            "starting": "🔄",
            "pending": "⏸️"
        }.get(status, "❓")
        
        print(f"{status_emoji} {service_name:<20} {status}")
    
    if graph['critical_path']:
        print(f"\n🎯 Critical path: {' → '.join(graph['critical_path'])}")
    
    return 0


def validate_command(args):
    """驗證配置命令"""
    print("🔍 Validating dependency configuration...")
    
    try:
        if args.config_file and Path(args.config_file).exists():
            manager = load_configuration(args.config_file)
        else:
            manager = SmartDependencyManager()
            manager.dependency_graph = create_redteam_dependency_graph()
        
        is_valid, errors = manager.dependency_graph.validate_graph()
        
        if is_valid:
            print("✅ Configuration is valid!")
            
            # 顯示啟動順序
            startup_order = manager.dependency_graph.get_startup_order()
            print("\n📋 Startup order:")
            for i, level in enumerate(startup_order, 1):
                print(f"  Level {i}: {', '.join(level)}")
            
            # 顯示關鍵路徑
            critical_path = manager.dependency_graph.get_critical_path()
            if critical_path:
                print(f"\n🎯 Critical path: {' → '.join(critical_path)}")
            
            return 0
        else:
            print("❌ Configuration validation failed!")
            for error in errors:
                print(f"  • {error}")
            return 1
            
    except Exception as e:
        print(f"💥 Error during validation: {e}")
        logging.exception("Validation failed")
        return 1


def load_configuration(config_file: str) -> SmartDependencyManager:
    """從文件加載配置"""
    with open(config_file, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
    
    # 重建管理器配置
    timeout_config = DependencyTimeout(**config_data["manager_config"]["timeout_config"])
    
    manager_config = ManagerConfig(
        max_parallel_starts=config_data["manager_config"]["max_parallel_starts"],
        failure_strategy=FailureStrategy(config_data["manager_config"]["failure_strategy"]),
        timeout_config=timeout_config
    )
    
    manager = SmartDependencyManager(manager_config)
    
    # 重建服務節點
    from .dependency_graph import ServiceNode
    
    for service_name, service_data in config_data["services"].items():
        service = ServiceNode(
            name=service_name,
            dependencies=set(service_data["dependencies"]),
            required=service_data["required"],
            startup_timeout=service_data["startup_timeout"],
            health_check_timeout=service_data["health_check_timeout"],
            max_retries=service_data["max_retries"],
            priority=service_data["priority"]
        )
        manager.register_service(service)
    
    return manager


def save_state(manager: SmartDependencyManager, state_file: str):
    """保存管理器狀態"""
    state_data = {
        "timestamp": time.time(),
        "status_summary": manager.get_status_summary()
    }
    
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state_data, f, indent=2, ensure_ascii=False)
    
    print(f"💾 State saved to {state_file}")


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Red Team Automation Dependency Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start all services
  python -m src.core.utils.dependency_cli start
  
  # Start specific services
  python -m src.core.utils.dependency_cli start --services mongodb redis redteam-api
  
  # Start with custom configuration
  python -m src.core.utils.dependency_cli start --config config.json --parallel 5
  
  # Check status
  python -m src.core.utils.dependency_cli status
  
  # Validate configuration
  python -m src.core.utils.dependency_cli validate
  
  # Stop services
  python -m src.core.utils.dependency_cli stop
        """
    )
    
    parser.add_argument(
        "--log-level", 
        choices=["DEBUG", "INFO", "WARNING", "ERROR"], 
        default="INFO",
        help="Log level"
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Start command
    start_parser = subparsers.add_parser("start", help="Start services")
    start_parser.add_argument("--services", nargs="+", help="Specific services to start")
    start_parser.add_argument("--config-file", help="Configuration file path")
    start_parser.add_argument("--parallel", type=int, default=3, help="Max parallel starts")
    start_parser.add_argument("--failure-strategy", choices=["abort", "continue", "retry", "skip_optional"], 
                             default="skip_optional", help="Failure handling strategy")
    start_parser.add_argument("--startup-timeout", type=int, default=120, help="Service startup timeout")
    start_parser.add_argument("--health-timeout", type=int, default=30, help="Health check timeout")
    start_parser.add_argument("--dependency-timeout", type=int, default=300, help="Dependency wait timeout")
    start_parser.add_argument("--retry-interval", type=int, default=5, help="Retry interval")
    start_parser.add_argument("--enable-monitoring", action="store_true", help="Enable health monitoring")
    start_parser.add_argument("--monitoring-interval", type=int, default=30, help="Health monitoring interval")
    start_parser.add_argument("--save-state", help="Save state to file")
    
    # Stop command
    stop_parser = subparsers.add_parser("stop", help="Stop services")
    stop_parser.add_argument("--services", nargs="+", help="Specific services to stop")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Check service status")
    status_parser.add_argument("--config-file", help="Configuration file path")
    
    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate configuration")
    validate_parser.add_argument("--config-file", help="Configuration file path")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    setup_logging(args.log_level)
    
    try:
        if args.command == "start":
            return asyncio.run(start_services_command(args))
        elif args.command == "stop":
            return asyncio.run(stop_services_command(args))
        elif args.command == "status":
            return asyncio.run(status_command(args))
        elif args.command == "validate":
            return validate_command(args)
        else:
            print(f"Unknown command: {args.command}")
            return 1
            
    except KeyboardInterrupt:
        print("\n🛑 Operation cancelled by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        logging.exception("Unexpected error")
        return 1


if __name__ == "__main__":
    import time
    sys.exit(main())