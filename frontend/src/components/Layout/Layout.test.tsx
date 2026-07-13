import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import Layout from './Layout';
import '../../i18n/config';

// Mock react-router-dom
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
  useLocation: () => ({ pathname: '/' }),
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

describe('Layout Component', () => {
  beforeEach(() => {
    mockNavigate.mockClear();
  });

  test('renders layout with navigation menu', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    // 檢查是否渲染了主要導航項目
    expect(screen.getByText('儀表板')).toBeInTheDocument();
    expect(screen.getByText('演練管理')).toBeInTheDocument();
    expect(screen.getByText('報告中心')).toBeInTheDocument();
    expect(screen.getByText('系統設定')).toBeInTheDocument();
  });

  test('renders children content', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    expect(screen.getByText('Test Content')).toBeInTheDocument();
  });

  test('renders header with title', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    expect(screen.getByText('紅隊演練自動化程式')).toBeInTheDocument();
  });

  test('toggles sidebar collapse', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    // 找到折疊按鈕並點擊
    const collapseButton = screen.getByRole('button', { name: /fold|unfold/i });
    fireEvent.click(collapseButton);

    // 檢查側邊欄是否變為折疊狀態
    expect(screen.getByText('紅隊')).toBeInTheDocument();
  });

  test('navigates when menu item is clicked', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    // 點擊演練管理選單項目
    const exerciseMenuItem = screen.getByText('演練管理');
    fireEvent.click(exerciseMenuItem);

    expect(mockNavigate).toHaveBeenCalledWith('/exercises');
  });

  test('renders user avatar and dropdown', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    // 檢查使用者頭像是否存在
    const avatar = screen.getByRole('img');
    expect(avatar).toBeInTheDocument();
  });

  test('displays correct brand text when collapsed and expanded', () => {
    renderWithProviders(
      <Layout>
        <div>Test Content</div>
      </Layout>
    );

    // 初始狀態應該顯示完整品牌名稱
    expect(screen.getByText('紅隊演練')).toBeInTheDocument();

    // 點擊折疊按鈕
    const collapseButton = screen.getByRole('button', { name: /fold|unfold/i });
    fireEvent.click(collapseButton);

    // 折疊後應該顯示簡短品牌名稱
    expect(screen.getByText('紅隊')).toBeInTheDocument();
  });
});