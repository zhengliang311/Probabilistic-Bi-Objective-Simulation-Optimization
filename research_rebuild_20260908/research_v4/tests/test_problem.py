import pytest

from research_v4.problem import BudgetExhausted, EvaluationBudget, Observation, ProblemSpec


def test_one_vector_call_and_repeated_designs_count_per_call():
    calls = []

    def simulator(x):
        calls.append(x)
        return x[0], -x[0], len(calls) - 1.5

    spec = ProblemSpec(((0, 1),))
    budget = EvaluationBudget(3, simulator, spec)
    first = budget.evaluate((0.5,), phase="initial")
    assert first == Observation((0.5,), (0.5, -0.5), -0.5)
    assert (budget.attempted, budget.completed, budget.remaining) == (1, 1, 2)
    second = budget.evaluate((0.5,), phase="replication")
    assert len(calls) == 2 and second.constraint == 0.5
    assert budget.phase_attempted == {"initial": 1, "replication": 1}
    assert budget.phase_completed == budget.phase_attempted


def test_exhausted_budget_cannot_call_simulator():
    calls = []
    budget = EvaluationBudget(1, lambda x: calls.append(x) or (1, 2, 0),
                              ProblemSpec(((0, 1),)))
    budget.evaluate((0,))
    with pytest.raises(BudgetExhausted):
        budget.evaluate((1,))
    assert len(calls) == budget.attempted == 1


def test_raw_violation_sign_and_physical_probability_are_distinct():
    spec = ProblemSpec(((0, 1),), max_violation_probability=0.1)
    assert spec.n_objectives == 2 and spec.max_violation_probability == 0.1
    assert spec.objective_directions == ("min", "min")
    assert [Observation((0,), (1, 2), g).violation for g in (-1, 0, 0.01)] == [False, False, True]


def test_partial_batch_only_evaluates_and_consumes_affordable_prefix():
    yielded = []

    def designs():
        for x in (0, 0.25, 0.5, 1):
            yielded.append(x)
            yield (x,)

    budget = EvaluationBudget(2, lambda x: (x[0], 1, -1), ProblemSpec(((0, 1),)))
    results = budget.evaluate_batch(designs(), phase="validation")
    assert len(results) == budget.attempted == budget.completed == 2
    assert yielded == [0, 0.25]
    assert budget.phase_attempted == {"validation": 2}
    assert budget.evaluate_batch([(1,)]) == ()


def test_exception_is_charged_and_cannot_be_retried_beyond_budget():
    calls = []

    def failure(x):
        calls.append(x)
        raise RuntimeError("simulator failed")

    budget = EvaluationBudget(1, failure, ProblemSpec(((0, 1),)))
    with pytest.raises(RuntimeError, match="simulator failed"):
        budget.evaluate((0.5,), phase="initial")
    assert (budget.attempted, budget.completed, budget.remaining) == (1, 0, 0)
    assert budget.phase_attempted == {"initial": 1} and budget.phase_completed == {}
    with pytest.raises(BudgetExhausted):
        budget.evaluate((0.5,))
    assert len(calls) == 1


def test_invalid_inputs_do_not_cost_calls_but_invalid_outputs_do():
    spec = ProblemSpec(((0, 1), (-2, 2)))
    budget = EvaluationBudget(2, lambda x: (1, 2, float("nan")), spec)
    for design in ((0,), (0, 3), (float("nan"), 0)):
        with pytest.raises(ValueError):
            budget.evaluate(design)
    assert budget.attempted == 0 and spec.validate_design((0, 2)) == (0, 2)
    with pytest.raises(ValueError, match="finite"):
        budget.evaluate((0, 0))
    assert (budget.attempted, budget.completed) == (1, 0)
    with pytest.raises(ValueError):
        ProblemSpec(((2, 1),))
    with pytest.raises(ValueError):
        ProblemSpec(((0, 1),), max_violation_probability=1.1)
