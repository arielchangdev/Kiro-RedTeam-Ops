"""
Performance monitoring and alerting tests
測試效能監控和告警機制
"""
import pytest
import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from src.core.monitoring.performance_monitor import (
    PerformanceMonitor, MetricType, AlertLevel, PerformanceMetric, 
    PerformanceThreshold, PerformanceAlert
)
from src.core.security.security_alerting import SecurityAlerting


class TestPerformanceMonitoring:
    """效能監控測試"""
    
    @pytest.fixture
    def mock_alerting_service(self):
        """模擬告警服務"""
        alerting = MagicMock(spec=SecurityAlerting)
        alerting.send_performance_alert = AsyncMock()
        return alerting
    
    @pytest.fixture
    def performance_monitor(self, mock_alerting_service):
        """效能監控器"""
        return PerformanceMonitor(alerting_service=mock_alerting_service)
    
    def test_metric_recording(self, performance_monitor):
        """測試指標記錄"""
        # 記錄各種指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.150)
        performance_monitor.record_metric(MetricType.MEMORY_USAGE, 256.5)
        performance_monitor.record_metric(MetricType.CPU_USAGE, 45.2)
        performance_monitor.record_metric(MetricType.DATABASE_OPERATION, 0.080, {'operation': 'select'})
        
        # 驗證指標記錄
        assert len(performance_monitor.metrics[MetricType.RESPONSE_TIME]) == 1
        assert len(performance_monitor.metrics[MetricType.MEMORY_USAGE]) == 1
        assert len(performance_monitor.metrics[MetricType.CPU_USAGE]) == 1
        assert len(performance_monitor.metrics[MetricType.DATABASE_OPERATION]) == 1
        
        # 驗證指標值
        response_time_metric = performance_monitor.metrics[MetricType.RESPONSE_TIME][0]
        assert response_time_metric.value == 0.150
        assert response_time_metric.metric_type == MetricType.RESPONSE_TIME
        
        db_metric = performance_monitor.metrics[MetricType.DATABASE_OPERATION][0]
        assert db_metric.metadata['operation'] == 'select'
    
    def test_threshold_checking_warning(self, performance_monitor, mock_alerting_service):
        """測試閾值檢查 - 警告等級"""
        # 記錄超過警告閾值的指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.3)  # 超過200ms警告閾值
        
        # 驗證告警觸發
        assert len(performance_monitor.active_alerts) == 1
        alert = list(performance_monitor.active_alerts.values())[0]
        assert alert.level == AlertLevel.WARNING
        assert alert.metric_type == MetricType.RESPONSE_TIME
        assert alert.current_value == 0.3
    
    def test_threshold_checking_critical(self, performance_monitor, mock_alerting_service):
        """測試閾值檢查 - 嚴重等級"""
        # 記錄超過嚴重閾值的指標
        performance_monitor.record_metric(MetricType.CPU_USAGE, 95.0)  # 超過90%嚴重閾值
        
        # 驗證告警觸發
        assert len(performance_monitor.active_alerts) == 1
        alert = list(performance_monitor.active_alerts.values())[0]
        assert alert.level == AlertLevel.CRITICAL
        assert alert.metric_type == MetricType.CPU_USAGE
        assert alert.current_value == 95.0
    
    def test_throughput_threshold_checking(self, performance_monitor):
        """測試吞吐量閾值檢查（低於閾值觸發告警）"""
        # 記錄低於閾值的吞吐量
        performance_monitor.record_metric(MetricType.THROUGHPUT, 3.0)  # 低於5 ops/sec嚴重閾值
        
        # 驗證告警觸發
        assert len(performance_monitor.active_alerts) == 1
        alert = list(performance_monitor.active_alerts.values())[0]
        assert alert.level == AlertLevel.CRITICAL
        assert alert.metric_type == MetricType.THROUGHPUT
        assert alert.current_value == 3.0
    
    @pytest.mark.asyncio
    async def test_alert_sending(self, performance_monitor, mock_alerting_service):
        """測試告警發送"""
        # 觸發告警
        performance_monitor.record_metric(MetricType.MEMORY_USAGE, 1500)  # 超過1024MB嚴重閾值
        
        # 等待告警發送
        await asyncio.sleep(0.1)
        
        # 驗證告警服務被調用
        mock_alerting_service.send_performance_alert.assert_called_once()
        call_args = mock_alerting_service.send_performance_alert.call_args[1]
        assert call_args['level'] == 'critical'
        assert call_args['metric_type'] == 'memory_usage'
        assert call_args['current_value'] == 1500
    
    def test_metrics_summary(self, performance_monitor):
        """測試指標摘要"""
        # 記錄多個指標
        values = [0.1, 0.15, 0.2, 0.18, 0.12]
        for value in values:
            performance_monitor.record_metric(MetricType.RESPONSE_TIME, value)
        
        # 取得摘要
        summary = performance_monitor.get_metrics_summary(MetricType.RESPONSE_TIME, 60)
        
        # 驗證摘要
        assert summary['count'] == 5
        assert summary['average'] == sum(values) / len(values)
        assert summary['min'] == min(values)
        assert summary['max'] == max(values)
        assert summary['latest_value'] == values[-1]
    
    def test_system_health_status(self, performance_monitor):
        """測試系統健康狀態"""
        # 記錄正常指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.1)
        performance_monitor.record_metric(MetricType.CPU_USAGE, 50.0)
        
        health_status = performance_monitor.get_system_health_status()
        
        # 驗證健康狀態
        assert health_status['overall_status'] == 'healthy'
        assert health_status['active_alerts'] == 0
        assert 'metrics_summary' in health_status
        assert 'alerts' in health_status
    
    def test_system_health_status_with_alerts(self, performance_monitor):
        """測試有告警時的系統健康狀態"""
        # 觸發警告告警
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.3)
        # 觸發嚴重告警
        performance_monitor.record_metric(MetricType.CPU_USAGE, 95.0)
        
        health_status = performance_monitor.get_system_health_status()
        
        # 驗證健康狀態
        assert health_status['overall_status'] == 'critical'  # 有嚴重告警
        assert health_status['active_alerts'] == 2
        assert health_status['alerts']['critical'] == 1
        assert health_status['alerts']['warning'] == 1
    
    @pytest.mark.asyncio
    async def test_monitoring_loop(self, performance_monitor):
        """測試監控循環"""
        with patch('psutil.cpu_percent', return_value=60.0), \
             patch('psutil.virtual_memory') as mock_memory, \
             patch('psutil.Process') as mock_process:
            
            # 設定模擬值
            mock_memory.return_value.used = 512 * 1024 * 1024  # 512MB
            mock_process_instance = MagicMock()
            mock_process_instance.memory_info.return_value.rss = 256 * 1024 * 1024  # 256MB
            mock_process.return_value = mock_process_instance
            
            # 開始監控
            await performance_monitor.start_monitoring(interval_seconds=0.1)
            
            # 等待幾個監控週期
            await asyncio.sleep(0.3)
            
            # 停止監控
            await performance_monitor.stop_monitoring()
            
            # 驗證指標收集
            assert len(performance_monitor.metrics[MetricType.CPU_USAGE]) > 0
            assert len(performance_monitor.metrics[MetricType.MEMORY_USAGE]) > 0
    
    def test_custom_threshold_setting(self, performance_monitor):
        """測試自訂閾值設定"""
        # 設定自訂閾值
        performance_monitor.set_threshold(
            MetricType.RESPONSE_TIME,
            warning_threshold=0.1,
            critical_threshold=0.3
        )
        
        # 驗證閾值設定
        threshold = performance_monitor.thresholds[MetricType.RESPONSE_TIME]
        assert threshold.warning_threshold == 0.1
        assert threshold.critical_threshold == 0.3
        
        # 測試新閾值
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.15)  # 超過新的警告閾值
        assert len(performance_monitor.active_alerts) == 1
        
        alert = list(performance_monitor.active_alerts.values())[0]
        assert alert.level == AlertLevel.WARNING
    
    def test_alert_clearing(self, performance_monitor):
        """測試告警清除"""
        # 觸發多個告警
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.6)
        performance_monitor.record_metric(MetricType.CPU_USAGE, 95.0)
        
        assert len(performance_monitor.active_alerts) == 2
        
        # 清除特定類型告警
        performance_monitor.clear_alerts(MetricType.RESPONSE_TIME)
        assert len(performance_monitor.active_alerts) == 1
        
        # 清除所有告警
        performance_monitor.clear_alerts()
        assert len(performance_monitor.active_alerts) == 0
    
    def test_performance_report_generation(self, performance_monitor):
        """測試效能報告生成"""
        # 記錄各種指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.15)
        performance_monitor.record_metric(MetricType.MEMORY_USAGE, 400.0)
        performance_monitor.record_metric(MetricType.CPU_USAGE, 60.0)
        performance_monitor.record_metric(MetricType.THROUGHPUT, 25.0)
        
        # 生成報告
        report = performance_monitor.get_performance_report(duration_hours=1)
        
        # 驗證報告結構
        assert 'report_timestamp' in report
        assert 'duration_hours' in report
        assert 'system_health' in report
        assert 'metrics_analysis' in report
        assert 'recommendations' in report
        
        # 驗證指標分析
        assert 'response_time' in report['metrics_analysis']
        assert 'memory_usage' in report['metrics_analysis']
        assert 'cpu_usage' in report['metrics_analysis']
        assert 'throughput' in report['metrics_analysis']
    
    def test_recommendations_generation(self, performance_monitor):
        """測試建議生成"""
        # 記錄問題指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.5)  # 高回應時間
        performance_monitor.record_metric(MetricType.MEMORY_USAGE, 1500)  # 高記憶體使用
        performance_monitor.record_metric(MetricType.CPU_USAGE, 85.0)     # 高CPU使用
        performance_monitor.record_metric(MetricType.ERROR_RATE, 0.08)    # 高錯誤率
        performance_monitor.record_metric(MetricType.THROUGHPUT, 3.0)     # 低吞吐量
        
        # 生成報告
        report = performance_monitor.get_performance_report(duration_hours=1)
        
        # 驗證建議
        recommendations = report['recommendations']
        assert len(recommendations) > 0
        
        # 檢查特定建議
        recommendation_text = ' '.join(recommendations)
        assert '回應時間' in recommendation_text or 'API' in recommendation_text
        assert '記憶體' in recommendation_text
        assert 'CPU' in recommendation_text
        assert '錯誤率' in recommendation_text
        assert '吞吐量' in recommendation_text
    
    def test_metric_data_retention(self, performance_monitor):
        """測試指標資料保留"""
        # 記錄指標
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.1)
        
        # 模擬舊資料（超過1小時）
        old_metric = PerformanceMetric(
            metric_type=MetricType.RESPONSE_TIME,
            value=0.2,
            timestamp=datetime.now() - timedelta(hours=2)
        )
        performance_monitor.metrics[MetricType.RESPONSE_TIME].append(old_metric)
        
        assert len(performance_monitor.metrics[MetricType.RESPONSE_TIME]) == 2
        
        # 記錄新指標觸發清理
        performance_monitor.record_metric(MetricType.RESPONSE_TIME, 0.15)
        
        # 驗證舊資料被清理
        assert len(performance_monitor.metrics[MetricType.RESPONSE_TIME]) == 2  # 只保留最近的兩個
        recent_values = [m.value for m in performance_monitor.metrics[MetricType.RESPONSE_TIME]]
        assert 0.2 not in recent_values  # 舊資料被清理
    
    @pytest.mark.asyncio
    async def test_concurrent_metric_recording(self, performance_monitor):
        """測試並發指標記錄"""
        async def record_metrics(start_value: int):
            """並發記錄指標"""
            for i in range(10):
                performance_monitor.record_metric(
                    MetricType.RESPONSE_TIME, 
                    0.1 + (start_value + i) * 0.01
                )
                await asyncio.sleep(0.01)
        
        # 並發執行指標記錄
        tasks = [record_metrics(i * 10) for i in range(5)]
        await asyncio.gather(*tasks)
        
        # 驗證所有指標都被記錄
        assert len(performance_monitor.metrics[MetricType.RESPONSE_TIME]) == 50
        
        # 驗證指標值的唯一性
        values = [m.value for m in performance_monitor.metrics[MetricType.RESPONSE_TIME]]
        assert len(set(values)) == 50  # 所有值都不同
    
    def test_alert_message_generation(self, performance_monitor):
        """測試告警訊息生成"""
        # 測試不同類型的告警訊息
        test_cases = [
            (MetricType.RESPONSE_TIME, AlertLevel.WARNING, 0.3, 0.2, "回應時間"),
            (MetricType.MEMORY_USAGE, AlertLevel.CRITICAL, 1500, 1024, "記憶體使用量"),
            (MetricType.CPU_USAGE, AlertLevel.WARNING, 75, 70, "CPU使用率"),
            (MetricType.THROUGHPUT, AlertLevel.CRITICAL, 3, 5, "系統吞吐量")
        ]
        
        for metric_type, level, current, threshold, expected_text in test_cases:
            message = performance_monitor._generate_alert_message(
                metric_type, level, current, threshold
            )
            assert expected_text in message
            assert str(current) in message
            assert str(threshold) in message
            
            if metric_type == MetricType.THROUGHPUT:
                assert "低於" in message
            else:
                assert "超過" in message