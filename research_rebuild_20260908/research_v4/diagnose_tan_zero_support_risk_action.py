"""Zero-physical fixed-state objective-related raw-G information action.

The model-only decision is saved before analytic benchmark truth is consulted.
This does not run a simulator or modify any saved adaptive history.
"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.special import logsumexp, ndtr, ndtri

from .adaptive_b_g0_step import _history
from .diagnose_tan_adaptive_crossed_pool_risk import (ARM, ROOT, STREAM,
                                                       _draw_objectives, _models)
from .diagnose_tan_shared_frontier_extrapolation import _pools
from .fixed_search import _json
from .features import tan_features
from .shrunk_hetero_constraint import (_scale_features,
                                        fit_shrunk_hetero_constraint)
from .tan_benchmarks import TanBenchmark
from .tan_stress_benchmarks import TanStressBenchmark


PROBLEM, ARM_SEED = "RZDT2", 2026092714
ALPHA, REFERENCE = .05, (1.1, 1.1)
N_FANTASIES = 512
MODEL_SEED = [STREAM, 2, ARM_SEED, 171]
FANTASY_ROLE = [STREAM, 2, ARM_SEED, 172]
OUTPUT = ROOT / "outputs/tan_zero_support_risk_action_RZDT2_2026092714_20260930.json"
TRUTH_OUTPUT = ROOT / "outputs/tan_zero_support_risk_action_RZDT2_2026092714_20260930_truth.json"
PATH_OUTPUT = ROOT / "outputs/tan_zero_support_risk_action_RZDT2_2026092714_20260930_objective_paths.json"
KG_TRIGGER_OUTPUT = ROOT / "outputs/tan_p1_b_kg_trigger_RZDT2_2026092714_20260930.json"


def objective_single_point_area(predictions, reference):
    """Exact E[(r1-F1)+ (r2-F2)+] for the independent objective GPs."""
    expected_widths = []
    for prediction, limit in zip(predictions, reference):
        mean = np.asarray(prediction["mean"], dtype=float)
        variance = np.maximum(np.diag(prediction["covariance"]), 0.)
        sd = np.sqrt(variance)
        width = np.maximum(limit - mean, 0.)
        positive = sd > 0.
        z = (limit - mean[positive]) / sd[positive]
        width[positive] = ((limit - mean[positive]) * ndtr(z)
                           + sd[positive] * np.exp(-.5*z*z) / np.sqrt(2.*np.pi))
        expected_widths.append(width)
    return expected_widths[0] * expected_widths[1]


def q_after_raw_g_fantasies(model, z, action, standardized_fantasies, alpha=ALPHA):
    """Vectorized exact rank-one conditional update of Q at target designs.

    Each row of standardized_fantasies represents one *raw G* fantasy after
    applying the fixed response centering and scaling. Scale-particle weights
    are updated by the same predictive likelihood as update_with_raw_g.
    """
    z, action = np.asarray(z, dtype=float), np.asarray(action, dtype=float)
    fantasies = np.atleast_1d(np.asarray(standardized_fantasies, dtype=float))
    phi_z, phi_a = tan_features(z), tan_features(action[None])[0]
    psi_z, psi_a = _scale_features(z), _scale_features(action[None])[0]
    mean_z = model.beta_means @ phi_z.T
    mean_a = model.beta_means @ phi_a
    cov_za = np.einsum("zi,pij,j->pz", phi_z, model.beta_covariances, phi_a)
    var_a = (np.einsum("i,pij,j->p", phi_a, model.beta_covariances, phi_a)
             + np.exp(2.*model.gamma_particles @ psi_a))
    var_z = (np.einsum("zi,pij,zj->pz", phi_z, model.beta_covariances, phi_z)
             - cov_za**2/var_a[:, None])
    var_z = np.maximum(var_z, 1e-14)
    threshold = (ndtri(alpha)*np.exp(model.gamma_particles @ psi_z.T)
                 - model.response_center/model.response_scale)
    residual = fantasies[:, None] - mean_a[None, :]
    log_weight = (np.log(model.weights)[None, :] - .5*np.log(var_a)[None, :]
                  - .5*residual**2/var_a[None, :])
    updated_weight = np.exp(log_weight - logsumexp(log_weight, axis=1)[:, None])
    updated_mean = (mean_z[None, :, :]
                    + residual[:, :, None]*(cov_za/var_a[:, None])[None, :, :])
    feasible = ndtr((threshold[None, :, :] - updated_mean)
                    / np.sqrt(var_z)[None, :, :])
    return np.einsum("fp,fpz->fz", updated_weight, feasible, optimize=True)


def information_gain(model, targets, action, target_weights, rng,
                     n_fantasies=N_FANTASIES, alpha=ALPHA):
    """MC estimate and SE for weighted squared changes in Q."""
    h, psi = tan_features(action[None])[0], _scale_features(action[None])[0]
    mean = model.beta_means @ h
    variance = (np.einsum("i,pij,j->p", h, model.beta_covariances, h)
                + np.exp(2.*model.gamma_particles @ psi))
    particle = rng.choice(len(model.weights), size=n_fantasies, p=model.weights)
    standardized = mean[particle] + np.sqrt(variance[particle])*rng.standard_normal(n_fantasies)
    prior_q = model.summarize(targets, alpha=alpha)["posterior_feasibility_probability"]
    posterior_q = q_after_raw_g_fantasies(model, targets, action, standardized, alpha)
    values = np.square(posterior_q - prior_q) @ target_weights
    return {"estimate": float(values.mean()),
            "mcse": float(values.std(ddof=1)/np.sqrt(len(values))),
            "prior_q": prior_q,
            "fantasy_mean_q": posterior_q.mean(axis=0),
            "fantasy_mean_q_mcse": posterior_q.std(axis=0, ddof=1)/np.sqrt(len(values)),
            "fantasy_raw_g_range": [float(standardized.min()*model.response_scale
                                          +model.response_center),
                                     float(standardized.max()*model.response_scale
                                          +model.response_center)]}


def p1_b_kg_trigger_evidence(path, pool_size):
    """Require an all-zero independent KG calculation on this P1+B pool."""
    trigger = json.loads(Path(path).read_text(encoding="utf-8"))
    gains = [row["paired_gain"] for row in trigger["actions"]]
    if (trigger["problem"] != PROBLEM or trigger["arm_seed"] != ARM_SEED
            or trigger["response_stream"] != STREAM
            or trigger["shared_training_responses"] != 128
            or trigger["candidate_pool"] != "P1_B"
            or trigger["pool_size"] != pool_size
            or len(gains) != 16 or not all(gain == 0. for gain in gains)
            or not trigger["independent_all_paired_gains_exactly_zero"]):
        raise ValueError("same-pool P1+B independent KG trigger is not all-zero")
    return {"source": Path(path).name, "candidate_pool": "P1_B",
            "pool_size": pool_size, "action_count": len(gains),
            "all_paired_gains_exactly_zero": True,
            "paired_gain_min": trigger["independent_paired_gain_min"],
            "paired_gain_max": trigger["independent_paired_gain_max"]}


def model_decision(arm=ARM, n_fantasies=N_FANTASIES, n_particles=256):
    started = perf_counter()
    arm = Path(arm)
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    if len(rows) != 128:
        raise ValueError("expected exactly 128 shared pre-response calls")
    domain = TanBenchmark(PROBLEM).domain
    objectives, risks = _models(rows, domain)
    pools = _pools(arm, PROBLEM, ARM_SEED, objectives, risks, rows, REFERENCE)
    pool = tuple(pools["P1_B"])
    evidence = p1_b_kg_trigger_evidence(KG_TRIGGER_OUTPUT, len(pool))
    observed, observations = _history(rows, domain)
    x = np.asarray([domain.normalize(point) for point in pool])
    objective_predictions = [model.predict(x) for model in objectives]
    area = objective_single_point_area(objective_predictions, REFERENCE)
    old = np.asarray([point in observed.by_design for point in pool])
    shortlist = []
    for action_type, mask in (("new", ~old), ("repeat", old)):
        ranked = np.flatnonzero(mask)
        ranked = ranked[np.lexsort((ranked, -area[ranked]))][:8]
        shortlist.extend((int(i), action_type) for i in ranked)
    if len(shortlist) != 16 or area[[i for i, _ in shortlist]].sum() <= 0.:
        raise RuntimeError("fixed state lacks the contracted objective-related 8+8 shortlist")
    weights = area[[i for i, _ in shortlist]]
    weights /= weights.sum()
    targets = x[[i for i, _ in shortlist]]
    objective_seconds = perf_counter() - started
    response_x = np.asarray([domain.normalize(row.design) for row in observations])
    raw_g = np.asarray([row.constraint for row in observations])
    risk = fit_shrunk_hetero_constraint(
        response_x, raw_g, rng=np.random.default_rng(np.random.SeedSequence(MODEL_SEED)),
        initial_count=128, n_particles=n_particles)
    model_seconds = perf_counter() - started - objective_seconds
    before_q = risk.summarize(targets, alpha=ALPHA)["posterior_feasibility_probability"]
    actions = []
    for rank, (index, action_type) in enumerate(shortlist):
        timer = perf_counter()
        seed = FANTASY_ROLE + [rank]
        score = information_gain(
            risk, targets, x[index], weights,
            np.random.default_rng(np.random.SeedSequence(seed)), n_fantasies)
        actions.append({"pool_index": index, "design": list(pool[index]),
                        "type": action_type, "objective_area": float(area[index]),
                        "I_G": score["estimate"], "I_G_mcse": score["mcse"],
                        "fantasy_mean_Q_shift_max_abs": float(np.max(np.abs(
                            score["fantasy_mean_q"]-before_q))),
                        "fantasy_mean_Q_mcse_max": float(np.max(
                            score["fantasy_mean_q_mcse"])),
                        "fantasy_raw_g_range": score["fantasy_raw_g_range"],
                        "fantasy_seed": seed,
                        "fantasy_seconds": perf_counter()-timer})
    actions.sort(key=lambda row: (-row["I_G"], row["pool_index"]))
    winner, runner_up = actions[:2]
    gap = winner["I_G"]-runner_up["I_G"]
    gap_se = np.hypot(winner["I_G_mcse"], runner_up["I_G_mcse"])
    return {"problem": PROBLEM, "arm_seed": ARM_SEED, "response_stream": STREAM,
            "physical_calls_before": 128, "new_physical_calls": 0,
            "prior_ordinary_kg": evidence,
            "candidate_pool": "P1_B", "candidate_pool_size": len(pool),
            "shortlist_count_by_type": {name: sum(row["type"] == name for row in actions)
                                        for name in ("new", "repeat")},
            "origin_in_candidate_pool": (0, 0, 0, 0, 0) in pool,
            "origin_in_shortlist": any(row["design"] == [0, 0, 0, 0, 0]
                                       for row in actions),
            "objective_area_weights": weights,
            "risk_model_diagnostics": risk.diagnostics,
            "risk_model_ess": risk.effective_sample_size,
            "prior_Q_by_target": before_q,
            "actions_ranked": actions,
            "selected_action": {key: winner[key] for key in
                                ("design", "type", "pool_index", "I_G", "I_G_mcse")},
            "top_two_I_G_gap": float(gap), "top_two_gap_mcse": float(gap_se),
            "top_two_gap_over_mcse": float(gap/gap_se) if gap_se else None,
            "settings": {"alpha": ALPHA, "reference": REFERENCE,
                         "n_fantasies_per_action": n_fantasies,
                         "n_particles": n_particles,
                         "shortlist_new": 8, "shortlist_repeat": 8,
                         "model_seed": MODEL_SEED},
            "seconds": {"candidate_and_objective": objective_seconds,
                        "risk_fit": model_seconds,
                        "fantasy_scores": perf_counter()-started-objective_seconds-model_seconds,
                        "total": perf_counter()-started}}


def posthoc_truth(decision, decision_file=OUTPUT.name):
    """Only call after model-only decision has been durably saved."""
    benchmark = TanStressBenchmark(PROBLEM, "heteroscedastic_gaussian")
    designs = [tuple(row["design"]) for row in decision["actions_ranked"]]
    return {"model_decision_file": decision_file,
            "actions_ranked": [{"design": list(point),
                                "true_violation_probability": float(
                                    benchmark.violation_probability(point)),
                                "true_mean_objectives": list(
                                    benchmark.mean_response(point)[:2])}
                               for point in designs]}


def objective_path_diagnostic(decision, arm=ARM, n_paths=2048):
    """Independent objective-GP paths check shortlist reference relevance.

    This read-only numerical diagnostic does not affect action ranking.
    """
    arm = Path(arm)
    rows = [json.loads(line) for line in
            (arm / "shared/responses.jsonl").read_text(encoding="utf-8").splitlines()]
    domain = TanBenchmark(PROBLEM).domain
    objectives, risks = _models(rows, domain)
    pool = _pools(arm, PROBLEM, ARM_SEED, objectives, risks, rows,
                  REFERENCE)["P1_B"]
    x = np.asarray([domain.normalize(point) for point in pool])
    predictions = [model.predict(x) for model in objectives]
    seed = [STREAM, 2, ARM_SEED, 173]
    paths = _draw_objectives(predictions, seed, n_paths)
    rectangles = np.all(paths < REFERENCE, axis=2)
    selected = []
    for action in decision["actions_ranked"]:
        index = action["pool_index"]
        area = np.prod(np.maximum(np.asarray(REFERENCE)-paths[:, index], 0.), axis=1)
        selected.append({"design": action["design"], "type": action["type"],
                         "objective_rectangle_paths": int(rectangles[:, index].sum()),
                         "objective_area_mc_mean": float(area.mean()),
                         "objective_area_mcse": float(area.std(ddof=1)/np.sqrt(n_paths)),
                         "objective_area_exact": action["objective_area"]})
    return {"model_decision_file": OUTPUT.name,
            "seed": seed, "n_paths": n_paths, "new_physical_calls": 0,
            "pool_paths_with_any_objective_rectangle": int(rectangles.any(axis=1).sum()),
            "shortlist": selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--truth-output", type=Path, default=TRUTH_OUTPUT)
    parser.add_argument("--paths-only", action="store_true")
    parser.add_argument("--paths-output", type=Path, default=PATH_OUTPUT)
    parser.add_argument("--fantasies", type=int, default=N_FANTASIES)
    args = parser.parse_args()
    if args.paths_only:
        decision = json.loads(args.output.read_text(encoding="utf-8"))
        result = objective_path_diagnostic(decision)
        with args.paths_output.open("x", encoding="utf-8") as out:
            json.dump(result, out, ensure_ascii=False, indent=2, default=_json)
            out.write("\n")
        print(json.dumps({"objective_rectangle_paths": result[
            "pool_paths_with_any_objective_rectangle"],
            "origin": next(row for row in result["shortlist"]
                           if row["design"] == [0, 0, 0, 0, 0])},
            ensure_ascii=False))
        return
    decision = model_decision(n_fantasies=args.fantasies)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(decision, out, ensure_ascii=False, indent=2, default=_json)
        out.write("\n")
    with args.truth_output.open("x", encoding="utf-8") as out:
        json.dump(posthoc_truth(decision, args.output.name), out,
                  ensure_ascii=False, indent=2, default=_json)
        out.write("\n")
    print(json.dumps({"selected": decision["selected_action"],
                      "origin_in_shortlist": decision["origin_in_shortlist"],
                      "top_two_gap_over_mcse": decision["top_two_gap_over_mcse"],
                      "ess": decision["risk_model_ess"],
                      "seconds": decision["seconds"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
