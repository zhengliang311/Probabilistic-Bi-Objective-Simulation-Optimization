from itertools import product
from math import sqrt

import numpy as np
import pytest

from research_v4.problem import EvaluationBudget
from research_v4.statistics import ReplicateStatistics
from research_v4.tan_benchmarks import TanBenchmark


@pytest.mark.parametrize("name", ["RZDT1", "RZDT2", "RZDT5"])
def test_discrete_reference_matches_independent_exhaustive_two_dimensional_front(name):
    # Detect an incorrect dominance reduction or chance threshold without
    # enumerating the production five-dimensional domain.
    problem = TanBenchmark(name, dimension=2)
    per_first = {}
    for x in product(*problem.domain.levels):
        if problem.violation_probability(x) <= 0.05:
            f = problem.mean_response(x)
            previous = per_first.get(x[0])
            if previous is None or f[1] < previous[1][1]:
                per_first[x[0]] = (x, f)
    exhaustive = []
    best_second = float("inf")
    for _, (x, f) in sorted(per_first.items()):
        if f[1] < best_second:
            exhaustive.append(x)
            best_second = f[1]
    assert tuple(exhaustive) == problem.reference_designs()


def test_original_sizes_and_corrected_chance_boundaries():
    for name in ("RZDT1", "RZDT2"):
        problem = TanBenchmark(name)
        assert problem.domain.cardinality == 10_510_100_501
        assert [x[0] for x in problem.reference_designs()] == list(range(16)) + list(range(85, 101))
        assert problem.violation_probability((15, 0, 0, 0, 0)) < 0.05
        assert problem.violation_probability((16, 0, 0, 0, 0)) > 0.05
    problem = TanBenchmark("RZDT5")
    assert problem.domain.cardinality == 40_176
    assert [x[0] for x in problem.reference_designs()] == list(range(13))
    assert problem.violation_probability((12, 0, 0, 0, 0)) == pytest.approx(0.0227501319481792)
    assert problem.violation_probability((13, 0, 0, 0, 0)) == pytest.approx(0.0912112197258679)


def test_nonzero_tail_and_rzdt5_sum_parentheses():
    assert TanBenchmark("RZDT1").mean_response((25, 100, 0, 0, 0))[1] == pytest.approx(3.25-sqrt(.25*3.25))
    assert TanBenchmark("RZDT2").mean_response((25, 100, 0, 0, 0))[1] == pytest.approx(3.25-.25**2/3.25)
    assert TanBenchmark("RZDT5").mean_response((3, 5, 0, 5, 0)) == pytest.approx((.1, 1.5, -.4))


@pytest.mark.parametrize("name", ["RZDT1", "RZDT2", "RZDT5"])
def test_additive_noise_is_outside_objective_transform_and_repetitions_are_charged(name):
    class Innovations:
        def __init__(self):
            self.calls = 0

        def normal(self, loc, scale, size):
            assert (loc, scale, size) == (0.0, .05, 3)
            self.calls += 1
            return np.array((-.1, .2, -.3)) * self.calls

    problem = TanBenchmark(name)
    rng = Innovations()
    budget = EvaluationBudget(2, problem.make_simulator(rng), problem.spec)
    stats = ReplicateStatistics()
    point = (0,) * 5
    mu = problem.mean_response(point)
    first, second = budget.evaluate_batch([point, point], phase="replication")
    stats.update(first)
    stats.update(second)
    assert first.objectives == pytest.approx((mu[0]-.1, mu[1]+.2))
    assert second.objectives == pytest.approx((mu[0]-.2, mu[1]+.4))
    assert first.constraint == pytest.approx(mu[2]-.3)
    assert rng.calls == budget.attempted == stats.n_observations == 2
    assert stats.n_designs == 1 and all(type(x) is int for x in first.design)


def test_noninteger_input_rejected_before_simulator_call():
    problem = TanBenchmark("RZDT2")
    budget = EvaluationBudget(1, lambda x: pytest.fail("must not evaluate"), problem.spec)
    with pytest.raises(ValueError):
        budget.evaluate((0.5, 0, 0, 0, 0))
    assert budget.attempted == 0
