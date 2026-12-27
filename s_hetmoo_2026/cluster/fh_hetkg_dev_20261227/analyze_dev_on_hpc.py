"""Merge the development panel on the shared filesystem and report G1 through G4."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cluster.fh_hetkg_dev_20261227.build_dev_pilot import (
    CELLS, CORE_METHODS, DEV_SEEDS, MANIFEST, OPS_PROBLEMS, REMOTE_RESULTS, _shard_lpt, build_items,
)
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
from phase0_tan_errata.problems import compute_gd, compute_hv_2d, compute_igd, pareto_nondominated_mask


FH = "FH-HetKG"
PARENT = "SHetKG"
ABLATIONS = {f"{FH}-{name}" for name in ("Hom", "Gauss", "Unrep", "FixedStage", "NoBasis")}
EXTERNAL = [m for m in CORE_METHODS if m != PARENT and not m.startswith(FH)]
METRICS = ("hv", "cvr", "u_beta")


def _missing_done_receipts(items, shards):
    """Require a matching terminal receipt for each contiguous panel task."""
    plan = Path(__file__).with_name("dev_panel_93_tasks.jsonl")
    # The remote source bundle includes the task builder but omits the task JSONL.
    tasks = ([json.loads(line) for line in plan.read_text(encoding="utf-8").splitlines()]
             if plan.exists() else _shard_lpt(items))
    unexpected = set(shards.glob("shard_*.done.json"))
    invalid = []
    cursor = 0
    for task in tasks:
        args = task["cmd"].split()
        start = int(args[args.index("--start") + 1])
        end = int(args[args.index("--end") + 1])
        tag = f"shard_{start:05d}_{end:05d}"
        path = shards / f"{tag}.done.json"
        unexpected.discard(path)
        contiguous = start == cursor and start < end <= len(items)
        cursor = end
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            receipt = None
        if (not contiguous or not isinstance(receipt, dict)
                or receipt.get("shard", tag) != tag
                or receipt.get("start") != start or receipt.get("end") != end
                or receipt.get("completed") != end - start or receipt.get("total") != end - start):
            invalid.append(path.name)
    if cursor != len(items):
        invalid.append(f"Panel ends at {cursor}, expected {len(items)}")
    return invalid + sorted(path.name for path in unexpected)


def _load_records(manifest, shards):
    panel = json.loads(manifest.read_text(encoding="utf-8"))
    if panel["items"] != build_items() or panel["dev_seeds"] != DEV_SEEDS:
        raise ValueError("The manifest differs from the development panel")
    expected = {item["item_key"]: item for item in panel["items"]}
    records, seen = {}, set()
    issues = defaultdict(list)
    paths = sorted(shards.glob("shard_*.jsonl"))
    for path in paths:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if not line.strip():
                    continue
                r = json.loads(line)
                key = r["_item_key"]
                if key not in expected:
                    issues["unexpected"].append(key)
                    continue
                if key in seen:
                    issues["duplicate"].append(key)
                    continue
                seen.add(key)
                item = expected[key]
                ops = item["problem"] in OPS_PROBLEMS
                if (any(r.get(k) != item[k] for k in ("problem", "budget", "method", "seed"))
                        or r.get("_manifest_idx") != item["idx"] or r.get("total_evals") != item["budget"]
                        or (ops and r.get("n_oos") != item["n_oos"]) or r["extra"].get("trace")):
                    issues["mismatch"].append(key)
                    continue
                r["hv"] = r.get("oos_hv_strict" if ops else "hv_ratio")
                if ops:
                    r["cvr"] = r.get("oos_cvr_strict")
                    f = np.asarray(r["oos_f12"], dtype=float).reshape(-1, 2)
                    v = np.asarray(r["oos_viol_probs"], dtype=float)
                    if len(f) != r["n_rec"] or v.shape != (len(f),):
                        issues["mismatch"].append(key)
                        continue
                    r["oos_f12"], r["oos_viol_probs"] = f, v
                required = [r.get(k) for k in (*METRICS, "wall_time_sec", "n_rec", "n_replications")]
                optional = [r.get(k) for k in ("gd_feas", "igd_feas", "basis_rate", "tau_eta3", "logvar3_rmse")]
                if (not all(x is not None and math.isfinite(x) for x in required)
                        or any(x is not None and not math.isfinite(x) for x in optional)
                        or (ops and not (np.isfinite(f).all() and np.isfinite(v).all()))):
                    issues["nan"].append(key)
                    continue
                r["n_admitted"] = r["extra"].get("n_admitted")
                r["n_seq_rep"] = r["extra"].get("n_seq_rep")
                records[key] = r

    for path in shards.glob("shard_*.failures.json"):
        issues["failure"].extend(row["item_key"] for row in json.loads(path.read_text(encoding="utf-8")))
    issues["missing"] = sorted(expected.keys() - seen)
    issues["missing_done_receipts"] = _missing_done_receipts(panel["items"], shards)
    cert = dict(expected=len(expected), found=len(seen), valid=len(records), shards=len(paths),
                dev_seeds=DEV_SEEDS, complete=not any(issues.values()))
    for name in ("missing", "duplicate", "unexpected", "mismatch", "nan", "failure", "missing_done_receipts"):
        cert[name + "_count"] = len(issues[name])
        if issues[name]:
            cert[name + "_sample"] = issues[name][:5]
    return list(records.values()), cert


def _pool_operational(records):
    """One strict OOS reference per problem across all methods, budgets and seeds."""
    refs = {}
    for p in (EDStaffing24Problem(), MicrogridBESS24Problem()):
        rows = [r for r in records if r["problem"] == p.name]
        fronts = []
        for r in rows:
            f = r["oos_f12"]
            f = f[(r["oos_viol_probs"] <= p.alpha) & np.all(f < p.hv_ref, axis=1)]
            fronts.append(f[pareto_nondominated_mask(f)])
        points = np.unique(np.vstack(fronts), axis=0)
        ref = points[pareto_nondominated_mask(points)]
        hv = float(compute_hv_2d(ref, p.hv_ref))
        refs[p.name] = dict(hv_ref=p.hv_ref, pooled_ref_hv=hv, n_points=len(ref), n_runs=len(rows))
        for r, front in zip(rows, fronts):
            r["hv_ratio"] = r["hv"] / hv if hv else None
            if len(front):
                r["gd_feas"] = compute_gd(front, ref)
                r["igd_feas"] = compute_igd(front, ref)
    return refs


def _signed_rank_p(diff):
    """Exact two-sided paired test over at most 32 sign assignments, including ties."""
    d = diff[diff != 0]
    if not len(d):
        return 1.
    ranks = rankdata(abs(d))
    observed = abs(np.sign(d) @ ranks)
    signs = np.array(list(product((-1, 1), repeat=len(d))))
    return float(np.mean(abs(signs @ ranks) >= observed))


def _summarize(records):
    groups = defaultdict(list)
    for r in records:
        groups[r["problem"], r["budget"], r["method"]].append(r)
    summary, comparisons, samples = {}, {}, {}
    for key, runs in sorted(groups.items()):
        p, b, method = key
        runs.sort(key=lambda r: r["seed"])
        row = dict(problem=p, budget=b, method=method, n_seeds=len(runs))
        samples[key] = {k: np.array([r[k] for r in runs]) for k in METRICS}
        for k, x in samples[key].items():
            row[k + "_mean"] = float(x.mean())
            row[k + "_std"] = float(x.std(ddof=1))
        for k in ("hv_ratio", "gd_feas", "igd_feas", "wall_time_sec", "n_rec", "n_admitted",
                  "n_replications", "n_seq_rep", "basis_rate", "tau_eta3", "logvar3_rmse"):
            x = [r[k] for r in runs if r.get(k) is not None]
            row[k + "_mean"] = float(np.mean(x)) if x else None
            if k == "gd_feas":
                row["distance_n"] = len(x)
            if k in ("n_admitted", "tau_eta3"):
                row[k + "_zero_count"] = x.count(0) if x else None
        summary[key] = row

    for p, b in CELLS:
        family = []
        for key in sorted(k for k in groups if k[:2] == (p, b) and k[2] != FH):
            row = dict(problem=p, budget=b, comparator=key[2], n_paired=len(DEV_SEEDS))
            for k in METRICS:
                diff = samples[p, b, FH][k] - samples[key][k]
                row[k + "_diff"] = float(diff.mean())
                row[k + "_p"] = _signed_rank_p(diff)
                row[k + "_wins"] = int(np.sum(diff < 0 if k == "cvr" else diff > 0))
            family.append(row)
            comparisons[key] = row
        for k in METRICS:
            adjusted = 0.
            for i, row in enumerate(sorted(family, key=lambda x: x[k + "_p"])):
                adjusted = max(adjusted, min(1., (len(family) - i) * row[k + "_p"]))
                row[k + "_holm"] = adjusted
    return summary, comparisons


def _gate_report(summary, comparisons):
    """Evaluate the roadmap on unrounded paired differences and cell means."""
    lines = [
        "# FH-HetKG development panel", "",
        f"Complete panel of {len(summary)} groups and {len(comparisons)} paired comparisons "
        "on seeds 100 through 104. Differences subtract the comparator from FH-HetKG.",
        "Operational HV and CVR use strict OOS feasibility. Operational HV ratios and distances "
        "use the pooled feasible front. Synthetic HV uses the analytic reference ratio. "
        "Utility is the runner's realized U_beta. Signed-rank p-values use exact sign permutations "
        "and Holm adjustment within each problem, budget and metric.", "",
    ]
    status = {}
    losses, review = [], []
    for (p, b, m), row in comparisons.items():
        if p not in OPS_PROBLEMS:
            continue
        dh, du, dc = (row[k + "_diff"] for k in ("hv", "u_beta", "cvr"))
        label = f"{p} N={b} vs {m} (HV {dh:+.5g}, U {du:+.5g}, CVR {dc:+.5g})"
        if m in (PARENT, FH + "-FixedStage"):
            if du <= 0 or dc >= 0:
                losses.append(label)
            elif dh < 0:
                review.append(label)
        elif b == 800 and m in EXTERNAL and (dh <= 0 or du <= 0 or dc > 0):
            losses.append(label)
    status["G1"] = "FAIL" if losses else "REVIEW" if review else "PASS"
    lines += [f"## G1  Operational comparisons  {status['G1']}", "",
              "Against SHetKG and FixedStage, require at least equal mean HV, higher utility "
              "and lower CVR in each cell. At N=800, count an external win as higher HV and "
              "utility with no increase in CVR.",
              f"Failed comparisons {len(losses)} of 22. Unresolved HV matches {len(review)}."]
    lines += ["- Failed against " + item for item in losses]
    lines += ["- HV match unresolved for " + item for item in review]

    details, disconnected_ok = [], True
    for b in (300, 500, 800):
        p = "Het-RZDT2"
        hv = summary[p, b, FH]["hv_mean"]
        rivals = ("SAASBO-cMOO", PARENT, FH + "-Hom")
        best = max(rivals, key=lambda m: summary[p, b, m]["hv_mean"])
        other = summary[p, b, best]["hv_mean"]
        passed = hv > max(.92, other)
        disconnected_ok &= passed
        outcome = "PASS" if passed else "FAIL"
        details.append(f"- {outcome} at N={b} with HV {hv:.3%} against {best} at {other:.3%}.")
    status["G2"] = "PASS" if disconnected_ok else "FAIL"
    lines += ["", f"## G2  Disconnected front  {status['G2']}", "",
              "Het-RZDT2 mean HV must exceed 92% and the best of SAASBO, SHetKG and Hom.", *details]

    ablations = {k: row for k, row in comparisons.items() if k[2] in ABLATIONS}
    inversions = [f"{p} N={b} vs {m}" for (p, b, m), row in ablations.items()
                  if row["hv_diff"] < 0 and row["u_beta_diff"] < 0]
    null_ok = True
    details = []
    for b in (300, 500):
        p = "Homo-Null-20"
        gap = abs(comparisons[p, b, FH + "-Hom"]["hv_diff"])
        control = summary[p, b, FH]
        cvr = control["cvr_mean"]
        null_ok &= gap < .01 and cvr <= .01
        zeros = control["tau_eta3_zero_count"]
        details.append(f"- {p} at N={b} has an absolute HV gap of {gap:.3%} and CVR of {cvr:.3%}. "
                       f"The constraint variance model selected zero amplitude in {zeros} of 5 runs.")
    status["G3"] = "PASS" if not inversions and null_ok else "FAIL"
    lines += ["", f"## G3  Ablations and null control  {status['G3']}", "",
              f"Higher HV and utility for an ablation in {len(inversions)} of {len(ablations)} "
              "comparisons. The null control requires an HV gap below one percentage point "
              "against Hom and CVR at most 1%.", *details]
    lines += ["- Joint inversion on " + item for item in inversions]

    def time_at_800(method):
        return np.mean([summary[p, b, method]["wall_time_sec_mean"] for p, b in CELLS if b == 800])

    wall, parent = time_at_800(FH), time_at_800(PARENT)
    speedup = parent / wall if wall > 0 else 0.
    status["G4_timing"] = "PASS" if wall < 300 and speedup >= 4 else "FAIL"
    lines += ["", f"## G4  Timing  {status['G4_timing']}", "",
              f"Mean search time over 15 matched N=800 runs was {wall:.3f} s for FH-HetKG "
              f"and {parent:.3f} s for SHetKG. Speedup was {speedup:.3f}x. "
              "Targets are under 300 s and at least 4x.", "",
              "## Limitations", "",
              "Five paired seeds and no prespecified equivalence margin leave lower mean HV "
              "unresolved for statistical matching. The G4 assessment of ad hoc threshold "
              "cascades requires source review separately from timing."]
    return status, "\n".join(lines) + "\n"


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        if not rows:
            return
        writer = csv.DictWriter(stream, fieldnames=list(next(iter(rows.values()))))
        writer.writeheader()
        for row in rows.values():
            writer.writerow({k: f"{v:.8g}" if isinstance(v, float) else v for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--shards-dir", type=Path, default=Path(REMOTE_RESULTS))
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    out = args.out_dir or args.shards_dir / "analysis"
    records, cert = _load_records(args.manifest, args.shards_dir)
    if cert["complete"]:
        cert["ops_refs"] = _pool_operational(records)
        summary, comparisons = _summarize(records)
        cert["gates"], report = _gate_report(summary, comparisons)
    else:
        summary, comparisons = {}, {}
    out.mkdir(parents=True, exist_ok=True)
    _write_csv(out / "dev_summary.csv", summary)
    _write_csv(out / "dev_vs_fh_hetkg.csv", comparisons)
    report_path = out / "DEV_GATE_REPORT.md"
    if cert["complete"]:
        report_path.write_text(report, encoding="utf-8")
    else:
        report_path.unlink(missing_ok=True)
    data = json.dumps(cert, indent=2, allow_nan=False)
    (out / "MERGE_CERT_dev.json").write_text(data + "\n", encoding="utf-8")
    print(data)
    if not cert["complete"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
