"""Single-threaded v7.2 mechanism shard worker for N=1000 expansion.

Invokes the exact frozen `s_hetmoo_v7_2.runner_v7_2` experiment and validator
functions without modifying any protected source directory.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import socket
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[name] = "1"
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as dev
from s_hetmoo_v3.runner_v3 import _atomic_write
from s_hetmoo_v7_2.runner_v7_2 import (
    DEV_SEEDS,
    V72_SOURCE_SHA256,
    _exec_item,
    check_seed,
    environment,
    matches_fields,
    shard_binding,
    validate_binding,
    validate_v72_record,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--workers", type=int, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--shard-tag", default="")
    args = parser.parse_args()

    panel = json.loads(args.manifest.read_text(encoding="utf-8"))
    if panel["v72_source_sha256"] != V72_SOURCE_SHA256:
        raise ValueError("v7.2 source mismatch with B=1000 mechanism manifest")
    for seed in panel["dev_seeds"]:
        check_seed(seed)
    for item in panel["items"]:
        check_seed(item["seed"])
    if panel["dev_seeds"] != list(DEV_SEEDS) or not 0 <= args.start < args.end <= len(panel["items"]):
        raise ValueError("Invalid development seed list or shard range")
    dev.verify_dependencies()

    items = panel["items"][args.start:args.end]
    tag = args.shard_tag or f"shard_{args.start:05d}_{args.end:05d}"
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"{tag}.jsonl"
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    binding = shard_binding(items, V72_SOURCE_SHA256)
    expected = {item["item_key"]: item for item in items}

    done: list[str] = []
    for line in content.splitlines():
        if line.strip():
            row = json.loads(line)
            key = row["_item_key"]
            validate_v72_record(row, expected[key], binding)
            done.append(key)

    failure_path = args.out_dir / f"{tag}.failures.json"
    failures = json.loads(failure_path.read_text(encoding="utf-8")) if failure_path.exists() else []
    for failure in failures:
        validate_binding(failure, expected[failure["item_key"]], binding)
    recorded = set(done) | {row["item_key"] for row in failures}
    if (
        not items
        or len(expected) != len(items)
        or len(items) != args.end - args.start
        or len(recorded) != len(done) + len(failures)
        or not recorded <= expected.keys()
    ):
        raise ValueError(f"Manifest and checkpoint disagree for {tag}")

    receipt = args.out_dir / f"{tag}.done.json"
    summary = dict(
        shard=tag,
        start=args.start,
        end=args.end,
        completed=len(items),
        total=len(items),
        **binding,
    )
    if receipt.exists():
        if len(done) != len(items) or not matches_fields(json.loads(receipt.read_text(encoding="utf-8")), summary):
            raise ValueError(f"Incompatible completion receipt for {tag}")
        return

    pending = [item for item in items if item["item_key"] not in recorded]
    pending.sort(key=lambda item: -float(item.get("weight", 1.0)))
    start = time.monotonic()
    with ProcessPoolExecutor(max_workers=max(1, args.workers), mp_context=mp.get_context("spawn")) as pool:
        futures = {pool.submit(_exec_item, item): item["item_key"] for item in pending}
        for future in as_completed(futures):
            key = futures[future]
            try:
                row = future.result()
                validate_v72_record(row, expected[key], binding)
                line = json.dumps(row, allow_nan=False)
            except Exception as exc:
                failure = dict(
                    item_key=key,
                    error=str(exc),
                    traceback=traceback.format_exc(),
                    v72_source_sha256=V72_SOURCE_SHA256,
                    config=binding["variant_configs"][expected[key]["method"]],
                )
                failures.append(failure)
                _atomic_write(failure_path, json.dumps(failures, indent=2))
                continue
            content += line + "\n"
            _atomic_write(path, content)
            done.append(key)
            print(
                "SCHEDULEURM_PROGRESS "
                + json.dumps(
                    dict(
                        current=len(done),
                        total=len(items),
                        unit="run",
                        shard=tag,
                        elapsed_seconds=round(time.monotonic() - start, 2),
                    )
                ),
                flush=True,
            )

    if failures:
        raise RuntimeError(f"Shard {tag} had {len(failures)} failures: {failures[0]['error']}")
    summary.update(
        host=socket.gethostname(),
        elapsed_sec=round(time.monotonic() - start, 2),
        environment=environment(),
    )
    _atomic_write(receipt, json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
