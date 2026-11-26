"""Build frozen OR-v5 bounded rerun manifests preserving all 6,440 cohort identities.

Affected scope (strictly by executed code path for F1 D-sync and F2 midpoint rescreen):
  - phase4 / ed24 / microgrid24: S-HetMOO, Pooled-S-MOO, GaussPlugin-S-HetMOO (rerun)
  - External baselines (BoTorch, SAASBO, MORBO-c, hetGP, Tan-GPR-KG-Fixed): unchanged (reused)
  - R1-ZeroRep-S-HetMOO: independent fit() path verified bitwise unchanged (reused)
  - ed24_gamma: all 80 items (rerun)
  - ablation & sensitivity: ALL 320 non-derived items including NoRep-NoOCBA (rerun)
  - derived_items: 160 exact alias rows rebuilt from fresh OR-v5 S-HetMOO / Pooled-S-MOO runs

Record decomposition:
  1,960 fresh runs (1,032,000 planned optimization evals)
+ 4,320 unchanged reused records (2,304,000 optimization evals, from b168265 baseline archive)
+   160 exact-alias derived records (0 added simulation cost)
= 6,440 total reconciled records (322 distinct 20-seed cells; 323 display table rows due to
  cross-table display of ED-Staff-24 N=500 gamma=0.72 in both main and threshold tables).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE_COMMIT = "b168265abf536b7ad8da95813082f87592d0c625"
PREV_COMMIT = "71b49b066d0a92a41d05aafb23b85ed8a0ebbb00"
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")
EXTERNAL = {"BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "Tan-GPR-KG-Fixed"}
R1 = "R1-ZeroRep-S-HetMOO"
AFFECTED_METHODS = {"S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO"}


def affected(item: dict) -> bool:
    """Classify strictly by executed OR-v5 code path (shared StructuredHetSurrogate.fit)."""
    task = item["task_type"]
    if task in ("phase4", "ed24", "microgrid24"):
        method = item["method"]
        if method not in AFFECTED_METHODS | EXTERNAL | {R1}:
            raise ValueError(f"Unclassified method: {method}")
        return method in AFFECTED_METHODS
    if task in ("ed24_gamma", "ablation"):
        return True
    raise ValueError(f"Unclassified task type: {task}")


def build_wave(source: Path) -> dict:
    old = json.loads(source.read_text(encoding="utf-8"))
    fresh, reused = [], []
    for original in old["items"] + old.get("reused_items", []):
        item = dict(original)
        item["source_manifest_idx"] = item["idx"]
        item["source_wave"] = old["wave"]
        (fresh if affected(item) else reused).append(item)
    derived = [
        dict(item, source_manifest_idx=item["idx"], source_wave=old["wave"])
        for item in old.get("derived_items", [])
    ]
    entries = fresh + reused + derived
    if len(entries) != old["total_records"] or len({it["item_key"] for it in entries}) != len(entries):
        raise ValueError(f"Changed source identities: {source}")
    for idx, item in enumerate(entries):
        item["idx"] = idx
    return {
        "wave": old["wave"],
        "revision": "or_v5_20261126",
        "baseline_commit": BASELINE_COMMIT,
        "previous_commit": PREV_COMMIT,
        "source_manifest": f"cluster/manifests/or_v3_20261123/{source.name}",
        "total_items": len(fresh),
        "total_records": len(entries),
        "items": fresh,
        "reused_items": reused,
        "derived_items": derived,
    }


def build_all(source_dir: Path):
    manifests = {wave: build_wave(source_dir / f"{wave}.json") for wave in WAVES}
    groups = {
        name: [it for data in manifests.values() for it in data[name]]
        for name in ("items", "reused_items", "derived_items")
    }
    counts = {name: len(items) for name, items in groups.items()}
    if counts != {"items": 1960, "reused_items": 4320, "derived_items": 160}:
        raise ValueError(f"Unexpected frozen cohort counts: {counts}")
    if len({it["item_key"] for items in groups.values() for it in items}) != 6440:
        raise ValueError("Cross-wave identity collision")
    costs = {name: sum(it["budget"] for it in groups[name]) for name in ("items", "reused_items")}
    if costs != {"items": 1032000, "reused_items": 2304000}:
        raise ValueError(f"Unexpected frozen optimization budget: {costs}")
    return manifests, {
        "revision": "or_v5_20261126",
        "baseline_commit": BASELINE_COMMIT,
        "previous_commit": PREV_COMMIT,
        "record_count": 6440,
        "distinct_20seed_cells": 322,
        "display_table_rows_note": "323 display rows = 322 distinct 20-seed cells + 1 cross-table reuse (ED-Staff-24 N=500 gamma=0.72)",
        "fresh_count": 1960,
        "reused_count": 4320,
        "derived_count": 160,
        "fresh_optimization_evals": costs["items"],
        "reused_optimization_evals": costs["reused_items"],
        "derived_rows_add_simulation_cost": 0,
        "waves": {
            wave: {
                "fresh": len(data["items"]),
                "reused": len(data["reused_items"]),
                "derived": len(data["derived_items"]),
            }
            for wave, data in manifests.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=ROOT / "cluster/manifests/or_v3_20261123")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "manifests")
    args = parser.parse_args()
    manifests, summary = build_all(args.source_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for wave, data in manifests.items():
        (args.out_dir / f"{wave}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    (args.out_dir / "SCOPE_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
