"""Freeze only Stage-3 count-synchronization reruns; preserve all 6,440 identities."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE_COMMIT = "b168265abf536b7ad8da95813082f87592d0c625"
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")
EXTERNAL = {"BoTorch-qLogNEHVI", "SAASBO-cMOO", "MORBO-c", "hetGP-cParEGO", "Tan-GPR-KG-Fixed"}
R1 = "R1-ZeroRep-S-HetMOO"
STAGE3_METHODS = {"S-HetMOO", "Pooled-S-MOO", "GaussPlugin-S-HetMOO"}


def affected(item):
    """Classify the executed code path, never a run's observed scientific outcome."""
    task = item["task_type"]
    if task in ("phase4", "ed24", "microgrid24"):
        method = item["method"]
        if method not in STAGE3_METHODS | EXTERNAL | {R1}:
            raise ValueError(f"Unclassified method: {method}")
        return method in STAGE3_METHODS
    if task == "ed24_gamma":
        return True
    if task == "ablation":
        overrides = item["overrides"]
        enabled = overrides.get("use_stage3_ocba", True) and overrides.get("stage3_frac", 0.12) > 0
        if not enabled and item["variant"] != "NoRep-NoOCBA":
            raise ValueError(f"Unexpected no-Stage-3 variant: {item['variant']}")
        return enabled
    raise ValueError(f"Unclassified task type: {task}")


def build_wave(source):
    old = json.loads(source.read_text(encoding="utf-8"))
    fresh, reused = [], []
    for original in old["items"] + old.get("reused_items", []):
        item = dict(original)
        item["source_manifest_idx"] = item["idx"]
        item["source_wave"] = old["wave"]
        (fresh if affected(item) else reused).append(item)
    derived = [dict(item, source_manifest_idx=item["idx"], source_wave=old["wave"])
               for item in old.get("derived_items", [])]
    entries = fresh + reused + derived
    if len(entries) != old["total_records"] or len({it["item_key"] for it in entries}) != len(entries):
        raise ValueError(f"Changed source identities: {source}")
    for idx, item in enumerate(entries):
        item["idx"] = idx
    return {
        "wave": old["wave"], "revision": "stage3_count_sync_20261124",
        "baseline_commit": BASELINE_COMMIT,
        "source_manifest": f"cluster/manifests/or_v3_20261123/{source.name}",
        "total_items": len(fresh), "total_records": len(entries),
        "items": fresh, "reused_items": reused, "derived_items": derived,
    }


def build_all(source_dir):
    manifests = {wave: build_wave(source_dir / f"{wave}.json") for wave in WAVES}
    groups = {name: [it for data in manifests.values() for it in data[name]]
              for name in ("items", "reused_items", "derived_items")}
    counts = {name: len(items) for name, items in groups.items()}
    if counts != {"items": 1920, "reused_items": 4360, "derived_items": 160}:
        raise ValueError(f"Frozen cohort changed: {counts}")
    if len({it["item_key"] for items in groups.values() for it in items}) != 6440:
        raise ValueError("Cross-wave identity collision")
    costs = {name: sum(it["budget"] for it in groups[name]) for name in ("items", "reused_items")}
    if costs != {"items": 1012000, "reused_items": 2324000}:
        raise ValueError(f"Frozen optimization budget changed: {costs}")
    return manifests, {
        "revision": "stage3_count_sync_20261124", "baseline_commit": BASELINE_COMMIT,
        "record_count": 6440, "fresh_count": 1920, "reused_count": 4360, "derived_count": 160,
        "fresh_optimization_evals": costs["items"], "reused_optimization_evals": costs["reused_items"],
        "fresh_oos_evals": "actual n_oos * n_rec, computed from completed engineering records",
        "derived_rows_add_simulation_cost": 0,
        "waves": {wave: {"fresh": len(data["items"]), "reused": len(data["reused_items"]),
                          "derived": len(data["derived_items"])} for wave, data in manifests.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, default=ROOT / "cluster/manifests/or_v3_20261123")
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "manifests")
    args = parser.parse_args()
    if args.out_dir.resolve() == args.source_dir.resolve():
        raise ValueError("Preserve the original OR-v3 manifests")
    manifests, summary = build_all(args.source_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for wave, data in manifests.items():
        path = args.out_dir / f"{wave}.json"
        content = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if path.exists() and path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Refusing to replace a different frozen manifest: {path}")
        path.write_text(content, encoding="utf-8")
    (args.out_dir / "SCOPE_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
