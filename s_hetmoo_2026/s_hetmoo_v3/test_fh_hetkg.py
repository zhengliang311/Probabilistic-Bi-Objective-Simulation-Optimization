"""Numerical identities, statistical controls and local development timings."""

import sys
from pathlib import Path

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

    data = (n, sse, y, np.linspace(.1, 1., len(y)))
    K = matern52(x, x, np.ones(x.shape[1]))
    _, g, W = variance_likelihood(eta, *data)

    def posterior(e):
        return variance_likelihood(e, *data)[0] - .5*e @ np.linalg.solve(K, e)

    assert np.max(np.abs(_central(posterior, eta) - g + np.linalg.solve(K, eta))) < 1e-6
    assert np.all(W > 0)
    _, g, W = variance_likelihood(eta, n, sse, y, np.full(len(y), 1e16))
    np.testing.assert_allclose(g, .5*(sse*np.exp(-eta) - (n-1)), atol=1e-14)
    np.testing.assert_allclose(W, .5*(n-1), atol=1e-14)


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
        _, rep, capped = _allocation(cfg, H, f, q, ch, admitted)
        exp = compute_kg_exp(.04, 0., .1 if capped else None)
        assert capped == (H == demand)
        assert (rep[0] > exp) == capped
        np.testing.assert_allclose(rep, compute_kg_rep(.04, q, projected_rho(*ch)))
    # An uncertified dominator must not hide an admitted design.
    idx, _ = select_bayes_optimal_frontier([[.1, .1], [.4, .4]], [.74, .75])
    np.testing.assert_array_equal(idx, [1])
    assert realized_utility(f, [False]) == pytest.approx(-3*.04)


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
            parents, _, capped = _allocation(cfg, remaining, f, q, ch, admitted)
            np.testing.assert_array_equal(parents, [0, 1])
            assert capped == (remaining == demand)
    assert demands[0] == demands[1]


@pytest.mark.parametrize("q,variance,mu,sigma,capped", [
    # At -15 the uncapped probability is positive. The capped KG and EFI
    # vanish, leaving a mean-dominated candidate with the largest EHVI.
    ([-15., -15.], [.01, .01], [[.6, .6], [.5, .5]], [[3., 3.], [0., 0.]], True),
    # Actual probability underflow. The best margin even has zero EHVI.
    ([-45., -40.], [1., 1.], [[.1, .1], [1.2, 1.2]], np.zeros((2, 2)), False),
    # Both areas vanish. More information can outweigh a better current q.
    ([-.1, -.3], [.01, 1.], [[1.1, 1.1], [1.2, 1.2]], np.zeros((2, 2)), False),
])
def test_feasibility_discovery(monkeypatch, q, variance, mu, sigma, capped):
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
                                   np.empty((0, 2)), capped, .25, 0.)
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
    for capped in (True, False):
        rho = projected_rho(*ch, observed=False) if capped else None
        values = compute_kg_exp(area, q, rho)
        idx, value = _best_exploration(p, r.models, r.tail_model, U, front, capped, .25, 0)
        assert idx == values.argmax()
        assert value == pytest.approx(values.max(), abs=1e-12)
    fixed = FHHetKGConfig(total_budget=40, horizon_mode="fixed_stage")
    r = FHHetKGOptimizer(p, fixed).run(100)
    assert r.n_init_evals == 7 and r.n_seq_replicate == 4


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
    if name == "Microgrid-BESS-24" and not r.n_admitted:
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
        assert np.isfinite(model.predict_mean(p.normalize(x))).all()
        assert np.isfinite(model.predict_log_var(p.normalize(x))).all()
    assert np.isfinite(r.tail_model.predict(p.normalize(x))).all()
    if budget == 120:
        assert r.wall_time_sec < 15
