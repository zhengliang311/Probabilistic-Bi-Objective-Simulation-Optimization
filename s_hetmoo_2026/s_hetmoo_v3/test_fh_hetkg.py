"""Numerical identities, statistical controls and local development timings."""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import ndtr, ndtri

from .fh_chv_kg import (
    bvnorm_cdf, compute_certification_demand, compute_ehvi_2d,
    compute_exclusive_and_marginal_hv, compute_kg_exp, compute_kg_rep, projected_rho,
    realized_utility, select_bayes_optimal_frontier,
)
from .joint_hetgp import (
    JointHetGP, matern52, recondition, reml_value_gradient, transform_basis, variance_likelihood,
)
from .optimizer_v3 import (
    FHHetKGConfig, FHHetKGOptimizer, _allocation, _best_exploration, _feasibility, _objectives,
)
from .tail_gp import fit_tail_gp, probit_likelihood

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem


def _replicates():
    rng = np.random.default_rng(100)
    n = np.array([1, 2, 3, 5, 1, 2, 5, 3])
    x = rng.random((len(n), 4))
    draws = [rng.normal(size=i) for i in n]
    mean = np.array([y.mean() for y in draws])
    sse = np.array([y.var()*len(y) for y in draws])
    return x, n, mean, sse, np.concatenate(draws)


def _central(fun, x, h=1e-5):
    return np.array([(fun(x+v) - fun(x-v))/(2*h) for v in h*np.eye(len(x))])


def _precision(C):
    inv = np.linalg.inv(C)
    a = inv.sum(axis=0)
    return inv - np.outer(a, a)/a.sum(), np.linalg.slogdet(C)[1] + np.log(a.sum())


def test_compressed_reml_and_draw_deletion():
    x, n, y, sse, draws = _replicates()
    theta = np.log([1., .3, 1., 2., .5, 1.])
    eta = np.linspace(-2, .5, len(n))
    i = np.repeat(np.arange(len(x)), n)
    z = x - x.mean(0)
    K = matern52(x, x, np.exp(theta[2:])) + .3*z@z.T/4
    P, logdet = _precision(K[i[:, None], i] + np.diag(np.exp(eta[i])))
    exact = -.5*(logdet + draws @ P @ draws)
    ell = reml_value_gradient(theta, x, n, y, sse, eta)[0]
    assert abs(ell - exact) < 1e-9

    m = JointHetGP.fit(x, n, y, sse)
    mu, v, noise = m.train_posteriors_and_lodo(draws)
    K = m.K + m.jitter * np.eye(len(n))
    P, _ = _precision(K[i[:, None], i] + np.diag(noise))
    np.testing.assert_allclose(mu, draws - (P@draws)/P.diagonal(), atol=1e-9)
    np.testing.assert_allclose(v, 1/P.diagonal() - noise, atol=1e-9)


def test_analytic_scores():
    x, n, y, sse, _ = _replicates()
    theta = np.linspace(-1, .5, 6)
    eta = np.linspace(-2, .5, len(n))

    def reml(t):
        return reml_value_gradient(t[:6], x, n, y, sse, t[6:])

    p = np.r_[theta, eta]
    _, gt, ge = reml(p)
    numeric = _central(lambda z: reml(z)[0], p)
    assert np.max(np.abs(np.r_[gt, ge] - numeric)) < 1e-6

    K = matern52(x, x, np.ones(x.shape[1]))
    data = (n, sse, y, K)
    _, g, W, *_ = variance_likelihood(eta, *data)

    def posterior(e):
        return variance_likelihood(e, *data)[0] - .5*e @ np.linalg.solve(K, e)

    assert np.max(np.abs(_central(posterior, eta) - g + np.linalg.solve(K, eta))) < 1e-6
    assert np.linalg.eigvalsh(W).min() >= 0
    _, g, W, *_ = variance_likelihood(eta, n, sse, y, 1e16*np.eye(len(y)))
    np.testing.assert_allclose(g, .5*(sse*np.exp(-eta) - (n-1)), atol=1e-14)
    np.testing.assert_allclose(W, .5*np.diag(n-1), atol=1e-14)


def test_joint_reml_mode_evidence_and_covariance():
    x = np.arange(8)/7
    n, y, sse = np.full(8, 3.), np.sin(5*x), 2*np.exp(6*x-5)
    U = x[:, None]
    m = JointHetGP.fit(U, n.copy(), y, sse)
    null = JointHetGP.fit(U, n, y, sse, use_heteroscedastic=False)
    assert null.joint_evidence == null.ell_reml < m.joint_evidence
    assert null.variance.eta0 == pytest.approx(m.variance.eta0)
    assert abs(reml_value_gradient(null.theta, U, n, y, sse, null.variance.eta,
                                   null.jitter)[2].sum()) < 1e-5

    # Check the initial mode, an extra draw at an existing site and a new site.
    for update in range(3):
        if update == 1:
            n[0] += 1
        if update == 2:
            U = np.vstack((U, [[.35]]))
            n, y, sse = np.r_[n, 1.], np.r_[y, .9], np.r_[sse, 0.]
        if update:
            m = recondition(m, U, n.copy(), y, sse)
        v = m.variance
        assert v.tau2 > 0
        K = v.tau2 * (matern52(U, U, v.psi) + 1e-10*np.eye(len(n)))
        eta = v.eta

        def objective(e):
            P, ld = _precision(m.K + np.diag(np.exp(e)/n + m.jitter))
            u = e - v.eta0
            return -.5*(ld + y @ P @ y + (n-1) @ e + sse @ np.exp(-e)
                        + np.log(n).sum() + u @ np.linalg.solve(K, u))

        lam = np.exp(eta)/n
        P, _ = _precision(m.K + np.diag(lam + m.jitter))
        g = .5*(sse*np.exp(-eta) - (n-1) + lam*((P @ y)**2 - P.diagonal()))
        assert np.max(abs(g - np.linalg.solve(K, eta - v.eta0))) < 1e-5
        assert np.max(abs(np.linalg.cholesky(K).T @ g - v.v)) < 1e-6
        assert np.max(abs(_central(objective, eta))) < 1e-5
        for step in (.01, 1e-4):
            for d in step*np.eye(len(n)):
                assert max(objective(eta+d), objective(eta-d)) < objective(eta)

        W = .5*(np.diag(n-1) + np.outer(lam, lam)*P**2)
        amps = np.array([.25, 1., 4.])
        prior = np.exp(-.5*(np.log(amps)/2)**2)
        log_prior = np.log(prior[amps == v.tau2].item()/prior.sum())
        spread = np.log(v.psi[v.psi > 0]/np.sqrt(6/U.shape[1]))
        evidence = objective(eta) - .5*np.linalg.slogdet(np.eye(len(n))+K@W)[1]
        assert m.joint_evidence == pytest.approx(evidence + log_prior - spread@spread/8, abs=1e-9)
        post = np.linalg.inv(np.linalg.inv(K) + W)
        np.testing.assert_allclose(m.train_log_variance_uncertainty(), post.diagonal(), atol=1e-9)
        query = np.array([[.12], [.47], [.81]])
        k = v.tau2*matern52(U, query, v.psi)
        beta = np.linalg.solve(K, k)
        expected = v.tau2 - np.sum(beta*(k - post@beta), axis=0)
        np.testing.assert_allclose(m.predict_log_var(query)[1], expected, atol=1e-9)


@pytest.mark.parametrize("polish", [False, True])
def test_laplace_variance_stalled_newton(monkeypatch, polish):
    from . import joint_hetgp as gp

    m = 400
    x = np.linspace(0., 1., m)[:, None]
    psi = np.ones(1)
    K = matern52(x, x, psi)
    data = (np.full(m, 3.), 2*np.exp(.4*x[:, 0]-.2), np.zeros(m), np.eye(m))
    solve = gp.cho_solve
    gradients = []

    def stalled_step(factor, grad, **kwargs):
        gradients.append(grad)
        step = solve(factor, grad, **kwargs)
        # Keep the first Fisher step. Overshoot even at the last backtrack
        # on Newton and, in the polish case, on its Fisher retry.
        if len(gradients) == 2 or (polish and len(gradients) == 3):
            return 1e32 * step
        return step

    monkeypatch.setattr(gp, "cho_solve", stalled_step)
    with patch.object(gp, "minimize", wraps=gp.minimize) as minimize:
        mode = gp.laplace_variance(K, 0., psi, data, log_prior=-.5)
    np.testing.assert_array_equal(gradients[1], gradients[2])
    assert minimize.call_count == int(polish)
    if polish:
        assert minimize.call_args.kwargs["method"] == "L-BFGS-B"

    L, M = mode.L_eta, mode.L_M
    assert np.linalg.cond(L) > 1e5
    ll, g, W, *_ = variance_likelihood(mode.eta, *data)
    grad = L.T @ g - mode.v
    assert np.max(abs(grad)) < 1e-5
    assert np.max(abs(L @ grad)) < 1e-4
    curvature = np.eye(m) + L.T @ W @ L
    np.testing.assert_allclose(M, np.linalg.cholesky(curvature), rtol=0, atol=1e-9)
    assert np.isfinite(mode.evidence)
    evidence = ll - .5*(mode.v @ mode.v) - .5*np.linalg.slogdet(curvature)[1] - .5
    assert abs(mode.evidence - evidence) < 1e-9


def test_laplace_variance_unrep_refinement(monkeypatch):
    from . import joint_hetgp as gp

    # Alternating observations give zero REML score at eta0. The last
    # whitened coordinate barely moves the nearly singular Matérn field.
    m = 450
    x = np.linspace(0., 1., m)[:, None]
    psi = np.ones(1)
    K = matern52(x, x, psi)
    y = (-1.)**np.arange(m) * np.sqrt(2e-6*(1-1/m))
    data = (np.ones(m), np.zeros(m), y, 1e-6*np.eye(m))
    args = (K, np.log(1e-6), psi, data)
    start = np.zeros(m)
    start[-1] = 3.1e-5
    solve = gp.cho_solve
    steps = []

    def stalled_polish(fun, v, **kwargs):
        assert kwargs["method"] == "L-BFGS-B"
        fun(v * (30/31))  # A better trial discarded by the optimizer.
        value, grad = fun(v)
        assert abs(value) > 1e3 and np.max(abs(grad)) == pytest.approx(3.1e-5)
        return SimpleNamespace(x=v, success=False, message="ABNORMAL_TERMINATION_IN_LNSRCH")

    def stalled_step(factor, grad, **kwargs):
        steps.append(np.max(abs(grad)))
        # Stall primary Fisher and both undamped retries. A half correction
        # still needs a second iteration, even with the gain rounded to zero.
        if len(steps) <= 3:
            return np.zeros_like(grad)
        step = solve(factor, grad, **kwargs)
        return .5*step if len(steps) == 4 else step

    monkeypatch.setattr(gp, "minimize", stalled_polish)
    monkeypatch.setattr(gp, "cho_solve", stalled_step)
    monkeypatch.setattr(gp, "_gain_bound", lambda *a: 0.)
    with patch.object(gp, "_curvature_factor", wraps=gp._curvature_factor) as factor:
        mode = gp.laplace_variance(*args, start=start)
    assert factor.call_args_list[3].args[2] == 1e-6
    assert steps[1] == pytest.approx(3e-5)
    assert steps[4] == pytest.approx(1.5e-5, rel=1e-5)
    assert np.linalg.cond(mode.L_eta) > 1e5
    ll, g, W, *_ = variance_likelihood(mode.eta, *data)
    grad = mode.L_eta.T @ g - mode.v
    assert np.max(abs(grad)) < 1e-5 and np.max(abs(mode.L_eta @ grad)) < 1e-4
    np.testing.assert_array_equal(mode.L_M, gp._curvature_factor(mode.L_eta, W))
    assert mode.evidence == ll - .5*(mode.v @ mode.v) - np.log(mode.L_M.diagonal()).sum()


def test_laplace_variance_roundoff_requires_small_residuals(monkeypatch):
    from . import joint_hetgp as gp

    def attempt(m, count, correction, peak=3e-5):
        data = (np.full(m, 3.), np.full(m, 2 + .25*(1-1/m)), np.zeros(m), np.eye(m))
        start = np.zeros(m)
        start[-count:] = peak
        step = np.zeros(m)

        def stalled_polish(fun, v, **kwargs):
            # Stall primary Fisher scoring, then control the refinement steps.
            step[-1] = correction
            return SimpleNamespace(x=v, success=False)

        monkeypatch.setattr(gp, "minimize", stalled_polish)
        monkeypatch.setattr(gp, "cho_solve", lambda *a, **kw: step)
        return gp.laplace_variance(np.ones((m, m)), 0., np.ones(1), data, start=start)

    assert attempt(200, 1, -1e-24).v[-1] == 3e-5
    assert attempt(200, 1, 0.).v[-1] == 3e-5  # All damping shifts exhausted.
    with pytest.raises(ArithmeticError, match="REML Fisher scoring failed"):
        attempt(200, 1, 0., peak=6e-5)
    with pytest.raises(ArithmeticError, match="REML Fisher scoring failed"):
        attempt(199, 1, -1e-24)
    with pytest.raises(ArithmeticError, match="REML Fisher scoring failed"):
        attempt(200, 10, -1e-24)  # RMS exceeds 5e-6.

    # Both residuals decrease for all 80 steps, so only the roundoff test
    # can admit the final point. The REML objective is about -366.
    ulp = np.spacing(366.)
    monkeypatch.setattr(gp, "_gain_bound", lambda *a: -100 * ulp)
    assert attempt(200, 1, -1e-8).v[-1] == pytest.approx(3e-5 - 80e-8)
    monkeypatch.setattr(gp, "_gain_bound", lambda *a: -201 * ulp)
    with pytest.raises(ArithmeticError, match="REML Fisher scoring failed"):
        attempt(200, 1, -1e-8)


def test_laplace_variance_polish_checks_stationarity(monkeypatch):
    from . import joint_hetgp as gp

    # At eta=0 the score vanishes. A small error in the last whitened
    # coordinate is amplified by the nearly rank-one kernel's inverse factor.
    m = 8
    data = (np.full(m, 3.), np.full(m, 2 + .25*(1-1/m)), np.zeros(m), np.eye(m))
    args = (np.ones((m, m)), 0., np.ones(1), data)
    start = np.zeros(m)
    start[-1] = 1e-4
    # Simulate an unresolved gain even though the full Fisher trial is stationary.
    monkeypatch.setattr(gp, "_gain_bound", lambda *a: -1.)
    monkeypatch.setattr(gp, "minimize", lambda f, x, **kw: SimpleNamespace(x=x, success=False))
    mode = gp.laplace_variance(*args, start=start)
    g = variance_likelihood(mode.eta, *data)[1]
    assert np.max(abs(mode.L_eta.T @ g - mode.v)) < 1e-6

    def stalled_polish(f, x, **kwargs):
        # The line search evaluates a more stationary trial, then discards it.
        f(x/10)
        f(x)
        return SimpleNamespace(x=x, success=True)

    monkeypatch.setattr(gp, "cho_solve", lambda *a, **kw: np.zeros(m))
    monkeypatch.setattr(gp, "minimize", stalled_polish)
    start[-1] = 5e-6
    mode = gp.laplace_variance(*args, start=start)
    np.testing.assert_array_equal(mode.v, start/10)
    g = variance_likelihood(mode.eta, *data)[1]
    assert np.max(abs(g - np.linalg.solve(mode.L_eta.T, mode.v))) > 1e-5
    np.testing.assert_array_equal(mode.alpha, g)
    with pytest.raises(ArithmeticError, match="REML Fisher scoring failed"):
        gp.laplace_variance(*args, start=1e4*start)


@pytest.mark.parametrize("d,gain,basis", [(7, 3., "box"), (8, 2., "box"), (8, 3., "spectral")])
def test_basis_competition(monkeypatch, d, gain, basis):
    def fit(U, n, y, sse, name, *args):
        # The raw REML likelihood prefers the opposite basis.
        return SimpleNamespace(basis=name, ell_reml=10.*(name != basis),
                               joint_evidence=gain*y[0] if name == "spectral" else 0.)

    monkeypatch.setattr(JointHetGP, "fit", staticmethod(fit))
    mean = np.array([[.25, .25, .5]])
    models, delta = FHHetKGOptimizer(None)._refit(np.zeros((1, d)), None, mean, mean, {})
    assert delta == (gain if d >= 8 else 0.)
    assert models[0].basis == basis


def test_null_and_disjoint_nonlinear_variance():
    rng = np.random.default_rng(100)
    x, test = rng.random((80, 20)), rng.random((500, 20))
    n = np.full(80, 8)
    mean = np.sin(4*x[:, 0])
    for strength in (0., 20.):
        eta = -3 + strength*(x[:, 4]-.5)**2
        draws = mean[:, None] + np.exp(.5*eta[:, None])*rng.normal(size=(80, 8))
        sse = n*draws.var(1)
        m = JointHetGP.fit(x, n, draws.mean(1), sse)
        if not strength:
            assert m.tau_eta == 0
            continue
        truth = -3 + strength*(test[:, 4]-.5)**2
        linear = np.linalg.lstsq(np.c_[np.ones(len(x)), x], np.log(sse/(n-1)), rcond=None)[0]
        hom = JointHetGP.fit(x, n, draws.mean(1), sse, use_heteroscedastic=False)
        gp, linear, null = [np.sqrt(np.mean((v-truth)**2)) for v in
                            (m.predict_log_var(test)[0], linear[0]+test@linear[1:],
                             hom.predict_log_var(test)[0])]
        print(f"Held-out log-variance RMSE  GP {gp:.6f}  linear {linear:.6f}  null {null:.6f}")
        assert m.tau_eta > 0 and gp < min(linear, null)
        np.testing.assert_allclose(m.train_log_variance_uncertainty(),
                                   m.predict_log_var(x)[1], atol=1e-9)


def test_deterministic_reconditioning():
    x, n, _, _, _ = _replicates()
    y = x[:, 0] + x[:, 1]**2
    sse = np.zeros(len(x))
    m = JointHetGP.fit(x[:-1], n[:-1], y[:-1], sse[:-1])
    updated = recondition(m, x, n, y, sse)
    assert updated.tau_eta == 0
    np.testing.assert_allclose(np.exp(updated.predict_log_var(x)[0]), 1e-8, atol=1e-15)
    C = updated.K + np.diag(1e-8/n + updated.jitter)
    np.testing.assert_allclose(updated.inv_l @ C @ updated.inv_l.T, np.eye(len(n)), atol=1e-8)


def test_probit_concavity_and_tail_shifts():
    site = np.repeat(np.arange(3), 2)
    offset = np.linspace(-2, 1, 6)
    slope = np.array([1., -.5, -.8, 1., .7, -.4])
    delta = np.linspace(-1, 1, 3)
    _, g, w = probit_likelihood(delta, site, offset, slope)
    assert np.all(w > 0)
    np.testing.assert_allclose(g, _central(lambda d: probit_likelihood(d, site, offset, slope)[0],
                                           delta), atol=1e-8)
    rng = np.random.default_rng(101)
    x, n = rng.random((64, 5)), np.full(64, 40)
    shape = (64, 40)
    samples = (rng.normal(size=shape), rng.exponential(size=shape)-1,
               np.maximum(0, rng.normal(size=shape)))
    for k, y in enumerate(samples):
        model = JointHetGP.fit(x, n, y.mean(1), n*y.var(1))
        for mode in ("pure_binomial", "residual_score"):
            tail = fit_tail_gp(model, y, 1.65, tail_mode=mode)
            assert tail.grad_norm < 1e-8
            shift, variance = tail.train_predict()
            assert np.all(variance >= 0)
            if k == 0:
                assert tail.weights[0] > .9 and abs(shift.mean()) < .01
            else:
                assert shift.mean() > .1
                assert (tail.mu_delta0 > 0) == (mode == "residual_score")


def test_bivariate_cdf_and_kg_limits():
    a = np.array([.5, -.4, .7, -1.3, 0., .3, .1])
    b = np.array([-.3, .8, -.1, .3, .001, .4, -.1])
    r = np.array([-.95, -.1, .3, .86, .999999, .999, -.99999])
    reference = []
    for x, y, rho in zip(a, b, r):
        def density(t):
            return np.exp(-.5*t*t)/np.sqrt(2*np.pi)*ndtr((y-rho*t)/np.sqrt(1-rho*rho))
        reference.append(quad(density, -12, x, epsabs=1e-13, epsrel=1e-13,
                              points=[y/rho])[0])
    assert np.max(np.abs(bvnorm_cdf(a, b, r) - reference)) < 1e-10
    q = np.linspace(-3., 3., 101)
    limit = compute_kg_exp(.01, q)
    assert np.max(np.abs(compute_kg_exp(.01, q, .999999) - limit)) < 1e-5
    np.testing.assert_allclose(compute_kg_exp(1., q, 1.), ndtr(q), atol=1e-14)
    assert abs(compute_kg_exp(1., 0., .999999) - .49928285512) < 1e-10
    for rho in (0., .2, .9, 1.):
        current = np.maximum(ndtr(q)-.75, 0)/.25
        np.testing.assert_allclose(compute_kg_rep(1., q, rho) + current,
                                   compute_kg_exp(1., q, rho), atol=1e-13)


def test_ehvi_against_200k_draws():
    front = np.array([[.2, .7], [.5, .4]])
    x, y = np.random.default_rng(100).normal([.45, .5], [.2, .15], size=(200000, 2)).T
    # Inclusion-exclusion of the two intersections with the new rectangle.
    def overlap(a, b):
        return np.maximum(1-np.maximum(x, a), 0)*np.maximum(1-np.maximum(y, b), 0)
    improvement = overlap(-np.inf, -np.inf) - overlap(.2, .7) - overlap(.5, .4) + overlap(.5, .7)
    expected = compute_ehvi_2d(.45, .2, .5, .15, front)
    assert abs(expected - improvement.mean()) < 4*improvement.std()/np.sqrt(len(x))
    assert compute_ehvi_2d(.2, 0, .7, 0, front) == 0


def test_horizon_deferral():
    q = np.array([ndtri(.75)])
    ch = tuple(np.array([v]) for v in (1., 1., 1., 0., 0., 0., 0.))
    demand = compute_certification_demand(.04, q, *ch, budget=100)
    assert 0 < demand <= 8
    assert compute_certification_demand(.04, q, *ch, budget=8) == min(2, demand)
    assert compute_certification_demand(.04, np.array([9.]), *ch) == 0
    f = np.array([[.8, .8]])
    admitted, _ = select_bayes_optimal_frontier(f, ndtr(q))
    cfg = FHHetKGConfig(total_budget=100)
    for H in (demand+1, demand):
        _, rep, binding = _allocation(cfg, H, f, q, ch, admitted)
        assert binding == (H == demand)
        np.testing.assert_allclose(rep, compute_kg_rep(.04, q, projected_rho(*ch)))
    # An uncertified dominator must not hide an admitted design.
    idx, _ = select_bayes_optimal_frontier([[.1, .1], [.4, .4]], [.74, .75])
    np.testing.assert_array_equal(idx, [1])
    assert realized_utility(f, [False]) == pytest.approx(-3*.04)


@pytest.mark.parametrize("h, demand, choice", [(1, 0, 3), (2, 8, 1)])
def test_horizon_action(monkeypatch, h, demand, choice):
    from . import optimizer_v3

    cfg = FHHetKGConfig(total_budget=32, use_tail_gp=False)
    q = np.array([-9., 9. if h == 1 else ndtri(.75)])
    ch = tuple(np.full(2, v) for v in (.25, .25, 1., 0., 0., 0., 0.))
    assert compute_certification_demand(.04, q[1:], *(c[1:] for c in ch), budget=32) == demand
    f = np.full((2, 2), .8)
    _, rep, binding = _allocation(cfg, h, f, q, ch, np.array([1]))
    assert binding == (h == 2)
    new_q = np.array([0., .8]) if h == 1 else np.array([2., .8])
    exp = compute_kg_exp([.04, .01], new_q, .1)
    if h == 1:
        assert exp[1] > exp[0] and compute_kg_exp([.04, .01], new_q).argmax() == 0
    else:
        assert rep[1] == pytest.approx(.009366, abs=5e-7)
        assert exp[0] == pytest.approx(.036360, abs=5e-7) and exp[0] > rep[1]

    def objectives(p, models, U=None):
        if U is None:
            return f
        return np.array([[.6, .8], [.75, .8]]), np.zeros((2, 2))

    def feasibility(p, model, tail, U=None):
        if U is None:
            return q, ch
        v = 1/(99*h)  # rho_h = 0.1
        return new_q[U[:, 0]-2], tuple(np.full(len(U), c) for c in (v, v, 1., 0., 0., 0., 0.))

    drawn = []

    def simulate(x, rng):
        drawn.append(x[0])
        return np.zeros(3)

    opt = FHHetKGOptimizer(SimpleNamespace(dim=1, normalize=lambda x: x, simulate=simulate), cfg)
    monkeypatch.setattr(optimizer_v3, "_initial", lambda *a: (np.arange(32-h) % 2)[:, None])
    monkeypatch.setattr(opt, "_refit", lambda *a: ([SimpleNamespace(basis="box")]*3, 0.))
    monkeypatch.setattr(optimizer_v3, "recondition", lambda m, *a: m)
    monkeypatch.setattr(optimizer_v3, "_objectives", objectives)
    monkeypatch.setattr(optimizer_v3, "_feasibility", feasibility)
    monkeypatch.setattr(optimizer_v3, "_candidates", lambda *a: np.array([[2], [3]]))
    opt.run(100)
    assert drawn[-h:] == [choice]*h


def test_frontier_scale_invariant_certification():
    q = np.array([9., .6, .6])
    ch = tuple(np.full(3, v) for v in (1., 1., 1., 0., 0., 0., 0.))
    cfg = FHHetKGConfig(total_budget=100)
    demands = []
    for hv in (.60, .01):
        # Rescale both distances from (1, 1). The two additional gains
        # are 1% and 0.05% of the admitted area, straddling the cutoff.
        f = 1 - np.sqrt(hv) * np.array([[1., 1.], [1.02, .5], [.5, 1.001]])
        admitted, _ = select_bayes_optimal_frontier(f, ndtr(q))
        delta, hv_adm = compute_exclusive_and_marginal_hv(f, admitted)
        assert hv_adm == pytest.approx(hv)
        scale = max(hv_adm, delta.max(), 1e-6)
        demand = compute_certification_demand(
            delta[:2], q[:2], *(c[:2] for c in ch), eps_cert=1e-3 * scale)
        assert 0 < demand < 8
        demands.append(demand)
        for remaining in (demand, demand + 1):
            parents, _, binding = _allocation(cfg, remaining, f, q, ch, admitted)
            np.testing.assert_array_equal(parents, [0, 1])
            assert binding == (remaining == demand)
    assert demands[0] == demands[1]


@pytest.mark.parametrize("q,variance,mu,sigma,horizon", [
    # At -15 the full-information probability is positive. One-step KG and EFI
    # vanish, leaving a mean-dominated candidate with the largest EHVI.
    ([-15., -15.], [.01, .01], [[.6, .6], [.5, .5]], [[3., 3.], [0., 0.]], 1),
    # Actual probability underflow. The best margin even has zero EHVI.
    ([-45., -40.], [1., 1.], [[.1, .1], [1.2, 1.2]], np.zeros((2, 2)), 9),
    # Both areas vanish. More information can outweigh a better current q.
    ([-.1, -.3], [.01, 1.], [[1.1, 1.1], [1.2, 1.2]], np.zeros((2, 2)), 9),
])
def test_feasibility_discovery(monkeypatch, q, variance, mu, sigma, horizon):
    from . import optimizer_v3

    def feasibility(p, model, tail, u):
        i = u[:, 0]
        v = np.asarray(variance)[i]
        margin = np.asarray(q)[i]
        base = ndtri(.05) - margin * np.sqrt(v)
        zero = np.zeros_like(v)
        return margin, (v, v, np.ones_like(v), zero, base, zero, base)

    monkeypatch.setattr(optimizer_v3, "_feasibility", feasibility)
    monkeypatch.setattr(optimizer_v3, "_objectives", lambda *args: (np.array(mu), np.array(sigma)))
    idx, value = _best_exploration(None, [None]*3, None, np.arange(2)[:, None],
                                   np.empty((0, 2)), horizon, .25, 0.)
    assert idx == 1 and value == 0.


def test_exact_exploration_maximum_and_ablations():
    p = build_synthetic_suite()["HD-Sparse-20"]
    unrep = FHHetKGConfig(total_budget=40, allow_replication=False)
    r = FHHetKGOptimizer(p, unrep).run(100)
    assert r.n_unique_designs == 40
    U = np.random.default_rng(100).random((256, p.dim))
    front = np.array([[.2, .8], [.6, .5]])
    mu, sig = _objectives(p, r.models, U)
    q, ch = _feasibility(p, r.models[2], r.tail_model, U)
    area = compute_ehvi_2d(mu[:, 0], sig[:, 0], mu[:, 1], sig[:, 1], front)
    for h, mode, b in [(1, "finite_horizon", 1), (5, "finite_horizon", 5), (8, "fixed_stage", 8),
                       (9, "finite_horizon", None), (9, "myopic", 1)]:
        rho = projected_rho(*ch, b=b, observed=False) if b else None
        values = compute_kg_exp(area, q, rho)
        idx, value = _best_exploration(p, r.models, r.tail_model, U, front, h, .25, 0, mode)
        assert idx == values.argmax()
        assert value == pytest.approx(values.max(), abs=1e-12)
    fixed = FHHetKGConfig(total_budget=40, horizon_mode="fixed_stage")
    r = FHHetKGOptimizer(p, fixed).run(100)
    assert r.n_init_evals == 7 and r.n_seq_replicate == 4


@pytest.mark.parametrize("method,admitted", [("FH-HetKG", 0), ("FH-HetKG-Hom", 1)])
def test_certified_utility(monkeypatch, method, admitted):
    from . import runner_v3 as runner

    prob = SimpleNamespace(hv_ref=(1., 1.), alpha=.05,
                           evaluate_oos=lambda x, **kw: (np.array([[.5, .5]]), np.zeros(1), np.zeros(1)))
    x = np.array([[3]])
    run = SimpleNamespace(recommended_x=x, total_evals=40, n_unique_designs=1,
                          avg_decision_ms=0., wall_time_sec=0.)
    extra = dict(n_admitted=admitted, recommended_p_feas=[.8 if admitted else .7])
    trace = [dict(recommended_x=x, n_admitted=1-admitted, evals=30, n_unique=1, n_seq_rep=10)]
    monkeypatch.setattr(runner, "find_spec", lambda name: None)
    monkeypatch.setattr(runner, "_build_problem", lambda name: prob)
    monkeypatch.setattr(runner, "_solve", lambda *args: (run, extra, None, trace))
    row = runner.run_single_experiment("ED-Staff-24", 40, method, 100, record_trace=True)
    assert row["recommended_x"] == [[3]] and row["u_beta"] == .25
    assert row["u_beta_certified"] == .25 * admitted
    snap = row["extra"]["trace"][0]
    assert snap["u_beta"] == .25 and snap["u_beta_certified"] == .25 * (1-admitted)


def test_panel_requires_matching_receipts(tmp_path):
    from cluster.fh_hetkg_dev_20261227 import analyze_dev_on_hpc as analyzer

    panel = json.loads(analyzer.MANIFEST.read_text(encoding="utf-8"))
    receipts = {}
    for task in analyzer._shard_lpt(panel["items"]):
        tag = task["cmd"].split("--shard-tag ")[1].split()[0]
        start, end = map(int, tag.split("_")[1:])
        with (tmp_path / f"{tag}.jsonl").open("w", encoding="utf-8") as stream:
            for item in panel["items"][start:end]:
                row = dict(item, _item_key=item["item_key"], _manifest_idx=item["idx"],
                           total_evals=item["budget"], extra={}, n_rec=1, n_replications=0,
                           hv_ratio=.25, cvr=0., u_beta=.25, wall_time_sec=1.,
                           oos_hv_strict=.25, oos_cvr_strict=0., oos_f12=[[.5, .5]],
                           oos_viol_probs=[0.])
                print(json.dumps(row), file=stream)
        receipts[tmp_path / f"{tag}.done.json"] = dict(shard=tag, start=start, end=end,
                                                       completed=end-start, total=end-start)
    assert len(receipts) == 93
    cmd = [sys.executable, "-B", analyzer.__file__, "--shards-dir", str(tmp_path)]
    cert = tmp_path / "analysis" / "MERGE_CERT_dev.json"
    report = cert.with_name("DEV_GATE_REPORT.md")
    assert subprocess.run(cmd).returncode == 1
    result = json.loads(cert.read_text(encoding="utf-8"))
    assert result["valid"] == 1130 and result["missing_done_receipts_count"] == 93
    assert not result["complete"] and "gates" not in result and not report.exists()
    for path, receipt in receipts.items():
        path.write_text(json.dumps(receipt), encoding="utf-8")
    for field in ("start", "end", "completed", "total"):
        path.write_text(json.dumps({**receipt, field: receipt[field]-1}), encoding="utf-8")
        _, result = analyzer._load_records(analyzer.MANIFEST, tmp_path)
        assert not result["complete"] and result["missing_done_receipts_count"] == 1
    path.write_text(json.dumps(receipt), encoding="utf-8")
    assert subprocess.run(cmd).returncode == 0
    result = json.loads(cert.read_text(encoding="utf-8"))
    assert result["complete"] and result["missing_done_receipts_count"] == 0
    assert "gates" in result and report.is_file()


@pytest.mark.parametrize("name,budget", [
    ("Het-RZDT2", 120), ("HD-Sparse-20", 120), ("ED-Staff-24", 120),
    ("Microgrid-BESS-24", 120), ("HD-Sparse-20", 500),
])
def test_development_run(name, budget):
    ops = {"ED-Staff-24": EDStaffing24Problem, "Microgrid-BESS-24": MicrogridBESS24Problem}
    p = ops[name]() if name in ops else build_synthetic_suite()[name]
    r = FHHetKGOptimizer(p, FHHetKGConfig(total_budget=budget)).run(seed=100)
    print(f"{name}  N={budget}  {r.wall_time_sec:.9f} s  unique={r.n_unique_designs}"
          f"  recommendations={len(r.recommended_x)}")
    assert r.total_evals == budget == r.n_init_evals + r.n_seq_explore + r.n_seq_replicate
    assert r.n_unique_designs + 6 + r.n_seq_replicate == budget
    x = r.recommended_x
    assert len(x) and np.issubdtype(x.dtype, np.integer)
    assert np.isfinite(r.recommended_p_feas).all()
    if not r.n_admitted:
        # A short search can end without any feasible point inside the HV box.
        f = _objectives(p, r.models)
        q, channels = _feasibility(p, r.models[2], r.tail_model)
        assert np.isfinite(f).all() and np.isfinite(q).all() and np.isfinite(channels).all()
        assert not np.any((ndtr(q) >= .75) & np.all(f < 1., axis=1))
        np.testing.assert_allclose(r.recommended_p_feas, [ndtr(q.max())])
        np.testing.assert_allclose(transform_basis(p.normalize(x), r.selected_basis),
                                   r.models[0].Z[[q.argmax()]])
    else:
        assert r.n_admitted == len(x) and np.all(r.recommended_p_feas >= .75)
    assert np.all((x >= p.x_lower) & (x <= p.x_upper))
    for model in r.models:
        assert model.n.sum() == budget and np.isfinite(model.ell_reml)
        assert np.isfinite(model.joint_evidence)
        assert np.isfinite(model.predict_mean(p.normalize(x))).all()
        assert np.isfinite(model.predict_log_var(p.normalize(x))).all()
    assert np.isfinite(r.tail_model.predict(p.normalize(x))).all()
    if budget == 120:
        assert r.wall_time_sec < 15
