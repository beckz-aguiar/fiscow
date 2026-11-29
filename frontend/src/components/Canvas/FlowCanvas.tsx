import React, { useCallback, useMemo, useRef } from 'react';
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Connection,
  type Edge,
  type EdgeChange,
  type Node,
  type NodeChange,
  type NodeTypes,
  type ReactFlowInstance,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import type { GraphDefinition, NodeExecutionSummary, NodeType } from '../../types/fiscow';
import { FiscowNode, type FiscowFlowNodeData } from './FiscowNode';

interface FlowCanvasProps {
  graph: GraphDefinition;
  summaries: Record<string, NodeExecutionSummary>;
  isRunning: boolean;
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string | null) => void;
  onDoubleClickNode: (nodeId: string) => void;
  onMoveNode: (nodeId: string, x: number, y: number) => void;
  onConnectNodes: (sourceId: string, targetId: string) => void;
  onRemoveEdge: (edgeId: string) => void;
  onRemoveNode: (nodeId: string) => void;
  onDropNewNode: (type: NodeType, x: number, y: number) => void;
}

const nodeTypes: NodeTypes = {
  fiscowNode: FiscowNode,
};

export const FlowCanvas: React.FC<FlowCanvasProps> = ({
  graph,
  summaries,
  isRunning,
  selectedNodeId,
  onSelectNode,
  onDoubleClickNode,
  onMoveNode,
  onConnectNodes,
  onRemoveEdge,
  onRemoveNode,
  onDropNewNode,
}) => {
  const rfInstanceRef = useRef<ReactFlowInstance<Node<FiscowFlowNodeData>, Edge> | null>(null);

  const nodes = useMemo<Node<FiscowFlowNodeData>[]>(
    () =>
      graph.nodes.map((def) => ({
        id: def.id,
        type: 'fiscowNode',
        position: { x: def.position.x, y: def.position.y },
        selected: def.id === selectedNodeId,
        data: {
          definition: def,
          summary: summaries[def.id],
          onDoubleClickNode,
        },
      })),
    [graph.nodes, summaries, selectedNodeId, onDoubleClickNode],
  );

  const edges = useMemo<Edge[]>(
    () =>
      graph.edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        type: 'default',
        animated: isRunning,
        markerEnd: {
          type: MarkerType.Arrow,
          width: 13,
          height: 13,
          strokeWidth: 1.8,
          color: isRunning ? 'var(--brand-primary)' : 'var(--brand-text-muted)',
        },
      })),
    [graph.edges, isRunning],
  );

  const handleNodesChange = useCallback(
    (changes: NodeChange[]) => {
      for (const change of changes) {
        if (change.type === 'position' && change.position) {
          onMoveNode(change.id, Math.round(change.position.x), Math.round(change.position.y));
        } else if (change.type === 'remove') {
          onRemoveNode(change.id);
        }
      }
    },
    [onMoveNode, onRemoveNode],
  );

  const handleEdgesChange = useCallback(
    (changes: EdgeChange[]) => {
      for (const change of changes) {
        if (change.type === 'remove') {
          onRemoveEdge(change.id);
        }
      }
    },
    [onRemoveEdge],
  );

  const handleConnect = useCallback(
    (connection: Connection) => {
      if (connection.source && connection.target && connection.source !== connection.target) {
        onConnectNodes(connection.source, connection.target);
      }
    },
    [onConnectNodes],
  );

  const handleDragOver = useCallback((event: React.DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      const nodeType = event.dataTransfer.getData('application/fiscow-node-type') as NodeType | '';
      if (!nodeType || !rfInstanceRef.current) return;
      const position = rfInstanceRef.current.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });
      onDropNewNode(nodeType, Math.round(position.x), Math.round(position.y));
    },
    [onDropNewNode],
  );

  return (
    <div className="h-full w-full" onDragOver={handleDragOver} onDrop={handleDrop}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onInit={(instance) => {
          rfInstanceRef.current = instance;
        }}
        onNodesChange={handleNodesChange}
        onEdgesChange={handleEdgesChange}
        onConnect={handleConnect}
        onNodeClick={(_event, node) => onSelectNode(node.id)}
        onPaneClick={() => onSelectNode(null)}
        deleteKeyCode={['Delete', 'Backspace']}
        fitView
        fitViewOptions={{ padding: 0.25 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background
          variant={BackgroundVariant.Dots}
          gap={20}
          size={1.1}
          color="var(--brand-border)"
        />
        <Controls position="bottom-left" showInteractive={false} />
        <MiniMap
          position="bottom-right"
          pannable
          zoomable
          nodeColor={() => 'var(--brand-primary)'}
          maskColor="color-mix(in srgb, var(--brand-background) 75%, transparent)"
        />
      </ReactFlow>
    </div>
  );
};
