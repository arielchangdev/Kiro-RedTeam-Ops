import React, { useState, useCallback } from 'react';
import { Pie } from '@ant-design/charts';
import { Card, Typography, Tooltip, Button, Space } from 'antd';
import { useTranslation } from 'react-i18next';
import { FullscreenOutlined, DownloadOutlined, ReloadOutlined } from '@ant-design/icons';

const { Title } = Typography;

interface RiskData {
  severity: string;
  count: number;
  color: string;
}

interface RiskDistributionChartProps {
  data?: RiskData[];
  onDataPointClick?: (data: RiskData) => void;
  onExport?: () => void;
  onRefresh?: () => void;
  loading?: boolean;
}

const RiskDistributionChart: React.FC<RiskDistributionChartProps> = ({ 
  data, 
  onDataPointClick,
  onExport,
  onRefresh,
  loading = false 
}) => {
  const { t } = useTranslation();
  const [selectedSeverity, setSelectedSeverity] = useState<string | null>(null);

  const defaultData: RiskData[] = [
    { severity: '嚴重', count: 8, color: '#f5222d' },
    { severity: '高', count: 15, color: '#fa8c16' },
    { severity: '中', count: 23, color: '#fadb14' },
    { severity: '低', count: 12, color: '#52c41a' },
    { severity: '資訊', count: 5, color: '#1890ff' },
  ];

  const chartData = data || defaultData;

  const handleDataPointClick = useCallback((event: any) => {
    const { data: clickedData } = event;
    setSelectedSeverity(clickedData.severity);
    onDataPointClick?.(clickedData);
  }, [onDataPointClick]);

  const config = {
    data: chartData,
    angleField: 'count',
    colorField: 'severity',
    radius: 0.8,
    innerRadius: 0.4,
    label: {
      type: 'inner',
      offset: '-30%',
      content: ({ percent }: { percent: number }) => `${(percent * 100).toFixed(0)}%`,
      style: {
        fontSize: 14,
        textAlign: 'center' as const,
        fill: '#fff',
        fontWeight: 'bold',
      },
    },
    legend: {
      position: 'bottom' as const,
      itemName: {
        formatter: (text: string, item: any) => {
          const dataItem = chartData.find(d => d.severity === text);
          return `${text} (${dataItem?.count || 0})`;
        },
      },
    },
    color: chartData.map(item => item.color),
    interactions: [
      {
        type: 'element-active',
      },
      {
        type: 'element-highlight',
      },
    ],
    onReady: (plot: any) => {
      plot.on('element:click', handleDataPointClick);
    },
    statistic: {
      title: {
        formatter: () => '總計',
        style: {
          fontSize: '14px',
          color: '#666',
        },
      },
      content: {
        formatter: () => chartData.reduce((sum, item) => sum + item.count, 0).toString(),
        style: {
          fontSize: '24px',
          color: '#333',
          fontWeight: 'bold',
        },
      },
    },
  };

  return (
    <Card
      loading={loading}
      title={
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Title level={4} style={{ margin: 0 }}>
            {t('dashboard.riskDistribution')}
          </Title>
          <Space>
            {onRefresh && (
              <Tooltip title="重新整理">
                <Button 
                  type="text" 
                  icon={<ReloadOutlined />} 
                  onClick={onRefresh}
                  size="small"
                />
              </Tooltip>
            )}
            {onExport && (
              <Tooltip title="匯出圖表">
                <Button 
                  type="text" 
                  icon={<DownloadOutlined />} 
                  onClick={onExport}
                  size="small"
                />
              </Tooltip>
            )}
            <Tooltip title="全螢幕檢視">
              <Button 
                type="text" 
                icon={<FullscreenOutlined />} 
                size="small"
              />
            </Tooltip>
          </Space>
        </div>
      }
    >
      {selectedSeverity && (
        <div style={{ marginBottom: 16, padding: 8, backgroundColor: '#f0f0f0', borderRadius: 4 }}>
          <Typography.Text strong>
            已選擇: {selectedSeverity} 
            ({chartData.find(item => item.severity === selectedSeverity)?.count || 0} 個)
          </Typography.Text>
          <Button 
            type="link" 
            size="small" 
            onClick={() => setSelectedSeverity(null)}
            style={{ marginLeft: 8 }}
          >
            清除選擇
          </Button>
        </div>
      )}
      <Pie {...config} height={300} />
    </Card>
  );
};

export default RiskDistributionChart;