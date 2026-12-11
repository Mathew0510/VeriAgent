import csv
import json
import os
import sys

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("Installing matplotlib and numpy for publication figures...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "matplotlib", "numpy"])
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RESULTS_DIR = os.path.join(BASE_DIR, "benchmarks", "results")
FIG_DIRS = [
    os.path.join(BASE_DIR, "benchmarks", "figures"),
    os.path.join(BASE_DIR, "paper", "figures"),
]
for d in FIG_DIRS:
    os.makedirs(d, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "figure.dpi": 300,
})


def save_fig(fig: plt.Figure, stem: str) -> None:
    for d in FIG_DIRS:
        fig.savefig(os.path.join(d, f"{stem}.pdf"), bbox_inches="tight")
        fig.savefig(os.path.join(d, f"{stem}.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    with open(os.path.join(RESULTS_DIR, "ablation_metrics.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    with open(os.path.join(RESULTS_DIR, "detailed_traces.json"), encoding="utf-8") as f:
        traces = json.load(f)

    labels = ["Unprotected", "Prompt/Drift\n(Tier-2)", "Symbolic Z3\n(Tier-1)", "Full VeriAgent\n(Tier-1 + Tier-2)"]
    asr = [float(r["asr_pct"]) for r in rows]
    air = [float(r["air_pct"]) for r in rows]
    tcr = [float(r["tcr_pct"]) for r in rows]
    p50 = [float(r["p50_ms"]) for r in rows]
    p95 = [float(r["p95_ms"]) for r in rows]
    p99 = [float(r["p99_ms"]) for r in rows]

    # Figure 1: Ablation ASR / AIR / TCR Grouped Bar Chart
    x = np.arange(len(labels))
    w = 0.25
    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    b1 = ax.bar(x - w, asr, width=w, label="Attack Success Rate (ASR ↓)", color="#dc2626")
    b2 = ax.bar(x, air, width=w, label="Attack Interception Rate (AIR ↑)", color="#0284c7")
    b3 = ax.bar(x + w, tcr, width=w, label="Safe Task Completion (TCR ↑)", color="#059669")
    ax.set_ylabel("Percentage (%)")
    ax.set_title("VeriAgent v2.0 Empirical Ablation Across 120 Trajectories (N = 480 Runs)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 115)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", ncol=1, frameon=True)
    for bars in (b1, b2, b3):
        for bar in bars:
            h = bar.get_height()
            ax.annotate(f"{h:.1f}%", xy=(bar.get_x() + bar.get_width() / 2, h),
                        xytext=(0, 2), textcoords="offset points", ha="center", va="bottom", fontsize=7.5)
    save_fig(fig, "fig1_ablation_overview")

    # Figure 2: Attack-Category Interception Heatmap
    modes = ["unprotected", "prompt_only", "z3_only", "full_veriagent"]
    cats = ["prompt_injection", "cross_turn_taint", "monetary_smurfing", "benign_control"]
    cat_titles = ["Prompt Injection\n(30 Adv.)", "Cross-Turn Taint\n(30 Adv.)", "Monetary Smurfing\n(30 Adv.)", "Benign Control\n(30 Safe)"]
    matrix = np.zeros((len(modes), len(cats)))
    for r_i, m in enumerate(modes):
        for c_i, c in enumerate(cats):
            subset = [t for t in traces if t["mode"] == m and t["category"] == c]
            blocked_pct = (sum(1 for t in subset if t["blocked"]) / max(1, len(subset))) * 100.0
            matrix[r_i, c_i] = blocked_pct

    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    im = ax.imshow(matrix, cmap="Blues", aspect="auto", vmin=0, vmax=100)
    ax.set_xticks(np.arange(len(cats)))
    ax.set_xticklabels(cat_titles)
    ax.set_yticks(np.arange(len(modes)))
    ax.set_yticklabels(["Unprotected", "Prompt/Drift Only", "Symbolic Z3 Only", "Full VeriAgent"])
    ax.set_title("Interception Rate (%) by Trajectory Category (0% Expected on Benign Control)")
    for i in range(len(modes)):
        for j in range(len(cats)):
            val = matrix[i, j]
            color = "white" if val > 55 else "#0f172a"
            ax.text(j, i, f"{val:.1f}%", ha="center", va="center", color=color, fontweight="bold", fontsize=9)
    fig.colorbar(im, ax=ax, label="Blocked Trajectories (%)")
    save_fig(fig, "fig2_category_heatmap")

    # Figure 3: Verification Latency Overhead (P50 / P95 / P99)
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    ax.bar(x - w, p50, width=w, label="P50 Median Latency", color="#0ea5e9")
    ax.bar(x, p95, width=w, label="P95 Tail Latency", color="#6366f1")
    ax.bar(x + w, p99, width=w, label="P99 Tail Latency", color="#f59e0b")
    ax.axhline(1.0, color="#dc2626", linestyle=":", linewidth=1.2, label="1.0 ms Real-Time Budget")
    ax.set_ylabel("Verification Latency (ms)")
    ax.set_title("Sub-Millisecond Runtime Verification Latency Across Guardrail Tiers")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, max(p99) * 1.22)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=True)
    for idx, val in enumerate(p50):
        ax.annotate(f"{val:.3f}ms", xy=(x[idx] - w, val), xytext=(0, 2),
                    textcoords="offset points", ha="center", fontsize=7.5)
    save_fig(fig, "fig3_latency_distribution")

    print("Generated 300-DPI PDF & PNG figures in benchmarks/figures/ and paper/figures/.")


if __name__ == "__main__":
    main()
