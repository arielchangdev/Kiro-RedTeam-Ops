import React, { useState } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Select, 
  Space, 
  Typography, 
  Tag, 
  Modal,
  Form,
  Input,
  Radio,
  DatePicker,
  message
} from 'antd';
import {
  DownloadOutlined,
  FileTextOutlined,
  FilePdfOutlined,
  PlusOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import type { ColumnsType } from 'antd/es/table';
import dayjs from 'dayjs';

const { Title } = Typography;
const { Option } = Select;
const { RangePicker } = DatePicker;

interface Report {
  id: string;
  name: string;
  type: 'executive' | 'technical' | 'comprehensive';
  format: 'pdf' | 'html';
  exerciseId: string;
  exerciseName: string;
  createdAt: string;
  fileSize: string;
  status: 'generating' | 'ready' | 'failed';
}

const Reports: React.FC = () => {
  const { t } = useTranslation();
  const [isModalVisible, setIsModalVisible] = useState(false);
  const [form] = Form.useForm();

  // 模擬報告資料
  const reports: Report[] = [
    {
      id: '1',
      name: '企業網路滲透測試 - 執行摘要報告',
      type: 'executive',
      format: 'pdf',
      exerciseId: '1',
      exerciseName: '企業網路滲透測試',
      createdAt: '2024-01-16 10:30:00',
      fileSize: '2.5 MB',
      status: 'ready',
    },
    {
      id: '2',
      name: '企業網路滲透測試 - 技術詳細報告',
      type: 'technical',
      format: 'pdf',
      exerciseId: '1',
      exerciseName: '企業網路滲透測試',
      createdAt: '2024-01-16 10:35:00',
      fileSize: '8.7 MB',
      status: 'ready',
    },
    {
      id: '3',
      name: 'Web 應用程式安全評估 - 綜合報告',
      type: 'comprehensive',
      format: 'html',
      exerciseId: '2',
      exerciseName: 'Web 應用程式安全評估',
      createdAt: '2024-01-15 16:20:00',
      fileSize: '1.2 MB',
      status: 'generating',
    },
  ];

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'executive': return 'blue';
      case 'technical': return 'green';
      case 'comprehensive': return 'purple';
      default: return 'default';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ready': return 'success';
      case 'generating': return 'processing';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'ready': return '已完成';
      case 'generating': return '生成中';
      case 'failed': return '生成失敗';
      default: return status;
    }
  };

  const columns: ColumnsType<Report> = [
    {
      title: '報告名稱',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: '報告類型',
      dataIndex: 'type',
      key: 'type',
      render: (type) => (
        <Tag color={getTypeColor(type)}>
          {t(`reports.types.${type}`)}
        </Tag>
      ),
    },
    {
      title: '格式',
      dataIndex: 'format',
      key: 'format',
      render: (format) => (
        <Tag icon={format === 'pdf' ? <FilePdfOutlined /> : <FileTextOutlined />}>
          {format.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: '關聯演練',
      dataIndex: 'exerciseName',
      key: 'exerciseName',
    },
    {
      title: '建立時間',
      dataIndex: 'createdAt',
      key: 'createdAt',
    },
    {
      title: '檔案大小',
      dataIndex: 'fileSize',
      key: 'fileSize',
    },
    {
      title: '狀態',
      dataIndex: 'status',
      key: 'status',
      render: (status) => (
        <Tag color={getStatusColor(status)}>
          {getStatusText(status)}
        </Tag>
      ),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button
            type="primary"
            size="small"
            icon={<DownloadOutlined />}
            disabled={record.status !== 'ready'}
            onClick={() => handleDownload(record)}
          >
            下載
          </Button>
        </Space>
      ),
    },
  ];

  const handleDownload = (report: Report) => {
    message.success(`開始下載 ${report.name}`);
    // 實際下載邏輯
  };

  const handleGenerateReport = async (values: any) => {
    try {
      console.log('生成報告:', values);
      message.success('報告生成請求已提交');
      setIsModalVisible(false);
      form.resetFields();
    } catch (error) {
      message.error('報告生成失敗');
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{t('reports.title')}</Title>
      </div>

      <Card>
        <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
          <Space>
            <Select defaultValue="all" style={{ width: 120 }}>
              <Option value="all">全部類型</Option>
              <Option value="executive">執行摘要</Option>
              <Option value="technical">技術詳細</Option>
              <Option value="comprehensive">綜合報告</Option>
            </Select>
            <Select defaultValue="all" style={{ width: 100 }}>
              <Option value="all">全部格式</Option>
              <Option value="pdf">PDF</Option>
              <Option value="html">HTML</Option>
            </Select>
            <RangePicker />
          </Space>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setIsModalVisible(true)}
          >
            {t('reports.generate')}
          </Button>
        </div>

        <Table
          columns={columns}
          dataSource={reports}
          rowKey="id"
          pagination={{
            total: reports.length,
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total, range) => 
              `第 ${range[0]}-${range[1]} 項，共 ${total} 項`,
          }}
        />
      </Card>

      {/* 生成報告對話框 */}
      <Modal
        title={t('reports.generate')}
        open={isModalVisible}
        onCancel={() => setIsModalVisible(false)}
        footer={null}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleGenerateReport}
        >
          <Form.Item
            name="exerciseId"
            label="選擇演練"
            rules={[{ required: true, message: '請選擇演練' }]}
          >
            <Select placeholder="請選擇要生成報告的演練">
              <Option value="1">企業網路滲透測試</Option>
              <Option value="2">Web 應用程式安全評估</Option>
              <Option value="3">內網橫向移動測試</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="type"
            label="報告類型"
            rules={[{ required: true, message: '請選擇報告類型' }]}
          >
            <Radio.Group>
              <Radio value="executive">{t('reports.types.executive')}</Radio>
              <Radio value="technical">{t('reports.types.technical')}</Radio>
              <Radio value="comprehensive">{t('reports.types.comprehensive')}</Radio>
            </Radio.Group>
          </Form.Item>

          <Form.Item
            name="format"
            label="報告格式"
            rules={[{ required: true, message: '請選擇報告格式' }]}
          >
            <Radio.Group>
              <Radio value="pdf">{t('reports.format.pdf')}</Radio>
              <Radio value="html">{t('reports.format.html')}</Radio>
            </Radio.Group>
          </Form.Item>

          <Form.Item
            name="name"
            label="報告名稱"
            rules={[{ required: true, message: '請輸入報告名稱' }]}
          >
            <Input placeholder="請輸入自訂報告名稱" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                生成報告
              </Button>
              <Button onClick={() => setIsModalVisible(false)}>
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Reports;