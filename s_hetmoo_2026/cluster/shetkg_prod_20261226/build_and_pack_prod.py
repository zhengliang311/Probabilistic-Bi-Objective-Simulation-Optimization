"""Build, Pack & Shard the Locked Stage-3 & Stage-4 Production Suite (`SHetKG` OR-v14, Seeds 200..219).

Strictly untouched test seeds `200..219` (20 paired macroreplications, ZERO overlap with dev seeds `100..104`).
Packs the frozen `s_hetmoo_v2/` package + untouched `baselines/`, `benchmarks/`, `engineering_cases/`,
`phase0_tan_errata/`, and real 2024 CAISO data into `source_bundle_shetkg_prod.tar.gz`, verifies
`s_hetmoo_v2/FROZEN_LOCK_SHA256.json`, and builds ultra-high-parallel LPT-ordered `scheduleurm` JSONLs:
  - `prod_main_4320.json`:      12 problems x 3 budgets x 6 methods x 20 seeds = 4,320 runs
  - `prod_ablations_2240.json`: 5 ablations (ops x3B + 7 synth x2B) + 3 beta-sens (4 probs x1B) x 20 seeds = 2,240 runs
"""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path
from typing import Any, Dict, List, Tuple


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
MANIFEST_DIR = OUT_DIR / "manifests"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/shetkg_prod_20261226/source"
REMOTE_RESULTS_MAIN = "/home/zhengliang01/shetkg_prod_20261226_results/main_4320"
REMOTE_RESULTS_ABL = "/home/zhengliang01/shetkg_prod_20261226_results/ablations_2240"
REMOTE_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
HPC_NODES = ["node001", "node002", "node003", "node004", "node005", "node007"]

TEST_SEEDS = list(range(200, 220))  # 20 strictly untouched test seeds!

OPS_PROBLEMS = ["ED-Staff-24", "Microgrid-BESS-24"]
SYNTH_PROBLEMS = [
    "Het-RZDT1",
    "Het-RZDT2",
    "Het-RZDT5-Smooth",
    "HD-Sparse-20",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "HD-Skewed-20",
    "Homo-Null-20",
]
ALL_PROBLEMS = OPS_PROBLEMS + SYNTH_PROBLEMS

MAIN_METHODS = [
    "SHetKG",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
]

ABLATION_METHODS = [
    "SHetKG-Hom",
    "SHetKG-Gauss",
    "SHetKG-Unrep",
    "SHetKG-NoBasis",
    "SHetKG-FixedStage",
]

ABL_SYNTH_PROBLEMS = [
    "Het-RZDT2",
    "HD-Sparse-50",
    "HD-Nonlin-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "HD-Skewed-20",
    "Homo-Null-20",
]

BETA_METHODS = ["SHetKG-Beta15", "SHetKG-Beta20", "SHetKG-Beta30"]
BETA_PROBLEMS = ["ED-Staff-24", "Microgrid-BESS-24", "HD-Skewed-20", "Het-RZDT2"]


def _verify_frozen_lock() -> None:
    lock_path = ROOT / "s_hetmoo_v2" / "FROZEN_LOCK_SHA256.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    for rel, expected_sha in lock["files_sha256"].items():
        actual_sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise RuntimeError(f"FROZEN LOCK MISMATCH for {rel}: {actual_sha} != {expected_sha}")
    print(f"[LOCK OK] Verified all {len(lock['files_sha256'])} frozen s_hetmoo_v2 files match SHA-256 lock.")


def _est_weight_minutes(prob: str, budget: int, method: str) -> float:
    """Estimated single-core runtime in minutes for exact LPT sharding."""
    is_ops = prob in OPS_PROBLEMS
    b_scale = {300: 1.0, 500: 2.3, 800: 6.2}[budget]
    if method == "SAASBO-cMOO":
        base = {300: 13.0, 500: 23.0, 800: 65.0}[budget]
        if prob in ("Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth"):
            base *= 0.65
        return round(base, 2)
    if method == "BoTorch-qLogNEHVI":
        base = {300: 2.0, 500: 4.5, 800: 15.0}[budget]
        return round(base, 2)
    if method == "hetGP-cParEGO":
        base = {300: 1.3, 500: 4.2, 800: 18.0}[budget]
        return round(base, 2)
    if method == "MORBO-c":
        return round(1.0 * b_scale * (1.2 if is_ops else 0.9), 2)
    if method == "SK-MOO-MOCBA":
        return round(0.4 * b_scale, 2)
    # SHetKG & ablations
    base = {300: 1.3, 500: 3.5, 800: 8.5}[budget]
    if prob in ("HD-Sparse-50", "HD-Spectral-30", "HD-Spectral-30-Permuted"):
        base *= 1.3
    return round(base, 2)


def _make_item(prob: str, budget: int, method: str, seed: int, record_trace: bool) -> Dict[str, Any]:
    return {
        "item_key": f"{prob}|B{budget}|{method}|s{seed}",
        "problem": prob,
        "budget": int(budget),
        "method": method,
        "seed": int(seed),
        "n_oos": 1000,
        "record_trace": bool(record_trace),
        "weight": _est_weight_minutes(prob, budget, method),
    }


def _pack_source_bundle() -> Path:
    bundle_path = OUT_DIR / "source_bundle_shetkg_prod.tar.gz"
    include_dirs = [
        "s_hetmoo_v2",
        "s_hetmoo",
        "baselines",
        "benchmarks",
        "engineering_cases",
        "phase0_tan_errata",
        "data",
        "cluster/shetkg_prod_20261226",
    ]
    manifest_hashes: Dict[str, str] = {}
    with tarfile.open(bundle_path, "w:gz") as tar:
        for rel_dir in include_dirs:
            dpath = ROOT / rel_dir
            if not dpath.exists():
                continue
            for p in sorted(dpath.rglob("*")):
                if not p.is_file():
                    continue
                if "__pycache__" in p.parts or p.suffix in (".pyc", ".tar", ".gz", ".jsonl"):
                    continue
                rel = p.relative_to(ROOT).as_posix()
                tar.add(p, arcname=rel)
                manifest_hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT_DIR / "SOURCE_MANIFEST_SHA256.json").write_text(
        json.dumps(manifest_hashes, indent=2), encoding="utf-8"
    )
    print(f"Packed {len(manifest_hashes)} files into {bundle_path} ({bundle_path.stat().st_size / 1e6:.2f} MB)")
    return bundle_path


def _shard_by_lpt_target(
    items: List[Dict[str, Any]],
    manifest_rel: str,
    remote_results_dir: str,
    project_tag: str,
    suite_tag: str,
    target_core_minutes_per_shard: float = 75.0,
    max_items_per_shard: int = 16,
    min_items_per_shard: int = 4,
    priority: str = "high",
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Sort items LPT (heaviest first) and slice into balanced 4-CPU shards so tail latency is minimal."""
    sorted_items = sorted(items, key=lambda x: (-float(x["weight"]), x["item_key"]))
    for i_ord, it_ord in enumerate(sorted_items):
        it_ord["idx"] = i_ord
    tasks: List[Dict[str, Any]] = []
    n = len(sorted_items)
    idx = 0
    while idx < n:
        w_sum = 0.0
        end = idx
        while end < n and (end - idx) < max_items_per_shard:
            w_next = float(sorted_items[end]["weight"])
            if end > idx and (end - idx) >= min_items_per_shard and (w_sum + w_next) > target_core_minutes_per_shard:
                break
            # For ultra-heavy SAASBO B800 items (>40 min each), cap shard at 4 runs (= 1 wave on 4 cores!)
            if w_next >= 40.0 and (end - idx) >= 4:
                break
            w_sum += w_next
            end += 1

        chunk = sorted_items[idx:end]
        k = len(chunk)
        n_cpu = min(4, k)
        has_torch = any(it["method"] in ("SAASBO-cMOO", "BoTorch-qLogNEHVI", "MORBO-c") for it in chunk)
        ram_mb = 8192 if has_torch else 4096
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            f"{REMOTE_PY} -u -m s_hetmoo_v2.runner_v2 "
            f"--manifest {manifest_rel} "
            f"--start {idx} --end {end} --workers {n_cpu} "
            f"--out-dir {remote_results_dir} --shard-tag {tag}"
        )
        max_w = max(float(it["weight"]) for it in chunk)
        tasks.append(
            {
                "description": f"SHetKG {suite_tag} {tag} ({k} runs, {n_cpu}w, ~{w_sum/n_cpu:.0f}m, maxW={max_w:.0f}m)",
                "cmd": cmd,
                "cwd": REMOTE_WORK,
                "signature": f"{project_tag}/{suite_tag}/{tag}/cpu{n_cpu}",
                "project": project_tag,
                "cpu": n_cpu,
                "ram_mb": ram_mb,
                "vram": 0,
                "priority": priority,
                "skip_launch_staging": True,
                "max_auto_retry": 2,
                "reroute_on_node_down": True,
                "env_spec": "none",
                "allow_no_ckpt": True,
                "allowed_nodes": HPC_NODES,
            }
        )
        idx = end
    return sorted_items, tasks


def main() -> None:
    _verify_frozen_lock()

    # 1. Main Comparison Suite (12 problems x 3 budgets x 6 methods x 20 seeds = 4,320 runs)
    #    Split cleanly into:
    #      Wave 1A: Fast & Medium Core (SHetKG + BoTorch + MORBO + hetGP + SK-MOO = 3,600 runs)
    #      Wave 1B: SAASBO-cMOO full suite (12 problems x 3 budgets x 20 seeds = 720 runs)
    #    Both stored in ONE unified manifest `prod_main_4320.json` for single-pass audit & merge!
    main_items: List[Dict[str, Any]] = []
    for prob in ALL_PROBLEMS:
        for budget in (300, 500, 800):
            for method in MAIN_METHODS:
                rec_trace = (method == "SHetKG" and budget == 800)
                for seed in TEST_SEEDS:
                    main_items.append(_make_item(prob, budget, method, seed, record_trace=rec_trace))

    # Order: put Operational + heavy SAASBO/BoTorch/hetGP B800 first via LPT inside shards!
    main_sorted, main_tasks = _shard_by_lpt_target(
        main_items,
        manifest_rel="cluster/shetkg_prod_20261226/manifests/prod_main_4320.json",
        remote_results_dir=REMOTE_RESULTS_MAIN,
        project_tag="SHetKG-ORv14-Prod",
        suite_tag="main4320",
        target_core_minutes_per_shard=80.0,
        max_items_per_shard=16,
        min_items_per_shard=4,
        priority="high",
    )
    main_manifest = MANIFEST_DIR / "prod_main_4320.json"
    main_manifest.write_text(
        json.dumps(
            {
                "name": "SHetKG-ORv14-Prod-Main4320",
                "test_seeds": TEST_SEEDS,
                "n_items": len(main_sorted),
                "items": main_sorted,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    main_jsonl = OUT_DIR / f"prod_main_{len(main_tasks)}_tasks.jsonl"
    with main_jsonl.open("w", encoding="utf-8") as f:
        for t in main_tasks:
            f.write(json.dumps(t) + "\n")

    # 2. Stage-4 Ablations & Beta Sensitivity Suite (2,240 runs, same seeds 200..219)
    abl_items: List[Dict[str, Any]] = []
    for prob in OPS_PROBLEMS:
        for budget in (300, 500, 800):
            for method in ABLATION_METHODS:
                for seed in TEST_SEEDS:
                    abl_items.append(_make_item(prob, budget, method, seed, record_trace=False))
    for prob in ABL_SYNTH_PROBLEMS:
        for budget in (300, 500):
            for method in ABLATION_METHODS:
                for seed in TEST_SEEDS:
                    abl_items.append(_make_item(prob, budget, method, seed, record_trace=False))
    for prob in BETA_PROBLEMS:
        for method in BETA_METHODS:
            for seed in TEST_SEEDS:
                abl_items.append(_make_item(prob, 500, method, seed, record_trace=False))

    abl_sorted, abl_tasks = _shard_by_lpt_target(
        abl_items,
        manifest_rel="cluster/shetkg_prod_20261226/manifests/prod_ablations_2240.json",
        remote_results_dir=REMOTE_RESULTS_ABL,
        project_tag="SHetKG-ORv14-Prod",
        suite_tag="abl2240",
        target_core_minutes_per_shard=60.0,
        max_items_per_shard=16,
        min_items_per_shard=4,
        priority="high",
    )
    abl_manifest = MANIFEST_DIR / "prod_ablations_2240.json"
    abl_manifest.write_text(
        json.dumps(
            {
                "name": "SHetKG-ORv14-Prod-Ablations2240",
                "test_seeds": TEST_SEEDS,
                "n_items": len(abl_sorted),
                "items": abl_sorted,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    abl_jsonl = OUT_DIR / f"prod_abl_{len(abl_tasks)}_tasks.jsonl"
    with abl_jsonl.open("w", encoding="utf-8") as f:
        for t in abl_tasks:
            f.write(json.dumps(t) + "\n")

    _pack_source_bundle()

    tot_main_h = sum(it["weight"] for it in main_sorted) / 60.0
    tot_abl_h = sum(it["weight"] for it in abl_sorted) / 60.0
    print(f"Main Suite:      {len(main_sorted)} runs -> {len(main_tasks)} shards (~{tot_main_h:.1f} CPU-hrs) -> {main_jsonl.name}")
    print(f"Ablation Suite:  {len(abl_sorted)} runs -> {len(abl_tasks)} shards (~{tot_abl_h:.1f} CPU-hrs) -> {abl_jsonl.name}")
    print(f"GRAND TOTAL:     {len(main_sorted) + len(abl_sorted)} runs -> {len(main_tasks) + len(abl_tasks)} shards (~{tot_main_h + tot_abl_h:.1f} CPU-hrs)")


if __name__ == "__main__":
    main()
