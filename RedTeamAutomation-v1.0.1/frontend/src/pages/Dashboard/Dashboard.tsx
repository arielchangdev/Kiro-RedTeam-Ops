import React from 'react';
import { Row, Col, Card, Statistic, Typography, Button, List, Tag, Tabs } from 'antd';
import {
  ExperimentOutlined,
  PlayCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  PlusOutlined,
  FileTextOutlined,
  BarChartOutlined,
  NodeIndexOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import {
  DashboardVisualization,
} from '../../components/Charts';

const { Title, Paragraph } = Typography;

const Dashboard: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();

  // 模擬統計資料
  const stats = {
    total: 25,
    active: 3,
    completed: 20,
    critical: 8,
  };

  // 模擬最近活動
  const recentActivities = [
    {
      id: 1,
      title: '企業網路滲透測試',
      status: 'completed',
      time: '2 小時前',
      findings: 5,
    },
    {
      id: 2,
      title: 'Web 應用程式安全評估',
      status: 'running',
      time: '進行中',
      findings: 2,
    },
    {
      id: 3,
      title: '內網橫向移動測試',
      status: 'pending',
      time: '排程中',
      findings: 0,
    },
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'running': return 'processing';
      case 'pending': return 'default';
      default: return 'default';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed': return t('exercise.status.completed');
      case 'running': return t('exercise.status.running');
      case 'pending': return t('exercise.status.pending');
      default: return status;
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{t('dashboard.title')}</Title>
        <Paragraph type="secondary">
          {t('dashboard.subtitle')}
        </Paragraph>
      </div>

      {/* 統計卡片 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title={t('dashboard.totalExercises')}
              value={stats.total}
              prefix={<ExperimentOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title={t('dashboard.activeExercises')}
              value={stats.active}
              prefix={<PlayCircleOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title={t('dashboard.completedExercises')}
              value={stats.completed}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title={t('dashboard.criticalFindings')}
              value={stats.critical}
              prefix={<ExclamationCircleOutlined />}
              valueStyle={{ color: '#f5222d' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        {/* 最近活動 */}
        <Col xs={24} lg={16}>
          <Card 
            title={t('dashboard.recentActivity')}
            extra={
              <Button 
                type="link" 
                onClick={() => navigate('/exercises')}
              >
                檢視全部
              </Button>
            }
          >
            <List
              itemLayout="horizontal"
              dataSource={recentActivities}
              renderItem={(item) => (
                <List.Item
                  actions={[
                    <Tag color={getStatusColor(item.status)}>
                      {getStatusText(item.status)}
                    </Tag>,
                    <span>{item.findings} 個發現</span>
                  ]}
                >
                  <List.Item.Meta
                    title={item.title}
                    description={item.time}
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* 快速操作 */}
        <Col xs={24} lg={8}>
          <Card title={t('dashboard.quickActions')}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
              <Button
                type="primary"
                icon={<PlusOutlined />}
                size="large"
                block
                onClick={() => navigate('/exercises/create')}
              >
                {t('dashboard.createExercise')}
              </Button>
              <Button
                icon={<FileTextOutlined />}
                size="large"
                block
                onClick={() => navigate('/reports')}
              >
                {t('dashboard.viewReports')}
              </Button>
            </div>
          </Card>
        </Col>
      </Row>

      {/* 視覺化儀表板 */}
      <DashboardVisualization
        onRefreshData={() => {
          // Implement data refresh logic
          console.log('Refreshing dashboard data...');
        }}
      />
    </div>
  );
};

export default Dashboard;