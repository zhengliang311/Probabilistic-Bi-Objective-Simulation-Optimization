"""Finite, predeclared Gaussian reference for constrained simulation optimization.

The parameter family here is genuinely finite. It is not a particle
approximation to a continuous confidence set. Coverage is conditional on this
family containing the true *joint* law of the three observed responses.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations, product

import numpy as np
from scipy.special import logsumexp, ndtr

SCORE_TIE_ATOL = 1e-12
SCORE_TIE_RTOL = 1e-10


def hypervolume(points: np.ndarray) -> float:
    """Two minimization objectives with public reference point (1, 1)."""
    points = np.asarray(points, dtype=float).reshape(-1, 2)
    if not np.all(np.isfinite(points)) or np.any((points < 0) | (points > 1)):
        raise ValueError("Expected objective means must be in the public unit square")
    area, previous_y = 0.0, 1.0
    for first, second in points[np.argsort(points[:, 0], kind="stable")]:
        if second < previous_y:
            area += (1.0 - first) * (previous_y - second)
            previous_y = float(second)
    return float(area)


def best_portfolio(means: np.ndarray, candidates: tuple[int, ...], q: int) -> tuple[tuple[int, ...], float]:
    if not isinstance(q, int) or not 1 <= q <= 3:
        raise ValueError("The finite reference supports integer portfolio capacity 1 <= q <= 3")
    winner, value = (), 0.0
    for size in range(1, min(q, len(candidates)) + 1):
        for subset in combinations(candidates, size):
            current = hypervolume(means[list(subset), :2])
            if current > value + 1e-14:
                winner, value = subset, current
    return winner, value


@dataclass(frozen=True)
class FiniteGaussianFamily:
    keys: tuple[int, ...]
    features: np.ndarray
    means: np.ndarray  # H x X x 3: objective 1, objective 2, constraint response
    covariances: np.ndarray  # H x X x 3 x 3, including response correlations
    threshold: float = 0.0

    def __post_init__(self) -> None:
        if not self.keys or len(set(self.keys)) != len(self.keys):
            raise ValueError("Exact integer design keys must be nonempty and unique")
        if any(type(key) is not int for key in self.keys):
            raise ValueError("Exact design keys must be Python integers")
        if self.keys != tuple(range(len(self.keys))):
            raise ValueError("Reference keys are consecutive integer row indices")
        for name in ("features", "means", "covariances"):
            array = np.array(getattr(self, name), dtype=float, copy=True)
            if not np.all(np.isfinite(array)):
                raise ValueError(f"Nonfinite {name}")
            array.setflags(write=False)
            object.__setattr__(self, name, array)
        if self.means.ndim != 3 or self.means.shape[1:] != (len(self.keys), 3):
            raise ValueError("means must have shape (hypotheses, designs, 3)")
        if self.covariances.shape != self.means.shape[:2] + (3, 3):
            raise ValueError("covariances must have shape (hypotheses, designs, 3, 3)")
        if not np.allclose(self.covariances, self.covariances.swapaxes(-1, -2)):
            raise ValueError("Covariance matrices must be symmetric")
        np.linalg.cholesky(self.covariances)
        if np.any((self.means[:, :, :2] < 0) | (self.means[:, :, :2] > 1)):
            raise ValueError("All objective means must satisfy the public scaling")
        if not np.isfinite(self.threshold):
            raise ValueError("Nonfinite response threshold")
        object.__setattr__(self, "_portfolio_cache", {})

    @property
    def hypothesis_count(self) -> int:
        return self.means.shape[0]

    def probabilities(self) -> np.ndarray:
        return ndtr((self.threshold - self.means[:, :, 2]) /
                    np.sqrt(self.covariances[:, :, 2, 2]))

    def log_densities(self, key: int, observation: np.ndarray) -> np.ndarray:
        if type(key) is not int or key not in self.keys:
            raise ValueError("Unknown exact design key")
        observation = np.asarray(observation, dtype=float)
        if observation.shape != (3,) or not np.all(np.isfinite(observation)):
            raise ValueError("A single finite joint response of shape (3,) is required")
        difference = observation - self.means[:, key, :]
        covariance = self.covariances[:, key]
        quadratic = np.einsum("hi,hij,hj->h", difference, np.linalg.inv(covariance), difference)
        return -0.5 * (3 * np.log(2 * np.pi) + np.linalg.slogdet(covariance)[1] + quadratic)

    def pairwise_kl(self) -> np.ndarray:
        """KL(P_h,x || P_k,x) of the complete three-dimensional response."""
        h_count, n_designs = self.means.shape[:2]
        result = np.empty((h_count, h_count, n_designs))
        inverse = np.linalg.inv(self.covariances)
        logdet = np.linalg.slogdet(self.covariances)[1]
        for h in range(h_count):
            for k in range(h_count):
                difference = self.means[k] - self.means[h]
                trace = np.einsum("nij,nji->n", inverse[k], self.covariances[h])
                quadratic = np.einsum("ni,nij,nj->n", difference, inverse[k], difference)
                result[h, k] = 0.5 * (trace + quadratic - 3 + logdet[k] - logdet[h])
        return np.maximum(result, 0.0)

    def model_optimal_portfolios(self, *, alpha: float, q: int) -> tuple[tuple[int, ...], ...]:
        """Deterministic public-model answers, cached across independent runs."""
        cache_key = (float(alpha), q)
        if cache_key not in self._portfolio_cache:
            probabilities = self.probabilities()
            self._portfolio_cache[cache_key] = tuple(
                best_portfolio(self.means[h], tuple(int(key) for key in np.flatnonzero(probabilities[h] >= 1 - alpha)), q)[0]
                for h in range(self.hypothesis_count))
        return self._portfolio_cache[cache_key]


def make_reference_family() -> FiniteGaussianFamily:
    features = np.array(list(product((-1.0, 1.0), repeat=4)))
    means, covariances = [], []
    correlation = np.array([[1., .25, .20], [.25, 1., -.15], [.20, -.15, 1.]])
    for shift, scale, direction in product((-.07, -.03, .02, .06), (.8, 1., 1.25), (-1., 1.)):
        f1 = .5 + .16 * features[:, 0] + .09 * features[:, 1] + .05 * features[:, 2] + .025 * direction * features[:, 3]
        f2 = .5 - .16 * features[:, 0] - .07 * features[:, 1] + .06 * features[:, 3] - .025 * direction * features[:, 2]
        g = -.14 + shift + .055 * features[:, 0] - .025 * features[:, 1] + .02 * features[:, 0] * features[:, 2]
        sd = np.column_stack((.035 * (1 + .1 * features[:, 2]),
                              .035 * (1 - .1 * features[:, 3]),
                              scale * .07 * (1 + .25 * features[:, 2]) * (1 + .12 * features[:, 3])))
        means.append(np.column_stack((f1, f2, g)))
        covariances.append(sd[:, :, None] * correlation * sd[:, None, :])
    return FiniteGaussianFamily(tuple(range(len(features))), features, np.array(means), np.array(covariances))


@dataclass(frozen=True)
class Recommendation:
    keys: tuple[int, ...]
    candidate_keys: tuple[int, ...]
    model_conditional: bool
    status: str
    predicted_hypervolume: float
    lower_probabilities: tuple[float, ...]
    upper_probabilities: tuple[float, ...]


class FiniteReferenceLearner:
    def __init__(self, family: FiniteGaussianFamily, *, delta: float = .05, alpha: float = .05,
                 prior: np.ndarray | None = None, portfolio_capacity: int = 3):
        if not 0 < delta < 1 or not 0 < alpha < .5:
            raise ValueError("Require 0 < delta < 1 and 0 < alpha < 1/2")
        self.family, self.delta, self.alpha = family, float(delta), float(alpha)
        if type(portfolio_capacity) is not int or not 1 <= portfolio_capacity <= 3:
            raise ValueError("Require integer portfolio_capacity in [1, 3]")
        self.portfolio_capacity = portfolio_capacity
        prior = np.ones(family.hypothesis_count) if prior is None else np.asarray(prior, dtype=float)
        if prior.shape != (family.hypothesis_count,) or np.any(prior <= 0) or not np.all(np.isfinite(prior)):
            raise ValueError("A strictly positive, finite prior on the complete family is required")
        self.log_prior = np.log(prior) - logsumexp(np.log(prior))
        self.log_weights = self.log_prior.copy()
        self.log_likelihood = np.zeros(family.hypothesis_count)
        self.log_e = np.zeros(family.hypothesis_count)
        self.max_log_e = np.zeros(family.hypothesis_count)
        self.cumulative_log_q = 0.0
        self.observed_keys: list[int] = []
        self.history: list[dict] = []
        self._p = family.probabilities()
        self._kl: np.ndarray | None = None
        self._relevance: np.ndarray | None = None

    @property
    def active(self) -> np.ndarray:
        # Retain numerical near-ties, making the implemented set slightly larger.
        return self.max_log_e < np.log(1 / self.delta) + 1e-12

    def predictive_log_density(self, key: int, observation: np.ndarray) -> float:
        return float(logsumexp(self.log_weights + self.family.log_densities(key, observation)))

    def observe(self, key: int, observation: np.ndarray) -> dict:
        if key in self.observed_keys:
            raise ValueError("An exact design can be observed only once")
        log_density = self.family.log_densities(key, observation)
        if not np.all(np.isfinite(log_density)):
            raise ValueError("Nonfinite joint log density; the observation was not incorporated")
        # This q uses only the weights determined before the current response.
        log_q = float(logsumexp(self.log_weights + log_density))
        self.cumulative_log_q += log_q
        self.log_likelihood += log_density
        self.log_e = self.cumulative_log_q - self.log_likelihood
        self.max_log_e = np.maximum(self.max_log_e, self.log_e)
        self.log_weights = self.log_prior + self.log_likelihood
        self.log_weights -= logsumexp(self.log_weights)
        self.observed_keys.append(key)
        lower, upper = self.probability_bounds()
        record = {"t": len(self.observed_keys), "key": key,
                  "joint_response": np.asarray(observation, dtype=float).tolist(),
                  "pre_response_log_q": log_q, "log_e": self.log_e.tolist(),
                  "max_log_e": self.max_log_e.tolist(), "active_hypotheses": np.flatnonzero(self.active).tolist(),
                  "lower_probabilities": lower.tolist(), "upper_probabilities": upper.tolist()}
        self.history.append(record)
        return record

    def probability_bounds(self) -> tuple[np.ndarray, np.ndarray]:
        if not np.any(self.active):
            return np.zeros(len(self.family.keys)), np.ones(len(self.family.keys))
        return np.min(self._p[self.active], axis=0), np.max(self._p[self.active], axis=0)

    def posterior_means(self) -> np.ndarray:
        return np.einsum("h,hnd->nd", np.exp(self.log_weights), self.family.means)

    def decision_relevance(self) -> np.ndarray:
        if self._relevance is None:
            feasible = self._p >= 1 - self.alpha
            portfolios = self.family.model_optimal_portfolios(alpha=self.alpha, q=self.portfolio_capacity)
            different_answers = np.array([[left != right for right in portfolios] for left in portfolios])
            self._relevance = np.any(feasible[:, None] != feasible[None, :], axis=2) | different_answers
        return self._relevance.copy()

    def select(self, policy: str, rng: np.random.Generator) -> int:
        available = np.array([key for key in self.family.keys if key not in self.observed_keys], dtype=int)
        if not len(available):
            raise ValueError("No unused exact design remains")
        if policy == "uniform":
            return int(rng.choice(available))
        if policy != "decision_information":
            raise ValueError(f"Unknown policy: {policy}")
        if self._kl is None:
            self._kl = self.family.pairwise_kl()
        relevance = self.decision_relevance()
        weights = np.exp(self.log_weights)
        pair_weight = weights[:, None] * weights[None, :] * relevance
        scores = np.einsum("hk,hkn->n", pair_weight, self._kl)
        maximum = np.max(scores[available])
        tied = np.isclose(scores[available], maximum, atol=SCORE_TIE_ATOL, rtol=SCORE_TIE_RTOL)
        return int(np.min(available[tied]))

    def recommend(self, q: int | None = None) -> Recommendation:
        q = self.portfolio_capacity if q is None else q
        if not isinstance(q, int) or not 1 <= q <= 3:
            raise ValueError("Require integer 1 <= q <= 3")
        if q != self.portfolio_capacity:
            raise ValueError("Terminal capacity must match the predeclared decision-information task")
        lower, upper = self.probability_bounds()
        if not np.any(self.active):
            return Recommendation((), (), True, "abstain_empty_confidence_set", 0., tuple(lower), tuple(upper))
        candidates = tuple(int(key) for key in np.flatnonzero(lower >= 1 - self.alpha + 1e-12))
        selected, value = best_portfolio(self.posterior_means(), candidates, q)
        status = "finite_family_conditional_recommendation" if selected else "abstain_no_certified_design"
        return Recommendation(selected, candidates, True, status, value, tuple(lower), tuple(upper))

    def regret_upper_bound(self, recommendation: Recommendation, q: int | None = None) -> float | None:
        """Complete-model, finite-family bound, including conservative omissions.

        On the simultaneous parameter-coverage event, the true feasible-only
        hypervolume regret cannot exceed this maximum over remaining models.
        This is a computable finite-family envelope, not a rate theorem.
        """
        q = self.portfolio_capacity if q is None else q
        if q != self.portfolio_capacity:
            raise ValueError("Regret capacity must match the predeclared task")
        if not np.any(self.active):
            return None
        values = []
        for h in np.flatnonzero(self.active):
            feasible = tuple(int(key) for key in np.flatnonzero(self._p[h] >= 1 - self.alpha))
            _, oracle = best_portfolio(self.family.means[h], feasible, q)
            selected = tuple(key for key in recommendation.keys if key in feasible)
            attained = hypervolume(self.family.means[h, list(selected), :2])
            values.append(max(0., oracle - attained))
        return max(values)


class GaussianEnvironment:
    """Simulation and independent evaluation boundary; never passed to select()."""
    def __init__(self, family: FiniteGaussianFamily, *, truth_index: int, seed: int,
                 regime: str = "correct_gaussian"):
        if type(truth_index) is not int or not 0 <= truth_index < family.hypothesis_count:
            raise ValueError("Unknown environment parameter")
        if regime not in ("correct_gaussian", "same_moments_tail_mixture"):
            raise ValueError("Unknown response regime")
        self._family, self._truth_index, self._seed, self._regime = family, truth_index, int(seed), regime
        self._used: set[int] = set()

    def _draw(self, key: int, count: int, stream: int) -> np.ndarray:
        if type(key) is not int or key not in self._family.keys:
            raise ValueError("Unknown exact design key")
        rng = np.random.default_rng(np.random.SeedSequence([self._seed, key, stream]))
        mean = self._family.means[self._truth_index, key]
        covariance = self._family.covariances[self._truth_index, key]
        noise = rng.multivariate_normal(np.zeros(3), covariance, size=count)
        if self._regime == "same_moments_tail_mixture":
            # A Gaussian scale mixture has the same means, variances and
            # correlations as the reference Gaussian, but different tails.
            scales = np.sqrt(rng.choice((.2, 1.8), size=count))
            noise *= scales[:, None]
        return mean + noise

    def observe(self, key: int) -> np.ndarray:
        if key in self._used:
            raise ValueError("Environment enforces one simulation per exact design")
        response = self._draw(key, 1, 0)[0]
        self._used.add(key)
        return response

    def evaluate(self, recommendation: Recommendation, *, q: int, alpha: float,
                 independent_draws: int = 2048) -> dict:
        # Frozen tuple is obtained before any evaluation data are generated.
        selected = tuple(recommendation.keys)
        mean = self._family.means[self._truth_index]
        z = (self._family.threshold - mean[:, 2]) / np.sqrt(self._family.covariances[self._truth_index, :, 2, 2])
        true_p = ndtr(z) if self._regime == "correct_gaussian" else .5 * ndtr(z / np.sqrt(.2)) + .5 * ndtr(z / np.sqrt(1.8))
        feasible = tuple(int(key) for key in np.flatnonzero(true_p >= 1 - alpha))
        oracle, oracle_hv = best_portfolio(mean, feasible, q)
        feasible_selected = tuple(key for key in selected if key in feasible)
        feasible_hv = hypervolume(mean[list(feasible_selected), :2])
        raw_hv = hypervolume(mean[list(selected), :2])
        independent = []
        for key in selected:
            responses = self._draw(key, independent_draws, 1)
            independent.append({"key": key, "draws": independent_draws,
                                "successes": int(np.count_nonzero(responses[:, 2] <= self._family.threshold)),
                                "objective_sample_mean": responses[:, :2].mean(axis=0).tolist()})
        return {"regime": self._regime, "reference_parameter_index": self._truth_index,
                "truth_in_declared_family": self._regime == "correct_gaussian",
                "true_probabilities": true_p.tolist(), "true_feasible_keys": list(feasible),
                "oracle_keys": list(oracle), "oracle_hypervolume": oracle_hv,
                "selected_keys": list(selected), "unsafe_selected_keys": [key for key in selected if key not in feasible],
                "any_unsafe_recommendation": any(key not in feasible for key in selected),
                "abstained": not selected, "portfolio_size": len(selected),
                "true_raw_hypervolume": raw_hv, "true_feasible_only_hypervolume": feasible_hv,
                "feasible_hypervolume_regret": max(0., oracle_hv - feasible_hv),
                "independent_evaluation": independent,
                "coverage_claim_applies": self._regime == "correct_gaussian"}
