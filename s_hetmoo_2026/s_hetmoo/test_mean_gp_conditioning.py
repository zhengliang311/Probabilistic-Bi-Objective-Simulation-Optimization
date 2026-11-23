"""Fixed-model deletion and replicate updates must include the fitted trend.

These deterministic regressions compare shortcuts with independent GLS refits;
they do not rerun feature screening or estimate new kernel/noise parameters.
"""

import numpy as np
import pytest
from scipy.linalg import cho_factor

from s_hetmoo.surrogate import MeanResidualGP, _matern52_kernel


def _fit_fixed_uk(H, Z, y, noise, tau2, ridge):
    """Refit the same supported UK model after a deletion or noise change."""
    K = tau2 * _matern52_kernel(Z, Z, 0.8) + np.diag(noise + 1e-6)
    K_inv = np.linalg.solve(K, np.eye(len(y)))
    cov_beta = np.linalg.solve(H.T @ K_inv @ H + ridge, np.eye(H.shape[1]))
    beta = cov_beta @ H.T @ K_inv @ y
    return MeanResidualGP(
        selected_cols=[0, 1], interaction_pairs=[], beta=beta, cov_beta=cov_beta,
        active_z_dims=[0], Z_train=Z, H_train=H, y_train=y, noise_diag=noise,
        tau2=tau2, lengthscale=0.8, cho_K=cho_factor(K, lower=True),
        alpha_gp=K_inv @ (y - H @ beta), K_inv=K_inv,
    )


def _data():
    z = np.array([-1.2, -0.7, -0.1, 0.2, 0.6, 1.1, 1.8])
    H = np.column_stack([np.ones(len(z)), z, z ** 2])
    y = np.array([1.1, 0.3, 0.45, 0.1, 0.6, 1.4, 2.9])
    sigma2 = np.array([0.35, 0.5, 0.16, 0.4, 0.25, 0.6, 0.9])
    counts = np.array([1, 2, 3, 1, 4, 2, 1])
    return H, z[:, None], y, sigma2, counts


@pytest.mark.parametrize("tau2", [0.0, 0.35])
@pytest.mark.parametrize("slope_ridge", [1e-3, 0.3])
def test_uk_loo_matches_deleted_design_refits(tau2, slope_ridge):
    H, Z, y, sigma2, counts = _data()
    noise = sigma2 / counts
    ridge = np.diag([1e-6, slope_ridge, slope_ridge])
    full = _fit_fixed_uk(H, Z, y, noise, tau2, ridge)
    residual, obs_sd = full.loo_residuals()

    for i in range(len(y)):
        keep = np.arange(len(y)) != i
        deleted = _fit_fixed_uk(H[keep], Z[keep], y[keep], noise[keep], tau2, ridge)
        mean, latent_var = deleted.predict(H[i:i+1], Z[i:i+1])
        np.testing.assert_allclose(residual[i], y[i] - mean[0], rtol=1e-10, atol=1e-10)
        np.testing.assert_allclose(
            obs_sd[i] ** 2, latent_var[0] + noise[i] + 1e-6,
            rtol=1e-10, atol=1e-10,
        )


@pytest.mark.parametrize("tau2", [0.0, 0.35])
@pytest.mark.parametrize("slope_ridge", [1e-3, 0.3])
def test_full_uk_replicate_reduction_matches_noise_refits(tau2, slope_ridge):
    H, Z, y, sigma2, counts = _data()
    noise = sigma2 / counts
    ridge = np.diag([1e-6, slope_ridge, slope_ridge])
    full = _fit_fixed_uk(H, Z, y, noise, tau2, ridge)

    for i in range(len(y)):
        new_noise = noise.copy()
        new_noise[i] = max(sigma2[i] / (counts[i] + 1), 1e-7)
        updated = _fit_fixed_uk(H, Z, y, new_noise, tau2, ridge)
        # predict includes both the residual GP and the refitted trend covariance.
        _, old_var = full.predict(H[i:i+1], Z[i:i+1])
        _, new_var = updated.predict(H[i:i+1], Z[i:i+1])
        reduction = full.rank1_replicate_var_reduction(i, sigma2[i], int(counts[i]))
        assert reduction >= 0.0
        np.testing.assert_allclose(reduction, old_var[0] - new_var[0], rtol=1e-9, atol=1e-10)


def test_replicate_reduction_keeps_existing_noise_floor():
    H, Z, y, sigma2, counts = _data()
    sigma2[2] = 1e-8
    noise = np.maximum(sigma2 / counts, 1e-7)
    ridge = np.diag([1e-6, 1e-3, 1e-3])
    full = _fit_fixed_uk(H, Z, y, noise, 0.35, ridge)
    assert full.rank1_replicate_var_reduction(2, sigma2[2], int(counts[2])) == 0.0
