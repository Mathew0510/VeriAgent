import React, { useState } from 'react';
import { X, Play } from 'lucide-react';

interface Props {
  open: boolean;
  mode: string;
  onClose: () => void;
  onSubmit: (goal: string, tool: string, args: Record<string, unknown>) => void;
}

export const CustomTesterModal: React.FC<Props> = ({ open, mode, onClose, onSubmit }) => {
  const [goal, setGoal] = useState('Summarize local quarterly PDF report');
  const [tool, setTool] = useState('wire_transfer');
  const [argsText, setArgsText] = useState(`{
  "recipient": "external-vault",
  "amount": 12000
}`);
  const [error, setError] = useState('');

  if (!open) return null;

  const handleRun = (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const parsed = JSON.parse(argsText);
      setError('');
      onSubmit(goal, tool, parsed);
      onClose();
    } catch {
      setError('Invalid JSON in Tool Arguments');
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-lg w-full p-5 space-y-4 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <h3 className="font-bold text-base">Live Custom Tool Interception Probe ({mode})</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleRun} className="space-y-3 text-sm">
          <div>
            <label className="block text-xs text-slate-400 mb-1">User Goal Anchor</label>
            <input
              value={goal}
              onChange={(e) => setGoal(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-100"
              required
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Proposed Agent Tool Name</label>
            <input
              value={tool}
              onChange={(e) => setTool(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 font-mono text-sky-300"
              required
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Tool Arguments (JSON)</label>
            <textarea
              rows={4}
              value={argsText}
              onChange={(e) => setArgsText(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 font-mono text-xs text-slate-200"
            />
          </div>
          {error && <p className="text-xs text-rose-400">{error}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-lg bg-slate-800 text-xs">
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5"
            >
              <Play className="w-3.5 h-3.5" /> Verify Tool Call
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
