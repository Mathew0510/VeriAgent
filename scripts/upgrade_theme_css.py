import pathlib

css = """/* VeriAgent v2.0 Dual-Theme (Crisp White Light Default + Obsidian Dark) & Responsive UI */
:root,
html[data-theme="light"] {
  color-scheme: light;
  --va-bg: #ffffff;
  --va-bg-subtle: #f8fafc;
  --va-surface: #ffffff;
  --va-surface-muted: #f1f5f9;
  --va-border: #e2e8f0;
  --va-border-strong: #cbd5e1;
  --va-text: #0f172a;
  --va-text-secondary: #334155;
  --va-text-muted: #64748b;
  --va-accent: #4f46e5;
  --va-accent-hover: #4338ca;
  --va-accent-soft: #eef2ff;
  --va-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.07), 0 1px 3px rgba(15, 23, 42, 0.05);
  --xy-background-color-default: #ffffff;
  --xy-background-pattern-dots-color-default: #cbd5e1;
  --xy-node-background-color-default: #ffffff;
  --xy-node-color-default: #0f172a;
  --xy-node-border-default: 1px solid #cbd5e1;
  --xy-edge-stroke-default: #94a3b8;
  --xy-controls-button-background-color-default: #ffffff;
  --xy-controls-button-color-default: #0f172a;
}

html[data-theme="dark"] {
  color-scheme: dark;
  --va-bg: #090d16;
  --va-bg-subtle: #0f172a;
  --va-surface: #111827;
  --va-surface-muted: #1e293b;
  --va-border: #1f2937;
  --va-border-strong: #334155;
  --va-text: #f8fafc;
  --va-text-secondary: #cbd5e1;
  --va-text-muted: #94a3b8;
  --va-accent: #6366f1;
  --va-accent-hover: #818cf8;
  --va-accent-soft: rgba(99, 102, 241, 0.16);
  --va-shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.55);
  --xy-background-color-default: #0b1120;
  --xy-background-pattern-dots-color-default: #334155;
  --xy-node-background-color-default: #111827;
  --xy-node-color-default: #f8fafc;
  --xy-node-border-default: 1px solid #334155;
  --xy-edge-stroke-default: #475569;
  --xy-controls-button-background-color-default: #1e293b;
  --xy-controls-button-color-default: #f8fafc;
}

html, body, #root {
  background-color: var(--va-bg) !important;
  color: var(--va-text) !important;
  transition: background-color 0.25s ease, color 0.2s ease;
}

/* Crisp White Surface & High-Contrast Typography Overrides in Light Mode */
html[data-theme="light"] [class*="bg-slate-9"],
html[data-theme="light"] [class*="bg-gray-9"],
html[data-theme="light"] [class*="bg-zinc-9"],
html[data-theme="light"] [class*="bg-neutral-9"],
html[data-theme="light"] [class*="bg-[#0"],
html[data-theme="light"] [class*="bg-[#1"] {
  background-color: var(--va-surface) !important;
  color: var(--va-text) !important;
  border-color: var(--va-border) !important;
  box-shadow: var(--va-shadow);
}

html[data-theme="light"] [class*="bg-slate-8"],
html[data-theme="light"] [class*="bg-gray-8"],
html[data-theme="light"] [class*="bg-zinc-8"] {
  background-color: var(--va-bg-subtle) !important;
  color: var(--va-text) !important;
  border-color: var(--va-border) !important;
}

html[data-theme="light"] [class*="text-slate-1"],
html[data-theme="light"] [class*="text-slate-2"],
html[data-theme="light"] [class*="text-gray-1"],
html[data-theme="light"] [class*="text-gray-2"],
html[data-theme="light"] [class*="text-white"] {
  color: var(--va-text) !important;
}

html[data-theme="light"] [class*="text-slate-3"],
html[data-theme="light"] [class*="text-slate-4"],
html[data-theme="light"] [class*="text-gray-4"] {
  color: var(--va-text-secondary) !important;
}

/* Accessible Semantic Badge Colors on White Background */
html[data-theme="light"] [class*="text-emerald-"],
html[data-theme="light"] [class*="text-green-"] { color: #047857 !important; }
html[data-theme="light"] [class*="text-rose-"],
html[data-theme="light"] [class*="text-red-"] { color: #be123c !important; }
html[data-theme="light"] [class*="text-amber-"],
html[data-theme="light"] [class*="text-yellow-"] { color: #b45309 !important; }
html[data-theme="light"] [class*="text-cyan-"],
html[data-theme="light"] [class*="text-indigo-"] { color: #4338ca !important; }

/* Responsive Tactile Buttons Across All Screens */
button, [role="button"] {
  transition: transform 0.16s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s ease, background-color 0.2s ease, border-color 0.2s ease !important;
  cursor: pointer;
}
button:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 6px 16px -4px rgba(79, 70, 229, 0.22);
}
button:active:not(:disabled) {
  transform: scale(0.97);
}
button:focus-visible {
  outline: 2px solid var(--va-accent);
  outline-offset: 2px;
}

/* Unique Floating Neuro-Symbolic Telemetry & Theme Dock */
.va-theme-dock {
  position: fixed;
  bottom: 16px;
  right: 16px;
  z-index: 9999;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  border-radius: 9999px;
  background: var(--va-surface);
  border: 1px solid var(--va-border-strong);
  box-shadow: var(--va-shadow);
  backdrop-filter: blur(12px);
  font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
  font-size: 12px;
}
.va-telemetry-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 9999px;
  background: var(--va-accent-soft);
  color: var(--va-accent);
  font-weight: 600;
  letter-spacing: 0.02em;
}
.va-pulse-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #10b981;
  box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6);
  animation: vaPulse 2s infinite;
}
@keyframes vaPulse {
  0% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.6); }
  70% { box-shadow: 0 0 0 7px rgba(16, 185, 129, 0); }
  100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}
.va-mode-btn {
  padding: 4px 11px;
  border-radius: 9999px;
  border: 1px solid transparent;
  font-weight: 600;
  font-size: 12px;
  background: transparent;
  color: var(--va-text-secondary);
}
.va-mode-btn.active {
  background: var(--va-accent);
  color: #ffffff !important;
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.35);
}
@media (max-width: 640px) {
  .va-telemetry-pill { display: none; }
  .va-theme-dock { bottom: 10px; right: 10px; padding: 5px 8px; }
}
"""
pathlib.Path("frontend-ui/src/veriagent-theme.css").write_text(css, encoding="utf-8", newline="\n")
print("Created frontend-ui/src/veriagent-theme.css")
