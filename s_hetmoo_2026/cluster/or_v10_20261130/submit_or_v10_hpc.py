"""Generate Scheduleurm high-parallel LPT-balanced JSONL batches for all 2,680 fresh OR-v10 Stage-1 runs.

Sharding policy:
  - 335 contiguous shards of 8 items each (cpu=4, --workers 4, ram_mb=4096)
  - Strict single-thread BLAS/OpenMP/PyTorch per worker (OMP=MKL=OPENBLAS=NUMEXPR=1)
  - Global LPT ordering (descending max item weight so N=800 runs start first!)
  - Allowed nodes: node002, node003, node004, node005, node006, node007 (avoiding node001)
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v10_20261130_prod/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v10_20261130_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = ["node002", "node003", "node004", "node005", "node006", "node007"]
PROJECT = "S-HetMOO-ORv10-20261130"

WAVES = (
    "wave1_eng_and_abl",
    "wave2_synth_n300_n500",
    "wave3_synth_n800",
)

SHARD_SIZE = 8
WORKERS = 4
RAM_MB = 4096


def main() -> None:
    all_records: list[tuple[float, dict]] = []
    for wave in WAVES:
        data = json.loads((MANIFEST_DIR / f"{wave}.json").read_text(encoding="utf-8"))
        items = data["items"]
        n = len(items)
        if n % SHARD_SIZE != 0:
            raise ValueError(f"Expected {wave} fresh count ({n}) divisible by {SHARD_SIZE}")

        for start in range(0, n, SHARD_SIZE):
            end = min(start + SHARD_SIZE, n)
            tag = f"shard_{start:05d}_{end:05d}"
            sig = f"{PROJECT}/{wave}/{tag}/cpu{WORKERS}"
            slice_items = items[start:end]
            max_w = max(float(it.get("weight", 1.0)) for it in slice_items)
            cmd = (
                f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
                f"--manifest cluster/or_v10_20261130/manifests/{wave}.json "
                f"--start {start} --end {end} --workers {WORKERS} "
                f"--out-dir {REMOTE_RESULTS}/{wave} --shard-tag {tag}"
            )
            task = {
                "description": f"OR-v10 {wave}/{tag} ({end - start} items, {WORKERS}w, maxW={max_w:.1f})",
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
            all_records.append((max_w, task))

    all_records.sort(key=lambda pair: (-pair[0], pair[1]["signature"]))
    all_tasks = [t for _, t in all_records]
    out_all = HERE / f"or_v10_hpc_{len(all_tasks)}_all_tasks.jsonl"
    out_all.write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in all_tasks),
        encoding="utf-8",
    )

    pytest_task = {
        "description": "OR-v10 HPC production venv full pytest regression suite",
        "cmd": (
            f"{ENV_PREFIX}{REMOTE_PYTHON} -m pytest -v "
            "s_hetmoo/test_s_hetmoo.py s_hetmoo/test_mean_gp_conditioning.py "
            "engineering_cases/test_ed_queue.py baselines/test_output_coordinates.py "
            "baselines/test_baselines_rigor_or_v6.py phase0_tan_errata/test_phase0_errata.py"
        ),
        "cwd": REMOTE_SRC,
        "signature": f"{PROJECT}/preflight/hpc_pytest",
        "project": PROJECT,
        "cpu": 2,
        "ram_mb": 4096,
        "vram": 0,
        "priority": "high",
        "skip_launch_staging": True,
        "max_auto_retry": 0,
        "reroute_on_node_down": False,
        "env_spec": "none",
        "allow_no_ckpt": True,
        "allowed_nodes": HPC_NODES,
    }
    (HERE / "or_v10_hpc_pytest_task.jsonl").write_text(
        json.dumps(pytest_task, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    gpu2_merge_task = {
        "description": "OR-v10 GPU2 zero-conflict 7160-record merge, trajectory summaries & audits",
        "cmd": "bash /home/erzhu419/shetmoo_or_v10_20261130/source/cluster/or_v10_20261130/collect_analyze_or_v10.sh",
        "cwd": "/home/erzhu419/shetmoo_or_v10_20261130/source",
        "signature": f"{PROJECT}/gpu2/merge_and_analyze",
        "project": PROJECT,
        "cpu": 4,
        "ram_mb": 8192,
        "vram": 0,
        "priority": "high",
        "skip_launch_staging": True,
        "max_auto_retry": 0,
        "reroute_on_node_down": False,
        "env_spec": "none",
        "allow_no_ckpt": True,
        "allowed_nodes": ["gpu2"],
    }
    (HERE / "collect_analyze_gpu2_task.jsonl").write_text(
        json.dumps(gpu2_merge_task, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(
        json.dumps(
            {
                "project": PROJECT,
                "total_shards": len(all_tasks),
                "wave_shards": {w: sum(1 for t in all_tasks if f"/{w}/" in t["signature"]) for w in WAVES},
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
