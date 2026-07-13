import React from 'react';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import ExerciseCreate from './ExerciseCreate';
import ExerciseMonitor from './ExerciseMonitor';
import ExerciseList from './ExerciseList';
import '../../i18n/config';

// Mock react-router-dom hooks
const mockNavigate = jest.fn();
jest.mock('react-router-dom', () => ({
  ...jest.requireActual('react-router-dom'),
  useNavigate: () => mockNavigate,
  useParams: () => ({ id: '1' }),
}));

// Mock antd message and notification
jest.mock('antd', () => ({
  ...jest.requireActual('antd'),
  message: {
    success: jest.fn(),
    error: jest.fn(),
  },
  notification: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

const renderWithRouter = (component: React.ReactElement, initialEntries = ['/']) => {
  return render(
    <MemoryRouter initialEntries={initialEntries}>
      <ConfigProvider locale={zhTW}>
        {component}
      </ConfigProvider>
    </MemoryRouter>
  );
};

describe('Exercise Management Integration Tests', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  describe('ExerciseCreate Component', () => {
    test('renders exercise creation form with all steps', () => {
      renderWithRouter(<ExerciseCreate />);

      // 檢查標題和描述
      expect(screen.getByText('建立新的紅隊演練，請依照步驟完成設定')).toBeInTheDocument();
      
      // 檢查步驟導航
      expect(screen.getByText('基本設定')).toBeInTheDocument();
      expect(screen.getByText('目標設定')).toBeInTheDocument();
      expect(screen.getByText('執行設定')).toBeInTheDocument();
      
      // 檢查基本設定表單欄位
      expect(screen.getByLabelText('演練名稱')).toBeInTheDocument();
      expect(screen.getByLabelText('演練描述')).toBeInTheDocument();
      expect(screen.getByLabelText('測試範圍')).toBeInTheDocument();
      expect(screen.getByLabelText('執行階段')).toBeInTheDocument();
    });

    test('validates required fields in basic configuration', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseCreate />);

      // 嘗試不填寫必填欄位就進入下一步
      const nextButton = screen.getByText('下一步');
      await user.click(nextButton);

      // 檢查驗證錯誤訊息
      await waitFor(() => {
        expect(screen.getByText('請輸入演練名稱')).toBeInTheDocument();
        expect(screen.getByText('請輸入演練描述')).toBeInTheDocument();
      });
    });

    test('progresses through all steps with valid data', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseCreate />);

      // 步驟 1: 基本設定
      await user.type(screen.getByLabelText('演練名稱'), '測試演練');
      await user.type(screen.getByLabelText('演練描述'), '這是一個測試演練的描述');
      
      // 選擇測試範圍
      const externalRadio = screen.getByLabelText('外部測試');
      await user.click(externalRadio);
      
      // 選擇執行階段
      const reconCheckbox = screen.getByLabelText('偵察');
      await user.click(reconCheckbox);
      
      // 進入下一步
      await user.click(screen.getByText('下一步'));

      // 步驟 2: 目標設定
      await waitFor(() => {
        expect(screen.getByText('目標設定')).toBeInTheDocument();
        expect(screen.getByLabelText('目標域名')).toBeInTheDocument();
      });

      await user.type(screen.getByLabelText('目標域名'), 'example.com');
      
      // 新增 IP 範圍
      const addIpButton = screen.getByText('新增 IP 範圍');
      await user.click(addIpButton);
      
      const ipRangeInput = screen.getByPlaceholderText('192.168.1.0/24 或 10.0.0.1-10.0.0.100');
      await user.type(ipRangeInput, '192.168.1.0/24');

      // 進入下一步
      await user.click(screen.getByText('下一步'));

      // 步驟 3: 執行設定
      await waitFor(() => {
        expect(screen.getByText('執行設定')).toBeInTheDocument();
        expect(screen.getByLabelText('最大執行時間 (小時)')).toBeInTheDocument();
      });

      // 設定執行時間
      const durationInput = screen.getByLabelText('最大執行時間 (小時)');
      await user.clear(durationInput);
      await user.type(durationInput, '12');

      // 新增通知信箱
      const addEmailButton = screen.getByText('新增通知信箱');
      await user.click(addEmailButton);
      
      const emailInput = screen.getByPlaceholderText('admin@example.com');
      await user.type(emailInput, 'test@example.com');

      // 提交表單
      const submitButton = screen.getByText('建立演練');
      await user.click(submitButton);

      // 檢查是否呼叫導航
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/exercises');
      });
    });

    test('handles form cancellation', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseCreate />);

      const cancelButton = screen.getByText('取消');
      await user.click(cancelButton);

      expect(mockNavigate).toHaveBeenCalledWith('/exercises');
    });

    test('validates domain format in target configuration', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseCreate />);

      // 填寫基本設定並進入目標設定
      await user.type(screen.getByLabelText('演練名稱'), '測試演練');
      await user.type(screen.getByLabelText('演練描述'), '測試描述');
      await user.click(screen.getByLabelText('外部測試'));
      await user.click(screen.getByLabelText('偵察'));
      await user.click(screen.getByText('下一步'));

      // 輸入無效域名
      await waitFor(() => {
        const domainInput = screen.getByLabelText('目標域名');
        user.type(domainInput, 'invalid-domain');
      });

      await user.click(screen.getByText('下一步'));

      // 檢查驗證錯誤
      await waitFor(() => {
        expect(screen.getByText('請輸入有效的域名')).toBeInTheDocument();
      });
    });
  });

  describe('ExerciseMonitor Component', () => {
    test('renders exercise monitoring interface', async () => {
      renderWithRouter(<ExerciseMonitor />);

      // 等待載入完成
      await waitFor(() => {
        expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
      });

      // 檢查監控介面元素
      expect(screen.getByText('演練監控 - 即時狀態追蹤')).toBeInTheDocument();
      expect(screen.getByText('整體進度')).toBeInTheDocument();
      expect(screen.getByText('階段進度')).toBeInTheDocument();
      expect(screen.getByText('即時日誌')).toBeInTheDocument();
      expect(screen.getByText('統計資訊')).toBeInTheDocument();
      expect(screen.getByText('最新發現')).toBeInTheDocument();
    });

    test('displays exercise status and controls', async () => {
      renderWithRouter(<ExerciseMonitor />);

      await waitFor(() => {
        expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
      });

      // 檢查狀態顯示
      expect(screen.getByText(/狀態:/)).toBeInTheDocument();
      expect(screen.getByText(/當前階段:/)).toBeInTheDocument();
      expect(screen.getByText(/已執行時間:/)).toBeInTheDocument();

      // 檢查控制按鈕
      expect(screen.getByText('停止自動更新')).toBeInTheDocument();
      expect(screen.getByText('暫停')).toBeInTheDocument();
      expect(screen.getByText('停止')).toBeInTheDocument();
    });

    test('shows phase progress with timeline', async () => {
      renderWithRouter(<ExerciseMonitor />);

      await waitFor(() => {
        expect(screen.getByText('階段進度')).toBeInTheDocument();
      });

      // 檢查階段顯示
      expect(screen.getByText('偵察')).toBeInTheDocument();
      expect(screen.getByText('漏洞掃描')).toBeInTheDocument();
      expect(screen.getByText('滲透測試')).toBeInTheDocument();
      expect(screen.getByText('持久化')).toBeInTheDocument();
      expect(screen.getByText('資料外洩')).toBeInTheDocument();
    });

    test('displays real-time logs and findings', async () => {
      renderWithRouter(<ExerciseMonitor />);

      await waitFor(() => {
        expect(screen.getByText('即時日誌')).toBeInTheDocument();
      });

      // 檢查日誌條目
      expect(screen.getByText('發現嚴重漏洞：SQL 注入')).toBeInTheDocument();
      expect(screen.getByText('開始掃描 Web 應用程式漏洞')).toBeInTheDocument();

      // 檢查發現列表
      expect(screen.getByText('最新發現')).toBeInTheDocument();
      expect(screen.getByText('SQL 注入漏洞')).toBeInTheDocument();
      expect(screen.getByText('弱密碼')).toBeInTheDocument();
    });

    test('handles control actions with confirmation', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseMonitor />);

      await waitFor(() => {
        expect(screen.getByText('暫停')).toBeInTheDocument();
      });

      // 點擊暫停按鈕
      await user.click(screen.getByText('暫停'));

      // 檢查確認對話框
      await waitFor(() => {
        expect(screen.getByText('確認暫停演練？')).toBeInTheDocument();
      });
    });

    test('toggles auto-refresh functionality', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseMonitor />);

      await waitFor(() => {
        expect(screen.getByText('停止自動更新')).toBeInTheDocument();
      });

      // 切換自動更新
      await user.click(screen.getByText('停止自動更新'));
      expect(screen.getByText('開始自動更新')).toBeInTheDocument();

      await user.click(screen.getByText('開始自動更新'));
      expect(screen.getByText('停止自動更新')).toBeInTheDocument();
    });
  });

  describe('ExerciseList Component', () => {
    test('renders exercise list with data', () => {
      renderWithRouter(<ExerciseList />);

      // 檢查列表標題和控制項
      expect(screen.getByPlaceholderText('搜尋演練名稱或目標')).toBeInTheDocument();
      expect(screen.getByText('全部狀態')).toBeInTheDocument();
      expect(screen.getByText('建立演練')).toBeInTheDocument();

      // 檢查表格標題
      expect(screen.getByText('演練名稱')).toBeInTheDocument();
      expect(screen.getByText('目標')).toBeInTheDocument();
      expect(screen.getByText('狀態')).toBeInTheDocument();
      expect(screen.getByText('進度')).toBeInTheDocument();
      expect(screen.getByText('發現數量')).toBeInTheDocument();
      expect(screen.getByText('風險評分')).toBeInTheDocument();

      // 檢查演練資料
      expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
      expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
      expect(screen.getByText('內網橫向移動測試')).toBeInTheDocument();
    });

    test('filters exercises by search text', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseList />);

      const searchInput = screen.getByPlaceholderText('搜尋演練名稱或目標');
      await user.type(searchInput, 'Web');

      // 檢查過濾結果
      expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
      expect(screen.queryByText('企業網路滲透測試')).not.toBeInTheDocument();
    });

    test('filters exercises by status', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseList />);

      // 選擇狀態過濾器
      const statusSelect = screen.getByDisplayValue('全部狀態');
      await user.click(statusSelect);
      
      const runningOption = screen.getByText('執行中');
      await user.click(runningOption);

      // 檢查過濾結果
      expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
      expect(screen.queryByText('企業網路滲透測試')).not.toBeInTheDocument();
    });

    test('navigates to create exercise page', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseList />);

      const createButton = screen.getByText('建立演練');
      await user.click(createButton);

      expect(mockNavigate).toHaveBeenCalledWith('/exercises/create');
    });

    test('navigates to exercise details', async () => {
      const user = userEvent.setup();
      renderWithRouter(<ExerciseList />);

      const exerciseLink = screen.getByText('企業網路滲透測試');
      await user.click(exerciseLink);

      expect(mockNavigate).toHaveBeenCalledWith('/exercises/1');
    });

    test('shows exercise actions based on status', () => {
      renderWithRouter(<ExerciseList />);

      // 檢查不同狀態的演練顯示不同操作
      const table = screen.getByRole('table');
      
      // 待執行的演練應該有開始執行按鈕
      const pendingRow = within(table).getByText('內網橫向移動測試').closest('tr');
      expect(within(pendingRow!).getByRole('button', { name: /開始執行/ })).toBeInTheDocument();

      // 已完成的演練不應該有開始執行按鈕
      const completedRow = within(table).getByText('企業網路滲透測試').closest('tr');
      expect(within(completedRow!).queryByRole('button', { name: /開始執行/ })).not.toBeInTheDocument();
    });
  });

  describe('Exercise Management Workflow Integration', () => {
    test('complete workflow from creation to monitoring', async () => {
      const user = userEvent.setup();
      
      // 1. 從列表頁面開始
      renderWithRouter(<ExerciseList />);
      
      // 2. 點擊建立演練
      await user.click(screen.getByText('建立演練'));
      expect(mockNavigate).toHaveBeenCalledWith('/exercises/create');

      // 3. 模擬建立演練流程
      renderWithRouter(<ExerciseCreate />);
      
      // 填寫表單並提交
      await user.type(screen.getByLabelText('演練名稱'), '整合測試演練');
      await user.type(screen.getByLabelText('演練描述'), '整合測試描述');
      await user.click(screen.getByLabelText('外部測試'));
      await user.click(screen.getByLabelText('偵察'));
      await user.click(screen.getByText('下一步'));

      // 目標設定
      await waitFor(() => {
        user.type(screen.getByLabelText('目標域名'), 'test.example.com');
      });
      await user.click(screen.getByText('下一步'));

      // 執行設定
      await waitFor(() => {
        const durationInput = screen.getByLabelText('最大執行時間 (小時)');
        user.clear(durationInput);
        user.type(durationInput, '8');
      });
      await user.click(screen.getByText('建立演練'));

      // 4. 驗證導航到列表頁面
      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/exercises');
      });

      // 5. 模擬進入監控頁面
      renderWithRouter(<ExerciseMonitor />);
      
      await waitFor(() => {
        expect(screen.getByText('演練監控 - 即時狀態追蹤')).toBeInTheDocument();
      });
    });

    test('handles error states gracefully', async () => {
      // 測試無效演練 ID 的情況
      jest.doMock('react-router-dom', () => ({
        ...jest.requireActual('react-router-dom'),
        useParams: () => ({ id: 'invalid-id' }),
      }));

      renderWithRouter(<ExerciseMonitor />);

      // 應該顯示錯誤訊息
      await waitFor(() => {
        expect(screen.getByText('演練不存在')).toBeInTheDocument();
        expect(screen.getByText('找不到指定的演練，請檢查演練 ID 是否正確。')).toBeInTheDocument();
      });
    });

    test('maintains state consistency across components', async () => {
      const user = userEvent.setup();
      
      // 在列表中檢查演練狀態
      renderWithRouter(<ExerciseList />);
      expect(screen.getByText('Web 應用程式安全評估')).toBeInTheDocument();
      
      // 進入監控頁面
      await user.click(screen.getByText('Web 應用程式安全評估'));
      expect(mockNavigate).toHaveBeenCalledWith('/exercises/2');

      // 在監控頁面檢查相同演練的詳細資訊
      renderWithRouter(<ExerciseMonitor />);
      
      await waitFor(() => {
        expect(screen.getByText('企業網路滲透測試')).toBeInTheDocument();
        expect(screen.getByText(/狀態:.*執行中/)).toBeInTheDocument();
      });
    });
  });
});