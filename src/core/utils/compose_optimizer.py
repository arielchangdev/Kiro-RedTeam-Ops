"""
Docker Compose 優化器
Docker Compose optimizer for Red Team Automation system
"""
import asyncio
import logging
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any

from .docker_compose_integration import SmartDockerComposeManager
from .smart_dependency_manager import ManagerConfig, FailureStrategy, DependencyTimeout


logger = logging.getLogger(__name__)


class ComposeOptimizer:
    """Docker Compose 配置優化器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.available_configs = {
            "optimized": "docker-compose.optimized.yml",
            "minimal": "docker-compose.minimal.yml", 
            "production": "docker-compose.prod.yml",
            "development": "docker-compose.dev.yml",
            "default": "docker-compose.yml"
        }
    
    def get_recommended_config(self, environment: str = "production") -> str:
        """根據環境獲取推薦配置"""
        recommendations = {
            "development": "development",
            "testing": "minimal", 
            "staging": "optimized",
            "production": "optimized"
        }
        
        config_type = recommendations.get(environment.lower(), "optimized")
        return self.available_configs[config_type]
    
    async def analyze_current_config(self, compose_file: str) -> Dict[str, Any]:
        """分析當前配置"""
        try:
            manager = SmartDockerComposeManager(compose_file)
            
            # 驗證配置
            validation = await manager.validate_compose_configuration()
            
            # 分析健康檢查
            health_analysis = await manager.optimize_health_checks()
            
            # 獲取狀態摘要
            status = manager.get_compose_status()
            
            analysis = {
                "config_file": compose_file,
                "validation": validation,
                "health_checks": health_analysis,
                "status": status,
                "recommendations": []
            }
            
            # 生成建議
            if not validation["valid"]:
                analysis["recommendations"].append({
                    "type": "error",
                    "message": "Configuration has validation errors that must be fixed",
                    "details": validation["errors"]
                })
            
            if validation["warnings"]:
                analysis["recommendations"].append({
                    "type": "warning", 
                    "message": "Configuration has warnings that should be addressed",
                    "details": validation["warnings"]
                })
            
            if health_analysis["recommendations"]:
                analysis["recommendations"].append({
                    "type": "optimization",
                    "message": "Health check optimizations available",
                    "details": health_analysis["recommendations"]
                })
            
            return analysis
            
        except Exception as e:
            return {
                "config_file": compose_file,
                "error": str(e),
                "recommendations": [{
                    "type": "error",
                    "message": f"Failed to analyze configuration: {str(e)}"
                }]
            }
    
    async def test_configuration(self, compose_file: str, services: List[str] = None) -> Dict[str, Any]:
        """測試配置"""
        try:
            manager = SmartDockerComposeManager(compose_file)
            
            # 設定適當的 profiles
            if "optimized" in compose_file:
                manager.set_startup_profiles(["management"])
            elif "minimal" in compose_file:
                manager.set_startup_profiles([])
            
            # 執行啟動流程測試
            test_result = await manager.test_startup_flow(services)
            
            return test_result
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "startup_time": 0,
                "service_results": {}
            }
    
    async def optimize_configuration(self, source_config: str, target_config: str = None) -> Dict[str, Any]:
        """優化配置"""
        if target_config is None:
            target_config = source_config.replace('.yml', '.optimized.yml')
        
        try:
            # 分析源配置
            analysis = await self.analyze_current_config(source_config)
            
            if analysis.get("error"):
                return {
                    "success": False,
                    "error": analysis["error"]
                }
            
            # 應用優化建議
            optimizations_applied = []
            
            # 這裡可以實現自動優化邏輯
            # 例如調整健康檢查參數、移除不必要的服務等
            
            return {
                "success": True,
                "source_config": source_config,
                "target_config": target_config,
                "optimizations_applied": optimizations_applied,
                "analysis": analysis
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    async def optimize_health_checks(self, compose_file: str = None) -> Dict[str, Any]:
        """優化健康檢查配置 - 代理到 SmartDockerComposeManager"""
        try:
            if compose_file is None:
                return {
                    "recommendations": [],
                    "errors": ["No compose file specified"],
                    "applied": []
                }
            
            manager = SmartDockerComposeManager(compose_file)
            return await manager.optimize_health_checks()
            
        except Exception as e:
            return {
                "recommendations": [],
                "errors": [f"Health check optimization failed: {str(e)}"],
                "applied": []
            }
    
    def generate_startup_script(self, compose_file: str, environment: str = "production") -> str:
        """生成啟動腳本"""
        script_lines = [
            "#!/bin/bash",
            "# Red Team Automation Startup Script",
            f"# Generated for {environment} environment",
            "",
            "set -e",
            "",
            "COMPOSE_FILE=\"{compose_file}\"",
            "PROJECT_NAME=\"redteam-automation\"",
            "",
            "echo \"Starting Red Team Automation system...\"",
            "",
            "# Check if Docker and Docker Compose are available",
            "if ! command -v docker &> /dev/null; then",
            "    echo \"Error: Docker is not installed or not in PATH\"",
            "    exit 1",
            "fi",
            "",
            "if ! command -v docker-compose &> /dev/null; then",
            "    echo \"Error: Docker Compose is not installed or not in PATH\"", 
            "    exit 1",
            "fi",
            "",
            "# Validate configuration",
            "echo \"Validating Docker Compose configuration...\"",
            "docker-compose -f \"$COMPOSE_FILE\" config > /dev/null",
            "",
            "# Start core services first",
            "echo \"Starting core services...\"",
            "docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" up -d mongodb redis",
            "",
            "# Wait for core services to be healthy",
            "echo \"Waiting for core services to be ready...\"",
            "timeout=60",
            "while [ $timeout -gt 0 ]; do",
            "    if docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" ps | grep -q \"healthy\"; then",
            "        break",
            "    fi",
            "    sleep 2",
            "    timeout=$((timeout-2))",
            "done",
            "",
            "# Start application services",
            "echo \"Starting application services...\"",
            "docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" up -d redteam-api",
            "",
        ]
        
        if environment in ["development", "staging"]:
            script_lines.extend([
                "# Start management services",
                "echo \"Starting management services...\"",
                "docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" --profile management up -d",
                ""
            ])
        
        if environment in ["production", "staging"]:
            script_lines.extend([
                "# Start monitoring services (optional)",
                "echo \"Starting monitoring services...\"",
                "docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" --profile monitoring up -d",
                ""
            ])
        
        script_lines.extend([
            "echo \"System startup completed!\"",
            "echo \"\"",
            "echo \"Services status:\"",
            "docker-compose -f \"$COMPOSE_FILE\" -p \"$PROJECT_NAME\" ps",
            "",
            "echo \"\"",
            "echo \"Access points:\"",
            "echo \"  - API: http://localhost:8000\"",
            "echo \"  - Health Check: http://localhost:8000/health\"",
        ])
        
        if environment in ["development", "staging"]:
            script_lines.extend([
                "echo \"  - MongoDB Express: http://localhost:8081\"",
            ])
        
        if environment in ["production", "staging"]:
            script_lines.extend([
                "echo \"  - Prometheus: http://localhost:9090\"",
                "echo \"  - Grafana: http://localhost:3000\"",
            ])
        
        return "\n".join(script_lines).format(compose_file=compose_file)


async def main():
    """主函數"""
    parser = argparse.ArgumentParser(description="Docker Compose Optimizer for Red Team Automation")
    parser.add_argument("action", choices=["analyze", "test", "optimize", "generate-script"], 
                       help="Action to perform")
    parser.add_argument("--config", "-c", default="docker-compose.yml", 
                       help="Docker Compose configuration file")
    parser.add_argument("--environment", "-e", default="production",
                       choices=["development", "testing", "staging", "production"],
                       help="Target environment")
    parser.add_argument("--services", "-s", nargs="*", 
                       help="Specific services to work with")
    parser.add_argument("--output", "-o", 
                       help="Output file for generated content")
    parser.add_argument("--verbose", "-v", action="store_true",
                       help="Enable verbose logging")
    
    args = parser.parse_args()
    
    # 設定日誌
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(level=log_level, format='%(asctime)s - %(levelname)s - %(message)s')
    
    optimizer = ComposeOptimizer()
    
    try:
        if args.action == "analyze":
            print(f"Analyzing configuration: {args.config}")
            result = await optimizer.analyze_current_config(args.config)
            
            print(f"\nConfiguration Analysis for {result['config_file']}:")
            print("=" * 50)
            
            if result.get("error"):
                print(f"Error: {result['error']}")
                return 1
            
            validation = result["validation"]
            print(f"Valid: {validation['valid']}")
            print(f"Services: {', '.join(validation['services'])}")
            
            if validation["errors"]:
                print(f"\nErrors ({len(validation['errors'])}):")
                for error in validation["errors"]:
                    print(f"  - {error}")
            
            if validation["warnings"]:
                print(f"\nWarnings ({len(validation['warnings'])}):")
                for warning in validation["warnings"]:
                    print(f"  - {warning}")
            
            if result["recommendations"]:
                print(f"\nRecommendations:")
                for rec in result["recommendations"]:
                    print(f"  [{rec['type'].upper()}] {rec['message']}")
                    if rec.get("details"):
                        for detail in rec["details"]:
                            print(f"    - {detail}")
        
        elif args.action == "test":
            print(f"Testing configuration: {args.config}")
            result = await optimizer.test_configuration(args.config, args.services)
            
            print(f"\nStartup Test Results:")
            print("=" * 30)
            print(f"Success: {result['success']}")
            print(f"Total Time: {result['startup_time']:.1f}s")
            
            if result.get("error"):
                print(f"Error: {result['error']}")
                return 1
            
            if result["service_results"]:
                print(f"\nService Results:")
                for service, service_result in result["service_results"].items():
                    status = service_result["status"]
                    duration = service_result["duration"]
                    retries = service_result["retry_count"]
                    print(f"  {service}: {status} ({duration:.1f}s, {retries} retries)")
                    if service_result["error"]:
                        print(f"    Error: {service_result['error']}")
            
            if result["errors"]:
                print(f"\nErrors:")
                for error in result["errors"]:
                    print(f"  - {error}")
        
        elif args.action == "optimize":
            target = args.output or args.config.replace('.yml', '.optimized.yml')
            print(f"Optimizing configuration: {args.config} -> {target}")
            result = await optimizer.optimize_configuration(args.config, target)
            
            if result["success"]:
                print(f"Optimization completed successfully!")
                print(f"Applied optimizations: {len(result['optimizations_applied'])}")
            else:
                print(f"Optimization failed: {result['error']}")
                return 1
        
        elif args.action == "generate-script":
            print(f"Generating startup script for {args.environment} environment")
            script = optimizer.generate_startup_script(args.config, args.environment)
            
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(script)
                print(f"Startup script saved to: {args.output}")
            else:
                print("\nGenerated startup script:")
                print("=" * 30)
                print(script)
        
        return 0
        
    except Exception as e:
        print(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))