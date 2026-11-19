"""Response-only risk-model holdouts on the fixed 12-arm Tan learning panel.

The diagnostic reads event logs and public domain levels. It never imports a
benchmark simulator or analytic truth. Both models receive identical grouped
binomial training counts and are scored on the same held-out event indicators.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from .discrete import DiscreteDomain
from .fixed_search import write_json
from .risk_model import fit_risk


PROBLEMS = ("RZDT1", "RZDT2", "RZDT5")
SEEDS = (2026092701, 2026092702)
RULES = ("baseline", "coordinate")
GROUPED_HOLDOUT_FRACTION = .2
CALIBRATION_EDGES = (0., .01, .025, .05, .1, .2, .4, 1.)


def _read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _arm_data(source, problem, seed, rule):
    protocol = _read(source / "protocol.json")
    summary = _read(source / "summary.json")
    if (summary["completed"] != 257 or summary["validation_calls"] != 0
            or summary["status"] != "paused_learning"):
        raise ValueError(f"{source}: expected the fixed 257-response learning arm")
    if (protocol["seed"] != seed
            or protocol["metadata"].get("problem") != problem
            or protocol["config"]["candidate_rule"] !=
            ("coordinate" if rule == "coordinate" else "baseline")
            or protocol["config"]["shortlist_rule"] !=
            ("terminal_support" if rule == "coordinate" else "baseline")):
        raise ValueError(f"{source}: protocol does not match the panel arm")
    domain = DiscreteDomain(tuple(tuple(axis) for axis in protocol["domain_levels"]))
    rows = []
    with (source / "events.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            entry = json.loads(line)
            if entry["event"] == "responses":
                design = domain.validate_design(entry["design"])
                for y1, y2, g in entry["values"]:
                    rows.append((design, (float(y1), float(y2)), int(g > 0)))
    if len(rows) != 257:
        raise ValueError(f"{source}: expected exactly 257 logged vector responses")
    return domain, rows


def _split(rows, mode, *, random_seed):
    """Return event indices; prospective tests use one first response per new design."""
    designs = [row[0] for row in rows]
    if mode == "grouped":
        unique = list(dict.fromkeys(designs))
        count = max(1, round(len(unique) * GROUPED_HOLDOUT_FRACTION))
        rng = np.random.default_rng(random_seed)
        heldout = {unique[int(i)] for i in rng.permutation(len(unique))[:count]}
        train = [i for i, design in enumerate(designs) if design not in heldout]
        test = [i for i, design in enumerate(designs) if design in heldout]
    elif mode in ("prospective_128", "prospective_192"):
        cutoff, end = (128, 192) if mode == "prospective_128" else (192, 257)
        seen = set(designs[:cutoff])
        train = list(range(cutoff))
        test = []
        for i in range(cutoff, end):
            if designs[i] not in seen:
                test.append(i)
                seen.add(designs[i])
    else:
        raise ValueError("unknown holdout mode")
    if not train or not test or {designs[i] for i in train} & {designs[i] for i in test}:
        raise ValueError("holdout lacks training/test events or leaks a design")
    return train, test


def _aggregate(rows, indices, domain):
    grouped = {}
    for index in indices:
        design, _, event = rows[index]
        if design not in grouped:
            grouped[design] = [0, 0]
        grouped[design][0] += 1
        grouped[design][1] += event
    designs = list(grouped)
    x = np.asarray([domain.normalize(design) for design in designs], dtype=float)
    counts = np.asarray([grouped[design][0] for design in designs], dtype=int)
    violations = np.asarray([grouped[design][1] for design in designs], dtype=int)
    return designs, x, counts, violations


def _scores(probability, counts, violations):
    probability = np.asarray(probability, dtype=float)
    counts = np.asarray(counts, dtype=int)
    violations = np.asarray(violations, dtype=int)
    n = int(counts.sum())
    if not n:
        return None
    p = np.clip(probability, 1e-15, 1 - 1e-15)
    log_sum = float(-np.sum(violations * np.log(p) + (counts - violations) * np.log1p(-p)))
    brier_sum = float(np.sum(violations * (1 - p) ** 2 + (counts - violations) * p ** 2))
    bins = []
    for low, high in zip(CALIBRATION_EDGES[:-1], CALIBRATION_EDGES[1:]):
        inside = (probability >= low) & (probability < high if high < 1 else probability <= high)
        calls = int(counts[inside].sum())
        if calls:
            bins.append({"range": [low, high], "responses": calls,
                         "violations": int(violations[inside].sum()),
                         "predicted_violations": float(np.dot(counts[inside], probability[inside])),
                         "mean_prediction": float(np.average(probability[inside], weights=counts[inside]))})
    return {"responses": n, "designs": len(p), "violations": int(violations.sum()),
            "predicted_violations": float(np.dot(counts, probability)),
            "log_loss": log_sum / n, "brier": brier_sum / n,
            "log_loss_sum": log_sum, "brier_sum": brier_sum,
            "calibration": bins}


def _evaluate_indices(domain, rows, train, test):
    _, x_train, train_counts, train_events = _aggregate(rows, train, domain)
    _, x_test, test_counts, test_events = _aggregate(rows, test, domain)
    result = {"train_responses": len(train), "train_designs": len(x_train),
              "heldout_responses": len(test), "heldout_designs": len(x_test),
              "models": {}}
    for label, residual in (("feature", False), ("residual", True)):
        started = perf_counter()
        model = fit_risk(x_train, train_counts, train_events, residual=residual)
        fit_seconds = perf_counter() - started
        prediction = model.predict(x_test)
        result["models"][label] = {
            "scores": _scores(prediction["probability"], test_counts, test_events),
            "mean_heldout_latent_sd": float(np.average(
                np.sqrt(prediction["latent_variance"]), weights=test_counts)),
            "fit_seconds": fit_seconds,
            "selected_feature_amplitude": model.diagnostics["selected_feature_amplitude"],
            "selected_lengthscale": model.diagnostics["selected_lengthscale"],
            "feature_amplitude_at_upper_boundary":
                model.diagnostics["feature_amplitude_at_upper_boundary"],
        }
    a, b = (result["models"][label]["scores"] for label in ("feature", "residual"))
    result["residual_minus_feature"] = {
        "log_loss": b["log_loss"] - a["log_loss"],
        "brier": b["brier"] - a["brier"]}
    return result


def _evaluate_split(domain, rows, mode, *, random_seed):
    train, test = _split(rows, mode, random_seed=random_seed)
    return _evaluate_indices(domain, rows, train, test)


def _evaluate_prequential(domain, rows):
    """For each first visit, refit on all response events strictly before it."""
    seen = {row[0] for row in rows[:128]}
    first_visits = []
    predictions = {"feature": [], "residual": []}
    latent_sd = {"feature": [], "residual": []}
    fit_seconds = {"feature": 0., "residual": 0.}
    amplitudes = {"feature": [], "residual": []}
    lengths = []
    for index in range(128, len(rows)):
        design, _, _ = rows[index]
        if design not in seen:
            _, x_train, train_counts, train_events = _aggregate(rows, range(index), domain)
            x = np.asarray([domain.normalize(design)])
            for label, residual in (("feature", False), ("residual", True)):
                started = perf_counter()
                model = fit_risk(x_train, train_counts, train_events, residual=residual)
                fit_seconds[label] += perf_counter() - started
                prediction = model.predict(x)
                predictions[label].append(float(prediction["probability"][0]))
                latent_sd[label].append(float(np.sqrt(prediction["latent_variance"][0])))
                amplitudes[label].append(model.diagnostics["selected_feature_amplitude"])
                if residual:
                    lengths.append(model.diagnostics["selected_lengthscale"])
            first_visits.append(index)
        seen.add(design)
    if not first_visits:
        raise ValueError("learning stage has no first visits")
    violations = np.asarray([rows[index][2] for index in first_visits])
    counts = np.ones(len(first_visits), dtype=int)
    result = {"train_prefix": "all responses strictly before each scored first visit",
              "heldout_responses": len(first_visits),
              "heldout_designs": len(first_visits),
              "first_scored_call": first_visits[0] + 1,
              "last_scored_call": first_visits[-1] + 1,
              "models": {}}
    for label in predictions:
        probabilities = np.asarray(predictions[label])
        result["models"][label] = {
            "scores": _scores(probabilities, counts, violations),
            "mean_heldout_latent_sd": float(np.mean(latent_sd[label])),
            "fit_seconds": fit_seconds[label],
            "selected_feature_amplitudes": {str(value): amplitudes[label].count(value)
                                            for value in sorted(set(amplitudes[label]))},
        }
        if label == "residual":
            result["models"][label]["selected_lengthscales"] = {
                str(value): lengths.count(value) for value in sorted(set(lengths))}
    a, b = (result["models"][label]["scores"] for label in ("feature", "residual"))
    result["residual_minus_feature"] = {
        "log_loss": b["log_loss"] - a["log_loss"],
        "brier": b["brier"] - a["brier"]}
    examples = []
    for position, index in enumerate(first_visits):
        event = rows[index][2]
        p_feature = np.clip(predictions["feature"][position], 1e-15, 1 - 1e-15)
        p_residual = np.clip(predictions["residual"][position], 1e-15, 1 - 1e-15)
        loss_feature = -np.log(p_feature if event else 1 - p_feature)
        loss_residual = -np.log(p_residual if event else 1 - p_residual)
        examples.append({"call": index + 1, "design": list(rows[index][0]),
                         "violation": event, "feature_probability": predictions["feature"][position],
                         "residual_probability": predictions["residual"][position],
                         "residual_minus_feature_log_loss": float(loss_residual - loss_feature)})
    result["largest_event_log_loss_differences"] = sorted(
        examples, key=lambda item: abs(item["residual_minus_feature_log_loss"]),
        reverse=True)[:3]
    return result


def _initial_fourfold(domain, rows, random_seed):
    """Four design-grouped folds on the shared 16-design independent initializer."""
    initial = rows[:128]
    designs = list(dict.fromkeys(row[0] for row in initial))
    if len(designs) != 16 or any(sum(row[0] == design for row in initial) != 8
                                 for design in designs):
        raise ValueError("expected 16 initial designs with 8 complete replicates each")
    permutation = np.random.default_rng(random_seed).permutation(len(designs))
    folds = []
    for fold in range(4):
        heldout = {designs[int(i)] for i in permutation[4*fold:4*(fold+1)]}
        train = [i for i in range(128) if rows[i][0] not in heldout]
        test = [i for i in range(128) if rows[i][0] in heldout]
        folds.append(_evaluate_indices(domain, rows, train, test))
    return {"folds": folds,
            "feature_pooled": _pooled_results(folds, "feature"),
            "residual_pooled": _pooled_results(folds, "residual")}


def _pooled_results(results, label):
    scores = [result["models"][label]["scores"] for result in results]
    n = sum(row["responses"] for row in scores)
    calibration = []
    for low, high in zip(CALIBRATION_EDGES[:-1], CALIBRATION_EDGES[1:]):
        pieces = [bin_row for row in scores for bin_row in row["calibration"]
                  if bin_row["range"] == [low, high]]
        calls = sum(piece["responses"] for piece in pieces)
        if calls:
            calibration.append({"range": [low, high], "responses": calls,
                                "violations": sum(piece["violations"] for piece in pieces),
                                "predicted_violations": sum(piece["predicted_violations"]
                                                            for piece in pieces),
                                "mean_prediction": sum(piece["mean_prediction"] * piece["responses"]
                                                       for piece in pieces) / calls})
    return {"responses": n, "violations": sum(row["violations"] for row in scores),
            "predicted_violations": sum(row["predicted_violations"] for row in scores),
            "log_loss": sum(row["log_loss_sum"] for row in scores) / n,
            "brier": sum(row["brier_sum"] for row in scores) / n,
            "calibration": calibration}


def _pooled(arms, mode, label):
    return _pooled_results([arm["splits"][mode] for arm in arms], label)


def analyze_panel(root):
    root = Path(root)
    arms = []
    initializer = []
    initial_risk_rows = {}
    for problem_index, problem in enumerate(PROBLEMS):
        for seed in SEEDS:
            for rule_index, rule in enumerate(RULES):
                source = root / f"tan_prospective_{problem}_{seed}_{rule}"
                domain, rows = _arm_data(source, problem, seed, rule)
                signature = [(row[0], row[2]) for row in rows[:128]]
                if (problem, seed) in initial_risk_rows:
                    if signature != initial_risk_rows[problem, seed]:
                        raise ValueError(f"{source}: paired arms do not share initialization")
                else:
                    initial_risk_rows[problem, seed] = signature
                arm = {"problem": problem, "seed": seed, "rule": rule, "splits": {}}
                random_seed = np.random.SeedSequence([20260928, problem_index, seed, rule_index])
                arm["splits"]["prequential"] = _evaluate_prequential(domain, rows)
                for mode in ("prospective_128", "prospective_192", "grouped"):
                    arm["splits"][mode] = _evaluate_split(
                        domain, rows, mode, random_seed=random_seed)
                if rule == "baseline" and problem != "RZDT2":
                    initializer.append({"problem_group": ["RZDT1", "RZDT2"]
                                        if problem == "RZDT1" else ["RZDT5"],
                                        "seed": seed,
                                        "scores": _initial_fourfold(
                                            domain, rows,
                                            np.random.SeedSequence([20260928, problem_index, seed, 4]))})
                arms.append(arm)
    for seed in SEEDS:
        if initial_risk_rows["RZDT1", seed] != initial_risk_rows["RZDT2", seed]:
            raise ValueError(f"seed {seed}: RZDT1/RZDT2 initial risk responses differ")
    summary = {}
    for mode in ("prequential", "prospective_128", "prospective_192", "grouped"):
        paired = [arm["splits"][mode]["residual_minus_feature"] for arm in arms]
        by_problem_seed = []
        for problem in PROBLEMS:
            for seed in SEEDS:
                pair = [arm["splits"][mode]["residual_minus_feature"]
                        for arm in arms if arm["problem"] == problem and arm["seed"] == seed]
                by_problem_seed.append({"problem": problem, "seed": seed,
                                        "equal_arm_mean_log_loss": float(np.mean([x["log_loss"] for x in pair])),
                                        "equal_arm_mean_brier": float(np.mean([x["brier"] for x in pair]))})
        summary[mode] = {
            "feature_pooled": _pooled(arms, mode, "feature"),
            "residual_pooled": _pooled(arms, mode, "residual"),
            "paired_residual_minus_feature_mean_log_loss": float(np.mean([x["log_loss"] for x in paired])),
            "paired_residual_minus_feature_mean_brier": float(np.mean([x["brier"] for x in paired])),
            "residual_better_log_loss_arms": sum(x["log_loss"] < 0 for x in paired),
            "residual_better_brier_arms": sum(x["brier"] < 0 for x in paired),
            "by_problem_seed": by_problem_seed,
            "by_problem": [
                {"problem": problem,
                 "equal_seed_arm_mean_log_loss": float(np.mean([
                     row["equal_arm_mean_log_loss"] for row in by_problem_seed
                     if row["problem"] == problem])),
                 "equal_seed_arm_mean_brier": float(np.mean([
                     row["equal_arm_mean_brier"] for row in by_problem_seed
                     if row["problem"] == problem]))}
                for problem in PROBLEMS],
        }
    return {"method": {
        "source": "saved 257-response panel events only; no simulator or analytic truth",
        "models": "identical binomial-probit training counts; feature-only versus unit-amplitude Matern-5/2 residual",
        "primary": "prequential first-visit log loss; both models fit to identical counts from all strictly preceding responses",
        "grouped": "retrospective spatial description only: final adaptive selections may depend on held-out responses, so this is not an independent prediction holdout",
        "initial_fourfold": "secondary spatial check: four groups of four initial designs, each with all eight replicates; RZDT1/RZDT2 share the same initial risk data, so only four independent datasets across two seeds and two risk-data groups",
        "prospective_128": "first 128 responses train; score first event at each new design in responses 129-192",
        "prospective_192": "first 192 responses train; score first event at each new design in responses 193-257",
        "objective_region": "no objective-defined subgroup is used for model selection; a prospective objective-posterior stratum needs a separate fixed diagnostic",
        "calibration_edges": CALIBRATION_EDGES,
        "dependence": "baseline/coordinate arms share initialization; paired and pooled numbers are descriptive, not independent confidence intervals"},
        "summary": summary, "initial_fourfold": initializer, "arms": arms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel-root", type=Path, default=Path("outputs"))
    parser.add_argument("--output", type=Path,
                        default=Path("outputs/tan_risk_generalization_20260927_01.json"))
    args = parser.parse_args()
    result = analyze_panel(args.panel_root)
    write_json(args.output, result)
    print(json.dumps({"output": str(args.output), "summary": result["summary"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
