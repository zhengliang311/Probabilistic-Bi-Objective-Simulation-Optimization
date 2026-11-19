"""Development replay of a direct G q95 on saved Tan stress responses.

At each first visit after the 128-response initialization, fit on every
strictly preceding raw G response. B, G0, G1, and empirical-tail predictions
are reused from their saved pre-response records. Evaluator truth is attached
only after all direct predictions have been fixed. No simulator is called.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .analyze_tan_stress_prequential import _read_stress_arm
from .direct_g_quantile import fit_direct_g_quantile_95
from .fixed_search import write_json


ROOT = Path("outputs/tan_stress_tail_fresh_20260928")
MODELS = {
    "B": ("event_probit_posterior_feasibility", None),
    "G0": ("continuous_g_posterior_feasibility", None),
    "G1": ("heteroscedastic_posterior_feasibility", "g1_quantile_95"),
    "tail": (None, "tail_quantile_95"),
    "direct": (None, "direct_quantile_95"),
}


def replay_direct_predictions(saved_records, rows, domain, *, penalty=0.001):
    """Use saved call/design positions and only earlier physical G responses.

    No ``g``, event, or evaluator field from a saved prediction record is read.
    Outcomes at or after a prediction's call are absent from its fit.
    """
    designs = [design for design, _, _ in rows]
    x = np.asarray([domain.normalize(design) for design in designs])
    g = np.asarray([value for _, value, _ in rows])
    predictions = []
    for saved in saved_records:
        call = int(saved["call"])
        if not 129 <= call <= len(rows):
            raise ValueError("first-visit call is outside the post-initialization responses")
        prefix = call - 1
        model = fit_direct_g_quantile_95(
            x[:prefix], designs[:prefix], g[:prefix], penalty=penalty)
        query = np.asarray([domain.normalize(saved["design"])])
        predictions.append({
            "call": call,
            "design": list(saved["design"]),
            "direct_quantile_95": float(model.predict(query)["quantile_95"][0]),
            "training_responses": model.diagnostics["training_responses"],
            "training_above_fitted_quantile":
                model.diagnostics["observed_above_fitted_quantile"],
        })
    return predictions


def _summarize(records):
    if not records:
        return None
    g = np.asarray([row["g"] for row in records])
    true_safe = np.asarray([row["true_chance_feasible"] for row in records])
    true_risk = np.asarray([row["true_violation_probability"] for row in records])
    true_q = np.asarray([row["true_quantile_95"] for row in records])
    results = {}
    for name, (feasibility_key, quantile_key) in MODELS.items():
        if feasibility_key is None:
            quantiles = np.asarray([row["predictions"][quantile_key] for row in records])
            selected = quantiles <= 0
        else:
            selected = np.asarray([
                row["predictions"][feasibility_key] >= 0.5 for row in records])
        scores = {
            "predicted_safe": int(selected.sum()),
            "false_safe": int(np.count_nonzero(selected & ~true_safe)),
            "severe_false_safe": int(np.count_nonzero(selected & (true_risk > .10))),
            "true_safe_covered": int(np.count_nonzero(selected & true_safe)),
            "quantile_95_mae": None,
            "pinball_95_loss": None,
        }
        if quantile_key is not None:
            if feasibility_key is not None:
                quantiles = np.asarray([row["predictions"][quantile_key] for row in records])
            residual = g - quantiles
            scores["quantile_95_mae"] = float(np.mean(np.abs(quantiles - true_q)))
            scores["pinball_95_loss"] = float(np.mean(np.where(
                residual >= 0, .95 * residual, -.05 * residual)))
        results[name] = scores
    return {"first_visits": len(records), "true_safe": int(true_safe.sum()),
            "true_unsafe": int((~true_safe).sum()), "models": results}


def analyze_arm(path, tail_arm, *, penalty=0.001):
    path = Path(path)
    saved = json.loads(path.read_text(encoding="utf-8"))
    benchmark, protocol, rows = _read_stress_arm(saved["source"])
    key = (saved["problem"], saved["seed"], saved["regime"])
    if (key != (protocol["problem"], protocol["seed"], protocol["regime"])
            or key != (tail_arm["problem"], tail_arm["seed"], tail_arm["regime"])
            or Path(tail_arm["source"]).resolve() != path.resolve()
            or saved["first_visit_tests"] != len(saved["predictions"])
            or len(saved["predictions"]) != len(tail_arm["predictions"])):
        raise ValueError("saved response, baseline, and tail arms do not match")

    direct = replay_direct_predictions(saved["predictions"], rows, benchmark.domain,
                                       penalty=penalty)

    # Alignment and evaluator fields are read only after every direct prediction.
    seen = {design for design, _, _ in rows[:128]}
    first_visits = []
    for call in range(129, len(rows) + 1):
        design = rows[call - 1][0]
        if design not in seen:
            first_visits.append(call)
        seen.add(design)
    if [item["call"] for item in direct] != first_visits:
        raise ValueError("saved records are not precisely the first-visit schedule")

    records = []
    for model_record, base_record, tail_record in zip(
            direct, saved["predictions"], tail_arm["predictions"]):
        call = model_record["call"]
        design, g, event = rows[call - 1]
        if (tuple(model_record["design"]) != design
                or tail_record["call"] != call
                or tail_record["design"] != model_record["design"]
                or base_record["g"] != g or tail_record["g"] != g
                or base_record["event"] != event or tail_record["event"] != event
                or any(tail_record["predictions"].get(name) != value
                       for name, value in base_record["predictions"].items())):
            raise ValueError("saved baseline and empirical-tail predictions are misaligned")
        predictions = {name: tail_record["predictions"][name] for name in (
            "event_probit_posterior_feasibility",
            "continuous_g_posterior_feasibility",
            "heteroscedastic_posterior_feasibility",
            "g1_quantile_95", "tail_quantile_95")}
        predictions["direct_quantile_95"] = model_record["direct_quantile_95"]
        records.append({
            "call": call, "design": list(design), "g": g, "event": event,
            "true_violation_probability": tail_record["true_violation_probability"],
            "true_chance_feasible": tail_record["true_chance_feasible"],
            "true_quantile_95": tail_record["true_quantile_95"],
            "predictions": predictions,
            "direct_training_responses": model_record["training_responses"],
            "direct_training_above_fitted_quantile":
                model_record["training_above_fitted_quantile"],
        })
    return {"problem": key[0], "seed": key[1], "regime": key[2],
            "source": str(path), "response_source": saved["source"],
            "source_physical_responses": len(rows), "new_physical_responses": 0,
            "summary": _summarize(records), "predictions": records}


def analyze_panel(paths, tail_panel_path=ROOT / "tail_panel.json", *, penalty=0.001):
    tail_panel = json.loads(Path(tail_panel_path).read_text(encoding="utf-8"))
    by_key = {(arm["problem"], arm["seed"], arm["regime"]): arm
              for arm in tail_panel["arms"]}
    arms = []
    for path in paths:
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
        key = (saved["problem"], saved["seed"], saved["regime"])
        arms.append(analyze_arm(path, by_key[key], penalty=penalty))
    if not arms or len({(a["problem"], a["seed"], a["regime"]) for a in arms}) != len(arms):
        raise ValueError("at least one distinct saved arm is required")
    groups = {"all": []}
    for arm in arms:
        for key in ("all", arm["regime"], arm["problem"],
                    arm["regime"] + ":" + arm["problem"]):
            groups.setdefault(key, []).extend(arm["predictions"])
    return {"purpose": "opened-panel development replay; no independent confirmation",
            "model": "direct pinball-95 Tan-feature quantile with L1 slope penalty",
            "penalty": penalty, "parameter_uncertainty": "not_estimated",
            "new_physical_responses": 0,
            "source_physical_responses": sum(a["source_physical_responses"] for a in arms),
            "summary": {key: _summarize(value) for key, value in groups.items()},
            "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="*", type=Path)
    parser.add_argument("--tail-panel", type=Path, default=ROOT / "tail_panel.json")
    parser.add_argument("--output", type=Path, default=ROOT / "direct_quantile_replay.json")
    parser.add_argument("--penalty", type=float, default=0.001)
    args = parser.parse_args()
    inputs = args.inputs or sorted((ROOT / "predictions").glob("*.json"))
    if args.output.exists():
        raise FileExistsError(args.output)
    result = analyze_panel(inputs, args.tail_panel, penalty=args.penalty)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "arms": len(result["arms"]),
                      "first_visits": result["summary"]["all"]["first_visits"],
                      "new_physical_responses": 0}, ensure_ascii=False))


if __name__ == "__main__":
    main()
