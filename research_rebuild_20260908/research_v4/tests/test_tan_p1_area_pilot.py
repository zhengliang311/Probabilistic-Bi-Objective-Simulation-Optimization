"""The two pilot arms share proposals but never share a physical response RNG."""

import numpy as np
from pathlib import Path

from research_v4 import run_tan_p1_area_pilot as pilot
from research_v4.adaptive_b_g0_step import _objective_area_fallback
from research_v4.candidates import CandidateProposal
from research_v4.discrete import DiscreteDomain
from research_v4.run_tan_adaptive_initialization import seeded_response_rng


def test_objective_area_replaces_only_exact_all_zero_paired_gain():
    proposal = CandidateProposal(((0,), (1,), (2,)), np.zeros((3, 1)),
                                 np.array([1, 2]), (1,), {})
    predictions = [
        {"mean": np.array([.8, .2, .4]), "covariance": np.zeros((3, 3))},
        {"mean": np.array([.8, .5, .6]), "covariance": np.zeros((3, 3))},
    ]
    acquisition = {"acquisition": "all_zero_paired_scalarization",
                   "fallback_design": (1,), "fallback_triggered": True}
    objective_paths = np.array([[[2., 2.], [.3, .4], [2., 2.]]])
    index, evidence = _objective_area_fallback(
        proposal, predictions, objective_paths, (1., 1.),
        [{"paired_gain": 0.}]*2, acquisition)
    assert index == 1
    assert evidence["acquisition"] == "all_zero_paired_objective_area"
    assert evidence["selected_expected_single_point_objective_area"] == .4
    index, evidence = _objective_area_fallback(
        proposal, predictions, objective_paths, (1., 1.),
        [{"paired_gain": 0.}, {"paired_gain": 1e-15}], acquisition)
    assert index is None and evidence is acquisition
    outside = [{"mean": np.full(3, 2.), "covariance": np.zeros((3, 3))}
               for _ in range(2)]
    index, evidence = _objective_area_fallback(
        proposal, outside, objective_paths, (1., 1.),
        [{"paired_gain": 0.}], acquisition)
    assert index is None and evidence is acquisition
    index, evidence = _objective_area_fallback(
        proposal, predictions, np.full((1, 3, 2), 2.), (1., 1.),
        [{"paired_gain": 0.}], acquisition)
    assert index is None and evidence is acquisition


def test_p1_builder_keeps_same_base_budget_and_adds_objective_branch(monkeypatch):
    domain = DiscreteDomain((range(4),))
    base = CandidateProposal(((0,), (1,), (2,)), np.array([[0.], [1/3], [2/3]]),
                             np.array([1, 2]), (2,),
                             {"objective_origin": [0., 0.],
                              "objective_scale": [1., 1.],
                              "global_attempts": 64, "guided_attempts": 192})

    def fake_base(*args, **kwargs):
        assert kwargs["candidate_rule"] == "baseline"
        assert kwargs["n_global"] == 64 and kwargs["n_guided"] == 192
        return base

    def fake_branch(domain_arg, pool, new_indices, archive, origin, scale,
                    objectives, risk, reference):
        assert pool == base.pool_designs
        np.testing.assert_array_equal(new_indices, [1, 2])
        assert tuple(archive) == ((0,),)
        return [(3,)], {"coordinate_scans": 360, "coordinate_added": 1}

    monkeypatch.setattr(pilot, "propose_candidates", fake_base)
    monkeypatch.setattr(pilot, "_objective_progress_coordinate_points", fake_branch)
    proposal = pilot.p1_candidates(
        domain, ((0,),), np.zeros((1, 2)), np.zeros(1),
        (object(), object()), object(), np.random.default_rng(1),
        candidate_rule="coordinate", reference=(1., 1.),
        n_global=64, n_guided=192)
    assert proposal.pool_designs == ((0,), (1,), (2,), (3,))
    np.testing.assert_array_equal(proposal.new_indices, [1, 2, 3])
    assert proposal.selected_design == (2,)
    assert proposal.diagnostics["coordinate_scans"] == 360


def test_new_physical_response_block_and_policy_codes_are_distinct():
    assert pilot.RESPONSE_STREAM != 20260930
    assert len(set(pilot.POLICY_CODES.values())) == 3
    draws = []
    for policy in pilot.POLICIES:
        rng = seeded_response_rng(pilot.RESPONSE_STREAM, "RZDT2", 2026092714,
                                  pilot.POLICY_CODES[policy], 129)
        draws.append(rng.standard_normal(8))
    assert not np.array_equal(draws[0], draws[1])


def test_both_decisions_precede_two_distinct_complete_responses(monkeypatch):
    domain = DiscreteDomain((range(1),))
    rows = [{"call": i, "design": [0], "response": [0., 0., 0.]}
            for i in range(1, 129)]
    seen = []
    arm = Path("virtual_pilot_arm")
    saved = {}
    monkeypatch.setattr(Path, "exists", lambda path: str(path) in saved)
    monkeypatch.setattr(Path, "glob", lambda path, pattern: [])
    monkeypatch.setattr(Path, "unlink", lambda path: saved.pop(str(path)))
    monkeypatch.setattr(pilot, "_read", lambda path: saved[str(path)])
    monkeypatch.setattr(pilot, "_write_new",
                        lambda path, record: saved.setdefault(str(path), record))
    monkeypatch.setattr(pilot, "_context", lambda *args:
                        (domain, [1.1, 4.4], rows))
    monkeypatch.setattr(pilot, "_history", lambda *args: rows)

    def choose(history, domain_arg, reference, policy, **kwargs):
        assert len(history) == 128 and reference == [1.1, 4.4]
        return {"policy": policy, "calls_before": 128,
                "response_stream": pilot.RESPONSE_STREAM,
                "settings": vars(pilot.SETTINGS),
                "selected_design": [0], "selected_pool_index": 0,
                "candidate_pool": [[0]], "selected_type": "repeat"}

    class Benchmark:
        def __init__(self, *args):
            pass

        def make_simulator(self, rng):
            def simulate(design):
                assert all((arm / policy / "decision_129.json").exists()
                           for policy in pilot.POLICIES)
                seen.append(rng.standard_normal())
                return (float(seen[-1]), 0., -.1)
            return simulate

    monkeypatch.setattr(pilot, "choose_next_action", choose)
    monkeypatch.setattr(pilot, "TanStressBenchmark", Benchmark)
    pilot.prepare_pair(arm, "RZDT5", 2026092714, 129)
    responses = [pilot.execute_response(arm, "RZDT5", 2026092714, 129, policy)
                 for policy in pilot.POLICIES]
    assert len(seen) == 2 and seen[0] != seen[1]
    assert all(len(row["response"]) == 3 for row in responses)
    assert [row["policy_code"] for row in responses] == [1, 2]
