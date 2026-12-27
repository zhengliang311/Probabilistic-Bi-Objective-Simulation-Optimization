"""Build the v5 development bundle and Scheduleurm Slurm-lease task files locally."""

import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_dev_20261227 import build_dev_pilot as frozen
from s_hetmoo_v5.runner_v5 import FH_HETKG_V5_VARIANTS, V5_SOURCE_SHA256, v5_source_sha256

CELLS, DEV_SEEDS, OPS_PROBLEMS = frozen.CELLS, frozen.DEV_SEEDS, frozen.OPS_PROBLEMS
CORE_METHODS = [m for m in FH_HETKG_V5_VARIANTS if m != "FH-HetKG-NoBasis"]
SLURM_NODES = [f"slurm_node{i:03d}" for i in range(1, 7)]
PROJECT = "FH-HetKG-v5-Dev-20261227"
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_v5_dev_20261227/source"
REMOTE_RESULTS = "/home/zhengliang01/fh_hetkg_v5_dev_20261227_results/dev_panel"
MANIFEST = OUT_DIR / "manifests" / "dev_panel_705.json"
SOURCE_MANIFEST = OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
CANARY_KEY = "Microgrid-BESS-24|B300|FH-HetKG|s100"


def _chunks():
    """Longest processing time first, bounded to four waves per four-worker lease."""
    items = []
    for problem, budget in CELLS:
        methods = FH_HETKG_V5_VARIANTS if problem in ("ED-Staff-24", "HD-Spectral-30") else CORE_METHODS
        for method in methods:
            # Relative scheduling estimates only. Operational rows also require OOS draws.
            weight = budget * (1.25 if method == "FH-HetKG-Stop" else 1.)
            if problem in OPS_PROBLEMS:
                weight += 100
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
           f"{frozen.REMOTE_PY} -B -u -m s_hetmoo_v5.runner_v5 "
           f"--manifest {MANIFEST.relative_to(ROOT).as_posix()} "
           f"--start {start} --end {end} --workers {cpu} --out-dir {out} --shard-tag {tag}")
    return dict(description=f"FH-HetKG v5 {suite} {tag} (runs={len(chunk)}, workers={cpu})",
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


def _pack_source_bundle():
    # The original source list carries the exact comparator dependencies, data and task map.
    old = json.loads((frozen.OUT_DIR / "SOURCE_MANIFEST_SHA256.json").read_text(encoding="utf-8"))
    files = [*(ROOT / name for name in old), *(ROOT / "s_hetmoo_v5").glob("*.py"),
             *OUT_DIR.glob("*.py"), MANIFEST]
    bundle = OUT_DIR / "source_bundle_fh_hetkg_v5_dev.tar.gz"
    hashes = {}
    with tarfile.open(bundle, "w:gz") as archive:
        for path in sorted(files):
            rel = path.relative_to(ROOT).as_posix()
            content = path.read_bytes()
            hashes[rel] = hashlib.sha256(content).hexdigest()
            if rel in old and hashes[rel] != old[rel]:
                raise ValueError(f"Frozen development dependency changed: {rel}")
            archive.addfile(archive.gettarinfo(str(path), arcname=rel), io.BytesIO(content))
        hashes["v5_source_sha256"] = v5_source_sha256(hashes)
        SOURCE_MANIFEST.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
        archive.add(SOURCE_MANIFEST, arcname=SOURCE_MANIFEST.relative_to(ROOT).as_posix())
    return bundle


def main():
    items = build_items()
    if len(items) != 705 or len({item["item_key"] for item in items}) != 705:
        raise ValueError("Expected 705 distinct v5 development rows")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    panel = dict(name=PROJECT, dev_seeds=DEV_SEEDS, n_items=len(items), items=items,
                 v5_source_sha256=V5_SOURCE_SHA256)
    MANIFEST.write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
    tasks = _shard_lpt(items)
    if len(tasks) != 45 or DEV_SEEDS != list(range(100, 105)):
        raise ValueError("Expected 45 shards and development seeds 100 through 104")
    canary = next(item for item in items if item["item_key"] == CANARY_KEY)
    bundle = _pack_source_bundle()
    full = OUT_DIR / f"dev_panel_{len(tasks)}_tasks.jsonl"
    full.write_text("".join(json.dumps(t) + "\n" for t in tasks), encoding="utf-8")
    single = OUT_DIR / "dev_canary_1_task.jsonl"
    single.write_text(json.dumps(_task([canary], canary=True)) + "\n", encoding="utf-8")
    print(f"{MANIFEST.name} contains {len(items)} runs in {len(tasks)} shards ({full.name})")
    print(f"{single.name} contains one separate canary for {CANARY_KEY}")
    print(f"{bundle.name} contains {bundle.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
