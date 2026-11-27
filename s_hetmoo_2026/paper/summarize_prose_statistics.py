"""Derive manuscript arithmetic from a complete 6,440-record revision merge.

Reads small summaries only; retains their precision and existing Holm families.
No simulation, model fitting, or new statistical tests are performed.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path


METHOD = "S-HetMOO"
R1 = "R1-ZeroRep-S-HetMOO"
POOLED = "Pooled-S-MOO"
FULL = "Full S-HetMOO (v2.3)"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def number(value):
    return None if value in (None, "") else float(value)


def ratio(numerator, denominator):
    return numerator / denominator if numerator is not None and denominator not in (None, 0) else None


def synthetic_averages(rows):
    groups = defaultdict(list)
    problems = {r["problem"] for r in rows}
    if len(problems) != 10:
        raise ValueError("Ten synthetic problems are required for the manuscript averages")
    for row in rows:
        groups[(int(row["budget"]), row["method"])].append(row)
    result = []
    for (budget, method), group in sorted(groups.items()):
        if len(group) != 10 or {r["problem"] for r in group} != problems:
            raise ValueError(f"Incomplete ten-problem average: {budget}, {method}")
        record = {"budget": budget, "method": method, "n_problems": 10}
        for source, output, scale in (("hv_ratio_mean", "hv_pct_mean", 100),
                                      ("cvr_mean", "cvr_pct_mean", 100),
                                      ("logvar3_rmse_mean", "logvar3_rmse_mean", 1),
                                      ("wall_sec", "wall_sec_mean", 1)):
            values = [number(r[source]) for r in group]
            record[output] = scale * statistics.mean(values) if all(v is not None for v in values) else None
        result.append(record)
    return result


def existing_test_counts(tests):
    result = []
    present_methods = {r["vs_method"] for r in tests}
    families = [
        (POOLED, "nine_heteroscedastic", {"Homo-Null-20"}),
        ("BoTorch-qLogNEHVI", "eight_unscrambled_heteroscedastic", {"Homo-Null-20", "HD-Spectral-30-Permuted"}),
        ("SAASBO-cMOO", "all_ten", set()),
        (R1, "all_ten", set()),
    ]
    for extra_m in ("SK-MOO-MOCBA", "hetGP-cParEGO", "MORBO-c", "Tan-GPR-KG-Fixed"):
        if extra_m in present_methods:
            families.append((extra_m, "all_ten", set()))
    for method, subset, excluded in families:
        rows = sorted((r for r in tests if r["budget"] == 800 and r["vs_method"] == method
                       and r["problem"] not in excluded), key=lambda r: r["problem"])
        wins = [r for r in rows if r["holm_p"] < .05 and r["hv_diff_mean"] > 0]
        losses = [r for r in rows if r["holm_p"] < .05 and r["hv_diff_mean"] < 0]
        nonrejections = [r for r in rows if r["holm_p"] >= .05]
        result.append({"budget": 800, "vs_method": method, "subset": subset, "alpha": .05,
                       "n_comparisons": len(rows), "win_count": len(wins), "loss_count": len(losses),
                       "not_rejected_count": len(nonrejections),
                       "winning_problems": [r["problem"] for r in wins],
                       "losing_problems": [r["problem"] for r in losses],
                       "not_rejected_problems": [r["problem"] for r in nonrejections],
                       "max_holm_p_among_wins": max((r["holm_p"] for r in wins), default=None)})
    return result


def descriptive_contrasts(root, averages, tests):
    average = {(r["budget"], r["method"]): r for r in averages}
    full_cvr = average[(800, METHOD)]["cvr_pct_mean"]
    cvr_factors = [{"vs_method": method, "comparator_cvr_over_shetmoo": ratio(row["cvr_pct_mean"], full_cvr)}
                   for (budget, method), row in average.items() if budget == 800 and method not in (METHOD, R1)]

    abl = read_csv(root / "results_ablations_sensitivity_20seeds/ablations_sensitivity_summary.csv")
    lookup = {(r["suite"], r["problem"], r["variant"]): r for r in abl}
    comparisons = [("ablation", r["problem"], r["variant"]) for r in abl
                   if r["suite"] == "ablation" and r["variant"] != FULL]
    comparisons += [("sensitivity", "HD-Nonlin-20", v) for v in
                    ("Stage1 r0=2 (2 reps/anchor)", "Stage1 r0=4 (4 reps/anchor)")]
    ablation_contrasts = []
    for suite, problem, variant in comparisons:
        full, other = lookup[("ablation", problem, FULL)], lookup[(suite, problem, variant)]
        row = {"suite": suite, "problem": problem, "variant": variant, "budget": 500,
               "full_minus_variant_hv_pp": float(full["hv_pct_mean"]) - float(other["hv_pct_mean"]),
               "variant_cvr_over_full": ratio(float(other["cvr_pct_mean"]), float(full["cvr_pct_mean"])),
               "variant_logvar_rmse_over_full": ratio(float(other["logvar3_rmse_mean"]), float(full["logvar3_rmse_mean"]))}
        if variant == "NoHet (Pooled-S-MOO)":
            test = next(t for t in tests if (t["problem"], t["budget"], t["vs_method"]) == (problem, 500, POOLED))
            row.update(holm_p=test["holm_p"], n_paired=test["n_paired"], test_source="phase4_wilcoxon_holm.json")
        ablation_contrasts.append(row)

    engineering, rankings, scaling = {}, [], []
    for task, directory, stem in (("ed24", "results_ed24_v23_20seeds", "ed24"),
                                   ("microgrid24", "results_microgrid24_caiso2024_20seeds", "microgrid24")):
        rows = read_csv(root / directory / f"{stem}_full_summary.csv")
        engineering[task] = {(int(r["budget"]), r["method"]): r for r in rows}
        hv = [float(engineering[task][(budget, METHOD)]["oos_hv_strict_mean"]) for budget in (300, 500, 800)]
        scaling.append({"task_type": task, "budgets": [300, 500, 800], "strict_hv_means": hv,
                        "strict_hv_nondecreasing": all(a <= b for a, b in zip(hv, hv[1:]))})
        for budget in (300, 500, 800):
            for criterion in ("strict", "tol"):
                field = f"oos_hv_{criterion}_mean"
                ordered = sorted((r for r in rows if int(r["budget"]) == budget),
                                 key=lambda r: (-float(r[field]), r["method"]))
                focal = float(engineering[task][(budget, METHOD)][field])
                rankings.append({"task_type": task, "budget": budget, "criterion": criterion,
                                 "shetmoo_rank": 1 + sum(float(r[field]) > focal for r in ordered),
                                 "methods_descending": [{"method": r["method"], "hv_mean": float(r[field])} for r in ordered]})

    gamma = sorted(read_csv(root / "results_ed24_v23_20seeds/ed24_gamma_sweep_summary.csv"), key=lambda r: float(r["gamma_term"]))
    cvrs = [float(r["oos_cvr_strict_mean"]) for r in gamma]
    high_hv = [float(r["oos_hv_strict_mean"]) for r in gamma if float(r["gamma_term"]) >= .65]
    costs = read_csv(root / "publication_details/engineering_evaluation_costs.csv")
    cost_lookup = {(r["task_type"], int(r["budget"]), r["method"]): r for r in costs if r["task_type"] in engineering}
    cost_contrasts = []
    for task, comparator in (("ed24", R1), ("microgrid24", R1), ("microgrid24", "hetGP-cParEGO")):
        full, other = cost_lookup[(task, 800, METHOD)], cost_lookup[(task, 800, comparator)]
        record = {"task_type": task, "budget": 800, "vs_method": comparator}
        for field in ("oos_evals", "total_physical_evals"):
            a, b = (number(r[f"{field}_mean"]) if int(r[f"{field}_n_recorded"]) == int(r["n_runs"]) else None
                    for r in (full, other))
            fraction = ratio(a, b)
            record[f"shetmoo_{field}_reduction_fraction"] = 1 - fraction if fraction is not None else None
            record[f"comparator_{field}_over_shetmoo"] = ratio(b, a)
        cost_contrasts.append(record)
    mg = engineering["microgrid24"]
    mg_ratio = ratio(float(mg[(800, METHOD)]["oos_hv_strict_mean"]), float(mg[(800, "BoTorch-qLogNEHVI")]["oos_hv_strict_mean"]))
    return {"synthetic_cvr_factors_n800": cvr_factors, "ablation_contrasts_n500": ablation_contrasts,
            "engineering_rankings": rankings, "engineering_budget_scaling": scaling,
            "ed_gamma": {"thresholds": [float(r["gamma_term"]) for r in gamma],
                         "strict_cvr_means": cvrs, "strict_cvr_nonincreasing": all(a >= b for a, b in zip(cvrs, cvrs[1:])),
                         "gamma_ge_065_strict_hv_range": [min(high_hv), max(high_hv)]},
            "microgrid_n800_hv_gain_fraction_over_botorch": mg_ratio - 1 if mg_ratio is not None else None,
            "engineering_cost_contrasts_n800": cost_contrasts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="Default: RESULTS_ROOT/publication_details/prose_statistics.json")
    args = parser.parse_args()
    root = args.results_root
    receipt = json.loads((root / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))
    exp_cnt = receipt.get("expected_count")
    if (receipt.get("status") != "complete" or exp_cnt not in (6320, 6440, 7160)
            or receipt.get("actual_count") != exp_cnt or receipt.get("unresolved") != 0):
        raise ValueError(f"A complete corrected merge is required (got {exp_cnt})")
    averages = synthetic_averages(read_csv(root / "results_phase4_20seeds/phase4_summary.csv"))
    tests = json.loads((root / "results_phase4_20seeds/phase4_wilcoxon_holm.json").read_text(encoding="utf-8"))
    result = {"synthetic_averages": averages, "existing_test_counts": existing_test_counts(tests),
              "descriptive_contrasts": descriptive_contrasts(root, averages, tests)}
    output = args.out or root / "publication_details/prose_statistics.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Saved descriptive manuscript statistics to {output}")


if __name__ == "__main__":
    main()
