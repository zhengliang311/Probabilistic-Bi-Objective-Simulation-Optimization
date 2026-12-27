"""Server-only descriptive budget-response plots from completed run records."""
import argparse
import csv
import json
import math
from collections import defaultdict
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

BUDGETS = (300, 500, 800)
METHODS = ("S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep-S-HetMOO", "BoTorch-qLogNEHVI",
           "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA", "Tan-GPR-KG-Fixed")
ENG_METHODS = METHODS[:3] + ("GaussPlugin-S-HetMOO",) + METHODS[3:]
PROBLEMS = ("Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth", "HD-Sparse-20", "HD-Sparse-50",
            "HD-Nonlin-20", "HD-Spectral-30", "HD-Spectral-30-Permuted", "HD-Skewed-20", "Homo-Null-20")
LABELS = dict(zip(ENG_METHODS, ("S-HetMOO", "Pooled-S-MOO", "R1-ZeroRep", "GaussPlugin",
                  "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-EHVI-Rep", "POSLS-KG (VEPM)")))
COLORS = dict(zip(ENG_METHODS, ("#0055AA", "#E69F00", "#56B4E9", "#332288", "#D55E00",
                  "#882255", "#CC79A7", "#009E73", "#999933", "#666666")))
MARKERS = dict(zip(ENG_METHODS, ("o", "v", "P", "d", "s", "*", "D", "^", "h", "X")))
SOURCES = (
    ("results_phase4_20seeds/phase4_runs.jsonl", PROBLEMS, METHODS, 5400, "hv_ratio"),
    ("results_ed24_v23_20seeds/ed24_runs.jsonl", ("ED-Staff-24",), ENG_METHODS, 600, "oos_hv_strict"),
    ("results_microgrid24_caiso2024_20seeds/microgrid24_runs.jsonl", ("Microgrid-BESS-24",), ENG_METHODS, 600, "oos_hv_strict"),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stats(values):
    values = [v for v in values if v is not None]
    n = len(values)
    sd = float(np.std(values, ddof=1)) if n > 1 else None
    return dict(mean=float(np.mean(values)) if n else None, sd=sd,
                se=sd / math.sqrt(n) if sd is not None else None, n_valid=n)


def load_groups(root, audit):
    groups = defaultdict(list)
    for rel, problems, methods, expected_n, hv_field in SOURCES:
        source = {"path": str(root / rel), "expected_records": expected_n, "records": 0, "groups": 0}
        audit["sources"].append(source)
        keys, fields, ranges = set(), set(), defaultdict(list)
        with (root / rel).open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                r = json.loads(line)
                fields.update(r)
                p, b, m, seed = r["problem"], r["budget"], r["method"], r["seed"]
                context = f"{rel}:{line_number} {(p, b, m, seed)}"
                require(p in problems and b in BUDGETS and m in methods, f"Unexpected group: {context}")
                require(isinstance(seed, int), f"Noninteger seed: {context}")
                key = p, b, m, seed
                require(key not in keys, f"Duplicate run: {context}")
                keys.add(key)
                require(r["total_evals"] == b, f"Actual total_evals != budget: {context}")
                hv = r[hv_field]
                require(isinstance(hv, (int, float)) and math.isfinite(hv) and hv >= 0,
                        f"Invalid {hv_field}: {context}")
                nf = r["n_feas" if hv_field == "hv_ratio" else "n_feas_strict"]
                require(isinstance(nf, int) and 0 <= nf <= r["n_rec"], f"Invalid feasible count: {context}")
                require(nf > 0 or hv == 0, f"Nonzero HV for empty feasible set: {context}")
                igd = r["igd_feas"] if hv_field == "hv_ratio" else None
                if hv_field == "hv_ratio":
                    require(hv <= 1.000001, f"HV ratio above reference: {context}")
                    require((igd is None) == (nf == 0), f"IGD null/feasible-count mismatch: {context}")
                    require(igd is None or (isinstance(igd, (int, float)) and math.isfinite(igd) and igd >= 0),
                            f"Invalid finite IGD: {context}")
                else:
                    require(r["n_oos"] == 1000, f"Unexpected OOS sample count: {context}")
                groups[p, b, m].append(dict(seed=seed, total_evals=r["total_evals"], hv=hv, igd=igd))
                ranges[hv_field].append(hv)
                if igd is not None:
                    ranges["igd_feas"].append(igd)
                source["records"] += 1
        require(source["records"] == expected_n, f"Expected {expected_n} records in {rel}")
        reference_seeds = None
        for p, b, m in product(problems, BUDGETS, methods):
            rows = groups[p, b, m]
            seeds = sorted(r["seed"] for r in rows)
            require(len(rows) == 20, f"Expected 20 runs: {(p, b, m)}")
            reference_seeds = seeds if reference_seeds is None else reference_seeds
            require(seeds == reference_seeds, f"Seed-set mismatch: {(p, b, m)}")
            source["groups"] += 1
        source.update(seed_set=reference_seeds, actual_evals_equal_budget=True,
                      ranges={k: {"min": min(v), "max": max(v), "finite_n": len(v)} for k, v in ranges.items()})
        if hv_field == "hv_ratio":
            source["record_fields"] = sorted(fields)
            source["igd_null_n"] = expected_n - len(ranges["igd_feas"])
            source["igd_null_matches_empty_feasible_set"] = True
            source["geometry_or_history_fields"] = sorted(k for k in fields if any(
                s in k.lower() for s in ("recommended_x", "f_feas", "f_nd", "history", "trajectory", "trace")))
    return groups


def summarize(groups):
    rows = []
    for (p, b, m), runs in groups.items():
        for metric in (("hv", "igd") if p in PROBLEMS else ("hv",)):
            rows.append(dict(problem=p, method=m, label=LABELS[m], budget=b, total_evals=runs[0]["total_evals"],
                             metric=metric, scale="reference_ratio" if metric == "hv" and p in PROBLEMS else "original",
                             **stats([r[metric] for r in runs]), n_total=len(runs)))
    return rows


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def plot_pages(rows, out_dir):
    lut = {(r["problem"], r["budget"], r["method"], r["metric"]): r for r in rows}
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True, "grid.alpha": .22, "pdf.fonttype": 42})
    with PdfPages(out_dir / "budget_response.pdf") as pdf:
        for p in PROBLEMS + ("ED-Staff-24", "Microgrid-BESS-24"):
            synthetic = p in PROBLEMS
            methods, metrics = (METHODS, ("hv", "igd")) if synthetic else (ENG_METHODS, ("hv",))
            fig = plt.figure(figsize=(11.7, 8.3))
            axes = [fig.add_axes([.08, .40, .39, .44]), fig.add_axes([.57, .40, .39, .44])] if synthetic else [fig.add_axes([.10, .32, .85, .52])]
            for ax, metric in zip(axes, metrics):
                for m in methods:
                    series = [lut[p, b, m, metric] for b in BUDGETS]
                    factor = 100 if synthetic and metric == "hv" else 1
                    x = np.array([r["total_evals"] for r in series])
                    y = np.array([np.nan if r["mean"] is None else factor * r["mean"] for r in series])
                    se = np.array([np.nan if r["se"] is None else factor * r["se"] for r in series])
                    ax.plot(x, y, marker=MARKERS[m], color=COLORS[m], label=LABELS[m],
                            lw=2.4 if m == "S-HetMOO" else 1.2, ms=5,
                            zorder=10 if m == "S-HetMOO" else 3)
                    valid = np.isfinite(se)
                    ax.errorbar(x[valid], y[valid], yerr=se[valid], fmt="none", color=COLORS[m], capsize=3, lw=.9)
                ax.set_xlabel("Actual optimization evaluations")
                ax.set_xticks(BUDGETS)
                if metric == "igd" or not synthetic:
                    ax.set_ylim(bottom=0)
                else:
                    lower, upper = ax.get_ylim()
                    ax.set_ylim(max(0, lower), upper)
                ax.set_ylabel("Feasible HV / reference HV (%)" if synthetic and metric == "hv" else
                              "IGD (original objective scale)" if metric == "igd" else "Strict OOS feasible HV")
                ax.set_title("Hypervolume (larger is better)" if metric == "hv" else "IGD (smaller is better)")
            fig.suptitle(p, y=.97, fontsize=16)
            fig.text(.5, .91, "Mean +/- SE across 20 paired macroreplications at each budget.\nSeparate complete runs for each budget; connecting lines are not within-run trajectories.", ha="center", fontsize=10)
            fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(.5, .265 if synthetic else .14), ncol=3, frameon=False, fontsize=9)
            if synthetic:
                if all(lut[p, b, m, "igd"]["n_valid"] == 20 for b, m in product(BUDGETS, methods)):
                    fig.text(.5, .18, "IGD: n = 20 valid runs for every method and budget.", ha="center", fontsize=10)
                    reference = ("Shared deterministic approximate reference front" if "Spectral" in p
                                 else "Enumerated feasible reference front")
                    fig.text(.5, .13, reference + "; identical reference set for every method and budget.",
                             ha="center", fontsize=9)
                else:
                    fig.text(.5, .245, "IGD is conditional on a nonempty feasible set; missing IGD is not replaced by zero.", ha="center", fontsize=9)
                    ax_table = fig.add_axes([.18, .025, .64, .205]); ax_table.axis("off")
                    cells = [[LABELS[m]] + [f"{lut[p, b, m, 'igd']['n_valid']}/20" for b in BUDGETS] for m in methods]
                    table = ax_table.table(cellText=cells, colLabels=["IGD valid runs", "N = 300", "N = 500", "N = 800"],
                                          colWidths=[.49, .17, .17, .17], loc="center", cellLoc="center")
                    table.auto_set_font_size(False); table.set_fontsize(8); table.scale(1, .96)
                    fig.text(.5, .005, "Reference: " + ("shared deterministic approximate front" if "Spectral" in p
                             else "enumerated feasible front"), ha="center", fontsize=8)
            else:
                fig.text(.5, .075, "Feasibility uses estimated physical exceedance <= 5%; objectives use OOS sample means.\n1,000 independent scenarios per returned plan; OOS evaluations are excluded from the horizontal axis.", ha="center", fontsize=10)
            pdf.savefig(fig)
            plt.close(fig)


def write_comparison(rows, groups, path):
    def fmt(value):
        return "NA" if value is None else f"{value:.6g}"
    lut = {(r["problem"], r["budget"], r["method"], r["metric"]): r for r in rows}
    lines = ["# Budget response of completed runs", "", "All comparisons are descriptive; no new significance tests. Synthetic HV is a reference ratio; engineering HV is strict OOS HV in its original scale. IGD retains the original objective scale and is conditional on a nonempty feasible set. These are separate complete runs, not trajectories. No cross-problem averages are taken.", "",
             "| Problem | Actual evaluations | S-HetMOO HV mean +/- SE | IGD mean +/- SE | IGD valid runs |",
             "|---|---:|---:|---:|---:|"]
    for p in PROBLEMS + ("ED-Staff-24", "Microgrid-BESS-24"):
        for b in BUDGETS:
            hv, igd = lut[p, b, "S-HetMOO", "hv"], lut.get((p, b, "S-HetMOO", "igd"))
            igd_text = f"{fmt(igd['mean'])} +/- {fmt(igd['se'])}" if igd else "Not available"
            n_text = f"{igd['n_valid']}/20" if igd else "Not applicable"
            lines.append(f"| {p} | {hv['total_evals']} | {fmt(hv['mean'])} +/- {fmt(hv['se'])} | {igd_text} | {n_text} |")
    lines += ["", "## N = 800 descriptive contrasts", "", "Differences are S-HetMOO minus comparator: positive HV and negative IGD favor S-HetMOO. HV uses all 20 paired seeds. IGD differences use only jointly finite pairs, whose counts are shown; excluded empty-feasible runs remain reported in igd_denominators.csv. Engineering problems have no reference-front IGD. GD is unavailable from the stored synthetic scalar records.", "",
              "| Problem | Comparator | Mean HV difference | Mean paired IGD difference | IGD pairs |",
              "|---|---|---:|---:|---:|"]
    for p in PROBLEMS + ("ED-Staff-24", "Microgrid-BESS-24"):
        base = {r["seed"]: r for r in groups[p, 800, "S-HetMOO"]}
        for m in (METHODS if p in PROBLEMS else ENG_METHODS)[1:]:
            other = {r["seed"]: r for r in groups[p, 800, m]}
            hv = stats([base[s]["hv"] - other[s]["hv"] for s in base])["mean"]
            diffs = [base[s]["igd"] - other[s]["igd"] for s in base if base[s]["igd"] is not None and other[s]["igd"] is not None]
            d = stats(diffs)
            n_pairs = f"{len(diffs)}/20" if p in PROBLEMS else "Not applicable"
            lines.append(f"| {p} | {LABELS[m]} | {fmt(hv)} | {fmt(d['mean'])} | {n_pairs} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results-root", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    audit = {"status": "running", "sources": [], "new_simulations": 0, "gd_computed": False}
    try:
        groups = load_groups(args.results_root, audit)
        rows = summarize(groups)
        write_csv(args.out_dir / "summary.csv", rows)
        denominators = [dict(problem=r["problem"], method=r["method"], label=r["label"], budget=r["budget"],
                             n_total=r["n_total"], n_valid=r["n_valid"], n_empty=r["n_total"]-r["n_valid"])
                        for r in rows if r["metric"] == "igd"]
        write_csv(args.out_dir / "igd_denominators.csv", denominators)
        plot_pages(rows, args.out_dir)
        write_comparison(rows, groups, args.out_dir / "budget_comparison.md")
        audit.update(status="passed", groups=len(groups), summary_rows=len(rows), pdf_pages=12,
                     statistical_tests=0, igd_normalized=False, empty_igd_imputed=False)
    except Exception as exc:
        audit.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        (args.out_dir / "audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "out_dir": str(args.out_dir), "pages": 12}), flush=True)


if __name__ == "__main__":
    main()
