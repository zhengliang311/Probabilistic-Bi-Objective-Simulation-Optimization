import json

import numpy as np
import pytest
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import OptimizeResult, minimize

from research_v4.features import matern52, tan_features
from research_v4.objective_models import _FitProblem, _ObjectiveModel, _constant_noise_residual_likelihood, _feature_scale_likelihood, _one_newton_score_step, fit_objective, replicated_gaussian_nll, update_objective


def test_raw_and_aggregated_full_gaussian_likelihood_are_equal():
    raw = np.array([0.2, 0.5, -0.1, 1.1, 0.9])
    group = np.array([0, 0, 0, 1, 1])
    counts = np.bincount(group)
    means = np.array([raw[group == i].mean() for i in range(2)])
    sse = np.array([np.sum((raw[group == i] - means[i]) ** 2) for i in range(2)])
    kernel = np.array([[0.8, 0.3], [0.3, 0.6]])
    noise = np.array([0.15, 0.4])
    covariance = kernel[group[:, None], group] + np.diag(noise[group])
    factor = cho_factor(covariance, lower=True)
    raw_nll = 0.5 * (raw @ cho_solve(factor, raw) + np.linalg.slogdet(covariance)[1] + len(raw) * np.log(2 * np.pi))
    assert replicated_gaussian_nll(means, counts, sse, kernel, noise) == pytest.approx(raw_nll, abs=2e-13)


def test_feature_plus_residual_posterior_matches_raw_joint_conditioning():
    x = np.array([[0.0], [0.4], [1.0]])
    means = np.array([-0.2, 0.7, 0.1])
    training = _FitProblem(x, np.full(3, 2), means, np.full(3, 0.2), True, False)
    params = np.log([0.7, 0.5, 0.6])
    model = _ObjectiveModel(training, params, {})
    new = np.array([[0.15], [0.7]])
    prediction = model.predict(new)
    group = np.repeat(np.arange(3), 2)
    xr = x[group]
    raw_y = np.repeat(means, 2) + np.tile([-np.sqrt(0.1), np.sqrt(0.1)], 3)

    def kernel(a, b):
        return training.scale ** 2 * (0.7 * tan_features(a) @ tan_features(b).T / 3 + 0.5 * matern52(a, b, 0.6))

    raw_covariance = kernel(xr, xr) + np.eye(6) * 0.2
    cross = kernel(new, xr)
    expected_mean = training.offset + cross @ np.linalg.solve(raw_covariance, raw_y - training.offset)
    expected_covariance = kernel(new, new) - cross @ np.linalg.solve(raw_covariance, cross.T)
    np.testing.assert_allclose(prediction["mean"], expected_mean, atol=2e-13)
    np.testing.assert_allclose(prediction["covariance"], expected_covariance, atol=2e-13)
    np.testing.assert_allclose(prediction["noise_variance"], 0.2)


def test_more_replicates_reduce_latent_variance_at_fixed_parameters():
    x, means = np.array([[0.0], [0.5], [1.0]]), np.array([0.0, 1.0, 0.0])
    predictions = []
    for count in (2, 20):
        problem = _FitProblem(x, np.full(3, count), means, np.full(3, (count - 1) * 0.1), True, False)
        predictions.append(_ObjectiveModel(problem, np.log([0.7, 0.5, 0.6]), {}).predict(x))
    assert np.all(predictions[1]["latent_variance"] < predictions[0]["latent_variance"])
    np.testing.assert_allclose(predictions[0]["noise_variance"], predictions[1]["noise_variance"])


def test_joint_kernel_and_log_noise_gradients_match_finite_differences():
    x = np.linspace(0, 1, 5)[:, None]
    problem = _FitProblem(x, np.array([3, 4, 5, 6, 7]), np.array([0.3, 0.5, -0.1, 0.8, 0.7]),
                          np.array([0.1, 0.3, 0.2, 0.5, 0.4]), True, True)
    params = np.r_[np.log([0.6, 0.3, 0.4]), np.linspace(-0.2, 0.3, 5)]
    _, analytical = problem.loss(params)
    numerical = []
    for j in range(len(params)):
        step = np.zeros(len(params))
        step[j] = 1e-6
        numerical.append((problem.loss(params + step)[0] - problem.loss(params - step)[0]) / 2e-6)
    np.testing.assert_allclose(analytical, numerical, rtol=2e-5, atol=2e-6)


@pytest.mark.parametrize("residual,hetero", [(False, False), (True, False), (True, True)])
def test_small_training_only_fits_are_finite_and_report_convergence(residual, hetero):
    x = np.linspace(0, 1, 7)[:, None]
    counts = np.full(7, 16)
    means = 0.4 + 2 * x[:, 0] - x[:, 0] ** 2
    sse = 15 * np.array([0.02, 0.02, 0.03, 0.04, 0.08, 0.12, 0.12])
    model = fit_objective(x, counts, means, sse, residual, hetero)
    prediction = model.predict([[0.1], [0.6], [0.9]])
    json.dumps(model.diagnostics)
    assert model.diagnostics["converged"], model.diagnostics
    assert all(np.isfinite(value).all() for value in prediction.values())
    assert np.all(prediction["latent_variance"] >= 0) and np.all(prediction["noise_variance"] > 0)
    if not hetero:
        np.testing.assert_allclose(prediction["noise_variance"], sse.sum() / (counts.sum() - len(counts)))
    else:
        assert prediction["noise_variance"][-1] > prediction["noise_variance"][0]


def test_no_replication_information_is_not_silently_zero_noise():
    with pytest.raises(ValueError, match="replicate variance"):
        fit_objective([[0], [1]], [1, 1], [0, 1], [0, 0], False)


def test_low_rank_scalar_likelihood_and_gradient_equal_dense_feature_model():
    x = np.linspace(0, 1, 9)[:, None]
    training = _FitProblem(x, np.full(9, 16), np.sin(x[:, 0]), np.full(9, 0.03), False, False)
    constant, evaluate = _feature_scale_likelihood(training)
    for log_scale in (-10.0, -2.0, 1.0, 5.0):
        value, derivative = evaluate(log_scale)
        dense_value, dense_gradient = training.loss(np.array([log_scale]))
        assert constant + value == pytest.approx(dense_value, rel=1e-8, abs=1e-8)
        assert derivative == pytest.approx(dense_gradient[0], rel=1e-6, abs=1e-7)
        finite_difference = (evaluate(log_scale + 1e-5)[0] - evaluate(log_scale - 1e-5)[0]) / 2e-5
        assert derivative == pytest.approx(finite_difference, rel=1e-6, abs=1e-7)


@pytest.mark.parametrize("hetero", [False, True])
def test_equal_ard_scales_reproduce_isotropic_likelihood_posterior_and_gradient(hetero):
    x = np.array([[0, 0.1], [0.2, 0.8], [0.6, 0.4], [1, 0.9]])
    data = (x, [5, 6, 7, 8], [0.2, 0.6, -0.1, 0.9], [0.2, 0.3, 0.2, 0.4], True, hetero)
    iso, ard = _FitProblem(*data), _FitProblem(*data, ard=True)
    noise_parameters = np.linspace(-0.2, 0.2, 4) if hetero else []
    pi = np.r_[np.log([0.6, 0.3, 0.4]), noise_parameters]
    pa = np.r_[np.log([0.6, 0.3, 0.4, 0.4]), noise_parameters]
    vi, gi = iso.loss(pi)
    va, ga = ard.loss(pa)
    assert va == pytest.approx(vi, abs=2e-13)
    np.testing.assert_allclose(ga[:2], gi[:2], atol=2e-13)
    assert ga[2:4].sum() == pytest.approx(gi[2], abs=2e-13)
    np.testing.assert_allclose(ga[4:], gi[3:], atol=2e-13)
    new = np.array([[0.1, 0.3], [0.8, 0.7]])
    predicted_iso = _ObjectiveModel(iso, pi, {}).predict(new)
    predicted_ard = _ObjectiveModel(ard, pa, {}).predict(new)
    for key in predicted_iso:
        np.testing.assert_allclose(predicted_ard[key], predicted_iso[key], atol=2e-13)


def test_unequal_ard_lengthscale_gradients_match_finite_differences():
    x = np.array([[0, 0.1, 0.2], [0.2, 0.8, 0.5], [0.6, 0.4, 0.9], [1, 0.9, 0.1]])
    problem = _FitProblem(x, [5, 6, 7, 8], [0.2, 0.6, -0.1, 0.9], [0.2, 0.3, 0.2, 0.4], True, True, ard=True)
    parameters = np.r_[np.log([0.6, 0.3, 0.2, 0.5, 0.9]), np.linspace(-0.2, 0.2, 4)]
    analytical = problem.loss(parameters)[1]
    numerical = []
    for j in range(len(parameters)):
        step = np.zeros(len(parameters))
        step[j] = 1e-6
        numerical.append((problem.loss(parameters + step)[0] - problem.loss(parameters - step)[0]) / 2e-6)
    np.testing.assert_allclose(analytical, numerical, rtol=2e-5, atol=2e-6)


def test_ard_fit_exposes_each_scale_without_changing_constant_noise():
    x = np.array([[0, 0], [0.2, 0.8], [0.4, 0.3], [0.6, 0.9], [0.8, 0.5], [1, 1]])
    model = fit_objective(x, np.full(6, 8), [0.1, 0.4, 0.2, 0.9, 0.6, 1.2], np.full(6, 0.14), True, False, ard=True)
    assert model.diagnostics["ard"] is True
    assert len(model.diagnostics["residual_lengthscale"]) == 2
    assert all(0.03 - 1e-15 <= value <= 3 + 1e-15 for value in model.diagnostics["residual_lengthscale"])
    json.dumps(model.diagnostics)
    np.testing.assert_allclose(model.predict([[0.1, 0.5]])["noise_variance"], 0.02)


@pytest.mark.parametrize("ard", [False, True])
def test_sequential_conditioning_preserves_physical_model_and_matches_all_raw_observations(ard):
    x = np.array([[0, .1], [.4, .8], [1, .5]])
    old = _FitProblem(x, [2]*3, [.2, .7, .1], [.2]*3, True, False, ard=ard)
    parameters = np.log([.7, .5, .6, .3] if ard else [.7, .5, .6])
    model = _ObjectiveModel(old, parameters, {})
    updated_x = np.vstack((x, [.3, .2]))
    raw = [np.array([2., 3., 4.]), np.array([1., 3.]), np.array([-1., 1., 2.]), np.array([4., 8.])]
    counts = np.array([len(y) for y in raw])
    means = np.array([np.mean(y) for y in raw])
    sse = np.array([np.sum((y-y.mean())**2) for y in raw])
    updated = update_objective(model, updated_x, counts, means, sse)
    query = np.array([[.1, .2], [.9, .7]])
    prediction = updated.predict(query)
    expanded_x = np.repeat(updated_x, counts, axis=0)
    physical_kernel = lambda a, b: old.scale**2 * model.kernel(a, b)
    physical_noise = old.scale**2 * old.base_noise
    covariance = physical_kernel(expanded_x, expanded_x) + np.eye(sum(counts))*physical_noise
    cross = physical_kernel(query, expanded_x)
    expected_mean = old.offset + cross @ np.linalg.solve(covariance, np.concatenate(raw)-old.offset)
    expected_covariance = physical_kernel(query, query) - cross @ np.linalg.solve(covariance, cross.T)
    np.testing.assert_allclose(prediction["mean"], expected_mean, atol=1e-12)
    np.testing.assert_allclose(prediction["covariance"], expected_covariance, atol=1e-12)
    np.testing.assert_allclose(prediction["noise_variance"], physical_noise)
    assert updated.training.offset == old.offset and updated.training.scale == old.scale
    assert updated.diagnostics["current_pooled_within_noise_variance"] == pytest.approx(sse.sum()/sum(counts-1))
    # A second update also retains the parameter-fit model, not a new normalization.
    again = update_objective(updated, updated_x, counts, means, sse)
    np.testing.assert_allclose(again.predict(query)["mean"], prediction["mean"], atol=1e-12)


def test_sequential_full_refit_matches_direct_fit_and_refreshes_noise():
    x = np.array([[0.], [.3], [.6], [1.]])
    previous = fit_objective(x, [2]*4, [0., .4, .5, 1.], [.1]*4, residual=False)
    args = (x, [5]*4, [1., 2., 3., 4.], [.8]*4)
    updated = update_objective(previous, *args, refit=True)
    direct = fit_objective(*args, residual=False)
    for key, value in direct.predict(x).items():
        np.testing.assert_allclose(updated.predict(x)[key], value, atol=1e-12)
    assert updated.training.offset != previous.training.offset
    np.testing.assert_allclose(updated.predict(x)["noise_variance"], .2)


@pytest.mark.parametrize("ard", [False, True])
def test_whitened_feature_residual_likelihood_equals_raw_responses_and_gradient(ard):
    x = np.array([[0., .1], [.2, .8], [.6, .4], [1., .9]])
    raw = [np.array([.1, .3, -.1]), np.array([.5, .4]),
           np.array([-.1, -.3, .2, 0.]), np.array([.8, 1.0, .7])]
    counts = np.array([len(y) for y in raw])
    means = np.array([y.mean() for y in raw])
    sse = np.array([np.sum((y-y.mean())**2) for y in raw])
    training = _FitProblem(x, counts, means, sse, True, False, ard=ard)
    constant, evaluate = _constant_noise_residual_likelihood(training)
    for feature_amplitude in (.6, 6000.):
        parameters = np.log([feature_amplitude, .3, .4, .7] if ard else [feature_amplitude, .3, .4])
        value, gradient = evaluate(parameters)
        dense_value, dense_gradient = training.loss(parameters)
        assert constant+value == pytest.approx(dense_value, abs=2e-9)
        np.testing.assert_allclose(gradient, dense_gradient, rtol=2e-7, atol=2e-8)
        model = _ObjectiveModel(training, parameters, {})
        expanded_x = np.repeat(x, counts, axis=0)
        physical_noise = training.scale**2 * training.base_noise
        covariance = training.scale**2 * model.kernel(expanded_x, expanded_x) + np.eye(sum(counts))*physical_noise
        centered = np.concatenate(raw)-training.offset
        raw_nll = .5*(centered @ np.linalg.solve(covariance, centered)
                        + np.linalg.slogdet(covariance)[1] + sum(counts)*np.log(2*np.pi))
        assert constant+value+sum(counts)*np.log(training.scale) == pytest.approx(raw_nll, abs=2e-9)
        numerical = []
        for j in range(len(parameters)):
            step = np.zeros(len(parameters)); step[j] = 1e-5
            numerical.append((evaluate(parameters+step)[0]-evaluate(parameters-step)[0])/2e-5)
        np.testing.assert_allclose(gradient, numerical, rtol=3e-6, atol=3e-7)


def test_one_newton_step_solves_same_gaussian_likelihood_score_without_relaxing_tolerance():
    x = np.random.default_rng(204).uniform(size=(24, 2))
    training = _FitProblem(x, np.full(24, 8), np.sin(4*x[:, 0])+.3*x[:, 1],
                           np.full(24, 7*.0025), True, False)
    _, loss = _constant_noise_residual_likelihood(training)
    optimum = minimize(loss, training.initial, jac=True, method="L-BFGS-B", bounds=training.bounds,
                       options={"maxiter": 350, "maxls": 30, "ftol": 1e-10, "gtol": 1e-5})
    assert optimum.success
    nearby = optimum.x.copy(); nearby[1] += 1e-4
    failed = OptimizeResult(x=nearby, success=False, message="ABNORMAL: ", nit=12, nfev=40)
    old_value, old_gradient = loss(nearby)
    assert np.max(np.abs(old_gradient)) > 1e-5
    refined, details = _one_newton_score_step(loss, failed, training.bounds)
    assert not failed.success and failed.message == "ABNORMAL: "
    assert refined.success and details["converged"]
    assert details["minimum_free_hessian_eigenvalue"] > 0
    new_value, new_gradient = loss(refined.x)
    assert np.max(np.abs(new_gradient)) <= 1e-5
    assert new_value < old_value
    assert all(lo <= p <= hi for p, (lo, hi) in zip(refined.x, training.bounds))


@pytest.mark.parametrize("heteroscedastic", [False, True])
def test_additive_residual_likelihood_gradient_and_posterior_match_coordinate_kernel(heteroscedastic):
    x = np.array([[0., .1, .2, .3, .4], [.2, .8, .5, .1, .7],
                  [.6, .4, .9, .8, .2], [1., .9, .1, .5, .6]])
    counts = np.array([5, 6, 7, 8])
    means = np.array([.2, .6, -.1, .9])
    sse = np.array([.2, .3, .2, .4])
    training = _FitProblem(x, counts, means, sse, True, heteroscedastic,
                           residual_kernel="additive")
    parameters = np.r_[np.log([.6, .3, .4]), np.linspace(-.2, .2, len(x))] if heteroscedastic else np.log([.6, .3, .4])
    dense_value, dense_gradient = training.loss(parameters)
    if heteroscedastic:
        evaluate = training.loss
    else:
        constant, stable_evaluate = _constant_noise_residual_likelihood(training)
        stable_value, stable_gradient = stable_evaluate(parameters)
        assert constant + stable_value == pytest.approx(dense_value, abs=2e-12)
        np.testing.assert_allclose(stable_gradient, dense_gradient, rtol=2e-8, atol=2e-9)
        evaluate = stable_evaluate
    numerical = []
    for j in range(len(parameters)):
        step = np.zeros(len(parameters)); step[j] = 1e-6
        numerical.append((evaluate(parameters + step)[0] - evaluate(parameters - step)[0]) / 2e-6)
    np.testing.assert_allclose(evaluate(parameters)[1], numerical, rtol=2e-5, atol=2e-6)

    model = _ObjectiveModel(training, parameters, {})
    query = np.array([[.1, .3, .4, .5, .6], [.8, .2, .9, .1, .7]])
    sf, sr, lengthscale, noise = training.unpack(parameters)

    def expected_kernel(a, b):
        feature = sf * tan_features(a) @ tan_features(b).T / tan_features(a).shape[1]
        additive = sum(matern52(a[:, j:j + 1], b[:, j:j + 1], lengthscale)
                       for j in range(a.shape[1])) / a.shape[1]
        return feature + sr * additive

    np.testing.assert_allclose(model.kernel(query, x), expected_kernel(query, x), atol=2e-15)
    np.testing.assert_allclose(np.diag(model.kernel(query, query)), sf * np.sum(tan_features(query) ** 2, axis=1)
                               / tan_features(query).shape[1] + sr, atol=2e-15)
    cross, prior = expected_kernel(query, x), expected_kernel(query, query)
    grouped = expected_kernel(x, x) + np.diag(noise / counts)
    expected_mean = training.offset + training.scale * cross @ np.linalg.solve(grouped, training.means)
    expected_covariance = training.scale ** 2 * (prior - cross @ np.linalg.solve(grouped, cross.T))
    prediction = model.predict(query)
    np.testing.assert_allclose(prediction["mean"], expected_mean, atol=2e-12)
    np.testing.assert_allclose(prediction["covariance"], expected_covariance, atol=2e-12)
    np.testing.assert_allclose(prediction["latent_variance"], np.diag(expected_covariance), atol=2e-12)


def test_additive_fit_has_same_parameter_count_and_survives_sequential_update():
    rng = np.random.default_rng(38)
    x = rng.uniform(size=(12, 5))
    counts = np.full(len(x), 8)
    means = .2 + x[:, 0] + x[:, 1] ** 2 - .5 * x[:, 2]
    sse = np.full(len(x), .21)
    isotropic = fit_objective(x, counts, means, sse, True)
    additive = fit_objective(x, counts, means, sse, True, residual_kernel="additive")
    assert additive.diagnostics["converged"], additive.diagnostics
    assert len(additive.parameters) == len(isotropic.parameters) == 3
    assert additive.diagnostics["residual_kernel"] == "additive"
    assert additive.training.residual_kernel == "additive"
    updated = update_objective(additive, x, counts + 1, means + .01, sse + .02)
    np.testing.assert_allclose(updated.kernel(x, x), additive.kernel(x, x), atol=2e-12)
    assert updated.training.residual_kernel == "additive"
    direct = fit_objective(x, counts + 1, means + .01, sse + .02, True, residual_kernel="additive")
    refitted = update_objective(additive, x, counts + 1, means + .01, sse + .02, refit=True)
    np.testing.assert_allclose(refitted.predict(x)["mean"], direct.predict(x)["mean"], atol=2e-12)
    assert refitted.training.residual_kernel == "additive"
    with pytest.raises(ValueError, match="shared lengthscale"):
        fit_objective(x, counts, means, sse, True, residual_kernel="additive", ard=True)
