"""Package the FH-HetKG development panel and its separate Scheduleurm canary."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
MANIFEST = OUT_DIR / "manifests" / "dev_panel_1130.json"
PROJECT = "FH-HetKG-Dev-20261227"
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_dev_20261227/source"
REMOTE_RESULTS = "/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel"
REMOTE_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
SLURM_NODES = [
    "slurm_node001", "slurm_node002", "slurm_node003",
    "slurm_node004", "slurm_node005", "slurm_node006",
]
DEV_SEEDS = [100, 101, 102, 103, 104]
OPS_PROBLEMS = ["ED-Staff-24", "Microgrid-BESS-24"]
CELLS = [
    (problem, budget)
    for problem in [*OPS_PROBLEMS, "Het-RZDT2"]
    for budget in (300, 500, 800)
] + [
    (problem, budget)
    for problem in ("HD-Nonlin-20", "HD-Skewed-20", "HD-Spectral-30", "Homo-Null-20")
    for budget in (300, 500)
]
CORE_METHODS = [
    "FH-HetKG", "FH-HetKG-ScoreTail", "FH-HetKG-Hom", "FH-HetKG-Gauss",
    "FH-HetKG-Unrep", "FH-HetKG-Myopic", "FH-HetKG-FixedStage", "SHetKG",
    "BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "SK-MOO-MOCBA",
]
RAM_MB = {"SAASBO-cMOO": 16384, "BoTorch-qLogNEHVI": 8192, "MORBO-c": 8192}


def _weight(problem: str, budget: int, method: str) -> float:
    """Scheduling estimates in core minutes, using production costs and local FH timings."""
    if method == "SAASBO-cMOO":
        minutes = {300: 13.0, 500: 23.0, 800: 65.0}[budget]
        return round(minutes * 0.65, 2) if problem == "Het-RZDT2" else minutes
    if method == "BoTorch-qLogNEHVI":
        return {300: 2.0, 500: 4.5, 800: 15.0}[budget]
    if method == "hetGP-cParEGO":
        return {300: 1.3, 500: 4.2, 800: 18.0}[budget]
    if method == "MORBO-c":
        return round({300: 1.0, 500: 2.3, 800: 6.2}[budget] *
                     (1.2 if problem in OPS_PROBLEMS else 0.9), 2)
    if method == "SK-MOO-MOCBA":
        return {300: 0.4, 500: 0.92, 800: 2.48}[budget]
    if method == "SHetKG":
        return {300: 1.3, 500: 3.5, 800: 8.5}[budget]
    return {300: 0.2, 500: 0.5, 800: 2.2}[budget]


def build_items() -> list[dict]:
    """Return the same ordered panel for the runner and the remote analysis."""
    items = []
    for problem, budget in CELLS:
        methods = CORE_METHODS
        if problem in ("ED-Staff-24", "HD-Spectral-30"):
            methods = [*methods, "FH-HetKG-NoBasis"]
        for method in methods:
            for seed in DEV_SEEDS:
                items.append(dict(
                    item_key=f"{problem}|B{budget}|{method}|s{seed}",
                    problem=problem, budget=budget, method=method, seed=seed,
                    n_oos=1000, record_trace=False, weight=_weight(problem, budget, method),
                ))
    items.sort(key=lambda item: (-item["weight"], item["item_key"]))
    for idx, item in enumerate(items):
        item["idx"] = idx
    return items


def _task(chunk: list[dict], *, canary: bool = False) -> dict:
    start = chunk[0]["idx"]
    end = start + len(chunk)
    cpu = min(4, len(chunk))
    tag = f"shard_{start:05d}_{end:05d}"
    # The canary uses the identical manifest row, with a separate checkpoint and merge scope.
    suite = "dev_canary" if canary else "dev_panel"
    out_dir = REMOTE_RESULTS.rsplit("/", 1)[0] + "/" + suite
    return {
        "description": f"FH-HetKG {suite} {tag} (runs={len(chunk)}, workers={cpu})",
        "cmd": (
            "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            f"{REMOTE_PY} -u -m s_hetmoo_v3.runner_v3 "
            f"--manifest {MANIFEST.relative_to(ROOT).as_posix()} "
            f"--start {start} --end {end} --workers {cpu} "
            f"--out-dir {out_dir} --shard-tag {tag}"
        ),
        "cwd": REMOTE_WORK,
        "signature": f"{PROJECT}/{suite}/{tag}/cpu{cpu}",
        "project": PROJECT,
        "cpu": cpu,
        "ram_mb": max(RAM_MB.get(item["method"], 4096) for item in chunk),
        "vram": 0,
        "priority": "high",
        "skip_launch_staging": True,
        "max_auto_retry": 0,
        "reroute_on_node_down": False,
        "env_spec": "none",
        "allow_no_ckpt": True,
        "allowed_nodes": ["slurm_node001"] if canary else SLURM_NODES,
    }


def _shard_lpt(items: list[dict]) -> list[dict]:
    """Dispatch longest jobs first, filling each shard in waves of four workers."""
    tasks = []
    start = 0
    while start < len(items):
        end = min(start + 4, len(items))
        # Keep long runs to one wave and limit short shards to 16 experiments.
        while end < min(start + 16, len(items)):
            stop = min(end + 4, len(items))
            if sum(item["weight"] for item in items[start:stop]) > 80:
                break
            end = stop
        tasks.append(_task(items[start:end]))
        start = end
    return tasks


def _pack_source_bundle() -> Path:
    bundle = OUT_DIR / "source_bundle_fh_hetkg_dev.tar.gz"
    sources = [
        "s_hetmoo_v3", "s_hetmoo_v2", "s_hetmoo", "baselines", "benchmarks",
        "engineering_cases", "phase0_tan_errata", "data",
    ]
    files = [*OUT_DIR.glob("*.py"), MANIFEST]
    for source in sources:
        for path in (ROOT / source).rglob("*"):
            if any(p in ("__pycache__", "results") or p.startswith("results_")
                   for p in path.relative_to(ROOT).parts):
                continue
            if path.is_file() and not path.name.endswith((".pyc", ".tar.gz", ".jsonl")):
                files.append(path)

    hashes = {}
    with tarfile.open(bundle, "w:gz") as archive:
        for path in sorted(files):
            rel = path.relative_to(ROOT).as_posix()
            content = path.read_bytes()
            archive.addfile(archive.gettarinfo(str(path), arcname=rel), io.BytesIO(content))
            hashes[rel] = hashlib.sha256(content).hexdigest()
    lock = json.loads((ROOT / "s_hetmoo_v2/FROZEN_LOCK_SHA256.json").read_text(encoding="utf-8"))
    for name, expected in lock["files_sha256"].items():
        if hashes.get(name.replace("\\", "/")) != expected:
            raise ValueError(f"Frozen parent mismatch in the source bundle for {name}")
    (OUT_DIR / "SOURCE_MANIFEST_SHA256.json").write_text(
        json.dumps(hashes, indent=2) + "\n", encoding="utf-8"
    )
    return bundle


def main() -> None:
    items = build_items()
    if len(items) != 1130 or len({item["item_key"] for item in items}) != 1130:
        raise ValueError("Expected 1,130 distinct development runs")
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    panel = dict(name=PROJECT, dev_seeds=DEV_SEEDS, n_items=len(items), items=items)
    MANIFEST.write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
    tasks = _shard_lpt(items)
    canary = next(it for it in items if it["item_key"] == "Microgrid-BESS-24|B300|FH-HetKG|s100")
    bundle = _pack_source_bundle()
    full_path = OUT_DIR / f"dev_panel_{len(tasks)}_tasks.jsonl"
    full_path.write_text("".join(json.dumps(task) + "\n" for task in tasks), encoding="utf-8")
    canary_path = OUT_DIR / "dev_canary_1_task.jsonl"
    canary_path.write_text(json.dumps(_task([canary], canary=True)) + "\n", encoding="utf-8")
    print(f"{MANIFEST.name} contains {len(items)} runs in {len(tasks)} shards ({full_path.name})")
    print(f"{canary_path.name} contains one separate canary for {canary['item_key']}")
    print(f"{bundle.name} contains {bundle.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
