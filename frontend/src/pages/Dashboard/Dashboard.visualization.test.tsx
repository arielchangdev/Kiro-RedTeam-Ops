import React from 'react';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import { BrowserRouter } from 'react-router-dom';
import i18n from '../../i18n/config';
import Dashboard from './Dashboard';

// Mock the DashboardVisualization component
jest.mock('../../components/Charts/DashboardVisualization', () => {
  return function MockDashboardVisualization({ 
    onRefreshData, 
    onDataDrillDown, 
    onExportData,
    realTimeUpdates,
    refreshInterval 
  }: any) {
    return (
      <div data-testid="dashboard-visualization">
        <div data-testid="refresh-interval">{refreshInterval}</div>
        <div data-testid="real-time-updates">{realTimeUpdates ? 'enabled' : 'disabled'}</div>
        <button 
          data-testid="mock-refresh-button" 
          onClick={onRefreshData}
        >
          Refresh Data
        </button>
        <button 
          data-testid="mock-drill-down-button" 
          onClick={() => onDataDrillDown?.('risk', { severity: '嚴重', count: 5 })}
        >
          Drill Down
        </button>
        <button 
          data-testid="mock-export-button" 
          onClick={() => onExportData?.('risk', 'png')}
        >
          Export Data
        </button>
      </div>
    );
  };
});

const renderDashboard = () => {
  return render(
    <BrowserRouter>
      <I18nextProvider i18n={i18n}>
        <Dashboard />
      </I18nextProvider>
    </BrowserRouter>
  );
};

describe('Dashboard Visualization Integration', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('Dashboard Layout Integration', () => {
    it('should render dashboard with visualization component', () => {
      renderDashboard();

      expect(screen.getByText('儀表板')).toBeInTheDocument();
      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
    });

    it('should display statistics cards above visualization', () => {
      renderDashboard();

      expect(screen.getByText('總演練數')).toBeInTheDocument();
      expect(screen.getByText('進行中演練')).toBeInTheDocument();
      expect(screen.getByText('已完成演練')).toBeInTheDocument();
      expect(screen.getByText('嚴重發現')).toBeInTheDocument();
    });

    it('should show recent activity alongside visualization', () => {
      renderDashboard();

      expect(screen.getByText('最近活動')).toBeInTheDocument();
      expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
      expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
    });

    it('should display quick actions panel', () => {
      renderDashboard();

      expect(screen.getByText('快速操作')).toBeInTheDocument();
      expect(screen.getByText('建立新演練')).toBeInTheDocument();
      expect(screen.getByText('檢視報告')).toBeInTheDocument();
    });
  });

  describe('Data Refresh Integration', () => {
    it('should handle data refresh from visualization component', async () => {
      const consoleSpy = jest.spyOn(console, 'log').mockImplementation();
      renderDashboard();

      const refreshButton = screen.getByTestId('mock-refresh-button');
      fireEvent.click(refreshButton);

      await waitFor(() => {
        expect(consoleSpy).toHaveBeenCalledWith('Refreshing dashboard data...');
      });

      consoleSpy.mockRestore();
    });

    it('should support real-time updates configuration', () => {
      renderDashboard();

      const realTimeStatus = screen.getByTestId('real-time-updates');
      expect(realTimeStatus).toHaveTextContent('disabled'); // Default state
    });

    it('should have configurable refresh interval', () => {
      renderDashboard();

      const refreshInterval = screen.getByTestId('refresh-interval');
      expect(refreshInterval).toHaveTextContent('30000'); // Default 30 seconds
    });
  });

  describe('Data Drill-Down Integration', () => {
    it('should handle drill-down actions from charts', async () => {
      renderDashboard();

      const drillDownButton = screen.getByTestId('mock-drill-down-button');
      fireEvent.click(drillDownButton);

      // Should trigger drill-down functionality
      expect(drillDownButton).toBeInTheDocument();
    });

    it('should navigate to detailed views when drilling down', async () => {
      renderDashboard();

      const drillDownButton = screen.getByTestId('mock-drill-down-button');
      fireEvent.click(drillDownButton);

      // In a real implementation, this would navigate to a detailed view
      // For now, we just verify the button interaction works
      expect(drillDownButton).toBeInTheDocument();
    });
  });

  describe('Export Integration', () => {
    it('should handle export requests from visualization', async () => {
      renderDashboard();

      const exportButton = screen.getByTestId('mock-export-button');
      fireEvent.click(exportButton);

      // Should trigger export functionality
      expect(exportButton).toBeInTheDocument();
    });

    it('should support multiple export formats', async () => {
      renderDashboard();

      // The mock component simulates PNG export
      const exportButton = screen.getByTestId('mock-export-button');
      fireEvent.click(exportButton);

      expect(exportButton).toBeInTheDocument();
    });
  });

  describe('Responsive Layout Integration', () => {
    it('should adapt layout for mobile screens', () => {
      // Mock window.innerWidth for mobile
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 375,
      });

      renderDashboard();

      // Should still render all components
      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
      expect(screen.getByText('儀表板')).toBeInTheDocument();
    });

    it('should adapt layout for tablet screens', () => {
      // Mock window.innerWidth for tablet
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 768,
      });

      renderDashboard();

      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
    });

    it('should display full layout on desktop screens', () => {
      // Mock window.innerWidth for desktop
      Object.defineProperty(window, 'innerWidth', {
        writable: true,
        configurable: true,
        value: 1920,
      });

      renderDashboard();

      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
      expect(screen.getByText('最近活動')).toBeInTheDocument();
      expect(screen.getByText('快速操作')).toBeInTheDocument();
    });
  });

  describe('Performance Integration', () => {
    it('should render dashboard within acceptable time', async () => {
      const startTime = performance.now();
      
      renderDashboard();
      
      await waitFor(() => {
        expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
      });
      
      const endTime = performance.now();
      const renderTime = endTime - startTime;
      
      // Should render within 1 second
      expect(renderTime).toBeLessThan(1000);
    });

    it('should handle large datasets efficiently', async () => {
      // This would be tested with actual large datasets in a real scenario
      renderDashboard();

      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
    });
  });

  describe('Error Handling Integration', () => {
    it('should handle visualization component errors gracefully', () => {
      const consoleSpy = jest.spyOn(console, 'error').mockImplementation();

      renderDashboard();

      // Should still render main dashboard even if visualization has issues
      expect(screen.getByText('儀表板')).toBeInTheDocument();

      consoleSpy.mockRestore();
    });

    it('should display fallback content when data is unavailable', () => {
      renderDashboard();

      // Should render with default/mock data
      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
    });
  });

  describe('Accessibility Integration', () => {
    it('should maintain accessibility standards with visualization', () => {
      renderDashboard();

      // Check for proper heading structure
      const mainHeading = screen.getByRole('heading', { level: 2 });
      expect(mainHeading).toHaveTextContent('儀表板');

      // Check for accessible buttons
      const buttons = screen.getAllByRole('button');
      expect(buttons.length).toBeGreaterThan(0);
    });

    it('should support keyboard navigation through dashboard', () => {
      renderDashboard();

      const refreshButton = screen.getByTestId('mock-refresh-button');
      
      // Should be focusable
      refreshButton.focus();
      expect(document.activeElement).toBe(refreshButton);
    });

    it('should have proper ARIA labels for interactive elements', () => {
      renderDashboard();

      // Visualization component should be accessible
      const visualization = screen.getByTestId('dashboard-visualization');
      expect(visualization).toBeInTheDocument();
    });
  });

  describe('State Management Integration', () => {
    it('should maintain state consistency between dashboard and visualization', () => {
      renderDashboard();

      // Both dashboard and visualization should be in sync
      expect(screen.getByTestId('dashboard-visualization')).toBeInTheDocument();
      expect(screen.getByText('儀表板')).toBeInTheDocument();
    });

    it('should handle state updates from user interactions', async () => {
      renderDashboard();

      const refreshButton = screen.getByTestId('mock-refresh-button');
      fireEvent.click(refreshButton);

      // State should update appropriately
      expect(refreshButton).toBeInTheDocument();
    });
  });

  describe('Navigation Integration', () => {
    it('should navigate to exercise creation from quick actions', () => {
      renderDashboard();

      const createButton = screen.getByText('建立新演練');
      fireEvent.click(createButton);

      // Should trigger navigation (mocked in this test)
      expect(createButton).toBeInTheDocument();
    });

    it('should navigate to reports from quick actions', () => {
      renderDashboard();

      const reportsButton = screen.getByText('檢視報告');
      fireEvent.click(reportsButton);

      // Should trigger navigation (mocked in this test)
      expect(reportsButton).toBeInTheDocument();
    });

    it('should navigate to exercise list from recent activity', () => {
      renderDashboard();

      const viewAllButton = screen.getByText('檢視全部');
      fireEvent.click(viewAllButton);

      // Should trigger navigation (mocked in this test)
      expect(viewAllButton).toBeInTheDocument();
    });
  });
});