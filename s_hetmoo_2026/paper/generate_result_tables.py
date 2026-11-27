"""Format portrait-clean *Operations Research* manuscript & EC tables from verified GPU2 summaries.

Produces:
  - Main Manuscript Tables (zero landscape, Tan-style comprehensive OR layout):
      * main_synthetic.tex        : All 10 synthetic benchmarks at N=500 & N=800 summary across 8 methods
      * main_ablation.tex         : Component ablation & sensitivity study at N=500
      * main_engineering.tex      : Operational case studies (ED-Staff-24 & Microgrid-BESS-24 across N=300,500,800)
  - Electronic Companion Appendix C Tables (100% portrait longtable, zero landscape):
      * ec_synthetic.tex          : Full 10-problem x 8-method x 3-budget synthetic tables
      * ec_pairwise.tex           : Paired Wilcoxon signed-rank + Holm-adjusted p-value tables
      * ec_components.tex         : Full 24-configuration sensitivity & ablation tables
      * ec_engineering.tex        : Complete ED-Staff-24 & Microgrid-BESS-24 strict & tolerance metrics
      * ec_threshold.tex          : Terminal feasibility threshold risk-frontier table
      * ec_allocation.tex         : Observed Stage-2/Stage-3 sample allocation table
      * ec_costs.tex              : Exact optimization vs 1000|A| OOS evaluation cost accounting
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


PROBLEMS = [
    "Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20",
    "HD-Sparse-50", "HD-Nonlin-20", "HD-Spectral-30",
    "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20",
]
SYNTHETIC_METHODS = [
    "S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO",
    "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c",
    "hetGP-cParEGO", "SK-MOO-MOCBA", "Tan-GPR-KG-Fixed",
]
ENGINEERING_METHODS = [
    "S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO", "R1-ZeroRep-S-HetMOO",
    "SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO",
    "SK-MOO-MOCBA", "Tan-GPR-KG-Fixed", "MORBO-c",
]
LABELS = {
    "S-HetMOO": "S-HetMOO",
    "Pooled-S-MOO": "Pooled-S-MOO",
    "R1-ZeroRep-S-HetMOO": "R1-ZeroRep",
    "BoTorch-qLogNEHVI": "BoTorch-qLogNEHVI",
    "SAASBO-cMOO": "SAASBO-cMOO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP-cParEGO",
    "SK-MOO-MOCBA": "SK-EHVI-Rep",
    "Tan-GPR-KG-Fixed": "POSLS-KG (VEPM)",
    "GaussPlugin-S-HetMOO": "GaussPlugin",
}
SHORT_COL_HDR = {
    "Pooled-S-MOO": "Pooled",
    "R1-ZeroRep-S-HetMOO": "R1-ZeroRep",
    "BoTorch-qLogNEHVI": "BoTorch",
    "SAASBO-cMOO": "SAASBO",
    "MORBO-c": "MORBO-c",
    "hetGP-cParEGO": "hetGP",
    "SK-MOO-MOCBA": "SK-EHVI",
    "Tan-GPR-KG-Fixed": "POSLS-KG",
    "GaussPlugin-S-HetMOO": "GaussPlug",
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
    "Full S-HetMOO (v2.3)": "Full S-HetMOO",
    "NoHet (Pooled-S-MOO)": "Homoscedastic pooled variance",
    "NoRep-NoOCBA": "No adaptive or Stage-3 replication",
    "NoTailCal (GaussPlugin)": "Gaussian plug-in quantile ($z_{0.95}$)",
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


def number(value, digits=2, scale=1):
    if value is None or value == "":
        return "--"
    return f"{scale * float(value):.{digits}f}"


def mean_sd(row, mean, sd, digits=2, scale=1):
    a, b = number(row[mean], digits, scale), number(row[sd], digits, scale)
    return "--" if a == "--" or b == "--" else rf"${a}\pm{b}$"


def with_denominator(value, recorded, total):
    return value + (rf" ($n={recorded}$)" if int(recorded) != int(total) else "")


def recorded_stat(row, field, *, sd=False, digits=1):
    value = (mean_sd(row, field + "_mean", field + "_sd", digits) if sd
             else number(row[field + "_mean"], digits))
    return with_denominator(value, row[field + "_n_recorded"], row["n_runs"])


def problem_label(problem):
    return f"P{PROBLEMS.index(problem) + 1}" if problem in PROBLEMS else problem


def table(caption, label, columns, headers, rows, *, long=False, note="", font=r"\scriptsize", tabcolsep="2.5pt"):
    body = [" & ".join(map(str, row)) + r" \\" for row in rows]
    if long:
        lines = [
            rf"\begingroup{font}\singlespacing\renewcommand{{\arraystretch}}{{0.90}}",
            rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
            rf"\begin{{longtable}}{{{columns}}}",
            rf"\caption{{{caption}}}\label{{{label}}}\\",
            r"\toprule", *headers, r"\midrule\endfirsthead",
            r"\toprule", *headers, r"\midrule\endhead",
            r"\bottomrule\endfoot", *body, r"\end{longtable}",
        ]
        if note:
            lines.append(r"\noindent " + note + r"\par\medskip")
        return "\n".join([*lines, r"\endgroup", ""])
    lines = [
        rf"\begin{{table}}[tbp]\centering{font}\singlespacing",
        rf"\setlength{{\tabcolsep}}{{{tabcolsep}}}",
        rf"\caption{{{caption}}}\label{{{label}}}",
        rf"\begin{{tabular}}{{{columns}}}",
        r"\toprule", *headers, r"\midrule", *body, r"\bottomrule", r"\end{tabular}",
    ]
    if note:
        lines.append(r"\par\smallskip\begin{minipage}{\textwidth}\scriptsize " + note + r"\end{minipage}")
    return "\n".join([*lines, r"\end{table}", ""])


def main_synthetic(summary):
    has_sk = (PROBLEMS[0], "800", "SK-MOO-MOCBA") in summary
    cols = ["S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO", "BoTorch-qLogNEHVI", "SAASBO-cMOO", "hetGP-cParEGO"]
    hdrs = ["S-HetMOO", "Pooled", "R1-ZeroRep", "BoTorch", "SAASBO", "hetGP"]
    if has_sk:
        cols.append("SK-MOO-MOCBA")
        hdrs.append("SK-EHVI")
    cols.append("Tan-GPR-KG-Fixed")
    hdrs.append("POSLS-KG")
    rows = []
    for p in PROBLEMS:
        cells = [rf"{problem_label(p)} (\texttt{{{p}}})"]
        for m in cols:
            r = summary[(p, "800", m)]
            cells.append(rf"{number(r['hv_ratio_mean'], 1, 100)} ({number(r['cvr_mean'], 1, 100)})")
        rows.append(cells)
    headers = ["Benchmark & " + " & ".join(hdrs) + r" \\"]
    return table(
        "Mean feasible hypervolume ratio (\\%) and infeasible recommendation rate CVR (\\%, in parentheses) across all ten synthetic benchmarks at $N=800$ (20 paired macroreplications).",
        "tab:main_synthetic",
        ("@{}l" + "r" * len(cols) + "@{}") if has_sk else ("l" + "r" * len(cols)),
        headers,
        rows,
        font=r"\scriptsize",
        tabcolsep="1.1pt" if has_sk else "2.3pt",
        note=r"MORBO-c and complete mean $\pm$ SD, IGD, margin violation, $\log\sigma_3^2$ RMSE, and $N\in\{300,500\}$ tables are reported in Electronic Companion Appendix~C.",
    )


def main_ablation(abl_rows):
    selected = [r for r in abl_rows if r["suite"] == "ablation"]
    selected.sort(key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])))
    cells = [
        [
            rf"{problem_label(r['problem'])} (\texttt{{{r['problem']}}})",
            VARIANTS[r["variant"]],
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2),
            number(r["cvr_pct_mean"], 2),
            number(r["logvar3_rmse_mean"], 3),
            number(r["cal_q_mean"], 3),
        ]
        for r in selected
    ]
    return table(
        "Mechanism ablation study at $N=500$ across nonlinear, right-skewed, and ordered spectral benchmarks (20 paired macroreplications).",
        "tab:main_ablation",
        "llrrrr",
        [r"Benchmark & Variant & Feasible HV (\%) & CVR (\%) & $\log\sigma_3^2$ RMSE & $\hat{q}_{1-\alpha}$ \\"],
        cells,
        font=r"\footnotesize",
        tabcolsep="3.2pt",
        note=r"Full 24-configuration hyperparameter sensitivity ($r_0\in\{2,3,4\}$, stage splits, $\gamma_{\mathrm{term}}$) appears in Electronic Companion Appendix~C.",
    )


def main_engineering(engineering):
    rows = []
    for method in ENGINEERING_METHODS:
        if ("500", method) not in engineering["ed24"]:
            continue
        r_ed5 = engineering["ed24"][("500", method)]
        r_ed8 = engineering["ed24"][("800", method)]
        r_mg5 = engineering["microgrid24"][("500", method)]
        r_mg8 = engineering["microgrid24"][("800", method)]
        rows.append([
            LABELS[method],
            mean_sd(r_ed5, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            number(r_ed5["oos_cvr_strict_mean"], 1, 100),
            mean_sd(r_ed8, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            number(r_ed8["oos_cvr_strict_mean"], 1, 100),
            mean_sd(r_mg5, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            number(r_mg5["oos_cvr_strict_mean"], 1, 100),
            mean_sd(r_mg8, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
            number(r_mg8["oos_cvr_strict_mean"], 1, 100),
        ])
    headers = [
        r"& \multicolumn{4}{c}{ED-Staff-24 ($M_t/G/s_t$ DES)} & \multicolumn{4}{c}{Microgrid-BESS-24 (CAISO-Driven)} \\",
        r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}",
        r"Method & HV ($N=500$) & CVR & HV ($N=800$) & CVR & HV ($N=500$) & CVR & HV ($N=800$) & CVR \\",
    ]
    return table(
        "Out-of-sample operational performance under the strict 5\\% physical violation criterion (1,000 independent scenarios per recommended plan, 20 paired macroreplications).",
        "tab:operational_quality",
        "lrrrrrrrr",
        headers,
        rows,
        font=r"\scriptsize",
        tabcolsep="2.2pt",
        note=r"Feasible HV is evaluated strictly on plans satisfying $\hat{p}_{\mathrm{OOS}}(x)\le 0.05$ (mean $\pm$ SD). CVR is the percentage of returned plans exceeding 5\%. Complete $N=300$, 6.5\% tolerance sensitivity, and $1{,}000|\widehat{\mathcal{P}}|$ evaluation cost tables appear in Electronic Companion Appendix~C.",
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
                rows.append([
                    problem_label(problem), LABELS[method],
                    mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100),
                    with_denominator(number(r["igd_mean"], 4), d["igd_n_recorded"], d["n_runs"]),
                    number(r["cvr_mean"], 1, 100), recorded_stat(d, "max_viol", digits=4),
                    recorded_stat(d, "n_rec", sd=True), recorded_stat(d, "n_feas", sd=True),
                    number(r["logvar3_rmse_mean"], 3), number(r["wall_sec"], 1),
                ])
        blocks.append(table(
            f"Complete synthetic comparison at $N={budget}$ (20 macroreplications per cell).",
            f"ec:tab:synthetic{budget}",
            "llrrrrrrrr",
            [r"Prob. & Method & HV (\%) & IGD & CVR (\%) & Margin & $|\widehat{\mathcal{P}}|$ & $|\widehat{\mathcal{P}}\cap\mathcal{F}^*|$ & RMSE & Time (s) \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.2pt",
            note=r"HV and set sizes are mean $\pm$ SD; IGD is conditional on nonempty feasible return sets (denominator shown when $<20$).",
        ))
    return "\n".join(blocks)


def pair_cell(row, scale=1, digits=4):
    delta = f"{scale * float(row['hv_diff_mean']):+.{digits}f}"
    p = float(row["holm_p"])
    ptext = r"<10^{-5}" if p == 0 else (f"{p:.4f}" if p < 0.001 else f"{p:.3f}")
    if ptext == "0.0000":
        ptext = r"<10^{-4}"
    return rf"\shortstack{{${delta}$\\${ptext}$}}"


def ec_comparisons(root: Path):
    tests = json.loads((root / "results_phase4_20seeds/phase4_wilcoxon_holm.json").read_text())
    index = index_rows(tests, ("problem", "budget", "vs_method"))
    blocks = []
    for budget in (300, 500, 800):
        others = [m for m in SYNTHETIC_METHODS[1:] if (PROBLEMS[0], str(budget), m) in index]
        rows = [[problem_label(p)] + [pair_cell(index[(p, str(budget), m)], 100, 2) for m in others] for p in PROBLEMS]
        blocks.append(table(
            f"Paired feasible-HV differences (S-HetMOO minus comparator, percentage points) and Holm-adjusted Wilcoxon $p$-values at $N={budget}$.",
            f"ec:tab:paired{budget}",
            "l" + "r" * len(others),
            ["Prob. & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.2pt" if len(others) >= 8 else "2.8pt",
        ))
    for task, name, directory, stem, _, digits in CASES:
        tests = json.loads((root / directory / (stem + "_wilcoxon_holm.json")).read_text())
        index = index_rows([r for r in tests if r.get("anchor", "S-HetMOO") == "S-HetMOO"], ("budget", "vs_method"))
        others = [m for m in ENGINEERING_METHODS[1:] if ("500", m) in index]
        rows = [[budget] + [pair_cell(index[(str(budget), m)], digits=digits) for m in others] for budget in (300, 500, 800)]
        blocks.append(table(
            f"Paired strict-criterion feasible-HV differences and Holm-adjusted Wilcoxon $p$-values on {name}.",
            f"ec:tab:paired_{task}",
            "l" + "r" * len(others),
            ["$N$ & " + " & ".join(SHORT_COL_HDR[m] for m in others) + r" \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.4pt",
        ))
    return "\n".join(blocks)


def ec_components(rows):
    blocks = []
    for suite, title in (("sensitivity", "Hyperparameter sensitivity"), ("ablation", "Component ablations")):
        selected = sorted(
            (r for r in rows if r["suite"] == suite),
            key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])),
        )
        cells = [[
            problem_label(r["problem"]), VARIANTS[r["variant"]],
            mean_sd(r, "hv_pct_mean", "hv_pct_std", 2), number(r["cvr_pct_mean"], 2),
            number(r["max_viol_mean"], 4), number(r["logvar3_rmse_mean"], 3), number(r["cal_q_mean"], 3),
        ] for r in selected]
        blocks.append(table(
            f"{title} at $N=500$ (20 macroreplications per configuration).",
            f"ec:tab:{suite}",
            "lp{4.2cm}rrrrr",
            [r"Prob. & Configuration & HV (\%) & CVR (\%) & Margin & RMSE & $\hat{q}_{1-\alpha}$ \\"],
            cells,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.8pt",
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
                    budget, LABELS[method],
                    mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", digits),
                    number(r["oos_cvr_strict_mean"], 1, 100),
                    number(r["all_rec_feasible_strict_rate"], 1, 100),
                    mean_sd(r, "oos_hv_tol_mean", "oos_hv_tol_std", digits),
                    number(r["oos_cvr_tol_mean"], 1, 100),
                    number(r["mean_run_max_viol_prob"], 2, 100),
                    number(r["worst_run_max_viol_prob"], 2, 100),
                ])
        blocks.append(table(
            f"Complete {name} out-of-sample evaluation across $N\\in\\{{300,500,800\\}}$.",
            f"ec:tab:{task}",
            "llrrrrrrr",
            [r"$N$ & Method & HV$_{5\%}$ & CVR$_{5\%}$ & All Feas. & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & Mean Max & Worst Max \\"],
            rows,
            long=True,
            font=r"\scriptsize",
            tabcolsep="2.1pt",
        ))
    return "\n".join(blocks)


def ec_threshold(rows):
    cells = [[
        number(r["gamma_term"], 2), mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
        number(r["oos_cvr_strict_mean"], 1, 100), number(r["oos_hv_tol_mean"], 4),
        number(r["oos_cvr_tol_mean"], 1, 100), number(r["all_rec_feasible_strict_rate"], 1, 100),
        number(r["n_rec_mean"], 1), number(r["worst_run_max_viol_prob"], 2, 100),
    ] for r in sorted(rows, key=lambda r: float(r["gamma_term"]))]
    return table(
        "ED-Staff-24 terminal-threshold risk-frontier sensitivity at $N=500$ (20 macroreplications).",
        "ec:tab:threshold",
        "rrrrrrrr",
        [r"$\gamma_{\mathrm{term}}$ & HV$_{5\%}$ & CVR$_{5\%}$ & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & All Feas. & $|\widehat{\mathcal{P}}|$ & Worst Max \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="3.0pt",
    )


def ec_allocations(rows):
    order = {"phase4": 0, "ed24": 1, "microgrid24": 2}
    rows = sorted(rows, key=lambda r: (order[r["task_type"]], PROBLEMS.index(r["problem"]) if r["problem"] in PROBLEMS else 0, int(r["budget"])))
    cells = [[
        problem_label(r["problem"]) if r["task_type"] == "phase4" else ("ED-Staff-24" if r["task_type"] == "ed24" else "Microgrid-24"),
        r["budget"], recorded_stat(r, "s2_new", sd=True), recorded_stat(r, "s2_rep", sd=True), recorded_stat(r, "s3_ocba", sd=True),
    ] for r in rows]
    return table(
        "Observed Stage-2 exploration, Stage-2 adaptive replication, and Stage-3 confirmation counts for S-HetMOO.",
        "ec:tab:allocation",
        "llrrr",
        [r"Problem & $N$ & Stage-2 New & Stage-2 Repeat & Stage-3 Confirm \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="3.5pt",
    )


def ec_costs(rows):
    rows = sorted(rows, key=lambda r: (r["task_type"], int(r["budget"]), ENGINEERING_METHODS.index(r["method"]) if r["method"] in ENGINEERING_METHODS else 99, r["gamma_term"]))
    cells = []
    for r in rows:
        method = LABELS.get(r["method"], r["method"]) + (rf" ($\gamma={r['gamma_term']}$)" if r["gamma_term"] else "")
        cells.append([
            "Microgrid" if r["task_type"] == "microgrid24" else "ED",
            r["budget"], method,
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
        "llp{2.6cm}rrrrrr",
        [r"Case & $N$ & Method & $|\widehat{\mathcal{P}}|$ & Opt. $N$ & OOS $10^3|\widehat{\mathcal{P}}|$ & Total Calls & Opt. (s) & OOS (s) \\"],
        cells,
        long=True,
        font=r"\scriptsize",
        tabcolsep="2.1pt",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, help="Default: RESULTS_ROOT/publication_tables")
    args = parser.parse_args()
    root = args.results_root.resolve()
    receipt = json.loads((root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if (receipt.get("status") != "complete" or receipt.get("unresolved") != 0
            or exp_cnt not in (6320, 6440, 7160) or receipt.get("actual_count") != exp_cnt):
        raise ValueError(f"A complete corrected merge is required (got {exp_cnt})")
    details = root / "publication_details"
    p4 = index_rows(read_csv(root / "results_phase4_20seeds/phase4_summary.csv"), ("problem", "budget", "method"))
    rec = index_rows(read_csv(details / "synthetic_recommendations.csv"), ("problem", "budget", "method"))
    abl_rows = read_csv(root / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
    engineering = {
        task: index_rows(read_csv(root / directory / (stem + "_full_summary.csv")), ("budget", "method"))
        for task, _, directory, stem, _, _ in CASES
    }
    files = {
        "main_synthetic.tex": main_synthetic(p4),
        "main_ablation.tex": main_ablation(abl_rows),
        "main_engineering.tex": main_engineering(engineering),
        "ec_synthetic.tex": ec_synthetic(p4, rec),
        "ec_pairwise.tex": ec_comparisons(root),
        "ec_components.tex": ec_components(abl_rows),
        "ec_engineering.tex": ec_engineering(engineering),
        "ec_threshold.tex": ec_threshold(read_csv(root / "results_ed24_v23_20seeds/ed24_gamma_sweep_summary.csv")),
        "ec_allocation.tex": ec_allocations(read_csv(details / "shetmoo_saved_allocation.csv")),
        "ec_costs.tex": ec_costs(read_csv(details / "engineering_evaluation_costs.csv")),
    }
    out = args.out_dir.resolve() if args.out_dir else root / "publication_tables"
    out.mkdir(parents=True, exist_ok=True)
    for filename, content in files.items():
        (out / filename).write_text(content, encoding="utf-8")
        print(f"TABLE_TEX_CREATED {out / filename}", flush=True)


if __name__ == "__main__":
    main()
