import pytest

from research_v4.problem import EvaluationBudget, Observation, ProblemSpec
from research_v4.statistics import DesignStatistics, ReplicateStatistics


def test_interleaved_group_summaries_match_direct_raw_calculation():
    rows = [
        Observation((3, 4), (1, 8), -1),
        Observation((0, 4), (20, 5), 0.2),
        Observation((3, 4), (4, 2), 0),
        Observation((3, 4), (7, -4), 0.5),
        Observation((0, 4), (10, 1), -0.2),
        Observation((3, 4), (8, 6), 1),
    ]
    aggregate = ReplicateStatistics()
    for row in rows:
        aggregate.update(row)
    assert aggregate.n_observations == 6 and aggregate.n_designs == 2
    for design, summary in aggregate.by_design.items():
        raw = [row for row in rows if row.design == design]
        means = tuple(sum(row.objectives[j] for row in raw) / len(raw) for j in range(2))
        m2 = tuple(sum((row.objectives[j] - means[j]) ** 2 for row in raw) for j in range(2))
        assert summary.n == len(raw)
        assert summary.mean == pytest.approx(means)
        assert summary.M2 == pytest.approx(m2)
        assert summary.sample_variance == pytest.approx(tuple(v / (len(raw) - 1) for v in m2))
        assert summary.violation_count == sum(row.constraint > 0 for row in raw)
    assert aggregate.by_design[(3, 4)].violation_count == 2


def test_one_response_has_undefined_variance_and_zero_is_not_violation():
    aggregate = ReplicateStatistics()
    assert DesignStatistics().sample_variance is None
    summary = aggregate.update(Observation((5,), (2, 3), 0))
    assert (summary.n, summary.mean, summary.M2) == (1, (2, 3), (0, 0))
    assert summary.sample_variance is None and summary.violation_count == 0
    aggregate.update(Observation((5,), (2, 3), 0.01))
    assert summary.sample_variance == (0, 0) and summary.violation_count == 1


def test_centered_second_moment_preserves_small_spread_at_large_offset():
    aggregate = ReplicateStatistics()
    for offset in (-2, 0, 2):
        summary = aggregate.update(Observation((0,), (1e12 + offset, -1e12 + 2 * offset), -1))
    assert summary.mean == (1e12, -1e12)
    assert summary.M2 == (8, 32)
    assert summary.sample_variance == (4, 16)


def test_only_completed_vector_observations_enter_summaries():
    responses = iter([(1, 9, -1), (3, 5, 0.5)])
    budget = EvaluationBudget(2, lambda x: next(responses), ProblemSpec(((0, 10),)))
    aggregate = ReplicateStatistics()
    for observation in budget.evaluate_batch([(5,), (5,), (7,)]):
        aggregate.update(observation)
    assert aggregate.n_observations == budget.completed == budget.attempted == 2
    assert aggregate.n_designs == 1
    summary = aggregate.by_design[(5,)]
    assert summary.n == 2 and summary.mean == (2, 7)
    assert summary.sample_variance == (2, 8) and summary.violation_count == 1
