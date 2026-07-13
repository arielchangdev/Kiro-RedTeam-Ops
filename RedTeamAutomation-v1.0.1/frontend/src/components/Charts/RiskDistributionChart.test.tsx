import React from 'react';
import { render, screen } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '../../i18n/config';
import RiskDistributionChart from './RiskDistributionChart';

// Mock @ant-design/charts
jest.mock('@ant-design/charts', () => ({
  Pie: ({ data, ...props }: any) => (
    <div data-testid="pie-chart" data-props={JSON.stringify(props)}>
      <div data-testid="chart-data">{JSON.stringify(data)}</div>
    </div>
  ),
}));

const renderChart = (props = {}) => {
  return render(
    <I18nextProvider i18n={i18n}>
      <RiskDistributionChart {...props} />
    </I18nextProvider>
  );
};

describe('RiskDistributionChart', () => {
  describe('Basic Rendering', () => {
    it('should render chart with default data', () => {
      renderChart();

      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
      expect(screen.getByText('風險分布圖')).toBeInTheDocument();
    });

    it('should render chart with custom data', () => {
      const customData = [
        { severity: '嚴重', count: 10, color: '#f5222d' },
        { severity: '高', count: 5, color: '#fa8c16' },
      ];

      renderChart({ data: customData });

      const chartData = screen.getByTestId('chart-data');
      expect(chartData).toHaveTextContent(JSON.stringify(customData));
    });

    it('should use default data when no data provided', () => {
      renderChart();

      const chartData = screen.getByTestId('chart-data');
      const data = JSON.parse(chartData.textContent || '[]');
      
      expect(data).toHaveLength(5);
      expect(data[0]).toEqual({ severity: '嚴重', count: 8, color: '#f5222d' });
      expect(data[1]).toEqual({ severity: '高', count: 15, color: '#fa8c16' });
    });
  });

  describe('Chart Configuration', () => {
    it('should configure pie chart with correct properties', () => {
      renderChart();

      const chart = screen.getByTestId('pie-chart');
      const props = JSON.parse(chart.getAttribute('data-props') || '{}');

      expect(props.angleField).toBe('count');
      expect(props.colorField).toBe('severity');
      expect(props.radius).toBe(0.8);
      expect(props.innerRadius).toBe(0.4);
      expect(props.height).toBe(300);
    });

    it('should have proper legend configuration', () => {
      renderChart();

      const chart = screen.getByTestId('pie-chart');
      const props = JSON.parse(chart.getAttribute('data-props') || '{}');

      expect(props.legend.position).toBe('bottom');
    });

    it('should have statistic configuration', () => {
      renderChart();

      const chart = screen.getByTestId('pie-chart');
      const props = JSON.parse(chart.getAttribute('data-props') || '{}');

      expect(props.statistic).toBeDefined();
      expect(props.statistic.title).toBeDefined();
      expect(props.statistic.content).toBeDefined();
    });
  });

  describe('Data Handling', () => {
    it('should handle empty data array', () => {
      renderChart({ data: [] });

      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
      
      const chartData = screen.getByTestId('chart-data');
      expect(chartData).toHaveTextContent('[]');
    });

    it('should handle single data point', () => {
      const singleData = [{ severity: '嚴重', count: 1, color: '#f5222d' }];
      
      renderChart({ data: singleData });

      const chartData = screen.getByTestId('chart-data');
      expect(chartData).toHaveTextContent(JSON.stringify(singleData));
    });

    it('should preserve color mapping from data', () => {
      const customData = [
        { severity: '測試', count: 5, color: '#custom-color' },
      ];

      renderChart({ data: customData });

      const chart = screen.getByTestId('pie-chart');
      const props = JSON.parse(chart.getAttribute('data-props') || '{}');

      expect(props.color).toEqual(['#custom-color']);
    });
  });

  describe('Accessibility', () => {
    it('should have proper heading structure', () => {
      renderChart();

      const heading = screen.getByRole('heading', { level: 4 });
      expect(heading).toHaveTextContent('風險分布圖');
    });

    it('should be contained within a card', () => {
      renderChart();

      // Ant Design Card creates a div with specific classes
      const cardElement = screen.getByTestId('pie-chart').closest('.ant-card');
      expect(cardElement).toBeInTheDocument();
    });
  });

  describe('Internationalization', () => {
    it('should display title in Traditional Chinese', () => {
      renderChart();

      expect(screen.getByText('風險分布圖')).toBeInTheDocument();
    });

    it('should handle severity labels in Chinese', () => {
      renderChart();

      const chartData = screen.getByTestId('chart-data');
      const data = JSON.parse(chartData.textContent || '[]');
      
      const severityLabels = data.map((item: any) => item.severity);
      expect(severityLabels).toContain('嚴重');
      expect(severityLabels).toContain('高');
      expect(severityLabels).toContain('中');
      expect(severityLabels).toContain('低');
      expect(severityLabels).toContain('資訊');
    });
  });

  describe('Visual Properties', () => {
    it('should use correct colors for severity levels', () => {
      renderChart();

      const chartData = screen.getByTestId('chart-data');
      const data = JSON.parse(chartData.textContent || '[]');
      
      const criticalItem = data.find((item: any) => item.severity === '嚴重');
      const highItem = data.find((item: any) => item.severity === '高');
      const mediumItem = data.find((item: any) => item.severity === '中');
      const lowItem = data.find((item: any) => item.severity === '低');
      const infoItem = data.find((item: any) => item.severity === '資訊');

      expect(criticalItem.color).toBe('#f5222d');
      expect(highItem.color).toBe('#fa8c16');
      expect(mediumItem.color).toBe('#fadb14');
      expect(lowItem.color).toBe('#52c41a');
      expect(infoItem.color).toBe('#1890ff');
    });

    it('should have proper chart dimensions', () => {
      renderChart();

      const chart = screen.getByTestId('pie-chart');
      const props = JSON.parse(chart.getAttribute('data-props') || '{}');

      expect(props.height).toBe(300);
    });
  });
});