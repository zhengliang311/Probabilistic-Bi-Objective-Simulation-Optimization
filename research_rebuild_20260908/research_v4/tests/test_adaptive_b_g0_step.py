"""Focused checks for role separation and continuous-G one-step integration."""

import numpy as np
import pytest
from scipy.special import ndtr

from research_v4 import adaptive_b_g0_step as step
from research_v4.candidates import CandidateProposal
from research_v4.discrete import DiscreteDomain


def test_action_rng_roles_and_policies_are_distinct_and_reproducible():
    first = step.action_rngs(20260930, 5, 2026092713, "G0", 1)
    again = step.action_rngs(20260930, 5, 2026092713, "G0", 1)
    sequences = {role: tuple(rng.integers(0, 2**32, size=6))
                 for role, rng in first.items()}
    assert len(set(sequences.values())) == len(step.ACTION_ROLES)
    assert sequences == {role: tuple(rng.integers(0, 2**32, size=6))
                         for role, rng in again.items()}
    b = step.action_rngs(20260930, 5, 2026092713, "B", 1)
    assert sequences["candidate"] != tuple(b["candidate"].integers(0, 2**32, size=6))
    g1 = step.action_rngs(20260930, 5, 2026092713, "G1", 1)
    assert sequences["candidate"] != tuple(g1["candidate"].integers(0, 2**32, size=6))


def test_g0_candidate_adapter_standardizes_joint_mean_and_covariance():
    class Model:
        def predict(self, x):
            return {"mean": np.array([-.2, -.1]),
                    "noise_variance": np.array([.04, .04]),
                    "covariance": np.array([[.01, .005], [.005, .02]])}

    prediction = step._StandardizedG0Risk(Model()).predict(np.zeros((2, 1)), covariance=True)
    np.testing.assert_allclose(prediction["latent_mean"], [-1., -.5])
    np.testing.assert_allclose(prediction["covariance"], [[.25, .125], [.125, .5]])
    np.testing.assert_allclose(prediction["probability"],
                               ndtr(prediction["latent_mean"] /
                                    np.sqrt(1 + prediction["latent_variance"])))


@pytest.mark.parametrize("policy", ["G0", "G1"])
def test_first_continuous_action_uses_raw_g_once_with_its_noise_model(monkeypatch, policy):
    domain = DiscreteDomain((range(17), range(2)))
    seen_g = []

    class Objective:
        diagnostics = {"converged": True}

        def predict(self, x):
            count = len(x)
            return {"mean": np.linspace(.1, .2, count),
                    "covariance": np.eye(count)*.01,
                    "noise_variance": np.full(count, .04)}

    class G0:
        diagnostics = {"converged": True, "training_replicates": 128}

        def __init__(self, mean):
            self.mean = mean

        def predict(self, x):
            count = len(x)
            return {"mean": np.full(count, self.mean),
                    "covariance": np.eye(count)*.01,
                    "noise_variance": (np.linspace(.01, .09, count) if policy == "G1"
                                       else np.full(count, .04))}

    def fit_g0(x, designs, g, **kwargs):
        assert kwargs == {"residual": False, "heteroscedastic": policy == "G1"}
        assert len(x) == len(designs) == len(g) == 128
        seen_g.append(g.copy())
        return G0(float(np.mean(g)))

    def candidates(domain, designs, means, empirical_risks, objectives, risk, rng, **kwargs):
        assert len(designs) == 16
        assert np.all(empirical_risks == 0)
        assert kwargs["candidate_rule"] == "coordinate"
        assert kwargs["reference"] == [2., 2.]
        pool = tuple((i, 0) for i in range(17))
        x = np.asarray([domain.normalize(point) for point in pool])
        assert "latent_mean" in risk.predict(x, covariance=True)
        return CandidateProposal(pool, x, np.array([16]), pool[16], {"pool_size": 17})

    def select(**kwargs):
        if policy == "G1":
            np.testing.assert_allclose(kwargs["sigma"], np.sqrt(np.linspace(.01, .09, 17)))
        else:
            assert kwargs["sigma"] == pytest.approx(.2)
        assert set(kwargs["action_indices"]) == {0, 16}
        assert kwargs["selection_draws"]["base_risk"].shape == (128, 17)
        return {"baseline_indices": [0], "baseline_utility": .2,
                "actions": [{"action_index": 0, "selected_indices": [[0]],
                             "posterior_utilities": [.2],
                             "incumbent_posterior_utilities": [.2]},
                            {"action_index": 16, "selected_indices": [[16]],
                             "posterior_utilities": [.3],
                             "incumbent_posterior_utilities": [.2]}]}

    def evaluate(**kwargs):
        return {"baseline_utility": .1, "top_gap_paired_mcse": .015, "actions": [
            {"action_index": 0, "type": "repeat", "paired_gain": .1,
             "paired_gain_standard_error": .01, "kg": .08, "kg_standard_error": .02},
            {"action_index": 16, "type": "new", "paired_gain": .2,
             "paired_gain_standard_error": .01, "kg": .16, "kg_standard_error": .02}]}

    monkeypatch.setattr(step, "fit_objective", lambda *args, **kwargs: Objective())
    monkeypatch.setattr(step, "fit_constraint_risk", fit_g0)
    monkeypatch.setattr(step, "fit_risk", lambda *args, **kwargs:
                        pytest.fail("continuous G must not fit a Bernoulli risk model"))
    monkeypatch.setattr(step, "propose_candidates", candidates)
    monkeypatch.setattr(step, "terminal_leave_one_out_support", lambda *args, **kwargs:
                        {"indices": [0], "contributions": {0: .1}})
    monkeypatch.setattr(step, "choose_actions", lambda *args, **kwargs: [
        {"action_index": 0, "type": "repeat"},
        {"action_index": 16, "type": "new"}])
    monkeypatch.setattr(step, "continuous_path_kg", select)
    monkeypatch.setattr(step, "evaluate_continuous_sets", evaluate)

    def rows(g):
        return [{"call": call, "design": [(call-1)//8, 0],
                 "response": [float(call), float(call)/2, float(g)]}
                for call in range(1, 129)]

    low = step.choose_next_action(rows(-.1), domain, [2., 2.], policy,
                                  problem_code=1, arm_seed=2026092713)
    lower = step.choose_next_action(rows(-.3), domain, [2., 2.], policy,
                                    problem_code=1, arm_seed=2026092713)
    assert len(seen_g) == 2
    np.testing.assert_array_equal(seen_g[0], np.full(128, -.1))
    np.testing.assert_array_equal(seen_g[1], np.full(128, -.3))
    assert low["risk_training_responses"] == 128
    assert low["selected_design"] == [16, 0]
    assert low["selected_type"] == "new"
    assert low["selected_predictive_violation_probability"] > lower[
        "selected_predictive_violation_probability"]
    assert low["policy"] == policy
    assert low["evaluation_top_gap_paired_mcse"] == .015
    assert low["evaluation_standard_error_scope"] == (
        "independent evaluation paths conditional on saved fantasies and sets")
    if policy == "G1":
        assert low["constraint_fantasy_noise_field"] == "fixed_at_prefix_fit"
    else:
        assert "constraint_fantasy_noise_field" not in low
