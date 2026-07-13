import React, { useState } from 'react';
import { 
  Table, 
  Button, 
  Tag, 
  Space, 
  Input, 
  Select, 
  Card, 
  Typography,
  Tooltip,
  Progress
} from 'antd';
import {
  PlusOutlined,
  SearchOutlined,
  EyeOutlined,
  EditOutlined,
  DeleteOutlined,
  PlayCircleOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import type { ColumnsType } from 'antd/es/table';

const { Title } = Typography;
const { Search } = Input;
const { Option } = Select;

interface Exercise {
  id: string;
  name: string;
  target: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  findings: number;
  riskScore: number;
  createdAt: string;
  updatedAt: string;
}

const ExerciseList: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [searchText, setSearchText] = useState('');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  // 模擬演練資料
  const exercises: Exercise[] = [
    {
      id: '1',
      name: '企業網路滲透測試',
      target: 'example.com',
      status: 'completed',
      progress: 100,
      findings: 8,
      riskScore: 7.5,
      createdAt: '2024-01-15',
      updatedAt: '2024-01-16',
    },
    {
      id: '2',
      name: 'Web 應用程式安全評估',
      target: 'webapp.example.com',
      status: 'running',
      progress: 65,
      findings: 3,
      riskScore: 6.2,
      createdAt: '2024-01-14',
      updatedAt: '2024-01-15',
    },
    {
      id: '3',
      name: '內網橫向移動測試',
      target: '192.168.1.0/24',
      status: 'pending',
      progress: 0,
      findings: 0,
      riskScore: 0,
      createdAt: '2024-01-13',
      updatedAt: '2024-01-13',
    },
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'running': return 'processing';
      case 'pending': return 'default';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getRiskColor = (score: number) => {
    if (score >= 7) return '#f5222d';
    if (score >= 5) return '#fa8c16';
    if (score >= 3) return '#fadb14';
    return '#52c41a';
  };

  const columns: ColumnsType<Exercise> = [
    {
      title: '演練名稱',
      dataIndex: 'name',
      key: 'name',
      render: (text, record) => (
        <Button 
          type="link" 
          onClick={() => navigate(`/exercises/${record.id}`)}
        >
          {text}
        </Button>
      ),
    },
    {
      title: '目標',
      dataIndex: 'target',
      key: 'target',
    },
    {
      title: '狀態',
      dataIndex: 'status',
      key: 'status',
      render: (status) => (
        <Tag color={getStatusColor(status)}>
          {t(`exercise.status.${status}`)}
        </Tag>
      ),
    },
    {
      title: '進度',
      dataIndex: 'progress',
      key: 'progress',
      render: (progress, record) => (
        <Progress 
          percent={progress} 
          size="small" 
          status={record.status === 'failed' ? 'exception' : 'normal'}
        />
      ),
    },
    {
      title: '發現數量',
      dataIndex: 'findings',
      key: 'findings',
      render: (findings) => (
        <Tag color={findings > 5 ? 'red' : findings > 0 ? 'orange' : 'green'}>
          {findings}
        </Tag>
      ),
    },
    {
      title: '風險評分',
      dataIndex: 'riskScore',
      key: 'riskScore',
      render: (score) => (
        <span style={{ color: getRiskColor(score), fontWeight: 'bold' }}>
          {score > 0 ? score.toFixed(1) : '-'}
        </span>
      ),
    },
    {
      title: '建立時間',
      dataIndex: 'createdAt',
      key: 'createdAt',
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space size="middle">
          <Tooltip title="檢視詳情">
            <Button 
              type="text" 
              icon={<EyeOutlined />}
              onClick={() => navigate(`/exercises/${record.id}`)}
            />
          </Tooltip>
          <Tooltip title="編輯">
            <Button 
              type="text" 
              icon={<EditOutlined />}
              onClick={() => navigate(`/exercises/${record.id}/edit`)}
            />
          </Tooltip>
          {record.status === 'pending' && (
            <Tooltip title="開始執行">
              <Button 
                type="text" 
                icon={<PlayCircleOutlined />}
                onClick={() => console.log('開始執行', record.id)}
              />
            </Tooltip>
          )}
          <Tooltip title="刪除">
            <Button 
              type="text" 
              danger
              icon={<DeleteOutlined />}
              onClick={() => console.log('刪除', record.id)}
            />
          </Tooltip>
        </Space>
      ),
    },
  ];

  const filteredExercises = exercises.filter(exercise => {
    const matchesSearch = exercise.name.toLowerCase().includes(searchText.toLowerCase()) ||
                         exercise.target.toLowerCase().includes(searchText.toLowerCase());
    const matchesStatus = statusFilter === 'all' || exercise.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{t('exercise.title')}</Title>
      </div>

      <Card>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Space>
            <Search
              placeholder="搜尋演練名稱或目標"
              allowClear
              style={{ width: 300 }}
              onSearch={setSearchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
            <Select
              value={statusFilter}
              style={{ width: 120 }}
              onChange={setStatusFilter}
            >
              <Option value="all">全部狀態</Option>
              <Option value="pending">待執行</Option>
              <Option value="running">執行中</Option>
              <Option value="completed">已完成</Option>
              <Option value="failed">執行失敗</Option>
            </Select>
          </Space>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => navigate('/exercises/create')}
          >
            {t('exercise.create')}
          </Button>
        </div>

        <Table
          columns={columns}
          dataSource={filteredExercises}
          rowKey="id"
          pagination={{
            total: filteredExercises.length,
            pageSize: 10,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) => 
              `第 ${range[0]}-${range[1]} 項，共 ${total} 項`,
          }}
        />
      </Card>
    </div>
  );
};

export default ExerciseList;