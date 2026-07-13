import React, { useCallback, useMemo, useState } from 'react';
import ReactFlow, {
  Node,
  Edge,
  addEdge,
  Connection,
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  MiniMap,
  NodeTypes,
} from 'react-flow-renderer';
import { Card, Typography, Tag, Tooltip, Button, Space, Select, Drawer, Descriptions } from 'antd';
import { useTranslation } from 'react-i18next';
import {
  SecurityScanOutlined,
  BugOutlined,
  KeyOutlined,
  DatabaseOutlined,
  CloudServerOutlined,
  FullscreenOutlined,
  DownloadOutlined,
  ReloadOutlined,
  InfoCircleOutlined,
  FilterOutlined,
} from '@ant-design/icons';

const { Title } = Typography;

// 自定義節點組件
const AttackStepNode = ({ data }: { data: any }) => {
  const getIcon = (type: string) => {
    switch (type) {
      case 'recon': return <SecurityScanOutlined style={{ fontSize: 16 }} />;
      case 'exploit': return <BugOutlined style={{ fontSize: 16 }} />;
      case 'privilege': return <KeyOutlined style={{ fontSize: 16 }} />;
      case 'persistence': return <DatabaseOutlined style={{ fontSize: 16 }} />;
      case 'exfiltration': return <CloudServerOutlined style={{ fontSize: 16 }} />;
      default: return <SecurityScanOutlined style={{ fontSize: 16 }} />;
    }
  };

  const getColor = (severity: string) => {
    switch (severity) {
      case 'critical': return '#f5222d';
      case 'high': return '#fa8c16';
      case 'medium': return '#fadb14';
      case 'low': return '#52c41a';
      default: return '#1890ff';
    }
  };

  return (
    <div
      style={{
        padding: '12px 16px',
        borderRadius: 8,
        border: `2px solid ${getColor(data.severity)}`,
        backgroundColor: '#fff',
        boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        minWidth: 180,
        textAlign: 'center',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', marginBottom: 8 }}>
        {getIcon(data.type)}
        <span style={{ marginLeft: 8, fontWeight: 'bold' }}>{data.label}</span>
      </div>
      <Tag color={getColor(data.severity)}>
        {data.severity}
      </Tag>
      {data.description && (
        <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
          {data.description}
        </div>
      )}
    </div>
  );
};

const nodeTypes: NodeTypes = {
  attackStep: AttackStepNode,
};

interface AttackPathData {
  nodes: Node[];
  edges: Edge[];
}

interface AttackPathVisualizationProps {
  data?: AttackPathData;
  height?: number;
  onNodeClick?: (node: Node) => void;
  onExport?: () => void;
  onRefresh?: () => void;
  loading?: boolean;
}

const AttackPathVisualization: React.FC<AttackPathVisualizationProps> = ({ 
  data, 
  height = 400,
  onNodeClick,
  onExport,
  onRefresh,
  loading = false
}) => {
  const { t } = useTranslation();
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [drawerVisible, setDrawerVisible] = useState(false);
  const [severityFilter, setSeverityFilter] = useState<string>('all');

  const defaultNodes: Node[] = [
    {
      id: '1',
      type: 'attackStep',
      position: { x: 50, y: 50 },
      data: {
        label: '偵察階段',
        type: 'recon',
        severity: 'low',
        description: 'DNS 枚舉和端口掃描',
      },
    },
    {
      id: '2',
      type: 'attackStep',
      position: { x: 300, y: 50 },
      data: {
        label: '漏洞發現',
        type: 'exploit',
        severity: 'medium',
        description: 'Web 應用程式漏洞',
      },
    },
    {
      id: '3',
      type: 'attackStep',
      position: { x: 550, y: 50 },
      data: {
        label: '初始存取',
        type: 'exploit',
        severity: 'high',
        description: 'SQL 注入攻擊',
      },
    },
    {
      id: '4',
      type: 'attackStep',
      position: { x: 300, y: 200 },
      data: {
        label: '權限提升',
        type: 'privilege',
        severity: 'high',
        description: '本地權限提升',
      },
    },
    {
      id: '5',
      type: 'attackStep',
      position: { x: 550, y: 200 },
      data: {
        label: '持久化',
        type: 'persistence',
        severity: 'critical',
        description: '建立後門',
      },
    },
    {
      id: '6',
      type: 'attackStep',
      position: { x: 800, y: 200 },
      data: {
        label: '資料外洩',
        type: 'exfiltration',
        severity: 'critical',
        description: '敏感資料竊取',
      },
    },
  ];

  const defaultEdges: Edge[] = [
    {
      id: 'e1-2',
      source: '1',
      target: '2',
      type: 'smoothstep',
      animated: true,
      style: { stroke: '#1890ff', strokeWidth: 2 },
    },
    {
      id: 'e2-3',
      source: '2',
      target: '3',
      type: 'smoothstep',
      animated: true,
      style: { stroke: '#fa8c16', strokeWidth: 2 },
    },
    {
      id: 'e3-4',
      source: '3',
      target: '4',
      type: 'smoothstep',
      animated: true,
      style: { stroke: '#fa8c16', strokeWidth: 2 },
    },
    {
      id: 'e4-5',
      source: '4',
      target: '5',
      type: 'smoothstep',
      animated: true,
      style: { stroke: '#f5222d', strokeWidth: 2 },
    },
    {
      id: 'e5-6',
      source: '5',
      target: '6',
      type: 'smoothstep',
      animated: true,
      style: { stroke: '#f5222d', strokeWidth: 2 },
    },
  ];

  const initialNodes = data?.nodes || defaultNodes;
  const initialEdges = data?.edges || defaultEdges;

  // Filter nodes based on severity
  const filteredNodes = useMemo(() => {
    if (severityFilter === 'all') return initialNodes;
    return initialNodes.filter(node => node.data.severity === severityFilter);
  }, [initialNodes, severityFilter]);

  // Filter edges to only show connections between visible nodes
  const filteredEdges = useMemo(() => {
    const visibleNodeIds = new Set(filteredNodes.map(node => node.id));
    return initialEdges.filter(edge => 
      visibleNodeIds.has(edge.source) && visibleNodeIds.has(edge.target)
    );
  }, [initialEdges, filteredNodes]);

  const [nodes, setNodes, onNodesChange] = useNodesState(filteredNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(filteredEdges);

  const onConnect = useCallback(
    (params: Connection) => setEdges((eds) => addEdge(params, eds)),
    [setEdges]
  );

  const onNodeClickHandler = useCallback((event: React.MouseEvent, node: Node) => {
    setSelectedNode(node);
    setDrawerVisible(true);
    onNodeClick?.(node);
  }, [onNodeClick]);

  const proOptions = { account: 'paid', hideAttribution: true };

  return (
    <>
      <Card
        loading={loading}
        title={
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Title level={4} style={{ margin: 0 }}>
              {t('dashboard.attackPath')}
            </Title>
            <Space>
              {onRefresh && (
                <Tooltip title="重新整理">
                  <Button 
                    type="text" 
                    icon={<ReloadOutlined />} 
                    onClick={onRefresh}
                    size="small"
                  />
                </Tooltip>
              )}
              {onExport && (
                <Tooltip title="匯出圖表">
                  <Button 
                    type="text" 
                    icon={<DownloadOutlined />} 
                    onClick={onExport}
                    size="small"
                  />
                </Tooltip>
              )}
              <Tooltip title="全螢幕檢視">
                <Button 
                  type="text" 
                  icon={<FullscreenOutlined />} 
                  size="small"
                />
              </Tooltip>
            </Space>
          </div>
        }
      >
        <div style={{ marginBottom: 16 }}>
          <Space>
            <Typography.Text strong>嚴重程度篩選:</Typography.Text>
            <Select
              value={severityFilter}
              onChange={setSeverityFilter}
              style={{ width: 120 }}
              size="small"
            >
              <Select.Option value="all">全部</Select.Option>
              <Select.Option value="critical">嚴重</Select.Option>
              <Select.Option value="high">高</Select.Option>
              <Select.Option value="medium">中</Select.Option>
              <Select.Option value="low">低</Select.Option>
            </Select>
            <Typography.Text type="secondary">
              點擊節點查看詳細資訊
            </Typography.Text>
          </Space>
        </div>
        <div style={{ height, border: '1px solid #d9d9d9', borderRadius: 6 }}>
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={onNodeClickHandler}
            nodeTypes={nodeTypes}
            proOptions={proOptions}
            fitView
            attributionPosition="bottom-left"
          >
            <Controls />
            <MiniMap
              nodeColor={(node) => {
                const severity = node.data?.severity;
                switch (severity) {
                  case 'critical': return '#f5222d';
                  case 'high': return '#fa8c16';
                  case 'medium': return '#fadb14';
                  case 'low': return '#52c41a';
                  default: return '#1890ff';
                }
              }}
              nodeStrokeWidth={3}
            />
            <Background color="#f0f0f0" gap={20} />
          </ReactFlow>
        </div>
      </Card>

      {/* Node Details Drawer */}
      <Drawer
        title="攻擊步驟詳情"
        placement="right"
        onClose={() => setDrawerVisible(false)}
        open={drawerVisible}
        width={400}
      >
        {selectedNode && (
          <Descriptions column={1} bordered size="small">
            <Descriptions.Item label="步驟名稱">
              {selectedNode.data.label}
            </Descriptions.Item>
            <Descriptions.Item label="攻擊類型">
              <Tag color="blue">{selectedNode.data.type}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="嚴重程度">
              <Tag color={
                selectedNode.data.severity === 'critical' ? 'red' :
                selectedNode.data.severity === 'high' ? 'orange' :
                selectedNode.data.severity === 'medium' ? 'gold' :
                selectedNode.data.severity === 'low' ? 'green' : 'blue'
              }>
                {selectedNode.data.severity}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="描述">
              {selectedNode.data.description}
            </Descriptions.Item>
            <Descriptions.Item label="位置">
              X: {selectedNode.position.x}, Y: {selectedNode.position.y}
            </Descriptions.Item>
            {selectedNode.data.techniques && (
              <Descriptions.Item label="MITRE ATT&CK">
                {selectedNode.data.techniques.map((technique: string) => (
                  <Tag key={technique} style={{ marginBottom: 4 }}>
                    {technique}
                  </Tag>
                ))}
              </Descriptions.Item>
            )}
            {selectedNode.data.tools && (
              <Descriptions.Item label="使用工具">
                {selectedNode.data.tools.map((tool: string) => (
                  <Tag key={tool} color="cyan" style={{ marginBottom: 4 }}>
                    {tool}
                  </Tag>
                ))}
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Drawer>
    </>
  );
};

export default AttackPathVisualization;