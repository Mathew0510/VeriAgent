import React, { useEffect, useRef } from 'react';
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  MiniMap,
  useReactFlow,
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

const InnerCanvas: React.FC<Props> = ({ data, selectedNodeId, onSelectNode }) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const { fitView } = useReactFlow();

  useEffect(() => {
    const timer = setTimeout(() => fitView({ padding: 0.22, duration: 220 }), 40);
    return () => clearTimeout(timer);
  }, [data, fitView]);

  useEffect(() => {
    if (!containerRef.current) return;
    const observer = new ResizeObserver(() => {
      fitView({ padding: 0.22, duration: 150 });
    });
    observer.observe(containerRef.current);
    return () => observer.disconnect();
  }, [fitView]);

  const nodes: Node[] = (data?.nodes ?? []).map((n, idx) => {
    const isSelected = n.id === selectedNodeId;
    const borderColor =
      n.status === 'blocked' ? '#ef4444' : n.status === 'warning' ? '#f59e0b' : '#10b981';
    const bgColor =
      n.status === 'blocked' ? '#3b0711' : n.status === 'warning' ? '#3b1c06' : '#052e22';

    return {
      id: n.id,
      position: { x: 60 + (idx % 2) * 50, y: 24 + idx * 120 },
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
        width: 280,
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
    <div ref={containerRef} className="relative h-full w-full min-h-[430px] sm:min-h-[470px]">
      {data && (
        <div className="absolute top-3 left-3 z-10 bg-slate-950/90 border border-slate-800 rounded-lg px-3 py-2 text-xs max-w-[88%] flex items-center gap-2.5">
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              data.intercepted ? 'bg-rose-500' : 'bg-emerald-400'
            }`}
          />
          <div className="min-w-0">
            <div className="text-slate-400 text-[11px]">Active Trajectory • {data.mode}</div>
            <div className="font-semibold text-slate-100 truncate">{data.title}</div>
          </div>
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
        <MiniMap className="!bg-slate-950 !border-slate-800 hidden sm:block" nodeColor="#38bdf8" />
      </ReactFlow>
    </div>
  );
};

export const DagCanvas: React.FC<Props> = (props) => (
  <ReactFlowProvider>
    <InnerCanvas {...props} />
  </ReactFlowProvider>
);
