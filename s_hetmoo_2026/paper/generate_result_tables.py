"""Format fixed manuscript/EC tables from completed server-side summaries.

This program does not simulate, fit models, or recompute statistical tests.
Run on GPU2 after summarize_publication_details. Row selection and order are
fixed independently of the observed performance.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


PROBLEMS = ["Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20",
            "HD-Sparse-50", "HD-Nonlin-20", "HD-Spectral-30",
            "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20"]
REPRESENTATIVES = ["HD-Sparse-50", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20"]
SYNTHETIC_METHODS = ["S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO",
                     "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c",
                     "hetGP-cParEGO", "Tan-GPR-KG-Fixed"]
ENGINEERING_METHODS = ["S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO",
                       "SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO",
                       "Tan-GPR-KG-Fixed", "MORBO-c"]
LABELS = {"S-HetMOO": "S-HetMOO", "Pooled-S-MOO": "Pooled", "R1-ZeroRep-S-HetMOO": "R1",
          "BoTorch-qLogNEHVI": "BoTorch", "SAASBO-cMOO": "SAAS", "MORBO-c": "MORBO-inspired",
          "hetGP-cParEGO": "Variance-GP ParEGO", "Tan-GPR-KG-Fixed": "Tan adapter",
          "GaussPlugin-S-HetMOO": "Gaussian plugin"}
CASES = [("ed24", "ED", "results_ed24_v23_20seeds", "ed24", 500, 4),
         ("microgrid24", "Microgrid", "results_microgrid24_caiso2024_20seeds", "microgrid24", 800, 5)]
VARIANTS = {
    "Default (r0=3, 19/69/12, g=0.72)": r"Default ($r_0=3$; 19/69/12; $\gamma=0.72$)",
    "Stage1 r0=2 (2 reps/anchor)": r"Initial replication $r_0=2$",
    "Stage1 r0=4 (4 reps/anchor)": r"Initial replication $r_0=4$",
    "Split 15/75/10": "Budget fractions 15/75/10",
    "Split 24/64/12": "Budget fractions 24/64/12",
    "Term gamma=0.65": r"Terminal threshold $\gamma=0.65$",
    "Term gamma=0.80": r"Terminal threshold $\gamma=0.80$",
    "Full S-HetMOO (v2.3)": "Full S-HetMOO",
    "NoHet (Pooled-S-MOO)": "Pooled variance",
    "NoRep-NoOCBA": "No sequential or terminal replication",
    "NoTailCal (GaussPlugin)": "Gaussian tail quantile",
    "NoSpectralPrior (Box)": "Box features only",
}


def read_csv(path):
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


def comparison_header(method):
    return {"MORBO-c": r"\shortstack{MORBO-\\inspired}",
            "hetGP-cParEGO": r"\shortstack{Variance-GP\\ParEGO}",
            "GaussPlugin-S-HetMOO": r"\shortstack{Gaussian\\plugin}",
            "Tan-GPR-KG-Fixed": r"\shortstack{Tan\\adapter}"}.get(method, LABELS[method])


def table(caption, label, columns, headers, rows, *, long=False, note=""):
    body = [" & ".join(map(str, row)) + r" \\" for row in rows]
    if long:
        lines = [r"\begingroup\footnotesize\singlespacing", r"\setlength{\tabcolsep}{3pt}",
                 rf"\begin{{longtable}}{{{columns}}}", rf"\caption{{{caption}}}\label{{{label}}}\\",
                 r"\toprule", *headers, r"\midrule\endfirsthead", r"\toprule", *headers,
                 r"\midrule\endhead", r"\bottomrule\endfoot", *body, r"\end{longtable}"]
        if note:
            lines.append(r"\noindent " + note + r"\par")
        return "\n".join([*lines, r"\endgroup", ""])
    lines = [r"\begin{table}[t]\centering\footnotesize", r"\setlength{\tabcolsep}{3pt}",
             rf"\caption{{{caption}}}\label{{{label}}}", rf"\begin{{tabular}}{{{columns}}}",
             r"\toprule", *headers, r"\midrule", *body, r"\bottomrule", r"\end{tabular}"]
    if note:
        lines.append(r"\par\medskip\begin{minipage}{\textwidth}\footnotesize " + note + r"\end{minipage}")
    return "\n".join([*lines, r"\end{table}", ""])


def main_synthetic(summary):
    rows = []
    for method in SYNTHETIC_METHODS:
        cells = [LABELS[method]]
        for problem in REPRESENTATIVES:
            row = summary[(problem, "500", method)]
            cells += [mean_sd(row, "hv_ratio_mean", "hv_ratio_std", 1, 100),
                      number(row["cvr_mean"], 1, 100)]
        rows.append(cells)
    headers = [r"& \multicolumn{2}{c}{Sparse 50} & \multicolumn{2}{c}{Nonlinear 20} & \multicolumn{2}{c}{Skewed 20} & \multicolumn{2}{c}{Homoscedastic 20} \\",
               r"Method & HV & CVR & HV & CVR & HV & CVR & HV & CVR \\"]
    return table("Quality and recommendation risk at $N=500$ on the four prespecified representative problems.",
                 "tab:representative_quality", "l*{4}{rr}", headers, rows,
                 note=r"HV is feasible hypervolume divided by reference hypervolume, in percent (mean $\pm$ SD over 20 macroreplications). CVR is the mean percentage of infeasible recommendations. The companion reports all ten problems and three budgets. Method abbreviations refer to the specified comparison adapters.")


def main_engineering(engineering):
    rows = []
    for method in ENGINEERING_METHODS:
        cells = [LABELS[method]]
        for task, _, _, _, budget, digits in CASES:
            row = engineering[task][(str(budget), method)]
            cells += [mean_sd(row, "oos_hv_strict_mean", "oos_hv_strict_std", digits),
                      number(row["oos_cvr_strict_mean"], 1, 100)]
        rows.append(cells)
    return table("Operational comparisons under the strict 5\\% empirical feasibility criterion.",
                 "tab:operational_quality", "lrrrr",
                 [r"& \multicolumn{2}{c}{ED, $N=500$} & \multicolumn{2}{c}{Microgrid, $N=800$} \\",
                  r"Method & Feasible HV & CVR (\%) & Feasible HV & CVR (\%) \\"], rows,
                 note=r"Feasible HV is mean $\pm$ SD across 20 macroreplications. CVR is the mean percentage of recommendations whose estimated violation probability exceeds 5\%, based on 1,000 independent evaluation scenarios per design. These are empirical evaluations; all budgets, tolerance sensitivity, and designwise risk summaries are in the companion.")


def ec_synthetic(summary, details):
    legend = "; ".join(f"P{i+1}: {p}" for i, p in enumerate(PROBLEMS)) + "."
    blocks = [r"\noindent " + legend + "\n"]
    for budget in (300, 500, 800):
        rows = []
        for problem in PROBLEMS:
            for method in SYNTHETIC_METHODS:
                key = (problem, str(budget), method)
                r, d = summary[key], details[key]
                rows.append([problem_label(problem), LABELS[method],
                             mean_sd(r, "hv_ratio_mean", "hv_ratio_std", 1, 100),
                             with_denominator(number(r["igd_mean"], 4), d["igd_n_recorded"], d["n_runs"]),
                             number(r["cvr_mean"], 1, 100), recorded_stat(d, "max_viol", digits=4),
                             recorded_stat(d, "n_rec", sd=True), recorded_stat(d, "n_feas", sd=True),
                             number(r["logvar3_rmse_mean"], 3), number(r["wall_sec"], 1)])
        blocks.append(table(f"Complete synthetic comparison at $N={budget}$ (20 macroreplications per method--problem cell).",
                            f"ec:tab:synthetic{budget}", "llrrrrrrrr",
                            [r"Problem & Method & HV (\%) & IGD & CVR (\%) & Margin & Returned & Feasible & RMSE & Time (s) \\"], rows, long=True,
                            note=r"HV and set sizes are mean $\pm$ SD. Remaining entries are means. IGD averages only runs with a nonempty truly feasible returned set; its smaller denominator is shown when applicable. Zero feasible HV and zero feasible-set size remain in their respective averages. Margin is the run maximum positive physical chance margin; RMSE concerns constraint log variance on the fixed prediction panel. Time is optimization runtime. -- denotes an unavailable statistic, with $n=0$ when no observations contribute. Spectral HV uses an approximate reference front."))
    return "\n".join(blocks)


def pair_cell(row, scale=1, digits=4):
    delta = f"{scale * float(row['hv_diff_mean']):+.{digits}f}"
    p = float(row["holm_p"])
    ptext = r"<10^{-5}" if p == 0 else (f"{p:.5f}" if p < 0.001 else f"{p:.3f}")
    return rf"\shortstack{{${delta}$\\${ptext}$}}"


def ec_comparisons(root):
    tests = json.loads((root / "results_phase4_20seeds/phase4_wilcoxon_holm.json").read_text())
    index = index_rows(tests, ("problem", "budget", "vs_method"))
    blocks = []
    for budget in (300, 500, 800):
        others = SYNTHETIC_METHODS[1:]
        rows = [[problem_label(p)] + [pair_cell(index[(p, str(budget), m)], 100, 2) for m in others] for p in PROBLEMS]
        blocks.append(table(f"Paired feasible-HV differences at $N={budget}$ on all synthetic problems.",
                            f"ec:tab:paired{budget}", "lrrrrrrr",
                            ["Problem & " + " & ".join(comparison_header(m) for m in others) + r" \\"], rows, long=True,
                            note=r"The first line of each cell gives S-HetMOO minus the comparator in percentage points; the second gives the Holm-adjusted two-sided Wilcoxon $p$-value. Each comparison uses 20 paired macroreplications. Adjustment is within each problem and budget across the seven comparators; positive differences favor S-HetMOO. Values below $10^{-5}$ are displayed as such because the stored $p$-values have five decimal places."))
    for task, name, directory, stem, _, digits in CASES:
        tests = json.loads((root / directory / (stem + "_wilcoxon_holm.json")).read_text())
        index = index_rows([r for r in tests if r.get("anchor", "S-HetMOO") == "S-HetMOO"], ("budget", "vs_method"))
        others = ENGINEERING_METHODS[1:]
        rows = [[budget] + [pair_cell(index[(str(budget), m)], digits=digits) for m in others] for budget in (300, 500, 800)]
        blocks.append(table(f"Paired strict-criterion feasible-HV differences for {name}.",
                            f"ec:tab:paired_{task}", "lrrrrrrr",
                            ["Budget & " + " & ".join(comparison_header(m) for m in others) + r" \\"], rows, long=True,
                            note=r"The first line gives the mean S-HetMOO-minus-comparator difference; the second gives the Holm-adjusted two-sided Wilcoxon $p$-value for strict 5\% empirical-feasibility HV. The comparison family contains the seven alternatives at each budget; 20 macroreplications are paired."))
    return "\n".join(blocks)


def ec_components(rows):
    blocks = []
    for suite, title in (("sensitivity", "Parameter sensitivity"), ("ablation", "Component strategy comparisons")):
        selected = sorted((r for r in rows if r["suite"] == suite),
                          key=lambda r: (PROBLEMS.index(r["problem"]), list(VARIANTS).index(r["variant"])))
        cells = [[problem_label(r["problem"]), VARIANTS[r["variant"]],
                  mean_sd(r, "hv_pct_mean", "hv_pct_std", 2), number(r["cvr_pct_mean"], 2),
                  number(r["max_viol_mean"], 4), number(r["logvar3_rmse_mean"], 3), number(r["cal_q_mean"], 3)] for r in selected]
        blocks.append(table(f"{title} at $N=500$ with 20 macroreplications per configuration.",
                            f"ec:tab:{suite}", "lp{4.1cm}rrrrr",
                            [r"Problem & Configuration & HV (\%) & CVR (\%) & Margin & RMSE & Quantile \\"], cells, long=True,
                            note=r"HV is mean $\pm$ SD; other entries are means. Quantile is the fitted standardized constraint-tail quantile. The removal of sequential and terminal replication is a joint intervention. Default and pooled configurations share their identical main-comparison runs."))
    return "\n".join(blocks)


def ec_engineering(engineering):
    blocks = []
    for task, name, _, _, _, digits in CASES:
        rows = []
        for budget in (300, 500, 800):
            for method in ENGINEERING_METHODS:
                r = engineering[task][(str(budget), method)]
                rows.append([budget, LABELS[method], mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", digits),
                             number(r["oos_cvr_strict_mean"], 1, 100), number(r["all_rec_feasible_strict_rate"], 1, 100),
                             mean_sd(r, "oos_hv_tol_mean", "oos_hv_tol_std", digits), number(r["oos_cvr_tol_mean"], 1, 100),
                             number(r["mean_run_max_viol_prob"], 2, 100), number(r["worst_run_max_viol_prob"], 2, 100)])
        blocks.append(table(f"Complete {name} evaluation at budgets $N=300,500,800$.", f"ec:tab:{task}", "llrrrrrrr",
                            [r"$N$ & Method & HV$_{5\%}$ & CVR$_{5\%}$ & All feasible & HV$_{6.5\%}$ & CVR$_{6.5\%}$ & Mean max. & Worst max. \\"], rows, long=True,
                            note=r"HV entries are mean $\pm$ SD over 20 macroreplications. CVR and all-feasible-run proportions are percentages. The last two columns are the mean and the maximum, respectively, of each run's largest designwise estimated violation probability, in percent. Each recommended design receives 1,000 independent evaluation scenarios."))
    return "\n".join(blocks)


def ec_threshold(rows):
    cells = [[number(r["gamma_term"], 2), mean_sd(r, "oos_hv_strict_mean", "oos_hv_strict_std", 4),
              number(r["oos_cvr_strict_mean"], 1, 100), number(r["oos_hv_tol_mean"], 4),
              number(r["oos_cvr_tol_mean"], 1, 100), number(r["all_rec_feasible_strict_rate"], 1, 100),
              number(r["n_rec_mean"], 1), number(r["worst_run_max_viol_prob"], 2, 100)]
             for r in sorted(rows, key=lambda r: float(r["gamma_term"]))]
    return table("ED terminal-threshold sensitivity at $N=500$ (20 macroreplications per threshold).",
                 "ec:tab:threshold", "rrrrrrrr",
                 [r"$\gamma$ & HV$_{5\%}$ & CVR$_{5\%}$ & Mean HV$_{6.5\%}$ & CVR$_{6.5\%}$ & All feasible & Returned & Worst max. \\"], cells, long=True,
                 note=r"Strict HV is mean $\pm$ SD; the tolerance HV and returned-set size are means. Risk and run proportions are percentages. The default threshold is 0.72; its observations are shared with the main ED comparison. Worst max. is the largest designwise estimated violation probability across runs.")


def ec_allocations(rows):
    order = {"phase4": 0, "ed24": 1, "microgrid24": 2}
    rows = sorted(rows, key=lambda r: (order[r["task_type"]], PROBLEMS.index(r["problem"]) if r["problem"] in PROBLEMS else 0, int(r["budget"])))
    cells = [[problem_label(r["problem"]) if r["task_type"] == "phase4" else ("ED" if r["task_type"] == "ed24" else "Microgrid"),
              r["budget"], recorded_stat(r, "s2_new", sd=True), recorded_stat(r, "s2_rep", sd=True), recorded_stat(r, "s3_ocba", sd=True)] for r in rows]
    return table("S-HetMOO evaluation allocation across problems and budgets.", "ec:tab:allocation", "llrrr",
                 [r"Problem & $N$ & Sequential new & Sequential repeat & Terminal \\"], cells, long=True,
                 note=r"Entries are recorded evaluation counts, mean $\pm$ SD across 20 macroreplications. Initial evaluations are excluded from these three columns. A smaller available denominator is stated when needed; -- means the field was not recorded.")


def ec_costs(rows):
    rows = sorted(rows, key=lambda r: (r["task_type"], int(r["budget"]), ENGINEERING_METHODS.index(r["method"]), r["gamma_term"]))
    cells = []
    for r in rows:
        method = LABELS[r["method"]] + (rf" ($\gamma={r['gamma_term']}$)" if r["gamma_term"] else "")
        cells.append(["Microgrid" if r["task_type"] == "microgrid24" else "ED", r["budget"], method,
                      recorded_stat(r, "n_rec", sd=True), recorded_stat(r, "optimization_evals", digits=0),
                      recorded_stat(r, "oos_evals", digits=1), recorded_stat(r, "total_physical_evals", digits=1),
                      recorded_stat(r, "optimization_wall_sec", digits=1), recorded_stat(r, "oos_wall_sec", digits=1)])
    return table("Operational evaluation counts and separately measured computation times.", "ec:tab:cost", "llp{3cm}rrrrrr",
                 [r"Case & $N$ & Method & Returned & Opt. calls & Eval. calls & All calls & Opt. (s) & Eval. (s) \\"], cells, long=True,
                 note=r"Returned-set size is mean $\pm$ SD; calls and times are means over recorded runs, with any smaller denominator shown. Evaluation calls equal 1,000 times the number of returned designs and are additional to optimization. -- denotes an unrecorded measurement. The default ED threshold is counted once in its main-comparison row. Some baseline timing observations were obtained in earlier executions, and the CPU cluster was shared. Wall-clock times describe computational expenditure under these execution conditions; the controlled comparison concerns evaluation budgets, quality, and risk.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, help="Default: RESULTS_ROOT/publication_tables")
    args = parser.parse_args()
    root = args.results_root.resolve()
    receipt = json.loads((root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    if (receipt.get("status") != "complete" or receipt.get("unresolved") != 0
            or receipt.get("expected_count") != 6320 or receipt.get("actual_count") != 6320):
        raise ValueError("A complete corrected 6320-record merge is required")
    details = root / "publication_details"
    p4 = index_rows(read_csv(root / "results_phase4_20seeds/phase4_summary.csv"), ("problem", "budget", "method"))
    rec = index_rows(read_csv(details / "synthetic_recommendations.csv"), ("problem", "budget", "method"))
    engineering = {task: index_rows(read_csv(root / directory / (stem + "_full_summary.csv")), ("budget", "method"))
                   for task, _, directory, stem, _, _ in CASES}
    files = {
        "main_synthetic.tex": main_synthetic(p4),
        "main_engineering.tex": main_engineering(engineering),
        "ec_synthetic.tex": ec_synthetic(p4, rec),
        "ec_pairwise.tex": ec_comparisons(root),
        "ec_components.tex": ec_components(read_csv(root / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")),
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
