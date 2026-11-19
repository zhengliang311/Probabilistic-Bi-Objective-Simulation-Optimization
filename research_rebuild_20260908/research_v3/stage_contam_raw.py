"""Original-path staged contamination benchmark and separate truth evaluator.

This retains the old twelve-stage Markov transition and intervention-cost
parameters, but returns ONE actual state path. It is a distinct benchmark from
the former independent moment-matched Gaussian estimates of 64-path batches.

Learner interface: ``StageContamSampler(run_seed).simulate(binary_policy)``.
The returned trajectory has a deterministic cost, path-average contamination,
and terminal-contamination indicator from the SAME path. It exposes no truth
probability method. ``StageContamEvaluator`` belongs only to external evaluation.
"""
from dataclasses import dataclass
import itertools
import numbers
import time
import numpy as np

INITIAL_CONTAMINATION_PROBABILITY = .08
RAW_BENCHMARK_ID = "StageContam-raw-Markov-path-12"


def _integer(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, numbers.Integral) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return int(value)


def _policy(policy, stages):
    values = tuple(policy)
    if len(values) != stages:
        raise ValueError("a policy must include every physical stage")
    if any(isinstance(x, bool) or not isinstance(x, numbers.Integral) or int(x) not in (0, 1) for x in values):
        raise ValueError("policy coordinates must be exact binary integers, without rounding")
    return tuple(int(x) for x in values)


def _stage_parameters(stages):
    """Same physical-time formulas as the old mechanism; no batch quantities."""
    t = (np.arange(stages, dtype=float) + .5) / stages
    entry = .10 + .035 * np.sin(2 * np.pi * t) + .015 * np.cos(4 * np.pi * t)
    passive = .06 + .015 * np.cos(2 * np.pi * t)
    intervention = .62 + .10 * np.sin(np.pi * t)
    cost = .65 + .25 * t + .08 * np.cos(2 * np.pi * t)
    return entry, passive, intervention, cost


@dataclass(frozen=True)
class StageContamPublicProblem:
    stages: int = 12
    alpha: float = .05

    def __post_init__(self):
        if _integer(self.stages, "stages", 1) > 12:
            raise ValueError("the implemented exact finite reference supports at most 12 stages")
        if not np.isfinite(self.alpha) or not 0 < self.alpha < 1:
            raise ValueError("alpha must be between zero and one")

    def validate_key(self, policy):
        return _policy(policy, self.stages)

    def finite_domain(self):
        return np.array(list(itertools.product((0, 1), repeat=self.stages)), dtype=np.int64)

    def deterministic_cost(self, policy):
        key = self.validate_key(policy)
        costs = _stage_parameters(self.stages)[3]
        return float(np.asarray(key) @ costs / np.sum(costs))

    def contract(self):
        return {"name": RAW_BENCHMARK_ID if self.stages == 12 else f"StageContam-raw-Markov-path-{self.stages}-test-analog",
                "stages": self.stages, "domain": "all_binary_policies_in_physical_stage_order",
                "domain_size": 2 ** self.stages,
                "public_structure": "ordered_physical_stages_and_binary_intervention_decisions",
                "one_call": "one_initial_state_and_one_complete_markov_state_path",
                "raw_outputs": ["deterministic_normalized_intervention_cost",
                                "fraction_of_contaminated_post_transition_stages",
                                "terminal_contamination_indicator"],
                "objectives": ["deterministic_normalized_intervention_cost",
                               "expected_fraction_of_contaminated_post_transition_stages"],
                "chance_event": "terminal_contamination_indicator_equals_zero",
                "constraint_threshold": 0., "minimum_success_probability": 1 - self.alpha,
                "alpha": self.alpha, "reference_point": [1.1, 1.1],
                "joint_response": "burden_and_terminal_indicator_from_the_same_state_path",
                "initial_state_excluded_from_burden_count": True,
                "cost_variance": 0., "hidden_replications": 0,
                "historical_comparison": "distinct_from_old_batch64_gaussian_response_and_its_threshold_event",
                "engineering_role": "small_stochastic_mechanism_benchmark_not_calibrated_field_model"}


@dataclass(frozen=True)
class RawStageContamTrajectory:
    key: tuple
    states: tuple
    response: tuple
    success_event: int
    seed_entropy: tuple
    charged_raw_trajectory_calls: int = 1


def _trajectory_from_uniforms(public, key, uniforms, seed_entropy=()):
    """One path, with n+1 explicit independent Uniform(0,1) innovations."""
    key = public.validate_key(key)
    uniforms = np.asarray(uniforms, dtype=float)
    if uniforms.shape != (public.stages + 1,) or not np.all(np.isfinite(uniforms)) or np.any(uniforms < 0) or np.any(uniforms >= 1):
        raise ValueError("a path needs stages+1 uniforms in [0,1)")
    entry, passive, intervention, costs = _stage_parameters(public.stages)
    state = int(uniforms[0] < INITIAL_CONTAMINATION_PROBABILITY)
    states = [state]
    for stage, action in enumerate(key):
        if state == 0:
            contamination_probability = entry[stage] * (1 - .75 * action)
        else:
            recovery_probability = min(.95, passive[stage] + intervention[stage] * action)
            contamination_probability = 1 - recovery_probability
        state = int(uniforms[stage + 1] < contamination_probability)
        states.append(state)
    response = (float(np.asarray(key) @ costs / np.sum(costs)),
                float(sum(states[1:]) / public.stages), float(states[-1]))
    return RawStageContamTrajectory(key, tuple(states), response, 1 - states[-1], tuple(seed_entropy))


class StageContamSampler:
    """One attempted trajectory per complete policy inside this sampler run.

    Calls consume keys before RNG/simulation and failed calls are not replaced.
    A persistent runner should reserve the key on disk before calling simulate;
    this in-memory guard alone does not make process-restart accounting durable.
    """
    has_analytic_truth = False

    def __init__(self, run_seed, public_problem=None):
        self.public = public_problem or StageContamPublicProblem()
        self.run_seed = _integer(run_seed, "run_seed")
        self._attempted = set()
        self.attempt_records = []

    def simulate(self, policy):
        key = self.public.validate_key(policy)
        if key in self._attempted:
            raise ValueError("the full policy has already consumed its one optimization call")
        self._attempted.add(key)
        entropy = (940813, self.run_seed, self.public.stages, *key)
        record = {"key": key, "seed_entropy": entropy, "status": "reserved",
                  "charged_raw_trajectory_calls": 1}
        self.attempt_records.append(record)
        started = time.perf_counter()
        try:
            rng = np.random.default_rng(np.random.SeedSequence(entropy))
            value = _trajectory_from_uniforms(self.public, key, rng.random(self.public.stages + 1), entropy)
        except Exception as error:
            record.update(status="failed", error=type(error).__name__, wall_seconds=time.perf_counter() - started)
            raise
        record.update(status="completed", raw_response=value.response, wall_seconds=time.perf_counter() - started)
        return value

    @property
    def attempted_calls(self):
        return len(self._attempted)


class StageContamEvaluator:
    """Evaluation-only finite-state recursion; never supply it to a learner.

    The dynamic program propagates the joint distribution of current state and
    accumulated contaminated post-transition stages. This also preserves the
    covariance between path burden and the terminal contamination indicator.
    """
    def __init__(self, public_problem=None):
        self.public = public_problem or StageContamPublicProblem()

    def evaluate(self, policies, *, include_joint_distribution=False):
        rows = np.asarray(policies)
        if rows.ndim == 1:
            rows = rows.reshape(1, -1)
        if rows.ndim != 2 or rows.shape[1] != self.public.stages or len(rows) == 0:
            raise ValueError("evaluation needs a nonempty matrix of complete policies")
        keys = np.asarray([self.public.validate_key(row) for row in rows], dtype=int)
        m, stages = len(keys), self.public.stages
        entry, passive, intervention, costs = _stage_parameters(stages)
        distribution = np.zeros((m, 2, stages + 1))
        distribution[:, 0, 0] = 1 - INITIAL_CONTAMINATION_PROBABILITY
        distribution[:, 1, 0] = INITIAL_CONTAMINATION_PROBABILITY
        for stage in range(stages):
            actions = keys[:, stage]
            entry_probability = entry[stage] * (1 - .75 * actions)
            recovery_probability = np.minimum(.95, passive[stage] + intervention[stage] * actions)
            clean = distribution[:, 0, :stage + 1]
            contaminated = distribution[:, 1, :stage + 1]
            updated = np.zeros_like(distribution)
            updated[:, 0, :stage + 1] = (clean * (1 - entry_probability[:, None])
                                        + contaminated * recovery_probability[:, None])
            updated[:, 1, 1:stage + 2] = (clean * entry_probability[:, None]
                                          + contaminated * (1 - recovery_probability[:, None]))
            distribution = updated
        burden_values = np.arange(stages + 1, dtype=float) / stages
        burden_distribution = distribution.sum(axis=1)
        mean_burden = burden_distribution @ burden_values
        terminal_probability = distribution[:, 1, :].sum(axis=1)
        success_probability = distribution[:, 0, :].sum(axis=1)
        deterministic_cost = keys @ costs / np.sum(costs)
        mean = np.c_[deterministic_cost, mean_burden, terminal_probability]
        covariance = np.zeros((m, 3, 3))
        covariance[:, 1, 1] = np.maximum(0., burden_distribution @ (burden_values ** 2) - mean_burden ** 2)
        covariance[:, 2, 2] = terminal_probability * (1 - terminal_probability)
        cross = distribution[:, 1, :] @ burden_values - mean_burden * terminal_probability
        covariance[:, 1, 2] = covariance[:, 2, 1] = cross
        if not np.allclose(distribution.sum(axis=(1, 2)), 1., rtol=0., atol=2e-14):
            raise ArithmeticError("Markov recursion did not preserve probability mass")
        result = {"keys": keys, "objective_means": mean[:, :2], "raw_response_means": mean,
                  "raw_response_covariance": covariance, "success_probability": success_probability,
                  "terminal_contamination_probability": terminal_probability,
                  "chance_feasible": success_probability >= 1 - self.public.alpha,
                  "evaluation_kind": "complete_finite_state_recursion_up_to_float64_roundoff"}
        if include_joint_distribution:
            result['joint_terminal_and_burden_count_distribution'] = distribution
        return result

    def full_domain_truth(self):
        """Evaluate all 4096 policies in the twelve-stage benchmark."""
        return self.evaluate(self.public.finite_domain())
