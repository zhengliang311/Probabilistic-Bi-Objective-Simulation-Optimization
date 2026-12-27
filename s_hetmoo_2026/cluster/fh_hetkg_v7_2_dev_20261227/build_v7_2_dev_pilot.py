"""Prepare Scheduleurm Slurm leases for the 17-cell FH-HetKG development panel.

A plain invocation verifies and builds the panel in memory. Pass --output-dir
to write just the manifests, Slurm task descriptions and a separate canary.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent
ROOT = OUT_DIR.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

from cluster.fh_hetkg_dev_20261227 import build_dev_pilot as frozen
from s_hetmoo_v7_2.runner_v7_2 import (
    DEV_SEEDS, FH_HETKG_V72_VARIANTS, V72_SOURCE_SHA256, V72_SOURCES, environment,
    v72_source_sha256, matches_fields,
)

CELLS, OPS_PROBLEMS = frozen.CELLS, frozen.OPS_PROBLEMS
SLURM_NODES = [f"slurm_node{i:03d}" for i in range(1, 7)]
REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_v7_2_dev_20261227/source"
SOURCE_MANIFEST = OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
FROZEN_MANIFEST = frozen.OUT_DIR / "SOURCE_MANIFEST_SHA256.json"
CANARY_KEY = "Microgrid-BESS-24|B300|FH-HetKG-R|s100"
NO_BASIS_CELLS = {(i["problem"], i["budget"]) for i in frozen.build_items()
                  if i["method"] == "FH-HetKG-NoBasis"}
CLUSTER_SOURCES = tuple((OUT_DIR / f"{name}.py").relative_to(ROOT).as_posix() for name in (
    "build_v7_2_mech_pilot", "build_v7_2_synth_pilot", "build_v7_2_dev_pilot", "analyze_v7_2_dev_on_hpc"))


@dataclass(frozen=True)
class Panel:
    phase: str
    cells: tuple
    methods: tuple
    shards: int

    def __post_init__(self):
        if (not self.methods or len(set(self.methods)) != len(self.methods)
                or set(self.methods) - FH_HETKG_V72_VARIANTS.keys()):
            raise ValueError("Choose distinct, registered FH-HetKG v7.2 methods")

    def includes(self, method, cell):
        return self.phase != "dev" or method != "FH-HetKG-R-NoBasis" or cell in NO_BASIS_CELLS

    @property
    def size(self):
        return len(DEV_SEEDS) * sum(self.includes(m, c) for m in self.methods for c in self.cells)

    @property
    def project(self):
        return f"FH-HetKG-v7.2-{self.phase.title()}-20261227"

    @property
    def suite(self):
        return f"{self.phase}_panel"

    @property
    def manifest(self):
        return OUT_DIR / "manifests" / f"{self.suite}_{self.size}.json"

    @property
    def remote_results(self):
        return f"/home/zhengliang01/fh_hetkg_v7_2_dev_20261227_results/{self.suite}"

    def shard_widths(self):
        width, remainder = divmod(self.size, self.shards)
        return [width + (j < remainder) for j in range(self.shards)]

    def build_items(self):
        """Balance longest predicted runs across leases of four single-thread workers."""
        rows = []
        for problem, budget in self.cells:
            for method in self.methods:
                if not self.includes(method, (problem, budget)):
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
               f"{frozen.REMOTE_PY} -B -u -m s_hetmoo_v7_2.runner_v7_2 "
               f"--manifest {self.manifest.relative_to(ROOT).as_posix()} "
               f"--start {start} --end {end} --workers {cpu} --out-dir {out} --shard-tag {tag}")
        return dict(description=f"FH-HetKG v7.2 {suite} {tag} ({len(chunk)} runs, {cpu} workers)",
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
        if start != len(items):
            raise ValueError("LPT shard widths do not cover the supplied panel")
        return tasks

    def canary(self, items):
        item = next((i for i in items if i["item_key"] == CANARY_KEY), items[0])
        return self.task([item], canary=True)

    def payload(self, items):
        return dict(name=self.project, phase=self.phase, methods=list(self.methods),
                    dev_seeds=list(DEV_SEEDS), n_items=self.size, items=items,
                    v72_source_sha256=V72_SOURCE_SHA256)


PANEL = Panel("dev", tuple(CELLS), tuple(FH_HETKG_V72_VARIANTS), 60)
PROJECT, MANIFEST, REMOTE_RESULTS = PANEL.project, PANEL.manifest, PANEL.remote_results
build_items, _shard_lpt = PANEL.build_items, PANEL.shard_lpt


def validate_panel(data):
    from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_mech_pilot as mech
    from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_synth_pilot as synth

    if data["phase"] == "synth":
        panel = synth.panel_for(data["methods"])
    elif data["phase"] == "mech":
        panel = mech.PANEL
    elif data["phase"] == "dev":
        panel = PANEL
    else:
        raise ValueError("Unknown pilot phase")
    if not matches_fields(data, panel.payload(panel.build_items())):
        raise ValueError("Manifest differs from registered development experiment")
    return panel


def frozen_dependencies():
    expected = json.loads(FROZEN_MANIFEST.read_text(encoding="utf-8"))
    expected.pop("engineering_cases/ed24_pilot_summary.json")
    if len(expected) != 55:
        raise ValueError("Expected the 55 frozen Git dependencies")
    return expected


def verify_dependencies():
    """Validate the frozen dependency bytes on the builder, worker and analysis host."""
    expected = frozen_dependencies()
    for name, value in expected.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != value:
            raise ValueError(f"Changed frozen dependency {name}")
    return expected


def _source_manifest():
    expected = verify_dependencies()
    names = sorted([*expected, *V72_SOURCES, *CLUSTER_SOURCES])
    tracked = set(subprocess.check_output(
        ["git", "ls-files", "-z", "--", *names], cwd=ROOT).decode("utf-8").split("\0"))
    if expected.keys() - tracked:
        raise ValueError(f"Untracked frozen dependencies {sorted(expected.keys() - tracked)}")
    hashes = dict(expected)
    for name in (*V72_SOURCES, *CLUSTER_SOURCES):
        hashes[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    if v72_source_sha256(hashes) != V72_SOURCE_SHA256:
        raise ValueError("v7.2 Python files changed during build")
    return hashes, sorted(set(names) - tracked)


def main(panel=PANEL):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="Write manifests and JSONL descriptions only")
    if panel.phase == "synth":
        parser.add_argument("--methods", nargs="+", help="Space or comma separated variant names")
    args = parser.parse_args()
    if panel.phase == "synth" and args.methods:
        from cluster.fh_hetkg_v7_2_dev_20261227 import build_v7_2_synth_pilot as synth
        panel = synth.panel_for([m for group in args.methods for m in group.split(",")])
    items = panel.build_items()
    tasks = panel.shard_lpt(items)
    canary = panel.canary(items)
    if (len(tasks) != panel.shards or list(DEV_SEEDS) != list(range(100, 105))
            or any(t["allowed_nodes"] != SLURM_NODES for t in tasks)
            or canary["allowed_nodes"] != SLURM_NODES[:1]):
        raise ValueError("Invalid Slurm lease plan or development seeds")
    pilot = panel.payload(items)
    hashes, pending = _source_manifest()
    if args.output_dir:
        out = args.output_dir
        (out / "manifests").mkdir(parents=True, exist_ok=True)
        (out / "manifests" / panel.manifest.name).write_text(json.dumps(pilot, indent=2) + "\n", encoding="utf-8")
        source = dict(hashes, v72_source_sha256=V72_SOURCE_SHA256, environment=environment())
        (out / SOURCE_MANIFEST.name).write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
        for name, rows in ((f"{panel.suite}_{len(tasks)}_tasks", tasks),
                           (f"{panel.phase}_canary_1_task", [canary])):
            (out / f"{name}.jsonl").write_text("".join(json.dumps(t) + "\n" for t in rows), encoding="utf-8")
    print(f"{panel.manifest.name}: {len(items)} runs, {len(panel.cells)} cells, "
          f"{len(panel.methods)} arms, {panel.shards} LPT Slurm shards on {', '.join(SLURM_NODES)}")
    print(f"Workers per shard {sorted({t['cpu'] for t in tasks})}, 4096 MiB, "
          f"one additional single-item canary on {canary['allowed_nodes'][0]}")
    print(f"55/55 frozen dependency hashes matched, {len(pending)} v7.2 files pending tracking")
    print(f"V72_SOURCE_SHA256 = {V72_SOURCE_SHA256}")
    print(f"Exported to {args.output_dir}" if args.output_dir else "In-memory build only. No files written.")


if __name__ == "__main__":
    main()
