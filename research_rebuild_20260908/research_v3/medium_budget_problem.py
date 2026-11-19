"""Five finite synthetic controls with known response shape, two unknown parameters.

This favorable-structure family diagnoses budget and inference. It is not an
unknown five-dimensional response-surface learning benchmark or an engineering
calibration. Truth is supplied only to a separate sampler/evaluation stage.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
import math

import numpy as np

from .certified_numeric import Interval, normal_cdf_interval
from .budget_hypervolume import optimal_hypervolume

Z_LOW = F('1.281551565544')
Z_HIGH = F('1.281551565545')
WORLD_PARAMETERS = ((F('-0.05'), F(1)), (F('0.10'), F(1)), (F('0.20'), F(1)))


def _parameters(problem, theta, variance):
    if any(isinstance(x, bool) or not isinstance(x, (F, int, str)) for x in (theta, variance)):
        raise TypeError('Parameters require exact rational, integer, or string input')
    theta, variance = F(theta), F(variance)
    if not problem.theta_bounds[0] <= theta <= problem.theta_bounds[1] or not problem.variance_bounds[0] <= variance <= problem.variance_bounds[1]:
        raise ValueError('World outside public parameter family')
    return theta, variance


@dataclass(frozen=True)
class MediumBudgetProblem:
    controls: tuple
    means: tuple
    scales: tuple
    objectives: tuple
    theta_bounds: tuple = (F('-0.2'), F('0.3'))
    variance_bounds: tuple = (F('0.5'), F('1.6'))
    capacity: int = 3


def make_problem():
    controls = tuple(product(range(5), repeat=5))
    means, scales, objectives = [], [], []
    for row in controls:
        a, r, b, d, h = (F(x, 4) for x in row)
        means.append(F('-.50')+F('.06')*a-F('.12')*r-F('.10')*b-F('.08')*d-F('.06')*h)
        scales.append(F('.52')-F('.08')*r-F('.06')*b-F('.07')*d-F('.04')*h+F('.04')*a*(1-a))
        objectives.append((F('.06')+F('.55')*a+F('.12')*r+F('.08')*b+F('.08')*d+F('.06')*h,
                           F('.06')+F('.55')*(1-a)+F('.08')*r+F('.12')*b+F('.06')*d+F('.08')*h))
    return MediumBudgetProblem(controls, tuple(means), tuple(scales), tuple(objectives))


def fixed_order(problem):
    return tuple(int(k) for k in np.random.default_rng(np.random.SeedSequence(
        [20260909, 3125, 5])).permutation(len(problem.controls)))


def _risk_leq_zero(mean, scale, theta, variance, z):
    right = -mean-theta
    return right >= 0 and z*z*scale*scale*variance <= right*right


def classify_truth(problem, theta, variance):
    """Exact classification using a rigorously bracketed Gaussian percentile."""
    if F(normal_cdf_interval(Interval.point(Z_LOW)).hi) >= F(9, 10):
        raise ArithmeticError('Gaussian percentile lower endpoint failed')
    if F(normal_cdf_interval(Interval.point(Z_HIGH)).lo) < F(9, 10):
        raise ArithmeticError('Gaussian percentile upper endpoint failed')
    theta, variance = _parameters(problem, theta, variance)
    proven, possible, uncertain = [], [], []
    for key, (mean, scale) in enumerate(zip(problem.means, problem.scales)):
        safe = _risk_leq_zero(mean, scale, theta, variance, Z_HIGH)
        maybe = _risk_leq_zero(mean, scale, theta, variance, Z_LOW)
        if safe:
            proven.append(key)
        if maybe:
            possible.append(key)
        if maybe and not safe:
            uncertain.append(key)
    lower, keys = optimal_hypervolume(problem.objectives, tuple(proven), problem.capacity)
    upper, _ = optimal_hypervolume(problem.objectives, tuple(possible), problem.capacity)
    return {'theta': str(theta), 'variance': str(variance), 'feasible_keys': proven,
            'possibly_feasible_keys': possible, 'uncertain_keys': uncertain,
            'optimum_lower_exact': str(lower), 'optimum_upper_exact': str(upper),
            'optimizer_keys': list(keys), 'classification': 'rational_percentile_bracket_and_exact_squared_inequalities',
            'z_interval': [str(Z_LOW), str(Z_HIGH)]}


class RawSampler:
    """One original Gaussian scalar response per distinct design per run."""
    def __init__(self, problem, theta, variance, world_index, seed):
        theta, variance = _parameters(problem, theta, variance)
        if any(type(x) is not int or x < 0 for x in (world_index, seed)):
            raise ValueError('World and stream indices must be exact nonnegative integers')
        self._problem, self._theta, self._variance = problem, theta, variance
        self._rng = np.random.default_rng(np.random.SeedSequence([20260909, 731094, world_index, seed]))
        self._used = set()

    def observe(self, key):
        if type(key) is not int or not 0 <= key < len(self._problem.controls) or key in self._used:
            raise ValueError('Each full integer design can be sampled only once per run')
        self._used.add(key)
        value = float(self._problem.means[key]+self._theta)+math.sqrt(float(self._variance))*float(
            self._problem.scales[key])*float(self._rng.standard_normal())
        if not math.isfinite(value):
            raise ArithmeticError('Nonfinite response')
        return value
