"""Replay independent-evaluation path prefixes from saved v4.12 NPZ files.

No KG recomputation, simulator call, benchmark truth, or output file write.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .diagnose_tan_action_mc_v412 import ARM_ROLES, OUTPUT_ROOT


PREFIXES = (512, 1024, 2048, 4096, 8192)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _contrast(paths, first, second):
    difference = paths[first] - paths[second]
    return {"first_action": int(first), "second_action": int(second),
            "difference": float(difference.mean()),
            "paired_mcse": float(np.std(difference, ddof=1) / np.sqrt(len(difference)))}


def analyze(root=OUTPUT_ROOT, arm="A"):
    if arm not in ARM_ROLES:
        raise ValueError("arm must be A or B")
    folder = Path(root) / arm
    fixed = _read(folder / "fixed_state.json")
    if (fixed["allocation"] != arm or fixed["call"] != 160
            or fixed["response_prefix_calls"] != 159
            or fixed["new_physical_calls"] != 0):
        raise ValueError("not the saved call-160 pre-response state")
    actions = fixed["actions"]
    indices = [row["action_index"] for row in actions]
    labels = {row["action_index"]: row["type"] for row in actions}
    if (len(indices) != 16 or len(labels) != 16
            or set(labels.values()) != {"new", "repeat"}):
        raise ValueError("not the fixed sixteen-action comparison")
    roles = ARM_ROLES[arm]
    groups = []
    for s in roles["selection"]:
        for f in roles["fantasy"]:
            evaluated = {}
            for e in roles["evaluation"]:
                cell = f"{s}{f}{e}"
                record = _read(folder / f"{cell}.json")
                path_file = folder / f"{cell}_paired_paths.npz"
                if (record["cell"] != cell or record["allocation"] != arm
                        or record["response_prefix_calls"] != 159
                        or record["new_physical_calls"] != 0
                        or record["paired_paths_file"] != path_file.name
                        or record["action_indices_in_path_file_order"] != indices):
                    raise ValueError(f"saved cell metadata differs: {cell}")
                with np.load(path_file, allow_pickle=False) as payload:
                    path_indices = payload["action_indices"].tolist()
                    gains = payload["paired_gains"]
                if path_indices != indices or gains.shape != (16, PREFIXES[-1]):
                    raise ValueError(f"saved path order/shape differs: {cell}")
                original = {row["action_index"]: row for row in
                            record["independent_action_scores"]}
                if set(original) != set(indices):
                    raise ValueError(f"saved action scores differ: {cell}")
                if any(not np.isclose(gains[i].mean(), original[action]["paired_gain"],
                                      atol=1e-14, rtol=1e-12)
                       for i, action in enumerate(indices)):
                    raise ValueError(f"full-prefix mean differs: {cell}")
                prefixes = []
                for length in PREFIXES:
                    sample_paths = {action: gains[i, :length]
                                    for i, action in enumerate(indices)}
                    means = {action: float(samples.mean())
                             for action, samples in sample_paths.items()}
                    ranking = sorted(indices, key=lambda action: (-means[action], action))
                    best = {kind: min((action for action in indices
                                       if labels[action] == kind),
                                      key=lambda action: (-means[action], action))
                            for kind in ("new", "repeat")}
                    all_zero = all(value == 0. for value in means.values())
                    record_prefix = {
                        "evaluation_paths": length,
                        "ranking": ranking,
                        "ranked_means": [means[action] for action in ranking],
                        "scored_winner_type": labels[ranking[0]],
                        "policy_type": "new" if all_zero else labels[ranking[0]],
                        "all_zero_fallback": all_zero,
                        "best_new_minus_best_repeat": _contrast(
                            sample_paths, best["new"], best["repeat"]),
                    }
                    if arm == "A" and s == "S3" and f == "F0":
                        if 39 not in sample_paths or 0 not in sample_paths:
                            raise ValueError("fixed S3F0 contrast is absent")
                        record_prefix["fixed_new39_minus_repeat0"] = _contrast(
                            sample_paths, 39, 0)
                    prefixes.append(record_prefix)
                if (prefixes[-1]["policy_type"] != record["selected_type"]
                        or prefixes[-1]["all_zero_fallback"] !=
                           record["all_zero_paired_gain"]):
                    raise ValueError(f"full-prefix decision differs: {cell}")
                evaluated[e] = prefixes
            groups.append({"selection": s, "fantasy": f, **evaluated})
    return {"state": f"RZDT2/2026100413 {arm}/160",
            "cells_complete": len(groups)*2, "new_physical_calls": 0,
            "prefixes": list(PREFIXES), "groups": groups,
            "interpretation": (
                "Retrospective prefixes of fixed saved S/F policies. Pair MCSE "
                "is conditional on those policies and does not adjust for "
                "action selection or adaptive stopping.")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("A", "B"), default="A")
    parser.add_argument("--root", type=Path, default=OUTPUT_ROOT)
    args = parser.parse_args()
    print(json.dumps(analyze(args.root, args.arm), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
