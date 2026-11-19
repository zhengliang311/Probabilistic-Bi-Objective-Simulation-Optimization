"""Checks for prefix timing, original-pool reconstruction and common draws."""

import copy

import numpy as np
import pytest

from research_v4 import run_tan_v420_g1_actions as subject


def test_states_use_only_the_original_pre_response_prefix():
    states = subject._source_states(subject.SOURCE, "RZDT1", 2026100419)
    assert [call for call, *_ in states] == [129, 161, 192]
    assert [len(rows) for _, _, _, rows, *_ in states] == [128, 160, 191]
    for call, domain, _, rows, source, _ in states:
        assert rows[-1]["call"] == call - 1
        proposal = subject._fixed_proposal(source)(
            domain, {tuple(row["design"]) for row in rows})
        assert [list(point) for point in proposal.pool_designs] == source["candidate_pool"]
        np.testing.assert_array_equal(proposal.normalized,
                                      [domain.normalize(point) for point in proposal.pool_designs])


def test_fallback_is_source_scalarization_point_not_the_kg_winner():
    _, domain, _, rows, source, _ = subject._source_states(subject.SOURCE, "RZDT1", 2026100419)[0]
    original_scalarization_index = source["candidate_diagnostics"]["selected_pool_index"]
    assert original_scalarization_index != source["selected_pool_index"]
    proposal = subject._fixed_proposal(source)(domain, {tuple(row["design"]) for row in rows})
    assert list(proposal.selected_design) == source["candidate_pool"][original_scalarization_index]


def test_g0_reconstructs_saved_models_actions_and_scores():
    _, domain, reference, rows, source, _ = subject._source_states(subject.SOURCE, "RZDT1", 2026100419)[0]
    replayed = subject._replay(rows, domain, reference, source, "G0")
    assert subject._assert_same(source, replayed)["passed"]
    changed = copy.deepcopy(replayed)
    changed["independent_action_scores"][0]["paired_gain"] += .01
    with pytest.raises(ValueError, match="paired_gain"):
        subject._assert_same(source, changed)


def test_g1_uses_the_same_original_g0_internal_streams(monkeypatch):
    _, domain, reference, rows, source, _ = subject._source_states(subject.SOURCE, "RZDT1", 2026100419)[0]
    def inspect(_rows, _domain, _reference, policy, **kwargs):
        rngs = subject.step_module.action_rngs(
            kwargs["stream"], kwargs["problem_code"], kwargs["arm_seed"], policy, 1)
        return {role: rng.standard_normal(4) for role, rng in rngs.items()}
    monkeypatch.setattr(subject.step_module, "choose_next_action", inspect)
    g0 = subject._replay(rows, domain, reference, source, "G0")
    g1 = subject._replay(rows, domain, reference, source, "G1")
    for role in g0:
        np.testing.assert_array_equal(g0[role], g1[role])
