"""Numerical and semantic checks, independent of development performance."""
import unittest
import numpy as np
from scipy.optimize._numdiff import approx_derivative
from scipy.stats import norm

from research_v3.sparse_models import (
    fit_location_scale, fit_homoscedastic, fit_event, gaussian_objective_gradient,
)


class SparseModelsTests(unittest.TestCase):
    def test_gaussian_raw_likelihood_gradient_by_central_differences(self):
        rng = np.random.default_rng(891)
        H = np.c_[np.ones(11), rng.normal(size=(11, 2))]
        y = rng.normal(size=11)
        beta = np.array([.4, -.2, .3]); gamma = np.array([-.5, .3, -.2])
        value, gb, gg = gaussian_objective_gradient(H, y, beta, gamma)
        numerical = approx_derivative(
            lambda z: gaussian_objective_gradient(H, y, z[:3], z[3:])[0],
            np.r_[beta, gamma], method="3-point")
        np.testing.assert_allclose(numerical.ravel(), np.r_[gb, gg], atol=1e-8, rtol=1e-6)
        np.testing.assert_allclose(value, -np.mean(norm.logpdf(y, H @ beta, np.exp(.5 * H @ gamma))))

    def test_intercept_model_agrees_with_analytic_gaussian_mle(self):
        H = np.ones((8, 1)); y = np.array([-2., -1., 0., 0., 1., 1., 2., 3.])
        model = fit_location_scale(H, y, ridge=1e-9, regularization=0., max_iter=10)
        mean, variance = model.predict(H)
        np.testing.assert_allclose(mean, np.mean(y), atol=1e-6)
        np.testing.assert_allclose(variance, np.var(y), atol=1e-6)
        np.testing.assert_allclose(model.logpdf(H, y), norm.logpdf(y, mean, np.sqrt(variance)))
        self.assertTrue(model.diagnostics["converged"])
        self.assertEqual(model.diagnostics["n_starts"], 2)

    def test_exact_l1_can_zero_coefficients_and_keeps_all_rows(self):
        x = np.linspace(-1, 1, 36)
        H = np.c_[np.ones(len(x)), x, x * x - np.mean(x * x)]
        y = np.sin(np.arange(len(x)))
        model = fit_location_scale(H, y, regularization=10, bound_features=H, max_iter=8)
        np.testing.assert_allclose(model.beta[1:], 0., atol=1e-7)
        np.testing.assert_allclose(model.gamma[1:], 0., atol=1e-7)
        self.assertEqual(model.diagnostics["n_rows"], len(y))
        self.assertTrue(model.diagnostics["all_raw_rows_used"])
        self.assertFalse(model.diagnostics["global_optimality_claim"])

    def test_full_public_domain_variance_constraints_and_no_clipping(self):
        H = np.c_[np.ones(20), np.linspace(-.5, .5, 20)]
        domain = np.array([[1., -2.], [1., 2.]])
        y = np.linspace(-1, 1, 20) ** 2
        model = fit_location_scale(H, y, variance_bounds=(.1, .2), bound_features=domain, max_iter=15)
        _, variance = model.predict(domain)
        self.assertTrue(np.all(variance >= .1 - 1e-7))
        self.assertTrue(np.all(variance <= .2 + 1e-7))
        model.gamma[:] = [0., 2.]
        with self.assertRaises(ValueError):
            model.predict(np.array([[1., 2.]]))

    def test_zero_residual_is_legal_and_variance_floor_is_visible(self):
        model = fit_location_scale(np.ones((10, 1)), np.zeros(10), variance_bounds=(.01, 2), max_iter=6)
        _, variance = model.predict(np.ones((2, 1)))
        np.testing.assert_allclose(variance, .01, atol=1e-7)
        self.assertGreater(model.diagnostics["variance_bound_hits"], 0)

    def test_pooled_variance_preserves_full_structural_mean_library(self):
        x = np.linspace(-1., 1., 60)
        H = np.c_[np.ones(60), x, x * x - np.mean(x * x)]
        y = 1. + 2. * x + .1 * np.sin(np.arange(60))
        model = fit_homoscedastic(H, y, regularization=.005,
            variance_bounds=(.001, 10.), bound_features=H, max_iter=30)
        mean, variance = model.predict(H)
        self.assertEqual(model.beta.shape, (3,))
        self.assertGreater(abs(model.beta[1]), 1.8)
        np.testing.assert_array_equal(model.gamma[1:], np.zeros(2))
        np.testing.assert_allclose(variance, variance[0])
        self.assertLess(np.mean((mean - y) ** 2), .01)
        self.assertTrue(model.diagnostics["converged"])
        self.assertEqual(model.diagnostics["variance_structure"], "constant")

    def test_proper_prior_predictives_and_invalid_observations(self):
        H = np.empty((0, 3)); query = np.array([[1., 1., 1.]])
        gaussian = fit_location_scale(H, np.empty(0), prior_mean=2., prior_variance=3.)
        np.testing.assert_allclose(gaussian.predict(query), ([2.], [3.]))
        event = fit_event(H, np.empty(0), prior_alpha=2., prior_beta=3.)
        np.testing.assert_allclose(event.predict_proba(query), .4)
        with self.assertRaises(ValueError):
            fit_event(np.ones((2, 1)), np.array([0., .3]))
        with self.assertRaises(ValueError):
            fit_location_scale(np.zeros((2, 1)), np.zeros(2))

    def test_event_fit_score_normalization_and_exact_l1(self):
        H = np.c_[np.ones(40), np.linspace(-1, 1, 40)]
        b = (np.arange(40) % 4 == 0).astype(float)
        model = fit_event(H, b, regularization=10., ridge=1e-6)
        self.assertTrue(model.diagnostics["converged"])
        self.assertAlmostEqual(model.beta[1], 0., places=7)
        np.testing.assert_allclose(model.predict_proba(H), .25, atol=1e-5)
        np.testing.assert_allclose(np.exp(model.logpmf(H, np.zeros(40))) + np.exp(model.logpmf(H, np.ones(40))), 1.)
        self.assertTrue(model.diagnostics["uses_only_event_observations"])


if __name__ == "__main__":
    unittest.main()
