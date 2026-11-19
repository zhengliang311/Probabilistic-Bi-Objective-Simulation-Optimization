import numpy as np
import pytest

from research_v4.discrete import DiscreteDomain
from research_v4.problem import BudgetExhausted, EvaluationBudget, ProblemSpec


@pytest.mark.parametrize("levels,size", [
    ((range(101),) * 5, 101 ** 5),
    ((range(10),) * 20, 10 ** 20),
    ((range(2),) * 60, 2 ** 60),
])
def test_huge_products_sample_without_enumeration(levels, size):
    domain = DiscreteDomain(levels)
    assert domain.cardinality == size and domain.dimension == len(levels)
    assert all(isinstance(axis, range) for axis in domain.levels)
    rng = np.random.default_rng(5)
    point = domain.sample(rng)
    assert domain.validate_design(point) == point
    assert all(type(x) is int for x in point)
    assert all(0 <= x <= 1 for x in domain.normalize(point))
    changed = domain.mutate(rng, point, 2)
    assert sum(x != y for x, y in zip(point, changed)) == 2


def test_membership_and_identity_do_not_round_or_normalize():
    domain = DiscreteDomain(((9, 1, 4), range(4, -3, -2), (7,)))
    point = domain.validate_design((np.int64(4), 0, 7))
    assert point == (4, 0, 7) and all(type(x) is int for x in point)
    assert domain.bounds == ((1, 9), (-2, 4), (7, 7))
    assert domain.normalize(point) == (3 / 8, 1 / 3, 0.0)
    for invalid in ((4.0, 0, 7), (True, 0, 7), (2, 0, 7), (4, 1, 7), (4, 0)):
        with pytest.raises(ValueError):
            domain.validate_design(invalid)
    for levels in ((), ((),), ((1, 1),), ((1.0, 2),)):
        with pytest.raises(ValueError):
            DiscreteDomain(levels)


def test_mutation_changes_distinct_coordinates_and_handles_constants():
    domain = DiscreteDomain(((7,), (2, 8, 20), range(3)))
    rng = np.random.default_rng(6)
    point = (7, 8, 1)
    changed = domain.mutate(rng, point, 2)
    assert changed[0] == 7 and changed[1] != 8 and changed[2] != 1
    assert domain.validate_design(changed) == changed
    assert domain.mutate(rng, point, 0) == point
    for count in (-1, 3, 1.0):
        with pytest.raises(ValueError):
            domain.mutate(rng, point, count)
    fixed = DiscreteDomain(((1,), (2,)))
    assert fixed.sample(rng) == fixed.mutate(rng, (1, 2), 0) == (1, 2)
    with pytest.raises(ValueError):
        fixed.mutate(rng, (1, 2))


def test_discrete_check_precedes_vector_budget_call():
    domain = DiscreteDomain(((0, 3, 9), (5,)))
    calls = []
    budget = EvaluationBudget(2, lambda x: calls.append(x) or (1, 2, -1),
                              ProblemSpec(domain.bounds))
    with pytest.raises(ValueError):
        budget.evaluate(domain.validate_design((2, 5)))
    assert budget.attempted == 0
    point = domain.sample(np.random.default_rng(7))
    budget.evaluate(domain.validate_design(point), phase="initial")
    budget.evaluate(domain.validate_design(point), phase="replication")
    assert len(calls) == budget.attempted == budget.completed == 2
    with pytest.raises(BudgetExhausted):
        budget.evaluate(domain.validate_design(point))
