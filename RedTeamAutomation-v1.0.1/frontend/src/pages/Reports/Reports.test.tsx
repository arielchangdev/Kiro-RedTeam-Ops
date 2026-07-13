import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import Reports from './Reports';
import '../../i18n/config';

const renderWithProviders = (component: React.ReactElement) => {
  return render(
    <ConfigProvider locale={zhTW}>
      {component}
    </ConfigProvider>
  );
};

// Mock message from antd
jest.mock('antd', () => ({
  ...jest.requireActual('antd'),
  message: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

describe('Reports Component', () => {
  test('renders reports title', () => {
    renderWithProviders(<Reports />);

    expect(screen.getByText('報告中心')).toBeInTheDocument();
  });

  test('renders filter controls', () => {
    renderWithProviders(<Reports />);

    expect(screen.getByText('全部類型')).toBeInTheDocument();
    expect(screen.getByText('全部格式')).toBeInTheDocument();
  });

  test('renders generate report button', () => {
    renderWithProviders(<Reports />);

    const generateButton = screen.getByText('生成報告');
    expect(generateButton).toBeInTheDocument();
  });

  test('renders reports table with data', () => {
    renderWithProviders(<Reports />);

    // 檢查表格標題
    expect(screen.getByText('報告名稱')).toBeInTheDocument();
    expect(screen.getByText('報告類型')).toBeInTheDocument();
    expect(screen.getByText('格式')).toBeInTheDocument();
    expect(screen.getByText('關聯演練')).toBeInTheDocument();

    // 檢查報告資料
    expect(screen.getByText('企業網路滲透測試 - 執行摘要報告')).toBeInTheDocument();
    expect(screen.getByText('企業網路滲透測試 - 技術詳細報告')).toBeInTheDocument();
  });

  test('displays report types with correct tags', () => {
    renderWithProviders(<Reports />);

    expect(screen.getByText('執行摘要報告')).toBeInTheDocument();
    expect(screen.getByText('技術詳細報告')).toBeInTheDocument();
    expect(screen.getByText('綜合報告')).toBeInTheDocument();
  });

  test('displays report formats correctly', () => {
    renderWithProviders(<Reports />);

    const pdfTags = screen.getAllByText('PDF');
    const htmlTags = screen.getAllByText('HTML');
    
    expect(pdfTags.length).toBeGreaterThan(0);
    expect(htmlTags.length).toBeGreaterThan(0);
  });

  test('displays report status correctly', () => {
    renderWithProviders(<Reports />);

    expect(screen.getAllByText('已完成')).toHaveLength(2);
    expect(screen.getByText('生成中')).toBeInTheDocument();
  });

  test('opens generate report modal when button is clicked', async () => {
    renderWithProviders(<Reports />);

    const generateButton = screen.getByText('生成報告');
    fireEvent.click(generateButton);

    await waitFor(() => {
      expect(screen.getByText('選擇演練')).toBeInTheDocument();
      expect(screen.getByText('報告類型')).toBeInTheDocument();
      expect(screen.getByText('報告格式')).toBeInTheDocument();
    });
  });

  test('shows download buttons for ready reports', () => {
    renderWithProviders(<Reports />);

    const downloadButtons = screen.getAllByText('下載');
    expect(downloadButtons.length).toBeGreaterThan(0);
  });

  test('disables download button for generating reports', () => {
    renderWithProviders(<Reports />);

    const downloadButtons = screen.getAllByText('下載');
    // 檢查是否有被禁用的下載按鈕（生成中的報告）
    const disabledButton = downloadButtons.find(button => 
      (button as HTMLButtonElement).disabled
    );
    expect(disabledButton).toBeDefined();
  });

  test('filters reports by type', async () => {
    renderWithProviders(<Reports />);

    // 點擊類型篩選器
    const typeFilter = screen.getByText('全部類型');
    fireEvent.mouseDown(typeFilter);

    await waitFor(() => {
      const executiveOption = screen.getByText('執行摘要');
      fireEvent.click(executiveOption);
    });

    // 應該篩選出執行摘要報告
    expect(screen.getByText('企業網路滲透測試 - 執行摘要報告')).toBeInTheDocument();
  });

  test('shows file sizes correctly', () => {
    renderWithProviders(<Reports />);

    expect(screen.getByText('2.5 MB')).toBeInTheDocument();
    expect(screen.getByText('8.7 MB')).toBeInTheDocument();
    expect(screen.getByText('1.2 MB')).toBeInTheDocument();
  });

  test('displays creation dates', () => {
    renderWithProviders(<Reports />);

    expect(screen.getByText('2024-01-16 10:30:00')).toBeInTheDocument();
    expect(screen.getByText('2024-01-16 10:35:00')).toBeInTheDocument();
    expect(screen.getByText('2024-01-15 16:20:00')).toBeInTheDocument();
  });
});