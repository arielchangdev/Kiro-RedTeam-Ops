"""
網路診斷命令行介面
提供網路診斷工具的命令行操作介面
"""

import asyncio
import json
import sys
from typing import Optional
import click
from tabulate import tabulate
from .network_diagnostics import NetworkDiagnostics, PortStatus, ServiceStatus


class NetworkCLI:
    """網路診斷命令行介面類"""
    
    def __init__(self):
        self.diagnostics = NetworkDiagnostics()
    
    def format_port_results(self, port_checks) -> str:
        """格式化端口檢查結果"""
        headers = ["服務", "主機", "端口", "狀態", "響應時間(ms)", "錯誤訊息"]
        rows = []
        
        for check in port_checks:
            response_time = f"{check.response_time*1000:.2f}" if check.response_time else "N/A"
            error_msg = check.error_message or ""
            
            # 根據狀態設置顏色
            status_display = check.status.value
            if check.status == PortStatus.OPEN:
                status_display = click.style(status_display, fg='green')
            elif check.status == PortStatus.CLOSED:
                status_display = click.style(status_display, fg='red')
            elif check.status == PortStatus.TIMEOUT:
                status_display = click.style(status_display, fg='yellow')
            
            rows.append([
                self._get_service_name_by_port(check.port),
                check.host,
                check.port,
                status_display,
                response_time,
                error_msg
            ])
        
        return tabulate(rows, headers=headers, tablefmt="grid")
    
    def format_service_results(self, service_checks) -> str:
        """格式化服務檢查結果"""
        headers = ["服務名稱", "端點", "狀態", "狀態碼", "響應時間(ms)", "錯誤訊息"]
        rows = []
        
        for check in service_checks:
            response_time = f"{check.response_time*1000:.2f}" if check.response_time else "N/A"
            status_code = str(check.status_code) if check.status_code else "N/A"
            error_msg = check.error_message or ""
            
            # 根據狀態設置顏色
            status_display = check.status.value
            if check.status == ServiceStatus.HEALTHY:
                status_display = click.style(status_display, fg='green')
            elif check.status == ServiceStatus.UNHEALTHY:
                status_display = click.style(status_display, fg='red')
            elif check.status == ServiceStatus.UNREACHABLE:
                status_display = click.style(status_display, fg='yellow')
            
            rows.append([
                check.service_name,
                check.endpoint,
                status_display,
                status_code,
                response_time,
                error_msg
            ])
        
        return tabulate(rows, headers=headers, tablefmt="grid")
    
    def format_container_results(self, container_checks) -> str:
        """格式化容器網路檢查結果"""
        headers = ["容器名稱", "網路名稱", "IP地址", "連接狀態", "可達容器", "錯誤訊息"]
        rows = []
        
        for check in container_checks:
            ip_display = check.ip_address or "N/A"
            
            # 連接狀態顯示
            connection_status = "已連接" if check.is_connected else "未連接"
            if check.is_connected:
                connection_status = click.style(connection_status, fg='green')
            else:
                connection_status = click.style(connection_status, fg='red')
            
            # 可達容器列表
            reachable_containers = []
            for container, reachable in check.can_reach_others.items():
                if reachable:
                    reachable_containers.append(click.style(container, fg='green'))
                else:
                    reachable_containers.append(click.style(container, fg='red'))
            
            reachable_display = ", ".join(reachable_containers) if reachable_containers else "N/A"
            error_msg = check.error_message or ""
            
            rows.append([
                check.container_name,
                check.network_name,
                ip_display,
                connection_status,
                reachable_display,
                error_msg
            ])
        
        return tabulate(rows, headers=headers, tablefmt="grid")
    
    def _get_service_name_by_port(self, port: int) -> str:
        """根據端口號獲取服務名稱"""
        for service, service_port in self.diagnostics.common_ports.items():
            if service_port == port:
                return service
        return "unknown"
    
    async def run_diagnosis(self, output_format: str = "table", save_to_file: Optional[str] = None):
        """執行網路診斷"""
        click.echo("🔍 開始執行網路診斷...")
        
        try:
            result = await self.diagnostics.run_comprehensive_diagnosis()
            
            if output_format == "json":
                output = self._format_json_output(result)
            else:
                output = self._format_table_output(result)
            
            if save_to_file:
                with open(save_to_file, 'w', encoding='utf-8') as f:
                    f.write(output)
                click.echo(f"✅ 診斷結果已保存到: {save_to_file}")
            else:
                click.echo(output)
                
        except Exception as e:
            click.echo(f"❌ 診斷過程中發生錯誤: {e}", err=True)
            sys.exit(1)
    
    def _format_json_output(self, result) -> str:
        """格式化JSON輸出"""
        # 將結果轉換為可序列化的字典
        output_data = {
            "timestamp": result.timestamp,
            "overall_status": result.overall_status,
            "port_checks": [
                {
                    "host": pc.host,
                    "port": pc.port,
                    "status": pc.status.value,
                    "response_time": pc.response_time,
                    "error_message": pc.error_message
                }
                for pc in result.port_checks
            ],
            "service_checks": [
                {
                    "service_name": sc.service_name,
                    "endpoint": sc.endpoint,
                    "status": sc.status.value,
                    "status_code": sc.status_code,
                    "response_time": sc.response_time,
                    "error_message": sc.error_message
                }
                for sc in result.service_checks
            ],
            "container_network_checks": [
                {
                    "container_name": cc.container_name,
                    "network_name": cc.network_name,
                    "ip_address": cc.ip_address,
                    "is_connected": cc.is_connected,
                    "can_reach_others": cc.can_reach_others,
                    "error_message": cc.error_message
                }
                for cc in result.container_network_checks
            ],
            "recommendations": result.recommendations
        }
        
        return json.dumps(output_data, indent=2, ensure_ascii=False)
    
    def _format_table_output(self, result) -> str:
        """格式化表格輸出"""
        output_lines = []
        
        # 標題和整體狀態
        output_lines.append("=" * 80)
        output_lines.append("🌐 Red Team Automation 網路診斷報告")
        output_lines.append("=" * 80)
        output_lines.append(f"診斷時間: {result.timestamp}")
        
        # 整體狀態顯示
        status_color = 'green' if result.overall_status == 'healthy' else 'red'
        status_display = click.style(result.overall_status.upper(), fg=status_color, bold=True)
        output_lines.append(f"整體狀態: {status_display}")
        output_lines.append("")
        
        # 端口檢查結果
        if result.port_checks:
            output_lines.append("📡 端口可達性檢查")
            output_lines.append("-" * 40)
            output_lines.append(self.format_port_results(result.port_checks))
            output_lines.append("")
        
        # 服務健康檢查結果
        if result.service_checks:
            output_lines.append("🏥 服務健康狀態檢查")
            output_lines.append("-" * 40)
            output_lines.append(self.format_service_results(result.service_checks))
            output_lines.append("")
        
        # 容器網路檢查結果
        if result.container_network_checks:
            output_lines.append("🐳 容器網路連接檢查")
            output_lines.append("-" * 40)
            output_lines.append(self.format_container_results(result.container_network_checks))
            output_lines.append("")
        
        # 建議
        if result.recommendations:
            output_lines.append("💡 修復建議")
            output_lines.append("-" * 40)
            for i, recommendation in enumerate(result.recommendations, 1):
                output_lines.append(f"{i}. {recommendation}")
            output_lines.append("")
        
        output_lines.append("=" * 80)
        
        return "\n".join(output_lines)
    
    def check_single_port(self, host: str, port: int):
        """檢查單個端口"""
        click.echo(f"🔍 檢查端口 {host}:{port}...")
        
        result = self.diagnostics.check_port_accessibility(host, port)
        
        if result.status == PortStatus.OPEN:
            click.echo(f"✅ 端口 {port} 開放 (響應時間: {result.response_time*1000:.2f}ms)")
        elif result.status == PortStatus.CLOSED:
            click.echo(f"❌ 端口 {port} 關閉")
        elif result.status == PortStatus.TIMEOUT:
            click.echo(f"⏰ 端口 {port} 連接超時")
        else:
            click.echo(f"❓ 端口 {port} 狀態未知: {result.error_message}")
    
    async def check_single_service(self, service_name: str, endpoint: str):
        """檢查單個服務"""
        click.echo(f"🔍 檢查服務 {service_name} ({endpoint})...")
        
        result = await self.diagnostics.check_service_health(service_name, endpoint)
        
        if result.status == ServiceStatus.HEALTHY:
            click.echo(f"✅ 服務 {service_name} 健康 (響應時間: {result.response_time*1000:.2f}ms)")
        elif result.status == ServiceStatus.UNHEALTHY:
            click.echo(f"⚠️ 服務 {service_name} 不健康 (狀態碼: {result.status_code})")
        elif result.status == ServiceStatus.UNREACHABLE:
            click.echo(f"❌ 服務 {service_name} 無法連接")
        else:
            click.echo(f"❓ 服務 {service_name} 狀態未知: {result.error_message}")


# Click命令行介面
@click.group()
def network():
    """網路診斷工具"""
    pass


@network.command()
@click.option('--format', 'output_format', default='table', 
              type=click.Choice(['table', 'json']), help='輸出格式')
@click.option('--output', 'output_file', help='保存結果到檔案')
def diagnose(output_format, output_file):
    """執行完整的網路診斷"""
    cli = NetworkCLI()
    asyncio.run(cli.run_diagnosis(output_format, output_file))


@network.command()
@click.option('--host', default='localhost', help='主機地址')
@click.argument('port', type=int)
def check_port(host, port):
    """檢查指定端口的可達性"""
    cli = NetworkCLI()
    cli.check_single_port(host, port)


@network.command()
@click.argument('service_name')
@click.argument('endpoint')
def check_service(service_name, endpoint):
    """檢查指定服務的健康狀態"""
    cli = NetworkCLI()
    asyncio.run(cli.check_single_service(service_name, endpoint))


@network.command()
def list_ports():
    """列出所有預設監控的端口"""
    cli = NetworkCLI()
    
    click.echo("📋 預設監控端口列表:")
    click.echo("-" * 40)
    
    headers = ["服務名稱", "端口"]
    rows = [[service, port] for service, port in cli.diagnostics.common_ports.items()]
    
    click.echo(tabulate(rows, headers=headers, tablefmt="grid"))


if __name__ == "__main__":
    network()