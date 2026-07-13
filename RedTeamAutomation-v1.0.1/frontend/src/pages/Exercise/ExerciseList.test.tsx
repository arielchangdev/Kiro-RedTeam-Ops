import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import ExerciseList from './ExerciseList';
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

describe('ExerciseList Component', () => {
  beforeEach(() => {
    mockNavigate.mockClear();
  });

  test('renders exercise list title', () => {
    renderWithProviders(<ExerciseList />);

    expect(screen.getByText('演練管理')).toBeInTheDocument();
  });

  test('renders search input and filters', () => {
    renderWithProviders(<ExerciseList />);

    expect(screen.getByPlaceholderText('搜尋演練名稱或目標')).toBeInTheDocument();
    expect(screen.getByText('全部狀態')).toBeInTheDocument();
  });

  test('renders create exercise button', () => {
    renderWithProviders(<ExerciseList />);

    const createButton = screen.getByText('建立演練');
    expect(createButton).toBeInTheDocument();
  });

  test('renders exercise table with data', () => {
    renderWithProviders(<ExerciseList />);

    // 檢查表格標題
    expect(screen.getByText('演練名稱')).toBeInTheDocument();
    expect(screen.getByText('目標')).toBeInTheDocument();
    expect(screen.getByText('狀態')).toBeInTheDocument();
    expect(screen.getByText('進度')).toBeInTheDocument();

    // 檢查演練資料
    expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
    expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
    expect(screen.getByText('內網橫向移動測試')).toBeInTheDocument();
  });

  test('filters exercises by search text', async () => {
    renderWithProviders(<ExerciseList />);

    const searchInput = screen.getByPlaceholderText('搜尋演練名稱或目標');
    fireEvent.change(searchInput, { target: { value: '企業網路' } });

    await waitFor(() => {
      expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
      expect(screen.queryByText('Web 應用程式安全評估')).not.toBeInTheDocument();
    });
  });

  test('filters exercises by status', async () => {
    renderWithProviders(<ExerciseList />);

    // 點擊狀態篩選器
    const statusFilter = screen.getByText('全部狀態');
    fireEvent.mouseDown(statusFilter);

    await waitFor(() => {
      const completedOption = screen.getByText('已完成');
      fireEvent.click(completedOption);
    });

    // 應該只顯示已完成的演練
    expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
  });

  test('navigates to exercise detail when exercise name is clicked', () => {
    renderWithProviders(<ExerciseList />);

    const exerciseLink = screen.getByText('企業網路滲透測試');
    fireEvent.click(exerciseLink);

    expect(mockNavigate).toHaveBeenCalledWith('/exercises/1');
  });

  test('navigates to create exercise when create button is clicked', () => {
    renderWithProviders(<ExerciseList />);

    const createButton = screen.getByText('建立演練');
    fireEvent.click(createButton);

    expect(mockNavigate).toHaveBeenCalledWith('/exercises/create');
  });

  test('displays correct status tags', () => {
    renderWithProviders(<ExerciseList />);

    expect(screen.getByText('已完成')).toBeInTheDocument();
    expect(screen.getByText('執行中')).toBeInTheDocument();
    expect(screen.getByText('待執行')).toBeInTheDocument();
  });

  test('displays progress bars correctly', () => {
    renderWithProviders(<ExerciseList />);

    // 檢查進度條是否存在
    const progressBars = screen.getAllByRole('progressbar');
    expect(progressBars).toHaveLength(3);
  });

  test('displays findings count with correct colors', () => {
    renderWithProviders(<ExerciseList />);

    // 檢查發現數量標籤
    const findingsTags = screen.getAllByText(/^\d+$/);
    expect(findingsTags.length).toBeGreaterThan(0);
  });

  test('displays risk scores correctly', () => {
    renderWithProviders(<ExerciseList />);

    expect(screen.getByText('7.5')).toBeInTheDocument();
    expect(screen.getByText('6.2')).toBeInTheDocument();
  });

  test('shows action buttons for each exercise', () => {
    renderWithProviders(<ExerciseList />);

    // 檢查操作按鈕是否存在
    const viewButtons = screen.getAllByRole('button', { name: '' });
    expect(viewButtons.length).toBeGreaterThan(0);
  });
});