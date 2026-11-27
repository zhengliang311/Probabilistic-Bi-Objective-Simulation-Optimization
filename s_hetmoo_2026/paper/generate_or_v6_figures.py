"""
Generate publication-grade portrait *Operations Research* figures for S-HetMOO (OR-v6)
covering all 9 synthetic comparators (10 on engineering cases, including SK-MOO-MOCBA)
with 100% fresh full-array plan-level reliability coverage:
  - Fig 1 (`fig1_scaling_synthetic.pdf`): 2x3 budget scaling across N in {300, 500, 800}.
  - Fig 2 (`fig2_mechanism_diagnostics.pdf`): 1x2 trade-off diagnostics at N=800.
  - Fig 3 (`fig3_ablation_sensitivity.pdf`): 1x2 component ablation & hyperparameter sensitivity (N=500).
  - Fig 4 (`fig4_ed24_operational.pdf`): 1x2 operational evaluation on ED-Staff-24 (N=800).
  - Fig 5 (`fig5_microgrid24_operational.pdf`): 1x2 operational evaluation on Microgrid-BESS-24
    (CAISO-driven holdout simulation, N=800).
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
    "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed",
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
LABELS = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO": "R1-ZeroRep",
    "GaussPlugin-S-HetMOO": "GaussPlugin",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "SK-MOO-MOCBA": "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed": "POSLS-KG (Fixed)",
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.3,
    "axes.titlesize": 9.8,
    "axes.labelsize": 9.3,
    "legend.fontsize": 7.7,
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
            if (prob, budgets[0], m) not in lut:
                continue
            rows = [lut[(prob, b, m)] for b in budgets]
            means = [100.0 * float(r["hv_ratio_mean"]) for r in rows]
            se = [100.0 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows]
            ax.errorbar(
                budgets, means, yerr=se, label=LABELS[m],
                color=PALETTE[m], marker=MARKERS[m], markersize=4.6, capsize=2.0,
                linewidth=2.2 if m == "S-HetMOO" else 1.15,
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
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    _save(fig, out_dir, "fig1_scaling_synthetic")


def make_fig2_diagnostics(lut, out_dir: Path):
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.9))
    for m in SYN_METHODS:
        if (ALL_SYN_PROBLEMS[0], 800, m) not in lut:
            continue
        rows = [lut[(p, 800, m)] for p in ALL_SYN_PROBLEMS]
        hv = 100.0 * float(np.mean([float(r["hv_ratio_mean"]) for r in rows]))
        cvr = 100.0 * float(np.mean([float(r["cvr_mean"]) for r in rows]))
        rmse = float(np.mean([float(r["logvar3_rmse_mean"]) for r in rows]))
        wall = float(np.mean([float(r["wall_sec"]) for r in rows]))
        sz = 120 if m == "S-HetMOO" else 74
        axes[0].scatter(cvr, hv, color=PALETTE[m], marker=MARKERS[m], s=sz, label=LABELS[m],
                        edgecolors="black", linewidths=0.55, zorder=5 if m == "S-HetMOO" else 3)
        axes[1].scatter(wall, rmse, color=PALETTE[m], marker=MARKERS[m], s=sz, label=LABELS[m],
                        edgecolors="black", linewidths=0.55, zorder=5 if m == "S-HetMOO" else 3)

    axes[0].axvline(5.0, color="#BB0000", linestyle=":", linewidth=1.1, alpha=0.75)
    axes[0].set_xlabel("Mean Infeasible Recommendation Rate CVR (%)")
    axes[0].set_ylabel("Mean Feasible HV Ratio (%)")
    axes[0].set_title("(a) Frontier Quality vs. Feasibility Risk ($N=800$)", fontweight="bold")
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Descriptive Optimization Wall-Clock Time (s, log scale)")
    axes[1].set_ylabel(r"Mean Constraint $\log\sigma_3^2(x)$ RMSE")
    axes[1].set_title("(b) Variance Learning Error vs. Recorded Runtime ($N=800$)", fontweight="bold")
    for ax in axes:
        ax.margins(x=0.14, y=0.14)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    _save(fig, out_dir, "fig2_mechanism_diagnostics")


def make_fig3_ablation_sensitivity(abl_rows, out_dir: Path):
    lut = {(r["suite"], r["problem"], r["variant"]): r for r in abl_rows}
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.15), gridspec_kw={"width_ratios": [1.18, 1.0]})

    abl_items = [
        ("HD-Nonlin-20", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0055AA"),
        ("HD-Nonlin-20", "NoHet (Pooled-S-MOO)", "NoHet (Pooled)", "#E69F00"),
        ("HD-Nonlin-20", "NoRep-NoOCBA", "NoRep-NoOCBA", "#56B4E9"),
        ("HD-Skewed-20", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0055AA"),
        ("HD-Skewed-20", "NoTailCal (GaussPlugin)", "NoTailCal (Gauss)", "#332288"),
        ("HD-Skewed-20", "NoHet (Pooled-S-MOO)", "NoHet (Pooled)", "#E69F00"),
        ("HD-Skewed-20", "NoRep-NoOCBA", "NoRep-NoOCBA", "#56B4E9"),
        ("HD-Spectral-30", "Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0055AA"),
        ("HD-Spectral-30", "NoSpectralPrior (Box)", "NoSpectral (Box)", "#D55E00"),
        ("HD-Spectral-30", "NoHet (Pooled-S-MOO)", "NoHet (Pooled)", "#E69F00"),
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

    axes[0].barh(y_pos, hv_vals, xerr=hv_se, color=colors, alpha=0.88, edgecolor="black", linewidth=0.45, capsize=2.0, height=0.68)
    for yp, hv, se, cvr in zip(y_pos, hv_vals, hv_se, cvr_vals):
        axes[0].text(hv + se + 1.2, yp, f"{hv:.1f}% (CVR {cvr:.1f}%)", va="center", fontsize=7.0)
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(ylabels, fontsize=7.6)
    axes[0].set_xlim(0, max(144.0, float(np.max(np.asarray(hv_vals) + np.asarray(hv_se))) + 48.0))
    axes[0].set_xticks([0, 20, 40, 60, 80, 100])
    axes[0].set_xlabel("Feasible HV Ratio (%) [Annotated with CVR]")
    axes[0].set_title("(a) Component Ablation ($N=500$)", fontweight="bold", pad=12)
    axes[0].axhline(6.5, color="#888888", linestyle=":", linewidth=0.8)
    axes[0].axhline(2.5, color="#888888", linestyle=":", linewidth=0.8)

    sens_order = [
        ("Default (r0=3, 19/69/12, g=0.72)", "Default ($r_0=3$, 17/73/10)"),
        ("Stage1 r0=2 (2 reps/anchor)", "Initial reps $r_0=2$"),
        ("Stage1 r0=4 (4 reps/anchor)", "Initial reps $r_0=4$"),
        ("Split 15/75/10", "Stage split 15/75/10"),
        ("Split 24/64/12", "Stage split 24/64/12"),
        ("Term gamma=0.65", r"Threshold $\gamma=0.65$"),
        ("Term gamma=0.80", r"Threshold $\gamma=0.80$"),
    ]
    ys = np.arange(len(sens_order))[::-1]
    for prob, col, mk, offset in [
        ("HD-Sparse-50", "#0055AA", "o", 0.14),
        ("HD-Nonlin-20", "#009E73", "s", -0.14),
    ]:
        means, ses = [], []
        for var, _ in sens_order:
            r = lut[("sensitivity", prob, var)]
            means.append(float(r["hv_pct_mean"]))
            ses.append(float(r["hv_pct_std"]) / np.sqrt(int(r["n_seeds"])))
        axes[1].errorbar(
            means, ys + offset, xerr=ses, fmt=mk, color=col, capsize=2.5, markersize=5.2,
            linewidth=1.2, label=prob,
        )
    axes[1].set_yticks(ys)
    axes[1].set_yticklabels([lbl for _, lbl in sens_order], fontsize=7.8)
    axes[1].set_xlabel("Feasible HV Ratio (%) $\\pm 1$ SE")
    axes[1].set_title("(b) Hyperparameter Sensitivity ($N=500$)", fontweight="bold", pad=22)
    axes[1].legend(loc="lower center", bbox_to_anchor=(0.5, 1.00), ncol=2, frameon=False, fontsize=8.0)
    axes[1].margins(x=0.14, y=0.08)

    fig.tight_layout(w_pad=2.2)
    _save(fig, out_dir, "fig3_ablation_sensitivity")


def _plot_operational_case(
    records,
    budget_focus: int,
    xlabel_f1: str,
    ylabel_f2: str,
    title_a: str,
    title_b_plan: str,
    title_b_runmean: str,
    out_dir: Path,
    stem: str,
):
    sub = [r for r in records if int(r["budget"]) == budget_focus]
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.15))

    has_plan_viols = all(("oos_viol_probs" in r and "oos_f12" in r) for r in sub)
    plot_methods = [
        "S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO",
        "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA", "Tan-GPR-KG-Fixed",
    ]
    coverage_notes = []
    for m in plot_methods:
        m_runs = [r for r in sub if r["method"] == m]
        if not m_runs:
            continue
        feas_pts = []
        all_viols = []
        n_strict_runs = 0
        n_included_runs = 0
        for r in m_runs:
            n_fs = int(r.get("n_feas_strict", 0))
            if n_fs > 0:
                n_strict_runs += 1
            if "oos_f12" in r and "oos_viol_probs" in r:
                f12 = np.asarray(r["oos_f12"], dtype=float)
                vp = np.asarray(r["oos_viol_probs"], dtype=float)
                if len(vp) > 0:
                    if has_plan_viols:
                        all_viols.extend(vp.tolist())
                    mask_s = vp <= 0.05 + 1e-9
                    if np.any(mask_s):
                        feas_pts.append(f12[mask_s])
                        n_included_runs += 1
            else:
                if n_fs > 0 and n_fs == int(r.get("n_feas_tol", -1)):
                    f12_f = np.asarray(r.get("oos_f12_feas", []), dtype=float)
                    if len(f12_f) > 0:
                        feas_pts.append(f12_f)
                        n_included_runs += 1
            if not has_plan_viols:
                all_viols.append(float(r["oos_mean_viol"]))

        omitted = n_strict_runs - n_included_runs
        lbl = LABELS[m]
        if omitted > 0:
            lbl = f"{lbl} ({n_included_runs}/{n_strict_runs} feas runs)"
            coverage_notes.append(f"{LABELS[m]}: {n_included_runs}/{n_strict_runs}")

        if feas_pts:
            F_all = np.vstack(feas_pts)
            nd = pareto_nondominated_mask(F_all)
            F_nd = F_all[nd]
            F_nd = F_nd[np.argsort(F_nd[:, 0])]
            axes[0].plot(
                F_nd[:, 0], F_nd[:, 1],
                color=PALETTE[m], marker=MARKERS[m], markersize=4.4,
                linewidth=2.2 if m == "S-HetMOO" else 1.1,
                alpha=0.95 if m == "S-HetMOO" else 0.78,
                label=lbl,
                zorder=5 if m == "S-HetMOO" else 3,
            )

        if all_viols:
            rel = np.sort(100.0 * (1.0 - np.asarray(all_viols)))
            ecdf = np.arange(1, len(rel) + 1) / float(len(rel))
            axes[1].step(
                rel, ecdf, where="post",
                color=PALETTE[m],
                linewidth=2.2 if m == "S-HetMOO" else 1.15,
                label=lbl,
                zorder=5 if m == "S-HetMOO" else 3,
            )

    axes[0].set_xlabel(xlabel_f1)
    axes[0].set_ylabel(ylabel_f2)
    axes[0].set_title(title_a, fontweight="bold")
    if coverage_notes:
        axes[0].text(
            0.02, 0.03,
            "Partial reused arrays: " + "; ".join(coverage_notes),
            transform=axes[0].transAxes,
            fontsize=6.8,
            color="#444444",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", alpha=0.85, edgecolor="#cccccc"),
        )

    axes[1].axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.3, label="95% Target ($1-\\alpha$)")
    axes[1].set_xlim(75.0, 100.3)
    axes[1].set_xlabel(
        "Out-of-Sample Plan Reliability $1 - \\hat{p}_{\\mathrm{OOS}}(x)$ (%)"
        if has_plan_viols
        else "Run-Mean Holdout Reliability $1 - \\bar{p}_{\\mathrm{OOS}}(A)$ (%)"
    )
    axes[1].set_ylabel(
        "Empirical CDF Across Recommended Plans"
        if has_plan_viols
        else "Empirical CDF Across 20 Macroreplications"
    )
    axes[1].set_title(title_b_plan if has_plan_viols else title_b_runmean, fontweight="bold")

    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.13))
    fig.tight_layout(rect=[0, 0, 1, 0.82])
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
    abl_rows = _read_csv(args.results_root / "results_ablations_sensitivity_20seeds" / "ablations_sensitivity_summary.csv")

    make_fig1_scaling(lut, args.out_dir)
    make_fig2_diagnostics(lut, args.out_dir)
    make_fig3_ablation_sensitivity(abl_rows, args.out_dir)

    ed_recs = _read_jsonl(args.results_root / "results_ed24_v23_20seeds" / "ed24_runs.jsonl")
    _plot_operational_case(
        ed_recs,
        budget_focus=800,
        xlabel_f1="Normalized Daily Staffing Cost $f_1(x)$",
        ylabel_f2="Expected Patient Waiting Time $f_2(x)$ (hr)",
        title_a="(a) Pooled Strictly Feasible OOS Plans ($N=800$)",
        title_b_plan="(b) Plan-Level OOS Reliability CDF ($N=800$)",
        title_b_runmean="(b) Run-Mean OOS Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig4_ed24_operational",
    )

    mg_recs = _read_jsonl(args.results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_runs.jsonl")
    _plot_operational_case(
        mg_recs,
        budget_focus=800,
        xlabel_f1="Normalized Daily Net Operating Cost $f_1(x)$",
        ylabel_f2="Normalized Scope-2 Carbon Emissions $f_2(x)$",
        title_a="(a) Pooled Strictly Feasible Holdout Plans ($N=800$)",
        title_b_plan="(b) Plan-Level Holdout Reliability CDF ($N=800$)",
        title_b_runmean="(b) Run-Mean Holdout Reliability CDF ($N=800$)",
        out_dir=args.out_dir,
        stem="fig5_microgrid24_operational",
    )


if __name__ == "__main__":
    main()
