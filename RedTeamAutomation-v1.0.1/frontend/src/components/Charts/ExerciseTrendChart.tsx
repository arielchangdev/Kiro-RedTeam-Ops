import React, { useState, useCallback } from 'react';
import { Line } from '@ant-design/charts';
import { Card, Typography, Select, Space, Button, Tooltip, DatePicker } from 'antd';
import { useTranslation } from 'react-i18next';
import { FullscreenOutlined, DownloadOutlined, ReloadOutlined, FilterOutlined } from '@ant-design/icons';
import dayjs from 'dayjs';

const { Title } = Typography;

interface TrendData {
  date: string;
  value: number;
  category: string;
}

interface ExerciseTrendChartProps {
  data?: TrendData[];
  onDataPointClick?: (data: TrendData) => void;
  onExport?: () => void;
  onRefresh?: () => void;
  loading?: boolean;
}

const ExerciseTrendChart: React.FC<ExerciseTrendChartProps> = ({ 
  data, 
  onDataPointClick,
  onExport,
  onRefresh,
  loading = false 
}) => {
  const { t } = useTranslation();
  const [timeRange, setTimeRange] = useState<string>('6months');
  const [selectedCategories, setSelectedCategories] = useState<string[]>(['已完成', '發現漏洞']);

  const defaultData: TrendData[] = [
    { date: '2024-01', value: 5, category: '已完成' },
    { date: '2024-02', value: 8, category: '已完成' },
    { date: '2024-03', value: 12, category: '已完成' },
    { date: '2024-04', value: 15, category: '已完成' },
    { date: '2024-05', value: 18, category: '已完成' },
    { date: '2024-06', value: 20, category: '已完成' },
    { date: '2024-01', value: 2, category: '發現漏洞' },
    { date: '2024-02', value: 5, category: '發現漏洞' },
    { date: '2024-03', value: 8, category: '發現漏洞' },
    { date: '2024-04', value: 12, category: '發現漏洞' },
    { date: '2024-05', value: 15, category: '發現漏洞' },
    { date: '2024-06', value: 18, category: '發現漏洞' },
  ];

  const chartData = data || defaultData;

  // Filter data based on selected categories and time range
  const filteredData = chartData.filter(item => 
    selectedCategories.includes(item.category)
  );

  const handleDataPointClick = useCallback((event: any) => {
    const { data: clickedData } = event;
    onDataPointClick?.(clickedData);
  }, [onDataPointClick]);

  const config = {
    data: filteredData,
    xField: 'date',
    yField: 'value',
    seriesField: 'category',
    smooth: true,
    animation: {
      appear: {
        animation: 'path-in',
        duration: 1000,
      },
    },
    color: ['#1890ff', '#f5222d'],
    point: {
      size: 4,
      shape: 'circle',
    },
    legend: {
      position: 'top' as const,
    },
    tooltip: {
      formatter: (datum: TrendData) => {
        return {
          name: datum.category,
          value: `${datum.value} 個`,
        };
      },
    },
    yAxis: {
      title: {
        text: '數量',
        style: {
          fontSize: 12,
          fill: '#666',
        },
      },
    },
    xAxis: {
      title: {
        text: '月份',
        style: {
          fontSize: 12,
          fill: '#666',
        },
      },
    },
    onReady: (plot: any) => {
      plot.on('element:click', handleDataPointClick);
    },
  };

  return (
    <Card
      loading={loading}
      title={
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Title level={4} style={{ margin: 0 }}>
            {t('dashboard.exerciseTrend')}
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
      <div style={{ marginBottom: 16 }}>
        <Space wrap>
          <div>
            <Typography.Text strong style={{ marginRight: 8 }}>時間範圍:</Typography.Text>
            <Select
              value={timeRange}
              onChange={setTimeRange}
              style={{ width: 120 }}
              size="small"
            >
              <Select.Option value="3months">3個月</Select.Option>
              <Select.Option value="6months">6個月</Select.Option>
              <Select.Option value="1year">1年</Select.Option>
              <Select.Option value="all">全部</Select.Option>
            </Select>
          </div>
          <div>
            <Typography.Text strong style={{ marginRight: 8 }}>顯示項目:</Typography.Text>
            <Select
              mode="multiple"
              value={selectedCategories}
              onChange={setSelectedCategories}
              style={{ minWidth: 200 }}
              size="small"
              placeholder="選擇要顯示的項目"
            >
              <Select.Option value="已完成">已完成演練</Select.Option>
              <Select.Option value="發現漏洞">發現漏洞</Select.Option>
              <Select.Option value="修復完成">修復完成</Select.Option>
            </Select>
          </div>
        </Space>
      </div>
      <Line {...config} height={300} />
    </Card>
  );
};

export default ExerciseTrendChart;