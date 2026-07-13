"""
日誌管理命令列工具
提供日誌查詢、統計和管理功能
"""

import click
import json
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
import sys
import os

# 添加src目錄到路徑
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))

from src.core.logging.log_config import LogConfig, LogLevel, LogCategory, log_config_manager
from src.core.logging.log_aggregator import LogAggregator, LogQuery
from src.core.logging.log_rotation import LogRotationManager, LogArchiver
from src.core.logging.unified_logger import unified_logger


@click.group()
@click.option('--config', '-c', help='日誌配置檔案路徑')
@click.pass_context
def cli(ctx, config):
    """Red Team Automation 日誌管理工具"""
    ctx.ensure_object(dict)
    
    if config:
        ctx.obj['config'] = LogConfig.load_from_file(config)
    else:
        ctx.obj['config'] = log_config_manager.get_config()
    
    ctx.obj['aggregator'] = LogAggregator(ctx.obj['config'])


@cli.command()
@click.option('--level', '-l', 
              type=click.Choice(['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']),
              multiple=True, help='日誌級別過濾')
@click.option('--category', '-cat',
              type=click.Choice([cat.value for cat in LogCategory]),
              multiple=True, help='日誌分類過濾')
@click.option('--start', '-s', help='開始時間 (YYYY-MM-DD HH:MM:SS)')
@click.option('--end', '-e', help='結束時間 (YYYY-MM-DD HH:MM:SS)')
@click.option('--keyword', '-k', multiple=True, help='關鍵字搜尋')
@click.option('--regex', '-r', help='正則表達式搜尋')
@click.option('--limit', '-n', default=100, help='結果數量限制')
@click.option('--output', '-o', help='輸出檔案路徑')
@click.option('--format', '-f', type=click.Choice(['json', 'csv', 'text']), 
              default='text', help='輸出格式')
@click.pass_context
def query(ctx, level, category, start, end, keyword, regex, limit, output, format):
    """查詢日誌"""
    aggregator = ctx.obj['aggregator']
    
    # 解析時間
    start_time = None
    end_time = None
    
    if start:
        try:
            start_time = datetime.strptime(start, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            click.echo(f"錯誤: 無效的開始時間格式: {start}")
            return
    
    if end:
        try:
            end_time = datetime.strptime(end, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            click.echo(f"錯誤: 無效的結束時間格式: {end}")
            return
    
    # 轉換級別和分類
    levels = [LogLevel(l) for l in level] if level else None
    categories = [LogCategory(c) for c in category] if category else None
    keywords = list(keyword) if keyword else None
    
    # 建立查詢
    query_obj = LogQuery(
        start_time=start_time,
        end_time=end_time,
        levels=levels,
        categories=categories,
        keywords=keywords,
        regex_pattern=regex,
        limit=limit
    )
    
    # 執行查詢
    try:
        entries = aggregator.query_logs(query_obj)
        
        if output:
            # 輸出到檔案
            if format == 'json':
                aggregator.export_logs(query_obj, output, 'json')
            elif format == 'csv':
                aggregator.export_logs(query_obj, output, 'csv')
            else:
                _write_text_output(entries, output)
            
            click.echo(f"結果已輸出到: {output}")
        else:
            # 輸出到控制台
            _display_entries(entries, format)
            
    except Exception as e:
        click.echo(f"查詢失敗: {e}")


@cli.command()
@click.option('--hours', '-h', default=24, help='統計時間範圍（小時）')
@click.option('--output', '-o', help='輸出檔案路徑')
@click.pass_context
def stats(ctx, hours, output):
    """顯示日誌統計資訊"""
    aggregator = ctx.obj['aggregator']
    
    start_time = datetime.now() - timedelta(hours=hours)
    end_time = datetime.now()
    
    try:
        statistics = aggregator.get_log_statistics(start_time, end_time)
        
        if output:
            with open(output, 'w', encoding='utf-8') as f:
                json.dump(statistics, f, indent=2, ensure_ascii=False)
            click.echo(f"統計資訊已輸出到: {output}")
        else:
            _display_statistics(statistics)
            
    except Exception as e:
        click.echo(f"統計失敗: {e}")


@cli.command()
@click.option('--hours', '-h', default=24, help='時間範圍（小時）')
@click.option('--limit', '-n', default=50, help='結果數量限制')
@click.pass_context
def errors(ctx, hours, limit):
    """顯示最近的錯誤日誌"""
    aggregator = ctx.obj['aggregator']
    
    try:
        error_entries = aggregator.get_recent_errors(hours, limit)
        
        if not error_entries:
            click.echo("沒有找到錯誤日誌")
            return
        
        click.echo(f"最近 {hours} 小時的錯誤日誌 (共 {len(error_entries)} 條):")
        click.echo("=" * 80)
        
        for entry in error_entries:
            click.echo(f"[{entry.timestamp}] {entry.level.value} - {entry.category.value}")
            click.echo(f"Logger: {entry.logger}")
            click.echo(f"Message: {entry.message}")
            if entry.request_id:
                click.echo(f"Request ID: {entry.request_id}")
            click.echo("-" * 40)
            
    except Exception as e:
        click.echo(f"查詢錯誤日誌失敗: {e}")


@cli.command()
@click.argument('search_term')
@click.option('--category', '-cat',
              type=click.Choice([cat.value for cat in LogCategory]),
              multiple=True, help='搜尋分類')
@click.option('--limit', '-n', default=100, help='結果數量限制')
@click.pass_context
def search(ctx, search_term, category, limit):
    """搜尋日誌內容"""
    aggregator = ctx.obj['aggregator']
    
    categories = [LogCategory(c) for c in category] if category else None
    
    try:
        entries = aggregator.search_logs(search_term, categories, limit=limit)
        
        if not entries:
            click.echo(f"沒有找到包含 '{search_term}' 的日誌")
            return
        
        click.echo(f"搜尋結果 (共 {len(entries)} 條):")
        click.echo("=" * 80)
        
        _display_entries(entries, 'text')
        
    except Exception as e:
        click.echo(f"搜尋失敗: {e}")


@cli.command()
@click.argument('user_id')
@click.option('--hours', '-h', default=24, help='時間範圍（小時）')
@click.pass_context
def user_activity(ctx, user_id, hours):
    """查看使用者活動日誌"""
    aggregator = ctx.obj['aggregator']
    
    try:
        entries = aggregator.get_user_activity(user_id, hours)
        
        if not entries:
            click.echo(f"沒有找到使用者 {user_id} 的活動日誌")
            return
        
        click.echo(f"使用者 {user_id} 最近 {hours} 小時的活動 (共 {len(entries)} 條):")
        click.echo("=" * 80)
        
        _display_entries(entries, 'text')
        
    except Exception as e:
        click.echo(f"查詢使用者活動失敗: {e}")


@cli.command()
@click.pass_context
def rotate(ctx):
    """手動輪轉所有日誌檔案"""
    config = ctx.obj['config']
    
    try:
        rotation_manager = LogRotationManager(config)
        rotation_manager.force_rotate_all()
        click.echo("日誌輪轉完成")
        
    except Exception as e:
        click.echo(f"日誌輪轉失敗: {e}")


@cli.command()
@click.option('--start-date', '-s', required=True, help='開始日期 (YYYY-MM-DD)')
@click.option('--end-date', '-e', required=True, help='結束日期 (YYYY-MM-DD)')
@click.option('--category', '-cat',
              type=click.Choice([cat.value for cat in LogCategory]),
              multiple=True, help='歸檔分類')
@click.option('--output', '-o', help='歸檔檔案路徑')
@click.pass_context
def archive(ctx, start_date, end_date, category, output):
    """歸檔日誌檔案"""
    config = ctx.obj['config']
    
    try:
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        categories = [LogCategory(c) for c in category] if category else None
        
        archiver = LogArchiver(config)
        archive_path = archiver.archive_logs(start_dt, end_dt, categories)
        
        if output:
            import shutil
            shutil.move(archive_path, output)
            archive_path = output
        
        click.echo(f"日誌歸檔完成: {archive_path}")
        
    except Exception as e:
        click.echo(f"日誌歸檔失敗: {e}")


@cli.command()
@click.pass_context
def list_archives(ctx):
    """列出所有歸檔檔案"""
    config = ctx.obj['config']
    
    try:
        archiver = LogArchiver(config)
        archives = archiver.list_archives()
        
        if not archives:
            click.echo("沒有找到歸檔檔案")
            return
        
        click.echo("歸檔檔案列表:")
        click.echo("=" * 80)
        
        for archive in archives:
            size_mb = archive['size'] / 1024 / 1024
            click.echo(f"檔案: {archive['name']}")
            click.echo(f"大小: {size_mb:.2f} MB")
            click.echo(f"建立時間: {archive['created']}")
            click.echo("-" * 40)
            
    except Exception as e:
        click.echo(f"列出歸檔失敗: {e}")


@cli.command()
@click.pass_context
def config_info(ctx):
    """顯示日誌配置資訊"""
    config = ctx.obj['config']
    
    click.echo("日誌配置資訊:")
    click.echo("=" * 50)
    click.echo(f"日誌級別: {config.log_level.value}")
    click.echo(f"日誌目錄: {config.log_dir}")
    click.echo(f"檔案日誌: {'啟用' if config.enable_file_logging else '停用'}")
    click.echo(f"控制台日誌: {'啟用' if config.enable_console_logging else '停用'}")
    click.echo(f"結構化日誌: {'啟用' if config.enable_structured_logging else '停用'}")
    click.echo(f"非同步日誌: {'啟用' if config.async_logging else '停用'}")
    
    click.echo("\n輪轉配置:")
    click.echo(f"最大檔案大小: {config.rotation_config.max_bytes / 1024 / 1024:.1f} MB")
    click.echo(f"備份檔案數: {config.rotation_config.backup_count}")
    click.echo(f"輪轉時機: {config.rotation_config.when}")
    
    click.echo("\n分類配置:")
    for category, cat_config in config.category_configs.items():
        click.echo(f"  {category.value}:")
        click.echo(f"    級別: {cat_config.get('level', config.log_level).value}")
        click.echo(f"    檔案: {cat_config.get('file', f'{category.value}.log')}")
        click.echo(f"    輪轉: {'啟用' if cat_config.get('enable_rotation', True) else '停用'}")


@cli.command()
@click.pass_context
def system_info(ctx):
    """顯示日誌系統資訊"""
    try:
        stats = unified_logger.get_log_stats()
        
        click.echo("日誌系統資訊:")
        click.echo("=" * 50)
        click.echo(f"處理器數量: {len(stats['handlers'])}")
        click.echo(f"處理器列表: {', '.join(stats['handlers'])}")
        
        click.echo("\n日誌檔案:")
        for category, file_info in stats['log_files'].items():
            size_mb = file_info['size_bytes'] / 1024 / 1024
            click.echo(f"  {category}:")
            click.echo(f"    路徑: {file_info['path']}")
            click.echo(f"    大小: {size_mb:.2f} MB")
            click.echo(f"    修改時間: {file_info['modified']}")
        
    except Exception as e:
        click.echo(f"取得系統資訊失敗: {e}")


def _display_entries(entries: List, format: str) -> None:
    """顯示日誌條目"""
    if format == 'json':
        for entry in entries:
            click.echo(json.dumps(entry.to_dict(), indent=2, ensure_ascii=False))
    else:
        for entry in entries:
            click.echo(f"[{entry.timestamp}] {entry.level.value} - {entry.category.value}")
            click.echo(f"Logger: {entry.logger}")
            click.echo(f"Message: {entry.message}")
            if entry.request_id:
                click.echo(f"Request ID: {entry.request_id}")
            if entry.user_id:
                click.echo(f"User ID: {entry.user_id}")
            click.echo("-" * 40)


def _display_statistics(stats: Dict[str, Any]) -> None:
    """顯示統計資訊"""
    click.echo("日誌統計資訊:")
    click.echo("=" * 50)
    click.echo(f"總條目數: {stats['total_entries']}")
    click.echo(f"時間範圍: {stats['time_range']['start']} ~ {stats['time_range']['end']}")
    
    click.echo("\n按級別統計:")
    for level, count in stats['by_level'].items():
        click.echo(f"  {level}: {count}")
    
    click.echo("\n按分類統計:")
    for category, count in stats['by_category'].items():
        click.echo(f"  {category}: {count}")
    
    click.echo("\n熱門記錄器:")
    for logger, count in list(stats['top_loggers'].items())[:5]:
        click.echo(f"  {logger}: {count}")
    
    if stats['error_summary']:
        click.echo("\n錯誤摘要:")
        for error in stats['error_summary'][:5]:
            click.echo(f"  [{error['level']}] {error['message'][:60]}...")
            click.echo(f"    次數: {error['count']}")


def _write_text_output(entries: List, output_file: str) -> None:
    """寫入文字格式輸出"""
    with open(output_file, 'w', encoding='utf-8') as f:
        for entry in entries:
            f.write(f"[{entry.timestamp}] {entry.level.value} - {entry.category.value}\n")
            f.write(f"Logger: {entry.logger}\n")
            f.write(f"Message: {entry.message}\n")
            if entry.request_id:
                f.write(f"Request ID: {entry.request_id}\n")
            if entry.user_id:
                f.write(f"User ID: {entry.user_id}\n")
            f.write("-" * 40 + "\n")


if __name__ == '__main__':
    cli()