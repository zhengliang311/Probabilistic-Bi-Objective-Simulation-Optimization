"""Build canonical OR-v10 Stage-1 manifests (7,160 total = 2,680 fresh OR-v10 + 4,320 retained external + 160 derived).

Scope isolation (Zero Cheating):
  - ALL 6 external comparators (BoTorch-qLogNEHVI, SAASBO-cMOO, MORBO-c, hetGP-cParEGO,
    SK-MOO-MOCBA, Tan-GPR-KG-Fixed) are 100% untouched byte-for-byte in baselines/sota_baselines.py
    and retained identically from verified OR-v6 merged archive (4,320 runs = 12 problems x 3 budgets x 6 methods x 20 seeds).
  - ALL S-HetMOO-family policies (S-HetMOO, Pooled-S-MOO, GaussPlugin-S-HetMOO, R1-ZeroRep-S-HetMOO,
    ED-Staff-24 gamma sweep, and all 16 non-derived ablation/sensitivity variants including NoRep-NoOCBA)
    are freshly recomputed under the upgraded OR-v10 surrogate/optimizer (2,680 runs), preserving
    complete iterative HV/GD/IGD/CVR trajectories for S-HetMOO!
  - All 160 exact-alias ablation records are re-derived deterministically from fresh OR-v10 primary runs.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
WAVES = ("wave1_eng_and_abl", "wave2_synth_n300_n500", "wave3_synth_n800")

EXTERNAL_METHODS = {
    "BoTorch-qLogNEHVI",
    "SAASBO-cMOO",
    "MORBO-c",
    "hetGP-cParEGO",
    "SK-MOO-MOCBA",
    "Tan-GPR-KG-Fixed",
}


def is_shetmoo_family(item: dict) -> bool:
    """Return True iff item executes S-HetMOO / internal variant code affected by OR-v10."""
    tt = item["task_type"]
    if tt in ("phase4", "ed24", "microgrid24"):
        return item.get("method") not in EXTERNAL_METHODS
    if tt in ("ed24_gamma", "ablation"):
        return True
    raise ValueError(f"Unknown task_type: {tt}")


def build_wave(source: Path, shuffle_seed: int) -> dict:
    old = json.loads(source.read_text(encoding="utf-8"))
    wave = old["wave"]

    fresh: List[dict] = []
    reused: List[dict] = []
    for original in old["items"] + old.get("reused_items", []):
        it = {
            k: v
            for k, v in original.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        if is_shetmoo_family(it):
            fresh.append(it)
        else:
            it["retained_from"] = "or_v6_20261126"
            reused.append(it)

    rng = np.random.default_rng(shuffle_seed)
    tie_noise = rng.uniform(0.0, 1e-6, size=len(fresh))
    order = sorted(
        range(len(fresh)),
        key=lambda i: (-float(fresh[i].get("weight", 1.0)), fresh[i]["item_key"], tie_noise[i]),
    )
    fresh = [fresh[i] for i in order]
    reused.sort(key=lambda it: it["item_key"])

    derived = [
        {
            k: v
            for k, v in item.items()
            if k not in ("idx", "source_manifest_idx", "source_wave")
        }
        for item in old.get("derived_items", [])
    ]

    entries = fresh + reused + derived
    if len({it["item_key"] for it in entries}) != len(entries):
        raise ValueError(f"Duplicate item_key in {wave}")
    for idx, item in enumerate(entries):
        item["idx"] = idx

    return {
        "wave": wave,
        "revision": "or_v10_20261130",
        "source_manifest": f"cluster/or_v6_20261126/manifests/{source.name}",
        "total_items": len(fresh),
        "total_reused": len(reused),
        "total_derived": len(derived),
        "total_records": len(entries),
        "items": fresh,
        "reused_items": reused,
        "derived_items": derived,
    }


def build_all(source_dir: Path):
    seeds = {
        "wave1_eng_and_abl": 2026101,
        "wave2_synth_n300_n500": 2026102,
        "wave3_synth_n800": 2026103,
    }
    manifests = {wave: build_wave(source_dir / f"{wave}.json", seeds[wave]) for wave in WAVES}
    groups = {
        name: [it for data in manifests.values() for it in data[name]]
        for name in ("items", "reused_items", "derived_items")
    }
    counts = {name: len(items) for name, items in groups.items()}
    if counts != {"items": 2680, "reused_items": 4320, "derived_items": 160}:
        raise ValueError(f"Unexpected OR-v10 cohort counts: {counts}")
    if len({it["item_key"] for items in groups.values() for it in items}) != 7160:
        raise ValueError("Cross-wave identity collision")

    fresh_keys = {it["item_key"] for it in groups["items"]}
    for d_it in groups["derived_items"]:
        if d_it["source_item_key"] not in fresh_keys:
            raise ValueError(f"Derived alias source not in fresh OR-v10 items: {d_it['source_item_key']}")

    fresh_evals = sum(int(it["budget"]) for it in groups["items"])
    reused_evals = sum(int(it["budget"]) for it in groups["reused_items"])
    return manifests, {
        "revision": "or_v10_20261130",
        "record_count": 7160,
        "fresh_count": 2680,
        "reused_external_count": 4320,
        "derived_count": 160,
        "fresh_optimization_evals": fresh_evals,
        "reused_optimization_evals": reused_evals,
        "canonical_total_optimization_evals": fresh_evals + reused_evals,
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
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source-manifest-dir",
        type=Path,
        default=ROOT / "cluster/or_v6_20261126/manifests",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent / "manifests",
    )
    args = parser.parse_args()
    manifests, summary = build_all(args.source_manifest_dir)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for wave, data in manifests.items():
        (args.out_dir / f"{wave}.json").write_text(
            json.dumps(data, indent=2) + "\n", encoding="utf-8"
        )
    (args.out_dir / "manifest_summary_or_v10.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
