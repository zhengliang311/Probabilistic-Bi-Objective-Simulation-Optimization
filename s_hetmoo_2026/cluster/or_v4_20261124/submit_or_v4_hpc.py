"""Generate Scheduleurm JSONL batch for all 245 OR-v4 HPC shards (1,960 fresh runs)."""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v4_20261124/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v4_20261124_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = [f"node{i:03d}" for i in range(1, 8)]
PROJECT = "S-HetMOO-ORv4-20261124"

WAVES = (
    "wave1_eng_and_abl",
    "wave2_synth_n300_n500",
    "wave3_synth_n800",
)


def build_tasks(items_per_shard: int = 8, workers: int = 4) -> list[dict]:
    tasks: list[dict] = []
    for wave in WAVES:
        manifest_path = MANIFEST_DIR / f"{wave}.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        n_items = len(data["items"])
        for start in range(0, n_items, items_per_shard):
            end = min(start + items_per_shard, n_items)
            tag = f"shard_{start:05d}_{end:05d}"
            cmd = (
                f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
                f"--manifest cluster/or_v4_20261124/manifests/{wave}.json "
                f"--start {start} --end {end} --workers {workers} "
                f"--out-dir {REMOTE_RESULTS}/{wave} --shard-tag {tag}"
            )
            tasks.append(
                {
                    "description": f"OR-v4 {wave}/{tag} ({end - start} items, {workers} workers)",
                    "cmd": cmd,
                    "cwd": REMOTE_SRC,
                    "signature": f"{PROJECT}/{wave}/{tag}/cpu{workers}",
                    "project": PROJECT,
                    "cpu": workers,
                    "ram_mb": 2048 * workers,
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
    return tasks


def main() -> None:
    tasks = build_tasks(items_per_shard=8, workers=4)
    out_jsonl = HERE / "or_v4_hpc_245_tasks.jsonl"
    out_jsonl.write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks),
        encoding="utf-8",
    )
    summary = {
        "project": PROJECT,
        "total_shards": len(tasks),
        "wave_shards": {
            w: sum(1 for t in tasks if f"/{w}/" in t["signature"]) for w in WAVES
        },
        "jsonl_path": str(out_jsonl),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
