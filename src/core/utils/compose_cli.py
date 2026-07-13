#!/usr/bin/env python3
"""
Docker Compose 管理 CLI
Docker Compose management CLI for Red Team Automation
"""
import asyncio
import argparse
import sys
import logging
from pathlib import Path

# 添加項目根目錄到 Python 路徑
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.utils.compose_optimizer import ComposeOptimizer
    from src.core.utils.docker_compose_integration import SmartDockerComposeManager
except ImportError:
    # 如果從項目根目錄運行，嘗試相對導入
    from compose_optimizer import ComposeOptimizer
    from docker_compose_integration import SmartDockerComposeManager


async def cmd_analyze(args):
    """分析 Docker Compose 配置"""
    optimizer = ComposeOptimizer()
    
    print(f"🔍 Analyzing Docker Compose configuration: {args.config}")
    print("=" * 60)
    
    result = await optimizer.analyze_current_config(args.config)
    
    if result.get("error"):
        print(f"❌ Error: {result['error']}")
        return 1
    
    validation = result["validation"]
    print(f"📊 Configuration Status:")
    print(f"   Valid: {'✅' if validation['valid'] else '❌'} {validation['valid']}")
    print(f"   Services: {len(validation['services'])}")
    print(f"   Service Names: {', '.join(validation['services'])}")
    
    if validation["errors"]:
        print(f"\n❌ Validation Errors ({len(validation['errors'])}):")
        for i, error in enumerate(validation["errors"], 1):
            print(f"   {i}. {error}")
    
    if validation["warnings"]:
        print(f"\n⚠️  Warnings ({len(validation['warnings'])}):")
        for i, warning in enumerate(validation["warnings"], 1):
            print(f"   {i}. {warning}")
    
    if result["recommendations"]:
        print(f"\n💡 Recommendations:")
        for rec in result["recommendations"]:
            print(f"   [{rec['type'].upper()}] {rec['message']}")
            if rec.get("details"):
                for detail in rec["details"][:3]:  # 只顯示前3個詳情
                    print(f"      - {detail}")
                if len(rec["details"]) > 3:
                    print(f"      ... and {len(rec['details']) - 3} more")
    
    return 0


async def cmd_test(args):
    """測試 Docker Compose 配置啟動流程"""
    optimizer = ComposeOptimizer()
    
    print(f"🧪 Testing Docker Compose startup flow: {args.config}")
    print("=" * 60)
    
    if args.services:
        print(f"📋 Testing specific services: {', '.join(args.services)}")
    else:
        print("📋 Testing all services")
    
    result = await optimizer.test_configuration(args.config, args.services)
    
    print(f"\n📊 Test Results:")
    print(f"   Success: {'✅' if result['success'] else '❌'} {result['success']}")
    print(f"   Total Time: {result['startup_time']:.1f}s")
    
    if result.get("error"):
        print(f"   Error: {result['error']}")
        return 1
    
    if result["service_results"]:
        print(f"\n🔧 Service Results:")
        for service, service_result in result["service_results"].items():
            status = service_result["status"]
            duration = service_result["duration"]
            retries = service_result["retry_count"]
            
            status_icon = "✅" if status == "healthy" else "❌"
            print(f"   {status_icon} {service}: {status} ({duration:.1f}s, {retries} retries)")
            
            if service_result["error"]:
                print(f"      Error: {service_result['error']}")
    
    if result.get("errors"):
        print(f"\n❌ Errors:")
        for error in result["errors"]:
            print(f"   - {error}")
    
    return 0 if result["success"] else 1


async def cmd_optimize(args):
    """優化 Docker Compose 配置"""
    optimizer = ComposeOptimizer()
    
    target = args.output or args.config.replace('.yml', '.optimized.yml')
    
    print(f"⚡ Optimizing Docker Compose configuration")
    print(f"   Source: {args.config}")
    print(f"   Target: {target}")
    print("=" * 60)
    
    result = await optimizer.optimize_configuration(args.config, target)
    
    if result["success"]:
        print(f"✅ Optimization completed successfully!")
        print(f"📊 Applied {len(result['optimizations_applied'])} optimizations")
        
        if result["optimizations_applied"]:
            print(f"\n🔧 Applied Optimizations:")
            for opt in result["optimizations_applied"]:
                print(f"   - {opt}")
    else:
        print(f"❌ Optimization failed: {result['error']}")
        return 1
    
    return 0


async def cmd_generate_script(args):
    """生成啟動腳本"""
    optimizer = ComposeOptimizer()
    
    print(f"📝 Generating startup script")
    print(f"   Config: {args.config}")
    print(f"   Environment: {args.environment}")
    print("=" * 60)
    
    script = optimizer.generate_startup_script(args.config, args.environment)
    
    if args.output:
        with open(args.output, 'w') as f:
            f.write(script)
        
        # 設定執行權限 (Unix/Linux)
        try:
            import os
            os.chmod(args.output, 0o755)
        except:
            pass
        
        print(f"✅ Startup script saved to: {args.output}")
    else:
        print("📄 Generated startup script:")
        print("-" * 40)
        print(script)
    
    return 0


async def cmd_status(args):
    """顯示 Docker Compose 狀態"""
    print(f"📊 Docker Compose Status: {args.config}")
    print("=" * 60)
    
    try:
        manager = SmartDockerComposeManager(args.config)
        status = manager.get_compose_status()
        
        print(f"📁 Configuration File: {status['compose_file']}")
        print(f"🏷️  Project Name: {status['project_name']}")
        print(f"🔧 Services Count: {status['services_count']}")
        
        dependency_info = status.get("dependency_manager", {})
        if dependency_info:
            print(f"\n🔗 Dependency Manager:")
            manager_config = dependency_info.get("manager_config", {})
            print(f"   Max Parallel Starts: {manager_config.get('max_parallel_starts', 'N/A')}")
            print(f"   Failure Strategy: {manager_config.get('failure_strategy', 'N/A')}")
            print(f"   Health Monitoring: {manager_config.get('health_monitoring', 'N/A')}")
            
            graph_info = dependency_info.get("dependency_graph", {})
            if graph_info:
                print(f"   Services in Graph: {graph_info.get('total_services', 'N/A')}")
                print(f"   Required Services: {graph_info.get('required_services', 'N/A')}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error getting status: {e}")
        return 1


async def cmd_validate(args):
    """驗證 Docker Compose 配置"""
    print(f"✅ Validating Docker Compose configuration: {args.config}")
    print("=" * 60)
    
    try:
        manager = SmartDockerComposeManager(args.config)
        validation = await manager.validate_compose_configuration()
        
        if validation["valid"]:
            print("✅ Configuration is valid!")
            print(f"📊 Found {len(validation['services'])} services: {', '.join(validation['services'])}")
        else:
            print("❌ Configuration is invalid!")
            
        if validation["errors"]:
            print(f"\n❌ Errors ({len(validation['errors'])}):")
            for error in validation["errors"]:
                print(f"   - {error}")
        
        if validation["warnings"]:
            print(f"\n⚠️  Warnings ({len(validation['warnings'])}):")
            for warning in validation["warnings"]:
                print(f"   - {warning}")
        
        return 0 if validation["valid"] else 1
        
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        return 1


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description="Docker Compose Management CLI for Red Team Automation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s analyze docker-compose.yml
  %(prog)s test docker-compose.optimized.yml --services mongodb redis
  %(prog)s optimize docker-compose.yml --output docker-compose.optimized.yml
  %(prog)s generate-script docker-compose.yml --environment production --output start.sh
  %(prog)s status docker-compose.yml
  %(prog)s validate docker-compose.yml
        """
    )
    
    parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Analyze Docker Compose configuration")
    analyze_parser.add_argument("config", help="Docker Compose configuration file")
    
    # Test command
    test_parser = subparsers.add_parser("test", help="Test Docker Compose startup flow")
    test_parser.add_argument("config", help="Docker Compose configuration file")
    test_parser.add_argument("--services", "-s", nargs="*", help="Specific services to test")
    
    # Optimize command
    optimize_parser = subparsers.add_parser("optimize", help="Optimize Docker Compose configuration")
    optimize_parser.add_argument("config", help="Source Docker Compose configuration file")
    optimize_parser.add_argument("--output", "-o", help="Output file for optimized configuration")
    
    # Generate script command
    script_parser = subparsers.add_parser("generate-script", help="Generate startup script")
    script_parser.add_argument("config", help="Docker Compose configuration file")
    script_parser.add_argument("--environment", "-e", default="production",
                              choices=["development", "testing", "staging", "production"],
                              help="Target environment")
    script_parser.add_argument("--output", "-o", help="Output file for startup script")
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Show Docker Compose status")
    status_parser.add_argument("config", help="Docker Compose configuration file")
    
    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate Docker Compose configuration")
    validate_parser.add_argument("config", help="Docker Compose configuration file")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    # 設定日誌
    log_level = logging.DEBUG if args.verbose else logging.WARNING
    logging.basicConfig(level=log_level, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # 檢查配置文件是否存在
    if hasattr(args, 'config') and not Path(args.config).exists():
        print(f"❌ Error: Configuration file not found: {args.config}")
        return 1
    
    # 執行命令
    commands = {
        "analyze": cmd_analyze,
        "test": cmd_test,
        "optimize": cmd_optimize,
        "generate-script": cmd_generate_script,
        "status": cmd_status,
        "validate": cmd_validate
    }
    
    try:
        return asyncio.run(commands[args.command](args))
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user")
        return 1
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())