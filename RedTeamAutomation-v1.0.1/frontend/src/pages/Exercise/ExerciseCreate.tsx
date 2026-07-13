import React, { useState } from 'react';
import { 
  Form, 
  Input, 
  Button, 
  Card, 
  Steps, 
  Space,
  Typography,
  Divider,
  Switch,
  DatePicker,
  Upload,
  message,
  Checkbox,
  InputNumber,
  Radio,
  Alert
} from 'antd';
import {
  PlusOutlined,
  MinusCircleOutlined,
  UploadOutlined,
  InfoCircleOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import type { UploadProps } from 'antd';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Step } = Steps;

interface TargetConfig {
  domain?: string;
  ipRanges: string[];
  excludedIps: string[];
  ports?: string;
  protocols: string[];
}

interface ExerciseConfig {
  name: string;
  description: string;
  targetConfig: TargetConfig;
  phases: string[];
  scheduledTime?: string;
  maxDuration: number;
  notificationEmails: string[];
  authorizationDocument?: string;
  testScope: 'internal' | 'external' | 'both';
  aggressiveMode: boolean;
}

const ExerciseCreate: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const [currentStep, setCurrentStep] = useState(0);
  const [loading, setLoading] = useState(false);
  const [exerciseConfig, setExerciseConfig] = useState<Partial<ExerciseConfig>>({});

  const steps = [
    {
      title: '基本設定',
      description: '演練名稱和描述',
      icon: <InfoCircleOutlined />
    },
    {
      title: '目標設定',
      description: '定義測試目標和範圍',
      icon: <ExclamationCircleOutlined />
    },
    {
      title: '執行設定',
      description: '排程和通知設定',
      icon: <CheckCircleOutlined />
    }
  ];

  const availablePhases = [
    { value: 'reconnaissance', label: t('exercise.phases.reconnaissance') },
    { value: 'vulnerability', label: t('exercise.phases.vulnerability') },
    { value: 'exploitation', label: t('exercise.phases.exploitation') },
    { value: 'persistence', label: t('exercise.phases.persistence') },
    { value: 'exfiltration', label: t('exercise.phases.exfiltration') }
  ];

  const protocolOptions = [
    { value: 'tcp', label: 'TCP' },
    { value: 'udp', label: 'UDP' },
    { value: 'icmp', label: 'ICMP' }
  ];

  const uploadProps: UploadProps = {
    name: 'file',
    action: '/api/upload',
    headers: {
      authorization: 'authorization-text',
    },
    onChange(info) {
      if (info.file.status !== 'uploading') {
        console.log(info.file, info.fileList);
      }
      if (info.file.status === 'done') {
        message.success(`${info.file.name} 檔案上傳成功`);
      } else if (info.file.status === 'error') {
        message.error(`${info.file.name} 檔案上傳失敗`);
      }
    },
  };

  const handleNext = async () => {
    try {
      const values = await form.validateFields();
      setExerciseConfig(prev => ({ ...prev, ...values }));
      setCurrentStep(prev => prev + 1);
    } catch (error) {
      console.error('Validation failed:', error);
    }
  };

  const handlePrev = () => {
    setCurrentStep(prev => prev - 1);
  };

  const handleSubmit = async () => {
    try {
      setLoading(true);
      const values = await form.validateFields();
      const finalConfig = { ...exerciseConfig, ...values };
      
      // 模擬 API 呼叫
      console.log('Creating exercise:', finalConfig);
      
      // 模擬延遲
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      message.success('演練建立成功！');
      navigate('/exercises');
    } catch (error) {
      console.error('Submit failed:', error);
      message.error('演練建立失敗，請檢查設定');
    } finally {
      setLoading(false);
    }
  };

  const renderBasicConfig = () => (
    <Card title="基本資訊" style={{ marginBottom: 16 }}>
      <Form.Item
        name="name"
        label="演練名稱"
        rules={[{ required: true, message: '請輸入演練名稱' }]}
      >
        <Input placeholder="例如：企業網路滲透測試" />
      </Form.Item>

      <Form.Item
        name="description"
        label="演練描述"
        rules={[{ required: true, message: '請輸入演練描述' }]}
      >
        <TextArea 
          rows={4} 
          placeholder="詳細描述此次演練的目的、範圍和預期成果"
        />
      </Form.Item>

      <Form.Item
        name="testScope"
        label="測試範圍"
        rules={[{ required: true, message: '請選擇測試範圍' }]}
      >
        <Radio.Group>
          <Radio value="external">外部測試</Radio>
          <Radio value="internal">內部測試</Radio>
          <Radio value="both">內外部測試</Radio>
        </Radio.Group>
      </Form.Item>

      <Form.Item
        name="phases"
        label="執行階段"
        rules={[{ required: true, message: '請選擇至少一個執行階段' }]}
      >
        <Checkbox.Group options={availablePhases} />
      </Form.Item>
    </Card>
  );

  const renderTargetConfig = () => (
    <Card title="目標設定" style={{ marginBottom: 16 }}>
      <Alert
        message="重要提醒"
        description="請確保您有合法授權對指定目標進行安全測試。未經授權的測試可能違反法律。"
        type="warning"
        showIcon
        style={{ marginBottom: 16 }}
      />

      <Form.Item
        name={['targetConfig', 'domain']}
        label="目標域名"
        rules={[
          { required: true, message: '請輸入目標域名' },
          { pattern: /^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/, message: '請輸入有效的域名' }
        ]}
      >
        <Input placeholder="example.com" />
      </Form.Item>

      <Form.Item label="IP 範圍">
        <Form.List name={['targetConfig', 'ipRanges']}>
          {(fields, { add, remove }) => (
            <>
              {fields.map(({ key, name, ...restField }) => (
                <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                  <Form.Item
                    {...restField}
                    name={[name]}
                    rules={[{ required: true, message: '請輸入 IP 範圍' }]}
                  >
                    <Input placeholder="192.168.1.0/24 或 10.0.0.1-10.0.0.100" />
                  </Form.Item>
                  <MinusCircleOutlined onClick={() => remove(name)} />
                </Space>
              ))}
              <Form.Item>
                <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>
                  新增 IP 範圍
                </Button>
              </Form.Item>
            </>
          )}
        </Form.List>
      </Form.Item>

      <Form.Item label="排除 IP">
        <Form.List name={['targetConfig', 'excludedIps']}>
          {(fields, { add, remove }) => (
            <>
              {fields.map(({ key, name, ...restField }) => (
                <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                  <Form.Item
                    {...restField}
                    name={[name]}
                  >
                    <Input placeholder="192.168.1.1" />
                  </Form.Item>
                  <MinusCircleOutlined onClick={() => remove(name)} />
                </Space>
              ))}
              <Form.Item>
                <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>
                  新增排除 IP
                </Button>
              </Form.Item>
            </>
          )}
        </Form.List>
      </Form.Item>

      <Form.Item
        name={['targetConfig', 'ports']}
        label="目標端口"
      >
        <Input placeholder="80,443,22,3389 或 1-1000" />
      </Form.Item>

      <Form.Item
        name={['targetConfig', 'protocols']}
        label="測試協定"
      >
        <Checkbox.Group options={protocolOptions} />
      </Form.Item>

      <Form.Item
        name="authorizationDocument"
        label="授權文件"
        extra="請上傳測試授權書或相關證明文件"
      >
        <Upload {...uploadProps}>
          <Button icon={<UploadOutlined />}>上傳授權文件</Button>
        </Upload>
      </Form.Item>
    </Card>
  );

  const renderExecutionConfig = () => (
    <Card title="執行設定" style={{ marginBottom: 16 }}>
      <Form.Item
        name="scheduledTime"
        label="排程時間"
        extra="留空表示立即執行"
      >
        <DatePicker 
          showTime 
          placeholder="選擇執行時間"
          style={{ width: '100%' }}
        />
      </Form.Item>

      <Form.Item
        name="maxDuration"
        label="最大執行時間 (小時)"
        rules={[{ required: true, message: '請設定最大執行時間' }]}
      >
        <InputNumber min={1} max={72} placeholder="24" style={{ width: '100%' }} />
      </Form.Item>

      <Form.Item
        name="aggressiveMode"
        label="積極模式"
        valuePropName="checked"
        extra="啟用後將執行更深入的測試，但可能對系統造成較大負載"
      >
        <Switch />
      </Form.Item>

      <Form.Item label="通知信箱">
        <Form.List name="notificationEmails">
          {(fields, { add, remove }) => (
            <>
              {fields.map(({ key, name, ...restField }) => (
                <Space key={key} style={{ display: 'flex', marginBottom: 8 }} align="baseline">
                  <Form.Item
                    {...restField}
                    name={[name]}
                    rules={[
                      { required: true, message: '請輸入信箱地址' },
                      { type: 'email', message: '請輸入有效的信箱地址' }
                    ]}
                  >
                    <Input placeholder="admin@example.com" />
                  </Form.Item>
                  <MinusCircleOutlined onClick={() => remove(name)} />
                </Space>
              ))}
              <Form.Item>
                <Button type="dashed" onClick={() => add()} block icon={<PlusOutlined />}>
                  新增通知信箱
                </Button>
              </Form.Item>
            </>
          )}
        </Form.List>
      </Form.Item>
    </Card>
  );

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return renderBasicConfig();
      case 1:
        return renderTargetConfig();
      case 2:
        return renderExecutionConfig();
      default:
        return null;
    }
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{t('exercise.create')}</Title>
        <Text type="secondary">建立新的紅隊演練，請依照步驟完成設定</Text>
      </div>

      <Card>
        <Steps current={currentStep} style={{ marginBottom: 32 }}>
          {steps.map((step, index) => (
            <Step
              key={index}
              title={step.title}
              description={step.description}
              icon={step.icon}
            />
          ))}
        </Steps>

        <Form
          form={form}
          layout="vertical"
          initialValues={{
            testScope: 'external',
            phases: ['reconnaissance', 'vulnerability'],
            maxDuration: 24,
            aggressiveMode: false,
            targetConfig: {
              ipRanges: [''],
              excludedIps: [],
              protocols: ['tcp']
            },
            notificationEmails: ['']
          }}
        >
          {renderStepContent()}

          <Divider />

          <div style={{ textAlign: 'right' }}>
            <Space>
              {currentStep > 0 && (
                <Button onClick={handlePrev}>
                  上一步
                </Button>
              )}
              {currentStep < steps.length - 1 && (
                <Button type="primary" onClick={handleNext}>
                  下一步
                </Button>
              )}
              {currentStep === steps.length - 1 && (
                <Button type="primary" loading={loading} onClick={handleSubmit}>
                  建立演練
                </Button>
              )}
              <Button onClick={() => navigate('/exercises')}>
                取消
              </Button>
            </Space>
          </div>
        </Form>
      </Card>
    </div>
  );
};

export default ExerciseCreate;
