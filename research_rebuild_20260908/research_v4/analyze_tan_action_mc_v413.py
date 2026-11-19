"""Read-only audit of the completed weighted-fantasy B/160 numerical cells."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.special import ndtr

from . import diagnose_tan_action_mc_v413 as run


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _close(actual, expected):
    return np.isclose(actual, expected, rtol=1e-12, atol=1e-14)


def _pair(paths, first, second):
    difference = paths[first] - paths[second]
    return {"first_action": first, "second_action": second,
            "difference": float(difference.mean()),
            "paired_mcse": float(np.std(difference, ddof=1) / np.sqrt(len(difference)))}


def _check_recorded_pair(row, paths, field):
    saved = row[field]
    first, second = saved["first_action"], saved["second_action"]
    if first not in paths or second not in paths:
        raise ValueError(f"{row['cell']}: unknown action in {field}")
    actual = _pair(paths, first, second)
    if (not _close(saved["difference"], actual["difference"])
            or not _close(saved["paired_mcse"], actual["paired_mcse"])):
        raise ValueError(f"{row['cell']}: {field} differs from saved paths")
    return actual


def _check_fantasies(folder):
    batches = {}
    for name in ("F4", "F5"):
        with np.load(folder / f"{name}_draws.npz", allow_pickle=False) as source:
            saved = {key: source[key] for key in source.files}
        expected = run.weighted_fantasy_draws(name)
        if set(saved) != set(expected) or any(
                not np.array_equal(saved[key], expected[key]) for key in expected):
            raise ValueError(f"{name}: raw fantasy arrays differ from fixed stream")
        strata, uniforms = saved["stratum_by_fantasy"], saved["risk_uniforms"]
        weights = saved["fantasy_weights"]
        if (saved["objective_normals"].shape != (16, 2)
                or len(uniforms) != 16 or np.count_nonzero(strata == 0) != 12
                or np.count_nonzero(strata == 1) != 4
                or not np.all((uniforms[strata == 0] >= 0.)
                               & (uniforms[strata == 0] < .95))
                or not np.all((uniforms[strata == 1] > .95)
                               & (uniforms[strata == 1] < 1.))
                or not np.allclose(ndtr(saved["risk_normals"]), uniforms,
                                   rtol=0., atol=1e-15)
                or not np.allclose(weights[strata == 0], .95/12)
                or not np.allclose(weights[strata == 1], .05/4)
                or not _close(weights.sum(), 1.)):
            raise ValueError(f"{name}: fantasy strata, quantiles or weights differ")
        batches[name] = saved
    if np.array_equal(batches["F4"]["risk_uniforms"],
                      batches["F5"]["risk_uniforms"]):
        raise ValueError("F4 and F5 use the same constraint fantasy array")
    return batches


def _check_selection(row, weights, indices):
    selection = row["selection"]
    if (selection["fantasy_weights"] != weights.tolist()
            or selection["fantasy_outer_standard_error"] is not None
            or len(selection["actions"]) != 16
            or [action["action_index"] for action in selection["actions"]] != indices):
        raise ValueError(f"{row['cell']}: selection weights or action order differ")
    baseline = set(selection["baseline_indices"])
    replacements = 0
    counts = np.zeros(16, dtype=int)
    for action in selection["actions"]:
        fields = ("selected_indices", "greedy_indices", "posterior_utilities",
                  "incumbent_posterior_utilities", "greedy_utilities",
                  "used_incumbent", "fantasy_objective_observations",
                  "fantasy_g_observations")
        if any(len(action[field]) != 16 for field in fields):
            raise ValueError(f"{row['cell']}: selection fantasy length differs")
        posterior = np.asarray(action["posterior_utilities"])
        incumbent = np.asarray(action["incumbent_posterior_utilities"])
        if (not _close(action["kg"], weights @ posterior - selection["baseline_utility"])
                or not _close(action["paired_gain"], weights @ (posterior-incumbent))):
            raise ValueError(f"{row['cell']}: selection weighted score differs")
        for j, replaced in enumerate(action["used_incumbent"]):
            if replaced:
                replacements += 1
                if (set(action["selected_indices"][j]) != baseline
                        or not _close(posterior[j], incumbent[j])):
                    raise ValueError(f"{row['cell']}: incumbent replacement differs")
            elif (action["selected_indices"][j] != action["greedy_indices"][j]
                  or not _close(posterior[j], action["greedy_utilities"][j])):
                raise ValueError(f"{row['cell']}: greedy fantasy record differs")
            counts[j] += set(action["selected_indices"][j]) != baseline
    recorded = row["nonbaseline_by_fantasy"]
    if (selection["incumbent_replacements"] != replacements
            or recorded["nonbaseline_action_count_by_fantasy"] != counts.tolist()
            or recorded["nonbaseline_action_fantasy_slots"] != int(counts.sum())
            or recorded["nonbaseline_fantasy_indices"] != np.flatnonzero(counts).tolist()):
        raise ValueError(f"{row['cell']}: fantasy slot counts differ")
    return counts


def analyze(root=run.OUTPUT_ROOT, source_root=run.prior.SOURCE_ROOT):
    folder = Path(root) / "B"
    state = run.v412._fixed_state(source_root, "B")
    fixed = _read(folder / "fixed_state.json")
    actions = state["original"]["actions"]
    indices = state["parameters"]["action_indices"].tolist()
    settings = {"selection_paths": 512, "fantasies": 16,
                "evaluation_paths": 8192, "terminal": state["terminal"]}
    if (fixed["problem"] != run.prior.PROBLEM
            or fixed["geometry_seed"] != run.prior.GEOMETRY_SEED
            or fixed["allocation"] != "B" or fixed["call"] != 160
            or fixed["response_prefix_calls"] != 159
            or fixed["new_physical_calls"] != 0
            or fixed["candidate_pool"] != state["pool"]
            or fixed["actions"] != actions
            or fixed["numerical_settings"] != settings
            or len(indices) != 16 or len(set(indices)) != 16
            or [action["action_index"] for action in actions] != indices
            or sum(action["type"] == "new" for action in actions) != 8
            or sum(action["type"] == "repeat" for action in actions) != 8):
        raise ValueError("fixed B/160 prefix or sixteen actions differ")
    batches = _check_fantasies(folder)
    saved, report = {}, []
    for s in ("S0", "S1"):
        for f in ("F4", "F5"):
            strata = batches[f]["stratum_by_fantasy"]
            weights = batches[f]["fantasy_weights"]
            for e in ("E0", "E1"):
                cell = f"{s}{f}{e}"
                row = _read(folder / f"{cell}.json")
                path = folder / f"{cell}_paired_paths.npz"
                roles = {name: run.ALL_ROLE_STREAMS[name] for name in (s, f, e)}
                if (row["cell"] != cell or row["allocation"] != "B"
                        or row["response_prefix_calls"] != 159
                        or row["new_physical_calls"] != 0
                        or row["role_streams"] != roles
                        or row["numerical_settings"] != settings
                        or row["action_indices_in_path_file_order"] != indices
                        or row["paired_paths_file"] != path.name
                        or row["fantasy_stratum_by_index"] != strata.tolist()
                        or row["fantasy_weights"] != weights.tolist()
                        or "conditional on this weighted fantasy batch" not in
                           row["independent_standard_error_scope"]):
                    raise ValueError(f"{cell}: cell metadata or role weights differ")
                counts = _check_selection(row, weights, indices)
                with np.load(path, allow_pickle=False) as source:
                    path_indices = source["action_indices"].tolist()
                    gains = source["paired_gains"]
                if path_indices != indices or gains.shape != (16, 8192):
                    raise ValueError(f"{cell}: paired path order or shape differs")
                paths = dict(zip(indices, gains))
                scores = row["independent_action_scores"]
                if (len(scores) != 16
                        or {action["action_index"] for action in scores} != set(indices)):
                    raise ValueError(f"{cell}: independent action list differs")
                for action in scores:
                    samples = paths[action["action_index"]]
                    se = float(np.std(samples, ddof=1)/np.sqrt(len(samples)))
                    if (not _close(action["paired_gain"], samples.mean())
                            or not _close(action["paired_gain_standard_error"], se)
                            or action["n_saved_fantasies"] != 16):
                        raise ValueError(f"{cell}: independent action score differs")
                ranked = sorted(scores, key=lambda action:
                                (-action["paired_gain"], action["action_index"]))
                top, second = ranked[:2]
                gap = _pair(paths, top["action_index"], second["action_index"])
                if not _close(row["top_gap_paired_mcse"], gap["paired_mcse"]):
                    raise ValueError(f"{cell}: top-two paired MCSE differs")
                _check_recorded_pair(row, paths, "fixed_first_new_minus_first_repeat")
                _check_recorded_pair(row, paths, "posthoc_best_new_minus_best_repeat")
                all_zero = all(action["paired_gain"] == 0. for action in scores)
                if (row["all_zero_paired_gain"] != all_zero
                        or row["selected_design"] != state["pool"][row["selected_pool_index"]]
                        or row["selected_type"] != (
                            "repeat" if tuple(row["selected_design"]) in state["observed_designs"]
                            else "new")
                        or (not row["acquisition"]["fallback_triggered"]
                            and row["selected_pool_index"] != top["action_index"])):
                    raise ValueError(f"{cell}: final action or all-zero record differs")
                report.append({"cell": cell, "selected_type": row["selected_type"],
                               "selected_action": row["selected_pool_index"],
                               "all_zero": all_zero,
                               "fallback": bool(row["acquisition"]["fallback_triggered"]),
                               "nonbaseline_slots": int(counts.sum()),
                               "body_slots": int(counts[strata == 0].sum()),
                               "tail_slots": int(counts[strata == 1].sum()),
                               "top_action": top["action_index"], "top_type": top["type"],
                               "second_action": second["action_index"],
                               "second_type": second["type"],
                               "top_gap": gap["difference"],
                               "top_gap_paired_mcse": gap["paired_mcse"],
                               "seconds": row["seconds"]})
                saved[cell] = row
    for s in ("S0", "S1"):
        for f in ("F4", "F5"):
            if saved[f"{s}{f}E0"]["selection"] != saved[f"{s}{f}E1"]["selection"]:
                raise ValueError(f"{s}{f}: E changed fixed selection")
    for s in ("S0", "S1"):
        for e in ("E0", "E1"):
            left, right = (saved[f"{s}{f}{e}"] for f in ("F4", "F5"))
            for field in ("baseline_indices", "baseline_utility", "validation_cutoff"):
                if left["selection"][field] != right["selection"][field]:
                    raise ValueError(f"{s}{e}: F changed S-only baseline")
            if left["independent_baseline_utility"] != right["independent_baseline_utility"]:
                raise ValueError(f"{s}{e}: F changed fixed S/E baseline")
    for f in ("F4", "F5"):
        for e in ("E0", "E1"):
            first, second = (saved[f"{s}{f}{e}"]["selection"] for s in ("S0", "S1"))
            for a, b in zip(first["actions"], second["actions"]):
                if (a["action_index"] != b["action_index"]
                        or a["fantasy_objective_observations"] !=
                           b["fantasy_objective_observations"]
                        or a["fantasy_g_observations"] != b["fantasy_g_observations"]):
                    raise ValueError(f"{f}{e}: S changed F-only fantasy observations")
    by_cell = {row["cell"]: row for row in report}
    groups = [{"selection": s, "fantasy": f,
               "E0": by_cell[f"{s}{f}E0"], "E1": by_cell[f"{s}{f}E1"]}
              for s in ("S0", "S1") for f in ("F4", "F5")]
    return {"state": "RZDT2/2026100413 B/160", "cells_complete": 8,
            "new_physical_calls": 0, "fantasy_arrays_checked": ["F4", "F5"],
            "groups": groups,
            "interpretation": "Paired MCSE is conditional on fixed S/F and excludes action-selection and fantasy uncertainty."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=run.OUTPUT_ROOT)
    parser.add_argument("--source-root", type=Path, default=run.prior.SOURCE_ROOT)
    args = parser.parse_args()
    print(json.dumps(analyze(args.root, args.source_root), ensure_ascii=False))


if __name__ == "__main__":
    main()
