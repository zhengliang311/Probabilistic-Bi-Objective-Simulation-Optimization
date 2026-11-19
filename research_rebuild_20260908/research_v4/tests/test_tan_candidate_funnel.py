from types import SimpleNamespace

import numpy as np
import pytest
from scipy.special import ndtri

from research_v4.analyze_tan_candidate_funnel import _check_candidate, _funnel
from research_v4.candidates import CandidateProposal


class _Truth:
    def violation_probability(self, point):
        return 0.

    def mean_response(self, point):
        return (.1, .1, -1.) if point == (0,) else (.8, .8, -1.)


class _Risk:
    def predict(self, x):
        threshold = ndtri(.05)
        return {"latent_mean": np.array([threshold + 1., threshold - 1.]),
                "latent_variance": np.ones(2),
                "probability": np.array([.1, .01])}


def test_blind_q_layer_does_not_cause_executed_risk_screen_attribution():
    proposal = CandidateProposal(((0,), (1,)), np.array([[0.], [1.]]),
                                 np.array([0, 1]), None, {})
    allocation = {"primary_objective": 1, "top_primary": [{"pool_index": 0}],
                  "selected_pool_index": 0}
    result = _funnel(proposal, allocation, _Risk(), [], _Truth(), (1., 1.),
                     .05, "blind", 131)
    assert result["generated"]["true_safe_positive_hv_count"] == 2
    assert result["posterior_q_at_least_half"]["true_safe_positive_hv_count"] == 1
    assert result["best_generated_safe_hv_loss_stage"] == "selected"
    assert result["blind_arm_q_layer_is_unexecuted_counterfactual"]


def test_candidate_replay_rejects_saved_pool_size_mismatch():
    proposal = SimpleNamespace(diagnostics={"pool_size": 2, "guided_new": 1})
    with pytest.raises(ValueError, match="candidate 132.pool_size"):
        _check_candidate(proposal, {"event": "candidate", "calls": 132,
                                    "pool_size": 3, "guided_new": 1}, 132)
