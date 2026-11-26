"""Generate Scheduleurm ultra-fine high-parallel JSONL batches for all 490 OR-v5 HPC shards.

Sharding policy:
  - 1,960 fresh runs / 4 items per shard = 490 shards (4 workers / 4 CPU / 8192 MB RAM each)
  - Strict single-thread BLAS/OpenMP per worker (OMP=MKL=OPENBLAS=NUMEXPR=1)
  - Wave 0 Formal Preflight: 4 representative shards selected directly from the canonical
    490 shards (1 ed24, 1 microgrid24, 1 ablation, 1 synthetic N=300/500). They use exact
    formal identities and count directly toward the 490 completed shards (no separate pilot).
  - Remaining 486 shards emitted into a separate batch released immediately after Wave 0
    passes technical sanity (exit 0, finite values, exact budget, valid marker identity).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v5_20261126/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v5_20261126_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = [f"node{i:03d}" for i in range(1, 8)]
PROJECT = "S-HetMOO-ORv5-20261126"

WAVES = (
    "wave1_eng_and_abl",
    "wave2_synth_n300_n500",
    "wave3_synth_n800",
)


def build_tasks(items_per_shard: int = 4, workers: int = 4) -> tuple[list[dict], list[dict], list[dict]]:
    all_tasks: list[dict] = []
    preflight_sigs: set[str] = set()
    picked_kinds: set[str] = set()

    for wave in WAVES:
        manifest_path = MANIFEST_DIR / f"{wave}.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        items = data["items"]
        n_items = len(items)
        for start in range(0, n_items, items_per_shard):
            end = min(start + items_per_shard, n_items)
            tag = f"shard_{start:05d}_{end:05d}"
            sig = f"{PROJECT}/{wave}/{tag}/cpu{workers}"
            cmd = (
                f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
                f"--manifest cluster/or_v5_20261126/manifests/{wave}.json "
                f"--start {start} --end {end} --workers {workers} "
                f"--out-dir {REMOTE_RESULTS}/{wave} --shard-tag {tag}"
            )
            task = {
                "description": f"OR-v5 {wave}/{tag} ({end - start} items, {workers} workers)",
                "cmd": cmd,
                "cwd": REMOTE_SRC,
                "signature": sig,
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
            all_tasks.append(task)

            # Pick 4 deterministic representative shards for Wave 0 formal preflight
            slice_items = items[start:end]
            t0 = slice_items[0]["task_type"]
            if wave == "wave1_eng_and_abl":
                if t0 == "ed24" and "ed24" not in picked_kinds and slice_items[0]["budget"] == 300:
                    picked_kinds.add("ed24")
                    preflight_sigs.add(sig)
                elif t0 == "microgrid24" and "microgrid24" not in picked_kinds and slice_items[0]["budget"] == 300:
                    picked_kinds.add("microgrid24")
                    preflight_sigs.add(sig)
                elif t0 == "ablation" and "ablation" not in picked_kinds:
                    picked_kinds.add("ablation")
                    preflight_sigs.add(sig)
            elif wave == "wave2_synth_n300_n500":
                if "phase4_n300" not in picked_kinds and slice_items[0]["budget"] == 300:
                    picked_kinds.add("phase4_n300")
                    preflight_sigs.add(sig)

    preflight = [t for t in all_tasks if t["signature"] in preflight_sigs]
    remaining = [t for t in all_tasks if t["signature"] not in preflight_sigs]
    if len(preflight) != 4:
        raise ValueError(f"Expected 4 representative preflight shards, got {len(preflight)}: {picked_kinds}")
    return all_tasks, preflight, remaining


def main() -> None:
    all_tasks, preflight, remaining = build_tasks(items_per_shard=4, workers=4)

    def _dump(path: Path, tasks: list[dict]) -> None:
        path.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")

    _dump(HERE / "or_v5_hpc_490_all_tasks.jsonl", all_tasks)
    _dump(HERE / "or_v5_hpc_wave0_preflight_4_tasks.jsonl", preflight)
    _dump(HERE / "or_v5_hpc_remaining_486_tasks.jsonl", remaining)

    # Also write HPC pytest verification task
    pytest_task = {
        "description": "OR-v5 HPC production venv full pytest regression suite",
        "cmd": (
            f"{ENV_PREFIX}{REMOTE_PYTHON} -m pytest -v "
            "s_hetmoo/test_s_hetmoo.py s_hetmoo/test_mean_gp_conditioning.py "
            "engineering_cases/test_ed_queue.py baselines/test_output_coordinates.py "
            "phase0_tan_errata/test_phase0_errata.py"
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
    _dump(HERE / "or_v5_hpc_pytest_task.jsonl", [pytest_task])

    summary = {
        "project": PROJECT,
        "total_shards": len(all_tasks),
        "preflight_shards": len(preflight),
        "remaining_shards": len(remaining),
        "wave_shards": {w: sum(1 for t in all_tasks if f"/{w}/" in t["signature"]) for w in WAVES},
        "preflight_signatures": [t["signature"] for t in preflight],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
