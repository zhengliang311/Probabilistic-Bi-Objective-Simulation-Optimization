"""Input contracts for the zero-simulation timing-only history assembly."""

from collections import Counter

from research_v4.profile_tan_g0_history_scale import (
    _round_robin, physical_events, plan, timing_history,
)


def test_round_robin_retains_every_physical_identity_once():
    assert _round_robin([[1, 2, 3], [4], [5, 6]]) == [1, 4, 5, 2, 6, 3]


def test_saved_rzdt2_histories_have_704_distinct_physical_calls():
    events = physical_events()
    identities = [row["physical_identity"] for row in events]
    assert len(events) == len(set(identities)) == 704
    assert Counter(seed for seed, _, _ in identities) == {
        2026100413: 352, 2026100414: 352}
    assert Counter(row["category"] for row in events) == {
        "shared": 128, "A_initial": 128, "B_initial": 128,
        "C_initial": 128, "A_learning": 64, "B_learning": 64,
        "C_learning": 64}
    for budget in (256, 512):
        rows, prefix = timing_history(budget)
        assert [row["call"] for row in rows] == list(range(1, budget + 1))
        assert all(len(row["response"]) == 3 for row in rows)
        assert len({row["physical_identity"] for row in prefix}) == budget
        assert Counter(row["physical_identity"][0] for row in prefix) == {
            2026100413: budget // 2, 2026100414: budget // 2}


def test_plan_never_reads_tan_analytic_truth(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("analytic truth entered a timing-only plan")

    monkeypatch.setattr(
        "research_v4.tan_stress_benchmarks.TanStressBenchmark.mean_response",
        forbidden)
    monkeypatch.setattr(
        "research_v4.tan_stress_benchmarks.TanStressBenchmark.violation_probability",
        forbidden)
    result = plan()
    assert result["available_unique_physical_responses"] == 704
    assert result["physical_calls_added"] == result["analytic_truth_queries"] == 0
