"""Generate Scheduleurm ultra-high-parallel LPT-balanced JSONL batches for all 7,000 fresh OR-v6 runs.

Adaptive sharding policy (exploiting LPT descending-weight manifest ordering):
  - Heavy items (weight >= 20.0; SAASBO/BoTorch/hetGP N=800): 2 items/shard (cpu=2, ram_mb=4096)
  - Medium items (6.0 <= weight < 20.0):                      4 items/shard (cpu=4, ram_mb=8192)
  - Light items (weight < 6.0):                               8 items/shard (cpu=4, ram_mb=8192)
  - Strict single-thread BLAS/OpenMP/PyTorch per worker (OMP=MKL=OPENBLAS=NUMEXPR=1)
  - Global submission order: descending max item weight (LPT) so heaviest N=800 shards start
    immediately across node001..node007 and eliminate tail stragglers.
  - Wave 0 Formal Preflight: 5 canonical shards selected directly from the manifest covering
    ed24, microgrid24, ablation, phase4 N=300, and SK-MOO-MOCBA/upgraded baselines (counts
    directly toward final merged archive — zero throwaway pilot runs).
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v6_20261126/source"
REMOTE_RESULTS = "/home/zhengliang01/shetmoo_or_v6_20261126_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = [f"node{i:03d}" for i in range(1, 8)]
PROJECT = "S-HetMOO-ORv6f-20261126"

WAVES = (
    "wave1_eng_and_abl",
    "wave2_synth_n300_n500",
    "wave3_synth_n800",
)


def _adaptive_slices(items: list[dict]) -> list[tuple[int, int, int]]:
    """Partition LPT-sorted items into contiguous (start, end, workers) slices."""
    slices: list[tuple[int, int, int]] = []
    n = len(items)
    pos = 0
    while pos < n:
        w0 = float(items[pos].get("weight", 1.0))
        if w0 >= 20.0:
            size, workers = 2, 2
        elif w0 >= 6.0:
            size, workers = 4, 4
        else:
            size, workers = 8, 4
        end = min(pos + size, n)
        # Keep shard homogeneous across weight tiers
        while end > pos + 1:
            wk = float(items[end - 1].get("weight", 1.0))
            if (w0 >= 20.0 and wk < 20.0) or (6.0 <= w0 < 20.0 and wk < 6.0):
                end -= 1
            else:
                break
        actual_workers = min(workers, end - pos)
        slices.append((pos, end, actual_workers))
        pos = end
    return slices


def build_tasks() -> tuple[list[dict], list[dict], list[dict]]:
    all_records: list[tuple[float, dict]] = []
    preflight_sigs: set[str] = set()
    picked_kinds: set[str] = set()

    for wave in WAVES:
        manifest_path = MANIFEST_DIR / f"{wave}.json"
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        items = data["items"]
        slices = _adaptive_slices(items)
        # Verify exact 1-to-1 contiguous partition
        covered = 0
        for s, e, _ in slices:
            assert s == covered, f"Gap in slice {wave}: {s} != {covered}"
            covered = e
        assert covered == len(items), f"Incomplete coverage in {wave}: {covered} != {len(items)}"

        for start, end, workers in slices:
            tag = f"shard_{start:05d}_{end:05d}"
            sig = f"{PROJECT}/{wave}/{tag}/cpu{workers}"
            slice_items = items[start:end]
            max_w = max(float(it.get("weight", 1.0)) for it in slice_items)
            cmd = (
                f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m cluster.shard_worker "
                f"--manifest cluster/or_v6_20261126/manifests/{wave}.json "
                f"--start {start} --end {end} --workers {workers} "
                f"--out-dir {REMOTE_RESULTS}/{wave} --shard-tag {tag}"
            )
            task = {
                "description": f"OR-v6 {wave}/{tag} ({end - start} items, {workers} workers, maxW={max_w:.1f})",
                "cmd": cmd,
                "cwd": REMOTE_SRC,
                "signature": sig,
                "project": PROJECT,
                "cpu": workers,
                "ram_mb": 2560 if workers >= 4 else 1536,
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

            # Pick 5 fast, representative canonical shards for Wave 0 formal preflight
            # (strictly light/fast N=300/500 shards so preflight finishes in ~1-3 minutes!)
            if max_w <= 6.0:
                task_types = {it["task_type"] for it in slice_items}
                methods = {it.get("method") for it in slice_items}
                if wave == "wave1_eng_and_abl":
                    if "ed24" in task_types and "ed24" not in picked_kinds:
                        picked_kinds.add("ed24")
                        preflight_sigs.add(sig)
                    elif "microgrid24" in task_types and "microgrid24" not in picked_kinds:
                        picked_kinds.add("microgrid24")
                        preflight_sigs.add(sig)
                    elif "ablation" in task_types and "ablation" not in picked_kinds:
                        picked_kinds.add("ablation")
                        preflight_sigs.add(sig)
                elif wave == "wave2_synth_n300_n500":
                    if "SK-MOO-MOCBA" in methods and "sk_moo" not in picked_kinds:
                        picked_kinds.add("sk_moo")
                        preflight_sigs.add(sig)
                    elif (
                        any(m in methods for m in ("BoTorch-qLogNEHVI", "hetGP-cParEGO", "MORBO-c"))
                        and "upgraded_ext" not in picked_kinds
                    ):
                        picked_kinds.add("upgraded_ext")
                        preflight_sigs.add(sig)

    # Sort globally by descending max item weight (LPT) so heaviest shards dispatch FIRST
    all_records.sort(key=lambda pair: (-pair[0], pair[1]["signature"]))
    all_tasks = [t for _, t in all_records]
    preflight = [t for t in all_tasks if t["signature"] in preflight_sigs]
    remaining = [t for t in all_tasks if t["signature"] not in preflight_sigs]
    if len(preflight) < 4:
        raise ValueError(f"Expected >= 4 preflight shards, got {len(preflight)}: {picked_kinds}")
    return all_tasks, preflight, remaining


def main() -> None:
    all_tasks, preflight, remaining = build_tasks()

    def _dump(path: Path, tasks: list[dict]) -> None:
        path.write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")

    _dump(HERE / f"or_v6_hpc_{len(all_tasks)}_all_tasks.jsonl", all_tasks)
    _dump(HERE / f"or_v6_hpc_wave0_preflight_{len(preflight)}_tasks.jsonl", preflight)
    _dump(HERE / f"or_v6_hpc_remaining_{len(remaining)}_tasks.jsonl", remaining)

    pytest_task = {
        "description": "OR-v6 HPC production venv full pytest regression suite (50 tests)",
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
    _dump(HERE / "or_v6_hpc_pytest_task.jsonl", [pytest_task])

    summary = {
        "project": PROJECT,
        "total_shards": len(all_tasks),
        "preflight_shards": len(preflight),
        "remaining_shards": len(remaining),
        "wave_shards": {w: sum(1 for t in all_tasks if f"/{w}/" in t["signature"]) for w in WAVES},
        "cpu_breakdown": {
            f"cpu{c}": sum(1 for t in all_tasks if t["cpu"] == c)
            for c in sorted({t["cpu"] for t in all_tasks})
        },
        "preflight_signatures": [t["signature"] for t in preflight],
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
