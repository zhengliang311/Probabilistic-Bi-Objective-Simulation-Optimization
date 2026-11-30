"""Generate Scheduleurm LPT-balanced JSONL tasks for OR-v10 Stage-0 5-Seed Stress-Gate Pilot."""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "manifests" / "stage0_pilot.json"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v10_20261130/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v10_20261130_stage0"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = ["node002", "node003", "node004", "node005", "node007"]
PROJECT = "S-HetMOO-ORv10-Stage0"

SHARD_SIZE = 6
WORKERS = 4
RAM_MB = 4096


def main() -> None:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    items = data["items"]
    n = len(items)
    tasks = []
    for start in range(0, n, SHARD_SIZE):
        end = min(start + SHARD_SIZE, n)
        tag = f"shard_{start:05d}_{end:05d}"
        sig = f"{PROJECT}/stage0_pilot/{tag}/cpu{WORKERS}"
        max_w = max(float(it.get("weight", 1.0)) for it in items[start:end])
        cmd = (
            f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
            f"--manifest cluster/or_v10_20261130/manifests/stage0_pilot.json "
            f"--start {start} --end {end} --workers {WORKERS} "
            f"--out-dir {REMOTE_RESULTS}/stage0_pilot --shard-tag {tag}"
        )
        tasks.append(
            {
                "description": f"OR-v10 Stage0 {tag} ({end - start} items, {WORKERS}w, maxW={max_w:.1f})",
                "cmd": cmd,
                "cwd": REMOTE_SRC,
                "signature": sig,
                "project": PROJECT,
                "cpu": WORKERS,
                "ram_mb": RAM_MB,
                "vram": 0,
                "priority": "high",
                "skip_launch_staging": True,
                "max_auto_retry": 0,
                "reroute_on_node_down": False,
                "env_spec": "none",
                "allow_no_ckpt": True,
                "allowed_nodes": HPC_NODES,
            }
        )

    out_jsonl = HERE / f"or_v10_stage0_{len(tasks)}_tasks.jsonl"
    out_jsonl.write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks),
        encoding="utf-8",
    )
    print(json.dumps({"jsonl": str(out_jsonl), "n_shards": len(tasks), "n_items": n}))


if __name__ == "__main__":
    main()
