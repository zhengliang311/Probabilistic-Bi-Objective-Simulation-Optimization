"""Generate all 6 publication-grade *Operations Research* figures for S-HetMOO (OR-v10).

Upgrades over OR-v9:
  - Fig 1 (`fig1_scaling_synthetic`): Balanced 2x3 regime showcase including flagship
    HD-Spectral-30 and Het-RZDT1 alongside Het-RZDT2, HD-Sparse-50, HD-Nonlin-20, Homo-Null-20.
  - Fig 2 (`fig2_mechanism_diagnostics`): Explicitly labeled 5% CVR reference line and
    clean "Mean Optimization Wall-Clock Time (s, log scale)" axis label.
  - Fig 3 (`fig3_iterative_trajectories`): NEW 2x3 zero-leakage iterative convergence
    trajectories of S-HetMOO at N=800 (HV, GD, IGD, CVR on synthetic & operational cases)
    with Stage 1 -> Stage 2 -> Stage 3 transition markers.
  - Fig 4 (`fig4_ablation_sensitivity`): Human-readable labels matching Main Table 3,
    consistent half-up rounding, and clean non-overlapping bar annotations.
  - Fig 5 (`fig5_ed24_operational`): Matching legend markers + lines, mu_1(x) x-axis
    clipped cleanly to the HV box [1.04, 1.56], exact percentage axis 100(1 - p_OOS) (%),
    en-dash 90--100% inset, and unified Out-of-Sample titles.
  - Fig 6 (`fig6_microgrid24_operational`): Matching legend markers + lines, unified
    Out-of-Sample titles, and exact percentage axis 100(1 - p_OOS) (%).
"""

from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from phase0_tan_errata.problems import pareto_nondominated_mask


SYN_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed",
]
ALL_SYN_PROBLEMS = [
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

PALETTE = {
    "S-HetMOO": "#004488",
    "Pooled-S-MOO": "#E69F00",
    "R1-ZeroRep-S-HetMOO": "#56B4E9",
    "GaussPlugin-S-HetMOO": "#332288",
    "BoTorch-qLogNEHVI": "#D55E00",
    "SAASBO-cMOO": "#882255",
    "MORBO-c": "#CC79A7",
    "hetGP-cParEGO": "#009E73",
    "SK-MOO-MOCBA": "#999933",
    "Tan-GPR-KG-Fixed": "#666666",
}
MARKERS = {
    "S-HetMOO": "o",
    "Pooled-S-MOO": "v",
    "R1-ZeroRep-S-HetMOO": "P",
    "GaussPlugin-S-HetMOO": "d",
    "BoTorch-qLogNEHVI": "s",
    "SAASBO-cMOO": "*",
    "MORBO-c": "D",
    "hetGP-cParEGO": "^",
    "SK-MOO-MOCBA": "h",
    "Tan-GPR-KG-Fixed": "X",
}
LINESTYLES = {
    "S-HetMOO": "-",
    "Pooled-S-MOO": "--",
    "R1-ZeroRep-S-HetMOO": "-.",
    "GaussPlugin-S-HetMOO": ":",
    "BoTorch-qLogNEHVI": "--",
    "SAASBO-cMOO": "-.",
    "MORBO-c": ":",
    "hetGP-cParEGO": "--",
    "SK-MOO-MOCBA": "-.",
    "Tan-GPR-KG-Fixed": ":",
}
LABELS = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Hom-S-MOO",
    "R1-ZeroRep-S-HetMOO": "Unrep-HetMOO",
    "GaussPlugin-S-HetMOO": "S-HetMOO (Gauss.)",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "SK-MOO-MOCBA": "SK-EHVI-Rep",
    "Tan-GPR-KG-Fixed": "POSLS-KG (VEPM)",
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.2,
    "axes.titlesize": 9.6,
    "axes.labelsize": 9.1,
    "legend.fontsize": 7.7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.22,
    "grid.linestyle": "--",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def _fmt_hu(val: float, digits: int = 1) -> str:
    q = Decimal("1") if digits == 0 else Decimal("1." + "0" * digits)
    return str(Decimal(str(val)).quantize(q, rounding=ROUND_HALF_UP))


def _read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _read_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _save(fig, out_dir: Path, stem: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"{stem}.{ext}")
    plt.close(fig)
    print(f"FIGURE_CREATED {out_dir / stem} (.pdf, .png)", flush=True)


def make_fig1_scaling(lut, out_dir: Path):
    probs = ["Het-RZDT1", "Het-RZDT2", "HD-Sparse-50", "HD-Nonlin-20", "HD-Spectral-30", "Homo-Null-20"]
    budgets = [300, 500, 800]
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 5.75), sharex=True)
    for ax, prob in zip(axes.flat, probs):
        for m in SYN_METHODS:
            if (prob, budgets[0], m) not in lut:
                continue
            rows = [lut[(prob, b, m)] for b in budgets]
            means = [100.0 * float(r["hv_ratio_mean"]) for r in rows]
            se = [100.0 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows]
            ax.errorbar(
                budgets,
                means,
                yerr=se,
                label=LABELS[m],
                color=PALETTE[m],
                marker=MARKERS[m],
                linestyle=LINESTYLES[m],
                markersize=4.7,
                capsize=2.0,
                linewidth=2.2 if m == "S-HetMOO" else 1.15,
                zorder=6 if m == "S-HetMOO" else 3,
            )
        ax.set_title(prob, fontweight="bold")
        ax.set_xticks(budgets)
        ax.margins(y=0.11)
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[1, 0].set_ylabel("Feasible HV Ratio (%)")
    for ax in axes[1]:
        ax.set_xlabel("Simulation Budget $N$")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        ncol=3,
        frameon=False,
        fontsize=8.2,
        columnspacing=1.6,
        bbox_to_anchor=(0.5, 1.03),
    )
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    _save(fig, out_dir, "fig1_scaling_synthetic")


def make_fig2_diagnostics(lut, out_dir: Path):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.0))
    for m in SYN_METHODS:
        if (ALL_SYN_PROBLEMS[0], 800, m) not in lut:
            continue
        rows = [lut[(p, 800, m)] for p in ALL_SYN_PROBLEMS]
        hv = 100.0 * float(np.mean([float(r["hv_ratio_mean"]) for r in rows]))
        cvr = 100.0 * float(np.mean([float(r["cvr_mean"]) for r in rows]))
        rmse = float(np.mean([float(r["logvar3_rmse_mean"]) for r in rows]))
        wall = float(np.mean([float(r["wall_sec"]) for r in rows]))
        sz = 128 if m == "S-HetMOO" else 74
        axes[0].scatter(
            cvr,
            hv,
            color=PALETTE[m],
            marker=MARKERS[m],
            s=sz,
            label=LABELS[m],
            edgecolors="black",
            linewidths=0.6,
            zorder=6 if m == "S-HetMOO" else 3,
        )
        axes[1].scatter(
            wall,
            rmse,
            color=PALETTE[m],
            marker=MARKERS[m],
            s=sz,
            label=LABELS[m],
            edgecolors="black",
            linewidths=0.6,
            zorder=6 if m == "S-HetMOO" else 3,
        )

    axes[0].axvline(5.0, color="#BB0000", linestyle=":", linewidth=1.2, alpha=0.8, label="5% CVR reference")
    axes[0].set_xlabel("Mean Infeasible Recommendation Rate CVR (%)")
    axes[0].set_ylabel("Mean Feasible HV Ratio (%)")
    axes[0].set_title("(a) Frontier Quality vs. Feasibility Risk ($N=800$)", fontweight="bold")
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Mean Optimization Wall-Clock Time (s, log scale)")
    axes[1].set_ylabel(r"Mean Constraint $\log\sigma_3^2(x)$ RMSE")
    axes[1].set_title("(b) Variance Learning Error vs. Wall-Clock Time ($N=800$)", fontweight="bold")
    for ax in axes:
        ax.margins(x=0.14, y=0.14)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout(rect=[0, 0, 1, 0.86])
    _save(fig, out_dir, "fig2_mechanism_diagnostics")


def make_fig3_iterative_trajectories(results_root: Path, out_dir: Path):
    p4_trace_path = results_root / "results_phase4_20seeds" / "phase4_trace_summary.csv"
    ed_trace_path = results_root / "results_ed24_v23_20seeds" / "ed24_trace_summary.csv"
    mg_trace_path = results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_trace_summary.csv"

    p4_rows = _read_csv(p4_trace_path) if p4_trace_path.is_file() else []
    ed_rows = _read_csv(ed_trace_path) if ed_trace_path.is_file() else []
    mg_rows = _read_csv(mg_trace_path) if mg_trace_path.is_file() else []
    if not p4_rows:
        raise ValueError(f"Missing synthetic iterative trace CSV: {p4_trace_path}")

    focus_probs = [
        ("HD-Nonlin-20", "#004488", "o", "-"),
        ("HD-Sparse-50", "#009E73", "s", "--"),
        ("HD-Spectral-30", "#D55E00", "^", "-."),
        ("HD-Skewed-20", "#882255", "D", ":"),
        ("Homo-Null-20", "#666666", "v", "--"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.8))

    # Panels (a), (b), (c): Synthetic HV, GD, IGD trajectories at N=800
    for prob, col, mk, ls in focus_probs:
        sub = sorted(
            [r for r in p4_rows if r["problem"] == prob and r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        if not sub:
            continue
        xs = np.array([int(r["evals"]) for r in sub], dtype=float)
        n_s = np.array([max(int(r["n_seeds"]), 1) for r in sub], dtype=float)

        hv = 100.0 * np.array([float(r["hv_ratio_mean"]) for r in sub])
        hv_se = 100.0 * np.array([float(r["hv_ratio_std"]) for r in sub]) / np.sqrt(n_s)
        axes[0, 0].errorbar(xs, hv, yerr=hv_se, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)

        gd_sub = [(int(r["evals"]), float(r["gd_mean"]), float(r["gd_std"]) / np.sqrt(max(int(r["n_seeds"]), 1))) for r in sub if r.get("gd_mean") not in (None, "")]
        if gd_sub:
            gxs, gys, gse = zip(*gd_sub)
            axes[0, 1].errorbar(gxs, gys, yerr=gse, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)

        igd_sub = [(int(r["evals"]), float(r["igd_mean"]), float(r["igd_std"]) / np.sqrt(max(int(r["n_seeds"]), 1))) for r in sub if r.get("igd_mean") not in (None, "")]
        if igd_sub:
            ixs, iys, ise = zip(*igd_sub)
            axes[0, 2].errorbar(ixs, iys, yerr=ise, color=col, marker=mk, linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob)

    for ax in axes[0]:
        ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax.set_xlim(90, 820)
        ax.set_xlabel("Simulation Evaluations $t$")
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[0, 0].set_title("(a) Synthetic Feasible HV ($N=800$)", fontweight="bold")
    axes[0, 1].set_ylabel("Generational Distance (GD)")
    axes[0, 1].set_title("(b) Synthetic GD Trajectory ($N=800$)", fontweight="bold")
    axes[0, 2].set_ylabel("Inverted Gen. Distance (IGD)")
    axes[0, 2].set_title("(c) Synthetic IGD Trajectory ($N=800$)", fontweight="bold")

    # Panel (d): 10-Problem Mean Synthetic HV + CVR across evaluation checkpoints
    by_ev = {}
    for r in p4_rows:
        if r["method"] == "S-HetMOO" and int(r["budget"]) == 800:
            by_ev.setdefault(int(r["evals"]), []).append(r)
    evs_all = sorted(e for e, lst in by_ev.items() if len(lst) == len(ALL_SYN_PROBLEMS))
    if evs_all:
        hv_agg = [100.0 * np.mean([float(r["hv_ratio_mean"]) for r in by_ev[e]]) for e in evs_all]
        cvr_agg = [100.0 * np.mean([float(r["cvr_mean"]) for r in by_ev[e]]) for e in evs_all]
        ax_d = axes[1, 0]
        l1 = ax_d.plot(evs_all, hv_agg, color="#004488", marker="o", linewidth=2.0, markersize=4.5, label="Mean HV (%)")
        ax_d.set_ylabel("10-Prob. Mean HV (%)", color="#004488")
        ax_d.tick_params(axis="y", labelcolor="#004488")
        ax_d2 = ax_d.twinx()
        ax_d2.spines["top"].set_visible(False)
        ax_d2.grid(False)
        l2 = ax_d2.plot(evs_all, cvr_agg, color="#D55E00", marker="s", linestyle="--", linewidth=1.7, markersize=4.2, label="Mean CVR (%)")
        ax_d2.set_ylabel("10-Prob. Mean CVR (%)", color="#D55E00")
        ax_d2.tick_params(axis="y", labelcolor="#D55E00")
        ax_d.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax_d.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax_d.set_xlabel("Simulation Evaluations $t$")
        ax_d.set_title("(d) 10-Prob. Mean HV vs. CVR", fontweight="bold")
        ax_d.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="center right", frameon=True, framealpha=0.9, fontsize=7.3)

    # Panels (e), (f): Operational ED-Staff-24 and Microgrid-BESS-24 OOS HV & CVR trajectories
    for ax, rows_eng, title_str, leg_loc in (
        (axes[1, 1], ed_rows, "(e) ED-Staff-24 OOS Trajectory", "lower center"),
        (axes[1, 2], mg_rows, "(f) Microgrid-BESS-24 OOS Trajectory", "upper center"),
    ):
        sub = sorted(
            [r for r in rows_eng if r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        if sub:
            xs = [int(r["evals"]) for r in sub]
            hv = [float(r["oos_hv_strict_mean"]) for r in sub]
            hv_se = [float(r["oos_hv_strict_std"]) / np.sqrt(max(int(r["n_seeds"]), 1)) for r in sub]
            cvr = [100.0 * float(r["oos_cvr_strict_mean"]) for r in sub]
            l1 = ax.errorbar(xs, hv, yerr=hv_se, color="#004488", marker="o", linewidth=2.0, markersize=4.3, capsize=1.8, label="OOS HV")
            ax.set_ylabel("Strict OOS HV", color="#004488")
            ax.tick_params(axis="y", labelcolor="#004488")
            ax2 = ax.twinx()
            ax2.spines["top"].set_visible(False)
            ax2.grid(False)
            l2 = ax2.plot(xs, cvr, color="#D55E00", marker="^", linestyle="--", linewidth=1.7, markersize=4.3, label="OOS CVR (%)")
            ax2.set_ylabel("OOS CVR (%)", color="#D55E00")
            ax2.tick_params(axis="y", labelcolor="#D55E00")
            ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
            ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
            ax.set_xlabel("Simulation Evaluations $t$")
            ax.set_title(title_str, fontweight="bold")
            handles_e = [l1, l2[0]]
            ax.legend(handles_e, ["Strict OOS HV", "OOS CVR (%)"], loc=leg_loc, frameon=True, framealpha=0.92, fontsize=7.2)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles.extend([
        Line2D([0], [0], color="#777777", linestyle=":", linewidth=1.1, label="Stage 1→2 ($t=110$)"),
        Line2D([0], [0], color="#BB0000", linestyle=":", linewidth=1.1, label="Stage 2→3 ($t=720$)"),
    ])
    labels.extend(["Stage 1→2 ($t=110$)", "Stage 2→3 ($t=720$)"])
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=8.0, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90], w_pad=2.1)
    _save(fig, out_dir, "fig3_iterative_trajectories")


def make_fig4_ablation_sensitivity(abl_rows, out_dir: Path):
    lut = {(r["suite"], r["problem"], r["variant"]): r for r in abl_rows}
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.55), gridspec_kw={"width_ratios": [1.32, 1.0]})

    abl_items = [
        ("HD-Nonlin-20", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#004488"),
        ("HD-Nonlin-20", "NoHet (Pooled-S-MOO)", "Hom-S-MOO", "#E69F00"),
        ("HD-Nonlin-20", "NoRep-NoOCBA", "No adaptive/Stage-3 rep.", "#56B4E9"),
        ("HD-Skewed-20", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#004488"),
        ("HD-Skewed-20", "NoTailCal (GaussPlugin)", "Gaussian quantile", "#332288"),
        ("HD-Skewed-20", "NoHet (Pooled-S-MOO)", "Hom-S-MOO", "#E69F00"),
        ("HD-Skewed-20", "NoRep-NoOCBA", "No adaptive/Stage-3 rep.", "#56B4E9"),
        ("HD-Spectral-30", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#004488"),
        ("HD-Spectral-30", "NoSpectralPrior (Box)", "Box basis only", "#D55E00"),
        ("HD-Spectral-30", "NoHet (Pooled-S-MOO)", "Hom-S-MOO", "#E69F00"),
    ]
    y_pos = np.arange(len(abl_items))[::-1]
    hv_vals, hv_se, colors, ylabels, cvr_vals = [], [], [], [], []
    for prob, var, short_v, col in abl_items:
        r = lut[("ablation", prob, var)]
        hv_vals.append(float(r["hv_pct_mean"]))
        hv_se.append(float(r["hv_pct_std"]) / np.sqrt(int(r["n_seeds"])))
        cvr_vals.append(float(r["cvr_pct_mean"]))
        colors.append(col)
        p_short = prob.replace("HD-", "")
        ylabels.append(f"{p_short}: {short_v}")

    axes[0].barh(
        y_pos,
        hv_vals,
        xerr=hv_se,
        color=colors,
        alpha=0.88,
        edgecolor="black",
        linewidth=0.45,
        capsize=2.0,
        height=0.66,
    )
    for yp, hv, se, cvr in zip(y_pos, hv_vals, hv_se, cvr_vals):
        axes[0].text(hv + se + 1.4, yp, f"{_fmt_hu(hv, 1)}% (CVR {_fmt_hu(cvr, 1)}%)", va="center", fontsize=7.6)
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(ylabels, fontsize=7.9)
    axes[0].set_xlim(0, max(142.0, float(np.max(np.asarray(hv_vals) + np.asarray(hv_se))) + 46.0))
    axes[0].set_xticks([0, 20, 40, 60, 80, 100])
    axes[0].set_xlabel(r"Mean Feasible HV Ratio (%) $\pm 1$ SE")
    axes[0].set_title("(a) Component Ablation ($N=500$)", fontweight="bold", pad=12)
    axes[0].axhline(6.5, color="#888888", linestyle=":", linewidth=0.85)
    axes[0].axhline(2.5, color="#888888", linestyle=":", linewidth=0.85)

    sens_order = [
        ("Default (r0=3, 19/69/12, g=0.72)", r"Default ($r_0=3$, 17/73/10)"),
        ("Stage1 r0=2 (2 reps/anchor)", r"Initial reps $r_0=2$"),
        ("Stage1 r0=4 (4 reps/anchor)", r"Initial reps $r_0=4$"),
        ("Split 15/75/10", "Stage split 15/75/10"),
        ("Split 24/64/12", "Stage split 24/64/12"),
        ("Term gamma=0.65", r"Threshold $\gamma_{\mathrm{term}}=0.65$"),
        ("Term gamma=0.80", r"Threshold $\gamma_{\mathrm{term}}=0.80$"),
    ]
    ys = np.arange(len(sens_order))[::-1]
    for prob, col, mk, offset in [
        ("HD-Sparse-50", "#004488", "o", 0.14),
        ("HD-Nonlin-20", "#009E73", "s", -0.14),
    ]:
        means, ses = [], []
        for var, _ in sens_order:
            r = lut[("sensitivity", prob, var)]
            means.append(float(r["hv_pct_mean"]))
            ses.append(float(r["hv_pct_std"]) / np.sqrt(int(r["n_seeds"])))
        axes[1].errorbar(
            means,
            ys + offset,
            xerr=ses,
            fmt=mk,
            color=col,
            capsize=2.5,
            markersize=5.2,
            linewidth=1.25,
            label=prob,
        )
    axes[1].set_yticks(ys)
    axes[1].set_yticklabels([lbl for _, lbl in sens_order], fontsize=7.8)
    axes[1].set_xlabel(r"Feasible HV Ratio (%) $\pm 1$ SE")
    axes[1].set_title("(b) Hyperparameter Sensitivity ($N=500$)", fontweight="bold", pad=22)
    axes[1].legend(loc="lower center", bbox_to_anchor=(0.5, 1.00), ncol=2, frameon=False, fontsize=8.0)
    axes[1].margins(x=0.14, y=0.08)

    fig.tight_layout(w_pad=2.2)
    _save(fig, out_dir, "fig4_ablation_sensitivity")


def _plot_operational_case(
    records,
    budget_focus: int,
    xlabel_f1: str,
    ylabel_f2: str,
    title_a: str,
    title_b_plan: str,
    out_dir: Path,
    stem: str,
    reliability_xlim: tuple[float, float],
    frontier_xlim: tuple[float, float] | None = None,
    hv_ref_x: float | None = None,
    show_reliability_inset: bool = False,
):
    sub = [r for r in records if int(r["budget"]) == budget_focus]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.25))

    has_plan_viols = all(("oos_viol_probs" in r and "oos_f12" in r) for r in sub)
    if not has_plan_viols:
        raise ValueError(f"Expected 100% plan-level OOS arrays for {stem} at N={budget_focus}")

    inset = axes[1].inset_axes([0.12, 0.44, 0.49, 0.49]) if show_reliability_inset else None
    method_summary = {}

    plot_methods = [
        "S-HetMOO",
        "Pooled-S-MOO",
        "GaussPlugin-S-HetMOO",
        "R1-ZeroRep-S-HetMOO",
        "BoTorch-qLogNEHVI",
        "SAASBO-cMOO",
        "MORBO-c",
        "hetGP-cParEGO",
        "SK-MOO-MOCBA",
        "Tan-GPR-KG-Fixed",
    ]
    legend_handles = []
    for m in plot_methods:
        m_runs = [r for r in sub if r["method"] == m]
        if len(m_runs) != 20 or len({r["seed"] for r in m_runs}) != 20:
            raise ValueError(f"Expected 20 distinct macroreplications for {m}: {len(m_runs)}")
        feas_pts = []
        all_viols = []
        for r in m_runs:
            f12 = np.asarray(r["oos_f12"], dtype=float)
            vp = np.asarray(r["oos_viol_probs"], dtype=float)
            if f12.shape != (len(vp), 2) or len(vp) != int(r["n_rec"]):
                raise ValueError(f"OOS plan count/shape mismatch: {r.get('_item_key')}")
            if len(vp) > 0:
                all_viols.extend(vp.tolist())
                mask_s = vp <= 0.05 + 1e-9
                if np.any(mask_s):
                    feas_pts.append(f12[mask_s])

        lbl = LABELS[m]
        lw = 2.2 if m == "S-HetMOO" else 1.15
        n_nondominated = 0
        if feas_pts:
            F_all = np.vstack(feas_pts)
            nd = pareto_nondominated_mask(F_all)
            F_nd = F_all[nd]
            n_nondominated = len(F_nd)
            F_nd = F_nd[np.argsort(F_nd[:, 0])]
            axes[0].plot(
                F_nd[:, 0],
                F_nd[:, 1],
                color=PALETTE[m],
                marker=MARKERS[m],
                linestyle=LINESTYLES[m],
                markersize=4.5,
                linewidth=lw,
                alpha=0.96 if m == "S-HetMOO" else 0.80,
                zorder=6 if m == "S-HetMOO" else 3,
            )

        if all_viols:
            rel = np.sort(100.0 * (1.0 - np.asarray(all_viols)))
            ecdf = np.arange(1, len(rel) + 1) / float(len(rel))
            axes[1].step(
                rel,
                ecdf,
                where="post",
                color=PALETTE[m],
                linestyle=LINESTYLES[m],
                linewidth=lw,
                zorder=6 if m == "S-HetMOO" else 3,
            )
            if inset is not None:
                inset.step(
                    rel,
                    ecdf,
                    where="post",
                    color=PALETTE[m],
                    linestyle=LINESTYLES[m],
                    linewidth=1.5 if m == "S-HetMOO" else 0.9,
                )
            method_summary[m] = {
                "n_runs": len(m_runs),
                "n_distinct_seeds": len({r["seed"] for r in m_runs}),
                "n_plans": len(rel),
                "n_strictly_feasible_plans": sum(v <= 0.05 + 1e-9 for v in all_viols),
                "n_pooled_nondominated_plans": n_nondominated,
                "min_reliability_pct": float(rel[0]),
                "max_reliability_pct": float(rel[-1]),
                "n_outside_main_axis": int(np.sum((rel < reliability_xlim[0]) | (rel > reliability_xlim[1]))),
            }
            if method_summary[m]["n_outside_main_axis"]:
                raise ValueError(f"Main CDF axis excludes observations for {m}")

        legend_handles.append(
            Line2D(
                [0],
                [0],
                color=PALETTE[m],
                marker=MARKERS[m],
                linestyle=LINESTYLES[m],
                markersize=4.6,
                linewidth=lw,
                label=lbl,
            )
        )

    if hv_ref_x is not None:
        axes[0].axvline(hv_ref_x, color="#888888", linestyle=":", linewidth=1.0)
    if frontier_xlim is not None:
        axes[0].set_xlim(*frontier_xlim)
    axes[0].set_xlabel(xlabel_f1)
    axes[0].set_ylabel(ylabel_f2)
    axes[0].set_title(title_a, fontweight="bold")

    axes[1].axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.3)
    legend_handles.append(Line2D([0], [0], color="#BB0000", linestyle="--", linewidth=1.3, label=r"95% Target ($1-\alpha$)"))
    axes[1].set_xlim(*reliability_xlim)
    axes[1].set_xlabel(r"Out-of-Sample Plan Reliability $100(1 - \hat{p}_{\mathrm{OOS}}(x))$ (%)")
    axes[1].set_ylabel("Empirical CDF Across Recommended Plans")
    axes[1].set_title(title_b_plan, fontweight="bold")
    if inset is not None:
        inset.axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.0)
        inset.set_xlim(90.0, 100.3)
        inset.set_ylim(0.0, 1.02)
        inset.set_xticks([90, 95, 100])
        inset.tick_params(labelsize=6.8)
        inset.set_title("90–100% detail", fontsize=7.2)
        inset.patch.set_alpha(0.97)

    fig.legend(
        handles=legend_handles,
        loc="upper center",
        ncol=4,
        frameon=False,
        bbox_to_anchor=(0.5, 1.04),
    )
    fig.tight_layout(rect=[0, 0, 1, 0.83])
    _save(fig, out_dir, stem)
    return {
        "n_input_records": len(records),
        "budget": budget_focus,
        "n_plotted_records": len(sub),
        "main_reliability_xlim_pct": list(reliability_xlim),
        "methods": method_summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-root", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    receipt = json.loads((args.results_root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if receipt.get("status") != "complete" or receipt.get("unresolved") != 0 or receipt.get("actual_count") != exp_cnt:
        raise ValueError(f"Incomplete merge receipt: {receipt}")

    p4_rows = _read_csv(args.results_root / "results_phase4_20seeds" / "phase4_summary.csv")
    lut = {(r["problem"], int(r["budget"]), r["method"]): r for r in p4_rows}
    abl_rows = _read_csv(args.results_root / "results_ablations_sensitivity_20seeds" / "ablations_sensitivity_summary.csv")

    make_fig1_scaling(lut, args.out_dir)
    make_fig2_diagnostics(lut, args.out_dir)
    make_fig3_iterative_trajectories(args.results_root, args.out_dir)
    make_fig4_ablation_sensitivity(abl_rows, args.out_dir)

    ed_jsonl = args.results_root / "results_ed24_v23_20seeds" / "ed24_runs.jsonl"
    mg_jsonl = args.results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_runs.jsonl"
    oos_plot_json = args.results_root / "publication_details" / "oos_plot_data_n800.json"
    if ed_jsonl.is_file() and mg_jsonl.is_file():
        ed_recs = _read_jsonl(ed_jsonl)
        mg_recs = _read_jsonl(mg_jsonl)
    elif oos_plot_json.is_file():
        plot_blob = json.loads(oos_plot_json.read_text(encoding="utf-8"))
        ed_recs = plot_blob["ed24"]
        mg_recs = plot_blob["microgrid24"]
    else:
        raise FileNotFoundError(f"Missing both raw jsonls and compact {oos_plot_json}")

    ed_summary = _plot_operational_case(
        ed_recs,
        budget_focus=800,
        xlabel_f1=r"Normalized Daily Staffing Cost $\mu_1(x)$",
        ylabel_f2=r"OOS Mean Patient Waiting Time $\hat\mu_2^{\mathrm{OOS}}(x)$ (hr)",
        title_a="(a) Pooled Strictly Feasible OOS Plans ($N=800$)",
        title_b_plan="(b) Plan-Level OOS Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig5_ed24_operational",
        reliability_xlim=(0.0, 100.3),
        frontier_xlim=(1.04, 1.56),
        hv_ref_x=1.55,
        show_reliability_inset=True,
    )

    # Dynamically set min reliability xlim cleanly so 100% of observations appear inside axis
    mg_min_rel = min(
        100.0 * (1.0 - float(v))
        for r in mg_recs
        if int(r["budget"]) == 800
        for v in r.get("oos_viol_probs", [])
    )
    mg_xlo = max(0.0, min(75.0, float(np.floor(mg_min_rel / 5.0) * 5.0)))
    mg_summary = _plot_operational_case(
        mg_recs,
        budget_focus=800,
        xlabel_f1=r"Normalized OOS Mean Cost $\hat\mu_1^{\mathrm{OOS}}(x)$",
        ylabel_f2=r"Normalized OOS Mean Scope-2 Emissions $\hat\mu_2^{\mathrm{OOS}}(x)$",
        title_a="(a) Pooled Strictly Feasible OOS Plans ($N=800$)",
        title_b_plan="(b) Plan-Level OOS Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig6_microgrid24_operational",
        reliability_xlim=(mg_xlo, 100.3),
    )

    summary = {
        "source_results_root": str(args.results_root),
        "canonical_record_count": exp_cnt,
        "synthetic_summary_rows": len(p4_rows),
        "ablation_summary_rows": len(abl_rows),
        "ed24": ed_summary,
        "microgrid24": mg_summary,
    }
    (args.out_dir / "FIGURE_INPUT_AND_COVERAGE.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("OR_V10_FIGURES_DONE: 6 figures; full OOS coverage; iterative HV/GD/IGD trajectories included", flush=True)


if __name__ == "__main__":
    main()
