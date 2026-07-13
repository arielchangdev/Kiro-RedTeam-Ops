#!/usr/bin/env python3
"""
測試優化的 Docker Compose 配置
Test script for optimized Docker Compose configurations
"""
import asyncio
import logging
import sys
import os
from pathlib import Path

# 添加項目根目錄到 Python 路徑
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.utils.compose_optimizer import ComposeOptimizer
from src.core.utils.docker_compose_integration import SmartDockerComposeManager


async def test_configuration(config_file: str, test_name: str):
    """測試單個配置"""
    print(f"\n{'='*60}")
    print(f"Testing {test_name}: {config_file}")
    print(f"{'='*60}")
    
    if not Path(config_file).exists():
        print(f"❌ Configuration file not found: {config_file}")
        return False
    
    optimizer = ComposeOptimizer()
    
    try:
        # 1. 分析配置
        print("📋 Analyzing configuration...")
        analysis = await optimizer.analyze_current_config(config_file)
        
        if analysis.get("error"):
            print(f"❌ Analysis failed: {analysis['error']}")
            return False
        
        validation = analysis["validation"]
        print(f"✅ Configuration valid: {validation['valid']}")
        print(f"📊 Services found: {len(validation['services'])}")
        
        if validation["errors"]:
            print(f"❌ Validation errors ({len(validation['errors'])}):")
            for error in validation["errors"]:
                print(f"   - {error}")
            return False
        
        if validation["warnings"]:
            print(f"⚠️  Warnings ({len(validation['warnings'])}):")
            for warning in validation["warnings"]:
                print(f"   - {warning}")
        
        # 2. 測試啟動流程（僅驗證，不實際啟動）
        print("\n🧪 Testing startup flow (dry run)...")
        
        manager = SmartDockerComposeManager(config_file)
        
        # 設定適當的 profiles
        if "optimized" in config_file:
            manager.set_startup_profiles(["management"])
        elif "minimal" in config_file:
            manager.set_startup_profiles([])
        
        # 驗證依賴關係
        dependency_summary = manager.get_compose_status()
        print(f"✅ Dependency graph initialized with {dependency_summary['services_count']} services")
        
        # 3. 健康檢查分析
        print("\n🏥 Analyzing health checks...")
        health_analysis = await optimizer.optimize_health_checks(config_file)
        
        if health_analysis["errors"]:
            print(f"❌ Health check errors:")
            for error in health_analysis["errors"]:
                print(f"   - {error}")
        
        if health_analysis["recommendations"]:
            print(f"💡 Health check recommendations ({len(health_analysis['recommendations'])}):")
            for rec in health_analysis["recommendations"][:5]:  # 只顯示前5個
                print(f"   - {rec}")
            if len(health_analysis["recommendations"]) > 5:
                print(f"   ... and {len(health_analysis['recommendations']) - 5} more")
        else:
            print("✅ Health checks are optimally configured")
        
        print(f"\n✅ {test_name} configuration test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Test failed for {test_name}: {e}")
        import traceback
        traceback.print_exc()
        return False


async def compare_configurations():
    """比較不同配置的特性"""
    print(f"\n{'='*60}")
    print("Configuration Comparison")
    print(f"{'='*60}")
    
    configs = [
        ("docker-compose.yml", "Original"),
        ("docker-compose.optimized.yml", "Optimized"),
        ("docker-compose.minimal.yml", "Minimal"),
        ("docker-compose.prod.yml", "Production"),
        ("docker-compose.dev.yml", "Development")
    ]
    
    results = {}
    
    for config_file, name in configs:
        if not Path(config_file).exists():
            print(f"⏭️  Skipping {name}: file not found")
            continue
        
        try:
            manager = SmartDockerComposeManager(config_file)
            status = manager.get_compose_status()
            
            results[name] = {
                "file": config_file,
                "services": status.get("services_count", 0),
                "exists": True
            }
            
        except Exception as e:
            results[name] = {
                "file": config_file,
                "error": str(e),
                "exists": False
            }
    
    # 顯示比較結果
    print(f"\n{'Configuration':<15} {'Services':<10} {'Status':<20}")
    print("-" * 50)
    
    for name, result in results.items():
        if result.get("exists"):
            services = result["services"]
            status = "✅ Valid"
        else:
            services = "N/A"
            status = f"❌ {result.get('error', 'Not found')}"
        
        print(f"{name:<15} {services:<10} {status:<20}")


async def generate_startup_scripts():
    """生成啟動腳本"""
    print(f"\n{'='*60}")
    print("Generating Startup Scripts")
    print(f"{'='*60}")
    
    optimizer = ComposeOptimizer()
    
    scripts = [
        ("docker-compose.optimized.yml", "production", "start-optimized.sh"),
        ("docker-compose.minimal.yml", "testing", "start-minimal.sh"),
        ("docker-compose.dev.yml", "development", "start-development.sh")
    ]
    
    scripts_dir = Path("scripts/generated")
    scripts_dir.mkdir(exist_ok=True)
    
    for config_file, environment, script_name in scripts:
        if not Path(config_file).exists():
            print(f"⏭️  Skipping {script_name}: {config_file} not found")
            continue
        
        try:
            script_content = optimizer.generate_startup_script(config_file, environment)
            script_path = scripts_dir / script_name
            
            with open(script_path, 'w') as f:
                f.write(script_content)
            
            # 設定執行權限
            os.chmod(script_path, 0o755)
            
            print(f"✅ Generated {script_name} for {environment} environment")
            
        except Exception as e:
            print(f"❌ Failed to generate {script_name}: {e}")


async def main():
    """主測試函數"""
    print("🚀 Red Team Automation - Docker Compose Configuration Tests")
    print("=" * 60)
    
    # 設定日誌
    logging.basicConfig(level=logging.WARNING)  # 減少日誌輸出
    
    # 測試配置
    test_configs = [
        ("docker-compose.optimized.yml", "Optimized Configuration"),
        ("docker-compose.minimal.yml", "Minimal Configuration"),
        ("docker-compose.yml", "Original Configuration"),
        ("docker-compose.prod.yml", "Production Configuration"),
        ("docker-compose.dev.yml", "Development Configuration")
    ]
    
    success_count = 0
    total_count = 0
    
    for config_file, test_name in test_configs:
        if Path(config_file).exists():
            total_count += 1
            if await test_configuration(config_file, test_name):
                success_count += 1
        else:
            print(f"\n⏭️  Skipping {test_name}: {config_file} not found")
    
    # 比較配置
    await compare_configurations()
    
    # 生成啟動腳本
    await generate_startup_scripts()
    
    # 總結
    print(f"\n{'='*60}")
    print("Test Summary")
    print(f"{'='*60}")
    print(f"✅ Successful tests: {success_count}/{total_count}")
    
    if success_count == total_count and total_count > 0:
        print("🎉 All configuration tests passed!")
        return 0
    else:
        print("❌ Some tests failed or no configurations found")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))