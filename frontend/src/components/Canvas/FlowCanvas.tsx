import React, { useMemo } from 'react';
import {
  Background,
  Controls,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
  type NodeChange,
  type NodeTypes,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import type { GraphDefinition, NodeExecutionSummary } from '../../types/fiscow';
import { FiscowNode, type FiscowFlowNodeData } from './FiscowNode';

interface FlowCanvasProps {
  graph: GraphDefinition;
  summaries: Record<string, NodeExecutionSummary>;
  selectedNodeId: string | null;
  onSelectNode: (nodeId: string) => void;
  onMoveNode: (nodeId: string, x: number, y: number) => void;
}

const nodeTypes: NodeTypes = {
  fiscowNode: FiscowNode,
};

export const FlowCanvas: React.FC<FlowCanvasProps> = ({
  graph,
  summaries,
  selectedNodeId,
  onSelectNode,
  onMoveNode,
}) => {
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
        },
      })),
    [graph.nodes, summaries, selectedNodeId],
  );

  const edges = useMemo<Edge[]>(
    () =>
      graph.edges.map((edge) => ({
        id: edge.id,
        source: edge.source,
        target: edge.target,
        animated: Object.keys(summaries).length > 0,
      })),
    [graph.edges, summaries],
  );

  const handleNodesChange = (changes: NodeChange[]) => {
    for (const change of changes) {
      if (change.type === 'position' && change.position) {
        onMoveNode(change.id, Math.round(change.position.x), Math.round(change.position.y));
      }
    }
  };

  return (
    <div className="h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={nodeTypes}
        onNodesChange={handleNodesChange}
        onNodeClick={(_event, node) => onSelectNode(node.id)}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background gap={22} size={1.2} color="var(--brand-border)" />
        <Controls showInteractive={false} />
        <MiniMap
          pannable
          zoomable
          nodeColor={() => 'var(--brand-primary)'}
          maskColor="color-mix(in srgb, var(--brand-background) 70%, transparent)"
        />
      </ReactFlow>
    </div>
  );
};
