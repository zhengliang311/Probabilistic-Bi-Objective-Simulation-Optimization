"""Generate figures from a completed corrected merge, without running simulations.

Run on the analysis server with an explicit --results-root. Historical figures
are preserved; the default output is paper/revision_20261123/figures.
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

from baselines.sota_baselines import METHOD_DISPLAY_NAMES

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "paper" / "revision_20261123" / "figures"
METHODS = [
    "S-HetMOO", "SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO",
    "MORBO-c", "Pooled-S-MOO", "Tan-GPR-KG-Fixed", "R1-ZeroRep-S-HetMOO",
]
PROBLEMS = [
    "Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20", "HD-Sparse-50",
    "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20",
]
PALETTE = dict(zip(METHODS, ["#0072B2", "#882255", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#777777", "#56B4E9"]))
PALETTE["GaussPlugin-S-HetMOO"] = "#332288"
MARKERS = dict(zip(METHODS, ["o", "*", "s", "^", "D", "v", "X", "P"]))
SHORT_LABELS = {
    "S-HetMOO": "S-HetMOO", "SAASBO-cMOO": "SAAS adapter",
    "BoTorch-qLogNEHVI": "BoTorch adapter", "hetGP-cParEGO": "Variance-GP ParEGO",
    "MORBO-c": "MORBO-inspired", "Pooled-S-MOO": "Pooled",
    "Tan-GPR-KG-Fixed": "Tan adapter", "R1-ZeroRep-S-HetMOO": "R1 policy",
    "GaussPlugin-S-HetMOO": "Gaussian plugin",
}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"], "mathtext.fontset": "cm",
    "font.size": 10, "axes.titlesize": 11, "legend.fontsize": 10,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.alpha": 0.2, "grid.linestyle": "--",
    "savefig.dpi": 300, "savefig.bbox": "tight",
})


def method_label(method):
    return SHORT_LABELS.get(method, METHOD_DISPLAY_NAMES.get(method, method))


def require_complete_results(results_root: Path):
    receipt_path = results_root / "MERGE_SUMMARY.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if (receipt.get("status") != "complete" or receipt.get("unresolved") != 0
            or exp_cnt not in (6320, 6440) or receipt.get("actual_count") != exp_cnt):
        raise ValueError(f"A complete corrected merge is required: {receipt_path}")
    return receipt


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _save(fig, out_dir, stem):
    for suffix in ("pdf", "png"):
        fig.savefig(out_dir / f"{stem}.{suffix}")
    plt.close(fig)
    print(f"FIGURE_CREATED {out_dir / stem} (.pdf, .png)", flush=True)


def make_fig1_scaling(lut, out_dir):
    problems = ["HD-Sparse-50", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20"]
    budgets = [300, 500, 800]
    fig, axes = plt.subplots(2, 2, figsize=(7.2, 7.5), sharex=True)
    for ax, problem in zip(axes.flat, problems):
        for method in METHODS:
            rows = [lut[(problem, b, method)] for b in budgets]
            means = [100 * float(r["hv_ratio_mean"]) for r in rows]
            se = [100 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows]
            ax.errorbar(budgets, means, yerr=se, label=method_label(method),
                        color=PALETTE[method], marker=MARKERS[method], capsize=2,
                        linewidth=2 if method == "S-HetMOO" else 1.2)
        ax.set_title(problem)
        ax.set_xticks(budgets)
        ax.set_ylabel("Feasible HV / reference HV (%)")
        ax.margins(y=0.12)
    for ax in axes[1]:
        ax.set_xlabel("Optimization evaluation budget N")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=[0, 0, 1, 0.87])
    _save(fig, out_dir, "fig1_scaling_300_500_800")


def make_fig2_tradeoffs(lut, out_dir):
    fig, axes = plt.subplots(1, 2, figsize=(12, 6))
    for method in METHODS:
        rows = [lut[(p, 800, method)] for p in PROBLEMS]
        hv = 100 * np.mean([float(r["hv_ratio_mean"]) for r in rows])
        cvr = 100 * np.mean([float(r["cvr_mean"]) for r in rows])
        rmse = np.mean([float(r["logvar3_rmse_mean"]) for r in rows])
        wall = np.mean([float(r["wall_sec"]) for r in rows])
        for ax, x, y in ((axes[0], cvr, hv), (axes[1], wall, rmse)):
            ax.scatter(x, y, color=PALETTE[method], marker=MARKERS[method], s=85,
                       label=method_label(method), edgecolors="black", linewidths=0.4)
    axes[0].set(xlabel="Mean infeasible-recommendation fraction (%)",
                ylabel="Mean feasible HV / reference HV (%)", title="(a) Quality and recommendation risk")
    axes[1].set(xlabel="Mean optimization runtime (seconds)",
                ylabel=r"Mean constraint $\log\sigma_3^2$ RMSE", title="(b) Variance prediction and runtime")
    axes[1].set_xscale("log")
    for ax in axes:
        ax.margins(x=0.18, y=0.18)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False)
    fig.suptitle("N = 800; both panels average the same ten benchmarks")
    fig.tight_layout(rect=[0, 0.2, 1, 0.95])
    _save(fig, out_dir, "fig2_n500_safety_accuracy_pareto")


def make_fig3_contrasts(lut, raw, out_dir):
    fig, axes = plt.subplots(1, 3, figsize=(12, 5.5))
    budgets = [300, 500, 800]
    for method in ["S-HetMOO", "hetGP-cParEGO", "R1-ZeroRep-S-HetMOO", "SAASBO-cMOO", "BoTorch-qLogNEHVI"]:
        values = [float(lut[("HD-Nonlin-20", b, method)]["logvar3_rmse_mean"]) for b in budgets]
        axes[0].plot(budgets, values, label=method_label(method), color=PALETTE[method], marker=MARKERS[method])
    axes[0].set(title="(a) Variance prediction across policies", xlabel="Optimization evaluation budget N",
                ylabel=r"Constraint $\log\sigma_3^2$ RMSE", xticks=budgets)
    axes[0].legend(fontsize=10, loc="upper left", bbox_to_anchor=(0, -0.16), frameon=False)
    methods = ["S-HetMOO", "SAASBO-cMOO", "BoTorch-qLogNEHVI", "Pooled-S-MOO", "hetGP-cParEGO", "MORBO-c"]
    x = np.arange(len(methods))
    for shift, problem, label, color in [(-0.19, "HD-Spectral-30", "Ordered profile", "#0072B2"),
                                            (0.19, "HD-Spectral-30-Permuted", "Permuted profile", "#E69F00")]:
        values = [100 * float(lut[(problem, 500, m)]["hv_ratio_mean"]) for m in methods]
        axes[1].bar(x + shift, values, width=0.38, label=label, color=color)
    axes[1].set(title="(b) Sensitivity to profile structure", ylabel="Feasible HV / reference HV (%)")
    for shift, budget, color in [(-0.19, 500, "#009E73"), (0.19, 800, "#D55E00")]:
        values = []
        for method in methods:
            selected = [r for r in raw if r["problem"] == "HD-Skewed-20" and int(r["budget"]) == budget and r["method"] == method]
            margins = [float(r["max_viol"]) for r in selected if r["max_viol"] is not None]
            if len(margins) != len(selected) or not margins:
                raise ValueError("Missing returned-set margin: report empty recommendations separately before plotting")
            values.append(float(np.mean(margins)))
        axes[2].bar(x + shift, values, width=0.38, label=f"N = {budget}", color=color)
    axes[2].set(title="(c) Returned-set margin under skewed noise", ylabel="Mean run maximum positive chance margin")
    for ax in axes[1:]:
        ax.set_xticks(x, [method_label(m) for m in methods], rotation=45, ha="right", fontsize=10)
    profile_handles, profile_labels = axes[1].get_legend_handles_labels()
    budget_handles, budget_labels = axes[2].get_legend_handles_labels()
    fig.legend(profile_handles + budget_handles, profile_labels + budget_labels,
               loc="upper center", bbox_to_anchor=(0.63, 1), ncol=4,
               fontsize=10, frameon=False)
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    _save(fig, out_dir, "fig3_mechanisms_gates")


def make_fig4_engineering(results_root, out_dir):
    methods = ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "SAASBO-cMOO",
               "BoTorch-qLogNEHVI", "hetGP-cParEGO", "Tan-GPR-KG-Fixed", "MORBO-c"]
    cases = [
        ("ED-Staff-24", "results_ed24_v23_20seeds", "ed24_full_summary.csv", 500),
        ("CAISO-driven microgrid", "results_microgrid24_caiso2024_20seeds", "microgrid24_full_summary.csv", 800),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    short_labels = ["S-HetMOO", "Pooled", "Gaussian plugin", "SAAS", "BoTorch",
                    "Variance-GP ParEGO", "Tan adapter", "MORBO-inspired"]
    x = np.arange(len(methods))
    for row_idx, (name, directory, summary, risk_budget) in enumerate(cases):
        rows = {(int(r["budget"]), r["method"]): r for r in _read_csv(results_root / directory / summary)}
        quality, cvr_ax, risk_ax = axes[row_idx]
        for shift, budget, color in [(-0.25, 300, "#56B4E9"), (0, 500, "#0072B2"), (0.25, 800, "#332288")]:
            means = [float(rows[(budget, m)]["oos_hv_strict_mean"]) for m in methods]
            se = [float(rows[(budget, m)]["oos_hv_strict_std"]) / np.sqrt(int(rows[(budget, m)]["n_seeds"])) for m in methods]
            quality.bar(x + shift, means, width=0.25, yerr=se, capsize=1.5, color=color, label=f"N = {budget}")
        quality.set(title=name, ylabel="Feasible HV\n(5% OOS criterion)")
        quality.legend(fontsize=9)
        cvr = [100 * float(rows[(risk_budget, m)]["oos_cvr_strict_mean"]) for m in methods]
        cvr_ax.bar(x, cvr, color=[PALETTE[m] for m in methods])
        cvr_ax.set(title=f"N = {risk_budget}: recommendation risk",
                   ylabel="Empirically infeasible\nrecommendations (%)")
        for shift, field, label, color in [(-0.19, "mean_run_max_viol_prob", "Mean of run maxima", "#009E73"),
                                         (0.19, "worst_run_max_viol_prob", "Maximum across runs", "#D55E00")]:
            values = [100 * float(rows[(risk_budget, m)][field]) for m in methods]
            risk_ax.bar(x + shift, values, width=0.38, label=label, color=color)
        risk_ax.axhline(5, color="black", linestyle="--", linewidth=1, label="Per-design risk threshold (5%)")
        risk_ax.set(title=f"N = {risk_budget}: design risk", ylabel="OOS violation probability (%)")
        for ax in axes[row_idx]:
            ax.set_xticks(x, short_labels, rotation=55, ha="right", fontsize=10)
            ax.tick_params(axis="y", labelsize=10)
            ax.title.set_fontsize(11)
            ax.yaxis.label.set_fontsize(11)
    handles, labels = axes[0, 2].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", bbox_to_anchor=(0.99, 1),
               ncol=3, fontsize=10, frameon=False)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    _save(fig, out_dir, "fig4_engineering_cases")


def main():
    parser = argparse.ArgumentParser(description="Figures from the completed corrected result merge")
    parser.add_argument("--results-root", type=Path, required=True, help="Merged root containing MERGE_SUMMARY.json and results_* directories")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT, help="New figure output directory")
    args = parser.parse_args()
    results_root, out_dir = args.results_root.resolve(), args.out_dir.resolve()
    require_complete_results(results_root)
    if out_dir == (ROOT / "paper" / "figures").resolve():
        raise ValueError("Historical paper/figures must be preserved; choose a new output directory")
    phase4 = results_root / "results_phase4_20seeds"
    rows = _read_csv(phase4 / "phase4_summary.csv")
    lut = {(r["problem"], int(r["budget"]), r["method"]): r for r in rows}
    raw = [json.loads(line) for line in (phase4 / "phase4_runs.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    out_dir.mkdir(parents=True, exist_ok=True)
    make_fig1_scaling(lut, out_dir)
    make_fig2_tradeoffs(lut, out_dir)
    make_fig3_contrasts(lut, raw, out_dir)
    make_fig4_engineering(results_root, out_dir)
    print(f"FIGURES_COMPLETE count=4 results_root={results_root} out_dir={out_dir}")


if __name__ == "__main__":
    main()
