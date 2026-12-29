"""Single-threaded Slurm-lease shard worker for SCAP-HetKG development pilots (seeds 100..104)."""
from __future__ import annotations

import os
for _k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_k] = "1"

import argparse
import hashlib
import json
import math
import socket
import sys
from collections import Counter
from pathlib import Path
from time import perf_counter

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from s_hetmoo_scap.runner import DEV_SEED_ALLOWLIST, check, run_single_experiment
from cluster.scap_hetkg_dev_20261229.build_stage2_pilot import scap_source_sha256
from benchmarks.synthetic_suite import build_synthetic_suite
from phase0_tan_errata.problems import compute_hv_2d


def _compact_record(item: dict, out: dict, src_sha: str, shard_tag: str) -> dict:
    """Keep full terminal metrics, terminal recommended_x, and compact trajectory metrics."""
    actions = out["actions"]
    visits, counts, calls = Counter(), Counter(), Counter()
    for b in actions:
        visits[tuple(b["x"])] += int(b["cost"])
        counts[b["kind"]] += 1
        calls[b["kind"]] += int(b["cost"])
    archive_hv = archive_ratio = None
    if out["hv_ratio"] is not None:
        prob = build_synthetic_suite()[item["problem"]]
        X = np.asarray(sorted(visits), dtype=int).reshape(-1, prob.dim)
        feasible = prob.is_truly_feasible(X)
        # compute_hv_2d filters dominated points and clips to the reference box.
        archive_hv = compute_hv_2d(prob.true_means(X)[feasible, :2], prob.hv_ref)
        archive_ratio = float(archive_hv / prob.reference_front()[2])
    lg, lt = out["expert_losses"]
    mixture = math.log(2.0) - float(np.logaddexp(-lg, -lt))
    compact_trace = []
    for row in out["trace"]:
        compact_trace.append(dict(
            evals=int(row["evals"]),
            n_unique=int(row["n_unique"]),
            n_reported=len(row["recommended_x"]),
            hv=float(row["hv"]),
            hv_ratio=None if row["hv_ratio"] is None else float(row["hv_ratio"]),
            gd_feas=None if row["gd_feas"] is None else float(row["gd_feas"]),
            gd_nd=None if row["gd_nd"] is None else float(row["gd_nd"]),
            igd_feas=None if row["igd_feas"] is None else float(row["igd_feas"]),
            cvr=float(row["cvr"]),
            u_cov=float(row["u_cov"]),
            u_excl=float(row["u_excl"]),
        ))
    return dict(
        item_key=item["item_key"],
        idx=int(item["idx"]),
        shard_tag=shard_tag,
        scap_source_sha256=src_sha,
        host=socket.gethostname(),
        problem=item["problem"],
        budget=int(item["budget"]),
        method=item["method"],
        seed=int(item["seed"]),
        n_oos=int(item["n_oos"]),
        total_evals=int(out["total_evals"]),
        n_unique=int(out["n_unique"]),
        n_reported=len(out["recommended_x"]),
        max_slate_size=max((int(b.get("slate_size", 0)) for b in actions), default=0),
        archive_oracle_hv=archive_hv,
        archive_oracle_hv_ratio=archive_ratio,
        hv=float(out["hv"]),
        hv_ratio=None if out["hv_ratio"] is None else float(out["hv_ratio"]),
        gd_feas=None if out["gd_feas"] is None else float(out["gd_feas"]),
        gd_nd=None if out["gd_nd"] is None else float(out["gd_nd"]),
        igd_feas=None if out["igd_feas"] is None else float(out["igd_feas"]),
        cvr=float(out["cvr"]),
        u_cov=float(out["u_cov"]),
        u_excl=float(out["u_excl"]),
        n_fresh_pairs=int(out["n_fresh_pairs"]),
        n_splits_accepted=int(out["n_splits_accepted"]),
        cross_site_var_updates=int(out["cross_site_var_updates"]),
        conv_gap_mean=out["conv_gap_mean"],
        kg_flips=int(out["kg_flips"]),
        n_optional_actions=counts["open"] + counts["repeat"],
        n_optional_repeat_actions=counts["repeat"],
        n_optional_repeat_calls=calls["repeat"],
        n_optional_open_actions=counts["open"],
        n_optional_open_calls=calls["open"],
        n_kg_compares=sum("kg" in b for b in actions),
        n_funded_repeat=sum(b.get("funded_repeat") is True for b in actions),
        mix_loss_identity_err=abs(float(out["mix_loss"]) - mixture),
        pending_splits=int(out["pending_splits"]),
        factor_rebuilds=int(out["factor_rebuilds"]),
        unresolved_admissions=int(out["unresolved_admissions"]),
        expert_losses=[float(x) for x in out["expert_losses"]],
        mix_loss=float(out["mix_loss"]),
        variance_axes=out["variance_axes"],
        block_p50_sec=float(out["block_p50_sec"]),
        block_max_sec=float(out["block_max_sec"]),
        timing={k: float(v) for k, v in out["timing"].items()},
        wall_time_sec=float(out["wall_time_sec"]),
        eval_time_sec=float(out["eval_time_sec"]),
        total_time_sec=float(out["total_time_sec"]),
        recommended_x=out["recommended_x"],
        recommended_visit_counts=[visits[tuple(x)] for x in out["recommended_x"]],
        trace=compact_trace,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--shard-tag", required=True)
    args = parser.parse_args()

    manifest = json.loads((ROOT / args.manifest).read_text(encoding="utf-8"))
    actual_sha, _ = scap_source_sha256()
    if actual_sha != manifest["scap_source_sha256"]:
        raise RuntimeError(f"Source SHA mismatch: expected {manifest['scap_source_sha256']} got {actual_sha}")

    items = manifest["items"][args.start:args.end]
    for it in items:
        check(int(it["seed"]), DEV_SEED_ALLOWLIST)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / f"{args.shard_tag}.jsonl"
    receipt_path = out_dir / f"{args.shard_tag}.receipt.json"

    # Resume cleanly from already-written lines inside this shard only if ALL item identity fields match
    expected_by_key = {it["item_key"]: it for it in items}
    done: dict[str, dict] = {}
    if jsonl_path.exists():
        for line in jsonl_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            exp = expected_by_key.get(row.get("item_key"))
            if (exp is not None
                and row.get("scap_source_sha256") == actual_sha
                and int(row.get("idx", -1)) == int(exp["idx"])
                and row.get("problem") == exp["problem"]
                and int(row.get("budget", -1)) == int(exp["budget"])
                and row.get("method") == exp["method"]
                and int(row.get("seed", -1)) == int(exp["seed"])
                and int(row.get("n_oos", -1)) == int(exp["n_oos"])):
                done[row["item_key"]] = row

    t0 = perf_counter()
    for pos, item in enumerate(items, 1):
        key = item["item_key"]
        if key in done:
            print(f"[{args.shard_tag} {pos}/{len(items)}] CACHED {key}", flush=True)
            continue
        out = run_single_experiment(
            item["problem"], int(item["budget"]), item["method"], int(item["seed"]),
            n_oos=int(item["n_oos"]), allowed_seeds=DEV_SEED_ALLOWLIST,
        )
        rec = _compact_record(item, out, actual_sha, args.shard_tag)
        done[key] = rec
        # Rewrite atomically per item to guarantee zero partial lines
        tmp = jsonl_path.with_suffix(".jsonl.tmp")
        ordered_lines = [json.dumps(done[it["item_key"]], separators=(",", ":")) for it in items if it["item_key"] in done]
        tmp.write_text("\n".join(ordered_lines) + "\n", encoding="utf-8")
        tmp.replace(jsonl_path)
        print(
            f"[{args.shard_tag} {pos}/{len(items)}] DONE {key} | "
            f"HV={rec['hv']:.4f} HVr={rec['hv_ratio']} CVR={rec['cvr']:.3f} Ucov={rec['u_cov']:+.4f} "
            f"splits={rec['n_splits_accepted']} cross={rec['cross_site_var_updates']} t={rec['wall_time_sec']:.1f}s",
            flush=True,
        )

    assert len(done) == len(items), f"Incomplete shard {len(done)}/{len(items)}"
    payload_bytes = jsonl_path.read_bytes()
    receipt = dict(
        shard_tag=args.shard_tag,
        manifest=args.manifest,
        phase=manifest["phase"],
        scap_source_sha256=actual_sha,
        start=args.start,
        end=args.end,
        n_expected=len(items),
        n_completed=len(done),
        item_keys=[it["item_key"] for it in items],
        jsonl_file=jsonl_path.name,
        jsonl_bytes=len(payload_bytes),
        jsonl_sha256=hashlib.sha256(payload_bytes).hexdigest(),
        wall_sec=round(perf_counter() - t0, 3),
        host=socket.gethostname(),
    )
    tmp_r = receipt_path.with_suffix(".json.tmp")
    tmp_r.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    tmp_r.replace(receipt_path)
    print(f"RECEIPT_OK {args.shard_tag} n={len(done)} sha={receipt['jsonl_sha256'][:12]} wall={receipt['wall_sec']:.1f}s", flush=True)


if __name__ == "__main__":
    main()
