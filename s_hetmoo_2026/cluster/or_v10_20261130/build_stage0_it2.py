"""Build & generate Scheduleurm tasks for OR-v10 Stage-0 Iteration-2 Stress Gate (70 runs, 1-wave 4w shards)."""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v10_20261130_it2/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v10_20261130_stage0_it2"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = ["node002", "node003", "node004", "node005", "node007"]
PROJECT = "S-HetMOO-ORv10-Stage0-It2"

SYNTH_PROBLEMS = ["Homo-Null-20", "HD-Nonlin-20", "HD-Skewed-20", "HD-Sparse-50"]
SYNTH_BUDGETS = [500, 800]
SYNTH_SEEDS = list(range(4000, 4005))

ENG_BUDGETS = [300, 500, 800]
ED_SEEDS = list(range(6001, 6006))
MG_SEEDS = list(range(7001, 7006))


def main() -> None:
    items = []
    for b in SYNTH_BUDGETS:
        w = 3.0 if b == 800 else 1.5
        for p in SYNTH_PROBLEMS:
            for s in SYNTH_SEEDS:
                items.append(
                    {
                        "task_type": "phase4",
                        "problem": p,
                        "budget": b,
                        "method": "S-HetMOO",
                        "seed": s,
                        "weight": w,
                        "item_key": f"phase4|{p}|N{b}|S-HetMOO|s{s}",
                    }
                )
    for b in ENG_BUDGETS:
        w = 4.0 if b == 800 else (2.5 if b == 500 else 1.5)
        for s in ED_SEEDS:
            items.append(
                {
                    "task_type": "ed24",
                    "problem": "ED-Staff-24",
                    "budget": b,
                    "method": "S-HetMOO",
                    "seed": s,
                    "n_oos": 1000,
                    "weight": w,
                    "item_key": f"ed24|ED-Staff-24|N{b}|S-HetMOO|s{s}",
                }
            )
        for s in MG_SEEDS:
            items.append(
                {
                    "task_type": "microgrid24",
                    "problem": "Microgrid-BESS-24",
                    "budget": b,
                    "method": "S-HetMOO",
                    "seed": s,
                    "n_oos": 1000,
                    "weight": w,
                    "item_key": f"microgrid24|Microgrid-BESS-24|N{b}|S-HetMOO|s{s}",
                }
            )

    items.sort(key=lambda it: (-float(it["weight"]), it["item_key"]))
    for idx, it in enumerate(items):
        it["idx"] = idx

    manifest = {
        "wave": "stage0_pilot_it2",
        "revision": "or_v10_20261130_stage0_it2",
        "total_items": len(items),
        "items": items,
    }
    m_path = MANIFEST_DIR / "stage0_pilot_it2.json"
    m_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    tasks = []
    shard_size = 4
    workers = 4
    for start in range(0, len(items), shard_size):
        end = min(start + shard_size, len(items))
        tag = f"shard_{start:05d}_{end:05d}"
        sig = f"{PROJECT}/stage0_pilot_it2/{tag}/cpu{workers}"
        max_w = max(float(it.get("weight", 1.0)) for it in items[start:end])
        cmd = (
            f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
            f"--manifest cluster/or_v10_20261130/manifests/stage0_pilot_it2.json "
            f"--start {start} --end {end} --workers {min(workers, end - start)} "
            f"--out-dir {REMOTE_RESULTS}/stage0_pilot_it2 --shard-tag {tag}"
        )
        tasks.append(
            {
                "description": f"OR-v10 Stage0-It2 {tag} ({end - start} items, {min(workers, end - start)}w, maxW={max_w:.1f})",
                "cmd": cmd,
                "cwd": REMOTE_SRC,
                "signature": sig,
                "project": PROJECT,
                "cpu": min(workers, end - start),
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
        )

    out_jsonl = HERE / f"or_v10_stage0_it2_{len(tasks)}_tasks.jsonl"
    out_jsonl.write_text(
        "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks),
        encoding="utf-8",
    )
    print(json.dumps({"manifest": str(m_path), "jsonl": str(out_jsonl), "n_shards": len(tasks), "n_items": len(items)}))


if __name__ == "__main__":
    main()
