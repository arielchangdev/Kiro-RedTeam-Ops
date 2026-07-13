import React from 'react';
import { useParams } from 'react-router-dom';
import { 
  Card, 
  Descriptions, 
  Tag, 
  Timeline, 
  Table, 
  Progress, 
  Typography,
  Row,
  Col,
  Statistic,
  Button,
  Space
} from 'antd';
import {
  ClockCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  DownloadOutlined,
  PlayCircleOutlined,
  StopOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import type { ColumnsType } from 'antd/es/table';

const { Title, Paragraph } = Typography;

interface Finding {
  id: string;
  title: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  cvssScore: number;
  description: string;
  affectedAssets: string[];
}

const ExerciseDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { t } = useTranslation();

  // 模擬演練詳情資料
  const exercise = {
    id: id || '1',
    name: '企業網路滲透測試',
    target: 'example.com',
    status: 'running',
    progress: 65,
    riskScore: 7.5,
    createdAt: '2024-01-15 10:30:00',
    startedAt: '2024-01-15 14:00:00',
    estimatedCompletion: '2024-01-16 18:00:00',
    description: '針對企業網路基礎設施進行全面的滲透測試，包括外網偵察、漏洞掃描、滲透攻擊等階段。',
  };

  // 執行時程
  const timeline = [
    {
      phase: 'reconnaissance',
      title: t('exercise.phases.reconnaissance'),
      status: 'completed',
      startTime: '14:00',
      endTime: '15:30',
      findings: 3,
    },
    {
      phase: 'vulnerability',
      title: t('exercise.phases.vulnerability'),
      status: 'completed',
      startTime: '15:30',
      endTime: '17:00',
      findings: 5,
    },
    {
      phase: 'exploitation',
      title: t('exercise.phases.exploitation'),
      status: 'running',
      startTime: '17:00',
      endTime: null,
      findings: 2,
    },
    {
      phase: 'persistence',
      title: t('exercise.phases.persistence'),
      status: 'pending',
      startTime: null,
      endTime: null,
      findings: 0,
    },
    {
      phase: 'exfiltration',
      title: t('exercise.phases.exfiltration'),
      status: 'pending',
      startTime: null,
      endTime: null,
      findings: 0,
    },
  ];

  // 安全發現
  const findings: Finding[] = [
    {
      id: '1',
      title: 'SQL 注入漏洞',
      severity: 'critical',
      cvssScore: 9.1,
      description: '登入頁面存在 SQL 注入漏洞，可能導致資料庫資料洩露',
      affectedAssets: ['login.example.com', 'api.example.com'],
    },
    {
      id: '2',
      title: '弱密碼政策',
      severity: 'high',
      cvssScore: 7.5,
      description: '系統允許使用弱密碼，增加暴力破解風險',
      affectedAssets: ['admin.example.com'],
    },
    {
      id: '3',
      title: '過期的 SSL 憑證',
      severity: 'medium',
      cvssScore: 5.3,
      description: 'SSL 憑證已過期，可能影響資料傳輸安全',
      affectedAssets: ['old.example.com'],
    },
  ];

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'red';
      case 'high': return 'orange';
      case 'medium': return 'gold';
      case 'low': return 'green';
      default: return 'default';
    }
  };

  const getTimelineIcon = (status: string) => {
    switch (status) {
      case 'completed': return <CheckCircleOutlined style={{ color: '#52c41a' }} />;
      case 'running': return <ClockCircleOutlined style={{ color: '#1890ff' }} />;
      default: return <ClockCircleOutlined style={{ color: '#d9d9d9' }} />;
    }
  };

  const findingsColumns: ColumnsType<Finding> = [
    {
      title: '漏洞名稱',
      dataIndex: 'title',
      key: 'title',
    },
    {
      title: '嚴重程度',
      dataIndex: 'severity',
      key: 'severity',
      render: (severity) => (
        <Tag color={getSeverityColor(severity)}>
          {t(`security.findings.${severity}`)}
        </Tag>
      ),
    },
    {
      title: 'CVSS 評分',
      dataIndex: 'cvssScore',
      key: 'cvssScore',
      render: (score) => (
        <span style={{ fontWeight: 'bold' }}>{score}</span>
      ),
    },
    {
      title: '受影響資產',
      dataIndex: 'affectedAssets',
      key: 'affectedAssets',
      render: (assets) => (
        <div>
          {assets.map((asset: string) => (
            <Tag key={asset}>{asset}</Tag>
          ))}
        </div>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{exercise.name}</Title>
        <Paragraph type="secondary">{exercise.description}</Paragraph>
      </div>

      {/* 基本資訊和操作 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col span={18}>
          <Card title="基本資訊">
            <Descriptions column={2}>
              <Descriptions.Item label="演練名稱">{exercise.name}</Descriptions.Item>
              <Descriptions.Item label="目標">{exercise.target}</Descriptions.Item>
              <Descriptions.Item label="狀態">
                <Tag color={exercise.status === 'running' ? 'processing' : 'default'}>
                  {t(`exercise.status.${exercise.status}`)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="風險評分">
                <span style={{ color: '#f5222d', fontWeight: 'bold' }}>
                  {exercise.riskScore}
                </span>
              </Descriptions.Item>
              <Descriptions.Item label="建立時間">{exercise.createdAt}</Descriptions.Item>
              <Descriptions.Item label="開始時間">{exercise.startedAt}</Descriptions.Item>
              <Descriptions.Item label="預計完成">{exercise.estimatedCompletion}</Descriptions.Item>
              <Descriptions.Item label="執行進度">
                <Progress percent={exercise.progress} />
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={6}>
          <Card title="操作">
            <Space direction="vertical" style={{ width: '100%' }}>
              <Button 
                type="primary" 
                icon={<PlayCircleOutlined />} 
                block
                disabled={exercise.status === 'running'}
              >
                開始執行
              </Button>
              <Button 
                icon={<StopOutlined />} 
                block
                disabled={exercise.status !== 'running'}
              >
                停止執行
              </Button>
              <Button 
                icon={<DownloadOutlined />} 
                block
              >
                下載報告
              </Button>
            </Space>
          </Card>
        </Col>
      </Row>

      {/* 統計資訊 */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="總發現數"
              value={findings.length}
              prefix={<ExclamationCircleOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="嚴重漏洞"
              value={findings.filter(f => f.severity === 'critical').length}
              valueStyle={{ color: '#f5222d' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="高風險漏洞"
              value={findings.filter(f => f.severity === 'high').length}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="平均 CVSS"
              value={findings.reduce((sum, f) => sum + f.cvssScore, 0) / findings.length}
              precision={1}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        {/* 執行時程 */}
        <Col span={8}>
          <Card title={t('exercise.executionTimeline')}>
            <Timeline>
              {timeline.map((item, index) => (
                <Timeline.Item
                  key={index}
                  dot={getTimelineIcon(item.status)}
                >
                  <div>
                    <div style={{ fontWeight: 'bold' }}>{item.title}</div>
                    <div style={{ fontSize: '12px', color: '#666' }}>
                      {item.startTime && `開始: ${item.startTime}`}
                      {item.endTime && ` - 結束: ${item.endTime}`}
                    </div>
                    {item.findings > 0 && (
                      <Tag size="small" color="orange">
                        {item.findings} 個發現
                      </Tag>
                    )}
                  </div>
                </Timeline.Item>
              ))}
            </Timeline>
          </Card>
        </Col>

        {/* 安全發現 */}
        <Col span={16}>
          <Card title={t('exercise.findings')}>
            <Table
              columns={findingsColumns}
              dataSource={findings}
              rowKey="id"
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ExerciseDetail;