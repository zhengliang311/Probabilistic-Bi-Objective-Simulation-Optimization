"""Generate publication-grade *Operations Research* Main & EC LaTeX tables for OR-v10.

Upgrades over OR-v9:
  - Main Table 2 (`main_synthetic.tex`) restores MORBO-c (all 9 methods), adds readable
    benchmark names + 10-problem mean row, bolds best HV per row, and marks two-sided
    Wilcoxon-Holm significance (p < 0.05) relative to S-HetMOO.
  - Main Table 3 (`main_ablation.tex`) & Table 4 (`main_engineering.tex`) add bolding,
    Holm markers, and unified publication terminology (Hom-S-MOO, Unrep-HetMOO,
    Gaussian quantile) matching Figures 1-6.
  - EC Tables include GD alongside IGD, fix Microgrid-BESS-24 naming, scrub all internal
    variant slugs, and add NEW `ec_trace.tex` summarizing iterative HV/GD/IGD/CVR
    convergence checkpoints across all 10 synthetic and 2 operational problems.
"""

from __future__ import annotations

import argparse
import csv
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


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
SHORT_PROB_NAMES = {
    "Het-RZDT1": "Het-RZDT1",
    "Het-RZDT2": "Het-RZDT2",
    "Het-RZDT5-Smooth": "Het-RZDT5",
    "HD-Sparse-20": "HD-Sparse-20",
    "HD-Sparse-50": "HD-Sparse-50",
    "HD-Nonlin-20": "HD-Nonlin-20",
    "HD-Spectral-30": "HD-Spectral-30",
    "HD-Spectral-30-Permuted": "HD-Spec-Perm",
    "HD-Skewed-20": "HD-Skewed-20",
    "Homo-Null-20": "Homo-Null-20",
}
SYNTHETIC_METHODS = [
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
ENGINEERING_METHODS = [
    "S-HetMOO",
    "Pooled-S-MOO",
    "GaussPlugin-S-HetMOO",
    "R1-ZeroRep-S-HetMOO",
    "SAASBO-cMOO",
    "BoTorch-qLogNEHVI",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed",
    "MORBO-c",
]
LABELS = {
    "S-HetMOO": r"\texttt{S-HetMOO}",
    "Pooled-S-MOO": r"\texttt{Hom-S-MOO}",
    "R1-ZeroRep-S-HetMOO": r"\texttt{Unrep-HetMOO}",
    "GaussPlugin-S-HetMOO": r"\texttt{S-HetMOO} (Gauss.)",
    "BoTorch-qLogNEHVI": r"\texttt{BoTorch-qLogNEHVI}",
    "SAASBO-cMOO": r"\texttt{SAASBO-cMOO}",
    "MORBO-c": r"\texttt{MORBO-c}",
    "hetGP-cParEGO": r"\texttt{hetGP-cParEGO}",
    "SK-MOO-MOCBA": r"\texttt{SK-EHVI-Rep}",
    "Tan-GPR-KG-Fixed": r"\texttt{POSLS-KG (VEPM)}",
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
    "Tan-GPR-KG-Fixed": "POSLS",
}
CASES = [
    ("ed24", "ED-Staff-24", "results_ed24_v23_20seeds", "ed24", 500, 4),
    ("microgrid24", "Microgrid-BESS-24", "results_microgrid24_caiso2024_20seeds", "microgrid24", 800, 4),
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


def read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def index_rows(rows, fields):
    indexed = {}
    for row in rows:
        key = tuple(str(row[field]) for field in fields)
        if key in indexed:
            raise ValueError(f"Duplicate summary key: {key}")
        indexed[key] = row
    return indexed


def fmt_half_up(value, digits=2, scale=1.0) -> str:
    if value is None or value == "":
        return "--"
    d = Decimal(str(scale * float(value)))
    q = Decimal("1") if digits == 0 else Decimal("1." + "0" * digits)
    return str(d.quantize(q, rounding=ROUND_HALF_UP))


def mean_sd(row, mean_key, sd_key, digits=2, scale=1.0, bold=False) -> str:
    a = fmt_half_up(row.get(mean_key), digits, scale)
    b = fmt_half_up(row.get(sd_key), digits, scale)
    if a == "--" or b == "--":
        return "--"
    return rf"\textbf{{{a}}}$\pm${b}" if bold else rf"${a}\pm{b}$"


def with_denominator(value, recorded, total):
    return value + (rf" ($n={recorded}$)" if int(recorded) != int(total) else "")


def recorded_stat(row, field, *, sd=False, digits=1):
    value = (
        mean_sd(row, field + "_mean", field + "_sd", digits)
        if sd
        else fmt_half_up(row.get(field + "_mean"), digits)
    )
    return with_denominator(value, row[field + "_n_recorded"], row["n_runs"])


def problem_label(problem):
    return f"P{PROBLEMS.index(problem) + 1}" if problem in PROBLEMS else problem


def holm_marker(test_row) -> str:
    if not test_row:
        return ""
    p = float(test_row["holm_p"])
    diff = float(test_row["hv_diff_mean"])
    if p < 0.05:
        return r"$^\star$" if diff > 0 else r"$^\dagger$"
    return ""


def table(caption, label, columns, headers, rows, *, long=False, note="", font=r"\scriptsize", tabcolsep="2.5pt", fit_width=False):
    body = []
    for row in rows:
        if row == "__MIDRULE__":
            body.append(r"\midrule")
        else:
            body.append(" & ".join(map(str, row)) + r" \\")
    if long:
        lines = [
            rf"\begingroup{font}\singlespacing\renewcommand{{\arraystretch}}{{0.92}}",
            rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
            rf"\begin{{longtable}}{{{columns}}}",
            rf"\caption{{{caption}}}\label{{{label}}}\\",
            r"\toprule",
            *headers,
            r"\midrule\endfirsthead",
            r"\toprule",
            *headers,
            r"\midrule\endhead",
            r"\bottomrule\endfoot",
            *body,
            r"\end{longtable}",
        ]
        if note:
            lines.append(r"\noindent " + note + r"\par\medskip")
        return "\n".join([*lines, r"\endgroup", ""])
    tab_open = [r"\resizebox{\textwidth}{!}{%", rf"\begin{{tabular}}{{{columns}}}"] if fit_width else [rf"\begin{{tabular}}{{{columns}}}"]
    tab_close = [r"\end{tabular}}"] if fit_width else [r"\end{tabular}"]
    lines = [
        rf"\begin{{table}}[tbp]\centering{font}\singlespacing",
        rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
        rf"\caption{{{caption}}}\label{{{label}}}",
        *tab_open,
        r"\toprule",
        *headers,
        r"\midrule",
        *body,
        r"\bottomrule",
        *tab_close,
    ]
    if note:
        lines.append(r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize " + note + r"\end{minipage}")
    return "\n".join([*lines, r"\end{table}", ""])


def main_synthetic(summary, p4_tests):
    cols = [m for m in SYNTHETIC_METHODS if (PROBLEMS[0], "800", m) in summary]
    hdrs = [SHORT_COL_HDR[m] for m in cols]
    rows = []
    for p in PROBLEMS:
        best_hv = max(float(summary[(p, "800", m)]["hv_ratio_mean"]) for m in cols)
        cells = [rf"{problem_label(p)}: \texttt{{{SHORT_PROB_NAMES[p]}}}"]
        for m in cols:
            r = summary[(p, "800", m)]
            hv_val = float(r["hv_ratio_mean"])
            hv_s = fmt_half_up(hv_val, 1, 100.0)
            cvr_s = fmt_half_up(r["cvr_mean"], 1, 100.0)
            mark = "" if m == "S-HetMOO" else holm_marker(p4_tests.get((p, "800", m)))
            if hv_val >= best_hv - 1e-4:
                cells.append(rf"\textbf{{{hv_s}}}{mark} ({cvr_s})")
            else:
                cells.append(rf"{hv_s}{mark} ({cvr_s})")
        rows.append(cells)

    rows.append("__MIDRULE__")
    mean_hvs = {m: sum(float(summary[(p, "800", m)]["hv_ratio_mean"]) for p in PROBLEMS) / len(PROBLEMS) for m in cols}
    mean_cvrs = {m: sum(float(summary[(p, "800", m)]["cvr_mean"]) for p in PROBLEMS) / len(PROBLEMS) for m in cols}
    best_mean_hv = max(mean_hvs.values())
    best_mean_cvr = min(mean_cvrs.values())
    mean_cells = [r"\textbf{10-Prob.\ Mean}"]
    for m in cols:
        hs = fmt_half_up(mean_hvs[m], 2, 100.0)
        cs = fmt_half_up(mean_cvrs[m], 2, 100.0)
        h_part = rf"\textbf{{{hs}}}" if mean_hvs[m] >= best_mean_hv - 1e-5 else hs
        c_part = rf"\textbf{{{cs}}}" if mean_cvrs[m] <= best_mean_cvr + 1e-5 else cs
        mean_cells.append(rf"{h_part} ({c_part})")
    rows.append(mean_cells)

    headers = ["Benchmark & " + " & ".join(hdrs) + r" \\"]
    return table(
        r"Mean feasible hypervolume ratio (\%) and infeasible recommendation rate CVR (\%, in parentheses) across all ten synthetic benchmarks and all nine policies at $N=800$ (20 paired macroreplications).",
        "tab:main_synthetic",
        "@{}l" + "r" * len(cols) + "@{}",
        headers,
        rows,
        font=r"\scriptsize",
        tabcolsep="2.2pt",
        fit_width=True,
        note=(
            r"\textbf{Bold} indicates the highest feasible HV in each row (and lowest mean CVR in the summary row). "
            r"Superscript $^\star$ ($^\dagger$) denotes a statistically significant feasible-HV advantage for \texttt{S-HetMOO} (for the comparator) under two-sided paired Wilcoxon tests with Holm adjustment at level $0.05$. "
            r"Complete $N\in\{300,500,800\}$ means $\pm$ SD, GD, IGD, $\log\sigma_3^2$ RMSE, and adjusted $p$-values appear in EC Appendix~C."
        ),
    )


def main_ablation(abl_rows):
    selected = [r for r in abl_rows if r["suite"] == "ablation"]
    selected.sort(key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])))
    best_by_prob = {}
    for r in selected:
        p = r["problem"]
        v = float(r["hv_pct_mean"])
        best_by_prob[p] = max(best_by_prob.get(p, -1e9), v)
    cells = []
    prev_p = None
    for r in selected:
        p = r["problem"]
        if prev_p is not None and p != prev_p:
            cells.append("__MIDRULE__")
        prev_p = p
        is_best = float(r["hv_pct_mean"]) >= best_by_prob[p] - 1e-4
        cells.append([
            rf"{problem_label(p)}: \texttt{{{SHORT_PROB_NAMES[p]}}}",
            VARIANTS[r["variant"]],
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2, bold=is_best),
            fmt_half_up(r["cvr_pct_mean"], 2),
            fmt_half_up(r["logvar3_rmse_mean"], 3),
            fmt_half_up(r["cal_q_mean"], 3),
        ])
    return table(
        "Component ablation study at $N=500$ across nonlinear, right-skewed, and ordered spectral benchmarks (20 paired macroreplications).",
        "tab:main_ablation",
        "llrrrr",
        [r"Benchmark & Variant & Feasible HV (\%) & CVR (\%) & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        cells,
        font=r"\footnotesize",
        tabcolsep="3.0pt",
        note=r"\textbf{Bold} indicates the highest feasible HV within each benchmark. Full 24-configuration hyperparameter sensitivity ($r_0\in\{2,3,4\}$, stage splits, $\gamma_{\mathrm{term}}$) appears in EC Appendix~C.",
    )


def main_engineering(engineering, eng_tests):
    present = [m for m in ENGINEERING_METHODS if ("500", m) in engineering["ed24"]]
    best_hv = {}
    best_cvr = {}
    for task in ("ed24", "microgrid24"):
        for b in ("500", "800"):
            best_hv[(task, b)] = max(float(engineering[task][(b, m)]["oos_hv_strict_mean"]) for m in present)
            best_cvr[(task, b)] = min(float(engineering[task][(b, m)]["oos_cvr_strict_mean"]) for m in present)

    rows = []
    for method in present:
        row = [LABELS[method]]
        for task in ("ed24", "microgrid24"):
            for b in ("500", "800"):
                r = engineering[task][(b, method)]
                hv_v = float(r["oos_hv_strict_mean"])
                cvr_v = float(r["oos_cvr_strict_mean"])
                mark = "" if method == "S-HetMOO" else holm_marker(eng_tests[task].get((b, method)))
                hv_cell = mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4, bold=(hv_v >= best_hv[(task, b)] - 1e-6)) + mark
                cvr_s = fmt_half_up(cvr_v, 1, 100.0)
                cvr_cell = rf"\textbf{{{cvr_s}}}" if cvr_v <= best_cvr[(task, b)] + 1e-5 else cvr_s
                row.extend([hv_cell, cvr_cell])
        rows.append(row)

    headers = [
        r"& \multicolumn{4}{c}{\texttt{ED-Staff-24} ($M_t/G/s_t$ DES)} & \multicolumn{4}{c}{\texttt{Microgrid-BESS-24} (CAISO-Driven)} \\",
        r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
        r"Method & HV ($N=500$) & CVR & HV ($N=800$) & CVR & HV ($N=500$) & CVR & HV ($N=800$) & CVR \\",
    ]
    return table(
        r"Out-of-sample operational performance under the strict $5\%$ physical violation criterion ($1{,}000$ independent scenarios per recommended plan, 20 paired macroreplications).",
        "tab:operational_quality",
        "@{}lrrrrrrrr@{}",
        headers,
        rows,
        font=r"\scriptsize",
        tabcolsep="1.8pt",
        note=(
            r"\textbf{Bold} indicates highest strict feasible HV (mean $\pm$ SD over plans with $\hat{p}_{\mathrm{OOS}}(x)\le 0.05$) and lowest CVR (\%) per budget. "
            r"Superscript $^\star$ ($^\dagger$) marks two-sided paired Wilcoxon--Holm significance ($p<0.05$) in favor of \texttt{S-HetMOO} (the comparator). "
            r"Complete $N=300$, $6.5\%$ tolerance sensitivity, and $1{,}000|\widehat{\mathcal{P}}|$ validation cost tables appear in EC Appendix~C."
        ),
    )


def ec_synthetic(summary, details):
    legend = "; ".join(f"P{i+1}: {p}" for i, p in enumerate(PROBLEMS)) + "."
    blocks = [r"\noindent " + legend + "\n"]
    methods_present = [m for m in SYNTHETIC_METHODS if (PROBLEMS[0], "800", m) in summary]
    for budget in (300, 500, 800):
        rows = []
        for problem in PROBLEMS:
            for method in methods_present:
                key = (problem, str(budget), method)
                r, d = summary[key], details[key]
                gd_str = fmt_half_up(r.get("gd_mean"), 4) if r.get("gd_mean") not in (None, "") else "--"
                rows.append([
                    problem_label(problem),
                    LABELS[method],
                    mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0),
                    gd_str,
                    with_denominator(fmt_half_up(r["igd_mean"], 4), d["igd_n_recorded"], d["n_runs"]),
                    fmt_half_up(r["cvr_mean"], 1, 100.0),
                    recorded_stat(d, "max_viol", digits=4),
                    recorded_stat(d, "n_rec", sd=True),
                    fmt_half_up(r["logvar3_rmse_mean"], 3),
                    fmt_half_up(r["wall_sec"], 1),
                ])
        blocks.append(table(
            f"Complete synthetic comparison at $N={budget}$ (20 paired macroreplications per cell).",
            f"ec:tab:synthetic{budget}",
            "llrrrrrrrr",
            [r"Prob. & Method & HV (\%) & GD & IGD & CVR (\%) & Margin & $|\widehat{\mathcal{P}}|$ & RMSE & Time (s) \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.0pt",
            note=r"HV and set size $|\widehat{\mathcal{P}}|$ are mean $\pm$ SD; GD and IGD are conditional on nonempty feasible return sets (denominator shown when $<20$; GD is logged for \texttt{S-HetMOO} and internal variants).",
        ))
    return "\n".join(blocks)


def pair_cell(row, scale=1.0, digits=4):
    val = scale * float(row["hv_diff_mean"])
    sign = "+" if val >= 0 else "-"
    delta = sign + fmt_half_up(abs(val), digits, 1.0)
    p = float(row["holm_p"])
    ptext = r"<10^{-5}" if p == 0 else (f"{p:.4f}" if p < 0.001 else f"{p:.3f}")
    if ptext == "0.0000":
        ptext = r"<10^{-4}"
    return rf"\shortstack{{${delta}$\\${ptext}$}}"


def ec_comparisons(root: Path):
    tests = json.loads((root / "results_phase4_20seeds/phase4_wilcoxon_holm.json").read_text(encoding="utf-8"))
    index = index_rows(tests, ("problem", "budget", "vs_method"))
    blocks = []
    for budget in (300, 500, 800):
        others = [m for m in SYNTHETIC_METHODS[1:] if (PROBLEMS[0], str(budget), m) in index]
        rows = [[problem_label(p)] + [pair_cell(index[(p, str(budget), m)], 100.0, 2) for m in others] for p in PROBLEMS]
        blocks.append(table(
            f"Paired feasible-HV differences (\\texttt{{S-HetMOO}} minus comparator, percentage points) and Holm-adjusted Wilcoxon $p$-values at $N={budget}$.",
            f"ec:tab:paired{budget}",
            "l" + "r" * len(others),
            ["Prob. & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.2pt",
        ))
    for task, name, directory, stem, _, digits in CASES:
        tests = json.loads((root / directory / (stem + "_wilcoxon_holm.json")).read_text(encoding="utf-8"))
        index = index_rows([r for r in tests if r.get("anchor", "S-HetMOO") == "S-HetMOO"], ("budget", "vs_method"))
        others = [m for m in ENGINEERING_METHODS[1:] if ("500", m) in index]
        rows = [[budget] + [pair_cell(index[(str(budget), m)], 1.0, digits) for m in others] for budget in (300, 500, 800)]
        blocks.append(table(
            f"Paired strict-criterion feasible-HV differences and Holm-adjusted Wilcoxon $p$-values on \\texttt{{{name}}}.",
            f"ec:tab:paired_{task}",
            "l" + "r" * len(others),
            ["$N$ & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.2pt",
        ))
    return "\n".join(blocks)


def ec_components(rows):
    blocks = []
    for suite, title in (("sensitivity", "Hyperparameter sensitivity"), ("ablation", "Component ablations")):
        selected = sorted(
            (r for r in rows if r["suite"] == suite),
            key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])),
        )
        cells = [
            [
                problem_label(r["problem"]),
                VARIANTS[r["variant"]],
                mean_sd(r, "hv_pct_mean", "hv_pct_std", 2),
                fmt_half_up(r["cvr_pct_mean"], 2),
                fmt_half_up(r["max_viol_mean"], 4),
                fmt_half_up(r["logvar3_rmse_mean"], 3),
                fmt_half_up(r["cal_q_mean"], 3),
            ]
            for r in selected
        ]
        blocks.append(table(
            f"{title} at $N=500$ (20 paired macroreplications per configuration).",
            f"ec:tab:{suite}",
            "lp{4.6cm}rrrrr",
            [r"Prob. & Configuration & HV (\%) & CVR (\%) & Margin & RMSE & $\hat{q}_{1-\alpha}$ \\"],
            cells,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.6pt",
        ))
    return "\n".join(blocks)


def ec_engineering(engineering):
    blocks = []
    for task, name, _, _, _, digits in CASES:
        rows = []
        for budget in (300, 500, 800):
            for method in ENGINEERING_METHODS:
                if (str(budget), method) not in engineering[task]:
                    continue
                r = engineering[task][(str(budget), method)]
                rows.append([
                    budget,
                    LABELS[method],
                    mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", digits),
                    fmt_half_up(r["oos_cvr_strict_mean"], 1, 100.0),
                    fmt_half_up(r["all_rec_feasible_strict_rate"], 1, 100.0),
                    mean_sd(r, "oos_hv_tol_mean", "oos_hv_tol_std", digits),
                    fmt_half_up(r["oos_cvr_tol_mean"], 1, 100.0),
                    fmt_half_up(r["mean_run_max_viol_prob"], 2, 100.0),
                    fmt_half_up(r["worst_run_max_viol_prob"], 2, 100.0),
                ])
        blocks.append(table(
            f"Complete \\texttt{{{name}}} out-of-sample evaluation across $N\\in\\{{300,500,800\\}}$.",
            f"ec:tab:{task}",
            "llrrrrrrr",
            [r"$N$ & Method & HV$_{5\%}$ & CVR$_{5\%}$ & All Feas. & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & Mean $p_{\max}^{(s)}$ & Worst $p_{\max}^{(s)}$ \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="1.9pt",
        ))
    return "\n".join(blocks)


def ec_threshold(rows):
    cells = [
        [
            fmt_half_up(r["gamma_term"], 2),
            mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            fmt_half_up(r["oos_cvr_strict_mean"], 1, 100.0),
            fmt_half_up(r["oos_hv_tol_mean"], 4),
            fmt_half_up(r["oos_cvr_tol_mean"], 1, 100.0),
            fmt_half_up(r["all_rec_feasible_strict_rate"], 1, 100.0),
            fmt_half_up(r["n_rec_mean"], 1),
            fmt_half_up(r["worst_run_max_viol_prob"], 2, 100.0),
        ]
        for r in sorted(rows, key=lambda r: float(r["gamma_term"]))
    ]
    return table(
        r"\texttt{ED-Staff-24} terminal-threshold risk-frontier sensitivity at $N=500$ (20 paired macroreplications).",
        "ec:tab:threshold",
        "rrrrrrrr",
        [r"$\gamma_{\mathrm{term}}$ & HV$_{5\%}$ & CVR$_{5\%}$ & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & All Feas. & $|\widehat{\mathcal{P}}|$ & Worst $p_{\max}^{(s)}$ \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="2.8pt",
    )


def ec_allocations(rows):
    order = {"phase4": 0, "ed24": 1, "microgrid24": 2}
    rows = sorted(
        rows,
        key=lambda r: (
            order[r["task_type"]],
            PROBLEMS.index(r["problem"]) if r["problem"] in PROBLEMS else 0,
            int(r["budget"]),
        ),
    )
    cells = [
        [
            problem_label(r["problem"])
            if r["task_type"] == "phase4"
            else (r"\texttt{ED-Staff-24}" if r["task_type"] == "ed24" else r"\texttt{Microgrid-BESS-24}"),
            r["budget"],
            recorded_stat(r, "s2_new", sd=True),
            recorded_stat(r, "s2_rep", sd=True),
            recorded_stat(r, "s3_ocba", sd=True),
        ]
        for r in rows
    ]
    return table(
        r"Observed Stage-2 exploration, Stage-2 adaptive replication, and Stage-3 confirmation counts for \texttt{S-HetMOO} (Stage-1 initialization uses $51$, $85$, and $110$ evaluations at $N=300,500,800$).",
        "ec:tab:allocation",
        "llrrr",
        [r"Problem & $N$ & Stage-2 New & Stage-2 Replicate & Stage-3 Confirm \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="3.5pt",
    )


def ec_costs(rows):
    rows = sorted(
        rows,
        key=lambda r: (
            r["task_type"],
            int(r["budget"]),
            ENGINEERING_METHODS.index(r["method"]) if r["method"] in ENGINEERING_METHODS else 99,
            r["gamma_term"],
        ),
    )
    cells = []
    for r in rows:
        method = LABELS.get(r["method"], r["method"]) + (
            rf" ($\gamma={r['gamma_term']}$)" if r["gamma_term"] else ""
        )
        cells.append([
            r"\texttt{Microgrid-BESS-24}" if r["task_type"] == "microgrid24" else r"\texttt{ED-Staff-24}",
            r["budget"],
            method,
            recorded_stat(r, "n_rec", sd=True),
            recorded_stat(r, "optimization_evals", digits=0),
            recorded_stat(r, "oos_evals", digits=0),
            recorded_stat(r, "total_physical_evals", digits=0),
            recorded_stat(r, "optimization_wall_sec", digits=1),
            recorded_stat(r, "oos_wall_sec", digits=1),
        ])
    return table(
        r"Optimization budget $N$ versus independent out-of-sample evaluation cost $1{,}000|\widehat{\mathcal{P}}|$ across operational experiments.",
        "ec:tab:cost",
        "llp{2.9cm}rrrrrr",
        [r"Case & $N$ & Method & $|\widehat{\mathcal{P}}|$ & Opt.\ $N$ & OOS $10^3|\widehat{\mathcal{P}}|$ & Total Calls & Opt.\ (s) & OOS (s) \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="1.8pt",
    )


def ec_trace(root: Path) -> str:
    blocks = []
    p4_t = root / "results_phase4_20seeds/phase4_trace_summary.csv"
    if p4_t.is_file():
        trows = [
            r for r in read_csv(p4_t)
            if r["method"] == "S-HetMOO" and int(r["budget"]) == 800
        ]
        trows.sort(key=lambda r: (PROBLEMS.index(r["problem"]), int(r["evals"])))
        cells = [
            [
                problem_label(r["problem"]),
                r["evals"],
                r["stage"],
                mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100.0),
                fmt_half_up(r.get("gd_mean"), 4),
                fmt_half_up(r.get("igd_mean"), 4),
                fmt_half_up(r["cvr_mean"], 2, 100.0),
                fmt_half_up(r.get("rho3_mean"), 3),
            ]
            for r in trows
        ]
        blocks.append(table(
            r"Iterative convergence trajectory of \texttt{S-HetMOO} at $N=800$ across all ten synthetic benchmarks (20 paired macroreplications; zero-leakage read-only snapshots).",
            "ec:tab:trace_synth",
            "lrlrrrrr",
            [r"Prob. & Evals & Stage & HV (\%) & GD & IGD & CVR (\%) & $\hat{\rho}_3$ \\"],
            cells,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.8pt",
        ))
    eng_cells = []
    for cname, path in (
        (r"\texttt{ED-Staff-24}", root / "results_ed24_v23_20seeds/ed24_trace_summary.csv"),
        (r"\texttt{Microgrid-BESS-24}", root / "results_microgrid24_caiso2024_20seeds/microgrid24_trace_summary.csv"),
    ):
        if not path.is_file():
            continue
        erows = [r for r in read_csv(path) if r["method"] == "S-HetMOO" and int(r["budget"]) == 800]
        erows.sort(key=lambda r: int(r["evals"]))
        for r in erows:
            eng_cells.append([
                cname,
                r["evals"],
                r["stage"],
                mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
                fmt_half_up(r["oos_cvr_strict_mean"], 2, 100.0),
                fmt_half_up(r["oos_mean_viol"], 4),
            ])
    if eng_cells:
        blocks.append(table(
            r"Iterative out-of-sample convergence trajectory of \texttt{S-HetMOO} at $N=800$ on both 24-dimensional operational simulators (20 paired macroreplications; $1{,}000$ independent OOS scenarios per checkpoint front).",
            "ec:tab:trace_eng",
            "lrlrrr",
            [r"Case & Evals & Stage & Strict OOS HV & OOS CVR (\%) & Mean Viol.\ Prob. \\"],
            eng_cells,
            long=True,
            font=r"\scriptsize",
            tabcolsep="3.2pt",
        ))
    return "\n".join(blocks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, help="Default: RESULTS_ROOT/publication_tables")
    args = parser.parse_args()
    root = args.results_root.resolve()
    receipt = json.loads((root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if (
        receipt.get("status") != "complete"
        or receipt.get("unresolved") != 0
        or exp_cnt != 7160
        or receipt.get("actual_count") != exp_cnt
    ):
        raise ValueError(f"A complete 7,160-record OR-v10 merge is required (got {receipt})")

    details = root / "publication_details"
    p4 = index_rows(read_csv(root / "results_phase4_20seeds/phase4_summary.csv"), ("problem", "budget", "method"))
    p4_tests = index_rows(
        json.loads((root / "results_phase4_20seeds/phase4_wilcoxon_holm.json").read_text(encoding="utf-8")),
        ("problem", "budget", "vs_method"),
    )
    rec = index_rows(read_csv(details / "synthetic_recommendations.csv"), ("problem", "budget", "method"))
    abl_rows = read_csv(root / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
    engineering = {}
    eng_tests = {}
    for task, _, directory, stem, _, _ in CASES:
        engineering[task] = index_rows(
            read_csv(root / directory / (stem + "_full_summary.csv")), ("budget", "method")
        )
        tlist = json.loads((root / directory / (stem + "_wilcoxon_holm.json")).read_text(encoding="utf-8"))
        eng_tests[task] = index_rows(
            [r for r in tlist if r.get("anchor", "S-HetMOO") == "S-HetMOO"], ("budget", "vs_method")
        )

    files = {
        "main_synthetic.tex": main_synthetic(p4, p4_tests),
        "main_ablation.tex": main_ablation(abl_rows),
        "main_engineering.tex": main_engineering(engineering, eng_tests),
        "ec_synthetic.tex": ec_synthetic(p4, rec),
        "ec_pairwise.tex": ec_comparisons(root),
        "ec_components.tex": ec_components(abl_rows),
        "ec_engineering.tex": ec_engineering(engineering),
        "ec_threshold.tex": ec_threshold(read_csv(root / "results_ed24_v23_20seeds/ed24_gamma_sweep_summary.csv")),
        "ec_allocation.tex": ec_allocations(read_csv(details / "shetmoo_saved_allocation.csv")),
        "ec_costs.tex": ec_costs(read_csv(details / "engineering_evaluation_costs.csv")),
        "ec_trace.tex": ec_trace(root),
    }
    out = args.out_dir.resolve() if args.out_dir else root / "publication_tables"
    out.mkdir(parents=True, exist_ok=True)
    for filename, content in files.items():
        (out / filename).write_text(content, encoding="utf-8")
        print(f"TABLE_TEX_CREATED {out / filename}", flush=True)


if __name__ == "__main__":
    main()
