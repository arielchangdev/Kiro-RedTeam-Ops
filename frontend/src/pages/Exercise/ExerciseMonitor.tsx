import React, { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Progress,
  Timeline,
  Tag,
  Typography,
  Space,
  Button,
  Alert,
  Statistic,
  Descriptions,
  Badge,
  Divider,
  List,
  Avatar,
  Tooltip,
  Modal,
  notification
} from 'antd';
import {
  PlayCircleOutlined,
  PauseCircleOutlined,
  StopOutlined,
  ReloadOutlined,
  ExclamationCircleOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  WarningOutlined,
  BugOutlined,
  ShieldOutlined,
  EyeOutlined,
  DatabaseOutlined
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';

const { Title, Text, Paragraph } = Typography;

interface ExerciseStatus {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'paused' | 'completed' | 'failed';
  progress: number;
  currentPhase: string;
  startTime: string;
  estimatedEndTime: string;
  elapsedTime: string;
  findings: Finding[];
  phases: PhaseStatus[];
  logs: LogEntry[];
  statistics: Statistics;
}

interface Finding {
  id: string;
  title: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  phase: string;
  timestamp: string;
  description: string;
}

interface PhaseStatus {
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  startTime?: string;
  endTime?: string;
  findings: number;
}

interface LogEntry {
  id: string;
  timestamp: string;
  level: 'info' | 'warning' | 'error' | 'success';
  phase: string;
  message: string;
  details?: string;
}

interface Statistics {
  totalTargets: number;
  scannedTargets: number;
  vulnerableTargets: number;
  totalFindings: number;
  criticalFindings: number;
  highFindings: number;
  mediumFindings: number;
  lowFindings: number;
}

const ExerciseMonitor: React.FC = () => {
  const { t } = useTranslation();
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [exerciseStatus, setExerciseStatus] = useState<ExerciseStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [showLogs, setShowLogs] = useState(false);

  // 模擬演練狀態資料
  const mockExerciseStatus: ExerciseStatus = {
    id: id || '1',
    name: '企業網路滲透測試',
    status: 'running',
    progress: 65,
    currentPhase: 'vulnerability',
    startTime: '2024-01-15 09:00:00',
    estimatedEndTime: '2024-01-15 18:00:00',
    elapsedTime: '5h 30m',
    findings: [
      {
        id: '1',
        title: 'SQL 注入漏洞',
        severity: 'critical',
        phase: 'vulnerability',
        timestamp: '2024-01-15 14:30:00',
        description: '在登入頁面發現 SQL 注入漏洞'
      },
      {
        id: '2',
        title: '弱密碼',
        severity: 'high',
        phase: 'reconnaissance',
        timestamp: '2024-01-15 13:15:00',
        description: '發現多個使用弱密碼的帳戶'
      },
      {
        id: '3',
        title: '過期 SSL 憑證',
        severity: 'medium',
        phase: 'reconnaissance',
        timestamp: '2024-01-15 12:45:00',
        description: 'SSL 憑證已過期'
      }
    ],
    phases: [
      {
        name: 'reconnaissance',
        status: 'completed',
        progress: 100,
        startTime: '2024-01-15 09:00:00',
        endTime: '2024-01-15 11:30:00',
        findings: 2
      },
      {
        name: 'vulnerability',
        status: 'running',
        progress: 75,
        startTime: '2024-01-15 11:30:00',
        findings: 1
      },
      {
        name: 'exploitation',
        status: 'pending',
        progress: 0,
        findings: 0
      },
      {
        name: 'persistence',
        status: 'pending',
        progress: 0,
        findings: 0
      },
      {
        name: 'exfiltration',
        status: 'pending',
        progress: 0,
        findings: 0
      }
    ],
    logs: [
      {
        id: '1',
        timestamp: '2024-01-15 14:30:15',
        level: 'error',
        phase: 'vulnerability',
        message: '發現嚴重漏洞：SQL 注入',
        details: '目標：login.php，參數：username'
      },
      {
        id: '2',
        timestamp: '2024-01-15 14:25:32',
        level: 'info',
        phase: 'vulnerability',
        message: '開始掃描 Web 應用程式漏洞',
        details: '使用 Nuclei 掃描器'
      },
      {
        id: '3',
        timestamp: '2024-01-15 13:15:45',
        level: 'warning',
        phase: 'reconnaissance',
        message: '發現弱密碼帳戶',
        details: '帳戶：admin, test, guest'
      }
    ],
    statistics: {
      totalTargets: 25,
      scannedTargets: 18,
      vulnerableTargets: 8,
      totalFindings: 3,
      criticalFindings: 1,
      highFindings: 1,
      mediumFindings: 1,
      lowFindings: 0
    }
  };

  useEffect(() => {
    // 模擬載入演練狀態
    const loadExerciseStatus = async () => {
      setLoading(true);
      // 模擬 API 呼叫延遲
      await new Promise(resolve => setTimeout(resolve, 1000));
      setExerciseStatus(mockExerciseStatus);
      setLoading(false);
    };

    loadExerciseStatus();
  }, [id]);

  useEffect(() => {
    let interval: NodeJS.Timeout;
    
    if (autoRefresh && exerciseStatus?.status === 'running') {
      interval = setInterval(() => {
        // 模擬即時更新
        setExerciseStatus(prev => {
          if (!prev) return prev;
          return {
            ...prev,
            progress: Math.min(prev.progress + Math.random() * 2, 100),
            phases: prev.phases.map(phase => 
              phase.status === 'running' 
                ? { ...phase, progress: Math.min(phase.progress + Math.random() * 3, 100) }
                : phase
            )
          };
        });
      }, 3000);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [autoRefresh, exerciseStatus?.status]);

  const handleControlAction = (action: 'pause' | 'resume' | 'stop') => {
    Modal.confirm({
      title: `確認${action === 'pause' ? '暫停' : action === 'resume' ? '繼續' : '停止'}演練？`,
      content: `此操作將${action === 'pause' ? '暫停' : action === 'resume' ? '繼續' : '停止'}當前演練執行。`,
      onOk: () => {
        notification.success({
          message: `演練已${action === 'pause' ? '暫停' : action === 'resume' ? '繼續' : '停止'}`,
          description: `演練 ${exerciseStatus?.name} 已成功${action === 'pause' ? '暫停' : action === 'resume' ? '繼續' : '停止'}。`
        });
        
        if (action === 'stop') {
          navigate('/exercises');
        }
      }
    });
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return '#f5222d';
      case 'high': return '#fa8c16';
      case 'medium': return '#fadb14';
      case 'low': return '#52c41a';
      default: return '#d9d9d9';
    }
  };

  const getPhaseIcon = (phaseName: string) => {
    switch (phaseName) {
      case 'reconnaissance': return <EyeOutlined />;
      case 'vulnerability': return <BugOutlined />;
      case 'exploitation': return <WarningOutlined />;
      case 'persistence': return <ShieldOutlined />;
      case 'exfiltration': return <DatabaseOutlined />;
      default: return <ClockCircleOutlined />;
    }
  };

  const getLogLevelColor = (level: string) => {
    switch (level) {
      case 'error': return 'red';
      case 'warning': return 'orange';
      case 'success': return 'green';
      case 'info': return 'blue';
      default: return 'default';
    }
  };

  if (loading) {
    return (
      <Card loading={loading}>
        <div style={{ textAlign: 'center', padding: '50px 0' }}>
          載入演練狀態中...
        </div>
      </Card>
    );
  }

  if (!exerciseStatus) {
    return (
      <Alert
        message="演練不存在"
        description="找不到指定的演練，請檢查演練 ID 是否正確。"
        type="error"
        showIcon
        action={
          <Button onClick={() => navigate('/exercises')}>
            返回演練列表
          </Button>
        }
      />
    );
  }

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>{exerciseStatus.name}</Title>
        <Text type="secondary">演練監控 - 即時狀態追蹤</Text>
      </div>

      {/* 控制面板 */}
      <Card style={{ marginBottom: 16 }}>
        <Row gutter={16} align="middle">
          <Col flex="auto">
            <Space size="large">
              <Badge 
                status={exerciseStatus.status === 'running' ? 'processing' : 'default'} 
                text={`狀態: ${t(`exercise.status.${exerciseStatus.status}`)}`}
              />
              <Text>當前階段: {t(`exercise.phases.${exerciseStatus.currentPhase}`)}</Text>
              <Text>已執行時間: {exerciseStatus.elapsedTime}</Text>
            </Space>
          </Col>
          <Col>
            <Space>
              <Button
                icon={<ReloadOutlined />}
                onClick={() => setAutoRefresh(!autoRefresh)}
                type={autoRefresh ? 'primary' : 'default'}
              >
                {autoRefresh ? '停止自動更新' : '開始自動更新'}
              </Button>
              {exerciseStatus.status === 'running' && (
                <Button
                  icon={<PauseCircleOutlined />}
                  onClick={() => handleControlAction('pause')}
                >
                  暫停
                </Button>
              )}
              {exerciseStatus.status === 'paused' && (
                <Button
                  icon={<PlayCircleOutlined />}
                  onClick={() => handleControlAction('resume')}
                  type="primary"
                >
                  繼續
                </Button>
              )}
              <Button
                icon={<StopOutlined />}
                onClick={() => handleControlAction('stop')}
                danger
              >
                停止
              </Button>
            </Space>
          </Col>
        </Row>
      </Card>

      <Row gutter={16}>
        {/* 左側：進度和階段 */}
        <Col xs={24} lg={16}>
          {/* 整體進度 */}
          <Card title="整體進度" style={{ marginBottom: 16 }}>
            <Progress
              percent={exerciseStatus.progress}
              status={exerciseStatus.status === 'failed' ? 'exception' : 'normal'}
              strokeColor={{
                '0%': '#108ee9',
                '100%': '#87d068',
              }}
            />
            <Row gutter={16} style={{ marginTop: 16 }}>
              <Col span={8}>
                <Statistic title="開始時間" value={exerciseStatus.startTime} />
              </Col>
              <Col span={8}>
                <Statistic title="預計結束" value={exerciseStatus.estimatedEndTime} />
              </Col>
              <Col span={8}>
                <Statistic title="已執行時間" value={exerciseStatus.elapsedTime} />
              </Col>
            </Row>
          </Card>

          {/* 階段進度 */}
          <Card title="階段進度" style={{ marginBottom: 16 }}>
            <Timeline>
              {exerciseStatus.phases.map((phase, index) => (
                <Timeline.Item
                  key={phase.name}
                  dot={getPhaseIcon(phase.name)}
                  color={
                    phase.status === 'completed' ? 'green' :
                    phase.status === 'running' ? 'blue' :
                    phase.status === 'failed' ? 'red' : 'gray'
                  }
                >
                  <div>
                    <Text strong>{t(`exercise.phases.${phase.name}`)}</Text>
                    <Tag 
                      color={
                        phase.status === 'completed' ? 'success' :
                        phase.status === 'running' ? 'processing' :
                        phase.status === 'failed' ? 'error' : 'default'
                      }
                      style={{ marginLeft: 8 }}
                    >
                      {t(`exercise.status.${phase.status}`)}
                    </Tag>
                    {phase.findings > 0 && (
                      <Tag color="orange" style={{ marginLeft: 4 }}>
                        {phase.findings} 個發現
                      </Tag>
                    )}
                  </div>
                  {phase.status !== 'pending' && (
                    <div style={{ marginTop: 8 }}>
                      <Progress 
                        percent={phase.progress} 
                        size="small"
                        status={phase.status === 'failed' ? 'exception' : 'normal'}
                      />
                      {phase.startTime && (
                        <Text type="secondary" style={{ fontSize: '12px' }}>
                          開始: {phase.startTime}
                          {phase.endTime && ` | 結束: ${phase.endTime}`}
                        </Text>
                      )}
                    </div>
                  )}
                </Timeline.Item>
              ))}
            </Timeline>
          </Card>

          {/* 即時日誌 */}
          <Card 
            title="即時日誌" 
            extra={
              <Button 
                type="link" 
                onClick={() => setShowLogs(!showLogs)}
              >
                {showLogs ? '隱藏詳細日誌' : '顯示詳細日誌'}
              </Button>
            }
          >
            <List
              size="small"
              dataSource={exerciseStatus.logs.slice(0, showLogs ? undefined : 5)}
              renderItem={(log) => (
                <List.Item>
                  <List.Item.Meta
                    avatar={
                      <Avatar 
                        size="small" 
                        style={{ 
                          backgroundColor: getSeverityColor(log.level === 'error' ? 'critical' : log.level === 'warning' ? 'high' : 'low')
                        }}
                      >
                        {log.level.charAt(0).toUpperCase()}
                      </Avatar>
                    }
                    title={
                      <Space>
                        <Tag color={getLogLevelColor(log.level)}>{log.level}</Tag>
                        <Text>{log.message}</Text>
                      </Space>
                    }
                    description={
                      <Space direction="vertical" size={0}>
                        <Text type="secondary" style={{ fontSize: '12px' }}>
                          {log.timestamp} | 階段: {t(`exercise.phases.${log.phase}`)}
                        </Text>
                        {log.details && (
                          <Text type="secondary" style={{ fontSize: '12px' }}>
                            {log.details}
                          </Text>
                        )}
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>

        {/* 右側：統計和發現 */}
        <Col xs={24} lg={8}>
          {/* 統計資訊 */}
          <Card title="統計資訊" style={{ marginBottom: 16 }}>
            <Row gutter={16}>
              <Col span={12}>
                <Statistic 
                  title="掃描目標" 
                  value={exerciseStatus.statistics.scannedTargets}
                  suffix={`/ ${exerciseStatus.statistics.totalTargets}`}
                />
              </Col>
              <Col span={12}>
                <Statistic 
                  title="脆弱目標" 
                  value={exerciseStatus.statistics.vulnerableTargets}
                  valueStyle={{ color: '#cf1322' }}
                />
              </Col>
            </Row>
            <Divider />
            <Row gutter={16}>
              <Col span={12}>
                <Statistic 
                  title="總發現數" 
                  value={exerciseStatus.statistics.totalFindings}
                />
              </Col>
              <Col span={12}>
                <Statistic 
                  title="嚴重漏洞" 
                  value={exerciseStatus.statistics.criticalFindings}
                  valueStyle={{ color: '#cf1322' }}
                />
              </Col>
            </Row>
          </Card>

          {/* 最新發現 */}
          <Card title="最新發現">
            <List
              size="small"
              dataSource={exerciseStatus.findings}
              renderItem={(finding) => (
                <List.Item>
                  <List.Item.Meta
                    avatar={
                      <Avatar 
                        size="small" 
                        style={{ backgroundColor: getSeverityColor(finding.severity) }}
                      >
                        {finding.severity.charAt(0).toUpperCase()}
                      </Avatar>
                    }
                    title={
                      <Tooltip title={finding.description}>
                        <Text>{finding.title}</Text>
                      </Tooltip>
                    }
                    description={
                      <Space direction="vertical" size={0}>
                        <Space>
                          <Tag color={getSeverityColor(finding.severity)}>
                            {finding.severity}
                          </Tag>
                          <Text type="secondary" style={{ fontSize: '12px' }}>
                            {t(`exercise.phases.${finding.phase}`)}
                          </Text>
                        </Space>
                        <Text type="secondary" style={{ fontSize: '12px' }}>
                          {finding.timestamp}
                        </Text>
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ExerciseMonitor;
 