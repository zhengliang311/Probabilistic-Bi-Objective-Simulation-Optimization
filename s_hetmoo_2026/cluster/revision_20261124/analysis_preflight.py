"""GPU2-only preflight of saved reuse records and analysis imports; no simulation."""

from __future__ import annotations

import argparse
import importlib
import json
import platform
import socket
from pathlib import Path

from cluster.revision_20261124.build_stage3_manifests import ROOT, BASELINE_COMMIT, build_all
from cluster.revision_20261124.merge_stage3_revision import ARCHIVE_FILES, load_reused


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-merged-root", type=Path,
                        default=Path("/home/erzhu419/shetmoo_or_v3_20261123/merged"))
    parser.add_argument("--source-manifest-dir", type=Path,
                        default=ROOT / "cluster/manifests/or_v3_20261123")
    parser.add_argument("--manifest-dir", type=Path,
                        default=Path(__file__).resolve().parent / "manifests")
    parser.add_argument("--receipt", type=Path,
                        default=Path("/home/erzhu419/shetmoo_revision_20261124/analysis_preflight.json"))
    args = parser.parse_args()
    paths = {task: args.baseline_merged_root / relative for task, relative in ARCHIVE_FILES.items()}
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(f"Missing reuse predecessor: {path}")
    canonical, scope = build_all(args.source_manifest_dir)
    records, waves = {}, {}
    for wave, data in canonical.items():
        saved = json.loads((args.manifest_dir / f"{wave}.json").read_text(encoding="utf-8"))
        if saved != data:
            raise ValueError(f"Repair manifest differs from the frozen source: {wave}")
        loaded = load_reused(data["reused_items"], args.baseline_merged_root)
        if set(records) & set(loaded):
            raise ValueError(f"Cross-wave reuse collision: {wave}")
        records.update(loaded)
        waves[wave] = {"expected_reused": len(data["reused_items"]), "verified_reused": len(loaded)}
    actual_optimization = sum(record["total_evals"] for record in records.values())
    if len(records) != 4360 or actual_optimization != scope["reused_optimization_evals"]:
        raise ValueError("Reuse population or actual optimization cost differs from the frozen scope")

    import matplotlib
    matplotlib.use("Agg")
    modules = ("cluster.revision_20261124.merge_stage3_revision", "paper.summarize_publication_details",
               "paper.generate_result_tables", "paper.generate_or_v3_figures")
    for name in modules:
        if not callable(getattr(importlib.import_module(name), "main", None)):
            raise ValueError(f"Analysis entry point cannot be imported: {name}")
    versions = {name: importlib.import_module(name).__version__ for name in ("numpy", "scipy", "matplotlib")}
    receipt = {
        "status": "complete", "host": socket.gethostname(), "python": platform.python_version(),
        "baseline_snapshot_commit": BASELINE_COMMIT, "baseline_root": str(args.baseline_merged_root),
        "source_manifest_dir": str(args.source_manifest_dir), "reuse_files": {k: str(v) for k, v in paths.items()},
        "waves": waves, "expected_reused": 4360, "verified_reused": len(records),
        "actual_optimization_evals": actual_optimization,
        "actual_oos_evals": sum(record.get("oos_evals", 0) for record in records.values()),
        "by_task": {task: sum(record["_task_type"] == task for record in records.values()) for task in paths},
        "archived_engineering_records_without_oos_arrays": sum(
            record["_task_type"] in ("ed24", "microgrid24") and "oos_viol_probs" not in record
            for record in records.values()),
        "versions": versions, "analysis_imports": list(modules),
        "simulation_calls": 0,
    }
    args.receipt.parent.mkdir(parents=True, exist_ok=True)
    args.receipt.write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
