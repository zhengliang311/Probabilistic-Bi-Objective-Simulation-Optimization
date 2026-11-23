"""Generate 4-panel diagnostic figure summarizing Phase 2 Causal Gates G1-G4."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


RESULTS_DIR = Path(__file__).resolve().parent / "results_gates"


def main() -> None:
    csv_path = RESULTS_DIR / "gates_g1_g4_summary.csv"
    if not csv_path.exists():
        raise FileNotFoundError(csv_path)

    rows = []
    with open(csv_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(r)

    def get(g: str, p: str, m: str) -> dict:
        return next(r for r in rows if r["gate"] == g and r["problem"] == p and r["method"] == m)

    fig, axes = plt.subplots(2, 2, figsize=(13.2, 8.6), dpi=160)

    # Panel A: Gate G1 (logVar3 RMSE on HD-Sparse-20 + HV% on HD-Sparse-20 & Homo-Null-20)
    ax = axes[0, 0]
    g1_methods = ["S-HetMOO", "R1-ZeroRep-S-HetMOO", "Pooled-S-MOO"]
    g1_labels = ["S-HetMOO\n(Micro-Rep)", "R1-ZeroRep\n(POSLS trap)", "Pooled-S-MOO\n(Homosced.)"]
    rmses = [float(get("G1", "HD-Sparse-20", m)["logvar3_rmse_mean"]) for m in g1_methods]
    colors = ["#2B6CB0", "#C05621", "#718096"]
    bars = ax.bar(g1_labels, rmses, color=colors, width=0.52, edgecolor="#1B365D", linewidth=0.8)
    for b, v in zip(bars, rmses):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    s_null = float(get("G1", "Homo-Null-20", "S-HetMOO")["hv_ratio_mean"])
    p_null = float(get("G1", "Homo-Null-20", "Pooled-S-MOO")["hv_ratio_mean"])
    ax.set_title(
        f"Gate G1: Pure-Error Micro-Rep vs r=1 (HD-Sparse-20)\nHomo-Null HV%: S-HetMOO {s_null:.3f} vs Pooled {p_null:.3f}",
        fontsize=10, fontweight="bold",
    )
    ax.set_ylabel("Constraint $\\log\\sigma_3^2$ RMSE (lower = better)", fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel B: Gate G2 (d=50 HD-Sparse-50 Feasible HV% vs SOTA)
    ax = axes[0, 1]
    g2_methods = ["Oracle-Var-S-MOO", "S-HetMOO", "BoTorch-qLogNEHVI", "Tan-GPR-KG-Fixed"]
    g2_labels = ["Oracle-Var\n(Upper Bound)", "S-HetMOO\n(Ours)", "BoTorch\nqLogNEHVI", "Tan-GPR-KG\n(Fixed)"]
    hvs = [float(get("G2", "HD-Sparse-50", m)["hv_ratio_mean"]) for m in g2_methods]
    stds = [float(get("G2", "HD-Sparse-50", m)["hv_ratio_std"]) for m in g2_methods]
    c2 = ["#2F855A", "#2B6CB0", "#D69E2E", "#C53030"]
    bars = ax.bar(g2_labels, hvs, yerr=stds, capsize=4, color=c2, width=0.52, edgecolor="#1B365D", linewidth=0.8)
    for b, v in zip(bars, hvs):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.3f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_title("Gate G2: Massive Discrete Space d=50 (|X|=11^50, N=500)", fontsize=10, fontweight="bold")
    ax.set_ylabel("True Feasible HV Ratio (higher = better)", fontsize=9)
    ax.set_ylim(0.0, max(hvs) + 0.18)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel C: Gate G3 (Explore-Replicate + Stage-3 OCBA on Het-RZDT2 & HD-Sparse-20)
    ax = axes[1, 0]
    x = np.arange(2)
    w = 0.25
    m_g3 = [
        ("S-HetMOO", "S-HetMOO (Full)", "#2B6CB0"),
        ("NoRep-NoOCBA-S-HetMOO", "NoRep + NoOCBA", "#C05621"),
        ("FixedRep3-S-HetMOO", "Fixed r=3 Everywhere", "#718096"),
    ]
    for idx, (mkey, lbl, col) in enumerate(m_g3):
        hv_rz2 = float(get("G3", "Het-RZDT2", mkey)["hv_ratio_mean"])
        hv_hd20 = float(get("G1" if mkey == "S-HetMOO" else "G3", "HD-Sparse-20", mkey)["hv_ratio_mean"])
        cvr_rz2 = float(get("G3", "Het-RZDT2", mkey)["cvr_mean"])
        cvr_hd20 = float(get("G1" if mkey == "S-HetMOO" else "G3", "HD-Sparse-20", mkey)["cvr_mean"])
        vals = [hv_rz2, hv_hd20]
        cvrs = [cvr_rz2, cvr_hd20]
        bs = ax.bar(x + (idx - 1) * w, vals, width=w, color=col, label=lbl, edgecolor="#1B365D", linewidth=0.7)
        for b, v, cv in zip(bs, vals, cvrs):
            ax.text(
                b.get_x() + b.get_width() / 2, v + 0.015, f"{v:.2f}\n(CVR {cv:.2f})",
                ha="center", va="bottom", fontsize=7.5,
            )
    ax.set_xticks(x)
    ax.set_xticklabels(["Het-RZDT2 (d=5)", "HD-Sparse-20 (d=20)"], fontsize=9)
    ax.set_ylim(0.0, 1.18)
    ax.set_ylabel("True Feasible HV Ratio", fontsize=9)
    ax.set_title("Gate G3: Adaptive Explore-Replicate + Stage-3 OCBA", fontsize=10, fontweight="bold")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    # Panel D: Gate G4 (Skewed Tail Calibration CVR & Spectral vs Permuted Control)
    ax = axes[1, 1]
    labels_d = ["Skewed-20\nS-HetMOO", "Skewed-20\nGaussPlugin", "Spectral-30\nDCT (Ours)", "Spectral-30\nBox", "Permuted-30\nDCT", "Permuted-30\nBox"]
    entries_d = [
        get("G4", "HD-Skewed-20", "S-HetMOO"),
        get("G4", "HD-Skewed-20", "GaussPlugin-S-HetMOO"),
        get("G4", "HD-Spectral-30", "S-HetMOO"),
        get("G4", "HD-Spectral-30", "BoxSkeleton-S-HetMOO"),
        get("G4", "HD-Spectral-30-Permuted", "S-HetMOO"),
        get("G4", "HD-Spectral-30-Permuted", "BoxSkeleton-S-HetMOO"),
    ]
    hv_d = [float(e["hv_ratio_mean"]) for e in entries_d]
    cvr_d = [float(e["cvr_mean"]) for e in entries_d]
    cols_d = ["#2B6CB0", "#C53030", "#2F855A", "#A0AEC0", "#805AD5", "#A0AEC0"]
    bs = ax.bar(labels_d, hv_d, color=cols_d, width=0.56, edgecolor="#1B365D", linewidth=0.7)
    for b, v, cv in zip(bs, hv_d, cvr_d):
        ax.text(
            b.get_x() + b.get_width() / 2, v + 0.015, f"HV {v:.2f}\nCVR {cv:.2f}",
            ha="center", va="bottom", fontsize=7.5,
        )
    ax.set_ylim(0.0, max(hv_d) + 0.22)
    ax.set_ylabel("True Feasible HV Ratio", fontsize=9)
    ax.set_title("Gate G4: Non-Gaussian Tail Calibration & Spectral Adversarial Control", fontsize=10, fontweight="bold")
    ax.tick_params(axis="x", labelsize=8)
    ax.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle("S-HetMOO Phase 2 Causal Go/No-Go Gates (N = 500 Evaluations, 5 Independent Seeds)", fontsize=12, fontweight="bold")
    fig.tight_layout()
    out = RESULTS_DIR / "fig_gates_g1_g4.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out}")


if __name__ == "__main__":
    main()
