"""Build Slurm-lease manifests for Stage-2A (A/B/C), Stage-2A R2 (A/C) and Stage-2B."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import tarfile
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]

PROJECT = "SCAP-HetKG-Dev-20261229"
REMOTE_PY = "/home/zhengliang01/shetmoo_venv/bin/python"
REMOTE_BASE = "/home/zhengliang01/scheduleurm_work/scap_hetkg_dev_20261229"
REMOTE_WORK = f"{REMOTE_BASE}/source"
REMOTE_RESULTS_ROOT = "/home/zhengliang01/scap_hetkg_dev_20261229_results"
# Target high-RAM, high-idle Slurm-lease nodes (avoiding low-RAM node003)
SLURM_NODES = ["slurm_node001", "slurm_node002", "slurm_node004", "slurm_node005", "slurm_node006"]
DEV_SEEDS = [100, 101, 102, 103, 104]

OPS_PROBLEMS = ("ED-Staff-24", "Microgrid-BESS-24")
STAGE2A_CELLS = [
    (p, b) for p in (*OPS_PROBLEMS, "Het-RZDT2", "HD-Nonlin-20", "HD-Skewed-20", "Homo-Null-20")
    for b in (300, 500, 800)
] + [
    ("HD-Spectral-30", 300),
    ("HD-Spectral-30", 500),
]
STAGE2A_ROUTES = ("SCAP-A", "SCAP-B", "SCAP-C")
STAGE2A_R2_ROUTES = ("SCAP-A", "SCAP-C")
SCAP_CORE_FILES = [
    "s_hetmoo_scap/__init__.py",
    "s_hetmoo_scap/mean_proposals.py",
    "s_hetmoo_scap/variance_event.py",
    "s_hetmoo_scap/acquisition_report.py",
    "s_hetmoo_scap/runner.py",
]


def scap_source_sha256() -> tuple[str, dict[str, str]]:
    file_hashes = {}
    h = hashlib.sha256()
    for rel in sorted(SCAP_CORE_FILES):
        data = (ROOT / rel).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        file_hashes[rel] = digest
        h.update(f"{rel}:{digest}\n".encode("utf-8"))
    return h.hexdigest(), file_hashes


def _weight(problem: str, budget: int, method: str) -> float:
    base = {300: 1.0, 500: 2.5, 800: 6.5}[budget]
    if problem in OPS_PROBLEMS:
        base *= 1.4
    elif "Nonlin" in problem or "Spectral" in problem:
        base *= 1.2
    if method.startswith("SCAP-B") or method.startswith("SCAP-C"):
        base *= 1.25
    return round(base, 2)


def _lpt_pack(rows: list[dict], num_shards: int) -> list[dict]:
    """Pack runs into contiguous shard bins using LPT so each shard finishes fast."""
    n = len(rows)
    widths = [(n // num_shards) + (1 if j < (n % num_shards) else 0) for j in range(num_shards)]
    bins: list[list[dict]] = [[] for _ in range(num_shards)]
    loads = [0.0] * num_shards
    for item in sorted(rows, key=lambda r: (-r["weight"], r["item_key"])):
        j = min((k for k in range(num_shards) if len(bins[k]) < widths[k]), key=loads.__getitem__)
        bins[j].append(item)
        loads[j] += item["weight"]
    ordered = []
    idx = 0
    for j, chunk in enumerate(bins):
        for item in chunk:
            ordered.append(dict(item, idx=idx, shard_id=j))
            idx += 1
    return ordered


def _stage2a_items(routes: tuple[str, ...], num_shards: int) -> list[dict]:
    rows = []
    for problem, budget in STAGE2A_CELLS:
        for method in routes:
            for seed in DEV_SEEDS:
                rows.append(dict(
                    item_key=f"{problem}|B{budget}|{method}|s{seed}",
                    problem=problem,
                    budget=budget,
                    method=method,
                    seed=seed,
                    n_oos=1000,
                    weight=_weight(problem, budget, method),
                ))
    assert len(rows) == len({r["item_key"] for r in rows}) == 100 * len(routes)
    return _lpt_pack(rows, num_shards)


def build_stage2a_items(num_shards: int = 60) -> list[dict]:
    return _stage2a_items(STAGE2A_ROUTES, num_shards)


def build_stage2a_r2_items(num_shards: int = 40) -> list[dict]:
    return _stage2a_items(STAGE2A_R2_ROUTES, num_shards)


def build_stage2b_items(winner: str, num_shards: int = 90) -> list[dict]:
    ablations = [f"{winner}-{tag}" for tag in ("Hom", "Raw", "ZeroRep", "FixedStage", "ObjOnlyKG", "NoCrossSiteVar")]
    extra_diag_cells = [
        ("HD-Sparse-20", 300), ("HD-Sparse-20", 500),
        ("HD-Sparse-50", 300), ("HD-Sparse-50", 500),
        ("HD-Nonlin-20-Permuted", 300), ("HD-Nonlin-20-Permuted", 500),
    ]
    rows = []
    for problem, budget in STAGE2A_CELLS:
        for method in ablations:
            for seed in DEV_SEEDS:
                rows.append(dict(
                    item_key=f"{problem}|B{budget}|{method}|s{seed}",
                    problem=problem,
                    budget=budget,
                    method=method,
                    seed=seed,
                    n_oos=1000,
                    weight=_weight(problem, budget, method),
                ))
    for problem, budget in extra_diag_cells:
        for method in (winner, f"{winner}-NoCrossSiteVar", f"{winner}-Hom", f"{winner}-Raw"):
            for seed in DEV_SEEDS:
                rows.append(dict(
                    item_key=f"{problem}|B{budget}|{method}|s{seed}",
                    problem=problem,
                    budget=budget,
                    method=method,
                    seed=seed,
                    n_oos=1000,
                    weight=_weight(problem, budget, method),
                ))
    assert len(rows) == len({r["item_key"] for r in rows})
    return _lpt_pack(rows, num_shards)


def _tasks_for_panel(panel: dict, manifest_rel: str, phase: str, num_shards: int, canary: bool = False) -> list[dict]:
    items = panel["items"]
    out_dir = f"{REMOTE_RESULTS_ROOT}/{phase}"
    tasks = []
    for j in range(num_shards):
        chunk = [it for it in items if it["shard_id"] == j]
        if not chunk:
            continue
        start = chunk[0]["idx"]
        end = chunk[-1]["idx"] + 1
        assert end - start == len(chunk)
        tag = f"shard_{j:03d}_{start:04d}_{end:04d}"
        cmd = (
            "OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
            f"{REMOTE_PY} -B -u cluster/{OUT_DIR.name}/run_scap_shard.py "
            f"--manifest {manifest_rel} --start {start} --end {end} "
            f"--out-dir {out_dir} --shard-tag {tag}"
        )
        tasks.append(dict(
            description=f"SCAP-HetKG {phase} {tag} (runs={len(chunk)})",
            cmd=cmd,
            cwd=REMOTE_WORK,
            signature=f"{PROJECT}/{phase}/{tag}/cpu1",
            project=PROJECT,
            cpu=1,
            ram_mb=4096,
            vram=0,
            priority="high",
            skip_launch_staging=True,
            max_auto_retry=0,
            reroute_on_node_down=False,
            env_spec="none",
            allow_no_ckpt=True,
            allowed_nodes=SLURM_NODES,
        ))
    return tasks


def pack_source_bundle(bundle_path: Path) -> dict[str, str]:
    include_dirs = [
        "s_hetmoo_scap",
        "s_hetmoo_cov",
        "benchmarks",
        "engineering_cases",
        "phase0_tan_errata",
        "data",
        f"cluster/{OUT_DIR.name}",
    ]
    files = []
    for rel_dir in include_dirs:
        base = ROOT / rel_dir
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            parts = p.relative_to(ROOT).parts
            if any(x in ("__pycache__", "results", "lean") or x.startswith("results_") for x in parts):
                continue
            if p.suffix in (".pyc", ".tar", ".gz", ".jsonl", ".pdf"):
                continue
            files.append(p)
    hashes = {}
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(bundle_path, "w:gz") as tf:
        for p in sorted(set(files)):
            rel = p.relative_to(ROOT).as_posix()
            data = p.read_bytes()
            info = tf.gettarinfo(str(p), arcname=rel)
            tf.addfile(info, io.BytesIO(data))
            hashes[rel] = hashlib.sha256(data).hexdigest()
    return hashes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("stage2a", "stage2a_r2", "stage2b"), default="stage2a")
    parser.add_argument("--winner", default="SCAP-A", help="Stage-2A winner route for Stage-2B ablations")
    parser.add_argument("--shards", type=int, help="Default 60, fixed at 40 for Stage-2A R2")
    parser.add_argument("--bundle-out", type=Path, default=None, help="Optional scratch .tar.gz output path")
    args = parser.parse_args()
    r2 = args.phase == "stage2a_r2"
    if r2 and args.shards not in (None, 40):
        parser.error("stage2a_r2 requires 40 five-run shards")
    if args.shards is None:
        args.shards = 40 if r2 else 60

    src_sha, file_hashes = scap_source_sha256()
    man_dir = OUT_DIR / "manifests"
    man_dir.mkdir(parents=True, exist_ok=True)

    if args.phase in ("stage2a", "stage2a_r2"):
        routes = STAGE2A_R2_ROUTES if r2 else STAGE2A_ROUTES
        items = build_stage2a_r2_items(args.shards) if r2 else build_stage2a_items(args.shards)
        panel = dict(
            name=PROJECT, phase=args.phase, routes=list(routes),
            dev_seeds=DEV_SEEDS, n_items=len(items), num_shards=args.shards,
            scap_source_sha256=src_sha, scap_files_sha256=file_hashes, items=items,
        )
        man_path = man_dir / f"{args.phase}_{len(items)}_runs.json"
        man_path.write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
        tasks = _tasks_for_panel(panel, man_path.relative_to(ROOT).as_posix(), args.phase, args.shards)
        (OUT_DIR / f"{args.phase}_{len(tasks)}_tasks.jsonl").write_text(
            "".join(json.dumps(t) + "\n" for t in tasks), encoding="utf-8"
        )
        # 1-item remote canary (Microgrid-BESS-24 B=300 SCAP-A s=100, n_oos=1000)
        c_item = dict(next(it for it in items if it["item_key"] == "Microgrid-BESS-24|B300|SCAP-A|s100"), idx=0, shard_id=0)
        canary = f"{args.phase}_canary"
        c_panel = dict(
            name=PROJECT, phase=canary, routes=["SCAP-A"],
            dev_seeds=[100], n_items=1, num_shards=1,
            scap_source_sha256=src_sha, scap_files_sha256=file_hashes, items=[c_item],
        )
        c_man = man_dir / f"{canary}_1_run.json"
        c_man.write_text(json.dumps(c_panel, indent=2) + "\n", encoding="utf-8")
        c_tasks = _tasks_for_panel(c_panel, c_man.relative_to(ROOT).as_posix(), canary, 1, canary=True)
        (OUT_DIR / f"{canary}_1_task.jsonl").write_text(
            "".join(json.dumps(t) + "\n" for t in c_tasks), encoding="utf-8"
        )
        label = "Stage-2A R2" if r2 else "Stage-2A"
        print(f"{label}: {len(items)} runs -> {len(tasks)} shards; canary=1 run; src_sha={src_sha[:12]}")
    else:
        items = build_stage2b_items(args.winner, args.shards)
        panel = dict(
            name=PROJECT, phase="stage2b", winner=args.winner,
            dev_seeds=DEV_SEEDS, n_items=len(items), num_shards=args.shards,
            scap_source_sha256=src_sha, scap_files_sha256=file_hashes, items=items,
        )
        man_path = man_dir / f"stage2b_{args.winner.lower()}_{len(items)}_runs.json"
        man_path.write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
        tasks = _tasks_for_panel(panel, man_path.relative_to(ROOT).as_posix(), "stage2b", args.shards, canary=False)
        (OUT_DIR / f"stage2b_{len(tasks)}_tasks.jsonl").write_text(
            "".join(json.dumps(t) + "\n" for t in tasks), encoding="utf-8"
        )
        print(f"Stage-2B ({args.winner}): {len(items)} runs -> {len(tasks)} shards; src_sha={src_sha[:12]}")

    if args.bundle_out is not None:
        hashes = pack_source_bundle(args.bundle_out)
        (OUT_DIR / "SOURCE_BUNDLE_SHA256.json").write_text(
            json.dumps(dict(scap_source_sha256=src_sha, n_files=len(hashes), files=hashes), indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"Bundle written to {args.bundle_out} ({args.bundle_out.stat().st_size:,} bytes, {len(hashes)} files)")


if __name__ == "__main__":
    main()
