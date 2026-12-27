"""Read-only OR-v10 evidence audit. No simulator or optimizer imports/calls."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.stats import wilcoxon


def holm(pvals):
    order = np.argsort(pvals)
    adjusted = np.zeros(len(pvals))
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[idx]))
        adjusted[idx] = running
    return adjusted.tolist()


def sensitivity(records, out):
    summaries, comparisons = [], []
    for label, exclude in [("original20", False), ("exclude_pilot5", True)]:
        selected = []
        for r in records:
            start = 6001 if r["problem"] == "ED-Staff-24" else 7001 if r["problem"] == "Microgrid-BESS-24" else 4000
            if not exclude or int(r["seed"]) not in range(start, start + 5):
                selected.append(r)
        buckets = defaultdict(list)
        for r in selected:
            buckets[(r["problem"], int(r["budget"]), r["method"])].append(r)
        for (problem, budget, method), rs in sorted(buckets.items()):
            eng = "n_oos" in rs[0]
            hv_key, cvr_key = ("oos_hv_strict", "oos_cvr_strict") if eng else ("hv_ratio", "cvr")
            feasible_key = "n_feas_strict" if eng else "n_feas"
            summaries.append({"sample": label, "problem": problem, "budget": budget,
                "method": method, "n": len(rs), "hv_mean": float(np.mean([r[hv_key] for r in rs])),
                "cvr_mean": float(np.mean([r[cvr_key] for r in rs])),
                "empty_return_n": sum(r["n_rec"] == 0 for r in rs),
                "no_feasible_return_n": sum(r[feasible_key] == 0 for r in rs),
                "gd_n": sum(r.get("gd_feas") is not None for r in rs),
                "igd_n": sum(r.get("igd_feas") is not None for r in rs)})
        for problem, budget in sorted({k[:2] for k in buckets}):
            anchors = ["S-HetMOO", "S-HetMOO-Safe"] if problem == "ED-Staff-24" else ["S-HetMOO"]
            for anchor in anchors:
                rs = buckets.get((problem, budget, anchor), [])
                if not rs:
                    continue
                eng = "n_oos" in rs[0]
                hv_key = "oos_hv_strict" if eng else "hv_ratio"
                base = {r["seed"]: r[hv_key] for r in rs}
                meta, pvals = [], []
                for other in sorted(k[2] for k in buckets if k[:2] == (problem, budget) and k[2] != anchor):
                    comp = {r["seed"]: r[hv_key] for r in buckets[(problem, budget, other)]}
                    common = sorted(set(base) & set(comp))
                    diff = np.array([base[s] - comp[s] for s in common])
                    zeros = np.all(np.abs(diff) < 1e-12) if eng else np.allclose(diff, 0.0)
                    pval = 1.0 if zeros else float(wilcoxon(diff, alternative="two-sided", zero_method="wilcox").pvalue)
                    pvals.append(pval)
                    meta.append({"sample": label, "problem": problem, "budget": budget,
                        "anchor": anchor, "vs_method": other, "n_paired": len(common),
                        "hv_diff_mean": float(np.mean(diff)), "wilcoxon_p": pval})
                for row, ap in zip(meta, holm(pvals)):
                    comparisons.append({**row, "holm_p": ap})
    for name, table in [("sensitivity_summary.csv", summaries), ("sensitivity_wilcoxon_holm.csv", comparisons)]:
        with (out / name).open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(table[0]))
            writer.writeheader()
            writer.writerows(table)


def pilot_evidence(root, out):
    data, keys = [], set()
    for path in sorted((root / "stage0_pilot_it2").glob("*.jsonl")):
        for r in rows(path):
            key = (r["problem"], r["budget"], r["method"], r["seed"])
            if key in keys:
                raise ValueError("Duplicate pilot identity: " + str(key))
            keys.add(key)
            data.append(r)
    groups = defaultdict(list)
    for r in data:
        groups[(r["problem"], r["budget"])].append(r)
    summary = {"n_records": len(data), "n_done_files": len(list((root / "stage0_pilot_it2").glob("*.done.json"))), "groups": []}
    for (problem, budget), rs in sorted(groups.items()):
        eng = "n_oos" in rs[0]
        hv, cvr = ("oos_hv_strict", "oos_cvr_strict") if eng else ("hv_ratio", "cvr")
        summary["groups"].append({"problem": problem, "budget": budget, "n": len(rs),
            "seeds": sorted(r["seed"] for r in rs),
            "hv_mean": float(np.mean([r[hv] for r in rs])),
            "cvr_mean": float(np.mean([r[cvr] for r in rs])),
            "rho3_mean": float(np.mean([r["extra"]["rho3"] for r in rs])),
            "s2_rep_mean": float(np.mean([r["extra"]["s2_rep"] for r in rs]))})
    (out / "PILOT_IT2_EXISTING_EVIDENCE.json").write_text(json.dumps(summary, indent=2) + "\n")


def rows(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--stage0", type=Path)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    ledger = json.loads((args.root / "MERGE_SUMMARY.json").read_text())
    groups = defaultdict(lambda: {"n_runs": 0, "optimization_calls": 0,
        "terminal_oos_calls": 0, "additional_trace_oos_calls": 0,
        "duplicated_final_trace_oos_calls": 0, "trace_snapshots": 0})
    checks = defaultdict(list)
    trace_runs = []
    covered = defaultdict(set)
    available = defaultdict(lambda: {"snapshots": 0, "no_feasible_return": 0, "empty_return": 0, "gd_valid": 0, "igd_valid": 0})
    all_records = []
    files = ["results_phase4_20seeds/phase4_runs.jsonl",
             "results_ed24_v23_20seeds/ed24_runs.jsonl",
             "results_microgrid24_caiso2024_20seeds/microgrid24_runs.jsonl"]
    for filename in files:
        for r in rows(args.root / filename):
            all_records.append(r)
            traces = (r.get("extra") or {}).get("trace", [])
            if not traces:
                continue
            identity = [r["problem"], r["method"], int(r["budget"]), int(r["seed"])]
            evs = [int(t["evals"]) for t in traces]
            if any(a >= b for a, b in zip(evs, evs[1:])):
                checks["nonincreasing_snapshot_counts"].append(identity)
            if evs[-1] != r["total_evals"] or max(evs) > r["total_evals"]:
                checks["endpoint_count_mismatch"].append(identity)
            for t in traces:
                covered[tuple(identity[:3] + [int(t["evals"]), t["stage"]])].add(identity[3])
                avail = available[tuple(identity[:3] + [int(t["evals"]), t["stage"]])]
                avail["snapshots"] += 1
                avail["no_feasible_return"] += t.get("n_feas_strict", t.get("n_feas", 0)) == 0
                avail["empty_return"] += t["n_rec"] == 0
                avail["gd_valid"] += t.get("gd_feas") is not None
                avail["igd_valid"] += t.get("igd_feas") is not None
            if "n_oos" not in r:
                if abs(traces[-1]["hv_ratio"] - r["hv_ratio"]) > 1e-6:
                    checks["synthetic_final_hv_mismatch"].append(identity)
                continue
            n_oos = int(r["n_oos"])
            additional = n_oos * sum(int(t["n_rec"]) for t in traces)
            final_duplicates = n_oos * sum(int(t["n_rec"]) for t in traces if t["stage"] == "final")
            if abs(traces[-1]["oos_hv_strict"] - r["oos_hv_strict"]) > 1e-6:
                checks["engineering_final_hv_mismatch"].append(identity)
            if int(r["oos_evals"]) != n_oos * int(r["n_rec"]):
                checks["terminal_oos_count_mismatch"].append(identity)
            key = (r["problem"], r["method"], int(r["budget"]))
            g = groups[key]
            g["n_runs"] += 1
            g["optimization_calls"] += int(r["total_evals"])
            g["terminal_oos_calls"] += int(r["oos_evals"])
            g["additional_trace_oos_calls"] += additional
            g["duplicated_final_trace_oos_calls"] += final_duplicates
            g["trace_snapshots"] += len(traces)
            trace_runs.append({"problem": r["problem"], "method": r["method"],
                "budget": r["budget"], "seed": r["seed"], "trace_n": len(traces),
                "additional_trace_oos_calls": additional,
                "duplicated_final_trace_oos_calls": final_duplicates})
    table = []
    for key, g in sorted(groups.items()):
        table.append({"problem": key[0], "method": key[1], "budget": key[2], **g,
            "actual_calls_with_trace": g["optimization_calls"] + g["terminal_oos_calls"] + g["additional_trace_oos_calls"]})
    extra = sum(x["additional_trace_oos_calls"] for x in table)
    dup = sum(x["duplicated_final_trace_oos_calls"] for x in table)
    base = ledger["response_costs"]["canonical_7160_matrix"]["physical_total_evals"]
    report = {"new_simulations": 0, "recorded_canonical_calls": base,
        "additional_trace_oos_calls": extra, "duplicate_final_trace_oos_calls": dup,
        "canonical_calls_including_trace_oos": base + extra,
        "scope": "Canonical executed runs only. Stage-0 development and earlier revision costs are separate.",
        "method": "Each engineering trace snapshot invokes evaluate_oos; final endpoint is evaluated again. Counts include both actual invocations.",
        "checks": dict(checks), "groups": table,
        "trace_coverage": [{"problem": k[0], "method": k[1], "budget": k[2],
            "evals": k[3], "stage": k[4], "n_seeds": len(v), "seeds": sorted(v), **available[k]} for k, v in sorted(covered.items())]}
    (args.out / "TRACE_COST_AUDIT.json").write_text(json.dumps(report, indent=2) + "\n")
    for name, data in [("trace_cost_groups.csv", table), ("trace_cost_runs.csv", trace_runs)]:
        with (args.out / name).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    print(json.dumps({k: report[k] for k in ["new_simulations", "recorded_canonical_calls", "additional_trace_oos_calls", "duplicate_final_trace_oos_calls", "canonical_calls_including_trace_oos", "checks"]}))
    sensitivity(all_records, args.out)
    if args.stage0:
        pilot_evidence(args.stage0, args.out)


if __name__ == "__main__":
    main()
