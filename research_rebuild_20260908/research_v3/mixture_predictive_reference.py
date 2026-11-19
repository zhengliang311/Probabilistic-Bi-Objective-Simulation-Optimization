"""A normalized finite mixture numerator for a continuous Gaussian denominator.

The public 5-by-3 tensor nodes define only the predictable density q. The
confidence parameter space is the entire continuous theta/variance rectangle,
handled by the unchanged profiled box implementation. Midpoint-based,
integer-mass weights are not claimed to be exact Bayesian posterior weights.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F
from itertools import product

from .certified_numeric import Interval
from .location_scale_reference import LocationScaleReferenceLearner, _rational


@dataclass(frozen=True)
class _MixtureStatistics:
    count: int
    precision: F
    weighted_location: F
    weighted_square: F
    cumulative_log_h_lower: F
    cumulative_log_h_upper: F
    denominator_rounding_error_bound: F

    @property
    def predictive_square_loss(self) -> F:
        # Compatibility with the inherited global profile, not a squared loss.
        return -self.cumulative_log_h_lower

    @property
    def rounding_error_bound(self) -> F:
        return self.denominator_rounding_error_bound

    def as_dict(self) -> dict:
        return {"count": self.count, "precision": str(self.precision),
                "weighted_location": str(self.weighted_location), "weighted_square": str(self.weighted_square),
                "cumulative_log_h_lower": str(self.cumulative_log_h_lower),
                "cumulative_log_h_upper": str(self.cumulative_log_h_upper),
                "denominator_rounding_error_bound": str(self.denominator_rounding_error_bound),
                "profile_formula": "n/2*log(v)+SSE_mid(theta)/(2*v)+cumulative_log_h_lower-denominator_rounding_error_bound"}


class MixturePredictiveReferenceLearner(LocationScaleReferenceLearner):
    node_shape = (5, 3)
    weight_precision_bits = 48
    relative_score_cutoff = F(-64)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        theta_values = tuple(self.theta_bounds[0] + F(index, 4) * (self.theta_bounds[1] - self.theta_bounds[0]) for index in range(5))
        variance_values = tuple(self.variance_multiplier_bounds[0] + F(index, 2) * (self.variance_multiplier_bounds[1] - self.variance_multiplier_bounds[0]) for index in range(3))
        self.prediction_nodes = tuple(product(theta_values, variance_values))
        self._node_log_variances = tuple(Interval.point(variance).log() for _, variance in self.prediction_nodes)
        self._node_quadratic_losses = [F(0)] * 15
        self._integer_masses = (2**self.weight_precision_bits,) * 15
        self._weights = (F(1, 15),) * 15
        self._statistics = _MixtureStatistics(0, F(0), F(0), F(0), F(0), F(0), F(0))
        self._last_predictive_factor = None
        self._last_weight_update = None
        self._small_exponential_upper = Interval.point(self.relative_score_cutoff).exp().hi

    def _nodes_as_dicts(self) -> list[dict]:
        return [{"theta": str(theta), "variance_multiplier": str(variance)} for theta, variance in self.prediction_nodes]

    def prepare(self, key: int) -> dict:
        if type(key) is not int or not 0 <= key < len(self.means):
            raise ValueError("Unknown exact integer design key")
        if self._pending is not None:
            raise RuntimeError("The preceding prepared response remains unresolved")
        if key in self._reserved:
            raise ValueError("A reserved online design cannot be repeated")
        if any(weight < 0 for weight in self._weights) or sum(self._weights, F(0)) != 1:
            raise ArithmeticError("Predictive mixture weights must be exactly normalized nonnegative rationals")
        self._reserved.add(key)
        self._pending = (key, tuple(self._weights))
        return {"key": key, "predictive_numerator": "normalized_15_node_gaussian_mixture",
                "known_offset": str(self.means[key]), "known_relative_sd": str(self.standard_deviations[key]),
                "prediction_nodes": self._nodes_as_dicts(), "prediction_weights": [str(weight) for weight in self._weights],
                "prediction_integer_masses": list(self._integer_masses), "weights_sum_exact": "1",
                "prediction_uses_only_prior_observations": True}

    def _log_sum_factor(self, node_intervals: list[tuple[int, F, F]]) -> dict:
        """Stable enclosure of log(sum exp(node log intervals)), using an exact shift."""
        shift = max(lower for _, lower, _ in node_intervals)
        total = Interval.point(0)
        details = []
        for index, lower, upper in node_intervals:
            shifted_lower, shifted_upper = lower - shift, upper - shift
            if shifted_upper < self.relative_score_cutoff:
                contribution = Interval(Decimal(0), self._small_exponential_upper)
                small_term_bound = True
            else:
                shifted = Interval(Interval.point(shifted_lower).lo, Interval.point(shifted_upper).hi)
                contribution = shifted.exp()
                small_term_bound = False
            total = total + contribution
            details.append({"node_index": index, "log_component_lower": str(lower), "log_component_upper": str(upper),
                            "small_term_bound_used": small_term_bound})
        # At least one shifted component has an exact lower logarithm of zero.
        if total.lo < 1:
            raise ArithmeticError("Stable mixture lower sum unexpectedly fell below one")
        log_total = total.log()
        lower, upper = shift + F(log_total.lo), shift + F(log_total.hi)
        return {"exact_shift": str(shift), "scaled_sum_interval": [str(total.lo), str(total.hi)],
                "log_sum_interval": [str(lower), str(upper)], "node_log_intervals": details}

    def _predictive_factor(self, centered: F, radius: F, relative_variance: F, weights: tuple[F, ...]) -> dict:
        minimum_components, maximum_components = [], []
        for index, ((theta, variance), weight, log_variance) in enumerate(zip(self.prediction_nodes, weights, self._node_log_variances)):
            if weight == 0:
                continue
            log_weight = Interval.point(weight).log()
            offset_lower = F(log_weight.lo) - F(log_variance.hi) / 2
            offset_upper = F(log_weight.hi) - F(log_variance.lo) / 2
            largest_distance = max(abs(centered - radius - theta), abs(centered + radius - theta))
            smallest_distance = max(F(0), abs(centered - theta) - radius)
            negative_large_square = -largest_distance**2 / (2 * variance * relative_variance)
            negative_small_square = -smallest_distance**2 / (2 * variance * relative_variance)
            minimum_components.append((index, offset_lower + negative_large_square, offset_upper + negative_large_square))
            maximum_components.append((index, offset_lower + negative_small_square, offset_upper + negative_small_square))
        lower_formula = self._log_sum_factor(minimum_components)
        upper_formula = lower_formula if radius == 0 else self._log_sum_factor(maximum_components)
        return {"log_h_response_interval": [lower_formula["log_sum_interval"][0], upper_formula["log_sum_interval"][1]],
                "component_minima_sum": lower_formula, "component_maxima_sum": upper_formula,
                "factor_definition": "q(G|x)=h(G)/(sqrt(2*pi)*s(x)); node minima sum gives lower, node maxima sum gives upper",
                "weights_used": [str(weight) for weight in weights]}

    def _update_weights(self) -> None:
        count = self.observed_count
        score_representatives = []
        for log_variance, quadratic in zip(self._node_log_variances, self._node_quadratic_losses):
            log_midpoint = (F(log_variance.lo) + F(log_variance.hi)) / 2
            score_representatives.append(-F(count, 2) * log_midpoint - quadratic)
        maximum = max(score_representatives)
        relatives = [score - maximum for score in score_representatives]
        scale = 2**self.weight_precision_bits
        masses = []
        for relative in relatives:
            if relative < self.relative_score_cutoff:
                mass = 0
            elif relative == 0:
                mass = scale
            else:
                exponential = Interval.point(relative).exp()
                representative = (F(exponential.lo) + F(exponential.hi)) / 2
                scaled = scale * representative
                mass = scaled.numerator // scaled.denominator
            masses.append(mass)
        total = sum(masses)
        if total < scale or any(mass < 0 for mass in masses):
            raise ArithmeticError("The stable weight update lost all positive integer mass")
        self._integer_masses = tuple(masses)
        self._weights = tuple(F(mass, total) for mass in masses)
        self._last_weight_update = {"relative_log_score_representatives": [str(value) for value in relatives],
            "integer_masses": list(masses), "integer_mass_sum": total, "precision_bits": self.weight_precision_bits,
            "relative_score_cutoff": str(self.relative_score_cutoff), "exact_weight_sum": str(sum(self._weights, F(0))),
            "semantics": "recomputed_from_uniform_initial_node_prior_and_all_midpoint_losses; deterministic_quantized_predictive_weights_not_exact_Bayesian_posterior"}

    def observe_interval(self, key: int, midpoint, radius) -> dict:
        if self._pending is None or type(key) is not int or key != self._pending[0]:
            raise ValueError("A matching normalized mixture prediction must precede the response")
        midpoint, radius = _rational(midpoint), _rational(radius)
        if radius < 0:
            raise ValueError("The known response-interval radius must be nonnegative")
        weights = self._pending[1]
        centered = midpoint - self.means[key]
        relative_variance = self.standard_deviations[key]**2
        factor = self._predictive_factor(centered, radius, relative_variance, weights)
        log_h_lower, log_h_upper = (F(value) for value in factor["log_h_response_interval"])
        denominator_error = radius * max(abs(centered - endpoint) for endpoint in self.theta_bounds) / (self.variance_multiplier_bounds[0] * relative_variance)
        old = self._statistics
        self._statistics = _MixtureStatistics(old.count + 1, old.precision + 1 / relative_variance,
            old.weighted_location + centered / relative_variance, old.weighted_square + centered**2 / relative_variance,
            old.cumulative_log_h_lower + log_h_lower, old.cumulative_log_h_upper + log_h_upper,
            old.denominator_rounding_error_bound + denominator_error)
        self._history.append(self._statistics)
        for index, (theta, variance) in enumerate(self.prediction_nodes):
            self._node_quadratic_losses[index] += (centered - theta)**2 / (2 * variance * relative_variance)
        self._pending = None
        self._probability_cache = None
        self._last_predictive_factor = factor
        self._update_weights()
        self._refine_cover()
        return self.state()

    def state(self) -> dict:
        result = super().state()
        result.update({"predictive_numerator": "normalized_public_5_by_3_gaussian_mixture",
            "prediction_nodes": self._nodes_as_dicts(), "next_prediction_weights": [str(weight) for weight in self._weights],
            "next_prediction_integer_masses": list(self._integer_masses),
            "node_cumulative_quadratic_losses": [str(value) for value in self._node_quadratic_losses],
            "last_predictive_factor": self._last_predictive_factor, "last_weight_update": self._last_weight_update,
            "prediction_node_role": "predictive_density_only; confidence_parameter_space_remains_the_complete_continuous_domain",
            "weight_rule": "48_bit_integer_masses_from_stabilized_midpoint_likelihood_scores; cutoff_minus64; exact_rational_normalization",
            "profile_compatibility": "internal predictive_square_loss property equals negative cumulative_log_h_lower; it is not a squared loss"})
        return result
