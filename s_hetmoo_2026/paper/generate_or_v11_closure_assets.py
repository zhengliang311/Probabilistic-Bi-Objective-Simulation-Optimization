"""Zero-simulation closure script for OR-v11: redraws collision-free Figure 3 and updates FIGURE_INPUT_AND_COVERAGE.json."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


ALL_SYN_PROBLEMS = 10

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


def _read_trace_csv(path: Path, coverage: dict) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        data = list(csv.DictReader(stream))
    for row in data:
        if path.name == "phase4_trace_summary.csv":
            problem = row["problem"]
        elif path.name == "ed24_trace_summary.csv":
            problem = "ED-Staff-24"
        else:
            problem = "Microgrid-BESS-24"
        key = (problem, int(row["budget"]), int(row["evals"]), row["stage"])
        evidence = coverage[key]
        if int(row["n_seeds"]) != evidence["n_seeds"]:
            raise ValueError(f"Summary/raw trace denominator mismatch: {key}")
        row["gd_n"] = evidence["gd_valid"]
        row["igd_n"] = evidence["igd_valid"]
    return data


def redraw_fig3_clean(results_root: Path, audit: dict, out_dir: Path) -> dict:
    coverage = {(r["problem"], r["budget"], r["evals"], r["stage"]): r for r in audit["trace_coverage"]}
    p4_rows = _read_trace_csv(results_root / "results_phase4_20seeds" / "phase4_trace_summary.csv", coverage)
    ed_rows = _read_trace_csv(results_root / "results_ed24_v23_20seeds" / "ed24_trace_summary.csv", coverage)
    mg_rows = _read_trace_csv(results_root / "results_microgrid24_caiso2024_20seeds" / "microgrid24_trace_summary.csv", coverage)

    focus_probs = [
        ("HD-Nonlin-20", "#004488", "o", "-"),
        ("HD-Sparse-50", "#009E73", "s", "--"),
        ("HD-Spectral-30", "#D55E00", "^", "-."),
        ("HD-Skewed-20", "#882255", "D", ":"),
        ("Homo-Null-20", "#666666", "v", "--"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.85))

    # Panels (a), (b), (c): Synthetic HV, GD, IGD trajectories at N=800
    for prob, col, mk, ls in focus_probs:
        sub = sorted(
            [r for r in p4_rows if r["problem"] == prob and r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        xs = np.array([int(r["evals"]) for r in sub], dtype=float)
        n_s = np.array([max(int(r["n_seeds"]), 1) for r in sub], dtype=float)

        hv = 100.0 * np.array([float(r["hv_ratio_mean"]) for r in sub])
        hv_se = 100.0 * np.array([float(r["hv_ratio_std"]) for r in sub]) / np.sqrt(n_s)
        complete = n_s == 20
        axes[0, 0].errorbar(
            xs, np.where(complete, hv, np.nan), yerr=hv_se, color=col, marker=mk,
            linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob,
        )
        for idx in np.flatnonzero(~complete):
            axes[0, 0].errorbar(
                [xs[idx]], [hv[idx]], yerr=[hv_se[idx]], color=col, marker=mk,
                markerfacecolor="white", linestyle="none", capsize=1.6, markersize=4.0,
            )

        gd_sub = [
            (int(r["evals"]), float(r["gd_mean"]), float(r["gd_std"]) / np.sqrt(max(int(r["gd_n"]), 1)), int(r["n_seeds"]) == 20)
            for r in sub if r.get("gd_mean") not in (None, "")
        ]
        if gd_sub:
            gxs, gys, gse, gfull = zip(*gd_sub)
            gfull = np.array(gfull)
            axes[0, 1].errorbar(
                gxs, np.where(gfull, gys, np.nan), yerr=gse, color=col, marker=mk,
                linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob,
            )
            for idx in np.flatnonzero(~gfull):
                axes[0, 1].errorbar(
                    [gxs[idx]], [gys[idx]], yerr=[gse[idx]], color=col, marker=mk,
                    markerfacecolor="white", linestyle="none", capsize=1.6, markersize=4.0,
                )

        igd_sub = [
            (int(r["evals"]), float(r["igd_mean"]), float(r["igd_std"]) / np.sqrt(max(int(r["igd_n"]), 1)), int(r["n_seeds"]) == 20)
            for r in sub if r.get("igd_mean") not in (None, "")
        ]
        if igd_sub:
            ixs, iys, ise, ifull = zip(*igd_sub)
            ifull = np.array(ifull)
            axes[0, 2].errorbar(
                ixs, np.where(ifull, iys, np.nan), yerr=ise, color=col, marker=mk,
                linestyle=ls, markersize=4.0, capsize=1.6, linewidth=1.6, label=prob,
            )
            for idx in np.flatnonzero(~ifull):
                axes[0, 2].errorbar(
                    [ixs[idx]], [iys[idx]], yerr=[ise[idx]], color=col, marker=mk,
                    markerfacecolor="white", linestyle="none", capsize=1.6, markersize=4.0,
                )

    for ax in axes[0]:
        ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax.set_xlim(90, 825)
        ax.set_xlabel("Optimization evaluations $t$")
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[0, 0].set_title("(a) Synthetic Feasible HV ($N=800$)", fontweight="bold")
    axes[0, 1].set_ylabel("Generational Distance (GD)")
    axes[0, 1].set_title("(b) Synthetic GD Trajectory ($N=800$)", fontweight="bold")
    axes[0, 2].set_ylabel("Inverted Gen. Distance (IGD)")
    axes[0, 2].set_title("(c) Synthetic IGD Trajectory ($N=800$)", fontweight="bold")
    axes[0, 0].text(
        0.97, 0.12,
        "$t=760$: Nonlin/Skewed $n=17$\nSparse-50 $n=14$; others $n=20$",
        transform=axes[0, 0].transAxes, ha="right", fontsize=6.7,
        bbox={"facecolor": "white", "alpha": 0.88, "edgecolor": "none", "pad": 1.5},
    )

    # Panel (d): 10-Problem Mean Synthetic HV + CVR
    by_ev: dict[int, list[dict]] = {}
    for r in p4_rows:
        if r["method"] == "S-HetMOO" and int(r["budget"]) == 800:
            by_ev.setdefault(int(r["evals"]), []).append(r)
    evs_all = sorted(e for e, lst in by_ev.items() if len(lst) == ALL_SYN_PROBLEMS)
    hv_agg = [100.0 * np.mean([float(r["hv_ratio_mean"]) for r in by_ev[e]]) for e in evs_all]
    cvr_agg = [100.0 * np.mean([float(r["cvr_mean"]) for r in by_ev[e]]) for e in evs_all]
    ax_d = axes[1, 0]
    complete_d = np.array([all(int(r["n_seeds"]) == 20 for r in by_ev[e]) for e in evs_all])
    l1 = ax_d.plot(
        evs_all, np.where(complete_d, hv_agg, np.nan),
        color="#004488", marker="o", linewidth=2.0, markersize=4.5, label="Mean HV (%)",
    )
    for idx in np.flatnonzero(~complete_d):
        ax_d.plot([evs_all[idx]], [hv_agg[idx]], color="#004488", marker="o", markerfacecolor="white", linestyle="none", markersize=4.5)
        ax_d.annotate(
            "$n = 14\u201320$",
            (evs_all[idx], hv_agg[idx]),
            xytext=(-44, -18),
            textcoords="offset points",
            fontsize=6.9,
            color="#004488",
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.0},
        )
    ax_d.set_ylabel("10-Prob. Mean HV (%)", color="#004488")
    ax_d.tick_params(axis="y", labelcolor="#004488")
    ax_d2 = ax_d.twinx()
    ax_d2.spines["top"].set_visible(False)
    ax_d2.grid(False)
    l2 = ax_d2.plot(
        evs_all, np.where(complete_d, cvr_agg, np.nan),
        color="#D55E00", marker="s", linestyle="--", linewidth=1.7, markersize=4.2, label="Mean CVR (%)",
    )
    for idx in np.flatnonzero(~complete_d):
        ax_d2.plot([evs_all[idx]], [cvr_agg[idx]], color="#D55E00", marker="s", markerfacecolor="white", linestyle="none", markersize=4.2)
    ax_d2.set_ylabel("10-Prob. Mean CVR (%)", color="#D55E00")
    ax_d2.tick_params(axis="y", labelcolor="#D55E00")
    ax_d.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
    ax_d.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
    ax_d.set_xlim(90, 825)
    ax_d.set_xlabel("Optimization evaluations $t$")
    ax_d.set_title("(d) 10-Prob. Mean HV vs. CVR", fontweight="bold")
    ax_d.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="center right", frameon=True, framealpha=0.9, fontsize=7.3)

    # Panels (e), (f): ED-Staff-24 and Microgrid-BESS-24 OOS HV & CVR trajectories
    for ax, rows_eng, title_str, is_mg in (
        (axes[1, 1], ed_rows, "(e) ED-Staff-24 OOS Trajectory", False),
        (axes[1, 2], mg_rows, "(f) Microgrid-BESS-24 OOS Trajectory", True),
    ):
        sub = sorted(
            [r for r in rows_eng if r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        xs = [int(r["evals"]) for r in sub]
        hv = [float(r["oos_hv_strict_mean"]) for r in sub]
        hv_se = [float(r["oos_hv_strict_std"]) / np.sqrt(max(int(r["n_seeds"]), 1)) for r in sub]
        cvr = [100.0 * float(r["oos_cvr_strict_mean"]) for r in sub]
        complete = np.array([int(r["n_seeds"]) == 20 for r in sub])
        l1 = ax.errorbar(
            xs, np.where(complete, hv, np.nan), yerr=hv_se,
            color="#004488", marker="o", linewidth=2.0, markersize=4.3, capsize=1.8, label="Strict OOS HV",
        )
        for idx, row in enumerate(sub):
            if not complete[idx]:
                ax.errorbar(
                    [xs[idx]], [hv[idx]], yerr=[hv_se[idx]],
                    color="#004488", marker="o", markerfacecolor="white", linestyle="none", capsize=1.8, markersize=4.3,
                )
        ax.set_ylabel("Strict OOS HV", color="#004488")
        ax.tick_params(axis="y", labelcolor="#004488")
        ax2 = ax.twinx()
        ax2.spines["top"].set_visible(False)
        ax2.grid(False)
        l2 = ax2.plot(
            xs, np.where(complete, cvr, np.nan),
            color="#D55E00", marker="^", linestyle="--", linewidth=1.7, markersize=4.3, label="OOS CVR (%)",
        )
        for idx, row in enumerate(sub):
            if not complete[idx]:
                ax2.plot([xs[idx]], [cvr[idx]], color="#D55E00", marker="^", markerfacecolor="white", linestyle="none", markersize=4.3)
        ax2.set_ylabel("OOS CVR (%)", color="#D55E00")
        ax2.tick_params(axis="y", labelcolor="#D55E00")
        ax.axvline(110, color="#777777", linestyle=":", linewidth=0.95)
        ax.axvline(720, color="#BB0000", linestyle=":", linewidth=0.95)
        ax.set_xlim(90, 835)
        ax.set_xlabel("Optimization evaluations $t$")
        ax.set_title(title_str, fontweight="bold")
        handles_e = [l1, l2[0]]
        if not is_mg:
            ax.legend(handles_e, ["Strict OOS HV", "OOS CVR (%)"], loc="lower center", frameon=True, framealpha=0.92, fontsize=7.2)
        else:
            # Collision-free placement: add clean lower/upper air so the legend and t=760 note touch zero curves or markers.
            ax.set_ylim(-0.0022, 0.0155)
            ax.set_yticks([0.000, 0.005, 0.010, 0.015])
            ax2.set_ylim(36.0, 102.0)
            ax2.set_yticks([50, 60, 70, 80, 90, 100])
            ax.legend(
                handles_e, ["Strict OOS HV", "OOS CVR (%)"],
                loc="upper left", bbox_to_anchor=(0.15, 0.99), frameon=True, framealpha=0.92, fontsize=7.2,
            )
            ax.text(
                0.55, 0.035,
                "$t=760$: $n=17$ (hollow)",
                transform=ax.transAxes, ha="center", va="bottom", fontsize=6.9, color="#004488",
                bbox={"facecolor": "white", "alpha": 0.92, "edgecolor": "#CCCCCC", "linewidth": 0.5, "pad": 1.6},
            )

    handles, labels = axes[0, 0].get_legend_handles_labels()
    handles.extend([
        Line2D([0], [0], color="#777777", linestyle=":", linewidth=1.1, label="Stage 1\u21922 ($t=110$)"),
        Line2D([0], [0], color="#BB0000", linestyle=":", linewidth=1.1, label="Stage 2\u21923 ($t=720$)"),
    ])
    labels.extend(["Stage 1\u21922 ($t=110$)", "Stage 2\u21923 ($t=720$)"])
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=8.0, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90], w_pad=2.1)

    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"fig3_iterative_trajectories.{ext}")
    plt.close(fig)

    partial_t760 = {
        r["problem"]: r["n_seeds"]
        for r in audit["trace_coverage"]
        if r["budget"] == 800 and r["evals"] == 760 and r["n_seeds"] < 20
    }
    finite_gd_sub = {
        f"{r['problem']}@t={r['evals']}": {"n_seeds": r["n_seeds"], "gd_valid": r["gd_valid"], "igd_valid": r["igd_valid"]}
        for r in audit["trace_coverage"]
        if r["budget"] == 800 and (r["gd_valid"] < r["n_seeds"] or r["igd_valid"] < r["n_seeds"])
    }
    return {
        "script": "generate_or_v11_closure_assets.py",
        "zero_new_simulations": True,
        "partial_cohort_t760_n": partial_t760,
        "nonempty_feasible_gd_igd_subset": finite_gd_sub,
        "disconnected_partial_cohorts": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--results-root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results_or_v10_20261130" / "merged",
    )
    parser.add_argument(
        "--audit-json",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "reviews" / "review_b72d1f1_20261130" / "server_audit" / "TRACE_COST_AUDIT.json",
    )
    parser.add_argument(
        "--paper-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "or_v11_20261201",
    )
    args = parser.parse_args()

    audit = json.loads(args.audit_json.read_text(encoding="utf-8"))
    fig_dir = args.paper_dir / "figures"
    fig3_meta = redraw_fig3_clean(args.results_root, audit, fig_dir)

    cov_path = fig_dir / "FIGURE_INPUT_AND_COVERAGE.json"
    cov = json.loads(cov_path.read_text(encoding="utf-8"))
    cov["fig3_iterative_trajectories"] = fig3_meta
    cov_path.write_text(json.dumps(cov, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "OK", "fig3_meta": fig3_meta}, indent=2))


if __name__ == "__main__":
    main()
