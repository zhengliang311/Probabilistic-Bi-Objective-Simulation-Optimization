"""Public two-parameter Gaussian mechanism and separate analytical evaluator.

The fixed domain has 32 full integer designs. The unknown parameters are a
common location shift theta and a positive variance multiplier v. No learning,
sampling-policy choice, confidence calculation, or study execution is included.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
import math
import numbers

import numpy as np


def _fraction(value):
    if isinstance(value, bool) or not isinstance(value, (F, int, str)):
        raise TypeError('Model parameters must be explicit Fraction, integer, or rational string')
    return F(value)


@dataclass(frozen=True)
class LocationScalePublicProblem:
    keys: tuple[int, ...]
    controls: tuple[tuple[int, int], ...]
    means: tuple[F, ...]
    standard_deviations: tuple[F, ...]
    objectives: tuple[tuple[F, F], ...]
    theta_bounds: tuple[F, F]
    variance_multiplier_bounds: tuple[F, F]
    anchor_parameters: tuple[tuple[F, F], ...]
    corner_parameters: tuple[tuple[F, F], ...]
    threshold: F = F(0)
    alpha: F = F(1, 10)
    capacity: int = 3
    reference: tuple[F, F] = (F(1), F(1))

    @property
    def offsets(self):
        return self.means

    @property
    def scales(self):
        return self.standard_deviations

    @property
    def minimum_probability(self):
        return 1-self.alpha

    def validate_key(self, key):
        if isinstance(key, bool) or not isinstance(key, numbers.Integral):
            raise ValueError('A full design index must be an integer without rounding')
        key = int(key)
        if not 0 <= key < len(self.keys) or self.keys[key] != key:
            raise ValueError('Unknown full design index')
        return key

    def key_from_controls(self, controls):
        values = tuple(controls)
        if len(values) != 2 or any(isinstance(x, bool) or not isinstance(x, numbers.Integral) for x in values):
            raise ValueError('The full design is an exact pair of integer controls')
        key = 4*int(values[0])+int(values[1])
        key = self.validate_key(key)
        if self.controls[key] != tuple(int(x) for x in values):
            raise ValueError('Control coordinates do not describe a valid design')
        return key


def make_location_scale_problem():
    controls = tuple(product(range(8), range(4)))
    means, scales, objectives = [], [], []
    for i, j in controls:
        u, r = F(i, 7), F(j, 3)
        means.append(-F(31, 50)-F(13, 100)*r+F(3, 50)*u)
        scales.append(F(53, 100)-F(9, 50)*u-F(2, 25)*r)
        objectives.append((F(1, 20)+F(3, 4)*u+F(3, 20)*r,
                           F(1, 20)+F(3, 4)*(1-u)+F(3, 20)*r))
    return LocationScalePublicProblem(
        keys=tuple(range(32)), controls=controls,
        means=tuple(means), standard_deviations=tuple(scales), objectives=tuple(objectives),
        theta_bounds=(F(-1, 5), F(3, 10)), variance_multiplier_bounds=(F(1, 2), F(8, 5)),
        anchor_parameters=tuple(product((F(-1, 20), F(1, 10), F(1, 5)), (F(3, 5), F(1), F(7, 5)))),
        corner_parameters=tuple(product((F(-1, 20), F(1, 5)), (F(3, 5), F(7, 5)))))


def _parameters(problem, theta, variance_multiplier):
    theta, variance_multiplier = _fraction(theta), _fraction(variance_multiplier)
    if not problem.theta_bounds[0] <= theta <= problem.theta_bounds[1]:
        raise ValueError('Location parameter is outside the declared compact domain')
    if not problem.variance_multiplier_bounds[0] <= variance_multiplier <= problem.variance_multiplier_bounds[1]:
        raise ValueError('Variance multiplier is outside the declared compact domain')
    return theta, variance_multiplier


class RawLocationScaleSampler:
    """One original Gaussian response per design, with no evaluator methods.

    In-memory duplicate protection does not provide durable process recovery;
    a study runner must persist a reservation before invoking observe.
    """
    def __init__(self, problem, theta, variance_multiplier, *, seed):
        self._problem = problem
        self._theta, self._variance_multiplier = _parameters(problem, theta, variance_multiplier)
        if isinstance(seed, bool) or not isinstance(seed, numbers.Integral) or seed < 0:
            raise ValueError('A simulation stream seed must be a nonnegative integer')
        self._seed = int(seed)
        self._used = set()

    @property
    def attempted_calls(self):
        return len(self._used)

    def observe(self, key):
        key = self._problem.validate_key(key)
        if key in self._used:
            raise ValueError('Repeated full integer design')
        self._used.add(key)
        rng = np.random.default_rng(np.random.SeedSequence([731093, self._seed, key]))
        response = (float(self._problem.means[key]+self._theta)
                    + math.sqrt(float(self._variance_multiplier))*float(self._problem.standard_deviations[key])
                    * float(rng.standard_normal()))
        if not math.isfinite(response):
            raise FloatingPointError('Nonfinite original Gaussian response')
        return response

    simulate = observe


def exact_hypervolume(objectives, keys, reference=(F(1), F(1))):
    area, previous = F(0), reference[1]
    for key in sorted(keys, key=lambda k: (objectives[k][0], objectives[k][1], k)):
        first, second = objectives[key]
        if first < reference[0] and second < previous:
            area += (reference[0]-first)*(previous-second)
            previous = second
    return area


@lru_cache(maxsize=4)
def _portfolio_catalog(objectives, capacity, reference):
    rows = [((), F(0))]
    for size in range(1, min(capacity, len(objectives))+1):
        for keys in combinations(range(len(objectives)), size):
            rows.append((keys, exact_hypervolume(objectives, keys, reference)))
    return tuple(rows)


class LocationScaleEvaluator:
    """Analytical truth; construct separately from any learning procedure."""
    def __init__(self, problem, theta, variance_multiplier):
        self.problem = problem
        self.theta, self.variance_multiplier = _parameters(problem, theta, variance_multiplier)

    def truth(self):
        mean = [float(x+self.theta) for x in self.problem.means]
        variance = [float(self.variance_multiplier*x*x) for x in self.problem.standard_deviations]
        sd = [math.sqrt(x) for x in variance]
        probability = [.5*math.erfc(-(float(self.problem.threshold)-m)/s/math.sqrt(2))
                       for m, s in zip(mean, sd)]
        return {'mean':mean, 'variance':variance, 'standard_deviation':sd,
                'probability':probability,
                'objectives':[[float(x),float(y)] for x,y in self.problem.objectives]}

    def all_optimal_portfolios(self, minimum_probability=None):
        level = float(self.problem.minimum_probability if minimum_probability is None else _fraction(minimum_probability))
        if not 0 < level < 1:
            raise ValueError('A minimum success probability must be strictly between zero and one')
        probability = self.truth()['probability']
        eligible = frozenset(k for k,p in enumerate(probability) if p >= level)
        best, winners = F(0), []
        for keys, value in _portfolio_catalog(self.problem.objectives, self.problem.capacity, self.problem.reference):
            if not all(k in eligible for k in keys):
                continue
            if value > best:
                best, winners = value, [keys]
            elif value == best:
                winners.append(keys)
        winners = tuple(sorted(winners))
        return {'eligible_keys':tuple(sorted(eligible)), 'optimal_portfolios':winners,
                'representative':winners[0], 'hypervolume':best,
                'probabilities':tuple(probability),
                'probability_computation':'ordinary_float64_analytical_Gaussian_CDF',
                'objective_computation':'exact_rational_hypervolume_and_all_exact_ties'}
