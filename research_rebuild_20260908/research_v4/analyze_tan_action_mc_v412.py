"""Read-only numerical audit of one completed v4.12 A or B state.

Prints compact JSON; neither simulator nor analytic benchmark truth is used.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from . import diagnose_tan_action_mc_v412 as run


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _pair(paths, first, second):
    difference = paths[first] - paths[second]
    return {"first_action": first, "second_action": second,
            "difference": float(difference.mean()),
            "paired_mcse": float(np.std(difference, ddof=1) / np.sqrt(len(difference)))}


def _same(left, right):
    return set(left) == set(right) and all(
        np.array_equal(left[key], right[key]) for key in left)


def _check_role_files(folder, state, arm):
    roles = run.ARM_ROLES[arm]
    names = roles["fantasy"] if arm == "B" else roles["selection"]
    for name in names:
        with np.load(folder / f"{name}_draws.npz", allow_pickle=False) as file:
            saved = {key: file[key] for key in file.files}
        expected = (run.stratified_fantasy_draws(arm, name)
                    if arm == "B" else
                    run.selection_draws(state["parameters"], arm, name))
        if not _same(saved, expected):
            raise ValueError(f"saved role arrays differ from predetermined draw: {name}")
        if arm == "B":
            strata = saved["stratum_index_by_fantasy"]
            if (not np.array_equal(np.sort(strata), np.arange(64))
                    or not np.array_equal(np.floor(64*saved["risk_uniforms"]), strata)
                    or not np.allclose(ndtr(saved["risk_normals"]),
                                       saved["risk_uniforms"], rtol=0., atol=1e-15)):
                raise ValueError(f"constraint normal strata differ: {name}")
        elif (saved["base_objectives"].shape[0] != 1024
              or saved["base_risk"].shape[0] != 1024):
            raise ValueError(f"selection path count differs: {name}")


def analyze(root=run.OUTPUT_ROOT, arm="B", source_root=run.prior.SOURCE_ROOT):
    if arm not in run.ARM_ROLES:
        raise ValueError("arm must be B or A")
    roles = run.ARM_ROLES[arm]
    folder = Path(root) / arm
    state = run._fixed_state(source_root, arm)
    fixed = _read(folder / "fixed_state.json")
    indices = state["parameters"]["action_indices"].tolist()
    settings = {"selection_paths": roles["selection_paths"],
                "fantasies": roles["fantasies"],
                "evaluation_paths": run.EVALUATION_PATHS,
                "terminal": state["terminal"]}
    if (fixed["problem"] != run.prior.PROBLEM
            or fixed["geometry_seed"] != run.prior.GEOMETRY_SEED
            or fixed["allocation"] != arm or fixed["call"] != run.prior.CALL
            or fixed["response_prefix_calls"] != run.prior.CALL-1
            or fixed["new_physical_calls"] != 0
            or fixed["candidate_pool"] != state["pool"]
            or fixed["actions"] != state["original"]["actions"]
            or fixed["numerical_settings"] != settings):
        raise ValueError("fixed state differs from saved pre-response state")
    _check_role_files(folder, state, arm)
    cells, report = {}, []
    for s in roles["selection"]:
        for f in roles["fantasy"]:
            for e in roles["evaluation"]:
                cell = f"{s}{f}{e}"
                row = _read(folder / f"{cell}.json")
                path = folder / f"{cell}_paired_paths.npz"
                expected_streams = {name: run.ALL_ROLE_STREAMS[name]
                                    for name in (s, f, e)}
                if (row["cell"] != cell or row["allocation"] != arm
                        or row["response_prefix_calls"] != run.prior.CALL-1
                        or row["new_physical_calls"] != 0
                        or row["role_streams"] != expected_streams
                        or row["numerical_settings"] != settings
                        or row["action_indices_in_path_file_order"] != indices
                        or row["paired_paths_file"] != path.name):
                    raise ValueError(f"cell metadata differs: {cell}")
                with np.load(path, allow_pickle=False) as file:
                    saved_indices = file["action_indices"].tolist()
                    gains = file["paired_gains"]
                if saved_indices != indices or gains.shape != (16, run.EVALUATION_PATHS):
                    raise ValueError(f"action path array differs: {cell}")
                paths = dict(zip(indices, gains))
                scores = row["independent_action_scores"]
                if len(scores) != 16 or {a["action_index"] for a in scores} != set(indices):
                    raise ValueError(f"action scores differ: {cell}")
                for action in scores:
                    samples = paths[action["action_index"]]
                    mean = float(samples.mean())
                    se = float(np.std(samples, ddof=1) / np.sqrt(len(samples)))
                    if (not np.isclose(mean, action["paired_gain"], rtol=1e-12, atol=1e-14)
                            or not np.isclose(se, action["paired_gain_standard_error"],
                                              rtol=1e-12, atol=1e-14)):
                        raise ValueError(f"action score and paths differ: {cell}")
                ranked = sorted(scores, key=lambda a: (-a["paired_gain"], a["action_index"]))
                top, runner_up = ranked[:2]
                gap = _pair(paths, top["action_index"], runner_up["action_index"])
                if not np.isclose(gap["paired_mcse"], row["top_gap_paired_mcse"],
                                  rtol=1e-12, atol=1e-14):
                    raise ValueError(f"top pair MCSE differs: {cell}")
                selection = row["selection"]
                baseline = set(selection["baseline_indices"])
                counts = [sum(set(action["selected_indices"][k]) != baseline
                              for action in selection["actions"])
                          for k in range(roles["fantasies"])]
                recorded = row["nonbaseline_by_fantasy"]
                if (counts != recorded["nonbaseline_action_count_by_fantasy"]
                        or sum(counts) != recorded["nonbaseline_action_fantasy_slots"]
                        or [k for k, n in enumerate(counts) if n] !=
                           recorded["nonbaseline_fantasy_indices"]):
                    raise ValueError(f"nonbaseline fantasy record differs: {cell}")
                if (all(a["paired_gain"] == 0. for a in scores)
                        != row["all_zero_paired_gain"]):
                    raise ValueError(f"all-zero flag differs: {cell}")
                if state["pool"][row["selected_pool_index"]] != row["selected_design"]:
                    raise ValueError(f"selected pool index differs: {cell}")
                report.append({
                    "cell": cell,
                    "selected_design": row["selected_design"],
                    "selected_type": row["selected_type"],
                    "all_zero": row["all_zero_paired_gain"],
                    "fallback": bool(row["acquisition"]["fallback_triggered"]),
                    "nonbaseline_slots": sum(counts),
                    "nonbaseline_fantasies": len([n for n in counts if n]),
                    "top_action": top["action_index"],
                    "top_type": top["type"],
                    "runner_up_action": runner_up["action_index"],
                    "runner_up_type": runner_up["type"],
                    "top_gap": gap["difference"],
                    "top_gap_paired_mcse": gap["paired_mcse"],
                })
                cells[cell] = row
    for s in roles["selection"]:
        for f in roles["fantasy"]:
            if cells[f"{s}{f}E0"]["selection"] != cells[f"{s}{f}E1"]["selection"]:
                raise ValueError(f"E changed fixed-S/F selection: {s}{f}")
    for s in roles["selection"]:
        for e in roles["evaluation"]:
            left, right = (cells[f"{s}{f}{e}"] for f in roles["fantasy"])
            for key in ("baseline_indices", "baseline_utility", "validation_cutoff"):
                if left["selection"][key] != right["selection"][key]:
                    raise ValueError(f"F changed S-only baseline: {s}{e}")
            if left["independent_baseline_utility"] != right["independent_baseline_utility"]:
                raise ValueError(f"F changed fixed-S/E evaluation baseline: {s}{e}")
    for f in roles["fantasy"]:
        for e in roles["evaluation"]:
            left, right = (cells[f"{s}{f}{e}"]["selection"] for s in roles["selection"])
            for a, b in zip(left["actions"], right["actions"]):
                if (a["action_index"] != b["action_index"]
                        or a["fantasy_objective_observations"] !=
                           b["fantasy_objective_observations"]
                        or a["fantasy_g_observations"] != b["fantasy_g_observations"]):
                    raise ValueError(f"S changed F-only fantasy observations: {f}{e}")
    groups = [{"selection": s, "fantasy": f,
               "E0": next(r for r in report if r["cell"] == f"{s}{f}E0"),
               "E1": next(r for r in report if r["cell"] == f"{s}{f}E1")}
              for s in roles["selection"] for f in roles["fantasy"]]
    return {"state": f"RZDT2/2026100413 {arm}/160",
            "cells_complete": len(report), "new_physical_calls": 0,
            "new_role_arrays_checked": list(
                roles["fantasy"] if arm == "B" else roles["selection"]),
            "groups": groups,
            "interpretation": "Conditional numerical diagnostic; paired MCSE excludes S/F randomness and action-selection uncertainty."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=("B", "A"), default="B")
    parser.add_argument("--root", type=Path, default=run.OUTPUT_ROOT)
    parser.add_argument("--source-root", type=Path, default=run.prior.SOURCE_ROOT)
    args = parser.parse_args()
    print(json.dumps(analyze(args.root, args.arm, args.source_root),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
