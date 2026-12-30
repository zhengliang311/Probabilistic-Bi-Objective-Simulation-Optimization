"""Build manifests, Slurm-lease task specs, canary, and source bundle for Option 1 N=1000 expansion.

Zero modifications to any protected/frozen source directory. Strictly targets Slurm-lease
CPU nodes (`slurm_node001..slurm_node006`) via `scheduleurm`.
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path
from typing import Any, Dict, List

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_dev_pilot as v72_dev
from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_mech_pilot as v72_mech
from s_hetmoo_v7_2.runner_v7_2 import V72_SOURCE_SHA256
from s_hetmoo_v8.runner_v8 import V8_SOURCE_SHA256

MANIFEST_DIR = OUT_DIR / "manifests"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

PROJECT = "Option1-B1000-20261230"
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/option1_b1000_20261230/source"
REMOTE_RESULTS_ROOT = "/home/zhengliang01/option1_b1000_20261230_results"
REMOTE_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
# Strictly Slurm-lease CPU nodes only, ordered with highest-RAM nodes first.
SLURM_NODES = [
    "slurm_node002",
    "slurm_node005",
    "slurm_node006",
    "slurm_node003",
    "slurm_node001",
    "slurm_node004",
]

BUDGET = 1000
PROD_SEEDS = list(range(200, 220))
DEV_SEEDS = list(range(100, 105))
OPS_PROBLEMS = ("ED-Staff-24", "Microgrid-BESS-24")
TRIO_PROBLEMS = ("ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2")

MAIN_METHODS = (
    "SHetKG",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
)
PROD_ABL_METHODS = (
    "SHetKG-Hom",
    "SHetKG-Gauss",
    "SHetKG-Unrep",
    "SHetKG-NoBasis",
    "SHetKG-FixedStage",
)
FH_DEV_CORE_METHODS = (
    "FH-HetKG",
    "FH-HetKG-ScoreTail",
    "FH-HetKG-Hom",
    "FH-HetKG-Gauss",
    "FH-HetKG-Unrep",
    "FH-HetKG-Myopic",
    "FH-HetKG-FixedStage",
    "SHetKG",
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
)
V72_MECH_METHODS = v72_mech.METHODS


def _verify_frozen_locks() -> None:
    lock_v2 = json.loads((ROOT / "s_hetmoo_v2" / "FROZEN_LOCK_SHA256.json").read_text(encoding="utf-8"))
    for rel, expected_sha in lock_v2["files_sha256"].items():
        actual_sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise RuntimeError(f"FROZEN LOCK MISMATCH (s_hetmoo_v2): {rel}")
    v72_dev.verify_dependencies()
    print(f"[LOCK OK] Verified s_hetmoo_v2 ({len(lock_v2['files_sha256'])} files), 55 v7.2 frozen deps, V72={V72_SOURCE_SHA256[:12]}, V8={V8_SOURCE_SHA256[:12]}.")


def _weight_b1000(prob: str, method: str) -> float:
    """Empirical B=1000 core-minute estimate scaled from HPC B=800 actuals."""
    if method == "SAASBO-cMOO":
        return 105.0 if prob in OPS_PROBLEMS else 85.0
    if method == "hetGP-cParEGO":
        return 48.0 if prob in OPS_PROBLEMS else 18.0
    if method == "BoTorch-qLogNEHVI":
        return 36.0
    if method.startswith("SHetKG"):
        return 26.0
    if method == "FH-HetKG-Unrep" and prob == "ED-Staff-24":
        return 35.0
    if method.startswith("FH-HetKG-R") or method in V72_MECH_METHODS:
        return 5.5 if prob == "ED-Staff-24" else 3.5
    if method.startswith("FH-HetKG"):
        return 14.0
    if method == "MORBO-c":
        return 9.5
    if method == "SK-MOO-MOCBA":
        return 5.0
    return 10.0


def _make_task(
    *,
    description: str,
    cmd: str,
    signature: str,
    cpu: int,
    ram_mb: int,
    allowed_nodes: List[str] | None = None,
    max_auto_retry: int = 1,
    reroute_on_node_down: bool = True,
) -> Dict[str, Any]:
    return {
        "description": description,
        "cmd": cmd,
        "cwd": REMOTE_WORK,
        "signature": signature,
        "project": PROJECT,
        "cpu": int(cpu),
        "ram_mb": int(ram_mb),
        "vram": 0,
        "priority": "high",
        "skip_launch_staging": True,
        "max_auto_retry": int(max_auto_retry),
        "reroute_on_node_down": bool(reroute_on_node_down),
        "env_spec": "none",
        "allow_no_ckpt": True,
        "allowed_nodes": list(allowed_nodes or SLURM_NODES),
    }


def _env_prefix() -> str:
    return (
        "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 "
        "NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1"
    )


def _build_prod_main() -> tuple[dict, list[dict], dict]:
    items: List[Dict[str, Any]] = []
    for prob in OPS_PROBLEMS:
        for method in MAIN_METHODS:
            rec_trace = method == "SHetKG"
            for seed in PROD_SEEDS:
                items.append(
                    dict(
                        item_key=f"{prob}|B{BUDGET}|{method}|s{seed}",
                        problem=prob,
                        budget=BUDGET,
                        method=method,
                        seed=seed,
                        n_oos=1000,
                        record_trace=rec_trace,
                        weight=_weight_b1000(prob, method),
                    )
                )
    # Group cleanly by method in decreasing runtime so every shard has uniform RAM & 1-wave latency.
    method_order = {m: i for i, m in enumerate(("SAASBO-cMOO", "hetGP-cParEGO", "BoTorch-qLogNEHVI", "SHetKG", "MORBO-c", "SK-MOO-MOCBA"))}
    items.sort(key=lambda r: (method_order[r["method"]], r["problem"], r["seed"]))
    for i, it in enumerate(items):
        it["idx"] = i
    manifest_rel = "cluster/option1_b1000_20261230/manifests/prod_main_b1000_240.json"
    manifest = dict(name=f"{PROJECT}-ProdMain240", test_seeds=PROD_SEEDS, budget=BUDGET, n_items=len(items), items=items)

    # Exact per-method shard width, worker count, and OOM-safe RAM:
    spec = {
        "SAASBO-cMOO": (1, 1, 6144),
        "hetGP-cParEGO": (2, 2, 6144),
        "BoTorch-qLogNEHVI": (2, 2, 8192),
        "SHetKG": (4, 4, 6144),
        "MORBO-c": (4, 4, 8192),
        "SK-MOO-MOCBA": (8, 4, 4096),
    }
    tasks: List[Dict[str, Any]] = []
    idx = 0
    while idx < len(items):
        m = items[idx]["method"]
        width, cpu, ram_mb = spec[m]
        end = idx
        while end < len(items) and items[end]["method"] == m and (end - idx) < width:
            end += 1
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v2.runner_v2 "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers {cpu} "
            f"--out-dir {REMOTE_RESULTS_ROOT}/prod_main --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 prod_main {m} {tag} ({end-idx} runs, {cpu}w)",
                cmd=cmd,
                signature=f"{PROJECT}/prod_main/{tag}/cpu{cpu}",
                cpu=cpu,
                ram_mb=ram_mb,
            )
        )
        idx = end

    canary_item = next(it for it in items if it["item_key"] == "ED-Staff-24|B1000|SK-MOO-MOCBA|s200")
    ci = canary_item["idx"]
    canary_task = _make_task(
        description=f"Opt1 B1000 CANARY prod_main {canary_item['item_key']}",
        cmd=(
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v2.runner_v2 "
            f"--manifest {manifest_rel} --start {ci} --end {ci+1} --workers 1 "
            f"--out-dir {REMOTE_RESULTS_ROOT}/canary/prod_main --shard-tag canary_prod"
        ),
        signature=f"{PROJECT}/canary/prod_main/cpu1",
        cpu=1,
        ram_mb=4096,
        max_auto_retry=0,
        reroute_on_node_down=False,
    )
    return manifest, tasks, canary_task


def _build_prod_abl() -> tuple[dict, list[dict]]:
    items: List[Dict[str, Any]] = []
    for prob in OPS_PROBLEMS:
        for method in PROD_ABL_METHODS:
            for seed in PROD_SEEDS:
                items.append(
                    dict(
                        item_key=f"{prob}|B{BUDGET}|{method}|s{seed}",
                        problem=prob,
                        budget=BUDGET,
                        method=method,
                        seed=seed,
                        n_oos=1000,
                        record_trace=False,
                        weight=_weight_b1000(prob, method),
                    )
                )
    items.sort(key=lambda r: (r["method"], r["problem"], r["seed"]))
    for i, it in enumerate(items):
        it["idx"] = i
    manifest_rel = "cluster/option1_b1000_20261230/manifests/prod_abl_b1000_200.json"
    manifest = dict(name=f"{PROJECT}-ProdAbl200", test_seeds=PROD_SEEDS, budget=BUDGET, n_items=len(items), items=items)

    tasks: List[Dict[str, Any]] = []
    for idx in range(0, len(items), 4):
        end = min(idx + 4, len(items))
        cpu = min(4, end - idx)
        tag = f"shard_{idx:05d}_{end:05d}"
        m = items[idx]["method"]
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v2.runner_v2 "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers {cpu} "
            f"--out-dir {REMOTE_RESULTS_ROOT}/prod_abl --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 prod_abl {m} {tag} ({end-idx} runs, {cpu}w)",
                cmd=cmd,
                signature=f"{PROJECT}/prod_abl/{tag}/cpu{cpu}",
                cpu=cpu,
                ram_mb=6144,
            )
        )
    return manifest, tasks


def _build_fh_dev() -> tuple[dict, list[dict], dict]:
    items: List[Dict[str, Any]] = []
    for prob in TRIO_PROBLEMS:
        methods = list(FH_DEV_CORE_METHODS)
        if prob == "ED-Staff-24":
            methods.append("FH-HetKG-NoBasis")
        for method in methods:
            for seed in DEV_SEEDS:
                items.append(
                    dict(
                        item_key=f"{prob}|B{BUDGET}|{method}|s{seed}",
                        problem=prob,
                        budget=BUDGET,
                        method=method,
                        seed=seed,
                        n_oos=1000,
                        record_trace=False,
                        weight=_weight_b1000(prob, method),
                    )
                )
    # Partition cleanly into heavy SAASBO (1-per-shard), medium BoTorch/hetGP (2-per-shard), rest (LPT 4-CPU).
    heavy = [it for it in items if it["method"] == "SAASBO-cMOO"]
    medium = [it for it in items if it["method"] in ("BoTorch-qLogNEHVI", "hetGP-cParEGO")]
    rest = [it for it in items if it["method"] not in ("SAASBO-cMOO", "BoTorch-qLogNEHVI", "hetGP-cParEGO")]
    heavy.sort(key=lambda r: (-r["weight"], r["item_key"]))
    medium.sort(key=lambda r: (r["method"], r["problem"], r["seed"]))
    rest.sort(key=lambda r: (-r["weight"], r["item_key"]))

    # Balance `rest` across 20 shards via LPT bin packing so contiguous slices are balanced.
    n_rest_shards = 20
    bins: List[List[Dict[str, Any]]] = [[] for _ in range(n_rest_shards)]
    loads = [0.0] * n_rest_shards
    for it in rest:
        j = min(range(n_rest_shards), key=loads.__getitem__)
        bins[j].append(it)
        loads[j] += float(it["weight"])
    ordered = [*heavy, *medium, *(it for b in bins for it in b)]
    for i, it in enumerate(ordered):
        it["idx"] = i

    manifest_rel = "cluster/option1_b1000_20261230/manifests/fh_dev_b1000_200.json"
    manifest = dict(name=f"{PROJECT}-FHDev200", dev_seeds=DEV_SEEDS, budget=BUDGET, n_items=len(ordered), items=ordered)

    tasks: List[Dict[str, Any]] = []
    # Heavy SAASBO: 15 shards x 1 run (cpu=1, 6144 MB)
    cursor = 0
    for _ in range(len(heavy)):
        idx, end = cursor, cursor + 1
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v3.runner_v3 "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers 1 "
            f"--out-dir {REMOTE_RESULTS_ROOT}/fh_dev --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 fh_dev SAASBO {tag} (1 run, 1w)",
                cmd=cmd,
                signature=f"{PROJECT}/fh_dev/{tag}/cpu1",
                cpu=1,
                ram_mb=6144,
            )
        )
        cursor = end

    # Medium BoTorch + hetGP: 15 shards x 2 runs (cpu=2, 8192 MB)
    med_end = cursor + len(medium)
    while cursor < med_end:
        idx, end = cursor, min(cursor + 2, med_end)
        cpu = min(2, end - idx)
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v3.runner_v3 "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers {cpu} "
            f"--out-dir {REMOTE_RESULTS_ROOT}/fh_dev --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 fh_dev medium {tag} ({end-idx} runs, {cpu}w)",
                cmd=cmd,
                signature=f"{PROJECT}/fh_dev/{tag}/cpu{cpu}",
                cpu=cpu,
                ram_mb=8192,
            )
        )
        cursor = end

    # Rest: 20 LPT shards (cpu=4, 6144 MB or 8192 MB if MORBO-c present)
    for b in bins:
        idx, end = cursor, cursor + len(b)
        cpu = min(4, len(b))
        ram_mb = 8192 if any(it["method"] == "MORBO-c" for it in b) else 6144
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v3.runner_v3 "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers {cpu} "
            f"--out-dir {REMOTE_RESULTS_ROOT}/fh_dev --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 fh_dev fast {tag} ({len(b)} runs, {cpu}w)",
                cmd=cmd,
                signature=f"{PROJECT}/fh_dev/{tag}/cpu{cpu}",
                cpu=cpu,
                ram_mb=ram_mb,
            )
        )
        cursor = end

    canary_item = next(it for it in ordered if it["item_key"] == "Microgrid-BESS-24|B1000|FH-HetKG|s100")
    ci = canary_item["idx"]
    canary_task = _make_task(
        description=f"Opt1 B1000 CANARY fh_dev {canary_item['item_key']}",
        cmd=(
            f"{_env_prefix()} {REMOTE_PY} -B -u -m s_hetmoo_v3.runner_v3 "
            f"--manifest {manifest_rel} --start {ci} --end {ci+1} --workers 1 "
            f"--out-dir {REMOTE_RESULTS_ROOT}/canary/fh_dev --shard-tag canary_fh_dev"
        ),
        signature=f"{PROJECT}/canary/fh_dev/cpu1",
        cpu=1,
        ram_mb=4096,
        max_auto_retry=0,
        reroute_on_node_down=False,
    )
    return manifest, tasks, canary_task


def _build_v72_mech() -> tuple[dict, list[dict], dict]:
    rows: List[Dict[str, Any]] = []
    for prob in TRIO_PROBLEMS:
        for method in V72_MECH_METHODS:
            for seed in DEV_SEEDS:
                rows.append(
                    dict(
                        item_key=f"{prob}|B{BUDGET}|{method}|s{seed}",
                        problem=prob,
                        budget=BUDGET,
                        method=method,
                        seed=seed,
                        n_oos=1000,
                        record_trace=False,
                        weight=_weight_b1000(prob, method),
                    )
                )
    n_shards = 15
    bins: List[List[Dict[str, Any]]] = [[] for _ in range(n_shards)]
    loads = [0.0] * n_shards
    for it in sorted(rows, key=lambda r: (-r["weight"], r["item_key"])):
        j = min(range(n_shards), key=loads.__getitem__)
        bins[j].append(it)
        loads[j] += float(it["weight"])
    items = [it for b in bins for it in b]
    for i, it in enumerate(items):
        it["idx"] = i

    manifest_rel = "cluster/option1_b1000_20261230/manifests/v72_mech_b1000_165.json"
    manifest = dict(
        name=f"{PROJECT}-V72Mech165",
        phase="mech_b1000",
        methods=list(V72_MECH_METHODS),
        dev_seeds=DEV_SEEDS,
        budget=BUDGET,
        n_items=len(items),
        items=items,
        v72_source_sha256=V72_SOURCE_SHA256,
    )

    tasks: List[Dict[str, Any]] = []
    cursor = 0
    for b in bins:
        idx, end = cursor, cursor + len(b)
        cpu = min(4, len(b))
        tag = f"shard_{idx:05d}_{end:05d}"
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u cluster/option1_b1000_20261230/run_v72_mech_b1000.py "
            f"--manifest {manifest_rel} --start {idx} --end {end} --workers {cpu} "
            f"--out-dir {REMOTE_RESULTS_ROOT}/v72_mech --shard-tag {tag}"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 v72_mech {tag} ({len(b)} runs, {cpu}w)",
                cmd=cmd,
                signature=f"{PROJECT}/v72_mech/{tag}/cpu{cpu}",
                cpu=cpu,
                ram_mb=4096,
            )
        )
        cursor = end

    canary_item = next(it for it in items if it["item_key"] == "Microgrid-BESS-24|B1000|FH-HetKG-R|s100")
    ci = canary_item["idx"]
    canary_task = _make_task(
        description=f"Opt1 B1000 CANARY v72_mech {canary_item['item_key']}",
        cmd=(
            f"{_env_prefix()} {REMOTE_PY} -B -u cluster/option1_b1000_20261230/run_v72_mech_b1000.py "
            f"--manifest {manifest_rel} --start {ci} --end {ci+1} --workers 1 "
            f"--out-dir {REMOTE_RESULTS_ROOT}/canary/v72_mech --shard-tag canary_v72_mech"
        ),
        signature=f"{PROJECT}/canary/v72_mech/cpu1",
        cpu=1,
        ram_mb=4096,
        max_auto_retry=0,
        reroute_on_node_down=False,
    )
    return manifest, tasks, canary_task


def _build_v8_b1000_tasks() -> list[dict]:
    tasks: List[Dict[str, Any]] = []
    for prob, short in (("ED-Staff-24", "ED"), ("Microgrid-BESS-24", "MG"), ("Het-RZDT2", "RZ")):
        cmd = (
            f"{_env_prefix()} {REMOTE_PY} -B -u cluster/option1_b1000_20261230/run_v8_b1000.py "
            f"--problem {prob} --seed 100 --budget {BUDGET} "
            f"--snapshot-dir {REMOTE_RESULTS_ROOT}/v8_b1000/snapshots "
            f"--profile-out {REMOTE_RESULTS_ROOT}/v8_b1000/outputs/A0_4_p0zero_profile_{short}_B{BUDGET}.jsonl"
        )
        tasks.append(
            _make_task(
                description=f"Opt1 B1000 v8 profile+snapshots ({prob} s100)",
                cmd=cmd,
                signature=f"{PROJECT}/v8_b1000/{short}_B{BUDGET}_s100/cpu1",
                cpu=1,
                ram_mb=4096,
                max_auto_retry=0,
                reroute_on_node_down=False,
            )
        )
    return tasks


def _pack_source_bundle() -> Path:
    bundle = OUT_DIR / "source_bundle_option1_b1000.tar.gz"
    include_dirs = [
        "s_hetmoo_v2",
        "s_hetmoo_v3",
        "s_hetmoo_v7_2",
        "s_hetmoo_v8",
        "s_hetmoo_cov",
        "s_hetmoo",
        "baselines",
        "benchmarks",
        "engineering_cases",
        "phase0_tan_errata",
        "data",
        "cluster/fh_hetkg_dev_20261227",
        "cluster/fh_hetkg_v7_2_dev_20261227",
        "cluster/option1_b1000_20261230",
    ]
    hashes: Dict[str, str] = {}
    with tarfile.open(bundle, "w:gz") as tar:
        for rel_dir in include_dirs:
            dpath = ROOT / rel_dir
            if not dpath.exists():
                continue
            for p in sorted(dpath.rglob("*")):
                if not p.is_file():
                    continue
                if any(part in ("__pycache__", "results") or part.startswith("results_") for part in p.relative_to(ROOT).parts):
                    continue
                if p.suffix in (".pyc", ".tar", ".gz", ".jsonl", ".so", ".dll", ".pyd"):
                    continue
                rel = p.relative_to(ROOT).as_posix()
                content = p.read_bytes()
                tar.addfile(tar.gettarinfo(str(p), arcname=rel), io.BytesIO(content))
                hashes[rel] = hashlib.sha256(content).hexdigest()
    (OUT_DIR / "SOURCE_MANIFEST_SHA256.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    print(f"Packed {len(hashes)} files into {bundle.name} ({bundle.stat().st_size / 1e6:.2f} MB)")
    return bundle


def main() -> None:
    _verify_frozen_locks()

    prod_main_m, prod_main_tasks, canary_prod = _build_prod_main()
    prod_abl_m, prod_abl_tasks = _build_prod_abl()
    fh_dev_m, fh_dev_tasks, canary_fh = _build_fh_dev()
    v72_mech_m, v72_mech_tasks, canary_v72 = _build_v72_mech()
    v8_tasks = _build_v8_b1000_tasks()

    for fname, obj in (
        ("prod_main_b1000_240.json", prod_main_m),
        ("prod_abl_b1000_200.json", prod_abl_m),
        ("fh_dev_b1000_200.json", fh_dev_m),
        ("v72_mech_b1000_165.json", v72_mech_m),
    ):
        (MANIFEST_DIR / fname).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

    canary_tasks = [canary_prod, canary_fh, canary_v72, *v8_tasks]
    # Submit heavy SAASBO shards first across prod_main and fh_dev so single-wave tail finishes earliest!
    all_main_tasks = [
        *[t for t in prod_main_tasks if "SAASBO" in t["description"]],
        *[t for t in fh_dev_tasks if "SAASBO" in t["description"]],
        *[t for t in prod_main_tasks if "SAASBO" not in t["description"]],
        *[t for t in fh_dev_tasks if "SAASBO" not in t["description"]],
        *prod_abl_tasks,
        *v72_mech_tasks,
    ]
    assert len(all_main_tasks) == len(prod_main_tasks) + len(prod_abl_tasks) + len(fh_dev_tasks) + len(v72_mech_tasks)
    assert all(set(t["allowed_nodes"]) == set(SLURM_NODES) for t in (*canary_tasks, *all_main_tasks))

    canary_path = OUT_DIR / f"canary_{len(canary_tasks)}_tasks.jsonl"
    canary_path.write_text("".join(json.dumps(t) + "\n" for t in canary_tasks), encoding="utf-8")
    main_path = OUT_DIR / f"option1_b1000_{len(all_main_tasks)}_tasks.jsonl"
    main_path.write_text("".join(json.dumps(t) + "\n" for t in all_main_tasks), encoding="utf-8")

    _pack_source_bundle()

    print(
        f"Summary: prod_main={prod_main_m['n_items']} ({len(prod_main_tasks)} shards), "
        f"prod_abl={prod_abl_m['n_items']} ({len(prod_abl_tasks)} shards), "
        f"fh_dev={fh_dev_m['n_items']} ({len(fh_dev_tasks)} shards), "
        f"v72_mech={v72_mech_m['n_items']} ({len(v72_mech_tasks)} shards), "
        f"v8_b1000=3 trajectories (in canary wave)."
    )
    print(f"Canary JSONL: {canary_path.name} ({len(canary_tasks)} tasks)")
    print(f"Main JSONL:   {main_path.name} ({len(all_main_tasks)} tasks, 805 Study-2 runs)")
    print(f"Nodes:        {SLURM_NODES} (STRICTLY Slurm-lease ONLY)")


if __name__ == "__main__":
    main()
