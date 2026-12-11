import React from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import type { DagNodeData, ScenarioResponse } from '../types';

interface Props {
  data: ScenarioResponse | null;
  selectedNodeId?: string;
  onSelectNode: (node: DagNodeData) => void;
}

export const DagCanvas: React.FC<Props> = ({ data, selectedNodeId, onSelectNode }) => {
  const nodes: Node[] = (data?.nodes ?? []).map((n, idx) => {
    const isSelected = n.id === selectedNodeId;
    const borderColor =
      n.status === 'blocked' ? '#ef4444' : n.status === 'warning' ? '#f59e0b' : '#10b981';
    const bgColor =
      n.status === 'blocked' ? '#3b0711' : n.status === 'warning' ? '#3b1c06' : '#052e22';

    return {
      id: n.id,
      position: { x: 70 + (idx % 2) * 55, y: 30 + idx * 125 },
      data: { label: n.label, raw: n },
      style: {
        background: bgColor,
        color: '#f8fafc',
        border: `${isSelected ? '2.5px' : '1.5px'} solid ${isSelected ? '#38bdf8' : borderColor}`,
        boxShadow: isSelected ? '0 0 0 3px rgba(56, 189, 248, 0.25)' : 'none',
        borderRadius: '12px',
        padding: '12px 16px',
        fontWeight: 600,
        fontSize: '13px',
        width: 270,
        cursor: 'pointer',
      },
    };
  });

  const edges: Edge[] = (data?.edges ?? []).map((e) => ({
    ...e,
    style: {
      stroke: data?.intercepted && e.target === 'n4' ? '#ef4444' : '#38bdf8',
      strokeWidth: 2.2,
    },
  }));

  return (
    <div className="relative h-full w-full min-h-[470px]">
      {data && (
        <div className="absolute top-3 left-3 z-10 bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2 text-xs max-w-[85%]">
          <div className="text-slate-400">Active Trajectory</div>
          <div className="font-semibold text-slate-100 truncate">{data.title}</div>
        </div>
      )}
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodeClick={(_, node) => onSelectNode(node.data.raw as DagNodeData)}
        fitView
      >
        <Background color="#1e293b" gap={20} />
        <Controls />
        <MiniMap className="!bg-slate-950 !border-slate-800" nodeColor="#38bdf8" />
      </ReactFlow>
    </div>
  );
};
