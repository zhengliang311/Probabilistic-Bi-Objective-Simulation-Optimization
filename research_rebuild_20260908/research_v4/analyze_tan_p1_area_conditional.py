"""Analyze the completed selected-state P1/B versus P1/B+AREA continuation.

No analytic evaluator is reached until both policies have saved responses
through call 160. The old shared 128-response prefix is checked against its
source and counted separately from the 64 newly simulated learning responses.
"""

import argparse
import json
from pathlib import Path

from .analyze_tan_p1_area_pilot import analyze
from .run_tan_p1_area_conditional import (ACTION_STREAM, ARM,
                                          PHYSICAL_RESPONSE_STREAM, SOURCE_ARM,
                                          verify_first_step)


OUTPUT = ARM.parent / "analysis.json"


def analyze_conditional(arm=ARM):
    result = analyze(arm, expected_response_stream=PHYSICAL_RESPONSE_STREAM,
                     expected_action_stream=ACTION_STREAM,
                     expected_shared_source=SOURCE_ARM,
                     first_step_check=verify_first_step)
    baseline = result["policies"]["P1_B"]["actions"]
    area = result["policies"]["P1_B_AREA"]["actions"]
    result["experiment_scope"] = "selected previously opened all-zero state"
    result["conditioned_prior_physical_calls"] = 128
    result["new_learning_physical_calls"] = 64
    result["first_actions"] = {
        "P1_B": baseline[0]["design"], "P1_B_AREA": area[0]["design"]}
    result["identical_selected_design_learning_steps"] = sum(
        left["design"] == right["design"] for left, right in zip(baseline, area))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", type=Path, default=ARM)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    result = analyze_conditional(args.arm)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps({"new_learning_physical_calls":
                      result["new_learning_physical_calls"],
                      "AREA_minus_B_final_hv_ratio":
                      result["P1_B_AREA_minus_P1_B_final_hv_ratio"]}))


if __name__ == "__main__":
    main()
