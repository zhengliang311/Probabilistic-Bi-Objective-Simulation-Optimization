"""Merge v7.2 and the six frozen comparators on the shared Slurm filesystem."""

import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
from cluster.fh_hetkg_dev_20261227 import analyze_dev_on_hpc as old
from cluster.fh_hetkg_dev_20261227.analyze_dev_on_hpc import (
    CELLS, DEV_SEEDS, EXTERNAL, METRICS, OPS_PROBLEMS, PARENT,
)
from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as v72
from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_mech_pilot as mech
from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_synth_pilot as synth
from s_hetmoo_v7_2.runner_v7_2 import (
    TIMERS, RESPONSE_FIELDS, V72_SOURCE_SHA256, _build_problem, check_seed, matches_fields,
    shard_binding, v72_source_sha256, validate_budget, validate_v72_record, validate_cvr, island_metrics,
)

R, S = "FH-HetKG-R", "FH-HetKG-S"
FACTORIAL = ("FH-HetKG-Control", "FH-HetKG-PriceOnly", "FH-HetKG-RewardOnly", R)
DIAGNOSTICS = (
    "hv_ratio", "gd_feas", "igd_feas", "n_rec", "n_admitted", "n_eligible", "n_replications",
    "n_seq_rep", "n_unique_designs", "basis_rate", "tau_eta3", "logvar3_rmse", "u_beta_certified",
    "w_T_final", "expert_logloss_G", "expert_logloss_T", "expert_logloss_agg", "copula_rho_final",
    "copula_logscore_gain", "dinkelbach_iters_mean", "rate_mean", "scenario_root_agreement",
    "expected_oos_pass_prob_mean", "prequential_D_var3", "prequential_D_tail", "two_cover_gap",
    "two_cover_gap_frechet", "two_cover_gap_frechet_opt", "omission_bound_mean", "lp_upper_gap_mean",
    "global_lp_gap_mean", "early_abandon_count", "released_capacity_total", "n_audits", "n_audit_repeats")
COUNTS = ("support_failure_count", "rebuild_interrupt_count", "fit_nonconverged_count",
          "linear_out_of_support_count", "admission_unresolved_count", "selected_fit_nonconverged_count",
          "inference_exception_count", "fixed_fallback_count")


def _cvr(r):
    # Match the frozen evaluator's penalty for an empty recommendation.
    n, failures = r["n_rec"], r["n_oos_viol"]
    if not 0 <= failures <= n:
        raise ValueError("Invalid violation counts")
    return Fraction(failures, n) if n else Fraction(1)


def exact_cvr(rows):
    """Equal seed weights. Keep each returned front's denominator separate."""
    return sum((_cvr(r) for r in rows), Fraction()) / len(rows)


def _check_environment(data):
    if (not all(data["environment"][k] for k in ("python", "numpy", "scipy", "cpu", "blas"))
            or any(lib["num_threads"] != 1 for lib in data["environment"]["blas"])):
        raise ValueError("incomplete environment")


def _validate_row(r, item, binding):
    check_seed(r["seed"])
    ops = item["problem"] in OPS_PROBLEMS
    if binding is not None:
        validate_v72_record(r, item, binding)
    else:
        if (any(r[k] != item[k] for k in ("problem", "budget", "method", "seed"))
                or r["_manifest_idx"] != item["idx"]):
            raise ValueError("historical run identity or budget mismatch")
        validate_budget(r)
        # Frozen comparators omit the integer violation count. Preserve any
        # recorded count so the shared validator can detect contradictions.
        r.setdefault("n_oos_viol", r["n_rec"] - r["n_feas_strict" if ops else "n_feas"])
        validate_cvr(r)
        if r["extra"].get("trace") or (ops and r["n_oos"] != item["n_oos"]):
            raise ValueError("historical evaluation protocol mismatch")
    if ops:
        # Both paths have reconciled the OOS counts, strict probabilities and CVR.
        r["hv"] = r["oos_hv_strict"]
        f = np.asarray(r["oos_f12"], dtype=float).reshape(-1, 2)
        if len(f) != r["n_rec"] or not np.isfinite(f).all():
            raise ValueError("incomplete OOS front")
        r["oos_f12"], r["oos_viol_probs"] = f, np.asarray(r["oos_viol_probs"], dtype=float)
    else:
        r["hv"] = r["hv_ratio"]
        # The synthetic evaluator stores one minus the feasible fraction.
        n, v_count = r["n_rec"], r["n_oos_viol"]
        if r["cvr"] != (1. - (n - v_count) / n if n else 1.):
            raise ValueError("CVR disagrees with recommendation counts")
    r["cvr"] = float(_cvr(r))
    values = [r[k] for k in (*METRICS, "wall_time_sec", "n_rec", "n_replications")]
    values += [r[k] for k in ("gd_feas", "igd_feas", "basis_rate", "tau_eta3", "logvar3_rmse")
               if r.get(k) is not None]
    if binding is None:
        r["n_admitted"] = r["extra"].get("n_admitted")
        r["n_seq_rep"] = r["extra"].get("n_seq_rep")
    else:
        _check_environment(r)
        values += [r[k] for k in (*DIAGNOSTICS, *COUNTS, "price_residual_max") if r.get(k) is not None]
        for k in RESPONSE_FIELDS:
            if len(r[k]) != 3:
                raise ValueError(f"missing response in {k}")
            values.extend(r[k])
        if not ops:
            values.append(r["logvar3_rmse"])
        if r["first_eligible_step"] is not None:
            values.append(r["first_eligible_step"])
        values += [r["wall_breakdown"][k] for k in TIMERS]
        if item["record_trace"] and not r["extra"].get("decision_trace"):
            raise ValueError("missing decision history")
        if r["basis_locked"] not in ("box", "spectral"):
            raise ValueError("invalid basis")
    if not all(map(math.isfinite, values)) or r["wall_time_sec"] <= 0:
        raise ValueError("missing or nonfinite metric")


def _load_records(manifest, shards, *, phase, cells):
    """Require the original full-range receipt even for mixed historical shards."""
    data = json.loads(manifest.read_text(encoding="utf-8"))
    baseline = phase == "frozen"
    if baseline:
        items = v72.frozen.build_items()
        if not matches_fields(data, dict(items=items, dev_seeds=DEV_SEEDS, n_items=len(items),
                                         name=v72.frozen.PROJECT)):
            raise ValueError("Frozen comparison panel mismatch")
        tasks = v72.frozen._shard_lpt(items)
        methods = {PARENT, *EXTERNAL}
    else:
        panel = v72.validate_panel(data)
        if phase != panel.phase:
            raise ValueError("Mismatched pilot phase")
        items = data["items"]
        methods = set(panel.methods)
        tasks = panel.shard_lpt(items)
    expected = {i["item_key"]: i for i in items if i["method"] in methods
                and (i["problem"], i["budget"]) in cells}
    issues = defaultdict(list)
    if not baseline:
        source_path = manifest.parent.parent / v72.SOURCE_MANIFEST.name
        source_id = V72_SOURCE_SHA256
        try:
            source = json.loads(source_path.read_text(encoding="utf-8"))
            dependencies = v72.verify_dependencies()
            if (source_id != v72_source_sha256(source) or source_id != source["v72_source_sha256"]
                    or not matches_fields(source, dependencies)):
                raise ValueError("source binding mismatch")
            for name in v72.CLUSTER_SOURCES:
                if source[name] != hashlib.sha256((v72.ROOT / name).read_bytes()).hexdigest():
                    raise ValueError(f"source mismatch for {name}")
        except (FileNotFoundError, KeyError, TypeError, ValueError) as exc:
            issues["invalid_source_manifest"].append(str(exc))
    records, seen, tags = [], set(), set()
    required = received = 0
    for task in tasks:
        args = task["cmd"].split()
        start, end = [int(args[args.index(k)+1]) for k in ("--start", "--end")]
        tag = f"shard_{start:05d}_{end:05d}"
        tags.add(tag)
        chunk = {i["item_key"] for i in items[start:end]}
        if chunk.isdisjoint(expected):
            continue
        required += 1
        receipt = shards / f"{tag}.done.json"
        try:
            done = json.loads(receipt.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            done = {}
        match = dict(shard=tag, start=start, end=end, completed=end-start, total=end-start)
        binding = None if baseline else shard_binding(items[start:end], source_id)
        if binding is not None:
            match.update(binding)
        try:
            if not matches_fields(done, match):
                raise ValueError("missing or invalid receipt")
            if not baseline:
                _check_environment(done)
            received += 1
        except (KeyError, TypeError, ValueError):
            issues["missing_or_invalid_receipts"].append(receipt.name)
        failure = shards / f"{tag}.failures.json"
        if failure.exists():
            issues["failures"].extend(i["item_key"] for i in json.loads(failure.read_text(encoding="utf-8"))
                                      if i["item_key"] in expected)
        path = shards / f"{tag}.jsonl"
        if not path.exists():
            continue
        for line in _lines(path):
            if not line.strip():
                continue
            key = tag
            try:
                r = json.loads(line)
                key = r["_item_key"]
                if key not in chunk:
                    issues["unexpected"].append(key)
                elif key in seen:
                    issues["duplicate"].append(key)
                elif key in expected:
                    seen.add(key)
                    _validate_row(r, expected[key], binding)
                    # Retain context for every interrupted delivery in the compact report.
                    if not baseline:
                        jobs = r["extra"]["per_decision"]
                        r["interrupts"] = [j for j in jobs if j["support_failure"] or j["rebuild_interrupt"]]
                        r["both_islands"] = r["extra"]["both_islands"]
                    elif r["problem"] not in OPS_PROBLEMS:
                        r.update(island_metrics(_build_problem(r["problem"]), r["recommended_x"], []))
                    del r["extra"]
                    for field in ("lambda_history", "w_T_history", "scenario_stability"):
                        r.pop(field, None)
                    records.append(r)
            except (KeyError, ValueError, TypeError) as exc:
                issues["invalid"].append(f"{key} ({exc})")
    for pattern in ("shard_*.jsonl", "shard_*.done.json", "shard_*.failures.json"):
        issues["unexpected"].extend(p.name for p in shards.glob(pattern) if p.name.split(".")[0] not in tags)
    issues["missing"] = sorted(expected.keys() - seen)
    cert = dict(expected=len(expected), found=len(seen), valid=len(records), required_receipts=required,
                valid_receipts=received, complete=not any(issues.values()))
    for name, entries in issues.items():
        if entries:
            cert[name + "_count"] = len(entries)
            cert[name + "_sample"] = entries[:5]
    return records, cert


def _lines(path):
    with path.open(encoding="utf-8") as stream:
        yield from stream


def _timings(runs):
    row = dict(n_runs=len(runs), over_250s=sum(r["wall_time_sec"] > 250 for r in runs))
    for key in ("wall_time_sec", *TIMERS):
        values = [r[key] if key == "wall_time_sec" else r.get("wall_breakdown", {}).get(key)
                  for r in runs]
        prefix = key if key == "wall_time_sec" else key + "_sec"
        for stat, fn in (("mean", np.mean), ("median", np.median),
                         ("p95", lambda x: np.percentile(x, 95)), ("max", max)):
            row[prefix + "_" + stat] = None if None in values else float(fn(values))
    return row


def _cell(p, b, method, runs):
    cvr = exact_cvr(runs)
    row = dict(problem=p, budget=b, method=method, n_seeds=len(runs),
               cvr_exact_num=cvr.numerator, cvr_exact_den=cvr.denominator, **_timings(runs))
    for metric in METRICS:
        values = [r[metric] for r in runs]
        row[metric + "_mean"] = float(cvr if metric == "cvr" else np.mean(values))
        row[metric + "_std"] = float(np.std(values, ddof=1))
    for key in DIAGNOSTICS:
        values = [r[key] for r in runs if r.get(key) is not None]
        row[key if key.endswith("_mean") else key + "_mean"] = float(np.mean(values)) if values else None
    for key in COUNTS:
        row[key] = sum(r[key] for r in runs) if all(key in r for r in runs) else None
    for key in ("price_residual_max", "left_last_lost_step"):
        row[key] = max((r[key] for r in runs if r.get(key) is not None), default=None)
    for key in ("n_admitted", "left_retained", "both_islands"):
        values = [r[key] for r in runs if r.get(key) is not None]
        if key == "n_admitted":
            row["n_admitted_zero_count"] = values.count(0) if values else None
        else:
            row[key + "_count"] = sum(values) if values else None
    row["hv95_count"] = sum(r["hv"] >= .95 for r in runs) if p not in OPS_PROBLEMS else None
    row["hv99_count"] = sum(r["hv"] >= .99 for r in runs) if p not in OPS_PROBLEMS else None
    return row


def _contrast(p, b, arms, weights):
    """A contrast of aligned seed outcomes. Positive CVR differences are adverse."""
    row = dict(problem=p, budget=b, n_paired=len(DEV_SEEDS))
    for metric in METRICS:
        diffs = []
        for i in range(len(DEV_SEEDS)):
            pairs = [(arms[m][i], c) for m, c in weights.items()]
            if metric == "cvr":
                diffs.append(sum(_cvr(r) * c for r, c in pairs))
            else:
                diffs.append(math.fsum(r[metric] * c for r, c in pairs))
        mean = sum(diffs) / len(diffs)
        if metric == "cvr":
            row.update(cvr_diff_num=mean.numerator, cvr_diff_den=mean.denominator)
        x = np.asarray(diffs, dtype=float)
        row[metric + "_diff"] = float(mean)
        row[metric + "_p"] = old._signed_rank_p(x)
        row[metric + "_wins"] = int(np.sum(x < 0 if metric == "cvr" else x > 0))
        row[metric + "_ties"] = int(np.sum(x == 0))
        row[metric + "_losses"] = len(x) - row[metric + "_ties"] - row[metric + "_wins"]
        if p in OPS_PROBLEMS:
            loo = [float((sum(diffs) - d) / (len(diffs) - 1)) if metric == "cvr"
                   else math.fsum(diffs[:i] + diffs[i+1:]) / (len(diffs) - 1)
                   for i, d in enumerate(diffs)]
            for seed, value in zip(DEV_SEEDS, loo):
                row[f"{metric}_without_{seed}"] = value
            row[metric + "_loo_min"], row[metric + "_loo_max"] = min(loo), max(loo)
    return row


def _holm(family):
    for k in METRICS:
        adjusted = 0.
        for i, row in enumerate(sorted(family, key=lambda x: x[k + "_p"])):
            adjusted = max(adjusted, min(1., (len(family) - i) * row[k + "_p"]))
            row[k + "_holm"] = adjusted


def _summarize(records):
    groups = defaultdict(lambda: defaultdict(list))
    for r in records:
        groups[r["problem"], r["budget"]][r["method"]].append(r)
    summary, comparisons, factorial = {}, {}, {}
    for (p, b), arms in sorted(groups.items()):
        for method, runs in sorted(arms.items()):
            runs.sort(key=lambda r: r["seed"])
            if [r["seed"] for r in runs] != DEV_SEEDS:
                raise ValueError("Incomplete or duplicated paired seed group")
            summary[p, b, method] = _cell(p, b, method, runs)
        for method in (R, S, R + "-Joint"):
            if method not in arms:
                continue
            family = []
            for rival in sorted(arms):
                if rival == method or (method == R + "-Joint" and rival != R + "-Joint0"):
                    continue
                row = _contrast(p, b, arms, {method: 1, rival: -1})
                row.update(method=method, comparator=rival)
                family.append(row)
                comparisons[p, b, method, rival] = row
            _holm(family)
        if set(FACTORIAL) <= arms.keys():
            family = []
            # Order is Control, PriceOnly, RewardOnly, R. Main effects
            # average over the other factor. Interaction is difference in differences.
            for effect, coeffs, denom in (("report", (-1, -1, 1, 1), 2),
                                         ("rate", (-1, 1, -1, 1), 2),
                                         ("interaction", (1, -1, -1, 1), 1)):
                weights = {m: Fraction(c, denom) for m, c in zip(FACTORIAL, coeffs)}
                row = _contrast(p, b, arms, weights)
                row["effect"] = effect
                family.append(row)
                factorial[p, b, effect] = row
            _holm(family)
    return summary, comparisons, factorial


def _recourse(summary, comparisons):
    results = {}
    for route in (R, S):
        for rival in (route + "-Commit", route + "-OneDraw"):
            for p in OPS_PROBLEMS:
                key = p, 800, route, rival
                if key not in comparisons:
                    continue
                row = comparisons[key]
                results[f"{p} {route} vs {rival}"] = (
                    row["hv_diff"] > 0 and row["u_beta_diff"] > 0 and row["cvr_diff_num"] <= 0
                    and row["u_beta_loo_min"] > 0 and summary[p, 800, route]["n_admitted_zero_count"] == 0)
    return results


def _gates(summary, comparisons, pooled):
    """Full Stage-2E criteria for the registered flagship only."""
    operational, ablations, gauss, hom = [], [], [], []
    for (p, b, method, rival), row in comparisons.items():
        if method != R:
            continue
        dh, du, dc = row["hv_diff"], row["u_beta_diff"], row["cvr_diff_num"]
        if p in OPS_PROBLEMS:
            if rival in (PARENT, R + "-FixedStage"):
                operational.append(dh >= 0 and du > 0 and dc < 0)
            if rival in EXTERNAL and b == 800:
                operational.append(dh > 0 and du > 0 and dc <= 0)
            if rival == R + "-Hom":
                hom.append(dh > 0 and du > 0)
        if rival in {R + "-" + x for x in ("Hom", "Gauss", "FixedStage", "Unrep", "NoBasis")}:
            ablations.append(dh < 0 and du < 0)
        if rival == R + "-Gauss" and p in (*OPS_PROBLEMS, "HD-Skewed-20"):
            gauss.append(dh > 0 and dc < 0)
    if (len(operational), len(ablations), len(gauss), len(hom)) != (22, 73, 8, 6):
        raise ValueError("Incomplete registered development contrasts")
    islands = all(summary["Het-RZDT2", b, R]["hv_mean"] > max(
        .92, *(summary["Het-RZDT2", b, m]["hv_mean"] for m in (PARENT, "SAASBO-cMOO", R + "-Hom")))
        for b in (300, 500, 800))
    null = True
    for b in (300, 500):
        row = summary["Homo-Null-20", b, R]
        gap = comparisons["Homo-Null-20", b, R, R + "-Hom"]["hv_diff"]
        null &= abs(gap) < .01 and Fraction(row["cvr_exact_num"], row["cvr_exact_den"]) <= Fraction(1, 100)
    spectral = all(summary["HD-Spectral-30", b, R]["logvar3_rmse_mean"] <= target
                   for b, target in ((300, .35), (500, .33)))
    wall = pooled[R]["wall_time_sec_mean"]
    checks = dict(G1=all(operational), G2=islands,
                  G3=not any(ablations) and all(gauss) and all(hom) and null and spectral,
                  G4=wall < 150 and pooled[PARENT]["wall_time_sec_mean"] >= 4 * wall)
    return dict({k: "PASS" if v else "FAIL" for k, v in checks.items()}, G5="PENDING",
                operational_wins=sum(operational), joint_inversions=sum(ablations), null=null,
                gauss_wins=sum(gauss), hom_wins=sum(hom), spectral=spectral, under_100s=wall < 100)


def _write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _report(cert, summary):
    lines = [f"# FH-HetKG v7.2 {cert['phase']} results", "",
             f"{cert['valid']} valid runs out of {cert['expected']} expected. "
             "Operational HV uses strict held-out feasibility. Synthetic HV is the analytic ratio.",
             "", "## Development criteria", ""]
    lines.extend(f"- {k} {v}" for k, v in cert["gates"].items())
    if not cert["complete"]:
        lines.append("Incomplete results or receipts. See the merge certificate for affected runs.")
        return "\n".join(lines) + "\n"
    lines += ["", "## Paired outcomes", "",
              "| Problem | Budget | Method | HV | CVR | Utility | Certified utility | Mean seconds | p95 | Max |",
              "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for (p, b, m), row in summary.items():
        c = Fraction(row["cvr_exact_num"], row["cvr_exact_den"])
        u = row["u_beta_certified_mean"]
        certified = "—" if u is None else f"{u:.6g}"
        lines.append(f"| {p} | {b} | {m} | {row['hv_mean']:.6g} | {c} | {row['u_beta_mean']:.6g} | "
                     f"{certified} | {row['wall_time_sec_mean']:.4g} | {row['wall_time_sec_p95']:.4g} | "
                     f"{row['wall_time_sec_max']:.4g} |")
    lines += ["", "## Operational recourse at 800 calls", "",
              "The screen requires higher HV and utility, no CVR increase, no fallback on the tested route "
              "and positive paired utility after every single seed deletion.", ""]
    lines.extend(f"- {k} {'met' if v else 'missed'}" for k, v in cert["recourse"].items())
    lines += ["", "## Interpretation", "",
              "CVR gives equal weight to each seed's exact violation fraction. "
              "Certified utility assigns zero to fallback reports. Paired contrasts subtract the comparator. "
              "The two factorial main effects average over the other factor. Interaction equals "
              "R minus PriceOnly minus RewardOnly plus Control. Signed ranks use exact sign permutations "
              "with Holm correction per cell, metric and comparison family.",
              f"Individual times above 250 seconds occurred in {len(cert['over_250s'])} runs. "
              "The merge certificate lists every affected run and pooled 800-call timing quantiles."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("mech", "synth", "ident", "dev"), default="mech",
                        help="ident joins disjoint mech and synth cells under one source ID")
    parser.add_argument("--manifest", type=Path, help="Mechanism manifest for ident")
    parser.add_argument("--shards-dir", type=Path, help="Mechanism results for ident")
    parser.add_argument("--synth-manifest", type=Path, help="Custom synthetic panel in ident")
    parser.add_argument("--synth-shards-dir", type=Path)
    parser.add_argument("--baseline-shards-dir", type=Path, default=Path(v72.frozen.REMOTE_RESULTS))
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    first = {"mech": mech, "synth": synth, "dev": v72, "ident": mech}[args.phase]
    shards = args.shards_dir or Path(first.REMOTE_RESULTS)
    out = args.out_dir or shards / ("ident_analysis" if args.phase == "ident" else "analysis")
    sources = [(first, args.manifest or first.MANIFEST, shards)]
    if args.phase == "ident":
        sources.append((synth, args.synth_manifest or synth.MANIFEST,
                        args.synth_shards_dir or Path(synth.REMOTE_RESULTS)))
    cells, new, receipts = set(), [], {}
    for builder, manifest, folder in sources:
        phase = builder.PANEL.phase
        rows, receipts[phase] = _load_records(manifest, folder, phase=phase, cells=builder.PANEL.cells)
        new.extend(rows)
        cells.update(builder.PANEL.cells)
    prior, receipts["frozen"] = _load_records(v72.frozen.MANIFEST, args.baseline_shards_dir,
                                              phase="frozen", cells=cells)
    records = new + prior
    expected = sum(r["expected"] for r in receipts.values())
    complete = all(r["complete"] for r in receipts.values()) and len(records) == expected
    cert = dict(phase=args.phase, dev_seeds=DEV_SEEDS, v72_source_sha256=V72_SOURCE_SHA256,
                cohorts=receipts, expected=expected, valid=len(records), complete=complete,
                gates=dict(G1="WITHHELD", G2="WITHHELD", G3="WITHHELD", G4="WITHHELD", G5="PENDING"))
    summary = {}
    out.mkdir(parents=True, exist_ok=True)
    stem = "v7_2_" + args.phase
    if complete:
        if any(p in OPS_PROBLEMS for p, b in cells):
            cert["ops_refs"] = old._pool_operational(records)
        summary, comparisons, factorial = _summarize(records)
        cert["recourse"] = _recourse(summary, comparisons)
        timed = defaultdict(list)
        for r in records:
            if r["budget"] == 800:
                timed[r["method"]].append(r)
        cert["pooled_b800"] = {m: _timings(runs) for m, runs in timed.items()}
        cert["over_250s"] = {r["_item_key"]: r["wall_time_sec"] for r in records if r["wall_time_sec"] > 250}
        cert["diagnostics"] = {key: sum(r[key] for r in new) for key in COUNTS}
        if args.phase == "dev":
            cert["gates"] = _gates(summary, comparisons, cert["pooled_b800"])
        for name, table in (("summary", summary), ("paired", comparisons), ("factorial", factorial)):
            _write_csv(out / f"{stem}_{name}.csv", list(table.values()))
        compact = ("_item_key", "problem", "budget", "method", "seed", "hv", "u_beta",
                   "u_beta_certified", "n_oos_viol", "n_rec", "cvr", "wall_time_sec",
                   "left_last_lost_step", "left_retained", "both_islands", "scenario_root_agreement",
                   "expected_oos_pass_prob_mean", "w_T_final", "copula_rho_final", "copula_logscore_gain",
                   "price_residual_max", "dinkelbach_iters_mean", "rate_mean", *COUNTS)
        _write_csv(out / f"{stem}_runs.csv", [{k: r.get(k) for k in compact} for r in records])
        _write_csv(out / f"{stem}_interrupts.csv",
                   [dict(item_key=r["_item_key"], **job) for r in new for job in r["interrupts"]])
    report = _report(cert, summary)
    (out / f"{stem.upper()}_GATE_REPORT.md").write_text(report, encoding="utf-8")
    data = json.dumps(cert, indent=2, allow_nan=False)
    (out / f"MERGE_CERT_{stem}.json").write_text(data + "\n", encoding="utf-8")
    print(data)
    if not complete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()


