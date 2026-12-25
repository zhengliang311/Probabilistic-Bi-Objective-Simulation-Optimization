"""Zero-simulation OR-v13 table, figure, and complete Holm-family audit generator (5 published-method adaptations).

Reads frozen saved summaries & server audit JSONs only (`new_simulations = 0`):
  - Recomputes exact double-precision Holm-Bonferroni adjusted p-values for BOTH the
    original 588-comparison family (zero-discrepancy check) and the retained 516-comparison
    5-published-adaptation family across all 72 problem-budget-cohort blocks.
  - Writes complete machine-generated HOLM_RETAINED_COMPARISONS.csv, HOLM_FAMILY_SHIFTS.csv,
    HOLM_FAMILY_AUDIT.json, sensitivity_n800_5ext_compact.csv, and OR_V13_METRICS_SUMMARY.json.
  - Regenerates all 9 data-driven LaTeX tables (with 4-decimal pairwise p-values) and
    Figs. 1, 2, 5, 6 + FIGURE_INPUT_AND_COVERAGE.json end-to-end.
"""

from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

# Ensure repository root is importable for `pareto_nondominated_mask`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from phase0_tan_errata.problems import pareto_nondominated_mask


EXCLUDED_METHOD = "Tan-GPR-KG-Fixed"

PROBLEMS = [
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
DISPLAY_PROB = {
    "Het-RZDT1": "Het-ZDT1",
    "Het-RZDT2": "Het-ZDT2",
    "Het-RZDT5-Smooth": "Het-ZDT5-Smooth",
    "HD-Sparse-20": "HD-Sparse-20",
    "HD-Sparse-50": "HD-Sparse-50",
    "HD-Nonlin-20": "HD-Nonlin-20",
    "HD-Spectral-30": "HD-Spectral-30",
    "HD-Spectral-30-Permuted": "HD-Spectral-30-Permuted",
    "HD-Skewed-20": "HD-Skewed-20",
    "Homo-Null-20": "Homo-Null-20",
    "ED-Staff-24": "ED-Staff-24",
    "Microgrid-BESS-24": "Microgrid-BESS-24",
}
SHORT_PROB_NAMES = {
    "Het-RZDT1": "Het-ZDT1",
    "Het-RZDT2": "Het-ZDT2",
    "Het-RZDT5-Smooth": "Het-ZDT5",
    "HD-Sparse-20": "HD-Sparse-20",
    "HD-Sparse-50": "HD-Sparse-50",
    "HD-Nonlin-20": "HD-Nonlin-20",
    "HD-Spectral-30": "HD-Spectral-30",
    "HD-Spectral-30-Permuted": "HD-Spec-Perm",
    "HD-Skewed-20": "HD-Skewed-20",
    "Homo-Null-20": "Homo-Null-20",
}

EXT5 = [
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
]
SYNTHETIC_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO",
    *EXT5,
]
ENGINEERING_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
    "SAASBO-cMOO",
    "BoTorch-qLogNEHVI",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
    "MORBO-c",
]
PLOT_ENG_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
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
}
FIG_LABELS = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Hom-S-MOO",
    "R1-ZeroRep-S-HetMOO": "Unrep-HetMOO",
    "GaussPlugin-S-HetMOO": "S-HetMOO (Gauss.)",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "SK-MOO-MOCBA": "SK-EHVI-Rep",
}
TEX_LABELS = {
    "S-HetMOO": r"\texttt{S-HetMOO}",
    "Pooled-S-MOO": r"\texttt{Hom-S-MOO}",
    "R1-ZeroRep-S-HetMOO": r"\texttt{Unrep-HetMOO}",
    "GaussPlugin-S-HetMOO": r"\texttt{S-HetMOO} (Gauss.)",
    "BoTorch-qLogNEHVI": r"\texttt{BoTorch-qLogNEHVI}",
    "SAASBO-cMOO": r"\texttt{SAASBO-cMOO}",
    "MORBO-c": r"\texttt{MORBO-c}",
    "hetGP-cParEGO": r"\texttt{hetGP-cParEGO}",
    "SK-MOO-MOCBA": r"\texttt{SK-EHVI-Rep}",
}
SHORT_COL_HDR = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Hom",
    "R1-ZeroRep-S-HetMOO": "Unrep",
    "GaussPlugin-S-HetMOO": "Gauss.",
    "BoTorch-qLogNEHVI": "BoTorch",
    "SAASBO-cMOO": "SAASBO",
    "MORBO-c": "MORBO",
    "hetGP-cParEGO": "hetGP",
    "SK-MOO-MOCBA": "SK-EHVI",
}
CASES = [
    ("ed24", "ED-Staff-24", "results_ed24_v23_20seeds", "ed24", 4),
    ("microgrid24", "Microgrid-BESS-24", "results_microgrid24_caiso2024_20seeds", "microgrid24", 4),
]
VARIANTS = {
    "Default (r0=3, 19/69/12, g=0.72)": r"Default ($r_0=3$, 17/73/10, $\gamma_{\mathrm{term}}=0.72$)",
    "Stage1 r0=2 (2 reps/anchor)": r"Initial replication $r_0=2$",
    "Stage1 r0=4 (4 reps/anchor)": r"Initial replication $r_0=4$",
    "Split 15/75/10": "Stage split 15/75/10",
    "Split 24/64/12": "Stage split 24/64/12",
    "Term gamma=0.65": r"Terminal threshold $\gamma_{\mathrm{term}}=0.65$",
    "Term gamma=0.80": r"Terminal threshold $\gamma_{\mathrm{term}}=0.80$",
    "Full S-HetMOO (v2.3)": r"Full \texttt{S-HetMOO}",
    "NoHet (Pooled-S-MOO)": r"\texttt{Hom-S-MOO} (pooled variance)",
    "NoRep-NoOCBA": "No adaptive or Stage-3 replication",
    "NoTailCal (GaussPlugin)": r"Gaussian quantile ($z_{0.95}$)",
    "NoSpectralPrior (Box)": "Coordinate box basis only (no DCT)",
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


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def index_rows(rows: list[dict], fields: tuple[str, ...]) -> dict:
    out = {}
    for r in rows:
        k = tuple(str(r[f]) for f in fields)
        if k in out:
            raise ValueError(f"Duplicate key: {k}")
        out[k] = r
    return out


def fmt_hu(val, digits: int = 2, scale: float = 1.0) -> str:
    if val is None or val == "":
        return "--"
    d = Decimal(str(scale * float(val)))
    q = Decimal("1") if digits == 0 else Decimal("1." + "0" * digits)
    return str(d.quantize(q, rounding=ROUND_HALF_UP))


def mean_sd(row, mean_key, sd_key, digits=2, scale=1.0, bold=False) -> str:
    a = fmt_hu(row.get(mean_key), digits, scale)
    b = fmt_hu(row.get(sd_key), digits, scale)
    if a == "--" or b == "--":
        return "--"
    return rf"\textbf{{{a}}}$\pm${b}" if bold else rf"${a}\pm{b}$"


def with_denom(val, rec, tot) -> str:
    return val + (rf" ($n={rec}$)" if int(rec) != int(tot) else "")


def rec_stat(row, field, *, sd=False, digits=1) -> str:
    v = mean_sd(row, field + "_mean", field + "_sd", digits) if sd else fmt_hu(row.get(field + "_mean"), digits)
    return with_denom(v, row[field + "_n_recorded"], row["n_runs"])


def prob_id(p: str) -> str:
    return f"P{PROBLEMS.index(p) + 1}" if p in PROBLEMS else p


def _holm_stepdown(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    out = [0.0] * m
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[idx]))
        out[idx] = running
    return out


def _sig_state(p: float, diff: float) -> str:
    if p < 0.05:
        return "Win" if diff > 0 else "Loss"
    return "NS"


def audit_holm_family_full(sens_wilcoxon_path: Path, out_dir: Path) -> tuple[dict, dict]:
    """Machine-compute full 588 -> 516 Holm audit (zero hardcoding) and return 5-ext lookup + summary."""
    all_rows = [dict(r) for r in read_csv(sens_wilcoxon_path)]
    assert len(all_rows) == 588, f"Expected 588 saved comparisons, got {len(all_rows)}"

    # 1. Recompute original full family and assert zero discrepancy vs archived holm_p
    orig_groups: dict[tuple, list[dict]] = {}
    for r in all_rows:
        orig_groups.setdefault((r["sample"], r["problem"], r["budget"], r["anchor"]), []).append(r)
    assert len(orig_groups) == 72, f"Expected 72 problem-budget-cohort blocks, got {len(orig_groups)}"

    max_orig_err = 0.0
    orig_lookup: dict[tuple, dict] = {}
    for g_rows in orig_groups.values():
        recomp = _holm_stepdown([float(x["wilcoxon_p"]) for x in g_rows])
        for x, hp in zip(g_rows, recomp):
            arch_hp = float(x["holm_p"])
            max_orig_err = max(max_orig_err, abs(hp - arch_hp))
            key = (x["sample"], x["problem"], str(x["budget"]), x["anchor"], x["vs_method"])
            orig_lookup[key] = {"old_holm": hp, "raw_p": float(x["wilcoxon_p"]), "hv_diff_mean": float(x["hv_diff_mean"])}
    assert max_orig_err < 1e-12, f"Archived old-family Holm mismatch: {max_orig_err}"

    # 2. Recompute retained 516-comparison family excluding EXCLUDED_METHOD
    retained = [dict(r) for r in all_rows if r["vs_method"] != EXCLUDED_METHOD]
    assert len(retained) == 516, f"Expected 516 retained comparisons, got {len(retained)}"
    new_groups: dict[tuple, list[dict]] = {}
    for r in retained:
        new_groups.setdefault((r["sample"], r["problem"], r["budget"], r["anchor"]), []).append(r)

    audit_rows: list[dict] = []
    shift_rows: list[dict] = []
    for g_rows in new_groups.values():
        recomp = _holm_stepdown([float(x["wilcoxon_p"]) for x in g_rows])
        for x, new_hp in zip(g_rows, recomp):
            key = (x["sample"], x["problem"], str(x["budget"]), x["anchor"], x["vs_method"])
            old_hp = orig_lookup[key]["old_holm"]
            diff = float(x["hv_diff_mean"])
            raw_p = float(x["wilcoxon_p"])
            x["holm_p"] = new_hp
            x["hv_diff_mean"] = diff
            x["wilcoxon_p"] = raw_p
            old_st = _sig_state(old_hp, diff)
            new_st = _sig_state(new_hp, diff)
            rec = {
                "sample": x["sample"],
                "problem": x["problem"],
                "display_problem": DISPLAY_PROB.get(x["problem"], x["problem"]),
                "budget": int(x["budget"]),
                "anchor": x["anchor"],
                "vs_method": x["vs_method"],
                "display_vs_method": FIG_LABELS.get(x["vs_method"], x["vs_method"]),
                "n_paired": int(x["n_paired"]),
                "hv_diff_mean": diff,
                "raw_p": raw_p,
                "old_holm": old_hp,
                "new_holm": new_hp,
                "old_state": old_st,
                "new_state": new_st,
            }
            audit_rows.append(rec)
            if old_st != new_st:
                shift_rows.append(rec)

    audit_rows.sort(key=lambda r: (r["sample"], r["problem"], r["budget"], r["vs_method"]))
    shift_rows.sort(key=lambda r: (r["sample"], r["problem"], r["budget"], r["vs_method"]))

    cols = list(audit_rows[0].keys())
    with (out_dir / "HOLM_RETAINED_COMPARISONS.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(audit_rows)
    with (out_dir / "HOLM_FAMILY_SHIFTS.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(shift_rows)

    summary = {
        "input_comparisons": len(all_rows),
        "retained_comparisons": len(retained),
        "n_groups": len(new_groups),
        "max_old_family_discrepancy": max_orig_err,
        "n_state_shifts": len(shift_rows),
        "shifts_by_cohort": {
            "original20": {
                "total": sum(1 for r in shift_rows if r["sample"] == "original20"),
                "wins": sum(1 for r in shift_rows if r["sample"] == "original20" and r["new_state"] == "Win"),
                "losses": sum(1 for r in shift_rows if r["sample"] == "original20" and r["new_state"] == "Loss"),
            },
            "exclude_pilot5": {
                "total": sum(1 for r in shift_rows if r["sample"] == "exclude_pilot5"),
                "wins": sum(1 for r in shift_rows if r["sample"] == "exclude_pilot5" and r["new_state"] == "Win"),
                "losses": sum(1 for r in shift_rows if r["sample"] == "exclude_pilot5" and r["new_state"] == "Loss"),
            },
        },
        "shifts": shift_rows,
    }
    (out_dir / "HOLM_FAMILY_AUDIT.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    lut = {(r["sample"], r["problem"], str(r["budget"]), r["vs_method"]): r for r in retained}
    return lut, summary


def holm_marker(row) -> str:
    if not row:
        return ""
    if float(row["holm_p"]) < 0.05:
        return r"$^\star$" if float(row["hv_diff_mean"]) > 0 else r"$^\dagger$"
    return ""


def make_table(caption, label, cols, headers, rows, *, long=False, note="", font=r"\scriptsize", tabcolsep="2.5pt", fit_width=False):
    body = [r"\midrule" if r == "__MIDRULE__" else (" & ".join(map(str, r)) + r" \\") for r in rows]
    if long:
        lines = [
            rf"\begingroup{font}\singlespacing\renewcommand{{\arraystretch}}{{0.92}}",
            rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
            rf"\begin{{longtable}}{{{cols}}}",
            rf"\caption{{{caption}}}\label{{{label}}}\\",
            r"\toprule", *headers, r"\midrule\endfirsthead",
            r"\toprule", *headers, r"\midrule\endhead",
            r"\bottomrule\endfoot", *body,
            r"\end{longtable}",
        ]
        if note:
            lines.append(r"\noindent " + note + r"\par\medskip")
        return "\n".join([*lines, r"\endgroup", ""])
    topen = [r"\resizebox{\textwidth}{!}{%", rf"\begin{{tabular}}{{{cols}}}"] if fit_width else [rf"\begin{{tabular}}{{{cols}}}"]
    tclose = [r"\end{tabular}}"] if fit_width else [r"\end{tabular}"]
    lines = [
        rf"\begin{{table}}[tbp]\centering{font}\singlespacing",
        rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
        rf"\caption{{{caption}}}\label{{{label}}}",
        *topen, r"\toprule", *headers, r"\midrule", *body, r"\bottomrule", *tclose,
    ]
    if note:
        lines.append(r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize " + note + r"\end{minipage}")
    return "\n".join([*lines, r"\end{table}", ""])


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

def build_main_synthetic(summary, holm_lut) -> str:
    cols = SYNTHETIC_METHODS
    rows = []
    for p in PROBLEMS:
        best_hv = max(float(summary[(p, "800", m)]["hv_ratio_mean"]) for m in cols)
        cells = [rf"{prob_id(p)}: \texttt{{{SHORT_PROB_NAMES[p]}}}"]
        for m in cols:
            r = summary[(p, "800", m)]
            hv_val = float(r["hv_ratio_mean"])
            hv_s = fmt_hu(hv_val, 1, 100.0)
            cvr_s = fmt_hu(r["cvr_mean"], 1, 100.0)
            mark = "" if m == "S-HetMOO" else holm_marker(holm_lut.get(("original20", p, "800", m)))
            cells.append((rf"\textbf{{{hv_s}}}{mark} ({cvr_s})") if hv_val >= best_hv - 1e-4 else rf"{hv_s}{mark} ({cvr_s})")
        rows.append(cells)

    rows.append("__MIDRULE__")
    mean_hvs = {m: sum(float(summary[(p, "800", m)]["hv_ratio_mean"]) for p in PROBLEMS) / len(PROBLEMS) for m in cols}
    mean_cvrs = {m: sum(float(summary[(p, "800", m)]["cvr_mean"]) for p in PROBLEMS) / len(PROBLEMS) for m in cols}
    best_mhv, best_mcvr = max(mean_hvs.values()), min(mean_cvrs.values())
    mcells = [r"\textbf{10-Prob.\ Mean}"]
    for m in cols:
        hs, cs = fmt_hu(mean_hvs[m], 2, 100.0), fmt_hu(mean_cvrs[m], 2, 100.0)
        hp = rf"\textbf{{{hs}}}" if mean_hvs[m] >= best_mhv - 1e-5 else hs
        cp = rf"\textbf{{{cs}}}" if mean_cvrs[m] <= best_mcvr + 1e-5 else cs
        mcells.append(rf"{hp} ({cp})")
    rows.append(mcells)

    return make_table(
        r"Mean feasible hypervolume ratio (\%) and infeasible recommendation rate CVR (\%, in parentheses) across all ten synthetic benchmarks and all eight policies at $N=800$ (20 paired macroreplications).",
        "tab:main_synthetic",
        "@{}l" + "r" * len(cols) + "@{}",
        ["Benchmark & " + " & ".join(SHORT_COL_HDR[m] for m in cols) + r" \\"],
        rows,
        font=r"\scriptsize",
        tabcolsep="2.4pt",
        fit_width=True,
        note=(
            r"\textbf{Bold} indicates the highest feasible HV in each row (and lowest mean CVR in the summary row). "
            r"Superscript $^\star$ ($^\dagger$) denotes a statistically significant feasible-HV advantage for \texttt{S-HetMOO} (for the comparator) under two-sided paired Wilcoxon tests with Holm adjustment over the seven comparators at level $0.05$. "
            r"Complete $N\in\{300,500,800\}$ means $\pm$ SD, GD, IGD, $\log\sigma_3^2$ RMSE, and adjusted $p$-values appear in EC Appendix~C."
        ),
    )


def build_main_ablation(abl_rows) -> str:
    sel = sorted(
        (r for r in abl_rows if r["suite"] == "ablation"),
        key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])),
    )
    best_p = {}
    for r in sel:
        best_p[r["problem"]] = max(best_p.get(r["problem"], -1e9), float(r["hv_pct_mean"]))
    cells, prev = [], None
    for r in sel:
        p = r["problem"]
        if prev is not None and p != prev:
            cells.append("__MIDRULE__")
        prev = p
        cells.append([
            rf"{prob_id(p)}: \texttt{{{SHORT_PROB_NAMES[p]}}}",
            VARIANTS[r["variant"]],
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2, bold=(float(r["hv_pct_mean"]) >= best_p[p] - 1e-4)),
            fmt_hu(r["cvr_pct_mean"], 2),
            fmt_hu(r["logvar3_rmse_mean"], 3),
            fmt_hu(r["cal_q_mean"], 3),
        ])
    return make_table(
        "Component ablation study at $N=500$ across nonlinear, right-skewed, and ordered spectral benchmarks (20 paired macroreplications).",
        "tab:main_ablation",
        "llrrrr",
        [r"Benchmark & Variant & Feasible HV (\%) & CVR (\%) & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        cells,
        font=r"\footnotesize",
        tabcolsep="3.0pt",
        note=r"\textbf{Bold} indicates the highest feasible HV within each benchmark. Full hyperparameter sensitivity ($r_0\in\{2,3,4\}$, stage splits, $\gamma_{\mathrm{term}}$) appears in EC Appendix~C.",
    )


def build_main_engineering(eng, holm_lut) -> str:
    present = ENGINEERING_METHODS
    best_hv, best_cvr = {}, {}
    for task, cname in (("ed24", "ED-Staff-24"), ("microgrid24", "Microgrid-BESS-24")):
        for b in ("500", "800"):
            best_hv[(task, b)] = max(float(eng[task][(b, m)]["oos_hv_strict_mean"]) for m in present)
            best_cvr[(task, b)] = min(float(eng[task][(b, m)]["oos_cvr_strict_mean"]) for m in present)
    rows = []
    for m in present:
        row = [TEX_LABELS[m]]
        for task, cname in (("ed24", "ED-Staff-24"), ("microgrid24", "Microgrid-BESS-24")):
            for b in ("500", "800"):
                r = eng[task][(b, m)]
                hv_v, cvr_v = float(r["oos_hv_strict_mean"]), float(r["oos_cvr_strict_mean"])
                mark = "" if m == "S-HetMOO" else holm_marker(holm_lut.get(("original20", cname, b, m)))
                hv_cell = mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4, bold=(hv_v >= best_hv[(task, b)] - 1e-6)) + mark
                cvr_s = fmt_hu(cvr_v, 1, 100.0)
                cvr_cell = rf"\textbf{{{cvr_s}}}" if cvr_v <= best_cvr[(task, b)] + 1e-5 else cvr_s
                row.extend([hv_cell, cvr_cell])
        rows.append(row)
    return make_table(
        r"Out-of-sample operational performance under the strict $5\%$ physical violation criterion ($1{,}000$ independent scenarios per recommended plan, 20 paired macroreplications).",
        "tab:operational_quality",
        "@{}lrrrrrrrr@{}",
        [
            r"& \multicolumn{4}{c}{\texttt{ED-Staff-24} ($M_t/G/s_t$ DES)} & \multicolumn{4}{c}{\texttt{Microgrid-BESS-24} (CAISO-Driven)} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            r"Method & HV ($N=500$) & CVR & HV ($N=800$) & CVR & HV ($N=500$) & CVR & HV ($N=800$) & CVR \\",
        ],
        rows,
        font=r"\scriptsize",
        tabcolsep="1.8pt",
        note=(
            r"\textbf{Bold} indicates highest strict feasible HV (mean $\pm$ SD across 20 macroreplications, each using plans with $\hat{p}_{\mathrm{OOS}}(x)\le 0.05$) and lowest CVR (\%) per budget. "
            r"Superscript $^\star$ ($^\dagger$) marks two-sided paired Wilcoxon--Holm significance ($p<0.05$, eight comparators) in favor of \texttt{S-HetMOO} (the comparator). "
            r"Complete $N=300$, $6.5\%$ tolerance sensitivity, and $1{,}000|\widehat{\mathcal{P}}|$ validation cost tables appear in EC Appendix~C."
        ),
    )


def build_ec_synthetic(summary, details) -> str:
    legend = "; ".join(f"P{i+1}: {DISPLAY_PROB[p]}" for i, p in enumerate(PROBLEMS)) + "."
    blocks = [r"\noindent " + legend + "\n"]
    for b in (300, 500, 800):
        rows = []
        for p in PROBLEMS:
            for m in SYNTHETIC_METHODS:
                r, d = summary[(p, str(b), m)], details[(p, str(b), m)]
                gd_str = fmt_hu(r.get("gd_mean"), 4) if r.get("gd_mean") not in (None, "") else "--"
                rows.append([
                    prob_id(p), TEX_LABELS[m],
                    mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0),
                    gd_str,
                    with_denom(fmt_hu(r["igd_mean"], 4), d["igd_n_recorded"], d["n_runs"]),
                    fmt_hu(r["cvr_mean"], 1, 100.0),
                    rec_stat(d, "max_viol", digits=4),
                    rec_stat(d, "n_rec", sd=True),
                    fmt_hu(r["logvar3_rmse_mean"], 3),
                    fmt_hu(r["wall_sec"], 1),
                ])
        blocks.append(make_table(
            f"Complete synthetic comparison at $N={b}$ (20 paired macroreplications per cell).",
            f"ec:tab:synthetic{b}",
            "llrrrrrrrr",
            [r"Prob. & Method & HV (\%) & GD & IGD & CVR (\%) & Margin & $|\widehat{\mathcal{P}}|$ & RMSE & Time (s) \\"],
            rows, long=True, font=r"\scriptsize", tabcolsep="2.0pt",
            note=r"HV and set size $|\widehat{\mathcal{P}}|$ are mean $\pm$ SD; GD and IGD are conditional on nonempty feasible return sets (denominator shown when $<20$; GD is logged for \texttt{S-HetMOO} and internal variants).",
        ))
    return "\n".join(blocks)


def pair_cell(row, scale=1.0, digits=4) -> str:
    val = scale * float(row["hv_diff_mean"])
    sign = "+" if val >= 0 else "-"
    delta = sign + fmt_hu(abs(val), digits, 1.0)
    p = float(row["holm_p"])
    ptext = r"<10^{-5}" if p < 1e-5 else f"{p:.4f}"
    if ptext == "0.0000":
        ptext = r"<10^{-4}"
    return rf"\shortstack{{${delta}$\\${ptext}$}}"


def build_ec_pairwise(holm_lut) -> str:
    blocks = []
    for b in (300, 500, 800):
        others = SYNTHETIC_METHODS[1:]
        rows = [[prob_id(p)] + [pair_cell(holm_lut[("original20", p, str(b), m)], 100.0, 2) for m in others] for p in PROBLEMS]
        blocks.append(make_table(
            f"Paired feasible-HV differences (\\texttt{{S-HetMOO}} minus comparator, percentage points) and Holm-adjusted Wilcoxon $p$-values across the seven comparators at $N={b}$.",
            f"ec:tab:paired{b}",
            "l" + "r" * len(others),
            ["Prob. & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows, long=True, font=r"\scriptsize", tabcolsep="2.5pt",
        ))
    for task, cname, _, _, digits in CASES:
        others = ENGINEERING_METHODS[1:]
        rows = [[b] + [pair_cell(holm_lut[("original20", cname, str(b), m)], 1.0, digits) for m in others] for b in (300, 500, 800)]
        blocks.append(make_table(
            f"Paired strict-criterion feasible-HV differences and Holm-adjusted Wilcoxon $p$-values across the eight comparators on \\texttt{{{cname}}}.",
            f"ec:tab:paired_{task}",
            "l" + "r" * len(others),
            ["$N$ & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows, long=True, font=r"\scriptsize", tabcolsep="2.5pt",
        ))
    return "\n".join(blocks)


def build_ec_engineering(eng) -> str:
    blocks = []
    for task, cname, _, _, digits in CASES:
        rows = []
        for b in (300, 500, 800):
            for m in ENGINEERING_METHODS:
                r = eng[task][(str(b), m)]
                rows.append([
                    b, TEX_LABELS[m],
                    mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", digits),
                    fmt_hu(r["oos_cvr_strict_mean"], 1, 100.0),
                    fmt_hu(r["all_rec_feasible_strict_rate"], 1, 100.0),
                    mean_sd(r, "oos_hv_tol_mean", "oos_hv_tol_std", digits),
                    fmt_hu(r["oos_cvr_tol_mean"], 1, 100.0),
                    fmt_hu(r["mean_run_max_viol_prob"], 2, 100.0),
                    fmt_hu(r["worst_run_max_viol_prob"], 2, 100.0),
                ])
        blocks.append(make_table(
            f"Complete \\texttt{{{cname}}} out-of-sample evaluation across $N\\in\\{{300,500,800\\}}$.",
            f"ec:tab:{task}",
            "llrrrrrrr",
            [r"$N$ & Method & HV$_{5\%}$ & CVR$_{5\%}$ & All Feas. & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & Mean $p_{\max}^{(s)}$ & Worst $p_{\max}^{(s)}$ \\"],
            rows, long=True, font=r"\scriptsize", tabcolsep="1.9pt",
        ))
    return "\n".join(blocks)


def build_ec_costs(cost_rows) -> str:
    filtered = [r for r in cost_rows if r["method"] != EXCLUDED_METHOD]
    filtered.sort(key=lambda r: (
        r["task_type"], int(r["budget"]),
        ENGINEERING_METHODS.index(r["method"]) if r["method"] in ENGINEERING_METHODS else 99,
        r["gamma_term"],
    ))
    cells = []
    for r in filtered:
        method = TEX_LABELS.get(r["method"], r["method"]) + (rf" ($\gamma={r['gamma_term']}$)" if r["gamma_term"] else "")
        cells.append([
            r"\texttt{Microgrid-BESS-24}" if r["task_type"] == "microgrid24" else r"\texttt{ED-Staff-24}",
            r["budget"], method,
            rec_stat(r, "n_rec", sd=True),
            rec_stat(r, "optimization_evals", digits=0),
            rec_stat(r, "oos_evals", digits=0),
            rec_stat(r, "total_physical_evals", digits=0),
            rec_stat(r, "optimization_wall_sec", digits=1),
            rec_stat(r, "oos_wall_sec", digits=1),
        ])
    return make_table(
        r"Optimization budget $N$ and final-set independent out-of-sample evaluation cost $1{,}000|\widehat{\mathcal{P}}|$ across operational experiments.",
        "ec:tab:cost",
        "llp{2.9cm}rrrrrr",
        [r"Case & $N$ & Method & $|\widehat{\mathcal{P}}|$ & Opt.\ $N$ & OOS $10^3|\widehat{\mathcal{P}}|$ & Opt.+Final & Opt.\ (s) & Final OOS (s) \\"],
        cells, long=True, font=r"\scriptsize", tabcolsep="1.8pt",
    )


def build_ec_trace(results_root: Path, audit: dict) -> str:
    cov = {(r["problem"], r["budget"], r["evals"], r["stage"]): r for r in audit["trace_coverage"]}
    p4_t = [r for r in read_csv(results_root / "results_phase4_20seeds/phase4_trace_summary.csv") if r["method"] == "S-HetMOO" and int(r["budget"]) == 800]
    p4_t.sort(key=lambda r: (PROBLEMS.index(r["problem"]), int(r["evals"])))
    s_cells = []
    for r in p4_t:
        ev = cov[(r["problem"], 800, int(r["evals"]), r["stage"])]
        gd_s = fmt_hu(r.get("gd_mean"), 4)
        igd_s = fmt_hu(r.get("igd_mean"), 4)
        if ev["gd_valid"] < ev["n_seeds"]:
            gd_s += rf"$^{{[{ev['gd_valid']}]}}$"
        if ev["igd_valid"] < ev["n_seeds"]:
            igd_s += rf"$^{{[{ev['igd_valid']}]}}$"
        s_cells.append([
            prob_id(r["problem"]), r["evals"], r["stage"], str(ev["n_seeds"]),
            mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0),
            gd_s, igd_s,
            fmt_hu(r["cvr_mean"], 2, 100.0),
            fmt_hu(r.get("rho3_mean"), 3),
        ])
    block_syn = make_table(
        r"Iterative convergence trajectory of \texttt{S-HetMOO} at $N=800$ across all ten synthetic benchmarks (sample count $n$ shown at each checkpoint).",
        "ec:tab:trace_synth",
        "lrlrrrrrr",
        [r"Prob. & Evals & Stage & $n$ & HV (\%) & GD & IGD & CVR (\%) & $\hat{\rho}_3$ \\"],
        s_cells, long=True, font=r"\scriptsize", tabcolsep="2.5pt",
    )
    block_syn += (
        r"\begingroup\noindent\scriptsize Note: GD and IGD condition on a nonempty feasible return set; "
        r"the superscript $[19]$ indicates 19 valid observations among 20 macroreplications. "
        r"Sample counts $n<20$ at the Stage-3 midpoint ($t=760$) arise when some runs have returned to exploration."
        "\n" + r"\par\endgroup" + "\n\\medskip\n\n"
    )
    e_cells = []
    for cname, key_name, path in (
        (r"\texttt{ED-Staff-24}", "ED-Staff-24", results_root / "results_ed24_v23_20seeds/ed24_trace_summary.csv"),
        (r"\texttt{Microgrid-BESS-24}", "Microgrid-BESS-24", results_root / "results_microgrid24_caiso2024_20seeds/microgrid24_trace_summary.csv"),
    ):
        erows = sorted(
            (r for r in read_csv(path) if r["method"] == "S-HetMOO" and int(r["budget"]) == 800),
            key=lambda r: int(r["evals"]),
        )
        for r in erows:
            ev = cov[(key_name, 800, int(r["evals"]), r["stage"])]
            e_cells.append([
                cname, r["evals"], r["stage"], str(ev["n_seeds"]),
                mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
                fmt_hu(r["oos_cvr_strict_mean"], 2, 100.0),
                fmt_hu(r["oos_mean_viol"], 4),
            ])
    block_eng = make_table(
        r"Iterative out-of-sample convergence trajectory of \texttt{S-HetMOO} at $N=800$ on both 24-dimensional operational simulators (sample count $n$ shown; $1{,}000$ OOS scenarios per recommended plan, independent of search).",
        "ec:tab:trace_eng",
        "lrlrrrr",
        [r"Case & Evals & Stage & $n$ & Strict OOS HV & OOS CVR (\%) & Mean Viol.\ Prob. \\"],
        e_cells, long=True, font=r"\scriptsize", tabcolsep="3.2pt",
    )
    block_eng += (
        r"\begingroup\noindent\scriptsize Note: Sample counts $n<20$ at the Stage-3 midpoint ($t=760$) arise when some runs have returned to exploration. "
        r"Out-of-sample (OOS) scenarios use common random numbers across checkpoints within each run and are independent of the optimization stream."
        "\n" + r"\par\endgroup" + "\n"
    )
    return block_syn + block_eng


def build_ec_sensitivity_pilot_exclusion(sens_summary_path: Path, holm_lut: dict) -> tuple[str, list[dict]]:
    srows = read_csv(sens_summary_path)
    lut = {(r["sample"], r["problem"], str(r["budget"]), r["method"]): r for r in srows}
    all_probs = sorted({r["problem"] for r in srows}, key=lambda p: DISPLAY_PROB[p])
    compact = []
    tex_rows = []
    for prob in all_probs:
        eng = prob in {"ED-Staff-24", "Microgrid-BESS-24"}
        scale = 1.0 if eng else 100.0
        b20 = lut[("original20", prob, "800", "S-HetMOO")]
        b15 = lut[("exclude_pilot5", prob, "800", "S-HetMOO")]
        hom = holm_lut[("exclude_pilot5", prob, "800", "Pooled-S-MOO")]
        exts = [holm_lut[("exclude_pilot5", prob, "800", m)] for m in EXT5]
        ew = sum(float(r["holm_p"]) < 0.05 and float(r["hv_diff_mean"]) > 0 for r in exts)
        el = sum(float(r["holm_p"]) < 0.05 and float(r["hv_diff_mean"]) < 0 for r in exts)
        rec = {
            "problem": DISPLAY_PROB[prob],
            "csv_problem": prob,
            "endpoint": "strict OOS HV" if eng else "feasible HV (%)",
            "hv20": scale * float(b20["hv_mean"]),
            "hv15": scale * float(b15["hv_mean"]),
            "cvr15_pct": 100.0 * float(b15["cvr_mean"]),
            "hom_diff15": scale * float(hom["hv_diff_mean"]),
            "hom_holm15": float(hom["holm_p"]),
            "ext5_w_l_ns15": f"{ew}/{el}/{len(EXT5)-ew-el}",
            "no_feasible_return15": int(b15["no_feasible_return_n"]),
        }
        compact.append(rec)
        tex_rows.append(
            f"{rec['problem']} & {rec['hv20']:.4f} & {rec['hv15']:.4f} & {rec['cvr15_pct']:.2f} & "
            f"{rec['hom_diff15']:+.4f} & {rec['hom_holm15']:.4f} & {rec['ext5_w_l_ns15']} & {rec['no_feasible_return15']}/15 " + r"\\"
        )
    tex = "\n".join([
        r"\begin{table}[htbp]",
        r"\centering\scriptsize",
        r"\caption{Sensitivity to excluding the five pilot seeds at $N=800$.}",
        r"\label{ec:tab:pilot_sensitivity}",
        r"\resizebox{\textwidth}{!}{%",
        r"\begin{tabular}{lrrrrrrr}",
        r"\toprule",
        r"Problem & HV (20) & HV (15) & CVR (15,\%) & $\Delta_{\mathrm{Hom}}$ & $p_{\mathrm{Holm}}$ & Ext. W/L/NS & No feas. \\",
        r"\midrule",
        *tex_rows,
        r"\bottomrule",
        r"\end{tabular}",
        r"}",
        r"\par\smallskip",
        r"\begin{minipage}{\textwidth}\scriptsize",
        r"HV (20) uses the original 20 macroreplications; HV (15) excludes the five seeds used in the present pilot. Synthetic HV is expressed as a percentage and its differences in percentage points; operational HV and its differences retain their original scale. CVR is the percentage of returned designs failing the specified feasibility rule. $\Delta_{\mathrm{Hom}}$ is the 15-seed mean HV difference from \texttt{Hom-S-MOO}; its paired Wilcoxon $p$-value is Holm-adjusted over the retained comparator family (seven synthetic comparators; eight operational comparators). W/L/NS counts significant wins, losses, and non-significant comparisons against the five published external implementations. No feas. counts runs returning no feasible design. This sensitivity analysis retains the original 20-seed results and uses existing evaluations only.",
        r"\end{minipage}",
        r"\end{table}",
    ]) + "\n"
    return tex, compact


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

def _save_fig(fig, out_dir: Path, stem: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"{stem}.{ext}")
    plt.close(fig)


def make_fig1(lut, out_dir: Path):
    probs = ["Het-RZDT1", "Het-RZDT2", "HD-Sparse-50", "HD-Nonlin-20", "HD-Spectral-30", "Homo-Null-20"]
    budgets = [300, 500, 800]
    fig, axes = plt.subplots(2, 3, figsize=(9.6, 5.75), sharex=True)
    for ax, prob in zip(axes.flat, probs):
        for m in SYNTHETIC_METHODS:
            rows = [lut[(prob, b, m)] for b in budgets]
            means = [100.0 * float(r["hv_ratio_mean"]) for r in rows]
            se = [100.0 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows]
            ax.errorbar(
                budgets, means, yerr=se, label=FIG_LABELS[m], color=PALETTE[m], marker=MARKERS[m],
                linestyle=LINESTYLES[m], markersize=4.7, capsize=2.0,
                linewidth=2.2 if m == "S-HetMOO" else 1.15, zorder=6 if m == "S-HetMOO" else 3,
            )
        ax.set_title(DISPLAY_PROB[prob], fontweight="bold")
        ax.set_xticks(budgets)
        ax.margins(y=0.11)
    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[1, 0].set_ylabel("Feasible HV Ratio (%)")
    for ax in axes[1]:
        ax.set_xlabel("Simulation Budget $N$")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=8.2, columnspacing=1.5, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    _save_fig(fig, out_dir, "fig1_scaling_synthetic")


def make_fig2(lut, out_dir: Path):
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.0))
    for m in SYNTHETIC_METHODS:
        rows = [lut[(p, 800, m)] for p in PROBLEMS]
        hv = 100.0 * float(np.mean([float(r["hv_ratio_mean"]) for r in rows]))
        cvr = 100.0 * float(np.mean([float(r["cvr_mean"]) for r in rows]))
        rmse = float(np.mean([float(r["logvar3_rmse_mean"]) for r in rows]))
        wall = float(np.mean([float(r["wall_sec"]) for r in rows]))
        sz = 128 if m == "S-HetMOO" else 74
        for ax, xv, yv in ((axes[0], cvr, hv), (axes[1], wall, rmse)):
            ax.scatter(xv, yv, color=PALETTE[m], marker=MARKERS[m], s=sz, label=FIG_LABELS[m],
                       edgecolors="black", linewidths=0.6, zorder=6 if m == "S-HetMOO" else 3)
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
    _save_fig(fig, out_dir, "fig2_mechanism_diagnostics")


def make_fig_operational(records, xlabel_f1, ylabel_f2, out_dir: Path, stem: str, rel_xlim, frontier_xlim=None, hv_ref_x=None, show_inset=False):
    sub = [r for r in records if int(r["budget"]) == 800 and r["method"] != EXCLUDED_METHOD]
    fig, axes = plt.subplots(1, 2, figsize=(9.8, 4.25))
    inset = axes[1].inset_axes([0.12, 0.44, 0.49, 0.49]) if show_inset else None
    method_summary = {}
    legend_handles = []
    for m in PLOT_ENG_METHODS:
        m_runs = [r for r in sub if r["method"] == m]
        assert len(m_runs) == 20, f"Expected 20 runs for {m}"
        feas_pts, all_viols = [], []
        for r in m_runs:
            f12 = np.asarray(r["oos_f12"], dtype=float)
            vp = np.asarray(r["oos_viol_probs"], dtype=float)
            if len(vp) > 0:
                all_viols.extend(vp.tolist())
                mask_s = vp <= 0.05 + 1e-9
                if np.any(mask_s):
                    feas_pts.append(f12[mask_s])
        lw = 2.2 if m == "S-HetMOO" else 1.15
        n_nd = 0
        if feas_pts:
            F_all = np.vstack(feas_pts)
            F_nd = F_all[pareto_nondominated_mask(F_all)]
            n_nd = len(F_nd)
            F_nd = F_nd[np.argsort(F_nd[:, 0])]
            axes[0].plot(F_nd[:, 0], F_nd[:, 1], color=PALETTE[m], marker=MARKERS[m], linestyle=LINESTYLES[m],
                         markersize=4.5, linewidth=lw, alpha=0.96 if m == "S-HetMOO" else 0.80, zorder=6 if m == "S-HetMOO" else 3)
        rel = np.sort(100.0 * (1.0 - np.asarray(all_viols)))
        ecdf = np.arange(1, len(rel) + 1) / float(len(rel))
        axes[1].step(rel, ecdf, where="post", color=PALETTE[m], linestyle=LINESTYLES[m], linewidth=lw, zorder=6 if m == "S-HetMOO" else 3)
        if inset is not None:
            inset.step(rel, ecdf, where="post", color=PALETTE[m], linestyle=LINESTYLES[m], linewidth=1.5 if m == "S-HetMOO" else 0.9)
        outside = int(np.sum((rel < rel_xlim[0]) | (rel > rel_xlim[1])))
        if outside:
            raise ValueError(f"Main CDF axis excludes {outside} observations for {m} (min={rel[0]:.2f})")
        method_summary[m] = {
            "n_runs": len(m_runs), "n_distinct_seeds": len({r["seed"] for r in m_runs}),
            "n_plans": len(rel), "n_strictly_feasible_plans": sum(v <= 0.05 + 1e-9 for v in all_viols),
            "n_pooled_nondominated_plans": n_nd, "min_reliability_pct": float(rel[0]),
            "max_reliability_pct": float(rel[-1]), "n_outside_main_axis": outside,
        }
        legend_handles.append(Line2D([0], [0], color=PALETTE[m], marker=MARKERS[m], linestyle=LINESTYLES[m], markersize=4.6, linewidth=lw, label=FIG_LABELS[m]))
    if hv_ref_x is not None:
        axes[0].axvline(hv_ref_x, color="#888888", linestyle=":", linewidth=1.0)
    if frontier_xlim is not None:
        axes[0].set_xlim(*frontier_xlim)
    axes[0].set_xlabel(xlabel_f1)
    axes[0].set_ylabel(ylabel_f2)
    axes[0].set_title("(a) Pooled Strictly Feasible OOS Plans ($N=800$)", fontweight="bold")
    axes[1].axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.3)
    legend_handles.append(Line2D([0], [0], color="#BB0000", linestyle="--", linewidth=1.3, label=r"95% Target ($1-\alpha$)"))
    axes[1].set_xlim(*rel_xlim)
    axes[1].set_xlabel(r"Out-of-Sample Plan Reliability $100(1 - \hat{p}_{\mathrm{OOS}}(x))$ (%)")
    axes[1].set_ylabel("Empirical CDF Across Recommended Plans")
    axes[1].set_title("(b) Plan-Level OOS Reliability CDF ($N=800$)", fontweight="bold")
    if inset is not None:
        inset.axvline(95.0, color="#BB0000", linestyle="--", linewidth=1.0)
        inset.set_xlim(90.0, 100.3)
        inset.set_ylim(0.0, 1.02)
        inset.set_xticks([90, 95, 100])
        inset.tick_params(labelsize=6.8)
        inset.set_title("90\u2013100% detail", fontsize=7.2)
        inset.patch.set_alpha(0.97)
    fig.legend(handles=legend_handles, loc="upper center", ncol=5, frameon=False, fontsize=7.6, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=[0, 0, 1, 0.85])
    _save_fig(fig, out_dir, stem)
    return {
        "n_input_records": len(sub), "budget": 800, "n_plotted_records": len(sub),
        "main_reliability_xlim_pct": list(rel_xlim), "methods": method_summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-root", type=Path, default=Path(__file__).resolve().parents[1] / "results_or_v10_20261130" / "merged")
    parser.add_argument("--audit-dir", type=Path, default=Path(__file__).resolve().parents[1] / "cluster" / "or_v11_20261201")
    parser.add_argument("--paper-dir", type=Path, default=Path(__file__).resolve().parent / "or_v13_20261225")
    parser.add_argument("--cluster-out", type=Path, default=Path(__file__).resolve().parents[1] / "cluster" / "or_v13_20261225")
    args = parser.parse_args()

    res = args.results_root.resolve()
    pdir = args.paper_dir.resolve()
    tdir = pdir / "tables"
    fdir = pdir / "figures"
    args.cluster_out.mkdir(parents=True, exist_ok=True)

    audit = json.loads((args.audit_dir / "TRACE_COST_AUDIT.json").read_text(encoding="utf-8"))
    holm_lut, holm_audit = audit_holm_family_full(args.audit_dir / "sensitivity_wilcoxon_holm.csv", args.cluster_out)

    p4_rows = read_csv(res / "results_phase4_20seeds/phase4_summary.csv")
    p4_lut_str = index_rows(p4_rows, ("problem", "budget", "method"))
    p4_lut_int = {(r["problem"], int(r["budget"]), r["method"]): r for r in p4_rows}
    rec_lut = index_rows(read_csv(res / "publication_details/synthetic_recommendations.csv"), ("problem", "budget", "method"))
    abl_rows = read_csv(res / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
    eng = {
        task: index_rows(read_csv(res / d / f"{stem}_full_summary.csv"), ("budget", "method"))
        for task, _, d, stem, _ in CASES
    }
    cost_rows = read_csv(res / "publication_details/engineering_evaluation_costs.csv")

    sens_tex, sens_compact = build_ec_sensitivity_pilot_exclusion(args.audit_dir / "sensitivity_summary.csv", holm_lut)

    tables_out = {
        "main_synthetic.tex": build_main_synthetic(p4_lut_str, holm_lut),
        "main_ablation.tex": build_main_ablation(abl_rows),
        "main_engineering.tex": build_main_engineering(eng, holm_lut),
        "ec_synthetic.tex": build_ec_synthetic(p4_lut_str, rec_lut),
        "ec_pairwise.tex": build_ec_pairwise(holm_lut),
        "ec_engineering.tex": build_ec_engineering(eng),
        "ec_costs.tex": build_ec_costs(cost_rows),
        "ec_trace.tex": build_ec_trace(res, audit),
        "ec_sensitivity_pilot_exclusion.tex": sens_tex,
    }
    for fn, content in tables_out.items():
        (tdir / fn).write_text(content, encoding="utf-8")

    # Regenerate Figs 1, 2, 5, 6 (Figs 3 & 4 already free of excluded method & RZDT labels)
    make_fig1(p4_lut_int, fdir)
    make_fig2(p4_lut_int, fdir)

    plot_blob = json.loads((res / "publication_details/oos_plot_data_n800.json").read_text(encoding="utf-8"))
    ed_sum = make_fig_operational(
        plot_blob["ed24"],
        xlabel_f1=r"Normalized Daily Staffing Cost $\mu_1(x)$",
        ylabel_f2=r"OOS Mean Patient Waiting Time $\hat\mu_2^{\mathrm{OOS}}(x)$ (hr)",
        out_dir=fdir, stem="fig5_ed24_operational",
        rel_xlim=(70.0, 100.3), frontier_xlim=(1.04, 1.56), hv_ref_x=1.55, show_inset=True,
    )
    mg_sum = make_fig_operational(
        plot_blob["microgrid24"],
        xlabel_f1=r"Normalized OOS Mean Cost $\hat\mu_1^{\mathrm{OOS}}(x)$",
        ylabel_f2=r"Normalized OOS Mean Scope-2 Emissions $\hat\mu_2^{\mathrm{OOS}}(x)$",
        out_dir=fdir, stem="fig6_microgrid24_operational",
        rel_xlim=(75.0, 100.3),
    )

    cov_path = fdir / "FIGURE_INPUT_AND_COVERAGE.json"
    cov = json.loads(cov_path.read_text(encoding="utf-8"))
    if "fig3_iterative_trajectories" in cov:
        f3 = cov["fig3_iterative_trajectories"]
        if "partial_cohort_t760_n" in f3:
            f3["partial_cohort_t760_n"] = {
                DISPLAY_PROB.get(k, k): v for k, v in f3["partial_cohort_t760_n"].items()
            }
        if "nonempty_feasible_gd_igd_subset" in f3:
            f3["nonempty_feasible_gd_igd_subset"] = {
                k.replace("Het-RZDT", "Het-ZDT"): v
                for k, v in f3["nonempty_feasible_gd_igd_subset"].items()
            }
    cov["reported_distinct_source_runs"] = 6280
    cov.pop("excluded_unpublished_comparator_runs", None)
    cov["ed24"] = ed_sum
    cov["microgrid24"] = mg_sum
    cov_path.write_text(json.dumps(cov, indent=2) + "\n", encoding="utf-8")

    # Save compact 5-external sensitivity CSV & JSON metrics summary
    with (args.cluster_out / "sensitivity_n800_5ext_compact.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sens_compact[0].keys()))
        w.writeheader()
        w.writerows(sens_compact)

    # Exact call accounting excluding Tan-GPR-KG-Fixed
    tan_eng_calls = sum(
        int(r["total_physical_evals_total"])
        for r in cost_rows if r["method"] == EXCLUDED_METHOD
    )
    tan_syn_calls = 10 * (300 + 500 + 800) * 20
    dep_calls = 13120000 - (tan_eng_calls + tan_syn_calls)
    trace_calls = sum(g["additional_trace_oos_calls"] for g in audit["groups"])
    dup_calls = sum(g["duplicated_final_trace_oos_calls"] for g in audit["groups"])

    summary_blob = {
        "zero_new_simulations": True,
        "excluded_comparator": EXCLUDED_METHOD,
        "published_method_adaptations": EXT5,
        "distinct_reported_source_runs": 6280,
        "table_rows_including_shared_ablation_aliases": 6440,
        "deployment_calls_opt_plus_single_final_oos": dep_calls,
        "trace_diagnostic_oos_calls": trace_calls,
        "duplicate_final_snapshot_oos_calls": dup_calls,
        "total_calls_reported_runs_and_trace": dep_calls + trace_calls,
        "holm_family_audit_summary": {
            "input_comparisons": holm_audit["input_comparisons"],
            "retained_comparisons": holm_audit["retained_comparisons"],
            "max_old_family_discrepancy": holm_audit["max_old_family_discrepancy"],
            "n_state_shifts": holm_audit["n_state_shifts"],
            "shifts_by_cohort": holm_audit["shifts_by_cohort"],
        },
        "sensitivity_n800_5ext": sens_compact,
    }
    (args.cluster_out / "OR_V13_METRICS_SUMMARY.json").write_text(json.dumps(summary_blob, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "OK",
        "tables": sorted(tables_out),
        "dep_calls": dep_calls,
        "total_calls": dep_calls + trace_calls,
        "holm_shifts": holm_audit["n_state_shifts"],
        "max_old_family_discrepancy": holm_audit["max_old_family_discrepancy"],
    }, indent=2))


if __name__ == "__main__":
    main()
