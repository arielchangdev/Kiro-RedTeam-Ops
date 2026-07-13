import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import Dashboard from './Dashboard';
import '../../i18n/config';

// Mock react-router-dom
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
}));

const renderWithProviders = (component: React.ReactElement) => {
  return render(
    <BrowserRouter>
      <ConfigProvider locale={zhTW}>
        {component}
      </ConfigProvider>
    </BrowserRouter>
  );
};

describe('Dashboard Component', () => {
  beforeEach(() => {
    mockNavigate.mockClear();
  });

  test('renders dashboard title and subtitle', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('紅隊演練自動化程式')).toBeInTheDocument();
    expect(screen.getByText('網路安全評估工具')).toBeInTheDocument();
  });

  test('renders statistics cards', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('總演練數')).toBeInTheDocument();
    expect(screen.getByText('進行中演練')).toBeInTheDocument();
    expect(screen.getByText('已完成演練')).toBeInTheDocument();
    expect(screen.getByText('嚴重發現')).toBeInTheDocument();
  });

  test('displays correct statistics values', () => {
    renderWithProviders(<Dashboard />);

    // 檢查統計數值是否正確顯示
    expect(screen.getByText('25')).toBeInTheDocument(); // 總演練數
    expect(screen.getByText('3')).toBeInTheDocument();  // 進行中演練
    expect(screen.getByText('20')).toBeInTheDocument(); // 已完成演練
    expect(screen.getByText('8')).toBeInTheDocument();  // 嚴重發現
  });

  test('renders recent activity section', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('最近活動')).toBeInTheDocument();
    expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
    expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
    expect(screen.getByText('內網橫向移動測試')).toBeInTheDocument();
  });

  test('renders quick actions section', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('快速操作')).toBeInTheDocument();
    expect(screen.getByText('建立新演練')).toBeInTheDocument();
    expect(screen.getByText('檢視報告')).toBeInTheDocument();
  });

  test('navigates to exercises when create exercise button is clicked', () => {
    renderWithProviders(<Dashboard />);

    const createButton = screen.getByText('建立新演練');
    fireEvent.click(createButton);

    expect(mockNavigate).toHaveBeenCalledWith('/exercises/create');
  });

  test('navigates to reports when view reports button is clicked', () => {
    renderWithProviders(<Dashboard />);

    const reportsButton = screen.getByText('檢視報告');
    fireEvent.click(reportsButton);

    expect(mockNavigate).toHaveBeenCalledWith('/reports');
  });

  test('navigates to exercises list when view all link is clicked', () => {
    renderWithProviders(<Dashboard />);

    const viewAllLink = screen.getByText('檢視全部');
    fireEvent.click(viewAllLink);

    expect(mockNavigate).toHaveBeenCalledWith('/exercises');
  });

  test('displays activity status tags correctly', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('已完成')).toBeInTheDocument();
    expect(screen.getByText('執行中')).toBeInTheDocument();
    expect(screen.getByText('待執行')).toBeInTheDocument();
  });

  test('displays findings count for each activity', () => {
    renderWithProviders(<Dashboard />);

    expect(screen.getByText('5 個發現')).toBeInTheDocument();
    expect(screen.getByText('2 個發現')).toBeInTheDocument();
    expect(screen.getByText('0 個發現')).toBeInTheDocument();
  });
});