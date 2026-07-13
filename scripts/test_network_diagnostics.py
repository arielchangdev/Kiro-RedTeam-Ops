#!/usr/bin/env python3
"""
網路診斷工具測試腳本
演示網路診斷和服務發現功能
"""

import asyncio
import sys
import os

# 添加src目錄到Python路徑
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core.utils.network_diagnostics import NetworkDiagnostics
from core.utils.service_discovery import create_service_discovery_system


async def test_network_diagnostics():
    """測試網路診斷功能"""
    print("🔍 開始網路診斷測試...")
    print("=" * 60)
    
    diagnostics = NetworkDiagnostics()
    
    # 測試端口檢查
    print("\n📡 測試端口可達性檢查:")
    print("-" * 30)
    
    test_ports = [
        ('localhost', 80),
        ('localhost', 443),
        ('localhost', 8000),
        ('localhost', 27017),
        ('localhost', 6379)
    ]
    
    for host, port in test_ports:
        result = diagnostics.check_port_accessibility(host, port)
        status_icon = "✅" if result.status.value == "open" else "❌"
        print(f"{status_icon} {host}:{port} - {result.status.value}")
    
    # 測試服務健康檢查
    print("\n🏥 測試服務健康檢查:")
    print("-" * 30)
    
    test_services = [
        ('localhost-api', 'http://localhost:8000/health'),
        ('google', 'https://www.google.com'),
        ('invalid-service', 'http://localhost:9999/health')
    ]
    
    for service_name, endpoint in test_services:
        try:
            result = await diagnostics.check_service_health(service_name, endpoint)
            status_icon = "✅" if result.status.value == "healthy" else "❌"
            print(f"{status_icon} {service_name} - {result.status.value}")
        except Exception as e:
            print(f"❌ {service_name} - 錯誤: {e}")
    
    # 測試網路配置診斷
    print("\n🌐 測試網路配置診斷:")
    print("-" * 30)
    
    try:
        config_diagnosis = diagnostics.diagnose_network_configuration()
        print(f"Docker網路數量: {len(config_diagnosis.get('docker_networks', []))}")
        print(f"端口衝突數量: {len(config_diagnosis.get('port_conflicts', []))}")
        print(f"DNS解析狀態: {config_diagnosis.get('dns_resolution', {})}")
    except Exception as e:
        print(f"❌ 網路配置診斷失敗: {e}")
    
    print("\n✅ 網路診斷測試完成!")


async def test_service_discovery():
    """測試服務發現功能"""
    print("\n🔍 開始服務發現測試...")
    print("=" * 60)
    
    try:
        # 創建服務發現系統
        discovery = create_service_discovery_system()
        
        # 列出預設註冊的服務
        print("\n📋 預設註冊的服務:")
        print("-" * 30)
        
        services = discovery.registry.list_services()
        for service in services:
            print(f"• {service.endpoint.service_name}: {service.endpoint.url}")
        
        # 測試服務發現
        print("\n🔍 測試服務發現:")
        print("-" * 30)
        
        test_service_names = ['redteam-api', 'mongodb', 'redis', 'nonexistent-service']
        
        for service_name in test_service_names:
            endpoint = discovery.discover_service(service_name)
            if endpoint:
                print(f"✅ 發現服務 {service_name}: {endpoint.url}")
            else:
                print(f"❌ 未找到服務 {service_name}")
        
        # 測試按標籤發現服務
        print("\n🏷️ 測試按標籤發現服務:")
        print("-" * 30)
        
        core_services = discovery.discover_services_by_tag('core')
        print(f"找到 {len(core_services)} 個核心服務:")
        for endpoint in core_services:
            print(f"• {endpoint.service_name}: {endpoint.url}")
        
        print("\n✅ 服務發現測試完成!")
        
    except Exception as e:
        print(f"❌ 服務發現測試失敗: {e}")


async def main():
    """主函數"""
    print("🚀 Red Team Automation 網路診斷工具測試")
    print("=" * 80)
    
    try:
        # 執行網路診斷測試
        await test_network_diagnostics()
        
        # 執行服務發現測試
        await test_service_discovery()
        
        print("\n" + "=" * 80)
        print("🎉 所有測試完成!")
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 測試被用戶中斷")
    except Exception as e:
        print(f"\n❌ 測試過程中發生錯誤: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)