"""Prepare Scheduleurm Slurm leases for the 17-cell FH-HetKG development panel.

A plain invocation verifies and builds the panel in memory. Pass --output-dir
after tracking the v7.1 sources to export the tasks, manifests and worker bundle.
"""

import argparse
import hashlib
import io
import json
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_dev_20261227 import build_dev_pilot as frozen
from s_hetmoo_v7_1.runner_v7_1 import (
    DEV_SEEDS, FH_HETKG_V71_VARIANTS, V71_SOURCE_SHA256, V71_SOURCES, environment,
    v71_source_sha256,
)

CELLS, OPS_PROBLEMS = frozen.CELLS, frozen.OPS_PROBLEMS
SLURM_NODES = [f"slurm_node{i:03d}" for i in range(1, 7)]
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_v7_1_dev_20261227/source"
SOURCE_MANIFEST = OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
FROZEN_MANIFEST = frozen.OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
CANARY_KEY = "Microgrid-BESS-24|B300|FH-HetKG|s100"
CLUSTER_SOURCES = tuple((OUT_DIR / f"{name}.py").relative_to(ROOT).as_posix() for name in (
    "build_v7_1_ident_pilot", "build_v7_1_dev_pilot", "analyze_v7_1_dev_on_hpc"))


@dataclass(frozen=True)
class Panel:
    phase: str
    cells: tuple
    methods: tuple
    size: int
    shards: int

    @property
    def project(self):
        return f"FH-HetKG-v7.1-{self.phase.title()}-20261227"

    @property
    def suite(self):
        return f"{self.phase}_panel"

    @property
    def manifest(self):
        return OUT_DIR / "manifests" / f"{self.suite}_{self.size}.json"

    @property
    def remote_results(self):
        return f"/home/zhengliang01/fh_hetkg_v7_1_dev_20261227_results/{self.suite}"

    def shard_widths(self):
        width, remainder = divmod(self.size, self.shards)
        return [width + (j < remainder) for j in range(self.shards)]

    def build_items(self):
        """Balance longest predicted runs across leases of four single-thread workers."""
        rows = []
        for problem, budget in self.cells:
            for method in self.methods:
                if method == "FH-HetKG-NoBasis" and problem not in ("ED-Staff-24", "HD-Spectral-30"):
                    continue
                # Scheduling costs only. The two operational simulators also evaluate OOS.
                weight = budget + (100 if problem in OPS_PROBLEMS else 0)
                for seed in DEV_SEEDS:
                    rows.append(dict(item_key=f"{problem}|B{budget}|{method}|s{seed}",
                                     problem=problem, budget=budget, method=method, seed=seed,
                                     n_oos=1000, record_trace=budget == 500, weight=weight))
        if len(rows) != self.size or len({r["item_key"] for r in rows}) != self.size:
            raise ValueError(f"Expected {self.size} distinct runs")
        bins = [[] for _ in range(self.shards)]
        load = [0] * self.shards
        widths = self.shard_widths()
        for item in sorted(rows, key=lambda r: (-r["weight"], r["item_key"])):
            j = min((i for i, chunk in enumerate(bins) if len(chunk) < widths[i]), key=load.__getitem__)
            bins[j].append(item)
            load[j] += item["weight"]
        items = [item for chunk in bins for item in chunk]
        for i, item in enumerate(items):
            item["idx"] = i
        return items

    def task(self, chunk, *, canary=False):
        start = chunk[0]["idx"]
        end, cpu = start + len(chunk), min(4, len(chunk))
        tag = f"shard_{start:05d}_{end:05d}"
        suite = f"{self.phase}_canary" if canary else self.suite
        out = self.remote_results.rsplit("/", 1)[0] + "/" + suite
        cmd = ("OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 "
               f"{frozen.REMOTE_PY} -B -u -m s_hetmoo_v7_1.runner_v7_1 "
               f"--manifest {self.manifest.relative_to(ROOT).as_posix()} "
               f"--start {start} --end {end} --workers {cpu} --out-dir {out} --shard-tag {tag}")
        return dict(description=f"FH-HetKG v7.1 {suite} {tag} ({len(chunk)} runs, {cpu} workers)",
                    cmd=cmd, cwd=REMOTE_WORK, signature=f"{self.project}/{suite}/{tag}/cpu{cpu}",
                    project=self.project, cpu=cpu, ram_mb=4096, vram=0, priority="high",
                    skip_launch_staging=True, max_auto_retry=0, reroute_on_node_down=False,
                    env_spec="none", allow_no_ckpt=True,
                    allowed_nodes=SLURM_NODES[:1] if canary else SLURM_NODES)

    def shard_lpt(self, items):
        tasks, start = [], 0
        for width in self.shard_widths():
            tasks.append(self.task(items[start:start + width]))
            start += width
        return tasks


PANEL = Panel("dev", tuple(CELLS), tuple(FH_HETKG_V71_VARIANTS), 1130, 60)
PROJECT, MANIFEST, REMOTE_RESULTS = PANEL.project, PANEL.manifest, PANEL.remote_results
build_items, _shard_lpt = PANEL.build_items, PANEL.shard_lpt


def frozen_dependencies():
    expected = json.loads(FROZEN_MANIFEST.read_text(encoding="utf-8"))
    expected.pop("engineering_cases/ed24_pilot_summary.json")
    if len(expected) != 55:
        raise ValueError("Expected the 55 frozen Git dependencies")
    return expected


def _source_manifest():
    """Exclude all untracked files from the manifest, even during development."""
    expected = frozen_dependencies()
    names = sorted([*expected, *V71_SOURCES, *CLUSTER_SOURCES])
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z", "--", *names], cwd=ROOT).decode("utf-8").split("\0"))
    hashes = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names}
    for name, value in expected.items():
        if name not in tracked or hashes[name] != value:
            raise ValueError(f"Missing, untracked or changed frozen dependency {name}")
    pending = sorted(set(names) - tracked)
    if v71_source_sha256(hashes) != V71_SOURCE_SHA256:
        raise ValueError("v7.1 Python files changed during build")
    return {name: hashes[name] for name in names if name in tracked}, pending


def _export(out, panel, data, tasks, canary, hashes, env):
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifests").mkdir(exist_ok=True)
    (out / "manifests" / panel.manifest.name).write_bytes(data)
    receipt = dict(hashes, v71_source_sha256=V71_SOURCE_SHA256, environment=env)
    source = (json.dumps(receipt, indent=2) + "\n").encode()
    (out / SOURCE_MANIFEST.name).write_bytes(source)
    (out / f"{panel.suite}_{len(tasks)}_tasks.jsonl").write_text(
        "".join(json.dumps(task) + "\n" for task in tasks), encoding="utf-8")
    (out / f"{panel.phase}_canary_1_task.jsonl").write_text(json.dumps(canary) + "\n", encoding="utf-8")
    with tarfile.open(out / f"source_bundle_fh_hetkg_v7_1_{panel.phase}.tar.gz", "w:gz") as archive:
        for name in [*hashes, FROZEN_MANIFEST.relative_to(ROOT).as_posix()]:
            archive.add(ROOT / name, arcname=name)
        for path, content in ((panel.manifest, data), (SOURCE_MANIFEST, source)):
            info = tarfile.TarInfo(path.relative_to(ROOT).as_posix())
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))


def main(panel=PANEL):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="Export files once all v7.1 sources are Git tracked")
    args = parser.parse_args()
    items = panel.build_items()
    tasks = panel.shard_lpt(items)
    if len(tasks) != panel.shards or list(DEV_SEEDS) != list(range(100, 105)):
        raise ValueError("Invalid shard count or development seeds")
    pilot = dict(name=panel.project, dev_seeds=list(DEV_SEEDS), n_items=len(items), items=items,
                 v71_source_sha256=V71_SOURCE_SHA256)
    data = (json.dumps(pilot, indent=2) + "\n").encode()
    canary = panel.task([next(i for i in items if i["item_key"] == CANARY_KEY)], canary=True)
    hashes, pending = _source_manifest()
    env = environment()
    if args.output_dir:
        if pending:
            raise ValueError("Export requires Git-tracked v7.1 sources: " + ", ".join(pending))
        _export(args.output_dir, panel, data, tasks, canary, hashes, env)
    print(f"{panel.manifest.name}: {len(items)} runs, {len(panel.cells)} cells, {len(tasks)} Slurm shards")
    print(f"{SOURCE_MANIFEST.name}: 55/55 frozen dependency hashes match, "
          f"{len(hashes)} tracked files, {len(pending)} v7.1 files pending tracking")
    print(f"V71_SOURCE_SHA256 = {V71_SOURCE_SHA256}")
    print(json.dumps(env, sort_keys=True))
    print(f"Exported to {args.output_dir}" if args.output_dir else "In-memory build only. No files written.")


if __name__ == "__main__":
    main()
