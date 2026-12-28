"""Build the development-only RPR-HetKG Stage A1 manifests and Scheduleurm tasks."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_dev_20261227.build_dev_pilot import REMOTE_PY
from cluster.fh_hetkg_v7_2_dev_20261227.build_v7_2_dev_pilot import SOURCE_MANIFEST as FROZEN_MANIFEST
from s_hetmoo_v7_2.runner_v7_2 import V72_SOURCE_SHA256
from s_hetmoo_v8.runner_v8 import (
    ARMS, DEV_SEEDS, V8_SOURCE_SHA256, V8_SOURCES, check_seed, environment,
    matches_fields, shard_range, shard_tag, v8_source_sha256,
)

OPS_PROBLEMS = ("ED-Staff-24", "Microgrid-BESS-24")
CELLS = tuple((p, b) for p in (*OPS_PROBLEMS, "Het-RZDT2") for b in (300, 800))
SLURM_NODES = ["slurm_node001", "slurm_node003", "slurm_node004", "slurm_node005"]
SHARDS = 16
PROJECT = "RPR-HetKG-v8-StageA1-20261228"
MANIFEST = OUT_DIR / "manifests" / "stageA1_130_runs.json"
CANARY_MANIFEST = MANIFEST.with_name("stageA1_canary_1_run.json")
SOURCE_MANIFEST = OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
REMOTE_WORK = f"/home/zhengliang01/scheduleurm_work/{OUT_DIR.name}/source"
REMOTE_RESULTS = f"/home/zhengliang01/{OUT_DIR.name}_results/stageA1"


def build_items():
    """Assign long runs first, using the same contiguous ranges as the worker."""
    rows = []
    for problem, budget in CELLS:
        for method in ARMS:
            if method == "A11-Commit" and (problem not in OPS_PROBLEMS or budget != 800):
                continue
            for seed in DEV_SEEDS:
                check_seed(seed)
                rows.append(dict(item_key=f"{problem}|B{budget}|{method}|s{seed}", problem=problem,
                                 budget=budget, method=method, seed=seed, n_oos=1000, record_trace=False,
                                 weight=budget + (100 if problem in OPS_PROBLEMS else 0)))
    if len(rows) != 130 or len({r["item_key"] for r in rows}) != 130:
        raise ValueError("Expected exactly 130 distinct Stage A1 runs")
    bins = [[] for _ in range(SHARDS)]
    load = [0] * SHARDS
    widths = [end-start for start, end in
              (shard_range({"items": rows}, j, SHARDS) for j in range(SHARDS))]
    for item in sorted(rows, key=lambda r: (-r["weight"], r["item_key"])):
        j = min((j for j in range(SHARDS) if len(bins[j]) < widths[j]), key=load.__getitem__)
        bins[j].append(item)
        load[j] += item["weight"]
    return [dict(item, idx=i) for i, item in enumerate(r for chunk in bins for r in chunk)]


def payload(canary=False):
    items = build_items()
    if canary:
        item = next(i for i in items if i["item_key"] == "ED-Staff-24|B300|A11|s100")
        items = [dict(item, idx=0)]
    return dict(name=PROJECT, phase="stageA1_canary" if canary else "stageA1",
                methods=["A11"] if canary else list(ARMS), dev_seeds=list(DEV_SEEDS),
                n_items=len(items), items=items, v8_source_sha256=V8_SOURCE_SHA256)


def validate_panel(panel):
    for seed in panel["dev_seeds"]:
        check_seed(seed)
    for item in panel["items"]:
        check_seed(item["seed"])
    if not matches_fields(panel, payload(panel["phase"] == "stageA1_canary")):
        raise ValueError("Manifest differs from the Stage A1 registration")


def source_manifest():
    """Require the frozen evaluator, benchmark, comparator and v7.2 dependency bytes."""
    frozen = json.loads(FROZEN_MANIFEST.read_text(encoding="utf-8"))
    if frozen["v72_source_sha256"] != V72_SOURCE_SHA256:
        raise ValueError("Frozen v7.2 source binding mismatch")
    expected = {name: sha for name, sha in frozen.items() if "/" in name}
    if len(expected) != 65:
        raise ValueError("Incomplete frozen dependency list")
    # The worker reads the v7.2 binding itself as well as the files it names.
    cluster = [path.relative_to(ROOT).as_posix() for path in
               (FROZEN_MANIFEST, Path(__file__).resolve(), OUT_DIR / "analyze_v8_dev_on_hpc.py")]
    actual = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
              for name in (*expected, *V8_SOURCES, *cluster)}
    for name, digest in expected.items():
        if actual[name] != digest:
            raise ValueError(f"Changed frozen dependency {name}")
    if v8_source_sha256(actual) != V8_SOURCE_SHA256:
        raise ValueError("v8 sources changed during build")
    return dict(actual, v8_source_sha256=V8_SOURCE_SHA256)


def load_panel(manifest):
    manifest = Path(manifest)
    panel = json.loads(manifest.read_text(encoding="utf-8"))
    validate_panel(panel)
    stored = json.loads((manifest.parent.parent / SOURCE_MANIFEST.name).read_text(encoding="utf-8"))
    if not matches_fields(stored, source_manifest()):
        raise ValueError("Stage A1 source manifest mismatch")
    return panel


def tasks(panel):
    validate_panel(panel)
    canary = panel["phase"] == "stageA1_canary"
    path, n = (CANARY_MANIFEST, 1) if canary else (MANIFEST, SHARDS)
    out = REMOTE_RESULTS + ("_canary" if canary else "")
    rows = []
    for j in range(n):
        tag = shard_tag(panel, j, n)
        cmd = ("OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
               f"{REMOTE_PY} -B -u -m s_hetmoo_v8.runner_v8 --manifest {path.relative_to(ROOT).as_posix()} "
               f"--shard-index {j} --num-shards {n} --out-dir {out}")
        rows.append(dict(description=f"RPR-HetKG v8 {panel['phase']} {tag}", cmd=cmd, cwd=REMOTE_WORK,
                         signature=f"{PROJECT}/{panel['phase']}/{tag}/cpu1", project=PROJECT,
                         cpu=1, ram_mb=4096, vram=0, priority="high", skip_launch_staging=True,
                         max_auto_retry=0, reroute_on_node_down=False, env_spec="none",
                         allow_no_ckpt=True, allowed_nodes=SLURM_NODES))
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="Write manifests and task descriptions to this directory")
    args = parser.parse_args(argv)
    source = source_manifest()
    if args.output_dir:
        out = args.output_dir
        (out / "manifests").mkdir(parents=True, exist_ok=True)
        (out / SOURCE_MANIFEST.name).write_text(json.dumps(dict(source, environment=environment()), indent=2)
                                               + "\n", encoding="utf-8")
    for canary, name, spec in ((False, MANIFEST, "stageA1_16_tasks.jsonl"),
                               (True, CANARY_MANIFEST, "stageA1_canary_1_task.jsonl")):
        panel = payload(canary)
        plan = tasks(panel)
        if args.output_dir:
            (out / "manifests" / name.name).write_text(json.dumps(panel, indent=2) + "\n", encoding="utf-8")
            (out / spec).write_text("".join(json.dumps(t) + "\n" for t in plan), encoding="utf-8")
        print(f"{name.name} covers {panel['n_items']} runs in {len(plan)} Slurm tasks")
    print(f"V8_SOURCE_SHA256 = {V8_SOURCE_SHA256}")
    print(f"Exported to {args.output_dir}" if args.output_dir else "In-memory build only")


if __name__ == "__main__":
    main()
