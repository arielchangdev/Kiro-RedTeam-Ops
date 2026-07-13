import React, { useState, useCallback, useEffect, useMemo } from 'react';
import { Row, Col, Card, Tabs, Button, Space, Modal, message, Statistic, Typography, Tooltip, Drawer, Descriptions } from 'antd';
import {
  BarChartOutlined,
  NodeIndexOutlined,
  HeatMapOutlined,
  LineChartOutlined,
  FullscreenOutlined,
  DownloadOutlined,
  InfoCircleOutlined,
  SyncOutlined,
  DashboardOutlined,
  ExportOutlined,
  ExclamationCircleOutlined,
  ExperimentOutlined,
  BugOutlined,
} from '@ant-design/icons';
import {
  RiskDistributionChart,
  ExerciseTrendChart,
  AttackPathVisualization,
  VulnerabilityHeatmap,
} from './index';

const { Title } = Typography;

interface DashboardVisualizationProps {
  riskData?: any[];
  trendData?: any[];
  heatmapData?: any[];
  attackPathData?: any;
  loading?: boolean;
  onRefreshData?: () => void;
  onDataDrillDown?: (chartType: string, data: any) => void;
  onExportData?: (chartType: string, format: string) => void;
  realTimeUpdates?: boolean;
  refreshInterval?: number;
}

const DashboardVisualization: React.FC<DashboardVisualizationProps> = ({
  riskData,
  trendData,
  heatmapData,
  attackPathData,
  loading = false,
  onRefreshData,
  onDataDrillDown,
  onExportData,
  realTimeUpdates = false,
  refreshInterval = 30000,
}) => {
  const [fullscreenChart, setFullscreenChart] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState('overview');
  const [selectedDataPoint, setSelectedDataPoint] = useState<any>(null);
  const [detailsDrawerVisible, setDetailsDrawerVisible] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(realTimeUpdates);
  const [lastRefreshTime, setLastRefreshTime] = useState<Date>(new Date());

  // Auto-refresh functionality
  useEffect(() => {
    if (!autoRefresh || !onRefreshData) return;

    const interval = setInterval(() => {
      onRefreshData();
      setLastRefreshTime(new Date());
    }, refreshInterval);

    return () => clearInterval(interval);
  }, [autoRefresh, onRefreshData, refreshInterval]);

  // Calculate dashboard statistics
  const dashboardStats = useMemo(() => {
    const totalRisks = riskData?.reduce((sum, item) => sum + item.count, 0) || 0;
    const criticalRisks = riskData?.find(item => item.severity === '嚴重')?.count || 0;
    const totalExercises = trendData?.reduce((sum, item) => sum + item.value, 0) || 0;
    const vulnerabilityCount = heatmapData?.reduce((sum, item) => sum + item.count, 0) || 0;

    return {
      totalRisks,
      criticalRisks,
      totalExercises,
      vulnerabilityCount,
      riskTrend: totalRisks > 0 ? ((criticalRisks / totalRisks) * 100).toFixed(1) : '0',
    };
  }, [riskData, trendData, heatmapData]);

  const handleExportChart = useCallback((chartType: string, format: string = 'png') => {
    onExportData?.(chartType, format);
    message.success(`正在匯出 ${chartType} 圖表為 ${format.toUpperCase()} 格式...`);
  }, [onExportData]);

  const handleRefreshChart = useCallback((chartType: string) => {
    message.info(`正在重新整理 ${chartType} 資料...`);
    onRefreshData?.();
    setLastRefreshTime(new Date());
  }, [onRefreshData]);

  const handleDataPointClick = useCallback((chartType: string, data: any) => {
    console.log(`${chartType} data point clicked:`, data);
    setSelectedDataPoint({ chartType, data });
    setDetailsDrawerVisible(true);
    onDataDrillDown?.(chartType, data);
  }, [onDataDrillDown]);

  const handleExportAll = useCallback(() => {
    const exportPromises = [
      handleExportChart('風險分布', 'png'),
      handleExportChart('演練趨勢', 'png'),
      handleExportChart('漏洞熱力圖', 'png'),
      handleExportChart('攻擊路徑', 'png'),
    ];
    
    Promise.all(exportPromises).then(() => {
      message.success('所有圖表匯出完成！');
    });
  }, [handleExportChart]);

  const renderFullscreenModal = () => {
    if (!fullscreenChart) return null;

    const getChartComponent = () => {
      switch (fullscreenChart) {
        case 'risk':
          return (
            <RiskDistributionChart
              data={riskData}
              onDataPointClick={(data) => handleDataPointClick('risk', data)}
              onExport={() => handleExportChart('風險分布')}
              onRefresh={() => handleRefreshChart('風險分布')}
              loading={loading}
            />
          );
        case 'trend':
          return (
            <ExerciseTrendChart
              data={trendData}
              onDataPointClick={(data) => handleDataPointClick('trend', data)}
              onExport={() => handleExportChart('演練趨勢')}
              onRefresh={() => handleRefreshChart('演練趨勢')}
              loading={loading}
            />
          );
        case 'heatmap':
          return (
            <VulnerabilityHeatmap
              data={heatmapData}
              onCellClick={(data) => handleDataPointClick('heatmap', data)}
              onExport={() => handleExportChart('漏洞熱力圖')}
              onRefresh={() => handleRefreshChart('漏洞熱力圖')}
              loading={loading}
            />
          );
        case 'attackPath':
          return (
            <AttackPathVisualization
              data={attackPathData}
              height={600}
              onNodeClick={(node) => handleDataPointClick('attackPath', node)}
              onExport={() => handleExportChart('攻擊路徑')}
              onRefresh={() => handleRefreshChart('攻擊路徑')}
              loading={loading}
            />
          );
        default:
          return null;
      }
    };

    return (
      <Modal
        title="全螢幕檢視"
        open={!!fullscreenChart}
        onCancel={() => setFullscreenChart(null)}
        width="90vw"
        style={{ top: 20 }}
        footer={null}
      >
        <div style={{ height: '70vh', overflow: 'auto' }}>
          {getChartComponent()}
        </div>
      </Modal>
    );
  };

  const tabItems = [
    {
      key: 'overview',
      label: (
        <span>
          <BarChartOutlined />
          總覽儀表板
        </span>
      ),
      children: (
        <Row gutter={[16, 16]}>
          <Col xs={24} lg={12}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('risk')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <RiskDistributionChart
                data={riskData}
                onDataPointClick={(data) => handleDataPointClick('risk', data)}
                onExport={() => handleExportChart('風險分布')}
                onRefresh={() => handleRefreshChart('風險分布')}
                loading={loading}
              />
            </div>
          </Col>
          <Col xs={24} lg={12}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('trend')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <ExerciseTrendChart
                data={trendData}
                onDataPointClick={(data) => handleDataPointClick('trend', data)}
                onExport={() => handleExportChart('演練趨勢')}
                onRefresh={() => handleRefreshChart('演練趨勢')}
                loading={loading}
              />
            </div>
          </Col>
          <Col xs={24}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('heatmap')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <VulnerabilityHeatmap
                data={heatmapData}
                onCellClick={(data) => handleDataPointClick('heatmap', data)}
                onExport={() => handleExportChart('漏洞熱力圖')}
                onRefresh={() => handleRefreshChart('漏洞熱力圖')}
                loading={loading}
              />
            </div>
          </Col>
        </Row>
      ),
    },
    {
      key: 'attackPath',
      label: (
        <span>
          <NodeIndexOutlined />
          攻擊路徑分析
        </span>
      ),
      children: (
        <Row gutter={[16, 16]}>
          <Col xs={24}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('attackPath')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <AttackPathVisualization
                data={attackPathData}
                height={500}
                onNodeClick={(node) => handleDataPointClick('attackPath', node)}
                onExport={() => handleExportChart('攻擊路徑')}
                onRefresh={() => handleRefreshChart('攻擊路徑')}
                loading={loading}
              />
            </div>
          </Col>
        </Row>
      ),
    },
    {
      key: 'trends',
      label: (
        <span>
          <LineChartOutlined />
          趨勢分析
        </span>
      ),
      children: (
        <Row gutter={[16, 16]}>
          <Col xs={24}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('trend')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <ExerciseTrendChart
                data={trendData}
                onDataPointClick={(data) => handleDataPointClick('trend', data)}
                onExport={() => handleExportChart('演練趨勢')}
                onRefresh={() => handleRefreshChart('演練趨勢')}
                loading={loading}
              />
            </div>
          </Col>
        </Row>
      ),
    },
    {
      key: 'heatmaps',
      label: (
        <span>
          <HeatMapOutlined />
          熱力圖分析
        </span>
      ),
      children: (
        <Row gutter={[16, 16]}>
          <Col xs={24}>
            <div style={{ position: 'relative' }}>
              <Button
                type="text"
                icon={<FullscreenOutlined />}
                onClick={() => setFullscreenChart('heatmap')}
                style={{
                  position: 'absolute',
                  top: 8,
                  right: 8,
                  zIndex: 1,
                }}
                size="small"
              />
              <VulnerabilityHeatmap
                data={heatmapData}
                onCellClick={(data) => handleDataPointClick('heatmap', data)}
                onExport={() => handleExportChart('漏洞熱力圖')}
                onRefresh={() => handleRefreshChart('漏洞熱力圖')}
                loading={loading}
              />
            </div>
          </Col>
        </Row>
      ),
    },
  ];

  const renderDashboardHeader = () => (
    <div style={{ marginBottom: 24 }}>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={6}>
          <Card size="small">
            <Statistic
              title="總風險數"
              value={dashboardStats.totalRisks}
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card size="small">
            <Statistic
              title="嚴重風險"
              value={dashboardStats.criticalRisks}
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ color: '#f5222d' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card size="small">
            <Statistic
              title="演練總數"
              value={dashboardStats.totalExercises}
              prefix={<ExperimentOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card size="small">
            <Statistic
              title="漏洞總數"
              value={dashboardStats.vulnerabilityCount}
              prefix={<BugOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );

  const renderDetailsDrawer = () => (
    <Drawer
      title="資料詳情"
      placement="right"
      onClose={() => setDetailsDrawerVisible(false)}
      open={detailsDrawerVisible}
      width={400}
    >
      {selectedDataPoint && (
        <div>
          <Title level={4}>{selectedDataPoint.chartType} 詳細資訊</Title>
          <Descriptions column={1} bordered size="small">
            {Object.entries(selectedDataPoint.data).map(([key, value]) => (
              <Descriptions.Item key={key} label={key}>
                {typeof value === 'object' ? JSON.stringify(value) : String(value)}
              </Descriptions.Item>
            ))}
          </Descriptions>
          <div style={{ marginTop: 16 }}>
            <Space>
              <Button
                type="primary"
                icon={<ExportOutlined />}
                onClick={() => handleExportChart(selectedDataPoint.chartType, 'csv')}
              >
                匯出資料
              </Button>
              <Button
                icon={<InfoCircleOutlined />}
                onClick={() => message.info('更多詳細資訊功能開發中...')}
              >
                更多資訊
              </Button>
            </Space>
          </div>
        </div>
      )}
    </Drawer>
  );

  return (
    <>
      <Card 
        title={
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <DashboardOutlined style={{ marginRight: 8 }} />
              視覺化分析儀表板
            </div>
            <div style={{ fontSize: 12, color: '#666' }}>
              最後更新: {lastRefreshTime.toLocaleTimeString()}
            </div>
          </div>
        }
        extra={
          <Space>
            <Tooltip title={autoRefresh ? '停用自動重新整理' : '啟用自動重新整理'}>
              <Button
                type={autoRefresh ? 'primary' : 'default'}
                icon={<SyncOutlined spin={autoRefresh} />}
                onClick={() => setAutoRefresh(!autoRefresh)}
                size="small"
              >
                {autoRefresh ? '自動' : '手動'}
              </Button>
            </Tooltip>
            <Button
              icon={<DownloadOutlined />}
              onClick={handleExportAll}
              loading={loading}
            >
              匯出全部
            </Button>
            {onRefreshData && (
              <Button
                icon={<SyncOutlined />}
                onClick={() => {
                  onRefreshData();
                  setLastRefreshTime(new Date());
                }}
                loading={loading}
              >
                重新整理
              </Button>
            )}
          </Space>
        }
      >
        {renderDashboardHeader()}
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={tabItems}
          size="large"
        />
      </Card>
      {renderFullscreenModal()}
      {renderDetailsDrawer()}
    </>
  );
};

export default DashboardVisualization;