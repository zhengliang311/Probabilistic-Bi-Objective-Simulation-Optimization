"""Independent contracts for the predeclared five-control budget problem.

These are correctness fixtures, not a random performance panel. Simulated
values check stream identity, invalid requests and duplicate reservation only.
The full finite geometry uses an independent high-precision Gaussian
percentile and exhaustive portfolios on the integer objective frontier;
it does not call the production hypervolume routine to form expected values.
"""
from dataclasses import replace
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations, product
import math

import mpmath as mp
import numpy as np
import pytest

from research_v3.medium_budget_problem import (
    MediumBudgetProblem, RawSampler, WORLD_PARAMETERS, Z_HIGH, Z_LOW,
    classify_truth, fixed_order, make_problem,
)


@pytest.fixture(scope='module')
def problem():
    return make_problem()


def integer_formula(row):
    a, r, b, d, h = row
    return (
        F(-100+3*a-6*r-5*b-4*d-3*h, 200),
        F(208+4*a-a*a-8*r-6*b-7*d-4*h, 400),
        (F(24+55*a+12*r+8*b+8*d+6*h, 400),
         F(244-55*a+8*r+12*b+6*d+8*h, 400)),
    )


def rational_mp(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def independent_feasible(problem, theta, variance):
    """High precision comparison; independent of production CDF and squares."""
    with mp.workdps(90):
        percentile = mp.sqrt(2)*mp.erfinv(mp.mpf('0.8'))
        variance_root = mp.sqrt(rational_mp(variance))
        distances = [rational_mp(m)+rational_mp(theta)
                     + percentile*rational_mp(s)*variance_root
                     for m, s in zip(problem.means, problem.scales)]
        # Actual fixed worlds must be separated from the mathematical boundary.
        # This is a numerical cross-check, not a replacement for outward CDF.
        assert min(abs(value) for value in distances) > mp.mpf('1e-25')
        return tuple(k for k, value in enumerate(distances) if value <= 0)


@lru_cache(maxsize=None)
def exhaustive_lattice_optimum(objectives, eligible, capacity=3):
    """Enumerate every subset of the exact nondominated objective frontier.

    A column map defines the canonical representative of coincident points;
    every retained candidate is separately checked against all column minima.
    Integer union area uses rectangle inclusion-exclusion, not the producer's
    convex-hull dynamic program. There are no response data or fitted models.
    """
    pairs = {}
    for key in eligible:
        xx, yy = objectives[key]
        assert (400*xx).denominator == (400*yy).denominator == 1
        pair = (int(400*xx), int(400*yy))
        if pair not in pairs or key < pairs[pair]:
            pairs[pair] = key
    column_minima = {}
    for (x, y), key in pairs.items():
        candidate = y, key
        if x not in column_minima or candidate < column_minima[x]:
            column_minima[x] = candidate
    frontier = []
    for x, (y, key) in column_minima.items():
        if not any(other_x < x and other_y <= y
                   for other_x, (other_y, _) in column_minima.items()):
            frontier.append((key, x, y))
    frontier.sort()
    best, selected = 0, ()
    for count in range(1, min(capacity, len(frontier))+1):
        for rows in combinations(frontier, count):
            area = 0
            for overlap_count in range(1, count+1):
                for overlap in combinations(rows, overlap_count):
                    area += ((-1)**(overlap_count+1)
                             *(400-max(row[1] for row in overlap))
                             *(400-max(row[2] for row in overlap)))
            keys = tuple(row[0] for row in rows)
            if area > best or area == best and keys < selected:
                best, selected = area, keys
    return F(best, 160000), selected, len(frontier)


def test_all_full_integer_controls_and_exact_normalized_formula(problem):
    expected = tuple(product(range(5), repeat=5))
    assert problem.controls == expected
    assert len(set(problem.controls)) == 3125
    assert len(problem.means) == len(problem.scales) == len(problem.objectives) == 3125
    for key, row in enumerate(expected):
        m, s, objectives = integer_formula(row)
        assert (problem.means[key], problem.scales[key], problem.objectives[key]) == (m, s, objectives)
        assert all(isinstance(value, F) for value in (m, s, *objectives))
    assert min(problem.means) == F('-0.86')
    assert max(problem.means) == F('-0.44')
    assert (min(problem.scales), max(problem.scales)) == (F('.27'), F('.53'))
    for axis in range(2):
        values = [pair[axis] for pair in problem.objectives]
        assert (min(values), max(values)) == (F('.06'), F('.95'))
    assert problem.theta_bounds == (F('-.2'), F('.3'))
    assert problem.variance_bounds == (F('.5'), F('1.6'))
    assert problem.capacity == 3
    assert WORLD_PARAMETERS == ((F('-.05'), F(1)), (F('.10'), F(1)), (F('.20'), F(1)))


@pytest.mark.parametrize('axis', range(5))
def test_each_control_has_actual_effect_on_all_adjacent_levels(problem, axis):
    lookup = {row: key for key, row in enumerate(problem.controls)}
    examined = 0
    for row, key in lookup.items():
        if row[axis] == 4:
            continue
        adjacent = list(row)
        adjacent[axis] += 1
        other = lookup[tuple(adjacent)]
        delta_m = problem.means[other]-problem.means[key]
        delta_s = problem.scales[other]-problem.scales[key]
        delta_f = tuple(problem.objectives[other][j]-problem.objectives[key][j] for j in range(2))
        assert delta_m and delta_s and all(delta_f)
        if axis == 0:
            assert delta_m > 0 and delta_f[0] > 0 and delta_f[1] < 0
        else:
            assert delta_m < 0 and delta_s < 0 and all(value > 0 for value in delta_f)
        examined += 1
    assert examined == 2500


def test_distinct_controls_do_not_duplicate_entire_observation_and_objective_law(problem):
    signatures = tuple(zip(problem.means, problem.scales, problem.objectives))
    assert len(set(signatures)) == 3125


def test_predeclared_order_is_complete_fixed_and_prefixes_are_nested(problem):
    order = fixed_order(problem)
    expected = tuple(map(int, np.random.Generator(np.random.PCG64(
        np.random.SeedSequence([20260909, 3125, 5]))).permutation(3125)))
    assert order == expected == fixed_order(make_problem())
    assert set(order) == set(range(3125))
    assert all(type(key) is int for key in order)
    for budget, fraction in ((60, F(12, 625)), (240, F(48, 625)), (960, F(192, 625))):
        assert len(set(order[:budget])) == budget
        assert F(budget, len(order)) == fraction
    assert set(order[:60]) < set(order[:240]) < set(order[:960])
    precisions = [sum((1/problem.scales[k]**2 for k in order[:n]), F(0)) for n in (60, 240, 960)]
    assert precisions[0] < precisions[1] < precisions[2]


@pytest.mark.parametrize('theta,variance', WORLD_PARAMETERS+((F('.3'), F('1.6')),))
def test_all_truth_labels_and_optimum_against_independent_geometry(problem, theta, variance):
    result = classify_truth(problem, theta, variance)
    eligible = independent_feasible(problem, theta, variance)
    expected_value, expected_keys, frontier_size = exhaustive_lattice_optimum(problem.objectives, eligible)
    assert result['uncertain_keys'] == []
    assert result['feasible_keys'] == result['possibly_feasible_keys'] == list(eligible)
    assert F(result['optimum_lower_exact']) == F(result['optimum_upper_exact']) == expected_value > 0
    assert result['optimizer_keys'] == list(expected_keys)
    assert set(expected_keys) <= set(eligible) and 1 <= len(expected_keys) <= 3
    assert frontier_size > 3


def test_theta_worlds_have_nested_feasible_sets_without_noise_change(problem):
    feasible = [set(independent_feasible(problem, theta, variance)) for theta, variance in WORLD_PARAMETERS]
    assert feasible[2] < feasible[1] < feasible[0]
    assert all(variance == 1 for _, variance in WORLD_PARAMETERS)
    prior = set(independent_feasible(problem, F('.3'), F('1.6')))
    assert prior < feasible[2]


def test_positive_prior_quality_is_a_real_zero_observation_baseline(problem):
    prior = classify_truth(problem, F('.3'), F('1.6'))
    keys = tuple(problem.controls.index((a, 4, 4, 4, 4)) for a in (0, 2, 4))
    assert set(keys) <= set(prior['feasible_keys'])
    assert tuple(problem.objectives[k] for k in keys) == (
        (F('.4'), F('.95')), (F('.675'), F('.675')), (F('.95'), F('.4')))
    # Direct three-rectangle inclusion-exclusion with exact objectives.
    hv = sum(((-1)**(count+1)*(1-max(problem.objectives[k][0] for k in group))
              *(1-max(problem.objectives[k][1] for k in group))
              for count in (1, 2, 3) for group in combinations(keys, count)), F(0))
    assert hv == F(213, 1600)
    assert F(prior['optimum_lower_exact']) >= hv


def tiny_problem():
    midpoint = (Z_LOW+Z_HIGH)/2
    return MediumBudgetProblem(tuple((k,) for k in range(6)),
        (-F(10), -F(10), F(10), -midpoint, F(0), -F(10)),
        (F(1),)*6,
        ((F(1, 5), F(4, 5)), (F(4, 5), F(1, 5)), (F(0), F(0)),
         (F(1, 5), F(1, 5)), (F(0), F(0)), (F(1, 5), F(4, 5))),
        theta_bounds=(F(-1), F(1)), variance_bounds=(F(1), F(1)))


def test_small_geometry_preserves_uncertain_boundary_and_negative_square_sign():
    fixture = tiny_problem()
    result = classify_truth(fixture, F(0), F(1))
    assert result['feasible_keys'] == [0, 1, 5]
    assert result['possibly_feasible_keys'] == [0, 1, 3, 5]
    assert result['uncertain_keys'] == [3]
    assert result['optimizer_keys'] == [0, 1]  # duplicate goal keeps smallest key
    lower, _, _ = exhaustive_lattice_optimum(fixture.objectives, (0, 1, 5))
    upper, _, _ = exhaustive_lattice_optimum(fixture.objectives, (0, 1, 3, 5))
    assert F(result['optimum_lower_exact']) == lower == F(7, 25)
    assert F(result['optimum_upper_exact']) == upper == F(16, 25)
    # Positive mean must not become feasible merely by squaring a negative RHS.
    assert 2 not in result['possibly_feasible_keys'] and 4 not in result['possibly_feasible_keys']


def test_empty_truth_geometry_returns_no_optimizer():
    fixture = replace(tiny_problem(), means=(F(10),)*6)
    result = classify_truth(fixture, F(0), F(1))
    assert result['feasible_keys'] == result['possibly_feasible_keys'] == result['optimizer_keys'] == []
    assert F(result['optimum_lower_exact']) == F(result['optimum_upper_exact']) == 0


@pytest.mark.parametrize('theta,variance', ((F('-.201'), F(1)), (F('.301'), F(1)),
    (F(0), F('.499')), (F(0), F('1.601')), (False, F(1)), (0.1, F(1)), (F(0), True), (F(0), 1.0)))
def test_parameter_type_and_domain_rejection(problem, theta, variance):
    with pytest.raises((TypeError, ValueError)):
        classify_truth(problem, theta, variance)
    with pytest.raises((TypeError, ValueError)):
        RawSampler(problem, theta, variance, 0, 0)


@pytest.mark.parametrize('world,seed', ((-1, 0), (True, 0), (1.0, 0), (0, -1), (0, False), (0, 1.0)))
def test_stream_identifiers_are_exact_nonnegative_integers(problem, world, seed):
    with pytest.raises((TypeError, ValueError)):
        RawSampler(problem, F(0), F(1), world, seed)


@pytest.mark.parametrize('world,seed', ((0, 0), (1, 0), (2, 63)))
def test_sampler_matches_independently_constructed_declared_stream(problem, world, seed):
    theta, variance = WORLD_PARAMETERS[world]
    sampler = RawSampler(problem, theta, variance, world, seed)
    expected_rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20260909, 731094, world, seed])))
    for key in fixed_order(problem)[:4]:
        expected = float(problem.means[key]+theta)+math.sqrt(float(variance))*float(problem.scales[key])*float(expected_rng.standard_normal())
        assert sampler.observe(key) == expected


@pytest.mark.parametrize('bad_key', (-1, 3125, 1.0, True, np.int64(1), '1'))
def test_invalid_key_does_not_advance_stream(problem, bad_key):
    sampler = RawSampler(problem, F(0), F(1), 0, 9)
    reference = RawSampler(problem, F(0), F(1), 0, 9)
    with pytest.raises(ValueError):
        sampler.observe(bad_key)
    assert sampler.observe(0) == reference.observe(0)


def test_duplicate_rejected_before_random_stream_advances(problem):
    sampler = RawSampler(problem, F(0), F(1), 0, 17)
    reference = RawSampler(problem, F(0), F(1), 0, 17)
    assert sampler.observe(3) == reference.observe(3)
    with pytest.raises(ValueError):
        sampler.observe(3)
    assert sampler.observe(4) == reference.observe(4)


def test_nonfinite_call_reserves_key_and_cannot_be_silently_replaced(problem):
    class NonfiniteGenerator:
        def standard_normal(self):
            return float('inf')
    sampler = RawSampler(problem, F(0), F(1), 0, 21)
    sampler._rng = NonfiniteGenerator()
    with pytest.raises(ArithmeticError):
        sampler.observe(6)
    with pytest.raises(ValueError):
        sampler.observe(6)


def test_random_generator_failure_also_reserves_key(problem):
    class FailingGenerator:
        def standard_normal(self):
            raise RuntimeError('Synthetic correctness fixture')
    sampler = RawSampler(problem, F(0), F(1), 0, 22)
    sampler._rng = FailingGenerator()
    with pytest.raises(RuntimeError):
        sampler.observe(7)
    with pytest.raises(ValueError):
        sampler.observe(7)
