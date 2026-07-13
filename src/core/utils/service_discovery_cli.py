"""
服務發現命令行介面
提供服務發現和註冊的命令行操作介面
"""

import asyncio
import json
import sys
from typing import Optional
import click
from tabulate import tabulate
from .service_discovery import (
    create_service_discovery_system,
    ServiceEndpoint,
    ServiceStatus,
    ConnectionManager
)


class ServiceDiscoveryCLI:
    """服務發現命令行介面類"""
    
    def __init__(self, redis_url: Optional[str] = None):
        self.discovery = create_service_discovery_system(redis_url)
        self.connection_manager = ConnectionManager(self.discovery)
    
    def register_service(self, name: str, host: str, port: int, 
                        protocol: str = "http", health_path: str = "/health",
                        tags: Optional[str] = None):
        """註冊服務"""
        endpoint = ServiceEndpoint(
            service_name=name,
            host=host,
            port=port,
            protocol=protocol,
            health_check_path=health_path
        )
        
        service_tags = tags.split(",") if tags else []
        
        success = self.discovery.registry.register_service(endpoint, service_tags)
        
        if success:
            click.echo(f"✅ 服務 {name} 註冊成功")
            click.echo(f"   端點: {endpoint.url}")
            click.echo(f"   健康檢查: {endpoint.health_check_url}")
            if service_tags:
                click.echo(f"   標籤: {', '.join(service_tags)}")
        else:
            click.echo(f"❌ 服務 {name} 註冊失敗", err=True)
    
    def unregister_service(self, name: str):
        """取消註冊服務"""
        success = self.discovery.registry.unregister_service(name)
        
        if success:
            click.echo(f"✅ 服務 {name} 已取消註冊")
        else:
            click.echo(f"❌ 服務 {name} 取消註冊失敗", err=True)
    
    def list_services(self, status_filter: Optional[str] = None, 
                     tag_filter: Optional[str] = None,
                     output_format: str = "table"):
        """列出服務"""
        # 轉換狀態過濾器
        status_enum = None
        if status_filter:
            try:
                status_enum = ServiceStatus(status_filter.lower())
            except ValueError:
                click.echo(f"❌ 無效的狀態過濾器: {status_filter}", err=True)
                return
        
        services = self.discovery.registry.list_services(
            status_filter=status_enum,
            tag_filter=tag_filter
        )
        
        if not services:
            click.echo("📭 沒有找到符合條件的服務")
            return
        
        if output_format == "json":
            self._output_services_json(services)
        else:
            self._output_services_table(services)
    
    def _output_services_table(self, services):
        """以表格格式輸出服務列表"""
        headers = ["服務名稱", "端點", "狀態", "最後檢查", "失敗次數", "標籤"]
        rows = []
        
        for service in services:
            endpoint = service.endpoint
            last_check = service.last_health_check.strftime("%Y-%m-%d %H:%M:%S") if service.last_health_check else "從未"
            
            # 狀態顏色
            status_display = service.status.value
            if service.status == ServiceStatus.HEALTHY:
                status_display = click.style(status_display, fg='green')
            elif service.status == ServiceStatus.UNHEALTHY:
                status_display = click.style(status_display, fg='red')
            elif service.status == ServiceStatus.UNKNOWN:
                status_display = click.style(status_display, fg='yellow')
            
            rows.append([
                endpoint.service_name,
                endpoint.url,
                status_display,
                last_check,
                service.failure_count,
                ", ".join(service.tags) if service.tags else ""
            ])
        
        click.echo(tabulate(rows, headers=headers, tablefmt="grid"))
    
    def _output_services_json(self, services):
        """以JSON格式輸出服務列表"""
        services_data = []
        for service in services:
            service_data = {
                "service_name": service.endpoint.service_name,
                "endpoint": {
                    "host": service.endpoint.host,
                    "port": service.endpoint.port,
                    "protocol": service.endpoint.protocol,
                    "url": service.endpoint.url,
                    "health_check_url": service.endpoint.health_check_url
                },
                "status": service.status.value,
                "registered_at": service.registered_at.isoformat(),
                "last_health_check": service.last_health_check.isoformat() if service.last_health_check else None,
                "health_check_count": service.health_check_count,
                "failure_count": service.failure_count,
                "tags": service.tags
            }
            services_data.append(service_data)
        
        click.echo(json.dumps(services_data, indent=2, ensure_ascii=False))
    
    async def check_service_health(self, name: str):
        """檢查服務健康狀態"""
        click.echo(f"🔍 檢查服務 {name} 的健康狀態...")
        
        is_healthy = await self.discovery.health_checker.check_service_health(name)
        
        if is_healthy:
            click.echo(f"✅ 服務 {name} 健康")
        else:
            click.echo(f"❌ 服務 {name} 不健康")
        
        # 顯示詳細資訊
        registration = self.discovery.registry.get_service(name)
        if registration:
            click.echo(f"   狀態: {registration.status.value}")
            click.echo(f"   失敗次數: {registration.failure_count}")
            if registration.last_health_check:
                click.echo(f"   最後檢查: {registration.last_health_check}")
    
    async def check_all_services(self):
        """檢查所有服務健康狀態"""
        click.echo("🔍 檢查所有服務的健康狀態...")
        
        results = await self.discovery.health_checker.check_all_services()
        
        if not results:
            click.echo("📭 沒有註冊的服務")
            return
        
        # 統計結果
        healthy_count = sum(1 for is_healthy in results.values() if is_healthy)
        total_count = len(results)
        
        click.echo(f"📊 健康狀態統計: {healthy_count}/{total_count} 服務健康")
        click.echo("")
        
        # 顯示詳細結果
        for service_name, is_healthy in results.items():
            status_icon = "✅" if is_healthy else "❌"
            click.echo(f"{status_icon} {service_name}")
    
    def discover_service(self, name: str):
        """發現服務端點"""
        endpoint = self.discovery.discover_service(name)
        
        if endpoint:
            click.echo(f"✅ 發現服務 {name}:")
            click.echo(f"   端點: {endpoint.url}")
            click.echo(f"   健康檢查: {endpoint.health_check_url}")
        else:
            click.echo(f"❌ 未找到健康的服務 {name}")
    
    def discover_services_by_tag(self, tag: str):
        """根據標籤發現服務"""
        endpoints = self.discovery.discover_services_by_tag(tag)
        
        if not endpoints:
            click.echo(f"📭 沒有找到標籤為 '{tag}' 的健康服務")
            return
        
        click.echo(f"✅ 找到 {len(endpoints)} 個標籤為 '{tag}' 的服務:")
        
        for endpoint in endpoints:
            click.echo(f"   • {endpoint.service_name}: {endpoint.url}")
    
    async def test_connection(self, name: str):
        """測試服務連接"""
        click.echo(f"🔗 測試連接到服務 {name}...")
        
        session = await self.connection_manager.connect_to_service(name)
        
        if session:
            click.echo(f"✅ 成功連接到服務 {name}")
            await session.close()
        else:
            click.echo(f"❌ 無法連接到服務 {name}")
    
    async def start_monitoring(self):
        """啟動健康監控"""
        click.echo("🚀 啟動服務健康監控...")
        
        await self.discovery.start_health_monitoring()
        
        try:
            click.echo("✅ 健康監控已啟動，按 Ctrl+C 停止")
            while True:
                await asyncio.sleep(1)
        except KeyboardInterrupt:
            click.echo("\n🛑 正在停止健康監控...")
            await self.discovery.stop_health_monitoring()
            click.echo("✅ 健康監控已停止")


# Click命令行介面
@click.group()
@click.option('--redis-url', help='Redis連接URL')
@click.pass_context
def service_discovery(ctx, redis_url):
    """服務發現和註冊工具"""
    ctx.ensure_object(dict)
    ctx.obj['cli'] = ServiceDiscoveryCLI(redis_url)


@service_discovery.command()
@click.argument('name')
@click.argument('host')
@click.argument('port', type=int)
@click.option('--protocol', default='http', help='協議類型')
@click.option('--health-path', default='/health', help='健康檢查路徑')
@click.option('--tags', help='服務標籤（逗號分隔）')
@click.pass_context
def register(ctx, name, host, port, protocol, health_path, tags):
    """註冊服務"""
    cli = ctx.obj['cli']
    cli.register_service(name, host, port, protocol, health_path, tags)


@service_discovery.command()
@click.argument('name')
@click.pass_context
def unregister(ctx, name):
    """取消註冊服務"""
    cli = ctx.obj['cli']
    cli.unregister_service(name)


@service_discovery.command()
@click.option('--status', help='按狀態過濾 (healthy/unhealthy/unknown/maintenance)')
@click.option('--tag', help='按標籤過濾')
@click.option('--format', 'output_format', default='table', 
              type=click.Choice(['table', 'json']), help='輸出格式')
@click.pass_context
def list(ctx, status, tag, output_format):
    """列出服務"""
    cli = ctx.obj['cli']
    cli.list_services(status, tag, output_format)


@service_discovery.command()
@click.argument('name')
@click.pass_context
def check(ctx, name):
    """檢查服務健康狀態"""
    cli = ctx.obj['cli']
    asyncio.run(cli.check_service_health(name))


@service_discovery.command()
@click.pass_context
def check_all(ctx):
    """檢查所有服務健康狀態"""
    cli = ctx.obj['cli']
    asyncio.run(cli.check_all_services())


@service_discovery.command()
@click.argument('name')
@click.pass_context
def discover(ctx, name):
    """發現服務端點"""
    cli = ctx.obj['cli']
    cli.discover_service(name)


@service_discovery.command()
@click.argument('tag')
@click.pass_context
def discover_by_tag(ctx, tag):
    """根據標籤發現服務"""
    cli = ctx.obj['cli']
    cli.discover_services_by_tag(tag)


@service_discovery.command()
@click.argument('name')
@click.pass_context
def test_connection(ctx, name):
    """測試服務連接"""
    cli = ctx.obj['cli']
    asyncio.run(cli.test_connection(name))


@service_discovery.command()
@click.pass_context
def monitor(ctx):
    """啟動健康監控"""
    cli = ctx.obj['cli']
    asyncio.run(cli.start_monitoring())


if __name__ == "__main__":
    service_discovery()