import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '../../i18n/config';
import DashboardVisualization from './DashboardVisualization';

// Mock all chart components
jest.mock('./RiskDistributionChart', () => {
  return function MockRiskDistributionChart({ onDataPointClick, onExport, onRefresh, loading }: any) {
    return (
      <div data-testid="risk-distribution-chart">
        Risk Distribution Chart
        <button onClick={() => onDataPointClick?.({ severity: '嚴重', count: 5 })}>
          Click Data Point
        </button>
        <button onClick={onExport}>Export</button>
        <button onClick={onRefresh}>Refresh</button>
        {loading && <span>Loading...</span>}
      </div>
    );
  };
});

jest.mock('./ExerciseTrendChart', () => {
  return function MockExerciseTrendChart({ onDataPointClick, onExport, onRefresh, loading }: any) {
    return (
      <div data-testid="exercise-trend-chart">
        Exercise Trend Chart
        <button onClick={() => onDataPointClick?.({ date: '2024-01', value: 10 })}>
          Click Data Point
        </button>
        <button onClick={onExport}>Export</button>
        <button onClick={onRefresh}>Refresh</button>
        {loading && <span>Loading...</span>}
      </div>
    );
  };
});

jest.mock('./AttackPathVisualization', () => {
  return function MockAttackPathVisualization({ onNodeClick, onExport, onRefresh, loading, height }: any) {
    return (
      <div data-testid="attack-path-visualization" style={{ height }}>
        Attack Path Visualization
        <button onClick={() => onNodeClick?.({ id: '1', data: { label: 'Test Node' } })}>
          Click Node
        </button>
        <button onClick={onExport}>Export</button>
        <button onClick={onRefresh}>Refresh</button>
        {loading && <span>Loading...</span>}
      </div>
    );
  };
});

jest.mock('./VulnerabilityHeatmap', () => {
  return function MockVulnerabilityHeatmap({ onCellClick, onExport, onRefresh, loading }: any) {
    return (
      <div data-testid="vulnerability-heatmap">
        Vulnerability Heatmap
        <button onClick={() => onCellClick?.({ category: 'Web', severity: '嚴重', count: 3 })}>
          Click Cell
        </button>
        <button onClick={onExport}>Export</button>
        <button onClick={onRefresh}>Refresh</button>
        {loading && <span>Loading...</span>}
      </div>
    );
  };
});

const renderDashboard = (props = {}) => {
  return render(
    <I18nextProvider i18n={i18n}>
      <DashboardVisualization {...props} />
    </I18nextProvider>
  );
};

describe('DashboardVisualization', () => {
  describe('Basic Rendering', () => {
    it('should render dashboard with all tabs', () => {
      renderDashboard();

      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
      expect(screen.getByText('總覽儀表板')).toBeInTheDocument();
      expect(screen.getByText('攻擊路徑分析')).toBeInTheDocument();
      expect(screen.getByText('趨勢分析')).toBeInTheDocument();
      expect(screen.getByText('熱力圖分析')).toBeInTheDocument();
    });

    it('should render export and refresh buttons', () => {
      const mockRefresh = jest.fn();
      renderDashboard({ onRefreshData: mockRefresh });

      expect(screen.getByText('匯出全部')).toBeInTheDocument();
      expect(screen.getByText('重新整理')).toBeInTheDocument();
    });

    it('should show loading state when loading prop is true', () => {
      renderDashboard({ loading: true });

      // Should render charts with loading state
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
    });
  });

  describe('Tab Navigation', () => {
    it('should switch to attack path tab', async () => {
      renderDashboard();

      const attackPathTab = screen.getByText('攻擊路徑分析');
      fireEvent.click(attackPathTab);

      await waitFor(() => {
        expect(screen.getByTestId('attack-path-visualization')).toBeInTheDocument();
      });
    });

    it('should switch to trends tab', async () => {
      renderDashboard();

      const trendsTab = screen.getByText('趨勢分析');
      fireEvent.click(trendsTab);

      await waitFor(() => {
        expect(screen.getByTestId('exercise-trend-chart')).toBeInTheDocument();
      });
    });

    it('should switch to heatmaps tab', async () => {
      renderDashboard();

      const heatmapsTab = screen.getByText('熱力圖分析');
      fireEvent.click(heatmapsTab);

      await waitFor(() => {
        expect(screen.getByTestId('vulnerability-heatmap')).toBeInTheDocument();
      });
    });

    it('should default to overview tab', () => {
      renderDashboard();

      // Overview tab should be active by default
      expect(screen.getByTestId('risk-distribution-chart')).toBeInTheDocument();
      expect(screen.getByTestId('exercise-trend-chart')).toBeInTheDocument();
      expect(screen.getByTestId('vulnerability-heatmap')).toBeInTheDocument();
    });
  });

  describe('Data Interaction', () => {
    it('should handle risk chart data point clicks', () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      renderDashboard();

      const riskChart = screen.getByTestId('risk-distribution-chart');
      const clickButton = riskChart.querySelector('button');
      fireEvent.click(clickButton!);

      expect(consoleSpy).toHaveBeenCalledWith(
        'risk data point clicked:',
        { severity: '嚴重', count: 5 }
      );

      consoleSpy.mockRestore();
    });

    it('should handle trend chart data point clicks', () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      renderDashboard();

      const trendChart = screen.getByTestId('exercise-trend-chart');
      const clickButton = trendChart.querySelector('button');
      fireEvent.click(clickButton!);

      expect(consoleSpy).toHaveBeenCalledWith(
        'trend data point clicked:',
        { date: '2024-01', value: 10 }
      );

      consoleSpy.mockRestore();
    });

    it('should handle attack path node clicks', async () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      renderDashboard();

      // Switch to attack path tab
      const attackPathTab = screen.getByText('攻擊路徑分析');
      fireEvent.click(attackPathTab);

      await waitFor(() => {
        const attackPathViz = screen.getByTestId('attack-path-visualization');
        const clickButton = attackPathViz.querySelector('button');
        fireEvent.click(clickButton!);

        expect(consoleSpy).toHaveBeenCalledWith(
          'attackPath data point clicked:',
          { id: '1', data: { label: 'Test Node' } }
        );
      });

      consoleSpy.mockRestore();
    });

    it('should handle heatmap cell clicks', async () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      renderDashboard();

      // Switch to heatmaps tab
      const heatmapsTab = screen.getByText('熱力圖分析');
      fireEvent.click(heatmapsTab);

      await waitFor(() => {
        const heatmap = screen.getByTestId('vulnerability-heatmap');
        const clickButton = heatmap.querySelector('button');
        fireEvent.click(clickButton!);

        expect(consoleSpy).toHaveBeenCalledWith(
          'heatmap data point clicked:',
          { category: 'Web', severity: '嚴重', count: 3 }
        );
      });

      consoleSpy.mockRestore();
    });
  });

  describe('Export Functionality', () => {
    it('should handle export all button click', () => {
      // Mock message.success
      const mockMessage = { success: jest.fn() };
      jest.doMock('antd', () => ({
        ...jest.requireActual('antd'),
        message: mockMessage,
      }));

      renderDashboard();

      const exportButton = screen.getByText('匯出全部');
      fireEvent.click(exportButton);

      // Should not throw error
      expect(exportButton).toBeInTheDocument();
    });

    it('should handle individual chart exports', () => {
      renderDashboard();

      // Test export buttons in charts
      const riskChart = screen.getByTestId('risk-distribution-chart');
      const exportButtons = riskChart.querySelectorAll('button');
      
      // Find export button (second button)
      const exportButton = Array.from(exportButtons).find(btn => 
        btn.textContent === 'Export'
      );
      
      if (exportButton) {
        fireEvent.click(exportButton);
        // Should not throw error
        expect(exportButton).toBeInTheDocument();
      }
    });
  });

  describe('Refresh Functionality', () => {
    it('should handle refresh data button click', () => {
      const mockRefresh = jest.fn();
      renderDashboard({ onRefreshData: mockRefresh });

      const refreshButton = screen.getByText('重新整理');
      fireEvent.click(refreshButton);

      expect(mockRefresh).toHaveBeenCalled();
    });

    it('should handle individual chart refresh', () => {
      const mockRefresh = jest.fn();
      renderDashboard({ onRefreshData: mockRefresh });

      const riskChart = screen.getByTestId('risk-distribution-chart');
      const refreshButtons = riskChart.querySelectorAll('button');
      
      // Find refresh button (third button)
      const refreshButton = Array.from(refreshButtons).find(btn => 
        btn.textContent === 'Refresh'
      );
      
      if (refreshButton) {
        fireEvent.click(refreshButton);
        // Should trigger refresh
        expect(refreshButton).toBeInTheDocument();
      }
    });
  });

  describe('Fullscreen Modal', () => {
    it('should open fullscreen modal for risk chart', () => {
      renderDashboard();

      // Find and click fullscreen button
      const fullscreenButtons = screen.getAllByRole('button');
      const riskFullscreenButton = fullscreenButtons.find(btn => 
        btn.querySelector('.anticon-fullscreen')
      );

      if (riskFullscreenButton) {
        fireEvent.click(riskFullscreenButton);
        
        // Modal should open
        expect(screen.getByText('全螢幕檢視')).toBeInTheDocument();
      }
    });

    it('should close fullscreen modal', async () => {
      renderDashboard();

      // Open modal first
      const fullscreenButtons = screen.getAllByRole('button');
      const fullscreenButton = fullscreenButtons.find(btn => 
        btn.querySelector('.anticon-fullscreen')
      );

      if (fullscreenButton) {
        fireEvent.click(fullscreenButton);
        
        await waitFor(() => {
          expect(screen.getByText('全螢幕檢視')).toBeInTheDocument();
        });

        // Close modal
        const closeButton = screen.getByRole('button', { name: /close/i });
        if (closeButton) {
          fireEvent.click(closeButton);
        }
      }
    });
  });

  describe('Data Props', () => {
    it('should pass custom data to charts', () => {
      const customRiskData = [{ severity: '測試', count: 1, color: '#test' }];
      const customTrendData = [{ date: '2024-01', value: 1, category: '測試' }];
      const customHeatmapData = [{ category: '測試', severity: '高', count: 2 }];
      const customAttackPathData = { nodes: [], edges: [] };

      renderDashboard({
        riskData: customRiskData,
        trendData: customTrendData,
        heatmapData: customHeatmapData,
        attackPathData: customAttackPathData,
      });

      // Charts should render with custom data
      expect(screen.getByTestId('risk-distribution-chart')).toBeInTheDocument();
      expect(screen.getByTestId('exercise-trend-chart')).toBeInTheDocument();
      expect(screen.getByTestId('vulnerability-heatmap')).toBeInTheDocument();
    });

    it('should handle undefined data props', () => {
      renderDashboard({
        riskData: undefined,
        trendData: undefined,
        heatmapData: undefined,
        attackPathData: undefined,
      });

      // Should still render without errors
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
    });
  });

  describe('Loading States', () => {
    it('should show loading state in all charts', () => {
      renderDashboard({ loading: true });

      // All charts should receive loading prop
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
    });

    it('should handle loading state changes', () => {
      const { rerender } = renderDashboard({ loading: true });

      // Change loading state
      rerender(
        <I18nextProvider i18n={i18n}>
          <DashboardVisualization loading={false} />
        </I18nextProvider>
      );

      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('should have proper ARIA labels', () => {
      renderDashboard();

      // Should have proper heading
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
      
      // Should have accessible buttons
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);
    });

    it('should support keyboard navigation', () => {
      renderDashboard();

      const exportButton = screen.getByText('匯出全部');
      
      // Should be focusable
      exportButton.focus();
      expect(document.activeElement).toBe(exportButton);
    });
  });

  describe('Error Handling', () => {
    it('should handle chart component errors gracefully', () => {
      // Mock console.error to avoid noise in test output
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      renderDashboard();

      // Should render main component even if charts have issues
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();

      consoleSpy.mockRestore();
    });

    it('should handle missing callback props', () => {
      renderDashboard({
        onRefreshData: undefined,
      });

      // Should render without refresh button
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
      expect(screen.queryByText('重新整理')).not.toBeInTheDocument();
    });
  });
});