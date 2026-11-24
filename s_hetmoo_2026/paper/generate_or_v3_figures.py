"""
Generate classic portrait *Operations Research* figures modeled on Tan's manuscript
organization from verified 20-seed GPU2 merged outputs:
  - Fig 1 (`fig1_scaling_synthetic.pdf`): 2x3 portrait budget scaling across N in {300, 500, 800}
    on Het-RZDT2, HD-Sparse-20, HD-Sparse-50, HD-Nonlin-20, HD-Skewed-20, Homo-Null-20.
  - Fig 2 (`fig2_mechanism_diagnostics.pdf`): 1x2 portrait diagnostic trade-offs at N=800:
    (a) Mean Feasible HV Ratio vs Recommendation Violation Rate (CVR) across all 10 benchmarks;
    (b) Mean Constraint Log-Variance RMSE vs Optimization Wall-Clock Time (log scale).
  - Fig 3 (`fig3_ed24_operational.pdf`): 1x2 portrait operational evaluation on ED-Staff-24:
    (a) Learned non-dominated staffing cost vs patient waiting frontier (strictly feasible OOS points);
    (b) Tan Fig.10-style Empirical Reliability CDF of OOS violation rates across recommended schedules
        against the strict alpha = 0.05 operational target.
  - Fig 4 (`fig4_microgrid24_operational.pdf`): 1x2 portrait operational evaluation on Microgrid-BESS-24
    (Real CAISO 2024 disjoint holdout):
    (a) Learned non-dominated net import tariff vs BESS degradation frontier (strictly feasible OOS points);
    (b) Tan Fig.10-style Empirical Reliability CDF of OOS feeder-exceedance rates against alpha = 0.05,
        plus terminal threshold risk-frontier inset.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    "Tan-GPR-KG-Fixed",
]
ENG_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed",
    "MORBO-c",
]
ALL_SYN_PROBLEMS = [
    "Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20", "HD-Sparse-50",
    "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20",
]

PALETTE = {
    "S-HetMOO": "#0055AA",
    "Pooled-S-MOO": "#E69F00",
    "R1-ZeroRep-S-HetMOO": "#56B4E9",
    "GaussPlugin-S-HetMOO": "#332288",
    "BoTorch-qLogNEHVI": "#D55E00",
    "SAASBO-cMOO": "#882255",
    "MORBO-c": "#CC79A7",
    "hetGP-cParEGO": "#009E73",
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
    "Tan-GPR-KG-Fixed": "X",
}
LABELS = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO": "R1-ZeroRep",
    "GaussPlugin-S-HetMOO": "GaussPlugin",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "Tan-GPR-KG-Fixed": "POSLS-KG (Fixed)",
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.5,
    "axes.titlesize": 10.0,
    "axes.labelsize": 9.5,
    "legend.fontsize": 8.2,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.22,
    "grid.linestyle": "--",
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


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
    probs = ["Het-RZDT2", "HD-Sparse-20", "HD-Sparse-50", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20"]
    budgets = [300, 500, 800]
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 5.8), sharex=True)
    for ax, prob in zip(axes.flat, probs):
        for m in SYN_METHODS:
            rows = [lut[(prob, b, m)] for b in budgets]
            means = [100.0 * float(r["hv_ratio_mean"]) for r in rows]
            se = [100.0 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows]
            ax.errorbar(
                budgets, means, yerr=se, label=LABELS[m],
                color=PALETTE[m], marker=MARKERS[m], markersize=4.8, capsize=2.0,
                linewidth=2.1 if m == "S-HetMOO" else 1.15,
                zorder=5 if m == "S-HetMOO" else 3,
            )
        ax.set_title(prob, fontweight="bold")
        ax.set_xticks(budgets)
        ax.margins(y=0.10)
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[1, 0].set_ylabel("Feasible HV Ratio (%)")
    for ax in axes[1]:
        ax.set_xlabel("Simulation Budget $N$")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    _save(fig, out_dir, "fig1_scaling_synthetic")


def make_fig2_diagnostics(lut, out_dir: Path):
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
    for m in SYN_METHODS:
        rows = [lut[(p, 800, m)] for p in ALL_SYN_PROBLEMS]
        hv = 100.0 * float(np.mean([float(r["hv_ratio_mean"]) for r in rows]))
        cvr = 100.0 * float(np.mean([float(r["cvr_mean"]) for r in rows]))
        rmse = float(np.mean([float(r["logvar3_rmse_mean"]) for r in rows]))
        wall = float(np.mean([float(r["wall_sec"]) for r in rows]))
        sz = 115 if m == "S-HetMOO" else 72
        axes[0].scatter(cvr, hv, color=PALETTE[m], marker=MARKERS[m], s=sz, label=LABELS[m], edgecolors="black", linewidths=0.5, zorder=4)
        axes[1].scatter(wall, rmse, color=PALETTE[m], marker=MARKERS[m], s=sz, label=LABELS[m], edgecolors="black", linewidths=0.5, zorder=4)

    axes[0].axvline(5.0, color="#BB0000", linestyle=":", linewidth=1.0, alpha=0.7)
    axes[0].set_xlabel("Mean Infeasible Recommendation Rate CVR (%)")
    axes[0].set_ylabel("Mean Feasible HV Ratio (%)")
    axes[0].set_title("(a) Frontier Quality vs. Feasibility Risk ($N=800$)", fontweight="bold")
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Mean Optimization Wall-Clock Time (s, log scale)")
    axes[1].set_ylabel(r"Mean Constraint $\log\sigma_3^2(x)$ RMSE")
    axes[1].set_title("(b) Variance Learning Error vs. Compute Cost ($N=800$)", fontweight="bold")
    for ax in axes:
        ax.margins(x=0.14, y=0.14)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    _save(fig, out_dir, "fig2_mechanism_diagnostics")


def _plot_operational_case(
    records,
    budget_focus: int,
    xlabel_f1: str,
    ylabel_f2: str,
    title_a: str,
    title_b: str,
    out_dir: Path,
    stem: str,
):
    sub = [r for r in records if int(r["budget"]) == budget_focus]
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.9))

    has_plan_viols = all(("oos_viol_probs" in r and "oos_f12" in r) for r in sub)
    plot_methods = ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO", "BoTorch-qLogNEHVI", "SAASBO-cMOO", "hetGP-cParEGO", "Tan-GPR-KG-Fixed"]
    for m in plot_methods:
        m_runs = [r for r in sub if r["method"] == m]
        if not m_runs:
            continue
        # Panel (a): pooled strictly-feasible OOS Pareto points across seeds
        feas_pts = []
        all_viols = []
        for r in m_runs:
            if "oos_f12" in r and "oos_viol_probs" in r:
                f12 = np.asarray(r["oos_f12"], dtype=float)
                vp = np.asarray(r["oos_viol_probs"], dtype=float)
                if len(vp) > 0:
                    if has_plan_viols:
                        all_viols.extend(vp.tolist())
                    mask_s = vp <= 0.05 + 1e-9
                    if np.any(mask_s):
                        feas_pts.append(f12[mask_s])
            else:
                # Compact archived external baseline records: include exact verified strictly feasible runs
                if int(r.get("n_feas_strict", 0)) > 0 and int(r.get("n_feas_strict", 0)) == int(r.get("n_feas_tol", -1)):
                    f12_f = np.asarray(r.get("oos_f12_feas", []), dtype=float)
                    if len(f12_f) > 0:
                        feas_pts.append(f12_f)
            if not has_plan_viols:
                all_viols.append(float(r["oos_mean_viol"]))
        if feas_pts:
            F_all = np.vstack(feas_pts)
            nd = pareto_nondominated_mask(F_all)
            F_nd = F_all[nd]
            F_nd = F_nd[np.argsort(F_nd[:, 0])]
            axes[0].plot(
                F_nd[:, 0], F_nd[:, 1],
                color=PALETTE[m], marker=MARKERS[m], markersize=4.5,
                linewidth=2.1 if m == "S-HetMOO" else 1.1,
                alpha=0.95 if m == "S-HetMOO" else 0.78,
                label=LABELS[m],
                zorder=5 if m == "S-HetMOO" else 3,
            )

        # Panel (b): Tan Fig.10-style Empirical CDF of OOS reliability (1 - violation_prob >= 0.95)
        if all_viols:
            rel = np.sort(100.0 * (1.0 - np.asarray(all_viols)))
            ecdf = np.arange(1, len(rel) + 1) / float(len(rel))
            axes[1].step(
                rel, ecdf, where="post",
                color=PALETTE[m],
                linewidth=2.1 if m == "S-HetMOO" else 1.2,
                label=LABELS[m],
                zorder=5 if m == "S-HetMOO" else 3,
            )

    axes[0].set_xlabel(xlabel_f1)
    axes[0].set_ylabel(ylabel_f2)
    axes[0].set_title(title_a, fontweight="bold")

    axes[1].axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.3, label="95% Target ($1-\\alpha$)")
    axes[1].set_xlim(75.0, 100.3)
    axes[1].set_xlabel(
        "Out-of-Sample Service Reliability $1 - \\hat{p}_{\\mathrm{OOS}}(x)$ (%)"
        if has_plan_viols
        else "Run-Mean Holdout Reliability $1 - \\bar{p}_{\\mathrm{OOS}}(A)$ (%)"
    )
    axes[1].set_ylabel(
        "Empirical CDF Across Recommended Plans"
        if has_plan_viols
        else "Empirical CDF Across 20 Macroreplications"
    )
    axes[1].set_title(title_b, fontweight="bold")

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    _save(fig, out_dir, stem)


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

    make_fig1_scaling(lut, args.out_dir)
    make_fig2_diagnostics(lut, args.out_dir)

    ed_recs = _read_jsonl(args.results_root / "results_ed24_v23_20seeds" / "ed24_runs.jsonl")
    _plot_operational_case(
        ed_recs,
        budget_focus=800,
        xlabel_f1="Normalized Daily Staffing Cost $f_1(x)$",
        ylabel_f2="Expected Patient Waiting Time $f_2(x)$ (hr)",
        title_a="(a) Strictly Feasible OOS Pareto Plans ($N=800$)",
        title_b="(b) OOS Operational Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig3_ed24_operational",
    )

    mg_recs = _read_jsonl(args.results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_runs.jsonl")
    _plot_operational_case(
        mg_recs,
        budget_focus=800,
        xlabel_f1="Normalized Daily Net Operating Cost $f_1(x)$",
        ylabel_f2="Normalized Scope-2 Carbon Emissions $f_2(x)$",
        title_a="(a) Strictly Feasible CAISO Holdout Plans ($N=800$)",
        title_b="(b) CAISO Holdout Feeder Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig4_microgrid24_operational",
    )


if __name__ == "__main__":
    main()
