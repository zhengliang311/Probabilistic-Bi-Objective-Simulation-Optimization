"""Generate Scheduleurm high-parallel LPT-balanced JSONL batches for all 1,920 fresh OR-v7 runs.

Uniform, transparently documented sharding policy (all items are fast Stage-3 S-HetMOO / Pooled / ablation runs):
  - 240 contiguous shards of 8 items each (cpu=4, --workers 4, ram_mb=4096)
  - Strict single-thread BLAS/OpenMP/PyTorch per worker (OMP=MKL=OPENBLAS=NUMEXPR=1)
  - Global LPT ordering (descending max item weight so N=800 runs start first)
  - Allowed nodes: node002..node007 (avoiding overloaded node001)
  - Wave 0 Formal Preflight: 4 canonical shards covering ed24, microgrid24, ablation, and phase4
    (counts directly toward final merged archive — zero throwaway pilot runs).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v7_20261127/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v7_20261127_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = [f"node{i:03d}" for i in range(2, 8)]  # node002..node007
PROJECT = "S-HetMOO-ORv7-20261127"

WAVES = (
    "wave1_eng_and_abl",
    "wave2_synth_n300_n500",
    "wave3_synth_n800",
)

SHARD_SIZE = 8
WORKERS = 4
RAM_MB = 4096


def build_tasks() -> tuple[list[dict], list[dict], list[dict]]:
    all_records: list[tuple[float, dict]] = []
    preflight_sigs: set[str] = set()
    picked_kinds: set[str] = set()

    for wave in WAVES:
        manifest_path = MANIFEST_DIR / f"{wave}.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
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
                f"--manifest cluster/or_v7_20261127/manifests/{wave}.json "
                f"--start {start} --end {end} --workers {WORKERS} "
                f"--out-dir {REMOTE_RESULTS}/{wave} --shard-tag {tag}"
            )
            task = {
                "description": f"OR-v7 {wave}/{tag} ({end - start} items, {WORKERS} workers, maxW={max_w:.1f})",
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

            # Pick 4 fast representative Wave-0 preflight shards covering ed24, microgrid24, ablation, phase4
            task_types = {it["task_type"] for it in slice_items}
            if wave == "wave1_eng_and_abl" and max_w <= 2.0:
                if "ed24" in task_types and "ed24" not in picked_kinds:
                    picked_kinds.add("ed24")
                    preflight_sigs.add(sig)
                elif "microgrid24" in task_types and "microgrid24" not in picked_kinds:
                    picked_kinds.add("microgrid24")
                    preflight_sigs.add(sig)
                elif "ablation" in task_types and "ablation" not in picked_kinds:
                    picked_kinds.add("ablation")
                    preflight_sigs.add(sig)
            elif wave == "wave2_synth_n300_n500" and max_w <= 2.0:
                if "phase4" not in picked_kinds:
                    picked_kinds.add("phase4")
                    preflight_sigs.add(sig)

    all_records.sort(key=lambda pair: (-pair[0], pair[1]["signature"]))
    all_tasks = [t for _, t in all_records]
    preflight = [t for t in all_tasks if t["signature"] in preflight_sigs]
    remaining = [t for t in all_tasks if t["signature"] not in preflight_sigs]
    if len(preflight) != 4:
        raise ValueError(f"Expected 4 preflight shards, got {len(preflight)}: {picked_kinds}")
    return all_tasks, preflight, remaining


def main() -> None:
    all_tasks, preflight, remaining = build_tasks()

    def _dump(path: Path, tasks: list[dict]) -> None:
        path.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")

    _dump(HERE / f"or_v7_hpc_{len(all_tasks)}_all_tasks.jsonl", all_tasks)
    _dump(HERE / f"or_v7_hpc_wave0_preflight_{len(preflight)}_tasks.jsonl", preflight)
    _dump(HERE / f"or_v7_hpc_remaining_{len(remaining)}_tasks.jsonl", remaining)

    pytest_task = {
        "description": "OR-v7 HPC production venv full pytest regression suite (52 tests)",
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
    _dump(HERE / "or_v7_hpc_pytest_task.jsonl", [pytest_task])

    gpu2_merge_task = {
        "description": "OR-v7 GPU2 zero-conflict 7160-record merge, audits, tables, and figures",
        "cmd": "bash /home/erzhu419/shetmoo_or_v7_20261127/source/cluster/or_v7_20261127/collect_analyze_or_v7.sh",
        "cwd": "/home/erzhu419/shetmoo_or_v7_20261127/source",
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
    _dump(HERE / "collect_analyze_gpu2_task.jsonl", [gpu2_merge_task])

    summary = {
        "project": PROJECT,
        "total_shards": len(all_tasks),
        "preflight_shards": len(preflight),
        "remaining_shards": len(remaining),
        "ram_mb_per_shard": RAM_MB,
        "cpu_per_shard": WORKERS,
        "allowed_nodes": HPC_NODES,
        "wave_shards": {w: sum(1 for t in all_tasks if f"/{w}/" in t["signature"]) for w in WAVES},
        "preflight_signatures": [t["signature"] for t in preflight],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
