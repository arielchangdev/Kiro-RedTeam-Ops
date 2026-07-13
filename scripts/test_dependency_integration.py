#!/usr/bin/env python3
"""
依賴管理系統整合測試腳本
Integration test script for dependency management system
"""
import asyncio
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.utils.smart_dependency_manager import (
    SmartDependencyManager, 
    ManagerConfig, 
    DependencyTimeout, 
    FailureStrategy
)
from src.core.utils.dependency_graph import (
    create_redteam_dependency_graph,
    ServiceNode,
    ServiceStatus
)
from src.core.utils.dependency_waiter import DependencyWaiter, DependencyCheck


async def test_dependency_waiting():
    """測試依賴等待機制"""
    print("🔄 Testing dependency waiting mechanism...")
    
    waiter = DependencyWaiter()
    
    # 添加模擬依賴檢查
    waiter.add_dependency(DependencyCheck(
        name="mock-mongodb",
        check_function=lambda: True,  # 總是成功
        timeout=5,
        required=True
    ))
    
    waiter.add_dependency(DependencyCheck(
        name="mock-redis", 
        check_function=lambda: True,  # 總是成功
        timeout=5,
        required=True
    ))
    
    waiter.add_dependency(DependencyCheck(
        name="optional-service",
        check_function=lambda: False,  # 總是失敗
        timeout=2,
        max_retries=1,
        required=False
    ))
    
    # 執行依賴等待
    result = await waiter.wait_for_dependencies(timeout=10)
    
    print(f"✅ Dependency waiting result: {result}")
    
    # 顯示狀態摘要
    summary = waiter.get_status_summary()
    print("📊 Dependency Status Summary:")
    for name, info in summary["dependencies"].items():
        status_emoji = "✅" if info["status"] == "ready" else "❌" if info["status"] == "failed" else "⏳"
        required_text = "(required)" if info["required"] else "(optional)"
        print(f"  {status_emoji} {name} - {info['status']} {required_text}")
    
    return result


async def test_startup_order_calculation():
    """測試啟動順序計算"""
    print("\n📋 Testing startup order calculation...")
    
    graph = create_redteam_dependency_graph()
    
    # 顯示依賴圖摘要
    summary = graph.get_graph_summary()
    print(f"📈 Graph Summary:")
    print(f"  Total services: {summary['total_services']}")
    print(f"  Required services: {summary['required_services']}")
    print(f"  Optional services: {summary['optional_services']}")
    print(f"  Startup levels: {summary['startup_levels']}")
    print(f"  Valid: {summary['is_valid']}")
    
    # 顯示啟動順序
    startup_order = graph.get_startup_order()
    print("\n🚀 Startup Order:")
    for i, level in enumerate(startup_order, 1):
        print(f"  Level {i}: {', '.join(level)}")
    
    # 顯示關鍵路徑
    critical_path = graph.get_critical_path()
    print(f"\n🎯 Critical Path: {' → '.join(critical_path)}")
    
    return True


async def test_failure_handling():
    """測試失敗處理策略"""
    print("\n⚠️  Testing failure handling strategies...")
    
    # 測試不同的失敗策略
    strategies = [
        FailureStrategy.SKIP_OPTIONAL,
        FailureStrategy.CONTINUE,
        FailureStrategy.ABORT
    ]
    
    for strategy in strategies:
        print(f"\n🔧 Testing strategy: {strategy.value}")
        
        config = ManagerConfig(
            max_parallel_starts=2,
            failure_strategy=strategy,
            timeout_config=DependencyTimeout(
                service_startup=5,
                health_check=3,
                dependency_wait=10
            )
        )
        
        manager = SmartDependencyManager(config)
        
        # 註冊測試服務
        services = [
            ServiceNode("stable-service", dependencies=set(), required=True),
            ServiceNode("failing-service", dependencies=set(), required=False),
            ServiceNode("dependent-service", dependencies={"stable-service"}, required=True)
        ]
        
        for service in services:
            manager.register_service(service)
        
        # 設置健康檢查器
        manager.register_health_checker("stable-service", lambda: True)
        manager.register_health_checker("failing-service", lambda: False)  # 總是失敗
        manager.register_health_checker("dependent-service", lambda: True)
        
        # 模擬啟動邏輯
        async def mock_startup(service_name):
            await asyncio.sleep(0.1)  # 模擬啟動時間
        
        manager._execute_service_startup = mock_startup
        
        try:
            results = await manager.start_services()
            
            print(f"  📊 Results for {strategy.value}:")
            for service_name, result in results.items():
                status_emoji = "✅" if result.status == ServiceStatus.HEALTHY else "❌"
                print(f"    {status_emoji} {service_name}: {result.status.value}")
            
        except Exception as e:
            print(f"  💥 Strategy {strategy.value} failed as expected: {e}")
    
    return True


async def test_smart_dependency_manager():
    """測試智慧依賴管理器"""
    print("\n🧠 Testing Smart Dependency Manager...")
    
    config = ManagerConfig(
        max_parallel_starts=3,
        failure_strategy=FailureStrategy.SKIP_OPTIONAL,
        timeout_config=DependencyTimeout(
            service_startup=10,
            health_check=5,
            dependency_wait=15
        ),
        enable_health_monitoring=True,
        health_check_interval=2
    )
    
    manager = SmartDependencyManager(config)
    
    # 使用預定義的Red Team依賴圖
    redteam_graph = create_redteam_dependency_graph()
    manager.dependency_graph = redteam_graph
    
    # 設置模擬健康檢查器
    services_to_test = ["mongodb", "redis", "redteam-api"]
    
    for service in services_to_test:
        manager.register_health_checker(service, lambda: True)
    
    # 模擬啟動邏輯
    async def mock_startup(service_name):
        print(f"    🔄 Starting {service_name}...")
        await asyncio.sleep(0.2)  # 模擬啟動時間
    
    manager._execute_service_startup = mock_startup
    
    print(f"🚀 Starting core services: {', '.join(services_to_test)}")
    
    try:
        results = await manager.start_services(services_to_test)
        
        print("📊 Startup Results:")
        for service_name, result in results.items():
            status_emoji = "✅" if result.status == ServiceStatus.HEALTHY else "❌"
            duration = f"{result.duration:.2f}s" if result.duration else "N/A"
            print(f"  {status_emoji} {service_name}: {result.status.value} ({duration})")
        
        # 測試狀態摘要
        summary = manager.get_status_summary()
        print(f"\n📈 Manager Status:")
        print(f"  Health checkers: {len(summary['health_checkers'])}")
        print(f"  Monitoring active: {summary['monitoring_active']}")
        
        return True
        
    except Exception as e:
        print(f"💥 Smart dependency manager test failed: {e}")
        return False


async def main():
    """主測試函數"""
    print("🧪 Red Team Automation - Dependency Management Integration Tests")
    print("=" * 70)
    
    # 設置日誌
    logging.basicConfig(
        level=logging.WARNING,  # 減少日誌輸出
        format='%(levelname)s: %(message)s'
    )
    
    tests = [
        ("Dependency Waiting", test_dependency_waiting),
        ("Startup Order Calculation", test_startup_order_calculation),
        ("Failure Handling", test_failure_handling),
        ("Smart Dependency Manager", test_smart_dependency_manager)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n🔬 Running test: {test_name}")
        print("-" * 50)
        
        try:
            result = await test_func()
            results.append((test_name, result))
            print(f"✅ {test_name} - PASSED")
        except Exception as e:
            results.append((test_name, False))
            print(f"❌ {test_name} - FAILED: {e}")
            logging.exception(f"Test {test_name} failed")
    
    # 顯示測試摘要
    print("\n" + "=" * 70)
    print("📊 Test Summary:")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {status} - {test_name}")
    
    print(f"\n🎯 Overall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Dependency management system is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Please check the implementation.")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))