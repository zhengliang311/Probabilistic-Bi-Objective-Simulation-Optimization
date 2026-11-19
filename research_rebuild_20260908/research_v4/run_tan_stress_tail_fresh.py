"""Fixed fresh-response Tan tail comparison, with a resumable 136-call pilot.

Run from the research_rebuild_20260908 directory. The pilot, completion and
analysis stages use separate commands so the pilot can be inspected first.
"""

import argparse
import json
from pathlib import Path

from .analyze_tan_stress_tail_replay import analyze_panel
from .analyze_tan_stress_variance_fresh import analyze_arm
from .fixed_search import write_json
from .run_tan_stress_fixed_sequences import run


MANIFEST = Path("reviews/tan_risk_aware_action_manifest_20260927.json")
ROOT = Path("outputs/tan_stress_tail_fresh_20260928")
REGIMES = ("heteroscedastic_gaussian", "heteroscedastic_skew")
RESPONSE_STREAM = 20260928


def arms():
    pairs = json.loads(MANIFEST.read_text(encoding="utf-8"))["pairs"]
    return [(row["problem"], row["seed"], regime)
            for row in pairs for regime in REGIMES]


def arm_dir(problem, seed, regime):
    return ROOT / "arms" / f"{problem}_{seed}_{regime}"


def prediction_path(problem, seed, regime):
    return ROOT / "predictions" / f"{problem}_{seed}_{regime}.json"


def _run_arm(problem, seed, regime, stop):
    summary = run(MANIFEST, arm_dir(problem, seed, regime), problem, seed, regime,
                  stop=stop, source_rule="feasible", response_stream=RESPONSE_STREAM)
    if (summary["completed"] != stop or summary["response_stream"] != RESPONSE_STREAM
            or summary["source_rule"] != "feasible"):
        raise RuntimeError("fresh response arm did not reach its requested stop")
    return summary


def pilot():
    problem, seed, regime = arms()[0]
    return _run_arm(problem, seed, regime, 136)


def complete():
    summaries = [_run_arm(problem, seed, regime, 257)
                 for problem, seed, regime in arms()]
    return {"arms": len(summaries), "completed_physical_responses": sum(
        row["completed"] for row in summaries), "response_stream": RESPONSE_STREAM}


def analyze():
    paths = []
    for problem, seed, regime in arms():
        source = arm_dir(problem, seed, regime)
        summary = json.loads((source / "summary.json").read_text(encoding="utf-8"))
        if (summary["completed"] != 257 or summary["response_stream"] != RESPONSE_STREAM
                or summary["source_rule"] != "feasible"):
            raise ValueError("analysis requires all 257 new responses in each arm")
        path = prediction_path(problem, seed, regime)
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            write_json(path, analyze_arm(source))
        paths.append(path)
    result = analyze_panel(paths)
    result["purpose"] = "fresh independent-response fixed-sequence prospective prediction"
    result["source_physical_responses"] = 12 * 257
    target = ROOT / "tail_panel.json"
    if target.exists():
        raise FileExistsError(target)
    write_json(target, result)
    return {"output": str(target), "arms": len(result["arms"]),
            "first_visits": result["summary"]["all"]["first_visits"],
            "source_physical_responses": result["source_physical_responses"],
            "new_physical_responses_in_analysis": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("pilot", "complete", "analyze"))
    args = parser.parse_args()
    print(json.dumps(globals()[args.stage](), ensure_ascii=False))


if __name__ == "__main__":
    main()
