"""Merge v5 and the six frozen comparators on the shared Slurm filesystem."""

import argparse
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
from cluster.fh_hetkg_v5_dev_20261227 import build_v5_dev_pilot as v5
from s_hetmoo_v5.runner_v5 import (
    LOG_FIELDS, V5_SOURCE_SHA256, matches_fields, shard_binding, v5_source_sha256, validate_v5_record,
)

STOP, CUT, GAUSS = FH + "-Stop", FH + "-Cut", FH + "-Gauss"
TIMERS = ("rebuild", "online_update", "candidate_pred", "allocation", "simulation", "terminal")


def _validate_row(r, item, binding):
    ops = item["problem"] in OPS_PROBLEMS
    if binding is not None:
        validate_v5_record(r, item, binding)
    elif (any(r[k] != item[k] for k in ("problem", "budget", "method", "seed"))
          or r["_manifest_idx"] != item["idx"] or r["total_evals"] != item["budget"]):
        raise ValueError("historical run identity or budget mismatch")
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
        structured = ("wall_breakdown", "basis_locked", "first_eligible_step",
                      "planned_block_hist", "delivered_block_hist")
        values += [r[k] for k in LOG_FIELDS if k not in structured]
        if not ops:
            values.append(r["logvar3_rmse"])
        if r["first_eligible_step"] is not None:
            values.append(r["first_eligible_step"])
        values += [r["wall_breakdown"][k] for k in TIMERS]
        if r["planned_block_hist"] != r["delivered_block_hist"]:
            raise ValueError("committed and delivered blocks disagree")
        if item["record_trace"] and not r["extra"].get("decision_trace"):
            raise ValueError("missing decision history")
        if (r["basis_locked"] not in ("box", "spectral")
                or r["u_beta_certified"] != (r["u_beta"] if r["n_admitted"] else 0.)):
            raise ValueError("invalid basis or certified utility")
    if not all(map(math.isfinite, values)) or r["wall_time_sec"] <= 0:
        raise ValueError("missing or nonfinite metric")


def _load_records(manifest, shards, baseline=False):
    """Require the original full-range receipt even for mixed historical shards."""
    builder = v5.frozen if baseline else v5
    panel = json.loads(manifest.read_text(encoding="utf-8"))
    items = builder.build_items()
    if (panel["items"] != items or panel["dev_seeds"] != DEV_SEEDS
            or panel["n_items"] != len(items) or panel["name"] != builder.PROJECT):
        raise ValueError(f"Development panel mismatch in {manifest}")
    methods = {PARENT, *EXTERNAL} if baseline else set(v5.FH_HETKG_V5_VARIANTS)
    expected = {i["item_key"]: i for i in items if i["method"] in methods}
    issues = defaultdict(list)
    if not baseline:
        source = json.loads(v5.SOURCE_MANIFEST.read_text(encoding="utf-8"))
        source_id = source.get("v5_source_sha256")
        if (source_id != v5_source_sha256(source) or source_id != V5_SOURCE_SHA256
                or source_id != panel.get("v5_source_sha256")):
            issues["invalid_source_manifest"].append(v5.SOURCE_MANIFEST.name)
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
        if matches_fields(done, match):
            received += 1
        else:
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
                    r["extra"].pop("decision_trace", None)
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


def _summarize(records):
    # Preserve exact paired signed ranks and within-cell Holm families for all 15 methods.
    summary, comparisons = old._summarize(records)
    groups = defaultdict(list)
    for r in records:
        groups[r["problem"], r["budget"], r["method"]].append(r)
    for key, runs in groups.items():
        row = summary[key]
        row["empty_feasible_count"] = sum(r["cvr"] == 1 for r in runs)
        flags = [r["no_eligible_in_box"] for r in runs if "no_eligible_in_box" in r]
        row["no_eligible_in_box_count"] = sum(flags) if flags else None
        for k in ("u_beta_certified", "prequential_D_var3", "prequential_D_tail",
                  "basis_delta_pred", "two_cover_gap", "two_cover_gap_frechet", "n_eligible",
                  "lp_dual_gap_mean", "link_sat_count", "fit_nonconverged_count",
                  "first_eligible_step", "n_audits", "n_audit_repeats"):
            values = [r[k] for r in runs if r.get(k) is not None]
            col = k if k.endswith("_mean") else k + "_mean"
            row[col] = float(np.mean(values)) if values else None
        for k in TIMERS:
            values = [r["wall_breakdown"][k] for r in runs if "wall_breakdown" in r]
            row[k + "_sec_mean"] = float(np.mean(values)) if values else None
    return summary, comparisons


def _gate_report(summary, comparisons, refs):
    """All thresholds apply to unrounded means, with no change to the paired OOS rule."""
    status = {}
    lines = ["# FH-HetKG v5 development results", "",
             "1,215 runs across 17 cells and 15 methods, paired on seeds 100 through 104. "
             "Operational HV uses strict OOS feasibility. Synthetic HV uses the analytic ratio. "
             "Operational distances and ratios use one pooled feasible front per problem."]
    for p, ref in refs.items():
        lines.append(f"- {p} pooled HV {ref['pooled_ref_hv']:.9g} from {ref['n_runs']} runs "
                     f"and {ref['n_points']} nondominated points.")
    losses, review = [], []
    for (p, b, m), r in comparisons.items():
        if p not in OPS_PROBLEMS:
            continue
        h, c, u = (r[k + "_diff"] for k in METRICS)
        label = f"{p} B={b} vs {m} (HV {h:+.5g}, U {u:+.5g}, CVR {c:+.5g})"
        if m in (PARENT, FH + "-FixedStage"):
            if u <= 0 or c >= 0:
                losses.append(label)
            elif h < 0:
                review.append(label)
        elif b == 800 and m in EXTERNAL and (h <= 0 or u <= 0 or c > 0):
            losses.append(label)
    status["G1"] = "FAIL" if losses else "REVIEW" if review else "PASS"
    lines += ["", f"## G1  Operational comparisons  {status['G1']}", "",
              "Against SHetKG and FixedStage require higher utility, lower CVR and at least "
              "equal HV. Against each external method at B=800 require higher HV and utility "
              "with no increase in CVR.",
              f"Failed {len(losses)} of 22 comparisons. Unresolved HV matches {len(review)}.",
              *("- Failed on " + s for s in losses), *("- Review " + s for s in review)]
    details, passed = [], True
    for b in (300, 500, 800):
        p = "Het-RZDT2"
        hv = summary[p, b, FH]["hv_mean"]
        rival = max(("SAASBO-cMOO", PARENT, FH + "-Hom"), key=lambda m: summary[p, b, m]["hv_mean"])
        best = summary[p, b, rival]["hv_mean"]
        passed &= hv > max(.92, best)
        details.append(f"- B={b} mean HV {hv:.4%}, strongest rival {rival} at {best:.4%}.")
    status["G2"] = "PASS" if passed else "FAIL"
    lines += ["", f"## G2  Disconnected front  {status['G2']}", "",
              "Het-RZDT2 must exceed 92% and beat SAASBO, SHetKG and Hom.", *details]
    ablations = {k: r for k, r in comparisons.items() if k[2] in ABLATIONS}
    inversions = [f"{p} B={b} vs {m}" for (p, b, m), r in ablations.items()
                  if r["hv_diff"] < 0 and r["u_beta_diff"] < 0]
    details, passed = [], True
    for b in (300, 500):
        p = "Homo-Null-20"
        gap = abs(comparisons[p, b, FH + "-Hom"]["hv_diff"])
        cvr = summary[p, b, FH]["cvr_mean"]
        passed &= gap < .01 and cvr <= .01
        details.append(f"- {p} B={b} absolute HV gap {gap:.4%}, CVR {cvr:.4%}.")
    for m in (FH, STOP, CUT):
        failed = []
        for p, b in CELLS:
            if p in (*OPS_PROBLEMS, "HD-Skewed-20"):
                row, gauss = summary[p, b, m], summary[p, b, GAUSS]
                if row["hv_mean"] <= gauss["hv_mean"] or row["cvr_mean"] >= gauss["cvr_mean"]:
                    failed.append(f"{p} B={b}")
        status[m + "_vs_Gauss"] = "FAIL" if failed else "PASS"
        details.append(f"- {m} strictly beats Gauss in HV and CVR on {8-len(failed)}/8 cells."
                       + (" Misses include " + ", ".join(failed) + "." if failed else ""))
    status["G3"] = "PASS" if not inversions and passed and status[FH + "_vs_Gauss"] == "PASS" else "FAIL"
    lines += ["", f"## G3  Ablations, null control and strict Gauss comparison  {status['G3']}", "",
              f"Joint ablation wins in HV and utility occurred in {len(inversions)}/{len(ablations)} cells. "
              "The null control requires an absolute HV gap below 1% and CVR at most 1%. "
              "Only the flagship's Gauss comparison enters G3.", *details,
              *("- Joint inversion on " + s for s in inversions)]
    wall, parent = [float(np.mean([summary[p, b, m]["wall_time_sec_mean"] for p, b in CELLS if b == 800]))
                    for m in (FH, PARENT)]
    status["G4"] = "PASS" if wall < 150 and parent / wall >= 4 else "FAIL"
    # The complete merge certifies the receipts. Only independent reviewers can
    # approve the exact build for confirmation.
    status["G5"] = "PENDING"
    lines += ["", f"## G4  Timing  {status['G4']}", "",
              f"Across 15 matched B=800 runs, FH-HetKG averaged {wall:.4f} s and SHetKG averaged "
              f"{parent:.4f} s ({parent/wall:.4f}x). Require under 150 s and at least 4x speedup.", "",
              "## G5  Receipts and independent review  PENDING", "",
              "All 1,215 runs and required receipts are complete. Confirmation still requires "
              "the independent read-only Codex audit and 6.3 Astra Pro Tier-2 sign-off "
              f"on source `{V5_SOURCE_SHA256}`.", "",
              "## Development diagnostics", "",
              "Each row averages five paired seeds. Certified utility assigns zero to "
              "fallback recommendations. Stop has no portfolio LP.", "",
              "| Cell | Method | HV | CVR | u_beta | u_beta_certified | Fallbacks | "
              "lp_dual_gap_mean | logvar3_rmse | Wall (s) |",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p, b in CELLS:
        for m in (FH, STOP, CUT):
            row = summary[p, b, m]
            gap = f"{row['lp_dual_gap_mean']:.6g}" if m != STOP else "—"
            rmse = f"{row['logvar3_rmse_mean']:.8f}" if p not in OPS_PROBLEMS else "—"
            lines.append(f"| {p} B={b} | {m} | {row['hv_mean']:.7g} | {row['cvr_mean']:.7g} "
                         f"| {row['u_beta_mean']:.7g} | {row['u_beta_certified_mean']:.7g} "
                         f"| {row['no_eligible_in_box_count']}/5 | {gap} | {rmse} "
                         f"| {row['wall_time_sec_mean']:.4f} |")
    spectral = "HD-Spectral-30"
    low, high = [summary[spectral, b, FH]["logvar3_rmse_mean"] for b in (300, 500)]
    parent_rmse = summary[spectral, 500, PARENT]["logvar3_rmse_mean"]
    hom_wins = sum(r["hv_diff"] > 0 and r["u_beta_diff"] > 0
                   for (p, b, m), r in comparisons.items() if p in OPS_PROBLEMS and m == FH + "-Hom")
    lines += ["", "### Additional design targets", "",
              f"- {spectral} logvar3_rmse was {low:.8f} at B=300 and {high:.8f} at B=500. "
              f"The two-budget 0.35 target is {'met' if max(low, high) <= .35 else 'missed'}. "
              f"At B=500 the difference from SHetKG ({parent_rmse:.8f}, approximately 0.3335) "
              f"is {high-parent_rmse:+.8f}. "
              f"The 0.333 target is {'met' if high <= .333 else 'missed'}.",
              f"- FH-HetKG beats Hom in HV and utility on {hom_wins}/6 operational cells."]
    lines += ["", "## Limitations", "",
              "The exact paired signed-rank tests use Holm adjustment within problem, budget "
              "and metric. Five paired seeds cannot establish equivalence. Empty feasible fronts "
              "do not contribute to distances. Source audits and confirmation remain separate."]
    return status, "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=v5.MANIFEST)
    parser.add_argument("--shards-dir", type=Path, default=Path(v5.REMOTE_RESULTS))
    parser.add_argument("--baseline-shards-dir", type=Path, default=Path(v5.frozen.REMOTE_RESULTS))
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    out = args.out_dir or args.shards_dir / "analysis"
    new, a = _load_records(args.manifest, args.shards_dir)
    prior, b = _load_records(v5.frozen.MANIFEST, args.baseline_shards_dir, baseline=True)
    rows = new + prior
    complete = a["complete"] and b["complete"] and len(new) == 705 and len(prior) == 510
    cert = dict(expected=1215, valid=len(rows), complete=complete, dev_seeds=DEV_SEEDS,
                v5_source_sha256=V5_SOURCE_SHA256, v5=a, frozen=b)
    summary, comparisons = {}, {}
    report = "# Development gates withheld\n\nIncomplete runs or receipts. See MERGE_CERT_v5_dev.json.\n"
    if complete:
        cert["ops_refs"] = old._pool_operational(rows)
        summary, comparisons = _summarize(rows)
        cert["gates"], report = _gate_report(summary, comparisons, cert["ops_refs"])
    else:
        cert["gates"] = dict.fromkeys(("G1", "G2", "G3", "G4"), "WITHHELD")
        cert["gates"]["G5"] = "FAIL"
    out.mkdir(parents=True, exist_ok=True)
    old._write_csv(out / "v5_dev_summary.csv", summary)
    old._write_csv(out / "v5_dev_vs_fh_hetkg.csv", comparisons)
    (out / "V5_DEV_GATE_REPORT.md").write_text(report, encoding="utf-8")
    data = json.dumps(cert, indent=2, allow_nan=False)
    (out / "MERGE_CERT_v5_dev.json").write_text(data + "\n", encoding="utf-8")
    print(data)
    print(report)
    if not complete:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
