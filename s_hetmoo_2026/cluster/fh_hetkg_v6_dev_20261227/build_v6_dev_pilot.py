"""Build the v6 source manifest and Scheduleurm Slurm-lease tasks locally."""

import hashlib
import json
import sys
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_dev_20261227 import build_dev_pilot as frozen
from s_hetmoo_v6.runner_v6 import (
    FH_HETKG_V6_VARIANTS, V6_SOURCE_SHA256, environment, v6_source_sha256,
)

CELLS, DEV_SEEDS, OPS_PROBLEMS = frozen.CELLS, frozen.DEV_SEEDS, frozen.OPS_PROBLEMS
CORE_METHODS = [m for m in FH_HETKG_V6_VARIANTS if m != "FH-HetKG-NoBasis"]
SLURM_NODES = [f"slurm_node{i:03d}" for i in range(1, 7)]
PROJECT = "FH-HetKG-v6-Dev-20261227"
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_v6_dev_20261227/source"
REMOTE_RESULTS = "/home/zhengliang01/fh_hetkg_v6_dev_20261227_results/dev_panel"
MANIFEST = OUT_DIR / "manifests" / "dev_panel_705.json"
SOURCE_MANIFEST = OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
CANARY_KEY = "Microgrid-BESS-24|B300|FH-HetKG|s100"


def _chunks():
    """Longest processing time first, bounded to four waves per four-worker lease."""
    items = []
    for problem, budget in CELLS:
        methods = FH_HETKG_V6_VARIANTS if problem in ("ED-Staff-24", "HD-Spectral-30") else CORE_METHODS
        for method in methods:
            # Relative scheduling estimates only. Operational rows also require OOS draws.
            weight = budget + (100 if problem in OPS_PROBLEMS else 0)
            for seed in DEV_SEEDS:
                items.append(dict(item_key=f"{problem}|B{budget}|{method}|s{seed}",
                                  problem=problem, budget=budget, method=method, seed=seed,
                                  n_oos=1000, record_trace=budget == 500, weight=weight))
    bins = [[] for _ in range((len(items) + 15) // 16)]
    load = [0.] * len(bins)
    for item in sorted(items, key=lambda r: (-r["weight"], r["item_key"])):
        i = min((i for i, chunk in enumerate(bins) if len(chunk) < 16), key=load.__getitem__)
        bins[i].append(item)
        load[i] += item["weight"]
    return bins


def build_items():
    items = [item for chunk in _chunks() for item in chunk]
    for i, item in enumerate(items):
        item["idx"] = i
    return items


def _task(chunk, *, canary=False):
    start = chunk[0]["idx"]
    end = start + len(chunk)
    cpu = min(4, len(chunk))
    tag = f"shard_{start:05d}_{end:05d}"
    suite = "dev_canary" if canary else "dev_panel"
    out = REMOTE_RESULTS.rsplit("/", 1)[0] + "/" + suite
    cmd = ("OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
           f"{frozen.REMOTE_PY} -B -u -m s_hetmoo_v6.runner_v6 "
           f"--manifest {MANIFEST.relative_to(ROOT).as_posix()} "
           f"--start {start} --end {end} --workers {cpu} --out-dir {out} --shard-tag {tag}")
    return dict(description=f"FH-HetKG v6 {suite} {tag} (runs={len(chunk)}, workers={cpu})",
                cmd=cmd, cwd=REMOTE_WORK, signature=f"{PROJECT}/{suite}/{tag}/cpu{cpu}",
                project=PROJECT, cpu=cpu, ram_mb=4096, vram=0, priority="high",
                skip_launch_staging=True, max_auto_retry=0, reroute_on_node_down=False,
                env_spec="none", allow_no_ckpt=True,
                allowed_nodes=["slurm_node001"] if canary else SLURM_NODES)


def _shard_lpt(items):
    tasks = []
    start = 0
    for chunk in _chunks():
        end = start + len(chunk)
        tasks.append(_task(items[start:end]))
        start = end
    return tasks


def _source_manifest():
    """Validate the frozen dependency set before writing the all-source receipt."""
    old = json.loads((frozen.OUT_DIR / "SOURCE_MANIFEST_SHA256.json").read_text(encoding="utf-8"))
    files = [*(ROOT / name for name in old), *(ROOT / "s_hetmoo_v6").glob("*.py"),
             *OUT_DIR.glob("*.py"), MANIFEST]
    hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(files)}
    for name, expected in old.items():
        if hashes[name] != expected:
            raise ValueError(f"Frozen development dependency changed: {name}")
    if v6_source_sha256(hashes) != V6_SOURCE_SHA256:
        raise ValueError("v6 Python files changed during build")
    hashes.update(v6_source_sha256=V6_SOURCE_SHA256, environment=environment())
    SOURCE_MANIFEST.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    return len(old)


def main():
    items = build_items()
    if len(items) != 705 or len({item["item_key"] for item in items}) != 705:
        raise ValueError("Expected 705 distinct v6 development rows")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    panel = dict(name=PROJECT, dev_seeds=DEV_SEEDS, n_items=len(items), items=items,
                 v6_source_sha256=V6_SOURCE_SHA256)
    MANIFEST.write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
    tasks = _shard_lpt(items)
    if len(tasks) != 45 or DEV_SEEDS != list(range(100, 105)):
        raise ValueError("Expected 45 shards and development seeds 100 through 104")
    canary = next(item for item in items if item["item_key"] == CANARY_KEY)
    n_frozen = _source_manifest()
    full = OUT_DIR / f"dev_panel_{len(tasks)}_tasks.jsonl"
    full.write_text("".join(json.dumps(t) + "\n" for t in tasks), encoding="utf-8")
    single = OUT_DIR / "dev_canary_1_task.jsonl"
    single.write_text(json.dumps(_task([canary], canary=True)) + "\n", encoding="utf-8")
    print(f"{MANIFEST.name} contains {len(items)} runs in {len(tasks)} shards ({full.name})")
    print(f"{single.name} contains one separate canary for {CANARY_KEY}")
    print(f"{SOURCE_MANIFEST.name} created, {n_frozen}/{n_frozen} frozen dependency hashes match")
    print(f"V6_SOURCE_SHA256 = {V6_SOURCE_SHA256}")


if __name__ == "__main__":
    main()
