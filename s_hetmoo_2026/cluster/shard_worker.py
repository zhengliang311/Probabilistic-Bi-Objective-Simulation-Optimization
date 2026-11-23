"""
Ultra-High-Parallel Shard Worker for `scheduleurm submit-cpu-batch`.

Executes slice `[start, end)` of a canonical manifest JSON using `ProcessPoolExecutor`
with Longest-Processing-Time (LPT) intra-shard ordering, strict 1-thread BLAS/PyTorch
isolation per worker and isolated shard files. Completed records are reused without
reevaluation. Interrupted or failed items remain unresolved until explicitly handled;
corrupt, duplicate or conflicting records are never silently discarded.

Usage:
    python -u -m cluster.shard_worker \
      --manifest cluster/manifests/wave1_eng_and_abl.json \
      --start 0 --end 250 --workers 64 \
      --out-dir /home/zhengliang01/shetmoo_results/wave1_eng_and_abl
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List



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
        from experiments.run_phase4_main import _run_one as _run_p4_one
        rec = _run_p4_one((item["problem"], int(item["budget"]), item["method"], int(item["seed"])))
    elif tt == "microgrid24":
        from engineering_cases.run_microgrid24_full import _run_one as _run_mg_one
        rec = _run_mg_one((int(item["budget"]), item["method"], int(item["seed"]), int(item["n_oos"])))
    elif tt == "ed24":
        from engineering_cases.run_ed24_full import _run_one as _run_ed_one
        rec = _run_ed_one((int(item["budget"]), item["method"], int(item["seed"]), int(item["n_oos"])))
    elif tt == "ed24_gamma":
        from experiments.run_p1_4_5_full import _run_ed_gamma_one
        rec = _run_ed_gamma_one((float(item["gamma"]), int(item["budget"]), int(item["seed"]), int(item["n_oos"])))
    elif tt == "ablation":
        from experiments.run_ablations_sensitivity import _run_one as _run_abl_one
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


def _validate_record(rec: Dict[str, Any], item: Dict[str, Any]) -> None:
    expected = {
        "_item_key": item["item_key"], "_task_type": item["task_type"],
        "_manifest_idx": item["idx"], "budget": item["budget"], "seed": item["seed"],
    }
    for field in ("method", "problem", "suite", "variant", "gamma", "n_oos"):
        if field in item:
            expected[field] = item[field]
    for field, value in expected.items():
        if rec.get(field) != value:
            raise ValueError(f"{item['item_key']}: conflicting {field}: {rec.get(field)!r} != {value!r}")
    if rec.get("total_evals") != int(item["budget"]):
        raise ValueError(f"{item['item_key']}: total_evals does not equal optimization budget")
    if "n_oos" in item:
        n_rec = rec.get("n_rec")
        if not isinstance(n_rec, int) or n_rec < 0:
            raise ValueError(f"{item['item_key']}: invalid recommendation count")
        oos = n_rec * int(item["n_oos"])
        if rec.get("oos_evals") != oos or rec.get("total_physical_evals") != int(item["budget"]) + oos:
            raise ValueError(f"{item['item_key']}: inconsistent independent-evaluation cost")


def _write_json(path: Path, value: Dict[str, Any]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


def _item_path(state_dir: Path, item: Dict[str, Any], state: str) -> Path:
    return state_dir / f"item_{int(item['idx']):06d}.{state}.json"


def _execute_logged_item(item: Dict[str, Any], state_dir: Path) -> Dict[str, Any]:
    started = _item_path(state_dir, item, "started")
    # Exclusive creation prevents a second invocation from consuming this item's stream.
    with started.open("x", encoding="utf-8") as stream:
        json.dump({"item": item, "host": socket.gethostname(), "pid": os.getpid(), "started_at": time.time()}, stream)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        rec = _exec_item(item)
        _validate_record(rec, item)
        _write_json(_item_path(state_dir, item, "completed"), {
            "item": item, "completed_at": time.time(), "record": rec,
        })
        return {"ok": True, "record": rec}
    except Exception as exc:
        failure = {
            "item": item, "failed_at": time.time(), "error_type": type(exc).__name__,
            "error_message": str(exc), "traceback": traceback.format_exc(),
        }
        # BaselineFitError carries the responses consumed before a fit failed.
        # Store them on the server, separate from the small merge records.
        if hasattr(exc, "observed_x") and hasattr(exc, "observed_y"):
            import numpy as np
            responses_path = state_dir / f"item_{int(item['idx']):06d}.failed_responses.npz"
            np.savez_compressed(responses_path, observed_x=exc.observed_x, observed_y=exc.observed_y)
            failure["response_artifact"] = responses_path.name
            failure["diagnostics"] = getattr(exc, "diagnostics", {})
        _write_json(_item_path(state_dir, item, "failed"), failure)
        return {"ok": False, "item_key": item["item_key"], "error": str(exc)}


def _load_existing(items: List[Dict[str, Any]], jsonl_path: Path, state_dir: Path):
    expected = {item["item_key"]: item for item in items}
    records = {}
    if jsonl_path.exists():
        text = jsonl_path.read_text(encoding="utf-8")
        if text and not text.endswith("\n"):
            raise ValueError(f"Incomplete final line in {jsonl_path}; original file retained")
        for line_no, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Corrupt record {jsonl_path}:{line_no}; original file retained") from exc
            key = rec.get("_item_key")
            if key not in expected:
                raise ValueError(f"Unexpected item {key!r} in {jsonl_path}:{line_no}")
            if key in records:
                raise ValueError(f"Duplicate item {key!r} in {jsonl_path}:{line_no}")
            _validate_record(rec, expected[key])
            records[key] = rec

    allowed = {f"item_{int(item['idx']):06d}" for item in items}
    for path in state_dir.glob("*.json"):
        if path.name.split(".", 1)[0] not in allowed:
            raise ValueError(f"Unexpected item state {path}")
    unresolved = []
    recovered = []
    for item in items:
        key = item["item_key"]
        states = {}
        for state in ("started", "completed", "failed"):
            path = _item_path(state_dir, item, state)
            if path.exists():
                obj = json.loads(path.read_text(encoding="utf-8"))
                if obj.get("item") != item:
                    raise ValueError(f"Manifest identity conflict in {path}")
                states[state] = obj
        if "completed" in states:
            if "failed" in states:
                raise ValueError(f"Conflicting completed and failed records for {key}")
            rec = states["completed"]["record"]
            _validate_record(rec, item)
            if key in records and records[key] != rec:
                raise ValueError(f"Result conflict between JSONL and item record for {key}")
            if key not in records:
                records[key] = rec
                recovered.append(rec)
        elif key in records:
            if states:
                raise ValueError(f"JSONL result lacks a completed item record for {key}")
        elif states:
            unresolved.append(key)
    # A child may finish before the parent appends its result. Recover only that
    # persisted completed record; never repeat the simulation or rewrite JSONL.
    if recovered:
        with jsonl_path.open("a", encoding="utf-8") as stream:
            for rec in recovered:
                stream.write(json.dumps(rec) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    return records, unresolved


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
    s_idx, e_idx = int(args.start), int(args.end)
    if not 0 <= s_idx < e_idx <= len(all_items):
        raise ValueError(f"Invalid manifest slice [{s_idx}, {e_idx}) for {len(all_items)} items")
    if len({it["item_key"] for it in all_items}) != len(all_items):
        raise ValueError("Manifest contains duplicate item keys")
    if any(int(it["idx"]) != idx for idx, it in enumerate(all_items)):
        raise ValueError("Manifest indices do not match positions")
    slice_items = all_items[s_idx:e_idx]
    expected_keys = {it["item_key"] for it in slice_items}

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = args.shard_tag or f"shard_{s_idx:05d}_{e_idx:05d}"
    jsonl_path = out_dir / f"{tag}.jsonl"
    done_path = out_dir / f"{tag}.done.json"
    state_dir = out_dir / f"{tag}.items"
    state_dir.mkdir(exist_ok=True)
    records, unresolved = _load_existing(slice_items, jsonl_path, state_dir)
    done_keys = set(records)
    if done_path.exists():
        marker = json.loads(done_path.read_text(encoding="utf-8"))
        if (done_keys != expected_keys or unresolved or marker.get("expected_items") != slice_items
                or marker.get("actual_item_keys") != sorted(done_keys)
                or marker.get("actual_optimization_evals") != sum(int(rec["total_evals"]) for rec in records.values())
                or marker.get("actual_oos_evals") != sum(int(rec.get("oos_evals", 0)) for rec in records.values())):
            raise ValueError(f"Completion marker conflicts with records: {done_path}")
        print(f"SHARD_ALREADY_COMPLETE {tag} count={len(done_keys)}/{len(slice_items)}", flush=True)
        return
    pending = [it for it in slice_items if it["item_key"] not in done_keys and it["item_key"] not in unresolved]
    # Longest-Processing-Time (LPT) scheduling inside shard: heaviest items launch first!
    pending.sort(key=lambda x: (-float(x.get("weight", 1.0)), int(x["idx"])))

    host = socket.gethostname()
    print(
        f"[Shard {tag} on {host}] wave={wave} slice=[{s_idx},{e_idx}) total={len(slice_items)} "
        f"resumed={len(done_keys)} unresolved={len(unresolved)} pending={len(pending)} workers={workers}",
        flush=True,
    )

    loop_started = time.monotonic()
    completed_now = 0
    total_pending = len(pending)
    _emit_progress(0, max(total_pending, 1), loop_started, wave)

    if pending:
        last_prog = time.monotonic()
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_execute_logged_item, it, state_dir): it for it in pending}
            with open(jsonl_path, "a", encoding="utf-8") as out_f:
                for fut in as_completed(futs):
                    item = futs[fut]
                    try:
                        result = fut.result()
                    except Exception as exc:
                        # A worker-process failure leaves any consumed calls unresolved.
                        fail_path = _item_path(state_dir, item, "failed")
                        if not fail_path.exists():
                            _write_json(fail_path, {
                                "item": item, "failed_at": time.time(),
                                "error_type": type(exc).__name__, "error_message": str(exc),
                                "process_failure": True,
                            })
                        result = {"ok": False, "item_key": item["item_key"], "error": str(exc)}
                    if result["ok"]:
                        rec = result["record"]
                        out_f.write(json.dumps(rec) + "\n")
                        out_f.flush()
                        os.fsync(out_f.fileno())
                        records[rec["_item_key"]] = rec
                        done_keys.add(rec["_item_key"])
                    else:
                        unresolved.append(item["item_key"])
                        print(f"ITEM_FAILED {item['item_key']}: {result['error']}", flush=True)
                    completed_now += 1
                    now = time.monotonic()
                    if (now - last_prog) >= 30.0 or completed_now == total_pending:
                        _emit_progress(completed_now, total_pending, loop_started, wave)
                        last_prog = now
                        print(
                            f"  [{tag}] {len(done_keys)}/{len(slice_items)} "
                            f"({completed_now}/{total_pending} this run, {now-loop_started:.1f}s) "
                            f"last={item['item_key']}",
                            flush=True,
                        )

    # Strict final completeness assertion before writing .done.json marker!
    missing = expected_keys - done_keys
    if missing or unresolved:
        raise RuntimeError(
            f"Shard {tag} incomplete: {len(missing)} missing, {len(unresolved)} unresolved; "
            f"no automatic reevaluation: {sorted(missing)[:5]}"
        )

    cert = {
        "wave": wave,
        "shard_tag": tag,
        "start": s_idx,
        "end": e_idx,
        "expected_count": len(slice_items),
        "actual_count": len(done_keys),
        "expected_items": slice_items,
        "actual_item_keys": sorted(done_keys),
        "expected_optimization_evals": sum(int(it["budget"]) for it in slice_items),
        "actual_optimization_evals": sum(int(rec["total_evals"]) for rec in records.values()),
        "actual_oos_evals": sum(int(rec.get("oos_evals", 0)) for rec in records.values()),
        "actual_physical_evals": sum(int(rec["total_evals"]) + int(rec.get("oos_evals", 0)) for rec in records.values()),
        "host": host,
        "workers": workers,
        "elapsed_sec": round(time.monotonic() - loop_started, 2),
    }
    _write_json(done_path, cert)
    print(f"SHARD_COMPLETE {tag} count={len(done_keys)}/{len(slice_items)} optimization_evals={cert['actual_optimization_evals']}", flush=True)


if __name__ == "__main__":
    main()
