import React from 'react';
import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import App from './App';
import './i18n/config';

describe('Integration Tests', () => {
  test('renders complete application with Chinese locale', () => {
    render(
      <BrowserRouter>
        <ConfigProvider locale={zhTW}>
          <App />
        </ConfigProvider>
      </BrowserRouter>
    );

    // 檢查是否正確載入繁體中文內容
    expect(screen.getByText('紅隊演練自動化程式')).toBeInTheDocument();
    expect(screen.getByText('儀表板')).toBeInTheDocument();
    expect(screen.getByText('演練管理')).toBeInTheDocument();
    expect(screen.getByText('報告中心')).toBeInTheDocument();
  });

  test('application structure is correct', () => {
    const { container } = render(
      <BrowserRouter>
        <ConfigProvider locale={zhTW}>
          <App />
        </ConfigProvider>
      </BrowserRouter>
    );

    // 檢查應用程式結構
    expect(container.querySelector('.App')).toHaveClass('zh-tw');
    expect(container.querySelector('.ant-layout')).toBeInTheDocument();
  });

  test('i18n is properly configured', () => {
    render(
      <BrowserRouter>
        <ConfigProvider locale={zhTW}>
          <App />
        </ConfigProvider>
      </BrowserRouter>
    );

    // 檢查國際化是否正常工作
    expect(screen.getByText('網路安全評估工具')).toBeInTheDocument();
    expect(screen.getByText('總演練數')).toBeInTheDocument();
    expect(screen.getByText('進行中演練')).toBeInTheDocument();
  });
});