"""Publication-Grade Operations Research (INFORMS) Figure & LaTeX Table Generator for SHetKG (OR-v14).

Reads strictly verified compact CSVs & JSONs aggregated remotely on HPC from untouched test seeds 200..219:
  - `main_summary.csv`, `wilcoxon_holm.csv`, `trajectories_summary.csv`, `ops_pareto_fronts.json`
  - `abl_summary.csv`, `abl_wilcoxon_holm.csv`

Produces:
  1. Five crisp, publication-grade vector PDF figures (pure serif typography, zero monospace fonts,
     Okabe-Ito colorblind-safe INFORMS palette, clean despined axes, +/-1 SE error bands/bars):
       - figures/fig1_operational_pareto_scaling.pdf
       - figures/fig2_synthetic_scaling_overview.pdf
       - figures/fig3_pareto_efficiency_frontier.pdf
       - figures/fig4_iterative_trajectories.pdf
       - figures/fig5_ablations_sensitivity.pdf
  2. Complete Main & Electronic Companion booktabs LaTeX tables (zero \texttt{}, bold winners,
     exact paired Wilcoxon + Holm-Bonferroni significance markers):
       - tables/tab_operational_main.tex
       - tables/tab_synthetic_n800.tex
       - tables/tab_ablations_main.tex
       - tables/ec_tab_ops_all_budgets.tex
       - tables/ec_tab_synth_all_budgets.tex
       - tables/ec_tab_wilcoxon_holm.tex
       - tables/ec_tab_beta_sensitivity.tex
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------------------
# Strict INFORMS Operations Research Visual Style (pure serif, ZERO monospace)
# ---------------------------------------------------------------------------
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.8,
        "axes.labelsize": 9.5,
        "axes.titlesize": 10.0,
        "axes.titleweight": "bold",
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.0,
        "legend.frameon": True,
        "legend.framealpha": 0.92,
        "legend.edgecolor": "#CCCCCC",
        "grid.color": "#D9D9D9",
        "grid.linestyle": "--",
        "grid.linewidth": 0.55,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)

MAIN_METHODS = [
    "SHetKG",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
]

METHOD_STYLE: Dict[str, Dict[str, Any]] = {
    "SHetKG":            {"color": "#0B3C5D", "marker": "o", "ls": "-",  "lw": 2.3, "ms": 6.0, "zorder": 10, "label": "SHetKG (Proposed)"},
    "BoTorch-qLogNEHVI": {"color": "#D55E00", "marker": "s", "ls": "--", "lw": 1.4, "ms": 4.8, "zorder": 6,  "label": "BoTorch-qLogNEHVI"},
    "SAASBO-cMOO":       {"color": "#009E73", "marker": "^", "ls": "-.", "lw": 1.4, "ms": 5.0, "zorder": 6,  "label": "SAASBO-cMOO"},
    "MORBO-c":           {"color": "#CC79A7", "marker": "D", "ls": ":",  "lw": 1.5, "ms": 4.5, "zorder": 5,  "label": "MORBO-c"},
    "hetGP-cParEGO":     {"color": "#E69F00", "marker": "v", "ls": "--", "lw": 1.4, "ms": 4.8, "zorder": 5,  "label": "hetGP-cParEGO"},
    "SK-MOO-MOCBA":      {"color": "#56B4E9", "marker": "P", "ls": ":",  "lw": 1.4, "ms": 5.0, "zorder": 4,  "label": "SK-MOO-MOCBA"},
}

ABL_METHODS = [
    "SHetKG",
    "SHetKG-Hom",
    "SHetKG-Gauss",
    "SHetKG-Unrep",
    "SHetKG-NoBasis",
    "SHetKG-FixedStage",
]

ABL_SHORT = {
    "SHetKG": "SHetKG",
    "SHetKG-Hom": "No Het.\n(Hom)",
    "SHetKG-Gauss": "No SECTP\n(Gauss)",
    "SHetKG-Unrep": "No Rep.\n(Unrep)",
    "SHetKG-NoBasis": "No Auto\nBasis",
    "SHetKG-FixedStage": "Fixed\nStages",
}

SYNTH_ALL = [
    "Het-RZDT1",
    "Het-RZDT2",
    "Het-RZDT5-Smooth",
    "HD-Sparse-20",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "HD-Skewed-20",
    "Homo-Null-20",
]

OPS_ALL = ["ED-Staff-24", "Microgrid-BESS-24"]


def _style_ax(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(True, alpha=0.65)
    ax.tick_params(direction="out", length=3.5, width=0.7)


def _read_csv_map(path: Path) -> Dict[Tuple[str, int, str], Dict[str, str]]:
    out: Dict[Tuple[str, int, str], Dict[str, str]] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["problem"], int(r["budget"]), r["method"])] = r
    return out


def _read_wilcox_map(path: Path) -> Dict[Tuple[str, int, str], Dict[str, str]]:
    out: Dict[Tuple[str, int, str], Dict[str, str]] = {}
    if not path.exists():
        return out
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["problem"], int(r["budget"]), r["comparator"])] = r
    return out


def _sig_mark(p_holm: float, diff: float) -> str:
    """Return superscript significance symbol for SHetKG vs comparator (positive diff = SHetKG higher HV)."""
    if p_holm < 0.001:
        sym = "***"
    elif p_holm < 0.01:
        sym = "**"
    elif p_holm < 0.05:
        sym = "*"
    else:
        return ""
    return f"$^{{{sym}}}$" if diff > 0 else f"$^{{\\dagger}}$"


def _f(row: Dict[str, str], key: str, default: float = float("nan")) -> float:
    v = row.get(key, "")
    return float(v) if v not in ("", None) else default


def plot_fig1_operational(
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    ops_fronts: Dict[str, Any],
    out_path: Path,
) -> None:
    """Fig 1 (2x2): Operational HV & CVR scaling (top) + Verified OOS Pareto fronts at N=800 (bottom)."""
    fig, axes = plt.subplots(2, 2, figsize=(10.4, 7.2), dpi=300)
    budgets = [300, 500, 800]

    titles_top = [
        "(a) ED-Staff-24: Strict OOS Feasible HV Scaling",
        "(b) Microgrid-BESS-24: Strict OOS Feasible HV Scaling",
    ]
    ylabels_top = ["Strict OOS Feasible HV", "Strict OOS Feasible HV"]

    for col, prob in enumerate(OPS_ALL):
        ax = axes[0, col]
        _style_ax(ax)
        for m in MAIN_METHODS:
            st = METHOD_STYLE[m]
            ys, ses = [], []
            for b in budgets:
                r = main_map.get((prob, b, m))
                if r:
                    ys.append(_f(r, "hv_mean"))
                    n_s = max(_f(r, "n_seeds", 20.0), 1.0)
                    ses.append(_f(r, "hv_std", 0.0) / math.sqrt(n_s))
                else:
                    ys.append(float("nan"))
                    ses.append(0.0)
            ys_a, se_a = np.array(ys), np.array(ses)
            ax.plot(budgets, ys_a, color=st["color"], marker=st["marker"], ls=st["ls"], lw=st["lw"], ms=st["ms"], zorder=st["zorder"], label=st["label"])
            if m == "SHetKG":
                ax.fill_between(budgets, ys_a - se_a, ys_a + se_a, color=st["color"], alpha=0.14, zorder=3)
            else:
                ax.errorbar(budgets, ys_a, yerr=se_a, fmt="none", ecolor=st["color"], elinewidth=0.9, capsize=2.2, alpha=0.75, zorder=st["zorder"] - 1)
        ax.set_title(titles_top[col])
        ax.set_xlabel("Optimization Budget $N$ (Simulations)")
        ax.set_ylabel(ylabels_top[col])
        ax.set_xticks(budgets)
        # Annotate N=800 CVR box cleanly in open whitespace
        lines_cvr = ["$N=800$ OOS CVR:"]
        for m in MAIN_METHODS:
            r = main_map.get((prob, 800, m))
            if r:
                short_m = m.replace("BoTorch-qLogNEHVI", "BoTorch").replace("hetGP-cParEGO", "hetGP").replace("SK-MOO-MOCBA", "SK-MOO").replace("SAASBO-cMOO", "SAASBO")
                lines_cvr.append(f"{short_m}: {100.0*_f(r,'cvr_mean'):.1f}%")
        if col == 0:
            ax.text(
                0.03, 0.97, "\n".join(lines_cvr), transform=ax.transAxes,
                va="top", ha="left", fontsize=7.0,
                bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#CCCCCC", alpha=0.95),
            )
            ax.set_ylim(-0.02, 0.78)
        else:
            ax.text(
                0.03, 0.97, "\n".join(lines_cvr), transform=ax.transAxes,
                va="top", ha="left", fontsize=7.0,
                bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#CCCCCC", alpha=0.95),
            )
            ax.set_ylim(-0.0005, 0.0102)

    # Bottom row: Verified median-seed OOS Pareto fronts at N=800 (zoomed cleanly to trade-off cloud!)
    titles_bot = [
        "(c) ED-Staff-24: Verified OOS Frontier ($N=800$, Median Seed)",
        "(d) Microgrid-BESS-24: Verified OOS Frontier ($N=800$, Median Seed)",
    ]
    xlabels_bot = ["Normalized Daily Staffing Cost ($\\mu_1$)", "Normalized Net Operating Cost ($\\mu_1$)"]
    ylabels_bot = ["Expected Mean Wait Time, hr ($\\mu_2$)", "Normalized Scope-2 Carbon ($\\mu_2$)"]

    for col, prob in enumerate(OPS_ALL):
        ax = axes[1, col]
        _style_ax(ax)
        info = ops_fronts.get(prob, {})
        ref_f = np.asarray(info.get("pooled_ref_front", []), dtype=float)
        if len(ref_f) > 0:
            ax.plot(ref_f[:, 0], ref_f[:, 1], color="#666666", ls="-", lw=1.2, alpha=0.75, label="Pooled Feasible Ref.", zorder=2)
        meds = info.get("median_seed_fronts", {})
        for m in ("SHetKG", "BoTorch-qLogNEHVI", "SAASBO-cMOO", "hetGP-cParEGO", "MORBO-c"):
            entry = meds.get(f"{m}_N800")
            if not entry:
                continue
            f12 = np.asarray(entry["oos_f12"], dtype=float)
            vp = np.asarray(entry["oos_viol_probs"], dtype=float)
            st = METHOD_STYLE[m]
            feas = vp <= 0.05 + 1e-9
            if np.any(feas):
                ff = f12[feas]
                ord_f = np.argsort(ff[:, 0])
                ff = ff[ord_f]
                ax.plot(ff[:, 0], ff[:, 1], color=st["color"], marker=st["marker"], ls="-" if m == "SHetKG" else "--",
                        lw=2.1 if m == "SHetKG" else 1.2, ms=6.2 if m == "SHetKG" else 4.4, zorder=st["zorder"], label=st["label"])
            if np.any(~feas):
                inf = f12[~feas]
                ax.scatter(inf[:, 0], inf[:, 1], facecolors="none", edgecolors=st["color"], marker=st["marker"], s=28, lw=1.0, alpha=0.75, zorder=3)
        if col == 0:
            ax.set_xlim(1.06, 1.44)
            ax.set_ylim(0.00, 0.165)
            ax.text(0.97, 0.96, "Filled: $\\hat{p}_{\\mathrm{OOS}}\\leq 0.05$\nOpen: Infeasible\nHV Ref.: $(1.55, 1.50)$",
                    transform=ax.transAxes, va="top", ha="right", fontsize=7.2,
                    bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#CCCCCC", alpha=0.94))
        else:
            hv_ref = info.get("hv_ref")
            if hv_ref:
                ax.axvline(hv_ref[0], color="#AAAAAA", ls=":", lw=0.9)
            ax.set_xlim(1.185, 1.365)
            ax.set_ylim(0.935, 1.095)
            ax.text(0.03, 0.96, "Filled: $\\hat{p}_{\\mathrm{OOS}}\\leq 0.05$\nOpen: Infeasible\nHV Ref.: $(1.30, 1.15)$",
                    transform=ax.transAxes, va="top", ha="left", fontsize=7.2,
                    bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor="#CCCCCC", alpha=0.94))
        ax.set_title(titles_bot[col])
        ax.set_xlabel(xlabels_bot[col])
        ax.set_ylabel(ylabels_bot[col])

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, bbox_to_anchor=(0.5, 0.995), frameon=True, fontsize=8.2)
    fig.tight_layout(rect=[0, 0, 1, 0.945])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig2_synthetic_scaling(
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    out_path: Path,
) -> None:
    """Fig 2 (2x3): Multi-budget feasible HV ratio across six representative synthetic regimes."""
    probs = [
        "Het-RZDT2",
        "HD-Sparse-50",
        "HD-Nonlin-20",
        "HD-Spectral-30",
        "HD-Spectral-30-Permuted",
        "HD-Skewed-20",
    ]
    budgets = [300, 500, 800]
    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.2), dpi=300)
    tags = ["(a)", "(b)", "(c)", "(d)", "(e)", "(f)"]

    for idx, (ax, prob) in enumerate(zip(axes.ravel(), probs)):
        _style_ax(ax)
        for m in MAIN_METHODS:
            st = METHOD_STYLE[m]
            ys, ses = [], []
            for b in budgets:
                r = main_map.get((prob, b, m))
                if r:
                    ys.append(100.0 * _f(r, "hv_mean"))
                    n_s = max(_f(r, "n_seeds", 20.0), 1.0)
                    ses.append(100.0 * _f(r, "hv_std", 0.0) / math.sqrt(n_s))
                else:
                    ys.append(float("nan"))
                    ses.append(0.0)
            ys_a, se_a = np.array(ys), np.array(ses)
            ax.plot(budgets, ys_a, color=st["color"], marker=st["marker"], ls=st["ls"], lw=st["lw"], ms=st["ms"], zorder=st["zorder"], label=st["label"])
            if m == "SHetKG":
                ax.fill_between(budgets, ys_a - se_a, ys_a + se_a, color=st["color"], alpha=0.14, zorder=3)
            else:
                ax.errorbar(budgets, ys_a, yerr=se_a, fmt="none", ecolor=st["color"], elinewidth=0.8, capsize=2.0, alpha=0.7)
        ax.set_title(f"{tags[idx]} {prob}")
        ax.set_xticks(budgets)
        if idx >= 3:
            ax.set_xlabel("Optimization Budget $N$")
        if idx % 3 == 0:
            ax.set_ylabel("Feasible HV Ratio (%)")
        r_sh = main_map.get((prob, 800, "SHetKG"))
        if r_sh:
            ax.text(
                0.97, 0.06,
                f"SHetKG ($N=800$):\nHV={100*_f(r_sh,'hv_mean'):.1f}%, CVR={100*_f(r_sh,'cvr_mean'):.1f}%",
                transform=ax.transAxes, va="bottom", ha="right", fontsize=7.2,
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#0B3C5D", alpha=0.92),
            )

    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=6, bbox_to_anchor=(0.5, 0.995), frameon=True, fontsize=8.2)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig3_efficiency_frontier(
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    out_path: Path,
) -> None:
    """Fig 3 (1x2): 10-problem aggregate HV vs CVR (left) and Log-Var RMSE vs Runtime (right) at N=800."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1), dpi=300)
    _style_ax(ax1)
    _style_ax(ax2)

    for m in MAIN_METHODS:
        st = METHOD_STYLE[m]
        hvs, cvrs, lvs, walls = [], [], [], []
        for prob in SYNTH_ALL:
            r = main_map.get((prob, 800, m))
            if not r:
                continue
            hvs.append(100.0 * _f(r, "hv_mean"))
            cvrs.append(100.0 * _f(r, "cvr_mean"))
            if r.get("lv3_rmse") not in ("", None):
                lvs.append(_f(r, "lv3_rmse"))
            walls.append(_f(r, "wall_sec_mean"))
        if not hvs:
            continue
        hv_m, cvr_m = float(np.mean(hvs)), float(np.mean(cvrs))
        ax1.scatter(cvr_m, hv_m, color=st["color"], marker=st["marker"], s=105 if m == "SHetKG" else 68, zorder=st["zorder"], label=st["label"], edgecolors="white", linewidths=0.7)
        off1 = {
            "SHetKG": (8, -2),
            "BoTorch-qLogNEHVI": (-46, -12),
            "SAASBO-cMOO": (-46, 5),
            "MORBO-c": (7, 2),
            "hetGP-cParEGO": (7, -3),
            "SK-MOO-MOCBA": (7, -2),
        }[m]
        short_lbl = m.replace("-qLogNEHVI", "").replace("-cParEGO", "").replace("-MOCBA", "").replace("-cMOO", "")
        ax1.annotate(short_lbl, (cvr_m, hv_m), textcoords="offset points", xytext=off1,
                     fontsize=8.2, fontweight="bold" if m == "SHetKG" else "normal", color=st["color"])
        if lvs and walls:
            lv_m, w_m = float(np.mean(lvs)), float(np.mean(walls))
            ax2.scatter(w_m, lv_m, color=st["color"], marker=st["marker"], s=105 if m == "SHetKG" else 68, zorder=st["zorder"], edgecolors="white", linewidths=0.7)
            off2 = {
                "SHetKG": (8, -2),
                "BoTorch-qLogNEHVI": (-48, -3),
                "SAASBO-cMOO": (-50, -3),
                "MORBO-c": (7, -3),
                "hetGP-cParEGO": (7, 2),
                "SK-MOO-MOCBA": (7, -2),
            }[m]
            ax2.annotate(short_lbl, (w_m, lv_m), textcoords="offset points", xytext=off2,
                         fontsize=8.2, fontweight="bold" if m == "SHetKG" else "normal", color=st["color"])

    ax1.axvline(5.0, color="#888888", ls=":", lw=0.9)
    ax1.set_xlim(0.7, 11.8)
    ax1.set_ylim(88.0, 97.2)
    ax1.set_title("(a) 10-Problem Mean Feasible HV vs. CVR ($N=800$)")
    ax1.set_xlabel("Mean Infeasible Recommendation Rate, CVR (%) — Lower Is Better")
    ax1.set_ylabel("Mean Feasible HV Ratio (%) — Higher Is Better")

    ax2.set_xscale("log")
    ax2.set_xlim(110, 6200)
    ax2.set_ylim(0.56, 1.49)
    ax2.set_title("(b) Constraint Log-Variance Accuracy vs. Runtime ($N=800$)")
    ax2.set_xlabel("Mean Single-Core Optimization Wall Time, s (Log Scale)")
    ax2.set_ylabel("Mean Constraint Log-Variance RMSE — Lower Is Better")

    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig4_trajectories(
    traj_rows: List[Dict[str, str]],
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    out_path: Path,
) -> None:
    """Fig 4 (2x3): Iterative HV, GD, IGD, and CVR trajectories of SHetKG at N=800 vs physical evaluations."""
    by_prob: Dict[str, List[Dict[str, str]]] = defaultdict(list)
    for r in traj_rows:
        if r["method"] == "SHetKG" and int(r["budget"]) == 800:
            by_prob[r["problem"]].append(r)
    for k in by_prob:
        by_prob[k].sort(key=lambda x: int(x["evals"]))

    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.2), dpi=300)
    synth_sel = ["Het-RZDT2", "HD-Sparse-50", "HD-Spectral-30", "HD-Skewed-20", "Homo-Null-20"]
    pal = ["#0B3C5D", "#009E73", "#D55E00", "#CC79A7", "#E69F00"]

    # (a) Synthetic HV trajectories
    ax = axes[0, 0]
    _style_ax(ax)
    for prob, col in zip(synth_sel, pal):
        pts = by_prob.get(prob, [])
        if not pts:
            continue
        xs = [int(p["evals"]) for p in pts]
        ys = [100.0 * _f(p, "hv_mean") for p in pts]
        ses = [100.0 * _f(p, "hv_se", 0.0) for p in pts]
        ax.plot(xs, ys, marker="o", ms=3.5, lw=1.6, color=col, label=prob)
        ax.fill_between(xs, np.array(ys) - np.array(ses), np.array(ys) + np.array(ses), color=col, alpha=0.10)
    ax.set_title("(a) Synthetic Feasible HV Convergence")
    ax.set_xlabel("Physical Simulation Evaluations $t$")
    ax.set_ylabel("Feasible HV Ratio (%)")
    ax.legend(fontsize=7.0, loc="lower right")

    # (b) Synthetic GD trajectories (log scale)
    ax = axes[0, 1]
    _style_ax(ax)
    for prob, col in zip(synth_sel, pal):
        pts = by_prob.get(prob, [])
        xs = [int(p["evals"]) for p in pts if p.get("gd_mean") not in ("", None)]
        ys = [_f(p, "gd_mean") for p in pts if p.get("gd_mean") not in ("", None)]
        if xs:
            ax.plot(xs, ys, marker="s", ms=3.3, lw=1.5, color=col, label=prob)
    ax.set_yscale("log")
    ax.set_title("(b) Synthetic Generational Distance (GD)")
    ax.set_xlabel("Physical Simulation Evaluations $t$")
    ax.set_ylabel("Feasible GD (Log Scale)")

    # (c) Synthetic IGD trajectories (log scale)
    ax = axes[0, 2]
    _style_ax(ax)
    for prob, col in zip(synth_sel, pal):
        pts = by_prob.get(prob, [])
        xs = [int(p["evals"]) for p in pts if p.get("igd_mean") not in ("", None)]
        ys = [_f(p, "igd_mean") for p in pts if p.get("igd_mean") not in ("", None)]
        if xs:
            ax.plot(xs, ys, marker="^", ms=3.5, lw=1.5, color=col, label=prob)
    ax.set_yscale("log")
    ax.set_title("(c) Synthetic Inverted GD (IGD)")
    ax.set_xlabel("Physical Simulation Evaluations $t$")
    ax.set_ylabel("Feasible IGD (Log Scale)")

    # (d) 10-problem aggregate HV & CVR vs evaluations
    ax = axes[1, 0]
    _style_ax(ax)
    ev_grid = sorted({int(p["evals"]) for prob in SYNTH_ALL for p in by_prob.get(prob, [])})
    agg_hv, agg_cvr = [], []
    for ev in ev_grid:
        hs = [100.0 * _f(p, "hv_mean") for prob in SYNTH_ALL for p in by_prob.get(prob, []) if int(p["evals"]) == ev]
        cs = [100.0 * _f(p, "cvr_mean") for prob in SYNTH_ALL for p in by_prob.get(prob, []) if int(p["evals"]) == ev]
        agg_hv.append(float(np.mean(hs)) if hs else float("nan"))
        agg_cvr.append(float(np.mean(cs)) if cs else float("nan"))
    l1, = ax.plot(ev_grid, agg_hv, color="#0B3C5D", marker="o", lw=2.0, ms=4.5, label="Mean HV (left)")
    ax.set_title("(d) 10-Problem Mean HV & CVR Trajectory")
    ax.set_xlabel("Physical Simulation Evaluations $t$")
    ax.set_ylabel("Mean Feasible HV Ratio (%)", color="#0B3C5D")
    ax_r = ax.twinx()
    ax_r.spines["top"].set_visible(False)
    l2, = ax_r.plot(ev_grid, agg_cvr, color="#D55E00", marker="s", ls="--", lw=1.5, ms=4.0, label="Mean CVR (right)")
    ax_r.set_ylabel("Mean CVR (%)", color="#D55E00")
    ax.legend([l1, l2], ["Mean HV (left)", "Mean CVR (right)"], fontsize=7.0, loc="center right")

    # (e) & (f) Operational OOS HV & CVR trajectories vs strongest external N=800 baseline
    for c_i, (prob, title) in enumerate([
        ("ED-Staff-24", "(e) ED-Staff-24 OOS Trajectory"),
        ("Microgrid-BESS-24", "(f) Microgrid-BESS-24 OOS Trajectory"),
    ]):
        ax = axes[1, 1 + c_i]
        _style_ax(ax)
        pts = by_prob.get(prob, [])
        xs = [int(p["evals"]) for p in pts]
        ys = [_f(p, "hv_mean") for p in pts]
        ses = [_f(p, "hv_se", 0.0) for p in pts]
        cs = [100.0 * _f(p, "cvr_mean") for p in pts]
        hdls, lbls = [], []
        if xs:
            lhv, = ax.plot(xs, ys, color="#0B3C5D", marker="o", lw=2.0, ms=4.5, label="SHetKG OOS HV")
            ax.fill_between(xs, np.array(ys) - np.array(ses), np.array(ys) + np.array(ses), color="#0B3C5D", alpha=0.14)
            hdls.append(lhv); lbls.append("SHetKG OOS HV (left)")
        ext_vals = [(_f(main_map[(prob, 800, m)], "hv_mean"), m) for m in MAIN_METHODS[1:] if (prob, 800, m) in main_map]
        if ext_vals:
            best_hv, best_m = max(ext_vals, key=lambda t: t[0])
            lref = ax.axhline(best_hv, color="#555555", ls=":", lw=1.2)
            hdls.append(lref); lbls.append(f"Best Ext. ({best_m.split('-')[0]} $N=800$)")
        ax.set_title(title)
        ax.set_xlabel("Physical Simulation Evaluations $t$")
        ax.set_ylabel("Strict OOS Feasible HV", color="#0B3C5D")
        ax_r = ax.twinx()
        ax_r.spines["top"].set_visible(False)
        if xs:
            lcv, = ax_r.plot(xs, cs, color="#D55E00", marker="s", ls="--", lw=1.3, ms=3.8)
            hdls.append(lcv); lbls.append("SHetKG CVR (right)")
        ax_r.set_ylabel("OOS CVR (%)", color="#D55E00")
        if c_i == 0:
            ax.set_ylim(0.04, 0.62)
            ax_r.set_ylim(10, 56)
            ax.legend(hdls, lbls, fontsize=6.5, loc="lower right")
        else:
            ax.set_ylim(0.0004, 0.0088)
            ax_r.set_ylim(28, 96)
            ax.legend(hdls, lbls, fontsize=6.5, loc="upper right")

    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_fig5_ablations_sensitivity(
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    abl_map: Dict[Tuple[str, int, str], Dict[str, str]],
    out_path: Path,
) -> None:
    """Fig 5 (1x2): Surgical Pillar Knockouts (left) + Risk-Tolerance Beta Sensitivity (right)."""
    combined = dict(main_map)
    combined.update(abl_map)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.2), dpi=300)
    _style_ax(ax1)
    _style_ax(ax2)

    # Panel (a): Normalized relative HV drop across 4 diagnostic regimes at N=500
    regimes = ["ED-Staff-24", "Microgrid-BESS-24", "HD-Sparse-50", "HD-Spectral-30", "HD-Skewed-20"]
    reg_cols = ["#0B3C5D", "#D55E00", "#009E73", "#CC79A7", "#E69F00"]
    knockouts = ABL_METHODS[1:]  # Hom, Gauss, Unrep, NoBasis, FixedStage
    x = np.arange(len(knockouts))
    w = 0.15
    for r_idx, (prob, col) in enumerate(zip(regimes, reg_cols)):
        base_r = combined.get((prob, 500, "SHetKG"))
        if not base_r:
            continue
        base_hv = max(_f(base_r, "hv_mean"), 1e-9)
        rel_deltas = []
        for km in knockouts:
            kr = combined.get((prob, 500, km))
            if kr:
                rel_deltas.append(100.0 * (_f(kr, "hv_mean") - base_hv) / base_hv)
            else:
                rel_deltas.append(0.0)
        ax1.bar(x + (r_idx - 2) * w, rel_deltas, width=w, color=col, alpha=0.88, label=prob, edgecolor="white", linewidth=0.4)
    ax1.axhline(0.0, color="#222222", lw=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels([ABL_SHORT[k] for k in knockouts], fontsize=8.0)
    ax1.set_ylim(-36.0, 19.0)
    ax1.set_ylabel("Relative Feasible HV Change vs. SHetKG (%)")
    ax1.set_title("(a) Surgical Component Knockouts at $N=500$")
    ax1.legend(fontsize=7.2, ncol=2, loc="lower right")

    # Panel (b): Risk-tolerance beta sensitivity on ED-Staff-24, Microgrid-BESS-24, HD-Skewed-20, Het-RZDT2 at N=500
    betas = [(0.15, "SHetKG-Beta15"), (0.20, "SHetKG-Beta20"), (0.25, "SHetKG"), (0.30, "SHetKG-Beta30")]
    b_probs = [
        ("ED-Staff-24", "#0B3C5D", "o"),
        ("Microgrid-BESS-24", "#D55E00", "D"),
        ("HD-Skewed-20", "#009E73", "s"),
        ("Het-RZDT2", "#CC79A7", "^"),
    ]
    for prob, col, mk in b_probs:
        xs_b, hv_b, cvr_b = [], [], []
        for bv, mname in betas:
            r = combined.get((prob, 500, mname))
            if r:
                xs_b.append(100.0 * (1.0 - bv))
                hv_b.append(100.0 * _f(r, "hv_mean"))
                cvr_b.append(100.0 * _f(r, "cvr_mean"))
        if xs_b:
            ax2.plot(xs_b, cvr_b, color=col, marker=mk, lw=1.8, ms=5.8, label=f"{prob}")
    ax2.axvline(75.0, color="#0B3C5D", ls=":", lw=1.1, label="Default $1-\\beta = 75\\%$")
    ax2.set_ylim(-2.0, 62.0)
    ax2.set_xticks([70, 75, 80, 85])
    ax2.set_title("(b) Frontier Reliability vs. Certification Bar $1-\\beta$ ($N=500$)")
    ax2.set_xlabel("Certification Confidence Threshold $1-\\beta$ (%)")
    ax2.set_ylabel("Mean Infeasible Recommendation Rate, CVR (%)")
    ax2.legend(fontsize=7.2, ncol=2, loc="upper center")

    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def write_latex_tables(
    main_map: Dict[Tuple[str, int, str], Dict[str, str]],
    main_w: Dict[Tuple[str, int, str], Dict[str, str]],
    abl_map: Dict[Tuple[str, int, str], Dict[str, str]],
    abl_w: Dict[Tuple[str, int, str], Dict[str, str]],
    tables_dir: Path,
) -> None:
    """Emit all Main & EC booktabs LaTeX tables with zero manual transcription."""
    tables_dir.mkdir(parents=True, exist_ok=True)
    combined = dict(main_map)
    combined.update(abl_map)

    # 1) Main Table: Operational Case Studies (ED-Staff-24 & Microgrid-BESS-24, N=300, 500, 800)
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Out-of-sample operational performance on ED-Staff-24 and Microgrid-BESS-24 across optimization budgets $N\in\{300,500,800\}$ (20 paired macroreplications; $1{,}000$ paired OOS scenarios per returned policy).}",
        r"\label{tab:operational_main}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{@{}llcccccc@{}}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{$N=300$} & \multicolumn{2}{c}{$N=500$} & \multicolumn{2}{c}{$N=800$} \\",
        r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}\cmidrule(lr){7-8}",
        r"Problem & Method & OOS HV ($\uparrow$) & CVR \% ($\downarrow$) & OOS HV ($\uparrow$) & CVR \% ($\downarrow$) & OOS HV ($\uparrow$) & CVR \% ($\downarrow$) \\",
        r"\midrule",
    ]
    for p_idx, prob in enumerate(OPS_ALL):
        prec = 4 if prob == "ED-Staff-24" else 5
        best_hv = {b: max((_f(main_map[(prob, b, m)], "hv_mean") for m in MAIN_METHODS if (prob, b, m) in main_map), default=-1.0) for b in (300, 500, 800)}
        best_cvr = {b: min((_f(main_map[(prob, b, m)], "cvr_mean") for m in MAIN_METHODS if (prob, b, m) in main_map), default=2.0) for b in (300, 500, 800)}
        for m_i, m in enumerate(MAIN_METHODS):
            p_lbl = prob if m_i == 0 else ""
            row_cells = [p_lbl, (r"\textbf{" + m + "}") if m == "SHetKG" else m]
            for b in (300, 500, 800):
                r = main_map.get((prob, b, m))
                if not r:
                    row_cells.extend(["---", "---"])
                    continue
                hv = _f(r, "hv_mean")
                cvr = 100.0 * _f(r, "cvr_mean")
                sig = ""
                if m != "SHetKG" and (prob, b, m) in main_w:
                    wr = main_w[(prob, b, m)]
                    sig = _sig_mark(_f(wr, "hv_p_holm", 1.0), _f(wr, "hv_diff", 0.0))
                hv_s = f"{hv:.{prec}f}{sig}"
                if abs(hv - best_hv[b]) <= 1e-9:
                    hv_s = r"\textbf{" + hv_s + "}"
                cvr_s = f"{cvr:.1f}"
                if abs(_f(r, "cvr_mean") - best_cvr[b]) <= 1e-9:
                    cvr_s = r"\textbf{" + cvr_s + "}"
                row_cells.extend([hv_s, cvr_s])
            lines.append(" & ".join(row_cells) + r" \\")
        if p_idx == 0:
            lines.append(r"\midrule")
    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize",
            r"\textit{Notes.} Bold marks best column value per problem. Superscripts $*, **, ***$ denote two-sided paired Wilcoxon Holm-adjusted $p<0.05, 0.01, 0.001$ in favor of SHetKG over the comparator in OOS HV; $\dagger$ denotes a Holm-significant comparator advantage.",
            r"\end{minipage}",
            r"\end{table}",
        ]
    )
    (tables_dir / "tab_operational_main.tex").write_text("\n".join(lines), encoding="utf-8")

    # 2) Main Table: Synthetic 10-Problem Suite at N=800
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Ten-problem synthetic benchmark comparison at optimization budget $N=800$ (20 paired macroreplications): feasible hypervolume ratio HV (\%) and constraint violation rate CVR (\%).}",
        r"\label{tab:synthetic_n800}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\begin{tabular}{@{}lcccccc@{}}",
        r"\toprule",
        r"Benchmark & \begin{tabular}[c]{@{}c@{}}\textbf{SHetKG}\\(Proposed)\end{tabular} & \begin{tabular}[c]{@{}c@{}}BoTorch-\\qLogNEHVI\end{tabular} & \begin{tabular}[c]{@{}c@{}}SAASBO-\\cMOO\end{tabular} & MORBO-c & \begin{tabular}[c]{@{}c@{}}hetGP-\\cParEGO\end{tabular} & \begin{tabular}[c]{@{}c@{}}SK-MOO-\\MOCBA\end{tabular} \\",
        r"\midrule",
    ]
    agg_hv = defaultdict(list)
    agg_cvr = defaultdict(list)
    for prob in SYNTH_ALL:
        best_hv = max((_f(main_map[(prob, 800, m)], "hv_mean") for m in MAIN_METHODS if (prob, 800, m) in main_map), default=-1.0)
        cells = [prob]
        for m in MAIN_METHODS:
            r = main_map.get((prob, 800, m))
            if not r:
                cells.append("---")
                continue
            hv = 100.0 * _f(r, "hv_mean")
            cvr = 100.0 * _f(r, "cvr_mean")
            agg_hv[m].append(hv)
            agg_cvr[m].append(cvr)
            sig = ""
            if m != "SHetKG" and (prob, 800, m) in main_w:
                wr = main_w[(prob, 800, m)]
                sig = _sig_mark(_f(wr, "hv_p_holm", 1.0), _f(wr, "hv_diff", 0.0))
            txt = f"{hv:.2f}{sig} ({cvr:.1f})"
            if abs(_f(r, "hv_mean") - best_hv) <= 1e-9:
                txt = r"\textbf{" + txt + "}"
            cells.append(txt)
        lines.append(" & ".join(cells) + r" \\")
    lines.append(r"\midrule")
    mean_cells = [r"\textbf{10-Problem Mean}"]
    best_agg = max((float(np.mean(agg_hv[m])) for m in MAIN_METHODS if agg_hv[m]), default=-1.0)
    for m in MAIN_METHODS:
        if agg_hv[m]:
            mhv, mcvr = float(np.mean(agg_hv[m])), float(np.mean(agg_cvr[m]))
            txt = f"{mhv:.2f} ({mcvr:.2f})"
            if abs(mhv - best_agg) <= 1e-9:
                txt = r"\textbf{" + txt + "}"
            mean_cells.append(txt)
        else:
            mean_cells.append("---")
    lines.append(" & ".join(mean_cells) + r" \\")
    lines.extend(
        [
            r"\bottomrule",
            r"\end{tabular}",
            r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize",
            r"\textit{Notes.} Each cell reports mean feasible HV ratio (\%) followed by mean CVR (\%) in parentheses. Bold marks highest HV per row. Superscripts $*, **, ***$ indicate Holm-adjusted paired Wilcoxon $p<0.05, 0.01, 0.001$ favoring SHetKG; $\dagger$ indicates comparator advantage.",
            r"\end{minipage}",
            r"\end{table}",
        ]
    )
    (tables_dir / "tab_synthetic_n800.tex").write_text("\n".join(lines), encoding="utf-8")

    # 3) Main Table: Clean Component Ablations at N=500
    abl_probs = ["ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2", "HD-Sparse-50", "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20"]
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Surgical single-flag internal component ablations at $N=500$ (20 paired macroreplications): feasible HV (raw OOS HV for operational cases; \% ratio for synthetics) and CVR (\%) in parentheses.}",
        r"\label{tab:ablations_main}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{2.4pt}",
        r"\begin{tabular}{@{}lcccccc@{}}",
        r"\toprule",
        r"Problem & \begin{tabular}[c]{@{}c@{}}\textbf{SHetKG}\\(Full)\end{tabular} & \begin{tabular}[c]{@{}c@{}}SHetKG-\\Hom\end{tabular} & \begin{tabular}[c]{@{}c@{}}SHetKG-\\Gauss\end{tabular} & \begin{tabular}[c]{@{}c@{}}SHetKG-\\Unrep\end{tabular} & \begin{tabular}[c]{@{}c@{}}SHetKG-\\NoBasis\end{tabular} & \begin{tabular}[c]{@{}c@{}}SHetKG-\\FixedStage\end{tabular} \\",
        r"\midrule",
    ]
    for prob in abl_probs:
        is_ops = prob in OPS_ALL
        best_hv = max((_f(combined[(prob, 500, m)], "hv_mean") for m in ABL_METHODS if (prob, 500, m) in combined), default=-1.0)
        cells = [prob]
        for m in ABL_METHODS:
            r = combined.get((prob, 500, m))
            if not r:
                cells.append("---")
                continue
            hv_raw = _f(r, "hv_mean")
            cvr = 100.0 * _f(r, "cvr_mean")
            sig = ""
            if m != "SHetKG" and (prob, 500, m) in abl_w:
                wr = abl_w[(prob, 500, m)]
                sig = _sig_mark(_f(wr, "hv_p_holm", 1.0), _f(wr, "hv_diff", 0.0))
            if is_ops:
                prec = 4 if prob == "ED-Staff-24" else 5
                txt = f"{hv_raw:.{prec}f}{sig} ({cvr:.1f})"
            else:
                txt = f"{100.0*hv_raw:.2f}{sig} ({cvr:.1f})"
            if abs(hv_raw - best_hv) <= 1e-9:
                txt = r"\textbf{" + txt + "}"
            cells.append(txt)
        lines.append(" & ".join(cells) + r" \\")
    lines.extend([
        r"\bottomrule",
        r"\end{tabular}",
        r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize",
        r"\textit{Notes.} Bold marks highest feasible HV per row. Superscripts $*, **, ***$ indicate two-sided paired Wilcoxon Holm-adjusted $p<0.05, 0.01, 0.001$ favoring full SHetKG over the ablated variant; $\dagger$ indicates a Holm-significant advantage for the ablated variant.",
        r"\end{minipage}",
        r"\end{table}",
    ])
    (tables_dir / "tab_ablations_main.tex").write_text("\n".join(lines), encoding="utf-8")

    # 4) EC Extended Operational Table (HV, SD, GD, IGD, CVR, n_rec, rep, Wall Time)
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Complete operational metrics on ED-Staff-24 and Microgrid-BESS-24 across $N\in\{300,500,800\}$ (20 paired macroreplications).}",
        r"\label{ec:tab:ops_all}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.2pt}",
        r"\begin{tabular}{@{}lllrrrrrrr@{}}",
        r"\toprule",
        r"Problem & $N$ & Method & OOS HV & SD & CVR \% & GD & IGD & $|\widehat{\mathcal{P}}|$ & Wall (s) \\",
        r"\midrule",
    ]
    for prob in OPS_ALL:
        prec = 4 if prob == "ED-Staff-24" else 5
        for b in (300, 500, 800):
            for m in MAIN_METHODS:
                r = main_map.get((prob, b, m))
                if not r:
                    continue
                gd_s = f"{_f(r,'gd_mean'):.4f}" if r.get("gd_mean") not in ("", None) else "---"
                igd_s = f"{_f(r,'igd_mean'):.4f}" if r.get("igd_mean") not in ("", None) else "---"
                lines.append(
                    f"{prob} & {b} & {m} & {_f(r,'hv_mean'):.{prec}f} & {_f(r,'hv_std'):.{prec}f} & "
                    f"{100*_f(r,'cvr_mean'):.1f} & {gd_s} & {igd_s} & {_f(r,'n_rec_mean'):.1f} & {_f(r,'wall_sec_mean'):.1f} \\\\"
                )
            lines.append(r"\addlinespace[2pt]")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    (tables_dir / "ec_tab_ops_all_budgets.tex").write_text("\n".join(lines), encoding="utf-8")

    # 5) EC Extended Synthetic Table (N=300, 500, 800 with GD, IGD, LV3 RMSE)
    lines = [
        r"{\scriptsize\setlength{\tabcolsep}{2.8pt}",
        r"\begin{longtable}{@{}lllrrrrrrr@{}}",
        r"\caption{Complete multi-budget synthetic benchmark metrics across all ten problems and budgets $N\in\{300,500,800\}$ (20 paired macroreplications).}\label{ec:tab:synth_all}\\",
        r"\toprule",
        r"Benchmark & $N$ & Method & HV \% & SD \% & CVR \% & GD & IGD & LV3 RMSE & Wall (s) \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"Benchmark & $N$ & Method & HV \% & SD \% & CVR \% & GD & IGD & LV3 RMSE & Wall (s) \\",
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
    ]
    for prob in SYNTH_ALL:
        for b in (300, 500, 800):
            for m in MAIN_METHODS:
                r = main_map.get((prob, b, m))
                if not r:
                    continue
                gd_s = f"{_f(r,'gd_mean'):.4f}" if r.get("gd_mean") not in ("", None) else "---"
                igd_s = f"{_f(r,'igd_mean'):.4f}" if r.get("igd_mean") not in ("", None) else "---"
                lv_s = f"{_f(r,'lv3_rmse'):.3f}" if r.get("lv3_rmse") not in ("", None) else "---"
                lines.append(
                    f"{prob} & {b} & {m} & {100*_f(r,'hv_mean'):.2f} & {100*_f(r,'hv_std'):.2f} & "
                    f"{100*_f(r,'cvr_mean'):.1f} & {gd_s} & {igd_s} & {lv_s} & {_f(r,'wall_sec_mean'):.1f} \\\\"
                )
    lines.append(r"\end{longtable}}")
    (tables_dir / "ec_tab_synth_all_budgets.tex").write_text("\n".join(lines), encoding="utf-8")

    # 6) EC Paired Wilcoxon-Holm Summary at N=800
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Exact paired two-sided Wilcoxon signed-rank tests with Holm--Bonferroni family-wise adjustment comparing SHetKG against each external comparator at $N=800$ (20 paired macroreplications).}",
        r"\label{ec:tab:wilcoxon_holm}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.0pt}",
        r"\begin{tabular}{@{}lccccc@{}}",
        r"\toprule",
        r"Problem & BoTorch-qLogNEHVI & SAASBO-cMOO & MORBO-c & hetGP-cParEGO & SK-MOO-MOCBA \\",
        r"\midrule",
    ]
    for prob in OPS_ALL + SYNTH_ALL:
        cells = [prob]
        for m in MAIN_METHODS[1:]:
            wr = main_w.get((prob, 800, m))
            if not wr:
                cells.append("---")
                continue
            p_h = _f(wr, "hv_p_holm", 1.0)
            d = _f(wr, "hv_diff", 0.0)
            sgn = "+" if d >= 0 else "-"
            cells.append(f"{sgn} ($p={p_h:.4f}$)")
        lines.append(" & ".join(cells) + r" \\")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    (tables_dir / "ec_tab_wilcoxon_holm.tex").write_text("\n".join(lines), encoding="utf-8")

    # 7) EC Risk-Tolerance Beta Sensitivity Table at N=500
    lines = [
        r"\begin{table}[tbp]",
        r"\centering",
        r"\caption{Sensitivity of \SHetKG{} to frontier risk tolerance $\beta\in\{0.15,0.20,0.25,0.30\}$ (certification confidence $1-\beta\in\{0.85,0.80,0.75,0.70\}$) at $N=500$ across 20 paired macroreplications.}",
        r"\label{ec:tab:beta_sens}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{4.0pt}",
        r"\begin{tabular}{@{}llrrrrr@{}}",
        r"\toprule",
        r"Problem & $\beta$ ($1-\beta$) & Feasible HV & SD & CVR \% & $|\widehat{\mathcal{P}}|$ & Seq.\ Reps \\",
        r"\midrule",
    ]
    for prob in ("ED-Staff-24", "Microgrid-BESS-24", "HD-Skewed-20", "Het-RZDT2"):
        is_ops = prob in OPS_ALL
        for bv, mname in [(0.15, "SHetKG-Beta15"), (0.20, "SHetKG-Beta20"), (0.25, "SHetKG"), (0.30, "SHetKG-Beta30")]:
            r = combined.get((prob, 500, mname))
            if not r:
                continue
            hv_v = _f(r, "hv_mean") if is_ops else 100.0 * _f(r, "hv_mean")
            sd_v = _f(r, "hv_std") if is_ops else 100.0 * _f(r, "hv_std")
            prec = (4 if prob == "ED-Staff-24" else 5) if is_ops else 2
            lbl = f"{bv:.2f} ({1-bv:.2f})" + ("*" if bv == 0.25 else "")
            lines.append(
                f"{prob} & {lbl} & {hv_v:.{prec}f} & {sd_v:.{prec}f} & {100*_f(r,'cvr_mean'):.1f} & {_f(r,'n_rec_mean'):.1f} & {_f(r,'rep_mean'):.1f} \\\\"
            )
        lines.append(r"\addlinespace[2pt]")
    lines.extend([r"\bottomrule", r"\end{tabular}", r"\end{table}"])
    (tables_dir / "ec_tab_beta_sensitivity.tex").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True, type=str)
    parser.add_argument("--paper-dir", required=True, type=str)
    args = parser.parse_args()

    d_dir = Path(args.data_dir)
    p_dir = Path(args.paper_dir)
    figs_dir = p_dir / "figures"
    tabs_dir = p_dir / "tables"
    figs_dir.mkdir(parents=True, exist_ok=True)
    tabs_dir.mkdir(parents=True, exist_ok=True)

    main_map = _read_csv_map(d_dir / "main_summary.csv")
    main_w = _read_wilcox_map(d_dir / "wilcoxon_holm.csv")
    abl_map = _read_csv_map(d_dir / "abl_summary.csv")
    abl_w = _read_wilcox_map(d_dir / "abl_wilcoxon_holm.csv")
    traj_rows = list(csv.DictReader((d_dir / "trajectories_summary.csv").open(encoding="utf-8"))) if (d_dir / "trajectories_summary.csv").exists() else []
    ops_fronts = json.loads((d_dir / "ops_pareto_fronts.json").read_text(encoding="utf-8")) if (d_dir / "ops_pareto_fronts.json").exists() else {}

    plot_fig1_operational(main_map, ops_fronts, figs_dir / "fig1_operational_pareto_scaling.pdf")
    plot_fig2_synthetic_scaling(main_map, figs_dir / "fig2_synthetic_scaling_overview.pdf")
    plot_fig3_efficiency_frontier(main_map, figs_dir / "fig3_pareto_efficiency_frontier.pdf")
    plot_fig4_trajectories(traj_rows, main_map, figs_dir / "fig4_iterative_trajectories.pdf")
    plot_fig5_ablations_sensitivity(main_map, abl_map, figs_dir / "fig5_ablations_sensitivity.pdf")
    write_latex_tables(main_map, main_w, abl_map, abl_w, tabs_dir)
    print(f"[OK] Generated all 5 OR vector figures and 7 LaTeX tables in {p_dir}")


if __name__ == "__main__":
    main()
