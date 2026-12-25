"""Zero-simulation OR-v13 publication-grade figure, table, and Holm-family audit generator.

Reads frozen saved summaries & server audit JSONs only (`new_simulations = 0`):
  - Recomputes exact double-precision Holm-Bonferroni adjusted p-values for BOTH the
    original 588-comparison family (zero-discrepancy check) and the retained 516-comparison
    5-published-adaptation family across all 72 problem-budget-cohort blocks.
  - Writes machine-generated HOLM_RETAINED_COMPARISONS.csv, HOLM_FAMILY_SHIFTS.csv,
    HOLM_FAMILY_AUDIT.json, sensitivity_n800_5ext_compact.csv, and OR_V13_METRICS_SUMMARY.json.
  - Regenerates ALL 13 data-driven LaTeX tables in Operations Research booktabs style
    (upright body Roman font for all method and benchmark names, grouped spanning headers,
    proper two-row paired Wilcoxon tables, thousand-separating commas, human stage labels,
    continuation headers, and zero orphan splits).
  - Regenerates ALL 6 Operations Research vector figures (Figs. 1--6) + FIGURE_INPUT_AND_COVERAGE.json
    using STIX serif editorial typography, restrained color hierarchy distinguishing Proposed,
    Internal variants, and Published-method adaptations, direct non-overlapping annotations,
    and N=800 terminal reference benchmarks on trajectory plots.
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
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FixedFormatter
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

# Restrained Operations Research editorial color hierarchy
PALETTE = {
    "S-HetMOO": "#0B3C5D",              # Deep Oxford Navy (Hero)
    "Pooled-S-MOO": "#C48B28",          # Muted Warm Ochre (Internal pooled ablation)
    "R1-ZeroRep-S-HetMOO": "#6F8CA6",   # Soft Slate Steel (Internal unreplicated ceiling)
    "GaussPlugin-S-HetMOO": "#5B4B8A",  # Muted Indigo (Internal Gaussian ablation)
    "BoTorch-qLogNEHVI": "#C85A32",     # Burnt Terracotta
    "SAASBO-cMOO": "#8E3B63",           # Deep Mulberry
    "MORBO-c": "#B8789A",               # Dusty Rose
    "hetGP-cParEGO": "#1F8A70",         # Forest Teal
    "SK-MOO-MOCBA": "#7D8538",          # Olive Bronze
}
MARKERS = {
    "S-HetMOO": "o",
    "Pooled-S-MOO": "v",
    "R1-ZeroRep-S-HetMOO": "s",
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
    "R1-ZeroRep-S-HetMOO": (0, (3, 1.5, 1, 1.5)),
    "GaussPlugin-S-HetMOO": ":",
    "BoTorch-qLogNEHVI": "--",
    "SAASBO-cMOO": "-.",
    "MORBO-c": ":",
    "hetGP-cParEGO": "--",
    "SK-MOO-MOCBA": "-.",
}
HOLLOW_INTERNAL = {"R1-ZeroRep-S-HetMOO", "GaussPlugin-S-HetMOO"}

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
LEGEND_LABELS_GROUPED = {
    "S-HetMOO": "S-HetMOO (proposed)",
    "Pooled-S-MOO": "Hom-S-MOO (pooled)",
    "R1-ZeroRep-S-HetMOO": "Unrep-HetMOO (no rep.)",
    "GaussPlugin-S-HetMOO": "S-HetMOO (Gauss.)",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "SK-MOO-MOCBA": "SK-EHVI-Rep",
}
# Upright Roman body font for ALL method names in LaTeX tables
TEX_LABELS = {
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
STAGE_DISPLAY = {
    "stage1": "Stage 1",
    "stage2": "Stage 2",
    "stage3": "Stage 3",
    "final": "Final",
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
    "Full S-HetMOO (v2.3)": "Full S-HetMOO",
    "NoHet (Pooled-S-MOO)": "Hom-S-MOO (pooled variance)",
    "NoRep-NoOCBA": "No adaptive or Stage-3 replication",
    "NoTailCal (GaussPlugin)": r"Gaussian quantile ($z_{0.95}$)",
    "NoSpectralPrior (Box)": "Coordinate box basis only (no DCT)",
}

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["STIXGeneral", "Times New Roman", "DejaVu Serif"],
    "mathtext.fontset": "stix",
    "font.size": 9.3,
    "axes.titlesize": 9.8,
    "axes.labelsize": 9.2,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "legend.fontsize": 8.0,
    "axes.edgecolor": "#2A2A2A",
    "axes.linewidth": 0.75,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#D4D9E0",
    "grid.alpha": 0.65,
    "grid.linewidth": 0.55,
    "grid.linestyle": "--",
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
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


def fmt_hu(val, digits: int = 2, scale: float = 1.0, comma: bool = False) -> str:
    if val is None or val == "":
        return "--"
    d = Decimal(str(scale * float(val)))
    q = Decimal("1") if digits == 0 else Decimal("1." + "0" * digits)
    qval = d.quantize(q, rounding=ROUND_HALF_UP)
    if comma and digits == 0:
        return f"{int(qval):,}"
    if comma:
        return f"{qval:,.{digits}f}"
    return str(qval)


def mean_sd(row, mean_key, sd_key, digits=2, scale=1.0, bold=False) -> str:
    a = fmt_hu(row.get(mean_key), digits, scale)
    b = fmt_hu(row.get(sd_key), digits, scale)
    if a == "--" or b == "--":
        return "--"
    return rf"\textbf{{{a}}}$\,\pm\,${b}" if bold else rf"${a}\pm{b}$"


def with_denom(val, rec, tot) -> str:
    return val + (rf" ($n={rec}$)" if int(rec) != int(tot) else "")


def rec_stat(row, field, *, sd=False, digits=1, comma=False) -> str:
    v = mean_sd(row, field + "_mean", field + "_sd", digits) if sd else fmt_hu(row.get(field + "_mean"), digits, comma=comma)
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


def _render_rows(rows) -> list[str]:
    out = []
    for r in rows:
        if r == "__MIDRULE__":
            out.append(r"\midrule")
        elif isinstance(r, str) and r.startswith("__SPACE__:"):
            out.append(rf"\addlinespace[{r.split(':', 1)[1]}]")
        elif isinstance(r, str) and r.startswith("__RAW__:"):
            out.append(r.split(":", 1)[1])
        else:
            out.append(" & ".join(map(str, r)) + r" \\")
    return out


def make_or_table(
    caption: str,
    label: str,
    colspec: str,
    headers: list[str],
    rows: list,
    *,
    note: str = "",
    font: str = r"\scriptsize",
    stretch: float = 1.08,
    tabcolsep: str = "2.6pt",
    fullwidth: bool = True,
    placement: str = "htbp",
    fit_width: bool = False,
) -> str:
    body = _render_rows(rows)
    if fit_width:
        topen = [r"\resizebox{\textwidth}{!}{%", rf"\begin{{tabular}}{{{colspec}}}"]
        tclose = [r"\end{tabular}}"]
    elif fullwidth:
        topen = [rf"\begin{{tabular*}}{{\textwidth}}{{@{{\extracolsep{{\fill}}}}{colspec}@{{}}}}"]
        tclose = [r"\end{tabular*}"]
    else:
        topen = [rf"\begin{{tabular}}{{{colspec}}}"]
        tclose = [r"\end{tabular}"]

    lines = [
        rf"\begin{{table}}[{placement}]\centering{font}\singlespacing",
        rf"\renewcommand{{\arraystretch}}{{{stretch}}}",
        rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
        rf"\caption{{{caption}}}\label{{{label}}}",
        *topen,
        r"\toprule",
        *headers,
        r"\midrule",
        *body,
        r"\bottomrule",
        *tclose,
    ]
    if note:
        lines.append(r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize " + note + r"\end{minipage}")
    lines.append(r"\end{table}")
    lines.append("")
    return "\n".join(lines)


def make_or_longtable(
    caption: str,
    label: str,
    colspec: str,
    ncols: int,
    headers: list[str],
    rows: list,
    *,
    note: str = "",
    font: str = r"\scriptsize",
    stretch: float = 0.90,
    tabcolsep: str = "3.0pt",
    needspace: str = r"11\baselineskip",
) -> str:
    body = _render_rows(rows)
    lines = []
    if needspace:
        lines.append(rf"\Needspace{{{needspace}}}")
    lines.extend([
        rf"\begingroup{font}\singlespacing\renewcommand{{\arraystretch}}{{{stretch}}}",
        rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
        rf"\begin{{longtable}}{{@{{}}{colspec}@{{}}}}",
        rf"\caption{{{caption}}}\label{{{label}}}\\",
        r"\toprule",
        *headers,
        r"\midrule\endfirsthead",
        rf"\multicolumn{{{ncols}}}{{@{{}}l}}{{\footnotesize\textit{{Table~\thetable\ (Continued)}}}}\\[2pt]",
        r"\toprule",
        *headers,
        r"\midrule\endhead",
        rf"\midrule\multicolumn{{{ncols}}}{{@{{}}r@{{}}}}{{\scriptsize\textit{{Continued on next page}}}}\endfoot",
        r"\bottomrule\endlastfoot",
        *body,
        r"\end{longtable}",
    ])
    if note:
        lines.append(r"\vspace{-6pt}\noindent\begin{minipage}{\textwidth}\scriptsize " + note + r"\end{minipage}\par\smallskip")
    lines.extend([r"\endgroup", ""])
    return "\n".join(lines)


# =============================================================================
# MAIN MANUSCRIPT TABLES (Tables 2, 3, 4)
# =============================================================================

def build_main_synthetic(summary, holm_lut) -> str:
    cols = SYNTHETIC_METHODS
    rows = []
    for idx, p in enumerate(PROBLEMS):
        if idx in (3, 7):
            rows.append("__SPACE__:2.5pt")
        best_hv = max(float(summary[(p, "800", m)]["hv_ratio_mean"]) for m in cols)
        cells = [f"{prob_id(p)}: {SHORT_PROB_NAMES[p]}"]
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

    headers = [
        r"& \multicolumn{1}{c}{Proposed} & \multicolumn{2}{c}{Internal variants} & \multicolumn{5}{c}{Published-method adaptations} \\",
        r"\cmidrule(lr){2-2}\cmidrule(lr){3-4}\cmidrule(lr){5-9}",
        "Benchmark & " + " & ".join(SHORT_COL_HDR[m] for m in cols) + r" \\",
    ]
    return make_or_table(
        r"Mean feasible hypervolume ratio (\%) and infeasible recommendation rate CVR (\%, in parentheses) across all ten synthetic benchmarks and all eight policies at $N=800$ (20 paired macroreplications).",
        "tab:main_synthetic",
        "@{}l" + "r" * len(cols) + "@{}",
        headers,
        rows,
        font=r"\scriptsize",
        stretch=1.10,
        tabcolsep="2.3pt",
        fullwidth=False,
        fit_width=True,
        placement="tbp",
        note=(
            r"\textit{Notes.} \textbf{Bold} indicates the highest feasible HV in each row (and lowest mean CVR in the summary row). "
            r"Superscript $^\star$ ($^\dagger$) denotes a statistically significant feasible-HV advantage for S-HetMOO (for the comparator) under two-sided paired Wilcoxon tests with Holm adjustment over the seven comparators at level $0.05$. "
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
        is_first = (p != prev)
        if prev is not None and is_first:
            cells.append("__MIDRULE__")
        prev = p
        vlabel = VARIANTS[r["variant"]]
        if r["variant"] == "Full S-HetMOO (v2.3)":
            vlabel = r"\textbf{" + vlabel + "}"
        cells.append([
            f"{prob_id(p)}: {SHORT_PROB_NAMES[p]}" if is_first else "",
            vlabel,
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2, bold=(float(r["hv_pct_mean"]) >= best_p[p] - 1e-4)),
            fmt_hu(r["cvr_pct_mean"], 2),
            fmt_hu(r["logvar3_rmse_mean"], 3),
            fmt_hu(r["cal_q_mean"], 3),
        ])
    return make_or_table(
        "Component ablation study at $N=500$ across nonlinear, right-skewed, and ordered spectral benchmarks (20 paired macroreplications).",
        "tab:main_ablation",
        "llrrrr",
        [r"Benchmark & Configuration & Feasible HV (\%) & CVR (\%) & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        cells,
        font=r"\footnotesize",
        stretch=1.08,
        tabcolsep="3.0pt",
        fullwidth=True,
        placement="tbp",
        note=r"\textit{Notes.} \textbf{Bold} indicates the full S-HetMOO baseline configuration and the highest feasible HV within each benchmark. Complete hyperparameter sensitivity ($r_0\in\{2,3,4\}$, stage splits, $\gamma_{\mathrm{term}}$) appears in EC Appendix~C.",
    )


def build_main_engineering(eng, holm_lut) -> str:
    present = ENGINEERING_METHODS
    best_hv, best_cvr = {}, {}
    for task, cname in (("ed24", "ED-Staff-24"), ("microgrid24", "Microgrid-BESS-24")):
        for b in ("500", "800"):
            best_hv[(task, b)] = max(float(eng[task][(b, m)]["oos_hv_strict_mean"]) for m in present)
            best_cvr[(task, b)] = min(float(eng[task][(b, m)]["oos_cvr_strict_mean"]) for m in present)
    rows = []
    for idx, m in enumerate(present):
        if idx == 4:
            rows.append("__MIDRULE__")
        lbl = r"\textbf{S-HetMOO}" if m == "S-HetMOO" else TEX_LABELS[m]
        row = [lbl]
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
    return make_or_table(
        r"Out-of-sample operational performance under the strict $5\%$ physical violation criterion ($1{,}000$ independent scenarios per recommended plan, 20 paired macroreplications).",
        "tab:operational_quality",
        r"@{}lrrrr@{\hspace{10pt}}rrrr@{}",
        [
            r"& \multicolumn{4}{c}{ED-Staff-24 ($M_t/G/s_t$ DES)} & \multicolumn{4}{c}{Microgrid-BESS-24 (CAISO-Driven)} \\",
            r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
            r"Method & HV ($N=500$) & CVR (\%) & HV ($N=800$) & CVR (\%) & HV ($N=500$) & CVR (\%) & HV ($N=800$) & CVR (\%) \\",
        ],
        rows,
        font=r"\scriptsize",
        stretch=1.10,
        tabcolsep="2.8pt",
        fullwidth=False,
        fit_width=True,
        placement="tbp",
        note=(
            r"\textit{Notes.} Top block lists S-HetMOO and internal variants; bottom block lists the five published-method adaptations. "
            r"\textbf{Bold} indicates highest strict feasible HV (mean $\pm$ SD across 20 macroreplications, using plans with $\hat{p}_{\mathrm{OOS}}(x)\le 0.05$) and lowest CVR (\%) per budget. "
            r"Superscript $^\star$ ($^\dagger$) marks two-sided paired Wilcoxon--Holm significance ($p<0.05$, eight comparators) in favor of S-HetMOO (the comparator). "
            r"Complete $N=300$, $6.5\%$ tolerance sensitivity, and $1{,}000|\widehat{\mathcal{P}}|$ validation cost tables appear in EC Appendix~C."
        ),
    )


# =============================================================================
# ELECTRONIC COMPANION TABLES (Tables C.3 -- C.21)
# =============================================================================

def build_ec_synthetic(summary, details) -> str:
    legend = "; ".join(f"P{i+1}: {DISPLAY_PROB[p]}" for i, p in enumerate(PROBLEMS)) + "."
    blocks = [r"\noindent\textit{Benchmark key:} " + legend + "\n"]
    for b in (300, 500, 800):
        rows = []
        for pi, p in enumerate(PROBLEMS):
            if pi > 0:
                rows.append("__SPACE__:2.0pt")
            best_hv = max(float(summary[(p, str(b), m)]["hv_ratio_mean"]) for m in SYNTHETIC_METHODS)
            for mi, m in enumerate(SYNTHETIC_METHODS):
                r, d = summary[(p, str(b), m)], details[(p, str(b), m)]
                gd_str = fmt_hu(r.get("gd_mean"), 4) if r.get("gd_mean") not in (None, "") else "--"
                hv_v = float(r["hv_ratio_mean"])
                mlbl = r"\textbf{S-HetMOO}" if m == "S-HetMOO" else TEX_LABELS[m]
                rows.append([
                    prob_id(p) if mi == 0 else "",
                    mlbl,
                    mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0, bold=(hv_v >= best_hv - 1e-4)),
                    gd_str,
                    with_denom(fmt_hu(r["igd_mean"], 4), d["igd_n_recorded"], d["n_runs"]),
                    fmt_hu(r["cvr_mean"], 1, 100.0),
                    rec_stat(d, "max_viol", digits=4),
                    rec_stat(d, "n_rec", sd=True),
                    fmt_hu(r["logvar3_rmse_mean"], 3),
                    fmt_hu(r["wall_sec"], 1),
                ])
        blocks.append(make_or_longtable(
            f"Complete synthetic benchmark comparison at $N={b}$ (20 paired macroreplications per cell).",
            f"ec:tab:synthetic{b}",
            "llrrrrrrrr",
            10,
            [r"Prob. & Method & HV (\%) & GD & IGD & CVR (\%) & Margin & $|\widehat{\mathcal{P}}|$ & RMSE & Time (s) \\"],
            rows,
            font=r"\scriptsize",
            stretch=0.88,
            tabcolsep="3.1pt",
            needspace=r"10\baselineskip",
            note=(
                r"\textit{Notes.} HV and return-set size $|\widehat{\mathcal{P}}|$ are mean $\pm$ SD; \textbf{bold} HV marks the highest mean per benchmark. "
                r"GD and IGD condition on nonempty feasible return sets (valid count shown in parentheses when $<20$; GD is logged for S-HetMOO and internal variants)."
            ),
        ))
    return "\n".join(blocks)


def _fmt_pair_delta_p(row, scale=1.0, digits=2) -> tuple[str, str]:
    val = scale * float(row["hv_diff_mean"])
    sign = "+" if val >= 0 else "-"
    delta_raw = sign + fmt_hu(abs(val), digits, 1.0)
    p = float(row["holm_p"])
    sig = p < 0.05
    if p < 1e-4:
        ptext = r"$<10^{-4}$"
    else:
        ptext = f"{p:.4f}"
    dcell = rf"$\mathbf{{{delta_raw}}}$" if sig else rf"${delta_raw}$"
    pcell = rf"\scriptsize({ptext})"
    return dcell, pcell


def build_ec_pairwise(holm_lut) -> str:
    blocks = []
    for b in (300, 500, 800):
        others = SYNTHETIC_METHODS[1:]
        rows = []
        for pi, p in enumerate(PROBLEMS):
            if pi > 0:
                rows.append("__SPACE__:1.8pt")
            dcells, pcells = [], []
            for m in others:
                dc, pc = _fmt_pair_delta_p(holm_lut[("original20", p, str(b), m)], 100.0, 2)
                dcells.append(dc)
                pcells.append(pc)
            rows.append([rf"\multirow{{2}}{{*}}{{{prob_id(p)}}}", *dcells])
            rows.append(["", *pcells])
        headers = [
            r"& \multicolumn{2}{c}{Internal variants} & \multicolumn{5}{c}{Published-method adaptations} \\",
            r"\cmidrule(lr){2-3}\cmidrule(lr){4-8}",
            "Prob. & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\",
        ]
        blocks.append(make_or_table(
            f"Paired feasible-HV differences (S-HetMOO minus comparator, percentage points) and Holm-adjusted Wilcoxon $p$-values across the seven comparators at $N={b}$.",
            f"ec:tab:paired{b}",
            "l" + "r" * len(others),
            headers,
            rows,
            font=r"\scriptsize",
            stretch=0.86,
            tabcolsep="2.5pt",
            fullwidth=True,
            placement="htbp",
            note=(
                r"\textit{Notes.} For each benchmark, the upper row reports the 20-seed mean paired difference (percentage points; positive values favor S-HetMOO) "
                r"and the lower row reports the two-sided Wilcoxon signed-rank $p$-value Holm-adjusted across the seven comparators in parentheses. "
                r"\textbf{Bold} differences are statistically significant at level $0.05$."
            ),
        ))
    for task, cname, _, _, digits in CASES:
        others = ENGINEERING_METHODS[1:]
        rows = []
        for bi, b in enumerate((300, 500, 800)):
            if bi > 0:
                rows.append("__SPACE__:3.0pt")
            dcells, pcells = [], []
            for m in others:
                dc, pc = _fmt_pair_delta_p(holm_lut[("original20", cname, str(b), m)], 1.0, digits)
                dcells.append(dc)
                pcells.append(pc)
            rows.append([rf"\multirow{{2}}{{*}}{{{b}}}", *dcells])
            rows.append(["", *pcells])
        headers = [
            r"& \multicolumn{3}{c}{Internal variants} & \multicolumn{5}{c}{Published-method adaptations} \\",
            r"\cmidrule(lr){2-4}\cmidrule(lr){5-9}",
            "$N$ & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\",
        ]
        blocks.append(make_or_table(
            f"Paired strict-criterion feasible-HV differences (S-HetMOO minus comparator) and Holm-adjusted Wilcoxon $p$-values across the eight comparators on {cname}.",
            f"ec:tab:paired_{task}",
            "l" + "r" * len(others),
            headers,
            rows,
            font=r"\scriptsize",
            stretch=0.98,
            tabcolsep="2.2pt",
            fullwidth=True,
            placement="htbp",
            note=(
                r"\textit{Notes.} Upper row reports mean paired strict-criterion OOS HV difference (positive favors S-HetMOO); "
                r"lower row reports Holm-adjusted two-sided Wilcoxon $p$-value across the eight comparators in parentheses. "
                r"\textbf{Bold} differences are significant at level $0.05$."
            ),
        ))
    return "\n".join(blocks)


def build_ec_trace(results_root: Path, audit: dict) -> str:
    cov = {(r["problem"], r["budget"], r["evals"], r["stage"]): r for r in audit["trace_coverage"]}
    p4_t = [r for r in read_csv(results_root / "results_phase4_20seeds/phase4_trace_summary.csv") if r["method"] == "S-HetMOO" and int(r["budget"]) == 800]
    p4_t.sort(key=lambda r: (PROBLEMS.index(r["problem"]), int(r["evals"])))
    s_cells = []
    prev_p = None
    for r in p4_t:
        p = r["problem"]
        is_first = (p != prev_p)
        if prev_p is not None and is_first:
            s_cells.append("__SPACE__:1.8pt")
        prev_p = p
        ev = cov[(p, 800, int(r["evals"]), r["stage"])]
        gd_s = fmt_hu(r.get("gd_mean"), 4)
        igd_s = fmt_hu(r.get("igd_mean"), 4)
        if ev["gd_valid"] < ev["n_seeds"]:
            gd_s += rf"$^{{[{ev['gd_valid']}]}}$"
        if ev["igd_valid"] < ev["n_seeds"]:
            igd_s += rf"$^{{[{ev['igd_valid']}]}}$"
        s_cells.append([
            prob_id(p) if is_first else "",
            r["evals"],
            STAGE_DISPLAY.get(r["stage"], r["stage"]),
            str(ev["n_seeds"]),
            mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0),
            gd_s, igd_s,
            fmt_hu(r["cvr_mean"], 2, 100.0),
            fmt_hu(r.get("rho3_mean"), 3),
        ])
    block_syn = make_or_longtable(
        r"Iterative convergence trajectory of S-HetMOO at $N=800$ across all ten synthetic benchmarks (sample count $n$ shown at each checkpoint).",
        "ec:tab:trace_synth",
        "lrlrrrrrr",
        9,
        [r"Prob. & Evals & Stage & $n$ & HV (\%) & GD & IGD & CVR (\%) & $\hat{\rho}_3$ \\"],
        s_cells,
        font=r"\scriptsize",
        stretch=0.85,
        tabcolsep="4.6pt",
        needspace=r"10\baselineskip",
        note=(
            r"\textit{Notes.} HV is mean $\pm$ SD across $n$ recorded macroreplications. GD and IGD condition on a nonempty feasible return set; "
            r"superscript $[19]$ indicates 19 valid observations among 20 runs. Sample counts $n<20$ at the Stage-3 midpoint ($t=760$) arise when some runs complete confirmation early and return to exploration."
        ),
    )

    e_cells = []
    for ci, (cname, key_name, path) in enumerate((
        ("ED-Staff-24", "ED-Staff-24", results_root / "results_ed24_v23_20seeds/ed24_trace_summary.csv"),
        ("Microgrid-BESS-24", "Microgrid-BESS-24", results_root / "results_microgrid24_caiso2024_20seeds/microgrid24_trace_summary.csv"),
    )):
        if ci > 0:
            e_cells.append("__MIDRULE__")
        erows = sorted(
            (r for r in read_csv(path) if r["method"] == "S-HetMOO" and int(r["budget"]) == 800),
            key=lambda r: int(r["evals"]),
        )
        for ri, r in enumerate(erows):
            ev = cov[(key_name, 800, int(r["evals"]), r["stage"])]
            e_cells.append([
                cname if ri == 0 else "",
                r["evals"],
                STAGE_DISPLAY.get(r["stage"], r["stage"]),
                str(ev["n_seeds"]),
                mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
                fmt_hu(r["oos_cvr_strict_mean"], 2, 100.0),
                fmt_hu(r["oos_mean_viol"], 4),
            ])
    block_eng = make_or_table(
        r"Iterative out-of-sample convergence trajectory of S-HetMOO at $N=800$ on both 24-dimensional operational simulators ($1{,}000$ independent OOS scenarios per recommended plan).",
        "ec:tab:trace_eng",
        "lrlrrrr",
        [r"Case & Evals & Stage & $n$ & Strict OOS HV & OOS CVR (\%) & Mean Viol.\ Prob. \\"],
        e_cells,
        font=r"\scriptsize",
        stretch=1.02,
        tabcolsep="2.8pt",
        fullwidth=True,
        placement="htbp",
        note=(
            r"\textit{Notes.} Strict OOS HV is mean $\pm$ SD across $n$ recorded macroreplications. "
            r"Sample counts $n<20$ at $t=760$ occur when some runs return to exploration. "
            r"OOS scenarios use common random numbers across checkpoints within each run and are independent of optimization."
        ),
    )
    return block_syn + "\n" + block_eng


def build_ec_engineering(eng) -> str:
    blocks = []
    for task, cname, _, _, digits in CASES:
        rows = []
        for bi, b in enumerate((300, 500, 800)):
            if bi > 0:
                rows.append("__MIDRULE__")
            best_hv = max(float(eng[task][(str(b), m)]["oos_hv_strict_mean"]) for m in ENGINEERING_METHODS)
            best_cvr = min(float(eng[task][(str(b), m)]["oos_cvr_strict_mean"]) for m in ENGINEERING_METHODS)
            for mi, m in enumerate(ENGINEERING_METHODS):
                if mi == 4:
                    rows.append("__SPACE__:2.2pt")
                r = eng[task][(str(b), m)]
                hv_v = float(r["oos_hv_strict_mean"])
                cvr_v = float(r["oos_cvr_strict_mean"])
                cvr_s = fmt_hu(cvr_v, 1, 100.0)
                mlbl = r"\textbf{S-HetMOO}" if m == "S-HetMOO" else TEX_LABELS[m]
                rows.append([
                    str(b) if mi == 0 else "",
                    mlbl,
                    mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", digits, bold=(hv_v >= best_hv - 1e-6)),
                    rf"\textbf{{{cvr_s}}}" if cvr_v <= best_cvr + 1e-5 else cvr_s,
                    fmt_hu(r["all_rec_feasible_strict_rate"], 1, 100.0),
                    mean_sd(r, "oos_hv_tol_mean", "oos_hv_tol_std", digits),
                    fmt_hu(r["oos_cvr_tol_mean"], 1, 100.0),
                    fmt_hu(r["mean_run_max_viol_prob"], 2, 100.0),
                    fmt_hu(r["worst_run_max_viol_prob"], 2, 100.0),
                ])
        headers = [
            r"& & \multicolumn{3}{c}{Strict $5\%$ criterion} & \multicolumn{2}{c}{$6.5\%$ sensitivity} & \multicolumn{2}{c}{Run-max $p_{\max}^{(s)}$ (\%)} \\",
            r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
            r"$N$ & Method & HV & CVR (\%) & All Feas.\ (\%) & HV & CVR (\%) & Mean & Worst \\",
        ]
        blocks.append(make_or_table(
            f"Complete {cname} out-of-sample evaluation across $N\\in\\{{300,500,800\\}}$ (20 paired macroreplications; $1{{,}}000$ independent OOS scenarios per returned plan).",
            f"ec:tab:{task}",
            "@{}llrrrrrrr@{}",
            headers,
            rows,
            font=r"\scriptsize",
            stretch=0.98,
            tabcolsep="2.2pt",
            fullwidth=False,
            fit_width=True,
            placement="htbp",
            note=(
                r"\textit{Notes.} Within each budget block, the upper four rows list S-HetMOO and internal variants and the lower five rows list published-method adaptations. "
                r"HV values are mean $\pm$ SD; \textbf{bold} highlights the highest strict $5\%$ HV and lowest strict CVR per budget. "
                r"All Feas.\ (\%) is the share of runs whose entire returned set satisfies $\hat{p}_{\mathrm{OOS},s}(x)\le 0.05$."
            ),
        ))
    return "\n".join(blocks)


def build_ec_threshold(gamma_rows) -> str:
    rows_sorted = sorted(gamma_rows, key=lambda r: float(r["gamma_term"]))
    rows = []
    for r in rows_sorted:
        g = fmt_hu(r["gamma_term"], 2)
        gcell = rf"\textbf{{{g}}}" if g == "0.72" else g
        rows.append([
            gcell,
            mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            fmt_hu(r["oos_cvr_strict_mean"], 1, 100.0),
            fmt_hu(r["all_rec_feasible_strict_rate"], 1, 100.0),
            fmt_hu(r["oos_hv_tol_mean"], 4),
            fmt_hu(r["oos_cvr_tol_mean"], 1, 100.0),
            fmt_hu(r["n_rec_mean"], 1),
            fmt_hu(r["worst_run_max_viol_prob"], 2, 100.0),
        ])
    headers = [
        r"& \multicolumn{3}{c}{Strict $5\%$ criterion} & \multicolumn{2}{c}{$6.5\%$ sensitivity} & & \\",
        r"\cmidrule(lr){2-4}\cmidrule(lr){5-6}",
        r"$\gamma_{\mathrm{term}}$ & HV & CVR (\%) & All Feas.\ (\%) & HV & CVR (\%) & $|\widehat{\mathcal{P}}|$ & Worst $p_{\max}^{(s)}$ (\%) \\",
    ]
    return make_or_table(
        r"ED-Staff-24 terminal-threshold risk--frontier sensitivity for S-HetMOO at $N=500$ (20 paired macroreplications).",
        "ec:tab:threshold",
        "rrrrrrrr",
        headers,
        rows,
        font=r"\scriptsize",
        stretch=1.08,
        tabcolsep="2.8pt",
        fullwidth=True,
        placement="htbp",
        note=(
            r"\textit{Notes.} Default admission threshold $\gamma_{\mathrm{term}}=0.72$ is highlighted in \textbf{bold}. "
            r"Strict $5\%$ HV is mean $\pm$ SD; $6.5\%$ HV reports mean OOS HV under the relaxed $6.5\%$ exceedance threshold."
        ),
    )


def build_ec_components(abl_rows) -> str:
    # Table C.16: Hyperparameter sensitivity
    sens = sorted(
        (r for r in abl_rows if r["suite"] == "sensitivity"),
        key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])),
    )
    best_s = {}
    for r in sens:
        best_s[r["problem"]] = max(best_s.get(r["problem"], -1e9), float(r["hv_pct_mean"]))
    s_cells, prev = [], None
    for r in sens:
        p = r["problem"]
        is_first = (p != prev)
        if prev is not None and is_first:
            s_cells.append("__MIDRULE__")
        prev = p
        vlbl = VARIANTS[r["variant"]]
        if r["variant"].startswith("Default"):
            vlbl = r"\textbf{" + vlbl + "}"
        s_cells.append([
            prob_id(p) if is_first else "",
            vlbl,
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2, bold=(float(r["hv_pct_mean"]) >= best_s[p] - 1e-4)),
            fmt_hu(r["cvr_pct_mean"], 2),
            fmt_hu(r["max_viol_mean"], 4),
            fmt_hu(r["logvar3_rmse_mean"], 3),
            fmt_hu(r["cal_q_mean"], 3),
        ])
    t_sens = make_or_table(
        r"Hyperparameter sensitivity of S-HetMOO at $N=500$ on P5 (HD-Sparse-50) and P6 (HD-Nonlin-20) across 20 paired macroreplications.",
        "ec:tab:sensitivity",
        "llrrrrr",
        [r"Prob. & Configuration & HV (\%) & CVR (\%) & Margin & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        s_cells,
        font=r"\scriptsize",
        stretch=1.06,
        tabcolsep="2.5pt",
        fullwidth=True,
        placement="htbp",
        note=r"\textit{Notes.} HV is mean $\pm$ SD; \textbf{bold} highlights the default configuration and highest mean HV per benchmark.",
    )

    # Table C.17: Component ablations
    abls = sorted(
        (r for r in abl_rows if r["suite"] == "ablation"),
        key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])),
    )
    best_a = {}
    for r in abls:
        best_a[r["problem"]] = max(best_a.get(r["problem"], -1e9), float(r["hv_pct_mean"]))
    a_cells, prev = [], None
    for r in abls:
        p = r["problem"]
        is_first = (p != prev)
        if prev is not None and is_first:
            a_cells.append("__MIDRULE__")
        prev = p
        vlbl = VARIANTS[r["variant"]]
        if r["variant"] == "Full S-HetMOO (v2.3)":
            vlbl = r"\textbf{" + vlbl + "}"
        a_cells.append([
            prob_id(p) if is_first else "",
            vlbl,
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2, bold=(float(r["hv_pct_mean"]) >= best_a[p] - 1e-4)),
            fmt_hu(r["cvr_pct_mean"], 2),
            fmt_hu(r["max_viol_mean"], 4),
            fmt_hu(r["logvar3_rmse_mean"], 3),
            fmt_hu(r["cal_q_mean"], 3),
        ])
    t_abl = make_or_table(
        r"Component ablations of S-HetMOO at $N=500$ on P6 (HD-Nonlin-20), P7 (HD-Spectral-30), and P9 (HD-Skewed-20) across 20 paired macroreplications.",
        "ec:tab:ablation",
        "llrrrrr",
        [r"Prob. & Configuration & HV (\%) & CVR (\%) & Margin & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        a_cells,
        font=r"\scriptsize",
        stretch=1.06,
        tabcolsep="2.5pt",
        fullwidth=True,
        placement="htbp",
        note=r"\textit{Notes.} HV is mean $\pm$ SD; \textbf{bold} highlights the full S-HetMOO configuration and highest mean HV per benchmark.",
    )
    return t_sens + "\n" + t_abl


def build_ec_allocation(alloc_rows) -> str:
    order_probs = [*PROBLEMS, "ED-Staff-24", "Microgrid-BESS-24"]
    lut = {(r["problem"], int(r["budget"])): r for r in alloc_rows}
    cells = []
    for pi, p in enumerate(order_probs):
        if p == "ED-Staff-24":
            cells.append("__MIDRULE__")
        elif pi > 0:
            cells.append("__SPACE__:0.6pt")
        plbl = f"{prob_id(p)}: {SHORT_PROB_NAMES[p]}" if p in PROBLEMS else p
        for bi, b in enumerate((300, 500, 800)):
            r = lut[(p, b)]
            cells.append([
                plbl if bi == 0 else "",
                str(b),
                mean_sd(r, "s2_new_mean", "s2_new_sd", 1),
                mean_sd(r, "s2_rep_mean", "s2_rep_sd", 1),
                mean_sd(r, "s3_ocba_mean", "s3_ocba_sd", 1),
            ])
    return make_or_longtable(
        r"Observed Stage-2 exploration, Stage-2 adaptive replication, and Stage-3 confirmation evaluation counts for S-HetMOO (mean $\pm$ SD over 20 macroreplications).",
        "ec:tab:allocation",
        "llrrr",
        5,
        [r"Problem & $N$ & Stage-2 New & Stage-2 Replicate & Stage-3 Confirm \\"],
        cells,
        font=r"\scriptsize",
        stretch=0.81,
        tabcolsep="7.5pt",
        needspace=r"14\baselineskip",
        note=(
            r"\textit{Notes.} Stage-1 initialization uses fixed allocations of $51$, $85$, and $110$ evaluations at $N=300$, $500$, and $800$, respectively. "
            r"Unused Stage-3 confirmation budget returns to Stage-2 exploration."
        ),
    )


def build_ec_costs(cost_rows) -> str:
    filtered = [r for r in cost_rows if r["method"] != EXCLUDED_METHOD]
    filtered.sort(key=lambda r: (
        0 if r["task_type"].startswith("ed24") else 1,
        int(r["budget"]),
        1 if r["gamma_term"] else 0,
        ENGINEERING_METHODS.index(r["method"]) if r["method"] in ENGINEERING_METHODS else 99,
        r["gamma_term"],
    ))
    cells = []
    prev_case, prev_b, prev_gamma = None, None, False
    for r in filtered:
        cname = "Microgrid-BESS-24" if r["task_type"] == "microgrid24" else "ED-Staff-24"
        b = r["budget"]
        is_gamma = bool(r["gamma_term"])
        if prev_case is not None and cname != prev_case:
            cells.append("__MIDRULE__")
            prev_b, prev_gamma = None, False
        elif prev_b is not None and b != prev_b:
            cells.append("__SPACE__:2.2pt")
            prev_gamma = False
        elif is_gamma and not prev_gamma:
            cells.append("__SPACE__:1.6pt")
        show_case = (cname != prev_case)
        show_b = (b != prev_b)
        prev_case, prev_b, prev_gamma = cname, b, is_gamma

        base_m = TEX_LABELS.get(r["method"], r["method"])
        if r["method"] == "S-HetMOO" and not is_gamma:
            method = r"\textbf{S-HetMOO}"
        else:
            method = base_m + (rf" ($\gamma_{{\mathrm{{term}}}}={r['gamma_term']}$)" if is_gamma else "")
        cells.append([
            cname if show_case else "",
            b if show_b else "",
            method,
            rec_stat(r, "n_rec", sd=True),
            rec_stat(r, "optimization_evals", digits=0, comma=True),
            rec_stat(r, "oos_evals", digits=0, comma=True),
            rec_stat(r, "total_physical_evals", digits=0, comma=True),
            rec_stat(r, "optimization_wall_sec", digits=1),
            rec_stat(r, "oos_wall_sec", digits=1),
        ])
    return make_or_longtable(
        r"Optimization budget $N$ and final-set independent out-of-sample evaluation cost $1{,}000|\widehat{\mathcal{P}}|$ across operational experiments (20 macroreplications per row).",
        "ec:tab:cost",
        "lllrrrrrr",
        9,
        [r"Case & $N$ & Method & $|\widehat{\mathcal{P}}|$ & Opt.\ $N$ & OOS $10^3|\widehat{\mathcal{P}}|$ & Opt.+Final & Opt.\ (s) & Final OOS (s) \\"],
        cells,
        font=r"\scriptsize",
        stretch=0.86,
        tabcolsep="3.2pt",
        needspace=r"14\baselineskip",
        note=(
            r"\textit{Notes.} $|\widehat{\mathcal{P}}|$ is mean $\pm$ SD; call counts and wall-clock times are macroreplication means. "
            r"The four $\gamma_{\mathrm{term}}$ rows under ED-Staff-24 ($N=500$) correspond to the terminal-threshold sensitivity sweep in Table~\ref{ec:tab:threshold}."
        ),
    )


def build_ec_trace_validation_cost(audit: dict) -> str:
    cells = []
    prev_p = None
    for g in audit["groups"]:
        p = g["problem"]
        is_first = (p != prev_p)
        if prev_p is not None and is_first:
            cells.append("__MIDRULE__")
        prev_p = p
        n = g["n_runs"]
        cells.append([
            p if is_first else "",
            str(g["budget"]),
            fmt_hu(g["terminal_oos_calls"] / n, 0, comma=True),
            fmt_hu(g["additional_trace_oos_calls"] / n, 0, comma=True),
            fmt_hu(g["duplicated_final_trace_oos_calls"] / n, 0, comma=True),
            fmt_hu(g["actual_calls_with_trace"] / n, 0, comma=True),
        ])
    return make_or_table(
        r"Additional independent validation effort for the recorded operational convergence trajectories of S-HetMOO.",
        "ec:tab:trace_validation_cost",
        "lrrrrr",
        [r"Case & $N$ & Terminal OOS/run & Trace OOS/run & Duplicate final/run & Total research/run \\"],
        cells,
        font=r"\scriptsize",
        stretch=1.08,
        tabcolsep="2.8pt",
        fullwidth=True,
        placement="htbp",
        note=(
            r"\textit{Notes.} Entries are mean simulator calls per run over 20 macroreplications of S-HetMOO. "
            r"Terminal OOS validates the final returned set once; Trace OOS covers intermediate and final trajectory checkpoints; "
            r"Duplicate final is the portion of Trace OOS that re-evaluates the final snapshot with the same random stream. "
            r"Total research/run equals optimization budget $N$ plus Terminal OOS and Trace OOS."
        ),
    )


def build_ec_sensitivity_pilot_exclusion(sens_summary_path: Path, holm_lut: dict) -> tuple[str, list[dict]]:
    srows = read_csv(sens_summary_path)
    lut = {(r["sample"], r["problem"], str(r["budget"]), r["method"]): r for r in srows}
    ordered_probs = [*PROBLEMS, "ED-Staff-24", "Microgrid-BESS-24"]
    compact = []
    tex_rows = [
        r"__RAW__:\multicolumn{8}{@{}l}{\textit{Panel A: Synthetic benchmarks (feasible HV in \%; $\Delta_{\mathrm{Hom}}$ in percentage points)}} \\",
        "__SPACE__:2pt",
    ]
    for prob in ordered_probs:
        eng = prob in {"ED-Staff-24", "Microgrid-BESS-24"}
        if prob == "ED-Staff-24":
            tex_rows.append("__MIDRULE__")
            tex_rows.append(r"__RAW__:\multicolumn{8}{@{}l}{\textit{Panel B: Operational simulators (strict OOS HV on raw scale)}} \\")
            tex_rows.append("__SPACE__:2pt")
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
        plbl = f"{prob_id(prob)}: {DISPLAY_PROB[prob]}" if not eng else DISPLAY_PROB[prob]
        d_prec = 4 if eng else 2
        hp = rec["hom_holm15"]
        hp_s = r"$<10^{-4}$" if hp < 1e-4 else f"{hp:.4f}"
        tex_rows.append([
            plbl,
            f"{rec['hv20']:.{d_prec}f}",
            f"{rec['hv15']:.{d_prec}f}",
            f"{rec['cvr15_pct']:.2f}",
            f"${rec['hom_diff15']:+.{d_prec}f}$",
            hp_s,
            rec["ext5_w_l_ns15"],
            f"{rec['no_feasible_return15']}/15",
        ])
    tex = make_or_table(
        r"Sensitivity to excluding the five overlapping calibration seeds at $N=800$ (S-HetMOO).",
        "ec:tab:pilot_sensitivity",
        "lrrrrrrr",
        [r"Benchmark & HV (20) & HV (15) & CVR (15, \%) & $\Delta_{\mathrm{Hom}}$ & $p_{\mathrm{Holm}}$ & Ext.\ W/L/NS & No feas. \\"],
        tex_rows,
        font=r"\scriptsize",
        stretch=1.06,
        tabcolsep="2.5pt",
        fullwidth=True,
        placement="htbp",
        note=(
            r"\textit{Notes.} HV (20) uses all 20 paired macroreplications; HV (15) excludes the first five seeds overlapping with initial calibration. "
            r"$\Delta_{\mathrm{Hom}}$ is the 15-seed mean HV difference (S-HetMOO minus Hom-S-MOO); $p_{\mathrm{Holm}}$ is Holm-adjusted over the retained comparator family "
            r"(seven synthetic comparators; eight operational comparators). Ext.\ W/L/NS counts significant wins, losses, and non-significant comparisons against the five published-method adaptations. "
            r"No feas.\ counts runs returning no feasible design. All values reuse existing evaluations with zero new simulations."
        ),
    )
    return tex, compact


# =============================================================================
# PUBLICATION-GRADE OPERATIONS RESEARCH FIGURES (Figs. 1 -- 6)
# =============================================================================

def _save_fig(fig, out_dir: Path, stem: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"{stem}.{ext}")
    plt.close(fig)


def _method_style(m: str) -> dict:
    is_hero = (m == "S-HetMOO")
    is_hollow = m in HOLLOW_INTERNAL
    return {
        "color": PALETTE[m],
        "marker": MARKERS[m],
        "linestyle": LINESTYLES[m],
        "linewidth": 2.45 if is_hero else (1.20 if is_hollow else 1.35),
        "markersize": 5.8 if is_hero else (4.6 if MARKERS[m] == "*" else 4.2),
        "markerfacecolor": "white" if is_hollow else PALETTE[m],
        "markeredgecolor": "white" if is_hero else PALETTE[m],
        "markeredgewidth": 0.75 if is_hero else 1.05,
        "alpha": 1.0 if is_hero else (0.82 if is_hollow else 0.86),
        "zorder": 10 if is_hero else (4 if is_hollow else 6),
    }


def _build_two_tier_legend(fig, methods_internal: list[str], methods_ext: list[str], extra_handles=None, y_anchor: float = 1.025):
    """Build a crisp two-row INFORMS-style grouped legend: Proposed & Internal vs Published Adaptations."""
    blank = Line2D([], [], linestyle="none", marker="none", color="none")
    row1_h = [blank]
    row1_l = ["Proposed & internal:"]
    for m in methods_internal:
        st = _method_style(m)
        row1_h.append(Line2D([0], [0], color=st["color"], marker=st["marker"], linestyle=st["linestyle"],
                             linewidth=st["linewidth"], markersize=st["markersize"],
                             markerfacecolor=st["markerfacecolor"], markeredgecolor=st["markeredgecolor"],
                             markeredgewidth=st["markeredgewidth"]))
        row1_l.append(LEGEND_LABELS_GROUPED[m])
    if extra_handles:
        for h, l in extra_handles:
            row1_h.append(h)
            row1_l.append(l)

    row2_h = [blank]
    row2_l = ["Published adaptations:"]
    for m in methods_ext:
        st = _method_style(m)
        row2_h.append(Line2D([0], [0], color=st["color"], marker=st["marker"], linestyle=st["linestyle"],
                             linewidth=st["linewidth"], markersize=st["markersize"],
                             markerfacecolor=st["markerfacecolor"], markeredgecolor=st["markeredgecolor"],
                             markeredgewidth=st["markeredgewidth"]))
        row2_l.append(LEGEND_LABELS_GROUPED[m])

    # Pad shorter row so matplotlib ncol grid aligns row 1 on top and row 2 underneath
    n_cols = max(len(row1_h), len(row2_h))
    while len(row1_h) < n_cols:
        row1_h.append(blank)
        row1_l.append("")
    while len(row2_h) < n_cols:
        row2_h.append(blank)
        row2_l.append("")

    # Matplotlib fills column-major; interleave column-wise for exact 2-row alignment
    inter_h, inter_l = [], []
    for c in range(n_cols):
        inter_h.extend([row1_h[c], row2_h[c]])
        inter_l.extend([row1_l[c], row2_l[c]])

    leg = fig.legend(
        inter_h, inter_l,
        loc="upper center",
        ncol=n_cols,
        frameon=False,
        fontsize=7.8,
        handlelength=2.0,
        handletextpad=0.45,
        columnspacing=1.10,
        bbox_to_anchor=(0.5, y_anchor),
    )
    for txt in leg.get_texts():
        if txt.get_text() in ("Proposed & internal:", "Published adaptations:"):
            txt.set_fontweight("bold")
            txt.set_color("#1B2A38")


def make_fig1(lut, out_dir: Path):
    """Figure 1: Multi-budget feasible HV scaling across six heteroscedastic synthetic regimes + N=800 CVR badges."""
    panels = [
        ("Het-RZDT1", "(a) Het-ZDT1 ($d=5$, convex)", "lower right"),
        ("Het-RZDT2", "(b) Het-ZDT2 ($d=5$, disconnected)", "lower right"),
        ("HD-Sparse-50", "(c) HD-Sparse-50 ($d=50$, sparse)", "lower right"),
        ("HD-Nonlin-20", "(d) HD-Nonlin-20 ($d=20$, nonlinear)", "lower right"),
        ("HD-Spectral-30", "(e) HD-Spectral-30 ($d=30$, diurnal DCT)", "lower right"),
        ("HD-Skewed-20", "(f) HD-Skewed-20 ($d=20$, right-skewed)", "lower right"),
    ]
    budgets = np.array([300, 500, 800], dtype=float)
    # Subtle horizontal jitter for comparators to prevent vertical errorbar ink collision
    x_dodge = {
        "S-HetMOO": 0.0,
        "Pooled-S-MOO": -7.0,
        "R1-ZeroRep-S-HetMOO": 7.0,
        "BoTorch-qLogNEHVI": -5.0,
        "SAASBO-cMOO": 5.0,
        "MORBO-c": -3.0,
        "hetGP-cParEGO": 3.0,
        "SK-MOO-MOCBA": 9.0,
    }

    fig, axes = plt.subplots(2, 3, figsize=(10.2, 5.95), sharex=True)
    for ax, (prob, title, badge_loc) in zip(axes.flat, panels):
        for m in SYNTHETIC_METHODS:
            rows = [lut[(prob, int(b), m)] for b in budgets]
            means = np.array([100.0 * float(r["hv_ratio_mean"]) for r in rows])
            se = np.array([100.0 * float(r["hv_ratio_std"]) / np.sqrt(int(r["n_seeds"])) for r in rows])
            st = _method_style(m)
            xs = budgets + x_dodge[m]
            if m == "S-HetMOO":
                ax.fill_between(budgets, means - se, means + se, color=PALETTE[m], alpha=0.14, linewidth=0, zorder=8)
                ax.plot(budgets, means, **{k: v for k, v in st.items()})
            else:
                ax.errorbar(
                    xs, means, yerr=se,
                    color=st["color"], marker=st["marker"], linestyle=st["linestyle"],
                    linewidth=st["linewidth"], markersize=st["markersize"],
                    markerfacecolor=st["markerfacecolor"], markeredgecolor=st["markeredgecolor"],
                    markeredgewidth=st["markeredgewidth"], alpha=st["alpha"],
                    capsize=1.6, elinewidth=0.75, zorder=st["zorder"],
                )

        # Crisp N=800 CVR callout pill showing the reliability side of the trade-off
        s_cvr = 100.0 * float(lut[(prob, 800, "S-HetMOO")]["cvr_mean"])
        ext_cvrs = [100.0 * float(lut[(prob, 800, em)]["cvr_mean"]) for em in EXT5]
        u_cvr = 100.0 * float(lut[(prob, 800, "R1-ZeroRep-S-HetMOO")]["cvr_mean"])
        badge_txt = (
            f"$N=800$ CVR:\n"
            f"S-HetMOO {s_cvr:.1f}%  |  Unrep {u_cvr:.1f}%\n"
            f"Ext. {min(ext_cvrs):.1f}\u2013{max(ext_cvrs):.1f}%"
        )
        # Position badge cleanly in bottom-right with subtle room
        ax.set_title(title, fontweight="bold", pad=6)
        ax.set_xticks(budgets)
        ax.set_xlim(265, 835)
        ylo, yhi = ax.get_ylim()
        span = yhi - ylo
        ax.set_ylim(ylo - 0.16 * span, yhi + 0.06 * span)
        ax.text(
            0.97, 0.04, badge_txt,
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=6.9, color="#1D2731", linespacing=1.22,
            bbox={"boxstyle": "round,pad=0.30", "facecolor": "#F7F9FC", "edgecolor": "#C6D1DE", "linewidth": 0.65, "alpha": 0.94},
            zorder=12,
        )

    axes[0, 0].set_ylabel("Feasible HV Ratio (%)")
    axes[1, 0].set_ylabel("Feasible HV Ratio (%)")
    for ax in axes[1]:
        ax.set_xlabel("Simulation Budget $N$")

    _build_two_tier_legend(
        fig,
        methods_internal=["S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO"],
        methods_ext=EXT5,
        y_anchor=1.03,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.89], h_pad=1.2, w_pad=1.0)
    _save_fig(fig, out_dir, "fig1_scaling_synthetic")


def make_fig2(lut, out_dir: Path):
    """Figure 2: Aggregate 10-problem HV vs. CVR Pareto dominance & variance-learning efficiency (N=800)."""
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.35))

    stats = {}
    for m in SYNTHETIC_METHODS:
        rows = [lut[(p, 800, m)] for p in PROBLEMS]
        stats[m] = {
            "hv": 100.0 * float(np.mean([float(r["hv_ratio_mean"]) for r in rows])),
            "cvr": 100.0 * float(np.mean([float(r["cvr_mean"]) for r in rows])),
            "rmse": float(np.mean([float(r["logvar3_rmse_mean"]) for r in rows])),
            "wall": float(np.mean([float(r["wall_sec"]) for r in rows])),
        }

    # --- Panel (a): Frontier Quality vs Feasibility Risk ---
    ax0 = axes[0]
    ax0.axvspan(-0.4, 5.0, color="#EEF5FA", alpha=0.68, zorder=0)
    ax0.axvline(5.0, color="#A8201A", linestyle=":", linewidth=1.2, alpha=0.85, zorder=2)
    ax0.text(5.18, 90.45, "5% CVR\nreference", fontsize=7.3, color="#A8201A", va="center", ha="left",
             bbox={"boxstyle": "round,pad=0.18", "facecolor": "white", "edgecolor": "none", "alpha": 0.85})

    # Subtle L-shaped dominance frontier from S-HetMOO showing dominance over all 5 external baselines & Hom-S-MOO
    s_hv, s_cvr = stats["S-HetMOO"]["hv"], stats["S-HetMOO"]["cvr"]
    ax0.plot([s_cvr, 11.7], [s_hv, s_hv], color="#0B3C5D", linestyle="--", linewidth=0.85, alpha=0.38, zorder=2)
    ax0.plot([s_cvr, s_cvr], [87.9, s_hv], color="#0B3C5D", linestyle="--", linewidth=0.85, alpha=0.38, zorder=2)

    # Outer highlight halo around S-HetMOO
    ax0.scatter(s_cvr, s_hv, s=270, facecolors="none", edgecolors="#0B3C5D", linewidths=1.1, alpha=0.45, zorder=8)

    offsets_a = {
        "S-HetMOO": (10, -2, "left", "center"),
        "R1-ZeroRep-S-HetMOO": (9, 0, "left", "center"),
        "Pooled-S-MOO": (9, 0, "left", "center"),
        "hetGP-cParEGO": (9, -3, "left", "center"),
        "SK-MOO-MOCBA": (0, 9, "center", "bottom"),
        "MORBO-c": (9, 0, "left", "center"),
        "SAASBO-cMOO": (-9, 6, "right", "center"),
        "BoTorch-qLogNEHVI": (-9, -6, "right", "center"),
    }
    short_lbl_a = {
        "S-HetMOO": "S-HetMOO\n(93.8%, 0.8% CVR)",
        "R1-ZeroRep-S-HetMOO": "Unrep-HetMOO (internal)",
        "Pooled-S-MOO": "Hom-S-MOO (internal)",
        "hetGP-cParEGO": "hetGP-cParEGO",
        "SK-MOO-MOCBA": "SK-EHVI-Rep",
        "MORBO-c": "MORBO-c",
        "SAASBO-cMOO": "SAASBO-cMOO",
        "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    }
    for m in SYNTHETIC_METHODS:
        st = _method_style(m)
        sz = 128 if m == "S-HetMOO" else 74
        ax0.scatter(
            stats[m]["cvr"], stats[m]["hv"],
            color=st["markerfacecolor"], edgecolors=PALETTE[m] if m in HOLLOW_INTERNAL else "#1A1A1A",
            marker=st["marker"], s=sz, linewidths=1.3 if m in HOLLOW_INTERNAL else 0.7,
            zorder=10 if m == "S-HetMOO" else 6,
        )
        dx, dy, ha, va = offsets_a[m]
        ax0.annotate(
            short_lbl_a[m],
            (stats[m]["cvr"], stats[m]["hv"]),
            xytext=(dx, dy), textcoords="offset points",
            fontsize=7.6 if m == "S-HetMOO" else 7.2,
            fontweight="bold" if m == "S-HetMOO" else "normal",
            color="#0B3C5D" if m == "S-HetMOO" else "#2A2A2A",
            ha=ha, va=va,
            zorder=11,
        )

    ax0.text(
        0.97, 0.96, "Better (higher HV, lower CVR) $\\nwarrow$",
        transform=ax0.transAxes, ha="right", va="top", fontsize=7.5, style="italic", color="#0B3C5D",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#C6D1DE", "linewidth": 0.6, "alpha": 0.9},
    )
    ax0.set_xlim(-0.35, 11.7)
    ax0.set_ylim(87.9, 96.6)
    ax0.set_xlabel("Mean Infeasible Recommendation Rate CVR (%)")
    ax0.set_ylabel("Ten-Problem Mean Feasible HV Ratio (%)")
    ax0.set_title("(a) Frontier Quality vs. Feasibility Risk ($N=800$)", fontweight="bold", pad=6)

    # --- Panel (b): Variance Learning Accuracy vs Wall-Clock Time ---
    ax1 = axes[1]
    ax1.axhline(0.95, color="#8A96A3", linestyle=":", linewidth=0.95, alpha=0.8, zorder=1)
    ax1.text(105, 0.98, "Homoscedastic / unstructured variance", fontsize=7.0, style="italic", color="#5B6570", va="bottom")
    ax1.text(105, 0.91, "Heteroscedastic variance learners", fontsize=7.0, style="italic", color="#0B3C5D", va="top")

    ax1.scatter(stats["S-HetMOO"]["wall"], stats["S-HetMOO"]["rmse"], s=270, facecolors="none", edgecolors="#0B3C5D", linewidths=1.1, alpha=0.45, zorder=8)

    offsets_b = {
        "S-HetMOO": (-10, -2, "right", "center"),
        "R1-ZeroRep-S-HetMOO": (9, 0, "left", "center"),
        "Pooled-S-MOO": (-10, -2, "right", "center"),
        "hetGP-cParEGO": (9, 4, "left", "center"),
        "SK-MOO-MOCBA": (9, 0, "left", "center"),
        "MORBO-c": (9, -3, "left", "center"),
        "SAASBO-cMOO": (-8, -12, "right", "top"),
        "BoTorch-qLogNEHVI": (9, 4, "left", "center"),
    }
    short_lbl_b = {
        "S-HetMOO": "S-HetMOO\n(0.60, 600 s)",
        "R1-ZeroRep-S-HetMOO": "Unrep-HetMOO",
        "Pooled-S-MOO": "Hom-S-MOO",
        "hetGP-cParEGO": "hetGP-cParEGO",
        "SK-MOO-MOCBA": "SK-EHVI-Rep",
        "MORBO-c": "MORBO-c",
        "SAASBO-cMOO": "SAASBO-cMOO\n(3,122 s)",
        "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    }
    for m in SYNTHETIC_METHODS:
        st = _method_style(m)
        sz = 128 if m == "S-HetMOO" else 74
        ax1.scatter(
            stats[m]["wall"], stats[m]["rmse"],
            color=st["markerfacecolor"], edgecolors=PALETTE[m] if m in HOLLOW_INTERNAL else "#1A1A1A",
            marker=st["marker"], s=sz, linewidths=1.3 if m in HOLLOW_INTERNAL else 0.7,
            zorder=10 if m == "S-HetMOO" else 6,
        )
        dx, dy, ha, va = offsets_b[m]
        ax1.annotate(
            short_lbl_b[m],
            (stats[m]["wall"], stats[m]["rmse"]),
            xytext=(dx, dy), textcoords="offset points",
            fontsize=7.6 if m == "S-HetMOO" else 7.2,
            fontweight="bold" if m == "S-HetMOO" else "normal",
            color="#0B3C5D" if m == "S-HetMOO" else "#2A2A2A",
            ha=ha, va=va,
            zorder=11,
        )

    ax1.text(
        0.04, 0.05, "$\\swarrow$ Better (lower error, faster)",
        transform=ax1.transAxes, ha="left", va="bottom", fontsize=7.5, style="italic", color="#0B3C5D",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": "#C6D1DE", "linewidth": 0.6, "alpha": 0.9},
    )
    ax1.set_xscale("log")
    ax1.set_xlim(88, 4500)
    ax1.set_ylim(0.32, 1.54)
    ax1.set_xlabel("Mean Optimization Wall-Clock Time (s, log scale)")
    ax1.set_ylabel(r"Mean Constraint $\log\sigma_3^2(x)$ RMSE")
    ax1.set_title("(b) Variance Learning Error vs. Wall-Clock Time ($N=800$)", fontweight="bold", pad=6)

    fig.tight_layout(w_pad=1.8)
    _save_fig(fig, out_dir, "fig2_mechanism_diagnostics")


def make_fig3(results_root: Path, audit: dict, p4_lut_int: dict, eng: dict, out_dir: Path):
    """Figure 3: Three-stage iterative trajectories of S-HetMOO with log-scale GD/IGD, zoomed HV inset, and N=800 terminal references."""
    cov = {(r["problem"], int(r["budget"]), int(r["evals"]), r["stage"]): r for r in audit["trace_coverage"]}

    def _load_trace(path: Path, default_prob: str | None = None):
        rows = read_csv(path)
        for r in rows:
            p = r["problem"] if default_prob is None else default_prob
            ev = cov[(p, int(r["budget"]), int(r["evals"]), r["stage"])]
            assert int(r["n_seeds"]) == ev["n_seeds"], f"Denominator mismatch: {(p, r['budget'], r['evals'])}"
            r["gd_n"] = ev["gd_valid"]
            r["igd_n"] = ev["igd_valid"]
        return rows

    p4_rows = _load_trace(results_root / "results_phase4_20seeds/phase4_trace_summary.csv")
    ed_rows = _load_trace(results_root / "results_ed24_v23_20seeds/ed24_trace_summary.csv", "ED-Staff-24")
    mg_rows = _load_trace(results_root / "results_microgrid24_caiso2024_20seeds/microgrid24_trace_summary.csv", "Microgrid-BESS-24")

    # Exact N=800 benchmark reference values (zero hardcoding)
    hom_syn_hv = 100.0 * float(np.mean([float(p4_lut_int[(p, 800, "Pooled-S-MOO")]["hv_ratio_mean"]) for p in PROBLEMS]))
    ext_syn_hvs = {em: 100.0 * float(np.mean([float(p4_lut_int[(p, 800, em)]["hv_ratio_mean"]) for p in PROBLEMS])) for em in EXT5}
    best_ext_syn_m = max(ext_syn_hvs, key=ext_syn_hvs.get)
    best_ext_syn_hv = ext_syn_hvs[best_ext_syn_m]
    best_ext_syn_cvr = 100.0 * float(np.mean([float(p4_lut_int[(p, 800, best_ext_syn_m)]["cvr_mean"]) for p in PROBLEMS]))

    ed_hom_hv = float(eng["ed24"][("800", "Pooled-S-MOO")]["oos_hv_strict_mean"])
    ed_ext_hvs = {em: float(eng["ed24"][("800", em)]["oos_hv_strict_mean"]) for em in EXT5}
    ed_best_ext_m = max(ed_ext_hvs, key=ed_ext_hvs.get)
    ed_best_ext_hv = ed_ext_hvs[ed_best_ext_m]

    mg_ext_hvs = {em: float(eng["microgrid24"][("800", em)]["oos_hv_strict_mean"]) for em in EXT5}
    mg_best_ext_m = max(mg_ext_hvs, key=mg_ext_hvs.get)
    mg_best_ext_hv = mg_ext_hvs[mg_best_ext_m]

    focus_probs = [
        ("HD-Spectral-30", "#0B3C5D", "^", "-"),
        ("HD-Nonlin-20", "#1F8A70", "o", "--"),
        ("HD-Sparse-50", "#C85A32", "s", "-."),
        ("HD-Skewed-20", "#8E3B63", "D", ":"),
        ("Homo-Null-20", "#737A82", "v", "--"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(10.5, 6.25))

    def _shade_stages(ax, show_labels=True):
        ax.axvspan(75, 110, color="#F0F0ED", alpha=0.85, zorder=0)
        ax.axvspan(720, 828, color="#E9F2FA", alpha=0.80, zorder=0)
        ax.axvline(110, color="#7A7F85", linestyle=":", linewidth=0.9, zorder=1)
        ax.axvline(720, color="#0B3C5D", linestyle=":", linewidth=0.95, alpha=0.75, zorder=1)
        ax.set_xlim(76, 824)
        if show_labels:
            ax.text(93, 0.975, "S1", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=6.6, color="#666666")
            ax.text(415, 0.975, "Stage 2: Adaptive search", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=6.6, color="#666666")
            ax.text(772, 0.975, "S3", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=6.6, fontweight="bold", color="#0B3C5D")

    # Zoomed inset for Panel (a) covering t in [300, 800], HV in [87, 98.5]
    ax_a = axes[0, 0]
    _shade_stages(ax_a, show_labels=True)
    inset_a = ax_a.inset_axes([0.33, 0.14, 0.63, 0.50])
    inset_a.axvspan(720, 820, color="#E9F2FA", alpha=0.85, zorder=0)
    inset_a.axvline(720, color="#0B3C5D", linestyle=":", linewidth=0.75, alpha=0.75)

    for ax in (axes[0, 1], axes[0, 2]):
        _shade_stages(ax, show_labels=True)

    for prob, col, mk, ls in focus_probs:
        sub = sorted(
            [r for r in p4_rows if r["problem"] == prob and r["method"] == "S-HetMOO" and int(r["budget"]) == 800],
            key=lambda r: int(r["evals"]),
        )
        xs = np.array([int(r["evals"]) for r in sub], dtype=float)
        n_s = np.array([max(int(r["n_seeds"]), 1) for r in sub], dtype=float)
        complete = (n_s == 20)

        hv = 100.0 * np.array([float(r["hv_ratio_mean"]) for r in sub])
        hv_se = 100.0 * np.array([float(r["hv_ratio_std"]) for r in sub]) / np.sqrt(n_s)
        ax_a.errorbar(xs, np.where(complete, hv, np.nan), yerr=hv_se, color=col, marker=mk, linestyle=ls,
                      markersize=3.6, capsize=1.4, linewidth=1.45, label=prob, zorder=5)
        inset_a.plot(xs[complete], hv[complete], color=col, marker=mk, linestyle=ls, markersize=2.9, linewidth=1.25, zorder=5)
        for idx in np.flatnonzero(~complete):
            ax_a.errorbar([xs[idx]], [hv[idx]], yerr=[hv_se[idx]], color=col, marker=mk, markerfacecolor="white",
                          linestyle="none", capsize=1.4, markersize=3.8, zorder=6)
            inset_a.plot([xs[idx]], [hv[idx]], color=col, marker=mk, markerfacecolor="white", linestyle="none", markersize=3.1, zorder=6)

        for ax_d, key_m, key_s, key_n in (
            (axes[0, 1], "gd_mean", "gd_std", "gd_n"),
            (axes[0, 2], "igd_mean", "igd_std", "igd_n"),
        ):
            pts = [(int(r["evals"]), float(r[key_m]), float(r[key_s]) / np.sqrt(max(int(r[key_n]), 1)), int(r["n_seeds"]) == 20)
                   for r in sub if r.get(key_m) not in (None, "")]
            gxs = np.array([t[0] for t in pts], dtype=float)
            gys = np.array([t[1] for t in pts], dtype=float)
            gse = np.array([t[2] for t in pts], dtype=float)
            full = np.array([t[3] for t in pts], dtype=bool)
            ax_d.errorbar(gxs, np.where(full, gys, np.nan), yerr=gse, color=col, marker=mk, linestyle=ls,
                          markersize=3.6, capsize=1.4, linewidth=1.45, zorder=5)
            for idx in np.flatnonzero(~full):
                ax_d.errorbar([gxs[idx]], [gys[idx]], yerr=[gse[idx]], color=col, marker=mk, markerfacecolor="white",
                              linestyle="none", capsize=1.4, markersize=3.8, zorder=6)

    ax_a.set_ylim(24, 105)
    inset_a.set_xlim(290, 815)
    inset_a.set_ylim(87.2, 98.0)
    inset_a.set_xticks([300, 500, 720, 800])
    inset_a.set_yticks([88, 92, 96])
    inset_a.tick_params(labelsize=6.6, pad=1.5)
    inset_a.set_title("Detail ($t\\geq 300$)", fontsize=6.9, pad=2)
    inset_a.patch.set_facecolor("white")
    inset_a.patch.set_alpha(0.96)

    # Log scale on GD and IGD unlocks the 15x--20x geometric convergence cleanly!
    for ax_d, ticks, ylab, ttl in (
        (axes[0, 1], [0.02, 0.05, 0.1, 0.2, 0.5], "Generational Distance (GD, log)", "(b) Synthetic GD Trajectory ($N=800$)"),
        (axes[0, 2], [0.02, 0.05, 0.1, 0.2, 0.5], "Inverted Gen. Distance (IGD, log)", "(c) Synthetic IGD Trajectory ($N=800$)"),
    ):
        ax_d.set_yscale("log")
        ax_d.set_ylim(0.015, 0.72)
        ax_d.yaxis.set_major_locator(FixedLocator(ticks))
        ax_d.yaxis.set_major_formatter(FixedFormatter([f"{v:g}" for v in ticks]))
        ax_d.minorticks_off()
        ax_d.set_ylabel(ylab)
        ax_d.set_title(ttl, fontweight="bold", pad=6)

    ax_a.set_ylabel("Feasible HV Ratio (%)")
    ax_a.set_title("(a) Synthetic Feasible HV ($N=800$)", fontweight="bold", pad=6)
    for ax in axes[0]:
        ax.set_xlabel("Optimization Evaluations $t$")

    # --- Panel (d): 10-Prob. Mean HV & CVR vs N=800 competitor references ---
    ax_d = axes[1, 0]
    _shade_stages(ax_d, show_labels=False)
    by_ev = {}
    for r in p4_rows:
        if r["method"] == "S-HetMOO" and int(r["budget"]) == 800:
            by_ev.setdefault(int(r["evals"]), []).append(r)
    evs_all = sorted(e for e, lst in by_ev.items() if len(lst) == len(PROBLEMS))
    hv_agg = np.array([100.0 * np.mean([float(r["hv_ratio_mean"]) for r in by_ev[e]]) for e in evs_all])
    cvr_agg = np.array([100.0 * np.mean([float(r["cvr_mean"]) for r in by_ev[e]]) for e in evs_all])
    complete_d = np.array([all(int(r["n_seeds"]) == 20 for r in by_ev[e]) for e in evs_all])

    # Horizontal N=800 terminal reference lines
    ax_d.axhline(hom_syn_hv, color="#C48B28", linestyle=":", linewidth=1.15, alpha=0.9, zorder=2)
    ax_d.axhline(best_ext_syn_hv, color="#8E3B63", linestyle="--", linewidth=1.05, alpha=0.85, zorder=2)
    ax_d.text(122, best_ext_syn_hv + 1.5, f"Best ext. $N=800$: {best_ext_syn_hv:.1f}% ({best_ext_syn_cvr:.1f}% CVR)",
              fontsize=6.5, color="#8E3B63", va="bottom",
              bbox={"boxstyle": "square,pad=0.10", "facecolor": "white", "edgecolor": "none", "alpha": 0.85})
    ax_d.text(708, hom_syn_hv - 2.0, f"Hom-S-MOO $N=800$: {hom_syn_hv:.1f}%", fontsize=6.5, color="#9E6E14",
              va="top", ha="right",
              bbox={"boxstyle": "square,pad=0.10", "facecolor": "white", "edgecolor": "none", "alpha": 0.88})

    l1 = ax_d.plot(evs_all, np.where(complete_d, hv_agg, np.nan), color="#0B3C5D", marker="o", linewidth=2.1, markersize=4.3, label="S-HetMOO HV (%)", zorder=6)
    for idx in np.flatnonzero(~complete_d):
        ax_d.plot([evs_all[idx]], [hv_agg[idx]], color="#0B3C5D", marker="o", markerfacecolor="white", linestyle="none", markersize=4.5, zorder=7)
    ax_d.set_ylim(34, 102)
    ax_d.set_ylabel("10-Prob. Mean HV (%)", color="#0B3C5D")
    ax_d.tick_params(axis="y", labelcolor="#0B3C5D")

    ax_d2 = ax_d.twinx()
    ax_d2.spines["top"].set_visible(False)
    ax_d2.grid(False)
    l2 = ax_d2.plot(evs_all, np.where(complete_d, cvr_agg, np.nan), color="#C85A32", marker="s", linestyle="--", linewidth=1.65, markersize=4.0, label="S-HetMOO CVR (%)", zorder=5)
    for idx in np.flatnonzero(~complete_d):
        ax_d2.plot([evs_all[idx]], [cvr_agg[idx]], color="#C85A32", marker="s", markerfacecolor="white", linestyle="none", markersize=4.2, zorder=6)
    ax_d2.set_ylim(0.0, 6.2)
    ax_d2.set_ylabel("10-Prob. Mean CVR (%)", color="#C85A32")
    ax_d2.tick_params(axis="y", labelcolor="#C85A32")
    ax_d.set_xlabel("Optimization Evaluations $t$")
    ax_d.set_title("(d) 10-Prob. Mean HV vs. CVR", fontweight="bold", pad=6)
    ax_d.legend(l1 + l2, [x.get_label() for x in l1 + l2], loc="center right", frameon=True, framealpha=0.93, fontsize=7.0)

    # --- Panels (e) & (f): Operational Trajectories vs N=800 Competitor References ---
    op_specs = [
        (axes[1, 1], ed_rows, "(e) ED-Staff-24 OOS Trajectory", "lower center",
         [(ed_best_ext_hv, "#C85A32", "--", f"Best ext. $N=800$: {ed_best_ext_hv:.3f} (41% CVR)"),
          (ed_hom_hv, "#C48B28", ":", f"Hom-S-MOO $N=800$: {ed_hom_hv:.3f}")],
         (-0.04, 0.69), (6, 108)),
        (axes[1, 2], mg_rows, "(f) Microgrid-BESS-24 OOS Trajectory", "upper center",
         [(mg_best_ext_hv, "#B8789A", "--", f"Best ext. $N=800$: {mg_best_ext_hv:.4f} (74% CVR)")],
         (-0.0012, 0.0165), (42, 106)),
    ]
    for ax, rows_eng, title_str, leg_loc, refs, y1lim, y2lim in op_specs:
        _shade_stages(ax, show_labels=False)
        sub = sorted([r for r in rows_eng if r["method"] == "S-HetMOO" and int(r["budget"]) == 800], key=lambda r: int(r["evals"]))
        xs = [int(r["evals"]) for r in sub]
        hv = [float(r["oos_hv_strict_mean"]) for r in sub]
        hv_se = [float(r["oos_hv_strict_std"]) / np.sqrt(max(int(r["n_seeds"]), 1)) for r in sub]
        cvr = [100.0 * float(r["oos_cvr_strict_mean"]) for r in sub]
        complete = np.array([int(r["n_seeds"]) == 20 for r in sub])

        for rval, rcol, rls, rtxt in refs:
            ax.axhline(rval, color=rcol, linestyle=rls, linewidth=1.05, alpha=0.85, zorder=2)
        if title_str.startswith("(e)"):
            ax.text(200, ed_best_ext_hv + 0.018, refs[0][3], fontsize=6.4, color=refs[0][1], va="bottom",
                    bbox={"boxstyle": "square,pad=0.10", "facecolor": "white", "edgecolor": "none", "alpha": 0.88})
            ax.text(708, ed_hom_hv - 0.088, refs[1][3], fontsize=6.4, color="#9E6E14", va="top", ha="right",
                    bbox={"boxstyle": "square,pad=0.10", "facecolor": "white", "edgecolor": "none", "alpha": 0.88})
            ax.annotate("", xy=(640, ed_hom_hv), xytext=(640, ed_hom_hv - 0.078),
                        arrowprops={"arrowstyle": "->", "color": "#C48B28", "lw": 0.75})
        else:
            ax.text(440, mg_best_ext_hv - 0.00045, f"Best ext. $N=800$: {mg_best_ext_hv:.4f}",
                    fontsize=6.4, color="#8E3B63", va="top", ha="center",
                    bbox={"boxstyle": "square,pad=0.10", "facecolor": "white", "edgecolor": "none", "alpha": 0.90})

        l1 = ax.errorbar(xs, np.where(complete, hv, np.nan), yerr=hv_se, color="#0B3C5D", marker="o",
                         linewidth=2.05, markersize=4.3, capsize=1.8, label="Strict OOS HV", zorder=6)
        for idx in np.flatnonzero(~complete):
            ax.errorbar([xs[idx]], [hv[idx]], yerr=[hv_se[idx]], color="#0B3C5D", marker="o",
                        markerfacecolor="white", linestyle="none", capsize=1.8, markersize=4.4, zorder=7)
        ax.set_ylim(*y1lim)
        ax.set_ylabel("Strict OOS HV", color="#0B3C5D")
        ax.tick_params(axis="y", labelcolor="#0B3C5D")

        ax2 = ax.twinx()
        ax2.spines["top"].set_visible(False)
        ax2.grid(False)
        l2 = ax2.plot(xs, np.where(complete, cvr, np.nan), color="#C85A32", marker="^", linestyle="--",
                      linewidth=1.65, markersize=4.3, label="OOS CVR (%)", zorder=5)
        for idx in np.flatnonzero(~complete):
            ax2.plot([xs[idx]], [cvr[idx]], color="#C85A32", marker="^", markerfacecolor="white",
                     linestyle="none", markersize=4.4, zorder=6)
        ax2.set_ylim(*y2lim)
        ax2.set_ylabel("OOS CVR (%)", color="#C85A32")
        ax2.tick_params(axis="y", labelcolor="#C85A32")
        ax.set_xlabel("Optimization Evaluations $t$")
        ax.set_title(title_str, fontweight="bold", pad=6)
        ax.legend([l1, l2[0]], ["Strict OOS HV", "OOS CVR (%)"], loc=leg_loc, frameon=True, framealpha=0.93, fontsize=7.0)

    handles, labels = ax_a.get_legend_handles_labels()
    handles.extend([
        Line2D([0], [0], color="#444444", marker="o", markerfacecolor="white", linestyle="none", markersize=4.2, label="Partial cohort ($t=760$, $n<20$)"),
        Patch(facecolor="#E9F2FA", edgecolor="#B5CBE0", linewidth=0.6, label="Stage 3 confirmation ($t>720$)"),
    ])
    labels.extend(["Partial cohort ($t=760$, $n<20$)", "Stage 3 confirmation ($t>720$)"])
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, fontsize=7.9, columnspacing=1.2, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=[0, 0, 1, 0.90], h_pad=1.35, w_pad=2.1)
    _save_fig(fig, out_dir, "fig3_iterative_trajectories")


def make_fig4(abl_rows: list[dict], out_dir: Path):
    """Figure 4: Component ablation & hyperparameter sensitivity at N=500."""
    fig, axes = plt.subplots(1, 2, figsize=(10.3, 4.55), gridspec_kw={"width_ratios": [1.32, 1.0]})

    # --- Panel (a): Grouped Horizontal Ablation Bars ---
    ax0 = axes[0]
    abl_lut = {(r["problem"], r["variant"]): r for r in abl_rows if r["suite"] == "ablation"}
    groups = [
        ("HD-Nonlin-20", [
            ("Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0B3C5D"),
            ("NoRep-NoOCBA", "No adaptive/Stage-3 rep.", "#6F8CA6"),
            ("NoHet (Pooled-S-MOO)", "Hom-S-MOO (pooled)", "#C48B28"),
        ]),
        ("HD-Skewed-20", [
            ("Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0B3C5D"),
            ("NoTailCal (GaussPlugin)", "Gaussian quantile ($z_{0.95}$)", "#5B4B8A"),
            ("NoRep-NoOCBA", "No adaptive/Stage-3 rep.", "#6F8CA6"),
            ("NoHet (Pooled-S-MOO)", "Hom-S-MOO (pooled)", "#C48B28"),
        ]),
        ("HD-Spectral-30", [
            ("Full S-HetMOO (v2.3)", "Full S-HetMOO", "#0B3C5D"),
            ("NoHet (Pooled-S-MOO)", "Hom-S-MOO (pooled)", "#C48B28"),
            ("NoSpectralPrior (Box)", "Box basis only (no DCT)", "#C85A32"),
        ]),
    ]

    y_pos = []
    y_labels = []
    cur_y = 0.0
    group_spans = []
    bars_data = []
    for g_idx, (prob, items) in enumerate(groups):
        g_start = cur_y
        for vkey, vdisp, col in items:
            r = abl_lut[(prob, vkey)]
            hv = float(r["hv_pct_mean"])
            se = float(r["hv_pct_std"]) / np.sqrt(int(r["n_seeds"]))
            cvr = float(r["cvr_pct_mean"])
            bars_data.append((cur_y, hv, se, cvr, col, vkey == "Full S-HetMOO (v2.3)"))
            y_pos.append(cur_y)
            y_labels.append(f"{prob.replace('HD-', '')}: {vdisp}")
            cur_y += 1.0
        group_spans.append((g_start - 0.45, cur_y - 0.55, float(abl_lut[(prob, "Full S-HetMOO (v2.3)")]["hv_pct_mean"])))
        if g_idx < len(groups) - 1:
            ax0.axhline(cur_y - 0.15, color="#B8C2CC", linestyle=":", linewidth=0.9)
            cur_y += 0.65

    for y, hv, se, cvr, col, is_full in bars_data:
        ax0.barh(y, hv, xerr=se, height=0.68, color=col, edgecolor="#1F2933", linewidth=0.65,
                 alpha=0.96 if is_full else 0.84, capsize=2.0, error_kw={"elinewidth": 0.9, "ecolor": "#1F2933"}, zorder=4)
        txt = f"{hv:.1f}% (CVR {cvr:.1f}%)"
        ax0.text(hv + se + 1.3, y, txt, va="center", ha="left",
                 fontsize=7.6 if is_full else 7.3,
                 fontweight="bold" if is_full else "normal",
                 color="#0B3C5D" if is_full else "#2B2B2B")

    for y0, y1, ref_hv in group_spans:
        ax0.plot([ref_hv, ref_hv], [y0, y1], color="#0B3C5D", linestyle="--", linewidth=0.8, alpha=0.45, zorder=5)

    ax0.set_yticks(y_pos)
    ax0.set_yticklabels(y_labels, fontsize=7.9)
    ax0.invert_yaxis()
    ax0.set_xlim(0, 136)
    ax0.set_xticks([0, 20, 40, 60, 80, 100])
    ax0.set_xlabel("Mean Feasible HV Ratio (%) $\\pm$ 1 SE")
    ax0.set_title("(a) Component Ablation ($N=500$)", fontweight="bold", pad=6)
    ax0.grid(axis="y", visible=False)

    # --- Panel (b): Hyperparameter Sensitivity with Default ±1 SE Bands ---
    ax1 = axes[1]
    sens_lut = {(r["problem"], r["variant"]): r for r in abl_rows if r["suite"] == "sensitivity"}
    s_order = [
        ("Default (r0=3, 19/69/12, g=0.72)", "Default ($r_0=3$, 17/73/10)"),
        ("Stage1 r0=2 (2 reps/anchor)", "Initial reps $r_0=2$"),
        ("Stage1 r0=4 (4 reps/anchor)", "Initial reps $r_0=4$"),
        ("Split 15/75/10", "Stage split 15/75/10"),
        ("Split 24/64/12", "Stage split 24/64/12"),
        ("Term gamma=0.65", r"Threshold $\gamma_{\mathrm{term}}=0.65$"),
        ("Term gamma=0.80", r"Threshold $\gamma_{\mathrm{term}}=0.80$"),
    ]
    ys = np.arange(len(s_order), dtype=float)
    for prob, col, mk, yoff in (("HD-Sparse-50", "#0B3C5D", "o", -0.14), ("HD-Nonlin-20", "#1F8A70", "s", 0.14)):
        drow = sens_lut[(prob, s_order[0][0])]
        dm = float(drow["hv_pct_mean"])
        dse = float(drow["hv_pct_std"]) / np.sqrt(int(drow["n_seeds"]))
        ax1.axvspan(dm - dse, dm + dse, color=col, alpha=0.10, zorder=1)
        ax1.axvline(dm, color=col, linestyle=":", linewidth=0.9, alpha=0.65, zorder=2)

        ms = [float(sens_lut[(prob, vk)]["hv_pct_mean"]) for vk, _ in s_order]
        ses = [float(sens_lut[(prob, vk)]["hv_pct_std"]) / np.sqrt(int(sens_lut[(prob, vk)]["n_seeds"])) for vk, _ in s_order]
        ax1.errorbar(ms, ys + yoff, xerr=ses, fmt=mk, color=col, markersize=5.2, capsize=2.4,
                     elinewidth=1.2, markeredgecolor="white", markeredgewidth=0.6, label=prob, zorder=6)

    ax1.set_yticks(ys)
    ax1.set_yticklabels([lbl for _, lbl in s_order], fontsize=7.9)
    ax1.set_ylim(-0.65, len(s_order) + 0.35)
    ax1.invert_yaxis()
    ax1.set_xlim(88.6, 97.2)
    ax1.set_xlabel("Feasible HV Ratio (%) $\\pm$ 1 SE")
    ax1.set_title("(b) Hyperparameter Sensitivity ($N=500$)", fontweight="bold", pad=6)
    ax1.legend(loc="lower center", ncol=2, frameon=True, framealpha=0.95, fontsize=7.6)

    fig.tight_layout(w_pad=1.6)
    _save_fig(fig, out_dir, "fig4_ablation_sensitivity")


def make_fig_operational(records, xlabel_f1, ylabel_f2, out_dir: Path, stem: str, rel_xlim, frontier_xlim=None, hv_ref_x=None, show_inset=False):
    """Figures 5 & 6: Pooled strictly feasible OOS Pareto plans and plan-level reliability CDF (N=800)."""
    sub = [r for r in records if int(r["budget"]) == 800 and r["method"] != EXCLUDED_METHOD]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.45))
    inset = axes[1].inset_axes([0.11, 0.44, 0.49, 0.49]) if show_inset else None
    method_summary = {}

    # Shade feasible >= 95% reliability target region in Panel (b)
    axes[1].axvspan(95.0, rel_xlim[1], color="#EEF5FA", alpha=0.68, zorder=0)
    if inset is not None:
        inset.axvspan(95.0, 100.3, color="#EEF5FA", alpha=0.68, zorder=0)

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
        st = _method_style(m)
        n_nd = 0
        if feas_pts:
            F_all = np.vstack(feas_pts)
            F_nd = F_all[pareto_nondominated_mask(F_all)]
            n_nd = len(F_nd)
            F_nd = F_nd[np.argsort(F_nd[:, 0])]
            axes[0].plot(
                F_nd[:, 0], F_nd[:, 1],
                color=st["color"], marker=st["marker"], linestyle=st["linestyle"],
                markersize=st["markersize"], linewidth=st["linewidth"],
                markerfacecolor=st["markerfacecolor"], markeredgecolor=st["markeredgecolor"],
                markeredgewidth=st["markeredgewidth"], alpha=st["alpha"], zorder=st["zorder"],
            )
        rel = np.sort(100.0 * (1.0 - np.asarray(all_viols)))
        ecdf = np.arange(1, len(rel) + 1) / float(len(rel))
        axes[1].step(rel, ecdf, where="post", color=st["color"], linestyle=st["linestyle"],
                     linewidth=st["linewidth"], alpha=st["alpha"], zorder=st["zorder"])
        if inset is not None:
            inset.step(rel, ecdf, where="post", color=st["color"], linestyle=st["linestyle"],
                       linewidth=1.7 if m == "S-HetMOO" else 0.95, alpha=st["alpha"], zorder=st["zorder"])
        outside = int(np.sum((rel < rel_xlim[0]) | (rel > rel_xlim[1])))
        if outside:
            raise ValueError(f"Main CDF axis excludes {outside} observations for {m} (min={rel[0]:.2f})")
        method_summary[m] = {
            "n_runs": len(m_runs), "n_distinct_seeds": len({r["seed"] for r in m_runs}),
            "n_plans": len(rel), "n_strictly_feasible_plans": sum(v <= 0.05 + 1e-9 for v in all_viols),
            "n_pooled_nondominated_plans": n_nd, "min_reliability_pct": float(rel[0]),
            "max_reliability_pct": float(rel[-1]), "n_outside_main_axis": outside,
        }

    if hv_ref_x is not None:
        axes[0].axvline(hv_ref_x, color="#888888", linestyle=":", linewidth=0.95)
    if frontier_xlim is not None:
        axes[0].set_xlim(*frontier_xlim)
    axes[0].text(
        0.97, 0.96, "Better (lower both) $\\swarrow$",
        transform=axes[0].transAxes, ha="right", va="top", fontsize=7.4, style="italic", color="#0B3C5D",
        bbox={"boxstyle": "round,pad=0.24", "facecolor": "white", "edgecolor": "#C6D1DE", "linewidth": 0.6, "alpha": 0.92},
    )
    axes[0].set_xlabel(xlabel_f1)
    axes[0].set_ylabel(ylabel_f2)
    axes[0].set_title("(a) Pooled Strictly Feasible OOS Plans ($N=800$)", fontweight="bold", pad=6)

    axes[1].axvline(95.0, color="#A8201A", linestyle="--", linewidth=1.25, zorder=2)
    axes[1].text(95.35, 0.025, "95% target", fontsize=7.1, color="#A8201A", ha="left", va="bottom",
                 bbox={"boxstyle": "square,pad=0.10", "facecolor": "#EEF5FA", "edgecolor": "none", "alpha": 0.85})
    axes[1].text(
        0.04, 0.04 if show_inset else 0.95,
        "More reliable $\\rightarrow$" if show_inset else "More reliable $\\rightarrow$\n(lower CDF = safer)",
        transform=axes[1].transAxes, ha="left", va="bottom" if show_inset else "top",
        fontsize=7.3, style="italic", color="#0B3C5D",
        bbox={"boxstyle": "round,pad=0.22", "facecolor": "white", "edgecolor": "#C6D1DE", "linewidth": 0.6, "alpha": 0.92},
    )
    axes[1].set_xlim(*rel_xlim)
    axes[1].set_ylim(-0.02, 1.03)
    axes[1].set_xlabel(r"Out-of-Sample Plan Reliability $100(1 - \hat{p}_{\mathrm{OOS}}(x))$ (%)")
    axes[1].set_ylabel("Empirical CDF Across Recommended Plans")
    axes[1].set_title("(b) Plan-Level OOS Reliability CDF ($N=800$)", fontweight="bold", pad=6)

    if inset is not None:
        inset.axvline(95.0, color="#A8201A", linestyle="--", linewidth=0.95)
        inset.set_xlim(90.0, 100.3)
        inset.set_ylim(0.0, 1.02)
        inset.set_xticks([90, 95, 100])
        inset.tick_params(labelsize=6.8)
        inset.set_title("90\u2013100% detail", fontsize=7.2, pad=2)
        inset.patch.set_alpha(0.97)

    extra = [(Line2D([0], [0], color="#A8201A", linestyle="--", linewidth=1.25), r"95% Target ($1-\alpha$)")]
    _build_two_tier_legend(
        fig,
        methods_internal=["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO"],
        methods_ext=EXT5,
        extra_handles=extra,
        y_anchor=1.045,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.86], w_pad=1.7)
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
    gamma_rows = read_csv(res / "results_ed24_v23_20seeds/ed24_gamma_sweep_summary.csv")
    alloc_rows = read_csv(res / "publication_details/shetmoo_saved_allocation.csv")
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
        "ec_trace.tex": build_ec_trace(res, audit),
        "ec_engineering.tex": build_ec_engineering(eng),
        "ec_threshold.tex": build_ec_threshold(gamma_rows),
        "ec_components.tex": build_ec_components(abl_rows),
        "ec_allocation.tex": build_ec_allocation(alloc_rows),
        "ec_costs.tex": build_ec_costs(cost_rows),
        "ec_trace_validation_cost.tex": build_ec_trace_validation_cost(audit),
        "ec_sensitivity_pilot_exclusion.tex": sens_tex,
    }
    for fn, content in tables_out.items():
        (tdir / fn).write_text(content, encoding="utf-8")

    # Regenerate ALL 6 figures deterministically from frozen summaries
    make_fig1(p4_lut_int, fdir)
    make_fig2(p4_lut_int, fdir)
    make_fig3(res, audit, p4_lut_int, eng, fdir)
    make_fig4(abl_rows, fdir)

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
            f3["partial_cohort_t760_n"] = {DISPLAY_PROB.get(k, k): v for k, v in f3["partial_cohort_t760_n"].items()}
        if "nonempty_feasible_gd_igd_subset" in f3:
            f3["nonempty_feasible_gd_igd_subset"] = {k.replace("Het-RZDT", "Het-ZDT"): v for k, v in f3["nonempty_feasible_gd_igd_subset"].items()}
    cov["reported_distinct_source_runs"] = 6280
    cov.pop("excluded_unpublished_comparator_runs", None)
    cov["ed24"] = ed_sum
    cov["microgrid24"] = mg_sum
    cov_path.write_text(json.dumps(cov, indent=2) + "\n", encoding="utf-8")

    with (args.cluster_out / "sensitivity_n800_5ext_compact.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sens_compact[0].keys()))
        w.writeheader()
        w.writerows(sens_compact)

    tan_eng_calls = sum(int(r["total_physical_evals_total"]) for r in cost_rows if r["method"] == EXCLUDED_METHOD)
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
        "figures": 6,
        "tables": sorted(tables_out),
        "dep_calls": dep_calls,
        "total_calls": dep_calls + trace_calls,
        "holm_shifts": holm_audit["n_state_shifts"],
        "max_old_family_discrepancy": holm_audit["max_old_family_discrepancy"],
    }, indent=2))


if __name__ == "__main__":
    main()
