"""Path enumeration is the primary oracle; MC is only a sampling sanity check."""
import itertools
import unittest
from unittest.mock import patch
import numpy as np

from research_v3.stage_contam_raw import (
    StageContamPublicProblem, StageContamSampler, StageContamEvaluator,
    _trajectory_from_uniforms,
)


def enumerate_independent_paths(policy):
    """Literal state-path products, with an independent transition calculation."""
    stages = len(policy)
    probability = np.zeros((2, stages + 1))
    for states in itertools.product((0, 1), repeat=stages + 1):
        weight = .08 if states[0] else .92
        for stage, action in enumerate(policy):
            t = (stage + .5) / stages
            if states[stage] == 0:
                next_one = (.1 + .035 * np.sin(2 * np.pi * t) + .015 * np.cos(4 * np.pi * t)) * (1 - .75 * action)
            else:
                next_one = 1 - min(.95, .06 + .015 * np.cos(2 * np.pi * t) + (.62 + .10 * np.sin(np.pi * t)) * action)
            weight *= next_one if states[stage + 1] else 1 - next_one
        probability[states[-1], sum(states[1:])] += weight
    return probability


class StageContamRawTests(unittest.TestCase):
    def test_every_small_policy_full_path_enumeration_matches_dp(self):
        for stages in (1, 2, 3, 4):
            public = StageContamPublicProblem(stages)
            keys = public.finite_domain()
            result = StageContamEvaluator(public).evaluate(keys, include_joint_distribution=True)
            for i, policy in enumerate(keys):
                expected = enumerate_independent_paths(policy)
                np.testing.assert_allclose(result['joint_terminal_and_burden_count_distribution'][i], expected, atol=2e-15, rtol=1e-13)
                values = np.arange(stages + 1) / stages
                b = expected.sum(axis=0) @ values
                terminal = expected[1].sum()
                covariance = expected[1] @ values - b * terminal
                self.assertAlmostEqual(result['success_probability'][i], expected[0].sum(), places=14)
                self.assertAlmostEqual(result['raw_response_covariance'][i, 1, 2], covariance, places=14)

    def test_raw_outputs_belong_to_one_path_and_have_no_batch(self):
        public = StageContamPublicProblem(3)
        key = (1, 0, 1)
        values = _trajectory_from_uniforms(public, key, [.01, .99, .01, .99])
        self.assertEqual(len(values.states), 4)
        self.assertEqual(values.response[1], sum(values.states[1:]) / 3)
        self.assertEqual(values.response[2], values.states[-1])
        self.assertEqual(values.success_event, int(values.states[-1] == 0))
        self.assertEqual(values.response[0], public.deterministic_cost(key))
        self.assertEqual(public.contract()['hidden_replications'], 0)

    def test_unique_full_keys_and_replay_seed_identity(self):
        public = StageContamPublicProblem(4)
        first = StageContamSampler(17, public)
        a = first.simulate((1, 0, 1, 0))
        b = first.simulate((0, 1, 0, 1))
        second = StageContamSampler(17, public)
        self.assertEqual(second.simulate((1, 0, 1, 0)), a)
        self.assertNotEqual(a.seed_entropy, b.seed_entropy)
        self.assertNotEqual(StageContamSampler(18, public).simulate((1, 0, 1, 0)).seed_entropy, a.seed_entropy)
        with self.assertRaises(ValueError): first.simulate((1, 0, 1, 0))
        for invalid in ((1., 0., 1., 0.), (1, 0, 1), (True, 0, 1, 0)):
            with self.assertRaises(ValueError): first.simulate(invalid)
        self.assertEqual(first.attempted_calls, 2)
        self.assertFalse(first.has_analytic_truth)
        for name in ('evaluate', 'true_probability', 'evaluator_truth', 'full_domain_truth'):
            self.assertFalse(hasattr(first, name))

    def test_failed_attempt_consumes_key_and_budget(self):
        sampler = StageContamSampler(7, StageContamPublicProblem(2))
        with patch('research_v3.stage_contam_raw._trajectory_from_uniforms', side_effect=RuntimeError('fixture')):
            with self.assertRaises(RuntimeError): sampler.simulate((1, 1))
        self.assertEqual(sampler.attempted_calls, 1)
        self.assertEqual(sampler.attempt_records[0]['status'], 'failed')
        with self.assertRaises(ValueError): sampler.simulate((1, 1))

    def test_full_twelve_stage_truth_has_correlated_stochastic_outputs(self):
        result = StageContamEvaluator().full_domain_truth()
        self.assertEqual(result['keys'].shape, (4096, 12))
        self.assertTrue(np.all((result['success_probability'] >= 0) & (result['success_probability'] <= 1)))
        self.assertTrue(np.all(result['raw_response_covariance'][:, 0, :] == 0))
        self.assertTrue(np.all(result['raw_response_covariance'][:, 1, 2] > 0))
        p = result['terminal_contamination_probability']
        np.testing.assert_allclose(result['raw_response_covariance'][:, 2, 2], p * (1 - p))
        self.assertTrue(np.any(result['chance_feasible']))
        self.assertTrue(np.any(~result['chance_feasible']))

    def test_sampling_monte_carlo_sanity_not_used_as_probability_proof(self):
        public = StageContamPublicProblem(3); key = (0, 1, 0)
        expected = StageContamEvaluator(public).evaluate([key])['raw_response_means'][0]
        responses = np.array([StageContamSampler(10000 + rep, public).simulate(key).response for rep in range(4000)])
        np.testing.assert_allclose(responses.mean(axis=0), expected, atol=.035, rtol=0)
        self.assertGreater(np.cov(responses[:, 1:].T)[0, 1], 0)


if __name__ == '__main__':
    unittest.main()
