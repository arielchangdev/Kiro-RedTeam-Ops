import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhTW from 'antd/locale/zh_TW';
import dayjs from 'dayjs';
import 'dayjs/locale/zh-tw';
import { useTranslation } from 'react-i18next';
import Layout from './components/Layout/Layout';
import Dashboard from './pages/Dashboard/Dashboard';
import ExerciseList from './pages/Exercise/ExerciseList';
import ExerciseDetail from './pages/Exercise/ExerciseDetail';
import Reports from './pages/Reports/Reports';
import './App.css';

// 設定 dayjs 為繁體中文
dayjs.locale('zh-tw');

const App: React.FC = () => {
  const { i18n } = useTranslation();

  return (
    <ConfigProvider locale={zhTW}>
      <div className="App zh-tw">
        <Router>
          <Layout>
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/exercises" element={<ExerciseList />} />
              <Route path="/exercises/:id" element={<ExerciseDetail />} />
              <Route path="/reports" element={<Reports />} />
            </Routes>
          </Layout>
        </Router>
      </div>
    </ConfigProvider>
  );
};

export default App;