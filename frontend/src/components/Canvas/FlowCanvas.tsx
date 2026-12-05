import React, { useCallback, useMemo, useRef, useState } from 'react';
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
import { useTheme } from '../../theme/ThemeProvider';
import { FAIXAS, useLarguraJanela } from '../../hooks/useLarguraJanela';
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
  /** Arquivos soltos sobre uma caixinha de entrada: trocam o arquivo dela (sem apagar a caixinha). */
  onDropFilesOnNode?: (nodeId: string, files: File[]) => void;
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
  onDropFilesOnNode,
}) => {
  const { theme } = useTheme();
  // Em janelas menores o minimapa encolhe e, nas estreitas, sai (Spec 0024): não cobre as caixas
  const largura = useLarguraJanela();
  const rfInstanceRef = useRef<ReactFlowInstance<Node<FiscowFlowNodeData>, Edge> | null>(null);
  const [measuredDims, setMeasuredDims] = useState<
    Record<string, { width: number; height: number }>
  >({});

  const nodes = useMemo<Node<FiscowFlowNodeData>[]>(
    () =>
      graph.nodes.map((def) => {
        const fallbackW = def.type === 'note' ? 200 : 186;
        const fallbackH = def.type === 'note' ? 92 : 76;
        const dims = measuredDims[def.id] ?? { width: fallbackW, height: fallbackH };
        return {
          id: def.id,
          type: 'fiscowNode',
          position: { x: def.position.x, y: def.position.y },
          selected: def.id === selectedNodeId,
          width: dims.width,
          height: dims.height,
          measured: dims,
          data: {
            definition: def,
            summary: summaries[def.id],
            onDoubleClickNode,
            onRemoveNode,
          },
        };
      }),
    [graph.nodes, summaries, selectedNodeId, onDoubleClickNode, onRemoveNode, measuredDims],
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
      const dimUpdates: Record<string, { width: number; height: number }> = {};
      for (const change of changes) {
        if (change.type === 'position' && change.position) {
          onMoveNode(change.id, Math.round(change.position.x), Math.round(change.position.y));
        } else if (change.type === 'remove') {
          onRemoveNode(change.id);
        } else if (
          change.type === 'dimensions' &&
          change.dimensions &&
          change.dimensions.width > 0 &&
          change.dimensions.height > 0
        ) {
          dimUpdates[change.id] = {
            width: Math.round(change.dimensions.width),
            height: Math.round(change.dimensions.height),
          };
        }
      }
      if (Object.keys(dimUpdates).length > 0) {
        setMeasuredDims((prev) => {
          let changed = false;
          for (const [id, d] of Object.entries(dimUpdates)) {
            if (!prev[id] || prev[id].width !== d.width || prev[id].height !== d.height) {
              changed = true;
              break;
            }
          }
          return changed ? { ...prev, ...dimUpdates } : prev;
        });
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
    event.dataTransfer.dropEffect = event.dataTransfer.types.includes('Files') ? 'copy' : 'move';
  }, []);

  const handleDrop = useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      // Arquivo do computador solto sobre uma caixinha: troca o arquivo de entrada dela
      if (event.dataTransfer.files?.length) {
        const alvo = (event.target as Element | null)?.closest?.('.react-flow__node');
        const nodeId = alvo?.getAttribute('data-id');
        if (nodeId && onDropFilesOnNode) onDropFilesOnNode(nodeId, Array.from(event.dataTransfer.files));
        return;
      }
      const nodeType = event.dataTransfer.getData('application/fiscow-node-type') as NodeType | '';
      if (!nodeType || !rfInstanceRef.current) return;
      const position = rfInstanceRef.current.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });
      onDropNewNode(nodeType, Math.round(position.x), Math.round(position.y));
    },
    [onDropNewNode, onDropFilesOnNode],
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
        {largura >= FAIXAS.estreito && (
          <MiniMap
            position="top-right"
            style={largura < FAIXAS.compacto ? { width: 120, height: 80 } : undefined}
            pannable
            zoomable
            nodeColor={(node) =>
              node.selected ? theme.brand.primary : theme.brand.accent
            }
            nodeStrokeColor={() => theme.brand.secondary}
            nodeStrokeWidth={2}
            nodeBorderRadius={4}
            bgColor={theme.brand.surface}
            maskColor="color-mix(in srgb, var(--brand-background) 68%, transparent)"
          />
        )}
      </ReactFlow>
    </div>
  );
};
