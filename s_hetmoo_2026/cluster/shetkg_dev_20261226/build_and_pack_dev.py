"""Build, pack (SHA-256 verified), and generate Scheduleurm LPT-balanced JSONL tasks
for Stage-2 5-Dev-Seed (`100..104`) SHetKG Multi-Regime Validation Gate on HPC!

Strict Zero-Leakage Seed Separation:
  - Stage-2 Dev Gate uses ONLY seeds {100, 101, 102, 103, 104}.
  - Stage-3 Locked Production Paper Suite will use ONLY untouched seeds {200..219}.
"""

from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MANIFEST_DIR = HERE / "manifests"
MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

REMOTE_SRC = "/home/zhengliang01/scheduleurm_work/shetkg_dev_20261226/source"
REMOTE_RESULTS = "/home/zhengliang01/shetkg_dev_20261226_results"
REMOTE_PYTHON = "/home/zhengliang01/shetmoo_venv/bin/python"
ENV_PREFIX = (
    "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 "
    "OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
)
HPC_NODES = ["node002", "node003", "node004", "node005", "node007"]
PROJECT = "SHetKG-ORv14-DevGate"

DEV_SEEDS = [100, 101, 102, 103, 104]
DIAG_PROBLEMS = [
    "Microgrid-BESS-24",
    "ED-Staff-24",
    "Het-RZDT2",
    "HD-Sparse-50",
    "HD-Skewed-20",
    "HD-Spectral-30",
    "HD-Spectral-30-Permuted",
    "Homo-Null-20",
]
ABLATIONS = [
    "SHetKG-Unrep",
    "SHetKG-Gauss",
    "SHetKG-Hom",
    "SHetKG-NoBasis",
    "SHetKG-FixedStage",
]
EXT_OPS = ["BoTorch-qLogNEHVI", "hetGP-cParEGO", "SK-MOO-MOCBA"]


def _weight(prob: str, budget: int, method: str) -> float:
    b_w = {300: 1.0, 500: 2.8, 800: 7.0}[budget]
    m_w = 2.5 if method in ("BoTorch-qLogNEHVI", "hetGP-cParEGO") else 1.0
    p_w = 1.4 if prob in ("ED-Staff-24", "Microgrid-BESS-24", "HD-Sparse-50") else 1.0
    return round(b_w * m_w * p_w, 2)


def main() -> None:
    items = []
    # 1. Full SHetKG across all 8 diagnostic problems at N in {300, 500} (80 runs)
    for prob in DIAG_PROBLEMS:
        for budget in (300, 500):
            for seed in DEV_SEEDS:
                items.append(
                    {
                        "problem": prob,
                        "budget": budget,
                        "method": "SHetKG",
                        "seed": seed,
                        "n_oos": 500,
                        "record_trace": False,
                        "weight": _weight(prob, budget, "SHetKG"),
                    }
                )

    # 2. All 5 clean internal ablations across all 8 problems at N=300 (200 runs)
    #    plus on 4 hardest problems at N=500 (100 runs)
    for prob in DIAG_PROBLEMS:
        for abl in ABLATIONS:
            for seed in DEV_SEEDS:
                items.append(
                    {
                        "problem": prob,
                        "budget": 300,
                        "method": abl,
                        "seed": seed,
                        "n_oos": 500,
                        "record_trace": False,
                        "weight": _weight(prob, 300, abl),
                    }
                )
    for prob in ("Microgrid-BESS-24", "ED-Staff-24", "Het-RZDT2", "HD-Skewed-20"):
        for abl in ABLATIONS:
            for seed in DEV_SEEDS:
                items.append(
                    {
                        "problem": prob,
                        "budget": 500,
                        "method": abl,
                        "seed": seed,
                        "n_oos": 500,
                        "record_trace": False,
                        "weight": _weight(prob, 500, abl),
                    }
                )

    # 3. Direct paired-dev-seed check against top external published baselines on both operational cases at N=300 (30 runs)
    for prob in ("Microgrid-BESS-24", "ED-Staff-24"):
        for ext in EXT_OPS:
            for seed in DEV_SEEDS:
                items.append(
                    {
                        "problem": prob,
                        "budget": 300,
                        "method": ext,
                        "seed": seed,
                        "n_oos": 500,
                        "record_trace": False,
                        "weight": _weight(prob, 300, ext),
                    }
                )

    # Global LPT sort so heaviest N=500 shards launch first across HPC nodes!
    items.sort(key=lambda it: (-it["weight"], it["problem"], it["method"], it["budget"], it["seed"]))
    for idx, it in enumerate(items):
        it["idx"] = idx
        it["item_key"] = f"{it['problem']}|B{it['budget']}|{it['method']}|s{it['seed']}"

    manifest_path = MANIFEST_DIR / "dev_gate_410.json"
    manifest_path.write_text(
        json.dumps({"wave": "dev_gate_410", "seeds": DEV_SEEDS, "items": items}, indent=2),
        encoding="utf-8",
    )

    # Shard into 6-item shards (4 workers per shard, 4096 MB RAM, CPU=4) -> 69 shards!
    shard_size = 6
    workers = 4
    tasks = []
    for start in range(0, len(items), shard_size):
        end = min(start + shard_size, len(items))
        tag = f"shard_{start:05d}_{end:05d}"
        max_w = max(float(it["weight"]) for it in items[start:end])
        tasks.append(
            {
                "description": f"SHetKG DevGate {tag} ({end - start} runs, {workers}w, maxW={max_w:.1f})",
                "cmd": (
                    f"{ENV_PREFIX}{REMOTE_PYTHON} -u -m s_hetmoo_v2.runner_v2 "
                    f"--manifest cluster/shetkg_dev_20261226/manifests/dev_gate_410.json "
                    f"--start {start} --end {end} --workers {workers} "
                    f"--out-dir {REMOTE_RESULTS}/dev_gate_410 --shard-tag {tag}"
                ),
                "cwd": REMOTE_SRC,
                "signature": f"{PROJECT}/dev_gate/{tag}/cpu{workers}",
                "project": PROJECT,
                "cpu": workers,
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

    tasks_jsonl = HERE / f"dev_gate_{len(tasks)}_tasks.jsonl"
    tasks_jsonl.write_text("".join(json.dumps(t) + "\n" for t in tasks), encoding="utf-8")

    # Pack clean source bundle including s_hetmoo_v2 + untouched baselines/benchmarks/engineering_cases/data
    files = set()
    for dirname in ["s_hetmoo_v2", "s_hetmoo", "baselines", "benchmarks", "engineering_cases", "phase0_tan_errata"]:
        files.update(
            p
            for p in (ROOT / dirname).rglob("*.py")
            if "__pycache__" not in p.parts
        )
    files.update(HERE.rglob("*.py"))
    files.update(HERE.rglob("*.json"))
    files.update((ROOT / "data/caiso_2024").glob("*"))
    files = sorted(p for p in files if p.is_file() and p.name != "SOURCE_MANIFEST_SHA256.json")

    bundle_path = HERE / "source_bundle_shetkg_dev.tar.gz"
    sha_map = {}
    with tarfile.open(bundle_path, "w:gz") as tar:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            tar.add(p, arcname=rel)
            sha_map[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    (HERE / "SOURCE_MANIFEST_SHA256.json").write_text(json.dumps(sha_map, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "n_items": len(items),
                "n_shards": len(tasks),
                "bundle_bytes": bundle_path.stat().st_size,
                "tasks_jsonl": str(tasks_jsonl),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
