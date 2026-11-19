"""Score frozen G0/G1 terminal recommendations after all G1 sets are saved."""

import argparse
import json
from pathlib import Path

from .analyze_tan_v418_prospective import (
    CHECKPOINTS, OUTPUT_ROOT as SOURCE, PROBLEM_CODES, _checkpoint_score,
    _hv, _preflight, _read, _recommendation, _risk_score)
from .tan_stress_benchmarks import TanStressBenchmark
from .tan_v419_g1_terminal import OUTPUT


def _frozen_pairs(source, output):
    """Verify every source and G1 prefix before analytic truth is constructed."""
    source, output = Path(source), Path(output)
    blocks = _preflight(source)
    complete = _read(output / "prediction_completion.json")
    if (complete["recommendations"] != 18 or complete["new_physical_calls"] != 0
            or complete["actual_independent_terminal_validation_calls"] != 0
            or complete["risk_model"] != "G1_design_dependent_variance"
            or complete["source"] != str(source)):
        raise ValueError("G1 recommendations were not completely frozen")
    pairs = []
    for block in blocks:
        problem, seed = block["problem"], block["geometry_seed"]
        for checkpoint in CHECKPOINTS:
            original = block["recommendations"][checkpoint]
            candidate = _read(output / f"{problem}_{seed}" /
                              f"recommendation_{checkpoint}.json")
            _recommendation(candidate, rows=original["response_prefix"],
                            problem=problem, seed=seed, checkpoint=checkpoint,
                            reference=block["protocol"]["reference"])
            if (candidate["risk_model"] != "G1_design_dependent_variance"
                    or candidate["source_action_model"] != "G0"
                    or candidate["problem_code"] != PROBLEM_CODES[problem]):
                raise ValueError(f"{problem}/{seed}/{checkpoint}: unexpected G1 record")
            pairs.append((block, checkpoint, original, candidate))
    if len(pairs) != 18:
        raise ValueError("expected six blocks and three checkpoints")
    return pairs


def analyze(source=SOURCE, output=OUTPUT):
    pairs = _frozen_pairs(source, output)
    groups = {}
    for block, checkpoint, original, candidate in pairs:
        problem, seed = block["problem"], block["geometry_seed"]
        key = (problem, seed)
        if key not in groups:
            benchmark = TanStressBenchmark(problem, "heteroscedastic_gaussian")
            reference = block["protocol"]["reference"]
            front_hv = _hv(benchmark.reference_designs(), benchmark, reference)
            groups[key] = {"benchmark": benchmark, "reference": reference,
                           "front_hv": front_hv, "checkpoints": {},
                           "risk_panel_192": None}
        group = groups[key]
        reference, benchmark, front_hv = (group["reference"], group["benchmark"],
                                          group["front_hv"])
        rows = original["response_prefix"]
        g0 = _checkpoint_score(original, rows, benchmark, reference, front_hv)
        g1 = _checkpoint_score(candidate, rows, benchmark, reference, front_hv)
        group["checkpoints"][str(checkpoint)] = {
            "G0": g0, "G1": g1,
            "G1_minus_G0_expected_retained_hv_ratio":
                g1["recommended_expected_true_feasible_hv_ratio_after_validation"]
                - g0["recommended_expected_true_feasible_hv_ratio_after_validation"]}
        if checkpoint == 192:
            points = block["shadows"][192]["points"]
            axis_len = len(block["axis"])
            group["risk_panel_192"] = {
                "axis_unvisited": _risk_score(
                    [point for point in points[:axis_len] if not point["visited"]],
                    benchmark),
                "fixed_panel_all": _risk_score(points[axis_len:], benchmark),
                "fixed_panel_unvisited": _risk_score(
                    [point for point in points[axis_len:] if not point["visited"]],
                    benchmark)}
    blocks = [{"problem": problem, "geometry_seed": seed,
               "analytic_true_feasible_front_hv": value["front_hv"],
               "checkpoints": value["checkpoints"],
               "risk_panel_192": value["risk_panel_192"]}
              for (problem, seed), value in groups.items()]
    return {"source_physical_calls": 1152, "new_physical_calls": 0,
            "actual_independent_terminal_validation_calls": 0,
            "analytic_binomial_validation_replications_per_design": 512,
            "comparison": "same frozen G0 trajectory and visited set; G1 terminal risk only",
            "blocks": blocks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = analyze(args.source, args.output)
    path = args.output / "analysis.json"
    with path.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps({"blocks": len(result["blocks"]),
                      "new_physical_calls": result["new_physical_calls"],
                      "G1_minus_G0_at_192": [round(
                          block["checkpoints"]["192"][
                              "G1_minus_G0_expected_retained_hv_ratio"], 4)
                          for block in result["blocks"]]}))


if __name__ == "__main__":
    main()
