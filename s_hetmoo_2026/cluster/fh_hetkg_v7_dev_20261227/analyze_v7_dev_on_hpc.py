"""Merge v7 and the six frozen comparators on the shared Slurm filesystem."""

import argparse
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
    ABLATIONS, CELLS, DEV_SEEDS, EXTERNAL, FH, METRICS, OPS_PROBLEMS, PARENT,
)
from cluster.fh_hetkg_v7_dev_20261227 import build_v7_dev_pilot as v7
from cluster.fh_hetkg_v7_dev_20261227 import build_v7_ident_pilot as ident
from s_hetmoo_v7.runner_v7 import (
    LOG_FIELDS, RESPONSE_FIELDS, V7_SOURCE_SHA256, _build_problem, check_seed, matches_fields,
    shard_binding, v7_source_sha256, validate_budget, validate_v7_record,
)

CONTROLS = tuple(m for m in v7.PANEL.methods if m not in ABLATIONS)
GAUSS = FH + "-Gauss"
TIMERS = ("rebuild", "online_update", "candidate_pred", "allocation", "simulation", "terminal")


def _check_environment(data):
    if not all(data["environment"][k] for k in ("python", "numpy", "scipy", "cpu", "blas")):
        raise ValueError("incomplete environment")


def _validate_row(r, item, binding):
    check_seed(r["seed"])
    ops = item["problem"] in OPS_PROBLEMS
    if binding is not None:
        validate_v7_record(r, item, binding)
    else:
        if (any(r[k] != item[k] for k in ("problem", "budget", "method", "seed"))
                or r["_manifest_idx"] != item["idx"]):
            raise ValueError("historical run identity or budget mismatch")
        validate_budget(r)
    checkpoints = [s["evals"] for s in r["extra"].get("trace", [])]
    if checkpoints != ([300] if item["record_trace"] else []) or (ops and r["n_oos"] != item["n_oos"]):
        raise ValueError("evaluation protocol mismatch")
    if ops:
        r["hv"], r["cvr"] = r["oos_hv_strict"], r["oos_cvr_strict"]
        f = np.asarray(r["oos_f12"], dtype=float).reshape(-1, 2)
        v = np.asarray(r["oos_viol_probs"], dtype=float)
        if (len(f) != r["n_rec"] or v.shape != (len(f),)
                or not np.isfinite(f).all() or not np.isfinite(v).all()):
            raise ValueError("incomplete OOS front")
        r["oos_f12"], r["oos_viol_probs"] = f, v
    else:
        r["hv"] = r["hv_ratio"]
    values = [r[k] for k in (*METRICS, "wall_time_sec", "n_rec", "n_replications")]
    values += [r[k] for k in ("gd_feas", "igd_feas", "basis_rate", "tau_eta3", "logvar3_rmse")
               if r.get(k) is not None]
    if binding is None:
        r["n_admitted"] = r["extra"].get("n_admitted")
        r["n_seq_rep"] = r["extra"].get("n_seq_rep")
    else:
        _check_environment(r)
        structured = ("wall_breakdown", "basis_locked", "first_eligible_step", "reserved_block_hist",
                      "committed_block_hist", "delivered_block_hist", "episode_len_hist",
                      "H_horizon_mode", "anchor_mode", "lambda_history", "det_obj_active",
                      *RESPONSE_FIELDS)
        values += [r[k] for k in LOG_FIELDS if k not in structured]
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


def _load_records(manifest, shards, baseline=False, builder=v7):
    """Require the original full-range receipt even for mixed historical shards."""
    builder = v7.frozen if baseline else builder
    panel = json.loads(manifest.read_text(encoding="utf-8"))
    items = builder.build_items()
    if (not matches_fields(panel, {"items": items, "dev_seeds": DEV_SEEDS})
            or panel["n_items"] != len(items) or panel["name"] != builder.PROJECT):
        raise ValueError(f"Development panel mismatch in {manifest}")
    methods = {PARENT, *EXTERNAL} if baseline else set(builder.PANEL.methods)
    expected = {i["item_key"]: i for i in items if i["method"] in methods}
    issues = defaultdict(list)
    if not baseline:
        source_path = manifest.parent.parent / v7.SOURCE_MANIFEST.name
        source_id = V7_SOURCE_SHA256
        try:
            source = json.loads(source_path.read_text(encoding="utf-8"))
            dependencies = v7.frozen_dependencies()
            if (source_id != v7_source_sha256(source) or source_id != source["v7_source_sha256"]
                    or source_id != panel["v7_source_sha256"] or not matches_fields(source, dependencies)):
                raise ValueError("source binding mismatch")
            for name in [*dependencies, *v7.CLUSTER_SOURCES]:
                if source[name] != hashlib.sha256((v7.ROOT / name).read_bytes()).hexdigest():
                    raise ValueError(f"source mismatch for {name}")
        except (FileNotFoundError, KeyError, TypeError, ValueError) as exc:
            issues["invalid_source_manifest"].append(str(exc))
    records, seen, tags = [], set(), set()
    required = received = 0
    for task in builder._shard_lpt(items):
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
        for line in path.read_text(encoding="utf-8").splitlines():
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
                    # Keep per-draw histories on the shared filesystem. The paired
                    # summary needs the checkpoint and terminal measurements only.
                    for field in ("decision_trace", "per_decision", "ard_history"):
                        r["extra"].pop(field, None)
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


def _both_islands(problem, row):
    """Both regions must contribute to the returned truly feasible physical front."""
    x = np.asarray(row["recommended_x"], dtype=int).reshape(-1, problem.dim)
    f = problem.true_means(x)[:, :2]
    ok = problem.is_truly_feasible(x) & (f < problem.hv_ref).all(1)
    levels = x[ok, 0][old.pareto_nondominated_mask(f[ok])]
    return bool(np.any(levels <= 4) and np.any(levels >= 78))


def _summarize(records):
    # Preserve exact paired signed ranks and within-cell Holm families.
    summary, comparisons = old._summarize(records)
    groups = defaultdict(list)
    for r in records:
        groups[r["problem"], r["budget"], r["method"]].append(r)
    disconnected = _build_problem("Het-RZDT2")
    for key, runs in groups.items():
        row = summary[key]
        rz = key[0] == "Het-RZDT2"
        row["two_island_count"] = sum(_both_islands(disconnected, r) for r in runs) if rz else None
        for side in ("left", "right"):
            regions = [r["extra"]["islands"][side] for r in runs
                       if rz and "islands" in r.get("extra", {})]
            for event in ("sampled", "eligible", "admitted", "retained"):
                row[f"{side}_{event}_count"] = (
                    sum(reg[event] is not None for reg in regions) if regions else None)
        for k, target in (("hv95_count", .95), ("hv99_count", .99)):
            row[k] = sum(r["hv"] >= target for r in runs) if rz else None
        row["empty_feasible_count"] = sum(r["cvr"] == 1 for r in runs)
        flags = [r["no_eligible_in_box"] for r in runs if "no_eligible_in_box" in r]
        row["no_eligible_in_box_count"] = sum(flags) if flags else None
        steps = [r.get("first_eligible_step") for r in runs]
        observed = [t for t in steps if t is not None]
        row["first_eligible_step_mean"] = (
            float(np.mean([t if t is not None else key[1] + 1 for t in steps]))
            if any("first_eligible_step" in r for r in runs) else None)
        row["first_eligible_step_uncensored_mean"] = float(np.mean(observed)) if observed else None
        for k in ("u_beta_certified", "prequential_D_var3", "prequential_D_tail",
                  "basis_delta_pred", "two_cover_gap", "two_cover_gap_frechet", "n_eligible",
                  "two_cover_gap_frechet_opt", "lp_dual_gap_mean", "fit_nonconverged_count",
                  "early_abandon_count", "lambda_final", "released_capacity_total",
                  "omission_bound_mean", "branch_lp_gap_mean", "tail_switch_count",
                  "active_tail_final", "inference_exception_count", "stopping_lp_gap_mean",
                  "support_failure_count", "rebuild_interrupt_count",
                  "basis_new_sites_count", "entry_count", "exit_count",
                  "n_audits", "n_audit_repeats"):
            values = [r[k] for r in runs if r.get(k) is not None]
            col = k if k.endswith("_mean") else k + "_mean"
            row[col] = float(np.mean(values)) if values else None
        deterministic = [r["det_obj_active"] for r in runs if "det_obj_active" in r]
        for i in range(2):
            row[f"det_obj_{i+1}_count"] = sum(d[i] for d in deterministic) if deterministic else None
        for k in RESPONSE_FIELDS:
            responses = [r[k] for r in runs if k in r]
            for i in range(3):
                row[f"{k}_{i+1}_mean"] = float(np.mean([v[i] for v in responses])) if responses else None
        for k in TIMERS:
            values = [r["wall_breakdown"][k] for r in runs if "wall_breakdown" in r]
            row[k + "_sec_mean"] = float(np.mean(values)) if values else None
    return summary, comparisons


def inversion_counts(comparisons):
    """Count joint losses on the five registered same-build ablations."""
    return {name: sum(r["hv_diff"] < 0 and r["u_beta_diff"] < 0
                      for (_, _, method), r in comparisons.items() if method == f"{FH}-{name}")
            for name in ("FixedStage", "Hom", "Gauss", "Unrep", "NoBasis")}


def _gate_report(summary, comparisons, refs):
    """All thresholds apply to unrounded means, with no change to the paired OOS rule."""
    status = {}
    lines = ["# FH-HetKG v7 development results", "",
             "1,470 runs across 17 cells and 18 methods, paired on seeds 100 through 104. "
             "Operational HV uses strict OOS feasibility. Synthetic HV uses the analytic ratio. "
             "Operational distances and ratios use one pooled feasible front per problem."]
    for p, ref in refs.items():
        lines.append(f"- {p} pooled HV {ref['pooled_ref_hv']:.9g} from {ref['n_runs']} runs "
                     f"and {ref['n_points']} nondominated points.")
    losses, review = [], []
    n_ops = 0
    for (p, b, m), r in comparisons.items():
        if p not in OPS_PROBLEMS:
            continue
        h, c, u = (r[k + "_diff"] for k in METRICS)
        label = f"{p} B={b} vs {m} (HV {h:+.5g}, U {u:+.5g}, CVR {c:+.5g})"
        if m in (PARENT, FH + "-FixedStage"):
            n_ops += 1
            if u <= 0 or c >= 0:
                losses.append(label)
            elif h < 0:
                review.append(label)
        elif b == 800 and m in EXTERNAL:
            n_ops += 1
            if h <= 0 or u <= 0 or c > 0:
                losses.append(label)
    if n_ops != 22:
        raise ValueError("incomplete G1 comparisons")
    status["G1"] = "FAIL" if losses else "REVIEW" if review else "PASS"
    lines += ["", f"## G1  Operational comparisons  {status['G1']}", "",
              "Against SHetKG and FixedStage require higher utility, lower CVR and at least "
              "equal HV. Against each external method at B=800 require higher HV and utility "
              "with no increase in CVR.",
              f"Passed {n_ops-len(losses)-len(review)}/22 comparisons. Failed {len(losses)}. "
              f"Unresolved HV matches {len(review)}.",
              *("- Failed on " + s for s in losses), *("- Review " + s for s in review)]
    details, passed = [], True
    for b in (300, 500, 800):
        p = "Het-RZDT2"
        row = summary[p, b, FH]
        hv = row["hv_mean"]
        rivals = {m: summary[p, b, m]["hv_mean"] for m in ("SAASBO-cMOO", PARENT, FH + "-Hom")}
        ok = hv > max(.92, *rivals.values())
        passed &= ok
        details.append(f"- B={b} {'PASS' if ok else 'FAIL'} with mean HV {hv:.6%} "
                       f"({', '.join(f'{m} {v:.6%}' for m, v in rivals.items())}). "
                       f"Mean ≥.95 {hv >= .95}, ≥.99 {hv >= .99}. "
                       f"Seeds ≥.95 {row['hv95_count']}/5, ≥.99 {row['hv99_count']}/5, "
                       f"both islands {row['two_island_count']}/5.")
    status["G2"] = "PASS" if passed else "FAIL"
    lines += ["", f"## G2  Disconnected front  {status['G2']}", "",
              "Het-RZDT2 must exceed 92% and beat SAASBO, SHetKG and Hom. Both islands must "
              "appear on the truly feasible nondominated returned front inside the physical reference "
              "to count as recovered.", *details]
    ablations = {k: r for k, r in comparisons.items() if k[2] in ABLATIONS}
    inversions = [f"{p} B={b} vs {m}" for (p, b, m), r in ablations.items()
                  if r["hv_diff"] < 0 and r["u_beta_diff"] < 0]
    counts = inversion_counts(comparisons)
    details = ["- Joint losses by ablation " + ", ".join(f"{k} {v}" for k, v in counts.items()) + "."]
    passed = True
    for b in (300, 500):
        p = "Homo-Null-20"
        gap = abs(comparisons[p, b, FH + "-Hom"]["hv_diff"])
        cvr = summary[p, b, FH]["cvr_mean"]
        passed &= gap < .01 and cvr <= .01
        details.append(f"- {p} B={b} absolute HV gap {gap:.4%}, CVR {cvr:.4%}.")
    for m in CONTROLS:
        failed, zero_ties = [], []
        for p, b in CELLS:
            if p in (*OPS_PROBLEMS, "HD-Skewed-20"):
                row, gauss = summary[p, b, m], summary[p, b, GAUSS]
                if row["hv_mean"] <= gauss["hv_mean"] or row["cvr_mean"] >= gauss["cvr_mean"]:
                    failed.append(f"{p} B={b}")
                if row["cvr_mean"] == gauss["cvr_mean"] == 0:
                    zero_ties.append(f"{p} B={b}")
        status[m + "_vs_Gauss"] = "FAIL" if failed else "PASS"
        details.append(f"- {m} strictly beats Gauss in HV and CVR on {8-len(failed)}/8 cells."
                       + (" Misses include " + ", ".join(failed) + "." if failed else "")
                       + (" Both CVRs were zero at " + ", ".join(zero_ties) + "." if zero_ties else ""))
    spectral = "HD-Spectral-30"
    low, high = [summary[spectral, b, FH]["logvar3_rmse_mean"] for b in (300, 500)]
    hom_losses = [f"{p} B={b}" for (p, b, m), r in comparisons.items()
                  if p in OPS_PROBLEMS and m == FH + "-Hom"
                  and (r["hv_diff"] <= 0 or r["u_beta_diff"] <= 0)]
    if len(ablations) != 73 or sum(counts.values()) != len(inversions):
        raise ValueError("incomplete ablation comparisons")
    core = not inversions and passed and status[FH + "_vs_Gauss"] == "PASS"
    status["G3_core"] = "PASS" if core else "FAIL"
    status["spectral_targets"] = "PASS" if low <= .35 and high <= .33 else "FAIL"
    status["operational_Hom"] = "FAIL" if hom_losses else "PASS"
    status["G3"] = "PASS" if core and not hom_losses and low <= .35 and high <= .33 else "FAIL"
    details += [f"- {spectral} physical logvar3_rmse at B=300 was {low:.8f} (target ≤.35) "
                f"and at B=500 was {high:.8f} (target ≤.33). {status['spectral_targets']}.",
                f"- FH-HetKG beats Hom in HV and utility on {6-len(hom_losses)}/6 operational cells."
                + (" Misses include " + ", ".join(hom_losses) + "." if hom_losses else "")]
    lines += ["", f"## G3  Ablations, null control and strict Gauss comparison  {status['G3']}", "",
              f"Ablations exceeded the flagship in both HV and utility in {len(inversions)}/{len(ablations)} cells. "
              "The null control requires an absolute HV gap below 1% and CVR at most 1%. "
              "Only the flagship's Gauss comparison enters G3. "
              f"The original G3 criteria give {status['G3_core']}.", *details,
              *("- Joint inversion on " + s for s in inversions)]
    wall, parent = [float(np.mean([summary[p, b, m]["wall_time_sec_mean"] for p, b in CELLS if b == 800]))
                    for m in (FH, PARENT)]
    status["G4"] = "PASS" if wall < 150 and parent / wall >= 4 else "FAIL"
    status["pooled_under_100s"] = "PASS" if wall < 100 else "FAIL"
    # The complete merge certifies the receipts. Only independent reviewers can
    # approve the exact build for confirmation.
    status["G5"] = "PENDING"
    lines += ["", f"## G4  Timing  {status['G4']}", "",
              f"Across 15 matched B=800 runs, FH-HetKG averaged {wall:.4f} s and SHetKG averaged "
              f"{parent:.4f} s ({parent/wall:.4f}x). Require under 150 s and at least 4x speedup. "
              f"The tighter under-100 s target gives {status['pooled_under_100s']}.", "",
              "## G5  Receipts and independent review  PENDING", "",
              "All 1,470 runs and required receipts are complete. Confirmation still requires "
              "the independent read-only Codex audit and 6.3 Astra Pro Tier-2 sign-off "
              f"on source `{V7_SOURCE_SHA256}`.", "",
              "## Development diagnostics", "",
              "Each row averages five paired seeds. Certified utility assigns zero to "
              "fallback recommendations. Stopping gaps use the frozen plan. Branch gaps use the realized "
              "two-site continuation.", "",
              "| Cell | Method | HV | CVR | u_beta | u_beta_certified | Fallbacks | "
              "Plan LP gap | Adaptive LP gap | Omission bound | Interrupts | Mean final λ | "
              "logvar3_rmse | Wall (s) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p, b in CELLS:
        for m in CONTROLS:
            row = summary[p, b, m]
            gap_key = "branch_lp_gap_mean" if m == FH + "-TwoSite" else "stopping_lp_gap_mean"
            gap = f"{row[gap_key]:.6g}" if m != FH + "-Commit" else "—"
            rmse = f"{row['logvar3_rmse_mean']:.8f}" if p not in OPS_PROBLEMS else "—"
            lines.append(f"| {p} B={b} | {m} | {row['hv_mean']:.7g} | {row['cvr_mean']:.7g} "
                         f"| {row['u_beta_mean']:.7g} | {row['u_beta_certified_mean']:.7g} "
                         f"| {row['no_eligible_in_box_count']}/5 | {row['lp_dual_gap_mean']:.6g} "
                         f"| {gap} | {row['omission_bound_mean']:.6g} | {row['rebuild_interrupt_count_mean']:.1f} "
                         f"| {row['lambda_final_mean']:.4g} | {rmse} "
                         f"| {row['wall_time_sec_mean']:.4f} |")
    lines += ["", "## Limitations", "",
              "The exact paired signed-rank tests use Holm adjustment within problem, budget "
              "and metric. Five paired seeds cannot establish equivalence. Empty feasible fronts "
              "do not contribute to distances. Source audits and confirmation remain separate."]
    return status, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("ident", "dev"), default="dev")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--shards-dir", type=Path)
    parser.add_argument("--baseline-shards-dir", type=Path, default=Path(v7.frozen.REMOTE_RESULTS))
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    full = args.phase == "dev"
    builder = v7 if full else ident
    shards = args.shards_dir or Path(builder.REMOTE_RESULTS)
    out = args.out_dir or shards / "analysis"
    new, a = _load_records(args.manifest or builder.MANIFEST, shards, builder=builder)
    rows = new
    expected = builder.PANEL.size
    complete = a["complete"] and len(new) == expected
    cert = dict(phase=args.phase, dev_seeds=DEV_SEEDS, v7_source_sha256=V7_SOURCE_SHA256, v7=a)
    if full:
        prior, b = _load_records(v7.frozen.MANIFEST, args.baseline_shards_dir, baseline=True)
        rows = new + prior
        expected += 510
        complete &= b["complete"] and len(prior) == 510
        cert["frozen"] = b
    cert.update(expected=expected, valid=len(rows), complete=complete)
    summary, comparisons = {}, {}
    stem = f"v7_{args.phase}"
    report = f"# Development gates withheld\n\nIncomplete runs or receipts. See MERGE_CERT_{stem}.json.\n"
    if complete:
        cert["ops_refs"] = old._pool_operational(rows)
        summary, comparisons = _summarize(rows)
        if full:
            cert["inversions"] = inversion_counts(comparisons)
            cert["gates"], report = _gate_report(summary, comparisons, cert["ops_refs"])
        else:
            report = ("# Identification panel\n\n360 paired runs across nine cells and eight methods. "
                      "Full development gates require the 17-cell panel.\n")
    if not complete or not full:
        cert["gates"] = dict.fromkeys(("G1", "G2", "G3", "G4"), "WITHHELD")
        cert["gates"]["G5"] = "PENDING"
    out.mkdir(parents=True, exist_ok=True)
    old._write_csv(out / f"{stem}_summary.csv", summary)
    old._write_csv(out / f"{stem}_vs_fh_hetkg.csv", comparisons)
    (out / f"{stem.upper()}_GATE_REPORT.md").write_text(report, encoding="utf-8")
    data = json.dumps(cert, indent=2, allow_nan=False)
    (out / f"MERGE_CERT_{stem}.json").write_text(data + "\n", encoding="utf-8")
    print(data)
    print(report)
    if not complete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
