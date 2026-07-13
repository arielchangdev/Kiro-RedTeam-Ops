import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { I18nextProvider } from 'react-i18next';
import i18n from '../../i18n/config';
import AttackPathVisualization from './AttackPathVisualization';

// Mock react-flow-renderer
jest.mock('react-flow-renderer', () => ({
  __esModule: true,
  default: ({ nodes, edges, nodeTypes, children, ...props }: any) => (
    <div data-testid="react-flow" data-props={JSON.stringify(props)}>
      <div data-testid="nodes">{JSON.stringify(nodes)}</div>
      <div data-testid="edges">{JSON.stringify(edges)}</div>
      <div data-testid="node-types">{JSON.stringify(Object.keys(nodeTypes || {}))}</div>
      {children}
    </div>
  ),
  addEdge: jest.fn(),
  useNodesState: (initialNodes: any) => [initialNodes, jest.fn(), jest.fn()],
  useEdgesState: (initialEdges: any) => [initialEdges, jest.fn(), jest.fn()],
  Controls: () => <div data-testid="flow-controls">Controls</div>,
  Background: ({ color, gap }: any) => (
    <div data-testid="flow-background" data-color={color} data-gap={gap}>
      Background
    </div>
  ),
  MiniMap: ({ nodeColor, nodeStrokeWidth, zoomable, pannable }: any) => (
    <div 
      data-testid="flow-minimap" 
      data-node-stroke-width={nodeStrokeWidth}
      data-zoomable={zoomable}
      data-pannable={pannable}
    >
      MiniMap
    </div>
  ),
}));

const renderVisualization = (props = {}) => {
  return render(
    <I18nextProvider i18n={i18n}>
      <AttackPathVisualization {...props} />
    </I18nextProvider>
  );
};

describe('AttackPathVisualization', () => {
  describe('Basic Rendering', () => {
    it('should render attack path visualization with default data', () => {
      renderVisualization();

      expect(screen.getByTestId('react-flow')).toBeInTheDocument();
      expect(screen.getByText('攻擊路徑視覺化')).toBeInTheDocument();
    });

    it('should render with custom height', () => {
      renderVisualization({ height: 600 });

      const container = screen.getByTestId('react-flow').parentElement;
      expect(container).toHaveStyle({ height: '600px' });
    });

    it('should render with default height when not specified', () => {
      renderVisualization();

      const container = screen.getByTestId('react-flow').parentElement;
      expect(container).toHaveStyle({ height: '400px' });
    });
  });

  describe('Flow Components', () => {
    it('should render ReactFlow with controls', () => {
      renderVisualization();

      expect(screen.getByTestId('flow-controls')).toBeInTheDocument();
    });

    it('should render ReactFlow with background', () => {
      renderVisualization();

      const background = screen.getByTestId('flow-background');
      expect(background).toBeInTheDocument();
      expect(background).toHaveAttribute('data-color', '#f0f0f0');
      expect(background).toHaveAttribute('data-gap', '20');
    });

    it('should render ReactFlow with minimap', () => {
      renderVisualization();

      const minimap = screen.getByTestId('flow-minimap');
      expect(minimap).toBeInTheDocument();
      expect(minimap).toHaveAttribute('data-node-stroke-width', '3');
      expect(minimap).toHaveAttribute('data-zoomable', 'true');
      expect(minimap).toHaveAttribute('data-pannable', 'true');
    });
  });

  describe('Default Data', () => {
    it('should render default nodes', () => {
      renderVisualization();

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      expect(nodes).toHaveLength(6);
      expect(nodes[0].data.label).toBe('偵察階段');
      expect(nodes[1].data.label).toBe('漏洞發現');
      expect(nodes[2].data.label).toBe('初始存取');
      expect(nodes[3].data.label).toBe('權限提升');
      expect(nodes[4].data.label).toBe('持久化');
      expect(nodes[5].data.label).toBe('資料外洩');
    });

    it('should render default edges', () => {
      renderVisualization();

      const edgesElement = screen.getByTestId('edges');
      const edges = JSON.parse(edgesElement.textContent || '[]');

      expect(edges).toHaveLength(5);
      expect(edges[0].source).toBe('1');
      expect(edges[0].target).toBe('2');
      expect(edges[0].type).toBe('smoothstep');
      expect(edges[0].animated).toBe(true);
    });

    it('should have correct node types', () => {
      renderVisualization();

      const nodeTypesElement = screen.getByTestId('node-types');
      const nodeTypes = JSON.parse(nodeTypesElement.textContent || '[]');

      expect(nodeTypes).toContain('attackStep');
    });
  });

  describe('Custom Data', () => {
    it('should render with custom nodes and edges', () => {
      const customData = {
        nodes: [
          {
            id: 'custom-1',
            type: 'attackStep',
            position: { x: 0, y: 0 },
            data: { label: 'Custom Node', type: 'recon', severity: 'low' },
          },
        ],
        edges: [
          {
            id: 'custom-edge',
            source: 'custom-1',
            target: 'custom-2',
            type: 'smoothstep',
          },
        ],
      };

      renderVisualization({ data: customData });

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      expect(nodes).toHaveLength(1);
      expect(nodes[0].id).toBe('custom-1');
      expect(nodes[0].data.label).toBe('Custom Node');
    });
  });

  describe('ReactFlow Configuration', () => {
    it('should configure ReactFlow with correct props', () => {
      renderVisualization();

      const reactFlow = screen.getByTestId('react-flow');
      const props = JSON.parse(reactFlow.getAttribute('data-props') || '{}');

      expect(props.fitView).toBe(true);
      expect(props.attributionPosition).toBe('bottom-left');
      expect(props.proOptions.hideAttribution).toBe(true);
    });
  });

  describe('Node Severity Colors', () => {
    it('should have nodes with different severity levels', () => {
      renderVisualization();

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      const severities = nodes.map((node: any) => node.data.severity);
      expect(severities).toContain('low');
      expect(severities).toContain('medium');
      expect(severities).toContain('high');
      expect(severities).toContain('critical');
    });

    it('should have nodes with different types', () => {
      renderVisualization();

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      const types = nodes.map((node: any) => node.data.type);
      expect(types).toContain('recon');
      expect(types).toContain('exploit');
      expect(types).toContain('privilege');
      expect(types).toContain('persistence');
      expect(types).toContain('exfiltration');
    });
  });

  describe('Edge Styling', () => {
    it('should have animated edges with proper styling', () => {
      renderVisualization();

      const edgesElement = screen.getByTestId('edges');
      const edges = JSON.parse(edgesElement.textContent || '[]');

      edges.forEach((edge: any) => {
        expect(edge.type).toBe('smoothstep');
        expect(edge.animated).toBe(true);
        expect(edge.style).toBeDefined();
        expect(edge.style.strokeWidth).toBe(2);
      });
    });

    it('should have different edge colors based on severity', () => {
      renderVisualization();

      const edgesElement = screen.getByTestId('edges');
      const edges = JSON.parse(edgesElement.textContent || '[]');

      const colors = edges.map((edge: any) => edge.style.stroke);
      expect(colors).toContain('#1890ff');
      expect(colors).toContain('#fa8c16');
      expect(colors).toContain('#f5222d');
    });
  });

  describe('Accessibility', () => {
    it('should have proper heading structure', () => {
      renderVisualization();

      const heading = screen.getByRole('heading', { level: 4 });
      expect(heading).toHaveTextContent('攻擊路徑視覺化');
    });

    it('should be contained within a card', () => {
      renderVisualization();

      const reactFlow = screen.getByTestId('react-flow');
      const cardElement = reactFlow.closest('.ant-card');
      expect(cardElement).toBeInTheDocument();
    });
  });

  describe('Internationalization', () => {
    it('should display title in Traditional Chinese', () => {
      renderVisualization();

      expect(screen.getByText('攻擊路徑視覺化')).toBeInTheDocument();
    });

    it('should have Chinese labels in default nodes', () => {
      renderVisualization();

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      const labels = nodes.map((node: any) => node.data.label);
      expect(labels).toContain('偵察階段');
      expect(labels).toContain('漏洞發現');
      expect(labels).toContain('初始存取');
      expect(labels).toContain('權限提升');
      expect(labels).toContain('持久化');
      expect(labels).toContain('資料外洩');
    });

    it('should have Chinese descriptions in nodes', () => {
      renderVisualization();

      const nodesElement = screen.getByTestId('nodes');
      const nodes = JSON.parse(nodesElement.textContent || '[]');

      const descriptions = nodes.map((node: any) => node.data.description);
      expect(descriptions).toContain('DNS 枚舉和端口掃描');
      expect(descriptions).toContain('Web 應用程式漏洞');
      expect(descriptions).toContain('SQL 注入攻擊');
    });
  });

  describe('Container Styling', () => {
    it('should have proper container styling', () => {
      renderVisualization();

      const container = screen.getByTestId('react-flow').parentElement;
      expect(container).toHaveStyle({
        border: '1px solid #d9d9d9',
        borderRadius: '6px',
      });
    });
  });
});