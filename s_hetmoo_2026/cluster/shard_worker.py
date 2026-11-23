"""
Ultra-High-Parallel Shard Worker for `scheduleurm submit-cpu-batch`.

Executes slice `[start, end)` of a canonical manifest JSON using `ProcessPoolExecutor`
with Longest-Processing-Time (LPT) intra-shard ordering, strict 1-thread BLAS/PyTorch
isolation per worker, idempotent resume, exact `SCHEDULEURM_PROGRESS` emission, and
isolated per-shard output files (ZERO concurrent NFS write collisions!).

Usage:
    python -u -m cluster.shard_worker \
      --manifest cluster/manifests/wave1_eng_and_abl.json \
      --start 0 --end 250 --workers 64 \
      --out-dir /home/zhengliang01/shetmoo_results/wave1_eng_and_abl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Set

from engineering_cases.run_ed24_full import _run_one as _run_ed_one
from engineering_cases.run_microgrid24_full import _run_one as _run_mg_one
from experiments.run_ablations_sensitivity import _run_one as _run_abl_one
from experiments.run_p1_4_5_full import _run_ed_gamma_one
from experiments.run_phase4_main import _run_one as _run_p4_one


def _exec_item(item: Dict[str, Any]) -> Dict[str, Any]:
    os.environ["OMP_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"] = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["NUMEXPR_NUM_THREADS"] = "1"
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass

    tt = item["task_type"]
    if tt == "phase4":
        rec = _run_p4_one((item["problem"], int(item["budget"]), item["method"], int(item["seed"])))
    elif tt == "microgrid24":
        rec = _run_mg_one((int(item["budget"]), item["method"], int(item["seed"]), int(item["n_oos"])))
    elif tt == "ed24":
        rec = _run_ed_one((int(item["budget"]), item["method"], int(item["seed"]), int(item["n_oos"])))
    elif tt == "ed24_gamma":
        rec = _run_ed_gamma_one((float(item["gamma"]), int(item["budget"]), int(item["seed"]), int(item["n_oos"])))
    elif tt == "ablation":
        rec = _run_abl_one((
            item["suite"],
            item["problem"],
            item["variant"],
            int(item["budget"]),
            int(item["seed"]),
            dict(item["overrides"]),
        ))
    else:
        raise ValueError(f"Unknown task_type: {tt}")

    rec["_item_key"] = item["item_key"]
    rec["_task_type"] = tt
    rec["_manifest_idx"] = int(item["idx"])
    rec["_host"] = socket.gethostname()
    return rec


def _emit_progress(current: int, total: int, loop_started: float, wave: str) -> None:
    print(
        "SCHEDULEURM_PROGRESS "
        + json.dumps({
            "current": int(current),
            "total": int(total),
            "unit": "run",
            "elapsed_seconds": round(time.monotonic() - loop_started, 2),
            "wave": wave,
        }),
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="S-HetMOO Ultra-Parallel Shard Worker")
    parser.add_argument("--manifest", required=True, type=str)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    parser.add_argument("--workers", required=True, type=str)
    parser.add_argument("--out-dir", required=True, type=str)
    parser.add_argument("--shard-tag", default="", type=str)
    args = parser.parse_args()

    workers = int(os.environ.get("SCHEDULEURM_CPU_WORKERS", "4")) if args.workers == "auto" else int(args.workers)
    workers = max(1, workers)

    m_data = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    wave = m_data["wave"]
    all_items: List[Dict[str, Any]] = m_data["items"]
    s_idx = max(0, int(args.start))
    e_idx = min(len(all_items), int(args.end))
    slice_items = all_items[s_idx:e_idx]
    expected_keys: Set[str] = {it["item_key"] for it in slice_items}

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.shard_tag or f"shard_{s_idx:05d}_{e_idx:05d}"
    jsonl_path = out_dir / f"{tag}.jsonl"
    done_path = out_dir / f"{tag}.done.json"

    # Idempotent resume: load valid already-finished item_keys from this shard's own JSONL
    done_keys: Set[str] = set()
    valid_lines: List[str] = []
    if jsonl_path.exists():
        for raw_line in jsonl_path.read_text(encoding="utf-8").splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                rec = json.loads(raw_line)
                k = rec.get("_item_key")
                if k in expected_keys and k not in done_keys:
                    done_keys.add(k)
                    valid_lines.append(raw_line)
            except json.JSONDecodeError:
                # Truncated line from hard kill -> automatically discarded on rewrite
                continue
        # Rewrite clean deduplicated valid lines before appending
        jsonl_path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")

    pending = [it for it in slice_items if it["item_key"] not in done_keys]
    # Longest-Processing-Time (LPT) scheduling inside shard: heaviest items launch first!
    pending.sort(key=lambda x: (-float(x.get("weight", 1.0)), int(x["idx"])))

    host = socket.gethostname()
    print(
        f"[Shard {tag} on {host}] wave={wave} slice=[{s_idx},{e_idx}) total={len(slice_items)} "
        f"resumed={len(done_keys)} pending={len(pending)} workers={workers}",
        flush=True,
    )

    loop_started = time.monotonic()
    completed_now = 0
    total_pending = len(pending)
    _emit_progress(0, max(total_pending, 1), loop_started, wave)

    if pending:
        last_prog = time.monotonic()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_exec_item, it): it for it in pending}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    rec = fut.result()
                    out_f.write(json.dumps(rec) + "\n")
                    out_f.flush()
                    done_keys.add(rec["_item_key"])
                    completed_now += 1
                    now = time.monotonic()
                    if (now - last_prog) >= 30.0 or completed_now == total_pending:
                        _emit_progress(completed_now, total_pending, loop_started, wave)
                        last_prog = now
                        print(
                            f"  [{tag}] {len(done_keys)}/{len(slice_items)} "
                            f"({completed_now}/{total_pending} this run, {now-loop_started:.1f}s) "
                            f"last={rec['_item_key']}",
                            flush=True,
                        )

    # Strict final completeness assertion before writing .done.json marker!
    missing = expected_keys - done_keys
    if missing:
        raise RuntimeError(f"Shard {tag} incomplete: {len(missing)} missing keys: {sorted(missing)[:5]}")

    sha256 = hashlib.sha256(jsonl_path.read_bytes()).hexdigest()
    cert = {
        "wave": wave,
        "shard_tag": tag,
        "start": s_idx,
        "end": e_idx,
        "expected_count": len(slice_items),
        "actual_count": len(done_keys),
        "sha256": sha256,
        "host": host,
        "workers": workers,
        "elapsed_sec": round(time.monotonic() - loop_started, 2),
    }
    tmp_done = out_dir / f".{tag}.done.json.tmp"
    tmp_done.write_text(json.dumps(cert, indent=2), encoding="utf-8")
    os.replace(tmp_done, done_path)
    print(f"SHARD_COMPLETE {tag} count={len(done_keys)}/{len(slice_items)} sha256={sha256[:16]}", flush=True)


if __name__ == "__main__":
    main()
