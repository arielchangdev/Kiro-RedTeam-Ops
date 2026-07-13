import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '../../i18n/config';
import {
  DashboardVisualization,
  RiskDistributionChart,
  ExerciseTrendChart,
  AttackPathVisualization,
  VulnerabilityHeatmap,
} from './index';

// Mock external chart libraries
jest.mock('@ant-design/charts', () => ({
  Pie: ({ data, onReady, ...props }: any) => {
    React.useEffect(() => {
      if (onReady) {
        const mockPlot = {
          on: (event: string, handler: Function) => {
            // Simulate chart ready and click events
            if (event === 'element:click') {
              setTimeout(() => {
                handler({ data: data[0] });
              }, 100);
            }
          },
        };
        onReady(mockPlot);
      }
    }, [onReady]);

    return (
      <div data-testid="pie-chart" data-props={JSON.stringify(props)}>
        <div data-testid="chart-data">{JSON.stringify(data)}</div>
        {data.map((item: any, index: number) => (
          <button
            key={index}
            data-testid={`pie-segment-${index}`}
            onClick={() => {
              if (props.onReady) {
                const mockEvent = { data: item };
                // Simulate click event
              }
            }}
          >
            {item.severity}: {item.count}
          </button>
        ))}
      </div>
    );
  },
  Line: ({ data, onReady, ...props }: any) => {
    React.useEffect(() => {
      if (onReady) {
        const mockPlot = {
          on: (event: string, handler: Function) => {
            if (event === 'element:click') {
              setTimeout(() => {
                handler({ data: data[0] });
              }, 100);
            }
          },
        };
        onReady(mockPlot);
      }
    }, [onReady]);

    return (
      <div data-testid="line-chart" data-props={JSON.stringify(props)}>
        <div data-testid="chart-data">{JSON.stringify(data)}</div>
      </div>
    );
  },
  Heatmap: ({ data, onReady, ...props }: any) => {
    React.useEffect(() => {
      if (onReady) {
        const mockPlot = {
          on: (event: string, handler: Function) => {
            if (event === 'element:click') {
              setTimeout(() => {
                handler({ data: data[0] });
              }, 100);
            }
          },
        };
        onReady(mockPlot);
      }
    }, [onReady]);

    return (
      <div data-testid="heatmap-chart" data-props={JSON.stringify(props)}>
        <div data-testid="chart-data">{JSON.stringify(data)}</div>
      </div>
    );
  },
}));

// Mock react-flow-renderer
jest.mock('react-flow-renderer', () => ({
  __esModule: true,
  default: ({ nodes, edges, onNodeClick, children, ...props }: any) => (
    <div data-testid="react-flow" data-props={JSON.stringify(props)}>
      <div data-testid="nodes">{JSON.stringify(nodes)}</div>
      <div data-testid="edges">{JSON.stringify(edges)}</div>
      {nodes.map((node: any) => (
        <button
          key={node.id}
          data-testid={`flow-node-${node.id}`}
          onClick={(event) => onNodeClick?.(event, node)}
        >
          {node.data.label}
        </button>
      ))}
      {children}
    </div>
  ),
  addEdge: jest.fn(),
  useNodesState: (initialNodes: any) => [initialNodes, jest.fn(), jest.fn()],
  useEdgesState: (initialEdges: any) => [initialEdges, jest.fn(), jest.fn()],
  Controls: () => <div data-testid="flow-controls">Controls</div>,
  Background: () => <div data-testid="flow-background">Background</div>,
  MiniMap: () => <div data-testid="flow-minimap">MiniMap</div>,
}));

const renderWithI18n = (component: React.ReactElement) => {
  return render(
    <I18nextProvider i18n={i18n}>
      {component}
    </I18nextProvider>
  );
};

describe('Charts Integration Tests', () => {
  const mockRiskData = [
    { severity: '嚴重', count: 8, color: '#f5222d' },
    { severity: '高', count: 15, color: '#fa8c16' },
    { severity: '中', count: 23, color: '#fadb14' },
  ];

  const mockTrendData = [
    { date: '2024-01', value: 5, category: '已完成' },
    { date: '2024-02', value: 8, category: '已完成' },
    { date: '2024-03', value: 12, category: '發現漏洞' },
  ];

  const mockHeatmapData = [
    { category: 'Web 應用程式', severity: '嚴重', count: 5 },
    { category: '網路服務', severity: '高', count: 4 },
  ];

  const mockAttackPathData = {
    nodes: [
      {
        id: '1',
        type: 'attackStep',
        position: { x: 50, y: 50 },
        data: { label: '偵察階段', type: 'recon', severity: 'low' },
      },
      {
        id: '2',
        type: 'attackStep',
        position: { x: 300, y: 50 },
        data: { label: '漏洞發現', type: 'exploit', severity: 'medium' },
      },
    ],
    edges: [
      {
        id: 'e1-2',
        source: '1',
        target: '2',
        type: 'smoothstep',
        animated: true,
      },
    ],
  };

  describe('DashboardVisualization Integration', () => {
    it('should integrate all chart components successfully', () => {
      const mockCallbacks = {
        onRefreshData: jest.fn(),
        onDataDrillDown: jest.fn(),
        onExportData: jest.fn(),
      };

      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
          {...mockCallbacks}
        />
      );

      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();
      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
      expect(screen.getByTestId('line-chart')).toBeInTheDocument();
      expect(screen.getByTestId('heatmap-chart')).toBeInTheDocument();
    });

    it('should handle tab switching between different visualizations', async () => {
      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
        />
      );

      // Switch to attack path tab
      const attackPathTab = screen.getByText('攻擊路徑分析');
      fireEvent.click(attackPathTab);

      await waitFor(() => {
        expect(screen.getByTestId('react-flow')).toBeInTheDocument();
      });

      // Switch to trends tab
      const trendsTab = screen.getByText('趨勢分析');
      fireEvent.click(trendsTab);

      await waitFor(() => {
        expect(screen.getByTestId('line-chart')).toBeInTheDocument();
      });
    });

    it('should propagate data drill-down events correctly', async () => {
      const mockDrillDown = jest.fn();

      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          onDataDrillDown={mockDrillDown}
        />
      );

      // Click on a pie chart segment
      const pieSegment = screen.getByTestId('pie-segment-0');
      fireEvent.click(pieSegment);

      // Should trigger drill-down callback
      await waitFor(() => {
        expect(mockDrillDown).toHaveBeenCalledWith('risk', expect.any(Object));
      });
    });

    it('should handle export requests from all charts', async () => {
      const mockExport = jest.fn();

      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
          onExportData={mockExport}
        />
      );

      // Click export all button
      const exportButton = screen.getByText('匯出全部');
      fireEvent.click(exportButton);

      // Should trigger multiple export calls
      await waitFor(() => {
        expect(mockExport).toHaveBeenCalled();
      });
    });

    it('should handle real-time updates correctly', async () => {
      const mockRefresh = jest.fn();

      const { rerender } = renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          onRefreshData={mockRefresh}
          realTimeUpdates={true}
          refreshInterval={1000}
        />
      );

      // Wait for auto-refresh to trigger
      await act(async () => {
        await new Promise(resolve => setTimeout(resolve, 1100));
      });

      expect(mockRefresh).toHaveBeenCalled();
    });
  });

  describe('Cross-Chart Data Consistency', () => {
    it('should maintain data consistency across all charts', () => {
      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
        />
      );

      // Check that all charts receive their respective data
      const pieChart = screen.getByTestId('pie-chart');
      const lineChart = screen.getByTestId('line-chart');
      const heatmapChart = screen.getByTestId('heatmap-chart');

      expect(pieChart).toBeInTheDocument();
      expect(lineChart).toBeInTheDocument();
      expect(heatmapChart).toBeInTheDocument();
    });

    it('should handle data updates consistently', () => {
      const { rerender } = renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
        />
      );

      // Update data
      const updatedRiskData = [
        ...mockRiskData,
        { severity: '低', count: 5, color: '#52c41a' },
      ];

      rerender(
        <I18nextProvider i18n={i18n}>
          <DashboardVisualization
            riskData={updatedRiskData}
            trendData={mockTrendData}
          />
        </I18nextProvider>
      );

      // Charts should reflect updated data
      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
    });
  });

  describe('Individual Chart Integration', () => {
    it('should integrate RiskDistributionChart with callbacks', async () => {
      const mockCallbacks = {
        onDataPointClick: jest.fn(),
        onExport: jest.fn(),
        onRefresh: jest.fn(),
      };

      renderWithI18n(
        <RiskDistributionChart
          data={mockRiskData}
          {...mockCallbacks}
        />
      );

      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
    });

    it('should integrate ExerciseTrendChart with filtering', () => {
      const mockCallbacks = {
        onDataPointClick: jest.fn(),
        onExport: jest.fn(),
        onRefresh: jest.fn(),
      };

      renderWithI18n(
        <ExerciseTrendChart
          data={mockTrendData}
          {...mockCallbacks}
        />
      );

      expect(screen.getByTestId('line-chart')).toBeInTheDocument();
      
      // Test filtering functionality
      const timeRangeSelect = screen.getByDisplayValue('6個月');
      expect(timeRangeSelect).toBeInTheDocument();
    });

    it('should integrate AttackPathVisualization with node interactions', async () => {
      const mockCallbacks = {
        onNodeClick: jest.fn(),
        onExport: jest.fn(),
        onRefresh: jest.fn(),
      };

      renderWithI18n(
        <AttackPathVisualization
          data={mockAttackPathData}
          {...mockCallbacks}
        />
      );

      expect(screen.getByTestId('react-flow')).toBeInTheDocument();

      // Test node interaction
      const node = screen.getByTestId('flow-node-1');
      fireEvent.click(node);

      expect(mockCallbacks.onNodeClick).toHaveBeenCalled();
    });

    it('should integrate VulnerabilityHeatmap with cell selection', () => {
      const mockCallbacks = {
        onCellClick: jest.fn(),
        onExport: jest.fn(),
        onRefresh: jest.fn(),
      };

      renderWithI18n(
        <VulnerabilityHeatmap
          data={mockHeatmapData}
          {...mockCallbacks}
        />
      );

      expect(screen.getByTestId('heatmap-chart')).toBeInTheDocument();
    });
  });

  describe('Performance Integration', () => {
    it('should handle large datasets efficiently', () => {
      const largeRiskData = Array.from({ length: 100 }, (_, i) => ({
        severity: `風險${i}`,
        count: Math.floor(Math.random() * 50),
        color: '#1890ff',
      }));

      const startTime = performance.now();

      renderWithI18n(
        <DashboardVisualization
          riskData={largeRiskData}
        />
      );

      const endTime = performance.now();
      const renderTime = endTime - startTime;

      expect(renderTime).toBeLessThan(1000); // Should render within 1 second
      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
    });

    it('should handle frequent data updates without performance issues', async () => {
      const mockRefresh = jest.fn();
      let updateCount = 0;

      const { rerender } = renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          onRefreshData={mockRefresh}
        />
      );

      // Simulate frequent updates
      const updateInterval = setInterval(() => {
        updateCount++;
        const updatedData = mockRiskData.map(item => ({
          ...item,
          count: item.count + updateCount,
        }));

        rerender(
          <I18nextProvider i18n={i18n}>
            <DashboardVisualization
              riskData={updatedData}
              onRefreshData={mockRefresh}
            />
          </I18nextProvider>
        );

        if (updateCount >= 10) {
          clearInterval(updateInterval);
        }
      }, 100);

      await waitFor(() => {
        expect(updateCount).toBe(10);
      });

      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
    });
  });

  describe('Error Handling Integration', () => {
    it('should handle chart rendering errors gracefully', () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      // Pass invalid data to test error handling
      renderWithI18n(
        <DashboardVisualization
          riskData={null as any}
          trendData={undefined}
        />
      );

      // Should still render main component
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();

      consoleSpy.mockRestore();
    });

    it('should handle callback errors without crashing', async () => {
      const errorCallback = jest.fn(() => {
        throw new Error('Test error');
      });

      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          onRefreshData={errorCallback}
        />
      );

      // Trigger the error callback
      const refreshButton = screen.getByText('重新整理');
      fireEvent.click(refreshButton);

      // Component should still be functional
      expect(screen.getByText('視覺化分析儀表板')).toBeInTheDocument();

      consoleSpy.mockRestore();
    });
  });

  describe('Accessibility Integration', () => {
    it('should maintain accessibility across all chart components', () => {
      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
        />
      );

      // Check for proper heading structure
      const headings = screen.getAllByRole('heading');
      expect(headings.length).toBeGreaterThan(0);

      // Check for accessible buttons
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);

      // All buttons should be focusable
      buttons.forEach(button => {
        expect(button).not.toHaveAttribute('tabindex', '-1');
      });
    });

    it('should support keyboard navigation across charts', () => {
      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
        />
      );

      const buttons = screen.getAllByRole('button');
      
      // Test keyboard navigation
      buttons[0].focus();
      expect(document.activeElement).toBe(buttons[0]);

      // Tab to next element
      fireEvent.keyDown(buttons[0], { key: 'Tab' });
    });
  });

  describe('Responsive Integration', () => {
    it('should adapt all charts for mobile layout', () => {
      // Mock mobile viewport
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 375,
      });

      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
          trendData={mockTrendData}
          heatmapData={mockHeatmapData}
          attackPathData={mockAttackPathData}
        />
      );

      // All charts should still render
      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
      expect(screen.getByTestId('line-chart')).toBeInTheDocument();
      expect(screen.getByTestId('heatmap-chart')).toBeInTheDocument();
    });

    it('should handle window resize events', () => {
      renderWithI18n(
        <DashboardVisualization
          riskData={mockRiskData}
        />
      );

      // Simulate window resize
      act(() => {
        Object.defineProperty(window, 'innerWidth', {
          writable: true,
          configurable: true,
          value: 1200,
        });
        window.dispatchEvent(new Event('resize'));
      });

      expect(screen.getByTestId('pie-chart')).toBeInTheDocument();
    });
  });
});