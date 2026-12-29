"""SCAP statistical fixtures, policy checks and single-threaded timing."""
from itertools import combinations, product
from types import SimpleNamespace

from . import runner, acquisition_report as acquisition, variance_event as variance

import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from scipy.integrate import quad
from scipy.special import logsumexp, ndtr, ndtri
from scipy.stats import invgamma, norm, t

from benchmarks.synthetic_suite import build_synthetic_suite
from s_hetmoo_cov.coverage_dp import realized_utilities, solve_coverage_all_deletions
from .mean_proposals import Archive, MeanModel, compressed_nll
from .mean_proposals import initial_design, proposals
from .acquisition_report import Plan, coalesce, discovery, objective_kg
from .variance_event import (Event, Variance, contrast, gaussian, guard, ig_nodes,
                             nominate, score_info, split_gain)


def problem():
    return build_synthetic_suite()["Het-RZDT2"]


def jacobian(fun, x, eps=1e-5):
    return np.array([(fun(x + e) - fun(x - e)) / (2 * eps)
                     for e in eps * np.eye(len(x))]).T


def test_compression_likelihood_score_lodo_and_predictions():
    p = problem()
    arc = Archive(p)
    # Collinear design, unequal counts, exact zero SSE at a replicated site.
    draws = [[1.], [0., 0.], [1., -1., 2.], [2., 0.], [-1., 0., 1.]]
    for i, row in enumerate(draws):
        arc.add(np.full(p.dim, i * 20), np.tile(row, (3, 1)).T, int(arc.n.sum()))
    v = np.array([.8, .4, 1.6, .7, 1.2])
    model = MeanModel(p).fit(arc, np.repeat(v[:, None], 3, axis=1), True)
    n, S = arc.n.astype(int), arc.S[:, 0]
    u, m = arc.u, model.center[0]
    K, y = model.kernel(u, u, 0), arc.ybar[:, 0] - m
    ids = np.repeat(np.arange(len(n)), n)
    z = np.concatenate(draws) - m
    full = K[np.ix_(ids, ids)] + np.diag(v[ids])
    nll = .5 * (len(z) * np.log(2 * np.pi) + np.linalg.slogdet(full)[1]
                + z @ np.linalg.solve(full, z))
    loss = lambda logv: compressed_nll(K, y, n, S, np.exp(logv))
    assert abs(loss(np.log(v)) - nll) < 1e-8
    P = model.P[0]
    score, info = score_info(P, model.a[:, 0], model.d[:, 0], v, S, n)
    assert_allclose(score, -jacobian(loss, np.log(v)), atol=1e-8, rtol=0)
    # Independently compute Fisher information from derivatives of the raw covariance.
    derivatives = np.array([np.linalg.solve(full, np.diag(v[i] * (ids == i)))
                            for i in range(len(n))])
    assert_allclose(info, .5 * np.einsum("aij,bji->ab", derivatives, derivatives),
                    atol=1e-8, rtol=0)
    residual, total, latent = model.lodo()
    for i in range(len(n)):
        keep = ids != i
        c, k = full[np.ix_(keep, keep)], K[i, ids[keep]]
        pred = k @ np.linalg.solve(c, z[keep])
        var = K[i, i] - k @ np.linalg.solve(c, k)
        assert_allclose([residual[i, 0], total[i, 0], latent[i, 0]],
                        [y[i] - pred, var + v[i] / n[i], var], atol=1e-8, rtol=0)
    uq = np.vstack([u, np.linspace(.1, .8, p.dim)])
    k = model.kernel(uq, u, 0)[:, ids]
    post = model.kernel(uq, uq, 0) - k @ np.linalg.solve(full, k.T)
    pure = m + k @ np.linalg.solve(full, z)
    mu, sd = model.predict(uq, np.r_[np.arange(len(n)), -1])
    pure[:-1] = (n * arc.ybar[:, 0] + 16 * pure[:-1]) / (n + 16)
    assert_allclose(mu[:, 0], pure, atol=1e-8, rtol=0)
    assert_allclose(sd[:, 0] ** 2, post.diagonal(), atol=1e-8, rtol=0)
    assert_allclose(model.cov(uq, 0), post, atol=1e-8, rtol=0)
    # All three channels have identical observations. Only the paid constraint
    # uses the second central moment of the two-component working mixture.
    w = 16 / (16 + n)
    gp = m + k[:-1] @ np.linalg.solve(full, z)
    spread = w*post.diagonal()[:-1] + (1-w)*v/n + w*(1-w)*(gp-arc.ybar[:, 2])**2
    assert_allclose(mu[:, 2], pure, atol=1e-8, rtol=0)
    assert_allclose(sd[:, 2]**2, np.r_[spread, post[-1, -1]], atol=1e-8, rtol=0)
    assert_allclose(sd[:, 1], sd[:, 0], atol=1e-12)
    ref = model.ref
    leakage = model.basis(ref).T @ model.kernel(ref, ref, 0, residual=True) / len(ref)
    assert_allclose(leakage, 0, atol=1e-8)


def test_clipped_lodo_and_stopped_sample_variance():
    # Integrate both stopping branches, averaging over the independent third contrast.
    def integrate(f, a, b):
        return 2 * quad(lambda x: f(x) * norm.pdf(x), a, b, epsabs=1e-12)[0]
    clipped = integrate(lambda x: 2 * x**2 - 1, 1 / np.sqrt(2), np.inf)
    stopped = (integrate(lambda x: .5 * (x**2 + 1), 0, 1) +
               integrate(lambda x: x**2, 1, np.inf))
    assert clipped == pytest.approx(1.3582827011223984, abs=1e-10)
    assert stopped == pytest.approx(1.2419707245191435, abs=1e-10)


def test_precommitted_blocks_are_separate_from_site_statistics():
    p = problem()
    arc = Archive(p)
    x = p.x_lower
    arc.add(x, np.array([[4., 2., 0.]]), 0)
    arc.add(x, np.array([[4., 4., 1.]]), 1)
    assert not arc.blocks
    assert_array_equal(arc.n, [2])
    assert_array_equal(arc.ybar[0], [4, 3, .5])
    assert_array_equal(arc.S[0], [0, 2, .5])
    assert_array_equal(arc.E, [1])
    arc.add(x, np.array([[4., 5., 3.], [4., 1., -1.]]), 2, False, True)
    i, k, T, step, mandatory, optional = arc.blocks[0]
    assert (i, k, step, mandatory, optional) == (0, 1, 2, False, True)
    assert_array_equal(T, [0, 8, 8])
    for j in range(1, 4):
        triplet = np.array([[j, -j, -2], [j, j, 2], [j, 0, 0]], float)
        arc.add(x + j, triplet, 4 + 3 * (j - 1))
        assert arc.blocks[-1][1] == 2
        assert_array_equal(arc.blocks[-1][2], [0, 2 * j**2, 8])
    assert sum(b[1] for b in arc.blocks) == 7
    assert_array_equal(arc.deterministic, [True, False, False])
    ids = np.arange(len(arc.n))
    var = Variance(p).fit(arc, None, False)
    v = var.predict(arc.u, ids)
    assert_array_equal(v[:, 0], 0)
    mu, sd = MeanModel(p).fit(arc, v, True).predict(arc.u, ids)
    assert_array_equal(mu[:, 0], arc.ybar[:, 0])
    assert_array_equal(sd[:, 0], 0)


@pytest.mark.parametrize("route", ["A", "B", "C"])
def test_contrast_gradient_and_curvature(route):
    k, T = np.array([2, 1, 2, 2, 1, 1]), np.array([0., 2., .4, 4., 1., .7])
    leaves = np.eye(2)[[0, 0, 0, 1, 1, 1]]
    H = np.ones((6, 1)) if route == "B" else leaves
    psi = np.linspace(0, 1, 6)[:, None] ** [1, 2]
    if route == "C":
        psi -= H @ ((H.T @ (k[:, None] * psi)) / (H.T @ k)[:, None])
        assert_allclose(H.T @ (k[:, None] * psi), 0, atol=1e-14)
    X = H if route == "A" else np.column_stack([H, psi])
    theta = np.linspace(-.4, .8, X.shape[1])
    objective = lambda b: contrast(b, X, k, T, cells=H.shape[1], root=1.7)
    _, g, h = objective(theta)
    assert_allclose(g, jacobian(lambda b: objective(b)[0], theta), atol=1e-8, rtol=0)
    assert_allclose(h, jacobian(lambda b: objective(b)[1], theta), atol=1e-8, rtol=0)
    assert np.linalg.eigvalsh(h).min() > 0
    if route == "A":
        mode = np.log((H.T @ T + 2 * 1.7) / (H.T @ k + 2))
        assert_allclose(objective(mode)[1], 0, atol=1e-12)


def test_variance_only_coordinate_and_xor_blind_spot():
    u = np.array(list(product([0., 1.], repeat=5)))
    m = len(u)
    n = np.full(m, 2)
    # Misspecified mean residuals change only with axis zero.
    a = .1 + .2 * u[:, 0]
    s, I = score_info(.5 * np.eye(m), a, 1 / n, np.ones(m), .1 + 4 * u[:, 4], n)
    Z = np.column_stack([np.ones(m), u[:, 0], u[:, 0]])
    assert nominate(u, s, I, Z=Z)[0] == 4
    xor = (u[:, 1] != u[:, 4]).astype(float) - .5
    for q in [.25, .5, .75]:
        assert_array_equal((u <= q).T @ xor, 0)
    assert_array_equal(u.T @ xor, 0)
    assert len(nominate(u, xor, I)) == 0


def replicated(p, sites=6):
    arc = Archive(p)
    for i in range(sites):
        x = np.array([(i % 2) * 100, (i // 2) * 25, 50, 50, 50])
        Y = np.tile([-1., 0., 1.], (3, 1)).T * (10 if i % 2 else 1)
        arc.add(x, Y, 3 * i)
    return arc


def test_low_support_backs_off_to_root():
    p = problem()
    arc = replicated(p, 5)
    model = MeanModel(p).fit(arc, np.ones_like(arc.ybar), True)
    var = Variance(p).fit(arc, model, True)
    assert all(x is None for x in var.pending)
    assert not any(var.trees)
    # Query unsampled fibers. Only the pooled contrast precision is available.
    query = np.vstack([np.zeros(p.dim), np.ones(p.dim)])
    assert_allclose(var.predict(query), (3 * 1 + 2 * 100) / 5)
    assert np.linalg.matrix_rank(var.log_cov(query)) == 1


def test_harmonic_center_kl_optimum_and_relative_shrinkage():
    K = np.arange(1, 801)
    for root, u in product((1e-12, 1e-4, .05, 1e12), repeat=2):
        T = K*u
        m = variance._center(T, K, root)
        # The derivative of the strictly convex sum of the two Gaussian KLs vanishes.
        assert_allclose(.5*(m/u + m/root), 1., rtol=1e-14)
        fitted = (T + 2*m)/(K + 2)
        assert np.all(abs(fitted/u - 1.) <= 2/(K+2) + 1e-14)
        assert variance._center(0., 0., root) == root
        assert variance._center(0., 6., root) == variance._center(6e-12, 6., root)


@pytest.mark.parametrize("means,v", [
    ([.003584, .561757], [.001085, .005345]),
    ([.070365, .027422], [.00548, .001894]),
    ([1., 100.], [1., 100.]),
])
def test_split_gain_proper_scale_mixture_and_glr(means, v):
    k = np.array([2., 1., 2., 1., 2., 2., 2., 1., 2., 1.])
    side = np.arange(len(k)) % 2
    t = k*np.array(means)[side]
    v = np.array(v)[side]
    def ll(variances):
        return -.5*np.sum(k*np.log(variances) + t/variances)
    null = ll(t.sum()/k.sum())
    direct = 2*(logsumexp([ll(c*v)-null for c in 4.**np.arange(-3, 4)])-np.log(7))
    mle = np.bincount(side, t)/np.bincount(side, k)
    assert direct <= 2*(ll(mle[side])-null) + 1e-12
    for scale in (1., 1e-8, 1e8):
        assert_allclose(split_gain(k, t*scale, v*scale), direct, atol=1e-11, rtol=0)
    assert split_gain(k, np.zeros_like(t), v) == -np.inf


@pytest.mark.parametrize("panel,accept", [("matching", True), ("reversed", False),
                                           ("one_side", False)])
def test_forward_split_screen(panel, accept):
    p = problem()
    arc = replicated(p)
    model = MeanModel(p).fit(arc, np.ones_like(arc.ybar), True)
    var = Variance(p).fit(arc, model, True)
    assert var.pending[2] is not None
    charged_at = None
    for j in range(16):
        i = j % 2 if panel != "one_side" else 0
        scale = 10 if bool(i) != (panel == "reversed") else 1
        Y = np.tile([-1., 1.], (3, 1)).T * scale / np.sqrt(2)
        arc.add(arc.x_int[i], Y, 18 + 2 * j, True)
        for _ in range(2):
            var.fit(arc, None, False)
            if var.tests[2] and charged_at is None:
                charged_at = j+1
            assert_array_equal(var.tests, int(charged_at is not None))
            assert all(bool(tree) == (accept and charged_at is not None) for tree in var.trees)
    assert (1 < charged_at < 16 if accept else charged_at == 16)
    model.fit(arc, np.ones_like(arc.ybar), True)
    var.fit(arc, model, True)
    assert bool(var.trees[2]) == accept
    assert var.tests[2] == 1


def test_node_local_panels_and_spending_threshold():
    var = Variance(problem())
    var.trees[2][1] = (0, .5)
    # Every other block is outside node 2. Inside, 15 pairs and a final
    # triplicate reach 17 df, including the whole final block.
    U = np.tile([[1., 0.], [0., 0.], [1., 1.], [0., 1.]], (32, 1))
    k = np.ones(len(U))
    k[31::32] = 2
    T = np.full(len(U), 1e4)
    for j, (lo, hi) in enumerate([(1., 1.), (0., 0.), (1., 30.), (1., 36.)], 1):
        start = 32*(j-1)
        child = np.array([1., max(hi, 2.)])
        var.pending[2] = (start, 2, 1, .5, child)
        at = np.arange(start+1, start+32, 2)
        T[at] = k[at]*np.tile([lo, hi], 8)
        # The third panel has positive gain just below its threshold.
        # The fourth clears its own threshold with both children observed.
        if j >= 3:
            gain = split_gain(np.array([8, 9]), np.array([8., 9*hi]), child)
            assert gain > 2*np.log(3*(j-1)*j/.05)
            assert (gain > 2*np.log(3*j*(j+1)/.05)) == (j == 4)
        for n in (start+31, start+32, start+32):
            var._screen(2, U[:n], np.arange(n), k[:n], T[:n], 1., False)
            complete = n == start+32
            assert_array_equal(var.tests, [0, 0, j-1+complete])
            assert (var.pending[2] is None) == complete
            assert (2 in var.trees[2]) == (complete and j == 4)
    assert var.n_splits_accepted == 1


def test_predictive_and_design_probabilities():
    a, b, k = 5.5, 3.7, 3.
    mu, tau, s, alpha = -.4, .6, .55, .05
    law = invgamma(a, scale=b)
    def integrate(f):
        return quad(lambda v: law.pdf(v) * f(v), 0, np.inf, epsabs=1e-12, epsrel=1e-12)[0]
    conjugate = integrate(lambda v: ndtr((mu - tau) / np.sqrt(v * (1 + 1 / k))))
    exact = t.sf(tau, 2 * a, loc=mu, scale=np.sqrt(b / a * (1 + 1 / k)))
    assert abs(conjugate - exact) < 1e-10
    V, w = ig_nodes(np.array([a]), np.array([b]))
    mean = np.array([mu])
    theta, _ = gaussian(tau, alpha, mean, np.sqrt(V / k), V, w)
    assert abs(theta[0] - exact) < 1e-3
    theta, p = gaussian(tau, alpha, mean, np.array([s]), V, w)
    ref_theta = integrate(lambda v: ndtr((mu - tau) / np.sqrt(v + s**2)))
    ref_p = integrate(lambda v: ndtr((tau - mu - ndtri(1-alpha)*np.sqrt(v)) / s))
    assert_allclose([theta[0], p[0]], [ref_theta, ref_p], atol=1e-3, rtol=0)
    assert abs(ref_theta - exact) > 1e-3
    # Inclusive at the threshold, with and without physical noise.
    means = np.array([tau, tau + .01, tau - ndtri(.95)])
    theta, p = gaussian(tau, alpha, means, np.zeros(3),
                        np.array([[0.], [0.], [1.]]), np.ones(1))
    assert_allclose(theta, [0, 1, .05], atol=1e-12)
    assert_array_equal(p, [1, 0, 1])
    # Both noises are centered with variance one.
    assert norm.sf(1.8) < alpha < np.exp(-2.8)


def test_operational_thresholds(monkeypatch):
    from engineering_cases import ed_staffing_24 as ed, microgrid_bess_24 as grid
    staffing = ed.EDStaffing24Problem()
    assert staffing.tau_e == np.log(.75 + .05)
    # Use an event exactly at the threshold followed by one exceedance.
    waits = iter([.75, .76])
    monkeypatch.setattr(ed, "simulate_ed_day", lambda *_: (1., .1, next(waits)))
    arc = Archive(staffing)
    arc.add(staffing.x_lower, np.array([staffing.simulate(staffing.x_lower, None)
                                       for _ in range(2)]), 0)
    assert_array_equal(arc.E, [1])
    monkeypatch.setattr(grid, "load_caiso_2024_splits", lambda: None)
    feeder = grid.MicrogridBESS24Problem()
    assert feeder.tau_e == 3.65
    arc = Archive(feeder)
    arc.add(feeder.x_lower, np.array([[1., 1., 3.10], [1., 1., 3.65], [1., 1., 3.66]]), 0)
    assert_array_equal(arc.E, [1])


def test_prequential_expert_weights_and_frozen_rows():
    p = problem()
    arc = replicated(p)
    var = Variance(p).fit(arc, None, False)
    event = Event(p)
    assert not len(event.resid) and event.q == event.z == ndtri(1-p.alpha)
    loss = np.zeros(2)
    mixture = 0.
    innovations = []
    for b, outcomes in enumerate([(0, 1), (1, 1), (1,), (0, 0), (0,), (1, 0)]):
        mean = np.array([float(b - 2)])
        args = (arc.u[:1], np.array([0]), mean, np.ones(1), var, arc)
        prob_f, rows, forecasts = event.predict(*args)
        row, forecast = rows[0].copy(), forecasts[0].copy()
        v = var.predict(*args[:2])[0, 2]
        d = max(np.sqrt(v + args[3][0]**2), 1e-6)
        assert_array_equal(row, [mean[0], d])
        nodes = var.quadrature(*args[:2])
        tg, pg = gaussian(p.tau_e, p.alpha, mean, args[3], *nodes)
        count = sum(r > (p.tau_e-mean[0])/d for r in innovations)
        tt = (tg[0]+count)/(1+len(innovations))
        assert_allclose(forecast, np.clip([tg[0], tt], 1e-12, 1-1e-12), atol=1e-12, rtol=0)
        _, pt = gaussian(p.tau_e, p.alpha, mean, args[3], *nodes, critical=event.q)
        assert prob_f[0] == pytest.approx(np.average([pg[0], min(pg[0], pt[0])], weights=np.exp(-loss)), abs=1e-12)
        assert prob_f[0] <= pg[0]
        # Re-scoring the same unseen block must consume no evidence.
        assert_array_equal(event.predict(*args)[2][0], forecast)
        assert_allclose(event.loss, loss, atol=1e-12)
        for hit in outcomes:
            prob = forecast if hit else 1 - forecast
            weights = np.exp(-loss)
            mixture -= np.log(weights @ prob / weights.sum())
            loss -= np.log(prob)
            single = None
            if len(outcomes) == 1:
                single = p.tau_e + (4. if hit else -2.)
                innovations.append((single-mean[0])/d)
            event.observe(rows[0], forecasts[0], bool(hit), single=single)
            assert_array_equal(event.resid, sorted(innovations))
            q = np.quantile(innovations, 1-p.alpha, method="inverted_cdf") if innovations else event.z
            assert event.q == max(event.z, min(6., q))
            assert_array_equal(rows[0], row)
            assert_array_equal(forecasts[0], forecast)
            assert_allclose(event.loss, loss, atol=1e-12)
            assert abs(event.mix_loss - mixture) < 1e-12
            assert abs(event.mix_loss - (np.log(2) - np.logaddexp(*-event.loss))) < 1e-12
            assert abs(mixture - (np.log(2) - np.logaddexp(*-loss))) < 1e-12
            assert mixture <= min(loss) + np.log(2) + 1e-12


def test_empirical_stress_order_statistic_ties_cap_and_gaussian_envelope():
    p = SimpleNamespace(alpha=.2, tau_e=0.)
    event = Event(p)
    row, forecast = np.array([0., 1.]), np.array([.5, .5])
    event.observe([1., 0.], forecast, False, single=0.)
    assert not len(event.resid)
    for r, expected in [(-3., event.z), (8., 6.), (1., 6.), (2., 6.), (1., 2.)]:
        event.observe(row, forecast, r > 0, single=r)
        assert event.q == expected >= event.z
    var = SimpleNamespace(predict=lambda U, ids: np.full((3, 3), .75),
                          quadrature=lambda U, ids: (np.full((3, 1), .75), np.ones(1)))
    mu, sd = np.array([-1., -2., 0.]), np.full(3, .5)
    score, rows, fc = event._scores(np.zeros((3, 1)), np.full(3, -1), mu, sd, var)
    assert_array_equal(rows[:, 1], 1.)
    assert_allclose(fc[:, 1], (ndtr(mu) + [2, 1, 4])/6, atol=1e-12, rtol=0)
    pg, pt = [ndtr((-mu-a*np.sqrt(.75))/.5) for a in (event.z, event.q)]
    assert (score < pg).all()
    assert_allclose(score, (pg+pt)/2, atol=1e-12, rtol=0)


@pytest.mark.parametrize("v", [0., 1e-12])
def test_stress_extreme_margins_uncertain_opening_and_deterministic_threshold(v):
    p = problem()
    event, a = Event(p), Archive(p)
    var = SimpleNamespace(clean=None, predict=lambda U, ids: np.full((len(U), 3), v),
                          quadrature=lambda U, ids: (np.full((len(U), 1), v), np.ones(1)))
    means = p.tau_e + np.array([-1., 0., 1., 0.])
    sd = np.array([0., 0., 0., 2.])
    args = (np.zeros((4, p.dim)), np.full(4, -1), means, sd, var, a)
    for _ in range(2):
        prob, rows, forecasts = event.predict(*args)
        assert_array_equal(rows[:, 0], means)
        assert_array_equal(rows[:, 1], np.maximum(np.sqrt(v + sd**2), 1e-6))
        assert np.all((1e-12 <= forecasts) & (forecasts <= 1-1e-12))
        assert np.isfinite(prob).all() and np.isfinite(event.loss).all()
        if v == 0.:
            assert_array_equal(prob[:3], [1., 1., 0.])
            assert_array_equal(forecasts[:3, 1], forecasts[:3, 0])
        for i in range(3):
            event.observe(rows[i], forecasts[i], i == 2, single=means[i])


def test_microgrid_clamped_plateau_initialization_and_stress_abstention(monkeypatch):
    report, scales = runner.report, []
    def capture(a, model, var, event):
        if a.n.sum() <= 18 and a.n.sum() % 3 == 0:
            v = var.shared.predict(a.u, np.arange(len(a.n)))[:, 2]
            expected = max(a.ybar[:, 2].std(), np.sqrt(np.maximum(v, 1e-12).mean() + 1e-10))
            assert model.scale[2] == pytest.approx(expected, rel=1e-12, abs=1e-15)
            scales.append(model.scale[2])
        f, p, sol = report(a, model, var, event)
        if a.n.sum() == 500:
            # On the very same paid archive, the Gaussian expert admits sites
            # but the one-sided stress leaves no eligible recommendation.
            ids = np.arange(len(a.n))
            mu, sd = model.predict(a.u, ids)
            _, pg = gaussian(event.tau, event.alpha, mu[:, 2], sd[:, 2], *var.quadrature(a.u, ids))
            ref = solve_coverage_all_deletions(f, guard(pg, a.n, a.E, ids+1, event.alpha))
            assert len(ref.indices) >= 1 and ref.value > 0
            assert event.q > event.z and event.loss[1] < event.loss[0]
            assert p[(f < 1).all(1)].max() < .75
        return f, p, sol
    monkeypatch.setattr(runner, "report", capture)
    out = runner.run_single_experiment("Microgrid-BESS-24", 500, "SCAP-A", 100, n_oos=100)
    actions = out["actions"]
    assert_allclose(np.array(actions[0]["y"])[:, 2], [3.10]*3, atol=1e-14, rtol=0)
    assert actions[1]["step"] == 3 and actions[1]["feature"][0] == pytest.approx(3.10)
    assert all(np.isfinite(a["feature"]).all() and a["feature"][1] >= 1e-6 for a in actions[1:])
    assert len(scales) == 6 and scales[0] < 2e-5 and min(scales[1:]) > .01
    assert out["total_evals"] == sum(b["cost"] for b in actions) == 500
    assert out["recommended_x"] == []
    assert (out["hv"], out["u_cov"], out["cvr"]) == (0., 0., 1.)


def test_site_guard_inclusive_bounds_and_arrival_mass():
    n, E, j = np.array([20000.]), np.array([1000.]), np.array([3.])
    w = 6 / (np.pi**2 * j**2)
    radius = np.sqrt(np.log(np.pi**2 * n**2 / (3 * .05 * w)) / (2 * n))
    lo, hi = (E / n - radius)[0], (E / n + radius)[0]
    apply = lambda alpha: guard(np.array([.37]), n, E, j, alpha)[0]
    assert apply(hi) == 1.
    assert apply(hi - 1e-8) == .37
    assert apply(lo) == .37
    assert apply(lo - 1e-8) == 0.


def strict_value(f, p, ids):
    """Integrate the best density in each cell, independently of the DP."""
    if any(np.prod(f[i] - f[j]) >= 0 for i, j in combinations(ids, 2)):
        return -np.inf
    x, y = (np.unique(np.r_[f[ids, k], 1.]) for k in range(2))
    total = 0.
    for i, j in product(range(len(x) - 1), range(len(y) - 1)):
        q = max((4 * p[k] - 3 for k in ids if f[k, 0] <= x[i] and f[k, 1] <= y[j]),
                default=0.)
        total += q * (x[i + 1] - x[i]) * (y[j + 1] - y[j])
    return total


@pytest.mark.parametrize("points,probs", [
    ([], []),
    ([[0, 0], [.5, .5]], [.8, 1.]),
    ([[-.2, .8], [0, .5], [0, .1], [.2, .1], [.5, -.2], [1, -.2]],
     [.99, .85, .75, .84, .95, 1.]),
    ([[0, 0], [0, 0], [.7, .1], [.1, .7]], [.75, .4, .99, .95]),
])
def test_exact_antichains_and_deletions(points, probs):
    f, p = np.asarray(points).reshape(-1, 2), np.asarray(probs)
    eligible = np.flatnonzero((p >= .75) & (f < 1).all(axis=1))
    values = [(strict_value(f, p, list(subset)), subset)
              for r in range(len(eligible) + 1) for subset in combinations(eligible, r)]
    sol = solve_coverage_all_deletions(f, p)
    assert set(sol.indices) <= set(eligible)
    assert sol.value == pytest.approx(max(values)[0], abs=1e-12)
    assert strict_value(f, p, sol.indices) == pytest.approx(sol.value, abs=1e-12)
    for i in range(len(p)):
        expected = max(value for value, subset in values if i not in subset)
        assert sol.deletion_values[i] == pytest.approx(expected, abs=1e-12)
    if len(p) == 2:
        assert sol.value == .25
        assert_array_equal(sol.indices, [1])
        assert .75 * (4 * p[0] - 3) + .25 * (4 * p[1] - 3) == pytest.approx(.40)


def test_realized_redundancy_identity():
    f = np.array([(0., .5), (.25, .25), (.5, 0.)])
    for ok in product([False, True], repeat=len(f)):
        u = realized_utilities(f, ok)
        assert u.u_excl - u.u_cov == 3 * u.b_ge2
        if not any(ok):
            assert u.b_ge2 > 0


def test_exact_added_hv_and_signed_bit_62():
    def hv(points):
        return realized_utilities(points, np.ones(len(points), bool)).h_pos
    trials = np.array([[-.1, .2], [1., .2], [.4, 1.1], [.4, .5], [.5, .6], [.2, .1], [.6, .3]])
    for front in (np.empty((0, 2)), np.array([[.7, .3], [.2, .8], [.4, .5]])):
        expected = [hv(np.vstack([front, z])) - hv(front) for z in trials]
        assert_allclose(acquisition.added_hv(trials, front), expected, atol=1e-12, rtol=0)
    f = np.full((63, 2), .25)
    labels = np.zeros((2, 63), bool)
    labels[:, 62] = True
    labels[1, 0] = True
    cover, mass = discovery(f, labels, np.arange(63) == 0)
    assert_array_equal(cover, labels[:1])
    assert_allclose(mass, [.75**2/2])


@pytest.mark.parametrize("size", [0, 16, 50])
def test_paid_slate_size_and_uncapped_front(size, monkeypatch):
    p = problem()
    a = Archive(p)
    for i in range(50):
        a.add(p.x_lower+i, np.zeros(3), i)
    x = np.linspace(.01, .99, len(a.n))
    f = np.column_stack([x, 1-x])
    prob = (np.arange(len(x)) < size).astype(float)
    sol = solve_coverage_all_deletions(f, prob)
    assert len(sol.indices) == size
    pool = p.x_lower + np.arange(50, 100)[:, None]
    monkeypatch.setattr(acquisition, "proposals", lambda *_: pool)
    var = Variance(p).fit(a, None, False)
    model = MeanModel(p).fit(a, np.ones_like(a.ybar))
    model.event = Event(p)
    policy = acquisition.Policy(np.random.default_rng(100), fixed_stage=True)
    _, _, diag = policy.choose(a, model, var, (f, prob, sol), 1, False)
    assert diag["slate_size"] == 16 + min(47, max(16, size+4)) <= 63


@pytest.mark.parametrize("route", ["A", "B", "C"])
def test_discretionary_pair_propagation_isolated(route):
    p = problem()
    arc, clean = replicated(p), replicated(p)
    model = MeanModel(p).fit(clean, np.ones_like(clean.ybar), True)
    ids = np.arange(len(arc.n))
    blocked = Variance(p, route, no_cross_site_var_update=True)
    blocked.fit(arc, model, True, screen_archive=clean)
    prior = blocked.predict(arc.u, ids)
    before = blocked.log_cov(arc.u[1:], ids[1:])
    arc.add(arc.x_int[0], np.array([[-20., -20., -20.], [30., 30., 30.]]),
            18, False, True)
    blocked.fit(arc, model, True, screen_archive=clean)
    after = blocked.predict(arc.u, ids)
    assert_array_equal(arc.ybar[0], [2., 2., 2.])
    assert_allclose(after[0], (18 * prior[0] + .5 * 50**2) / 19)
    assert_allclose(after[1:], prior[1:], atol=1e-10, rtol=0)
    assert_allclose(blocked.log_cov(arc.u[1:], ids[1:]), before, atol=1e-10, rtol=0)
    full = Variance(p, route).fit(arc, MeanModel(p).fit(arc, np.ones_like(arc.ybar), True), True)
    assert np.max(np.abs(full.predict(arc.u, ids)[1:] - prior[1:])) > 1e-3


def test_coverage_loss_572_coherent_cases():
    f = np.array([[.2, .5], [.5, .2]])
    states = np.array(list(product([False, True], repeat=2)))
    trials = 0
    for a, b, c in product(range(11), repeat=3):
        if a + b + c > 10:
            continue
        law = np.array([a, b, c, 10-a-b-c])/10.
        p = law @ states
        oracle = law @ (.4*states.sum(1) - .25*states.all(1))
        for k in (1, 2):
            sol = solve_coverage_all_deletions(f[:k], p[:k])
            ids = sol.indices
            # Integrate realized coverage over the actual joint law.
            area = .4*len(ids) - .25*(len(ids) == 2)
            good = states[:, ids]
            positive = .4*good.sum(1) - .25*((len(ids) == 2) & good.all(1))
            utility = law @ (4*positive-3*area)
            assert utility+1e-12 >= sol.value
            missing = oracle - .4*p[0] if k == 1 else 0.
            assert oracle - utility <= missing + 1.6*(p[:k] @ (1-p[:k])) + 1e-12
            trials += 1
    assert trials == 572
    cover, mass = discovery(f, states, np.array([False, False]))
    assert_allclose(mass.sum(), (.4+.4+.55)/4)
    assert_allclose(mass[cover[:, 0] == 0].sum(), (.4+.15)/4)
    assert_allclose(mass[cover.sum(1) == 2].sum(), .25/4)
    _, mass = discovery(f, states, np.array([False, True]))
    assert_allclose(mass.sum(), (.4+.15)/4)


def test_gaussian_preposterior_envelope():
    for z, rho in product((0., .25, 1., 2., 4.), (0., .2, .5, .95, .999, 1.)):
        angle = quad(lambda a: np.exp(-z*z/(1+np.cos(a)))/(2*np.pi),
                     0., np.arccos(rho), epsabs=1e-12)[0]
        bound = .25*np.exp(-z*z/2)*np.sqrt(1-rho)
        assert 0 <= angle <= bound+1e-12
        def integrand(u):
            a = (z + np.sqrt(rho)*u)/np.sqrt(1-rho)
            return ndtr(a)*ndtr(-a)*norm.pdf(u)
        risk = 0. if rho == 1 else quad(integrand, -12., 12., epsabs=1e-12,
                                        points=[-z/np.sqrt(rho)] if rho else [])[0]
        assert abs(angle - risk) < 1e-9
        if rho == 0:
            assert_allclose(angle, ndtr(z)*ndtr(-z), atol=1e-12)


def tiny_plan():
    f = np.array([[.2, .5], [.5, .2], [.6, .1]])
    M = np.array([[.4, .05, .1], [.05, .5, 0], [.1, 0, .3]])
    return Plan(f, np.array([False, False, True]), np.array([-.5, -.2, -.3]),
                np.array([.6, .7, .8]), M, np.full((3, 3), .6), np.array([.7, .8, .5]),
                np.random.default_rng(51))


def test_shared_precision_and_integer_relaxation():
    from scipy.optimize import minimize
    opt = tiny_plan()
    # Same-site singleton twice and fresh pair give identical mean precision.
    M, L, _ = opt.state([3])
    M2, L2, _ = opt.state([0, 0])
    assert_allclose(M, M2)
    assert_allclose(L2, .6)
    assert_allclose(L, 1/(1/.6+.5))
    assert L[1, 1] < L2[1, 1]
    def relaxed(n):
        M = np.linalg.inv(np.linalg.inv(opt.M) + np.diag((n[:3]+2*n[3:])/opt.noise))
        v = M.diagonal()+opt.t**2/(1/.6+n[3:].sum()/2)
        miss = opt.mass @ np.maximum(0., 1-opt.cover @ (n[:3]+n[3:]))
        return miss + opt.w @ np.sqrt(v)
    costs = np.repeat([1, 2], 3)
    for H in (1, 2, 3, 4):
        actions, gap = opt.greedy(H)
        n = np.bincount(actions, minlength=6)
        assert n @ costs == H
        feasible = [x for x in product(range(H+1), repeat=6) if costs @ x <= H]
        best = min(relaxed(np.array(x)) for x in feasible)
        result = minimize(relaxed, np.full(6, H/9), method="SLSQP", bounds=[(0, H)]*6,
                          constraints={"type": "ineq", "fun": lambda y: H-costs @ y},
                          options={"ftol": 1e-10})
        assert result.success
        J, g = opt.value(actions), opt.gradient(actions)
        assert_allclose(J, relaxed(n))
        assert_allclose(gap, g @ n - H*min(0, min(g/costs)), atol=1e-12)
        assert gap >= -1e-12
        assert J-gap <= result.fun+1e-9 and result.fun <= best+1e-6 and best <= J+1e-12
        for x in feasible:
            assert relaxed(np.array(x)) >= J+g @ (x-n)-1e-10
        if H == 1:
            assert J == pytest.approx(best)
    # When only shared scale is uncertain, the final affordable pair is valuable.
    opt.M.fill(0)
    opt.mass.fill(0)
    assert opt.greedy(2)[0][0] >= 3


def test_immediate_kg_equal_cost_opposite_payment_class(monkeypatch):
    opt = tiny_plan()
    seen = []
    original = opt.kg
    def record(plan, normals, baseline):
        seen.append((plan, normals))
        return original(plan, normals, baseline)
    monkeypatch.setattr(opt, "kg", record)
    for plan in ([0], [2], [3], [5], [0, 1], [4, 0, 5], [1, 5, 0, 3], [2, 0, 1, 4], [0, 4, 0]):
        seen.clear()
        saved = plan.copy()
        result, gains, flip = opt.compare(plan, np.random.default_rng(100), .15)
        calls = lambda v: sum(1 + int(i >= opt.m) for i in v)
        assert saved == plan and calls(result) == calls(plan)
        assert len(seen) == 2 and seen[0][0] == plan[:1]
        legal = [[i] for i in range(2*opt.m) if calls([i]) == calls(plan[:1])
                 and opt.paid[i % opt.m] != opt.paid[plan[0] % opt.m]]
        assert seen[1][0] == min(legal, key=opt.value)
        assert seen[0][1] is seen[1][1]
        assert seen[0][1].shape == (32, 3)
        assert result == (seen[1][0] + saved[1:] if flip else saved)
        payoffs = []
        for (actions, draws), gain in zip(seen, gains):
            assert calls(actions) == calls(plan[:1])
            M, L, opened = opt.state(actions)
            post = M + L*np.outer(opt.t, opt.t)
            A = opt.K - post
            values, vectors = np.linalg.eigh((A+A.T)/2)
            shocks = (draws @ vectors * np.sqrt(values.clip(0))) @ vectors.T
            p = ndtr(-(opt.g+shocks)/np.sqrt(post.diagonal()))
            ref = [solve_coverage_all_deletions(opt.f[opened], row[opened]).value for row in p]
            payoffs.append(ref)
            assert_allclose(gain, np.mean(ref)-.15, atol=1e-12)
        diff = np.subtract(payoffs[1], payoffs[0])
        assert flip == (diff.mean() > 1e-12) == (gains[1] > gains[0] + 1e-12)
    monkeypatch.setattr(opt, "kg", lambda *args: np.full(32, -.02))
    chosen, gains, flip = opt.compare([3], np.random.default_rng(100), .1)
    assert not flip and chosen == [3] and gains == [-.02, -.02]


@pytest.mark.parametrize("route", "ABC")
def test_plan_anchors_paid_and_candidate_event_probabilities(route, monkeypatch):
    p = problem()
    a, event = Archive(p), Event(p)
    for j, x in enumerate(initial_design(p, np.random.default_rng(100), 18)):
        y = np.array([.1 + j/25, .8 - j/30, -.4 + j/35])
        a.add(x, y + np.arange(-1, 2)[:, None]*[.05, .1, .12], 3*j)
    var = Variance(p, route).fit(a, None, False)
    model = MeanModel(p).fit(a, var.predict(a.u, np.arange(len(a.n))), det=var.zero)
    event.observe(np.array([.1, .9]), np.array([.5, .6]), True, single=2.8)
    snap = acquisition.report(a, model, var, event)
    assert model.event is event and event.q > event.z
    predict, greedy = event.predict, Plan.greedy
    forecasts, plans = [], []
    def capture(U, ids, *args):
        result = predict(U, ids, *args)
        forecasts.append((ids, result[0].copy(), var.predict(U, ids)[:, 2], U, args[1]**2))
        return result
    def record(opt, *args):
        plan, gap = greedy(opt, *args)
        plans.append((opt, plan[0]))
        return plan, gap
    monkeypatch.setattr(event, "predict", capture)
    monkeypatch.setattr(Plan, "greedy", record)
    for H in (1, 2, 10):
        policy = acquisition.Policy(np.random.default_rng(100))
        x, cost, diag = policy.choose(a, model, var, snap, H, False)
        ids, target, v, U, spread = forecasts[-1]
        opt, first = plans[-1]
        assert len(forecasts[-2][0]) == 64 and np.all(forecasts[-2][0] == -1)
        K = model.cov(U, 2)
        values, vectors = np.linalg.eigh((K+K.T)/2)
        M0 = (vectors*values.clip(0)) @ vectors.T
        lift = np.maximum(spread-M0.diagonal(), 0)
        assert np.any(lift[opt.paid] > 1e-8)
        assert_allclose(opt.M, M0 + np.diag(lift+1e-24), atol=1e-12, rtol=0)
        assert np.linalg.eigvalsh(opt.M).min() >= -1e-12
        assert (opt.M.diagonal() >= spread-1e-12).all()
        assert opt.paid.any() and (~opt.paid).any()
        assert_array_equal(opt.paid, ids >= 0)
        target[opt.paid] = snap[1][ids[opt.paid]]
        actual = ndtr(-opt.g/np.sqrt(np.diag(opt.K)))
        assert np.max(abs(actual - target.clip(1e-12, 1-1e-12))) < 1e-10
        w = np.exp(-event.loss)
        z = event.z + w[1]/w.sum()*(event.q-event.z)
        assert_allclose(opt.t, .5*z*np.sqrt(v), atol=1e-12, rtol=0)
        assert cost == 1 + first//opt.m <= H
        assert diag["funded_repeat"] is bool(opt.paid[first % opt.m])
        assert len(diag["kg"]) == 2 and np.isfinite(diag["kg"]).all()
        assert (tuple(x) in a.index) == (diag["funded_repeat"] != diag["kg_flip"])


def test_moving_geometry_ties_and_objective_kg():
    value = lambda x: solve_coverage_all_deletions([[.2, .2], [x, .5]], [.875, 1.]).value
    for e in [1e-2, 1e-7]:
        assert .5*(value(.2-3*e)+value(.2+e)) - value(.2-e) == pytest.approx(-.06)
    f = np.array([[.3, .4], [.30008, .6], [.30016, .7]])
    assert_allclose(coalesce(f, [1, 4, 3])[:, 0], .30008)
    assert_allclose(coalesce(f, [16, 16, 16]), f)
    mu, C, noise = np.array([.1, .2]), np.array([[.55, .1], [.1, .3]]), np.ones(2)
    scales = abs(C[0]-C[1])/np.sqrt(C.diagonal()+noise)
    exact = scales*norm.pdf(.1/scales)-.1*ndtr(-.1/scales)
    assert_allclose(objective_kg(mu, C, noise), exact, atol=1e-12)


class BlackBox:
    deterministic_channels = (False,)*3
    allowed = {"dim", "x_lower", "x_upper", "tau_e", "alpha", "hv_ref", "domain_type",
               "normalize", "denormalize_to_int", "simulate"}

    def __init__(self, p):
        for name in self.allowed:
            setattr(self, name, getattr(p, name))

    def __getattr__(self, name):
        raise RuntimeError(f"Illegal access to {name}")


@pytest.mark.parametrize("route", "ABC")
def test_black_box_and_replay(route):
    p = BlackBox(problem())
    method = "SCAP-"+route
    a, b = [runner.optimize(p, 60, method, 100, checkpoints=range(1, 61)) for _ in range(2)]
    assert a["actions"] == b["actions"]
    assert a["recommended_x"] == b["recommended_x"]
    assert a["trace"] == b["trace"]
    assert a["total_evals"] == 60
    assert a["conv_gap_mean"] >= -1e-12
    assert len(a["report_inputs"]) == len(a["trace"]) == 60
    # Reconstruct every recommendation, including the middle of a committed pair.
    sites = []
    for action in a["actions"]:
        if action["site"] == len(sites):
            sites.append(action["x"])
        for j in range(action["step"], action["step"]+action["cost"]):
            f, p = a["report_inputs"][j]
            f2, p2 = b["report_inputs"][j]
            assert f.tobytes() == f2.tobytes() and p.tobytes() == p2.tobytes()
            ids = solve_coverage_all_deletions(f, p).indices
            assert [sites[i] for i in ids] == a["trace"][j]["recommended_x"]


def test_seed_guard_precedes_all_lookups():
    for seed in [99, 105, *range(300, 320)]:
        for allowed in (runner.DEV_SEED_ALLOWLIST, (seed,)):
            with pytest.raises(ValueError, match="development"):
                runner.optimize(object(), 60, seed=seed, allowed_seeds=allowed)
            with pytest.raises(ValueError, match="development"):
                runner.run_single_experiment("no such problem", 60, "SCAP-A", seed, allowed_seeds=allowed)
    with pytest.raises(ValueError):
        runner.optimize(object(), 60, seed=100, allowed_seeds=(101,))


def test_interrupted_triplicate_is_not_a_completed_receipt():
    box = BlackBox(problem())
    draws = iter([np.zeros(3)])
    box.simulate = lambda x, rng: next(draws)
    with pytest.raises(StopIteration) as exc:
        runner.optimize(box, 30)
    assert "completed=1/30 block=1/3" in exc.value.__notes__[0]


@pytest.mark.parametrize("route", "ABC")
def test_all_ablations_common_schedule_and_costs(route):
    reference = None
    for mode in ("", *runner.ABLATIONS):
        method = "SCAP-"+route+("-"+mode if mode else "")
        out = runner.run_single_experiment("Het-RZDT2", 60, method, 101, checkpoints=[29, 36, 37, 49])
        actions = out["actions"]
        assert out["total_evals"] == sum(a["cost"] for a in actions) == 60
        assert out["mix_loss"] <= min(out["expert_losses"])+np.log(2)+1e-10
        assert 0 <= out["unresolved_admissions"] <= len(out["recommended_x"])
        assert [a["step"] for a in actions] == np.cumsum([0]+[a["cost"] for a in actions[:-1]]).tolist()
        assert [row["evals"] for row in out["trace"]] == [29, 36, 37, 49, 60]
        for key in ("hv", "hv_ratio", "gd_feas", "gd_nd", "igd_feas", "cvr", "u_cov", "u_excl"):
            assert out[key] == out["trace"][-1][key]
        init = [a for a in actions if a["kind"] == "init"]
        due = [a for a in actions if a["kind"] == "mandatory"]
        assert len(due) == 2
        assert all(0 <= a["step"]-k <= 1 for a, k in zip(due, [36, 49]))
        if mode == "ZeroRep":
            assert out["n_unique"] == 60 and out["n_fresh_pairs"] == 0
            assert len(init) == 30 and all(a["cost"] == 1 for a in actions)
            continue
        assert [a["cost"] for a in init] == [3]*6+[1]*12
        assert len({tuple(a["x"]) for a in init}) == 18
        assert all(a["cost"] == 2 for a in due)
        common = [(a["x"], a["y"]) for a in init+due]
        if reference is None:
            reference = common
        assert common == reference
        optional = [a for a in actions if a["kind"] in ("open", "repeat")]
        if mode == "FixedStage":
            assert [a["kind"] for a in optional] == ["open"]*23 + ["repeat"]*2
            assert [a["cost"] for a in optional[-2:]] == [2, 1]
        elif mode == "NoCrossSiteVar":
            assert out["cross_site_var_updates"] == 0
        elif not mode:
            assert any("kg" in a for a in optional)
            assert out["cross_site_var_updates"] == sum(a["cost"] == 2 for a in optional)


@pytest.mark.parametrize("name", ["Het-RZDT2", "HD-Nonlin-20", "HD-Spectral-30"])
def test_proposal_count_and_reference_projection(name):
    from time import perf_counter
    rng = np.random.default_rng(101)
    p = build_synthetic_suite()[name]
    a = Archive(p)
    for i, x in enumerate(initial_design(p, rng, 18)):
        a.add(x, rng.normal(size=(3, 3)), 3*i)
    m = MeanModel(p).fit(a, np.ones_like(a.ybar), True)
    B = m.basis(m.ref)
    assert_allclose(B.T @ B / len(B), np.eye(B.shape[1]), atol=1e-10)
    if p.domain_type == "profile":
        assert m.modes.shape[1] == 9
        assert_allclose(m.modes.T @ m.modes, np.eye(9), atol=1e-10)
    elapsed = []
    for _ in range(5):
        start = perf_counter()
        pool = proposals(a, m, [np.arange(4)]*3, np.linspace(.1, .9, len(a.n)), rng)
        elapsed.append(perf_counter()-start)
        assert len(pool) == len(np.unique(pool, axis=0)) == 1536
        assert not any(tuple(x) in a.index for x in pool)
    print(name, "proposal median ms", 1000*np.median(elapsed))
    assert np.median(elapsed) < .015


@pytest.mark.parametrize("route", "ABC")
def test_same_initial_fit_before_discretionary_contrasts(route):
    base = runner.optimize(problem(), 30, route, 100)
    local = runner.optimize(problem(), 30, route+"-NoCrossSiteVar", 100)
    assert base["actions"] == local["actions"]
    for first, second in zip(base["report_inputs"][-1], local["report_inputs"][-1]):
        assert_allclose(first, second, rtol=0, atol=1e-12)


def test_opening_only_and_mandatory_boundaries():
    opt = tiny_plan()
    plan, gap = opt.greedy(10, openings_only=True)
    assert sorted(plan) == [0, 1] and gap >= -1e-12
    for budget, n_due in ((31, 0), (37, 0), (38, 1), (50, 1), (51, 2)):
        out = runner.optimize(problem(), budget)
        assert out["total_evals"] == budget
        assert sum(a["kind"] == "mandatory" for a in out["actions"]) == n_due
        assert all(a["cost"] == 2 for a in out["actions"] if a["kind"] == "mandatory")


def test_even_mandatory_pairs_draw_from_entire_lattice():
    p = problem()
    schedule = runner.Schedule(p, 66, False, np.random.default_rng(100))
    calls = []
    def draw(lo, hi):
        assert_array_equal(lo, p.x_lower)
        assert_array_equal(hi, p.x_upper + 1)
        calls.append(1)
        return lo if len(calls) == 1 else hi-1
    schedule.rng = SimpleNamespace(integers=draw)
    for j, endpoint in ((6, p.x_lower), (8, p.x_upper)):
        if j == 8:
            schedule.rng = np.random.default_rng(101)
            assert schedule.next(49, None)[1:] == (2, "mandatory")
            schedule.rng = SimpleNamespace(integers=draw)
        x, r, kind = schedule.next(j*j, None)
        assert_array_equal(x, endpoint)
        assert (r, kind) == (2, "mandatory")
    assert len(calls) == 2


def test_production_solver_interface(monkeypatch):
    run = runner.optimize
    def inspect(box, *args, **kwargs):
        assert type(box) is runner.BlackBoxProblem
        assert {k for k in dir(box) if not k.startswith("_")} == BlackBox.allowed | {"deterministic_channels"}
        assert box.deterministic_channels == (False,)*3
        for key in ("name", "true_means", "reference_front", "is_truly_feasible", "evaluate_oos"):
            with pytest.raises(AttributeError):
                getattr(box, key)
        return run(box, *args, **kwargs)
    monkeypatch.setattr(runner, "optimize", inspect)
    out = runner.run_single_experiment("Het-RZDT2", 30, "SCAP-A", 100)
    assert out["total_evals"] == 30 and out["hv_ratio"] is not None


def test_returned_design_gd_includes_dominated_feasible_report(monkeypatch):
    from benchmarks import synthetic_suite
    p = problem()
    x = [p.x_lower.tolist(), p.x_upper.tolist()]
    p.reference_front = lambda: (None, np.zeros((1, 2)), np.prod(p.hv_ref))
    p.true_means = lambda X: np.array([[0., 0., 0.], [0., .5, 0.]])
    p.is_truly_feasible = lambda X: np.ones(len(X), bool)
    monkeypatch.setattr(synthetic_suite, "build_synthetic_suite", lambda: {"fixture": p})
    monkeypatch.setattr(runner, "optimize", lambda *_: dict(trace=[dict(recommended_x=x)]))
    out = runner.run_single_experiment("fixture", 30, "SCAP-A", 100)
    assert out["gd_feas"] == out["trace"][0]["gd_feas"] == .25
    assert out["gd_nd"] == out["igd_feas"] == 0. and out["hv_ratio"] == 1.


def test_ed_zerorep_public_deterministic_cost(monkeypatch):
    original = runner.report
    def check(arc, model, var, event):
        assert arc.prob.deterministic_channels == (True, False, False)
        assert not arc.blocks
        assert_array_equal(var.zero, [True, False, False])
        ids = np.arange(len(arc.n))
        assert_array_equal(var.predict(arc.u, ids)[:, 0], 0)
        mu, sd = model.predict(arc.u, ids)
        assert_array_equal(mu[:, 0], arc.ybar[:, 0])
        assert_array_equal(sd[:, 0], 0)
        return original(arc, model, var, event)
    monkeypatch.setattr(runner, "report", check)
    out = runner.run_single_experiment("ED-Staff-24", 30, "SCAP-A-ZeroRep", 100, n_oos=1)
    assert out["n_unique"] == 30 and out["n_fresh_pairs"] == 0


@pytest.mark.parametrize("route", "ABC")
def test_singleton_revokes_false_determinism_without_contrast(route):
    p = runner.BlackBoxProblem(problem(), (True, False, False))
    a = Archive(p)
    for j in range(6):
        a.add(p.x_lower+j, np.zeros((3, 3)), 3*j)
    var = Variance(p, route).fit(a, None, False)
    ids = np.arange(6)
    model = MeanModel(p).fit(a, var.predict(a.u, ids))
    assert a.deterministic.all() and var.zero.all()
    a.add(p.x_lower, [[0., 0., 1.]], 18)
    var.fit(a, None, False)
    assert a.S[0, 2] == .75 and var.K[0] == 2 and var.T[0, 2] == 0
    assert len(a.blocks) == 6 and a.n.sum() == 19
    assert_array_equal(a.deterministic, [True, True, False])
    assert_array_equal(var.zero, a.deterministic)
    v = var.predict(a.u, ids)
    assert np.all(v[:, 2] > 0) and np.all(var.quadrature(a.u, ids)[0] > 0)
    model.fit(a, v, False)
    assert (model.predict(a.u, ids)[1][:, 2] > 0).all()


@pytest.mark.parametrize("route", "ABC")
def test_event_after_discretionary_pair_and_singleton(route):
    def replay(spread):
        p = problem()
        a, clean, e = Archive(p), Archive(p), Event(p)
        x = p.x_lower
        for j in range(6):
            y = np.array([[-1.]*3, [0.]*3, [1.]*3]) - 10
            for arc in (a, clean):
                arc.add(x+j, y, 3*j)
        var = Variance(p, route, no_cross_site_var_update=True).fit(a, None, False, clean)
        ids = np.arange(len(a.n))
        def forecast():
            return e.predict(a.u[:1], ids[:1], np.array([-10.]), np.array([.2]), var, a)
        _, row, fc = forecast()
        for _ in range(2):
            e.observe(row[0], fc[0], False)
            assert not len(e.resid)
        pair = [[0., 0., -10-spread], [0., 0., -10+spread]]
        a.add(x, pair, 18, is_discretionary_pair=True)
        var.fit(a, None, False, clean)
        v = var.predict(a.u, ids)
        _, row, fc = forecast()
        assert_allclose(10/np.sqrt(v[0, 2]), 10.134234 if spread == .5 else 3.248931, atol=1e-6)
        shared = var.shared.predict(a.u, ids)[0, 2]
        d = max(np.sqrt(shared + .2**2), 1e-6)
        assert_array_equal(row[0], [-10., d])
        e.observe(row[0], fc[0], False, single=-7.)
        assert_array_equal(e.resid, [3/d])
        assert e.q > e.z
        for arc in (a, clean):
            arc.add(x, [[0., 0., -7.]], 20)
        var.fit(a, None, False, clean)
        p_other, *_ = e.predict(a.u[1:], ids[1:], -np.linspace(1., 3., 5), np.full(5, .2), var, a)
        assert abs(e.mix_loss - (np.log(2) - np.logaddexp(*-e.loss))) <= 1e-12
        assert e.mix_loss <= e.loss.min() + np.log(2) + 1e-12
        return v[0, 2], v[1:], p_other, row, fc, e.resid, e.q, e.loss, e.mix_loss
    low, high = replay(.5), replay(9.)
    assert low[0] != high[0]
    for x, y in zip(low[1:], high[1:]):
        assert_array_equal(x, y)
        assert np.asarray(x).tobytes() == np.asarray(y).tobytes()


@pytest.mark.parametrize("route", "ABC")
def test_no_cross_site_var_production_mean_and_event(route, monkeypatch):
    p = problem()
    first = runner.Schedule(p, 46, False, np.random.default_rng([100, 0])).next(0, None)[0]
    def choose(policy, a, model, var, snap, H, final_stage):
        return first, 2 if a.n.sum() == 30 else 1, {}
    monkeypatch.setattr(acquisition.Policy, "choose", choose)
    def replay(spread):
        calls = iter(range(46))
        def simulate(x, rng):
            t = next(calls)
            d = (-1., 0., 1.)[t%3] if t < 18 else 0.
            g = -10. if np.array_equal(x, first) else -2.
            if t in (30, 31):
                d = (-spread, spread)[t-30]
            return np.array([.3, .5, g+d])
        p.simulate = simulate
        return runner.optimize(runner.BlackBoxProblem(p), 46, f"SCAP-{route}-NoCrossSiteVar", 100)
    low, high = replay(.5), replay(9.)
    assert low["actions"][18]["cost"] == 2 and low["actions"][19]["cost"] == 1
    assert low["actions"][18]["y"] != high["actions"][18]["y"]
    for u, v in zip(low["actions"][19:], high["actions"][19:]):
        assert u["feature"] == v["feature"] and u["forecast"] == v["forecast"]
    for (_, left), (_, right) in zip(low["report_inputs"][31:], high["report_inputs"][31:]):
        assert left[1:].tobytes() == right[1:].tobytes()
    assert low["expert_losses"] == high["expert_losses"] and low["mix_loss"] == high["mix_loss"]


@pytest.mark.parametrize("route", "ABC")
def test_clean_determinism_at_event_threshold_after_discretionary_pair(route, monkeypatch):
    p = problem()
    schedule = runner.Schedule(p, 32, False, np.random.default_rng([100, 0]))
    first = schedule.next(0, None)[0]
    for step in range(3, 18, 3):
        schedule.next(step, None)
    threshold_site = schedule.next(18, None)[0]
    monkeypatch.setattr(acquisition.Policy, "choose", lambda *_: (first, 2, {}))
    observed = []
    report = runner.report
    def capture(a, model, var, event):
        if a.n.sum() == 32:
            observed.append((a.ybar.copy(), a.n.copy(), a.E.copy(), a.deterministic[2]))
            assert model.det[2] and var.zero[2]
            assert_array_equal(var.T[:, 2], 0.)
            assert_array_equal(var.shared.T[:, 2], 0.)
        return report(a, model, var, event)
    monkeypatch.setattr(runner, "report", capture)
    def replay(spread):
        deviations = iter([0.]*30 + [-spread, spread])
        def simulate(x, rng):
            at_threshold = np.array_equal(x, threshold_site)
            g = p.tau_e if at_threshold else p.tau_e-1.
            return np.array([.1 if at_threshold else .5, .5 if at_threshold else .2, g + next(deviations)])
        p.simulate = simulate
        out = runner.optimize(runner.BlackBoxProblem(p), 32, f"SCAP-{route}-NoCrossSiteVar", 100)
        assert out["actions"][-1]["step"] == 30 and out["actions"][-1]["site"] == 0
        f, prob = out["report_inputs"][-1]
        eligible = prob[6] >= .75 and (f[6] < 1).all()
        assert eligible and threshold_site.tolist() in out["recommended_x"]
        return prob[6].tobytes(), eligible
    assert replay(0.) == replay(.5)
    for left, right in zip(observed[0][:3], observed[1][:3]):
        assert_array_equal(left, right)
    assert observed[0][3] and not observed[1][3]


def test_no_cross_site_var_plans_with_shared_mean_information(monkeypatch):
    p = problem()
    plans = []
    greedy = Plan.greedy
    def capture(plan, *args, **kwargs):
        plans.append(plan)
        return greedy(plan, *args, **kwargs)
    monkeypatch.setattr(Plan, "greedy", capture)
    def replay(spread):
        a, clean = Archive(p), Archive(p)
        for j in range(6):
            for arc in (a, clean):
                arc.add(p.x_lower+j, np.array([[-1.]*3, [0.]*3, [1.]*3])-10, 3*j)
        a.add(p.x_lower, [[0., 0., -10-spread], [0., 0., -10+spread]], 18, is_discretionary_pair=True)
        var = Variance(p, "A", no_cross_site_var_update=True).fit(a, None, False, clean)
        ids = np.arange(len(a.n))
        model = MeanModel(p).fit(a, var.shared.predict(a.u, ids), det=var.zero)
        acquisition.report(a, model, var, Event(p))
        # Hold report geometry and slate order fixed across the two histories.
        f, prob = np.column_stack([.1 + .1*ids, .8 - .1*ids]), np.full(6, .9)
        snap = (f, prob, solve_coverage_all_deletions(f, prob))
        policy = acquisition.Policy(np.random.default_rng([100, 1]))
        policy.choose(a, model, var, snap, 2, False)
        opt = plans[-1]
        i, j = [np.flatnonzero(opt.paid & (opt.f == row).all(1)).item() for row in f[:2]]
        assert opt.noise[i] == 1.
        assert opt.t[i] == .5*ndtri(1-p.alpha)*np.sqrt(var.predict(a.u, ids)[0, 2])
        M, _, _ = opt.state([opt.m+i])
        assert M[j, j] < opt.M[j, j]
        return opt.t[i], M[j, j].tobytes()
    low, high = replay(.5), replay(9.)
    assert low[0] != high[0] and low[1] == high[1]


def test_nuisance_span_and_incumbent_split_in_production(monkeypatch):
    p = problem()
    a = Archive(p)
    for i, u in enumerate(np.array(list(product([0., 1.], repeat=5)))):
        T = np.exp((u-.5) @ [3., .5, .4, .3, .2])
        a.add(p.denormalize_to_int(u), np.array([[-1.]*3, [1.]*3])*np.sqrt(T/2), 2*i)
    model = MeanModel(p).fit(a, np.ones_like(a.ybar))
    var = Variance(p)
    var.trees[2][1] = (0, .5)
    var.fit(a, None, False)
    calls = []
    def capture(U, s, I, Z):
        assert Z is not None and np.linalg.matrix_rank(Z) == Z.shape[1]
        axes = nominate(U, s, I, Z=Z)
        calls.append((Z, axes, nominate(U, s, I)))
        return axes
    monkeypatch.setattr(variance, "nominate", capture)
    var.fit(a, model, True)
    Z, new, naive = calls[2]
    leaves = np.column_stack([np.ones(len(a.n)), a.u[:, 0]])
    assert Z.shape == leaves.shape
    assert_allclose(Z @ np.linalg.lstsq(Z, leaves, rcond=None)[0], leaves, atol=1e-12)
    assert_array_equal(naive, [0, 1, 2, 3])
    assert_array_equal(new, [1, 2, 3, 4])
    assert_array_equal(var.axes[2], [0, 1, 2, 3])
    assert_array_equal(var.nominated[2], new)


def test_fourth_replacement_is_only_viable_split_at_node_three():
    p = problem()
    a = Archive(p)
    for i, u in enumerate(np.array(list(product([0., 1.], repeat=5)))):
        # Axes 1-3 affect site means. Only axis 4 changes the right leaf's contrasts.
        mean = u[0] * (u @ [0., 2., 3., 4., 0.])
        r = (1 + u[0]*u[4])/64
        a.add(p.denormalize_to_int(u), [[mean-r]*3, [mean+r]*3], 2*i)
    model = MeanModel(p).fit(a, np.ones_like(a.ybar))
    var = Variance(p)
    var.trees[2][1] = (0, .5)
    var.fit(a, None, False).fit(a, model, True)
    assert_array_equal(var.axes[2], [0, 1, 2, 3])
    assert_array_equal(var.nominated[2], [1, 2, 3, 4])
    assert variance._propose(a.u, np.arange(32), a.n-1, a.S[:, 2], var.trees[2],
                             var.axes[2], a.S[:, 2].mean()) is None
    assert var.pending[2][:4] == (32, 3, 4, .25)


def unit_triplicates(route):
    p = problem()
    a = Archive(p)
    for i, x in enumerate(replicated(p).x_int):
        a.add(x, np.array([[-1.]*3, [0.]*3, [1.]*3]), 3*i)
    var = Variance(p, route)
    var.axes[2] = np.arange(4)
    return a, var.fit(a, None, False)


@pytest.mark.parametrize("route", "BC")
def test_smooth_basis_and_nuisance_projection(route, monkeypatch):
    a, var = unit_triplicates(route)
    ch = var.channels[2]
    x = a.u[:, :4]
    if route == "C":
        assert_allclose(ch.smooth(a.u), np.sqrt(12)*(x-.5), rtol=1e-13)
        assert_allclose(ch.design(a.u)[:, 1:].mean(0), 0., atol=1e-14)
    else:
        t = np.sqrt(5.)*np.linalg.norm(x[:, None, :]-variance.ANCHORS, axis=2)
        psi = np.column_stack([x, (1+t+t*t/3)*np.exp(-t)])
        assert_allclose(ch.smooth(a.u), psi, rtol=1e-13)
    # The screening archive also contains points outside the six contrast sites.
    for j in range(10):
        a.add(np.full(5, 5+j*8), [[.1, .2, .3]], 18+j)
    X = ch.design(a.u)
    seen = []
    def capture(U, s, I, Z):
        seen.append(Z)
        return np.array([4])
    monkeypatch.setattr(variance, "nominate", capture)
    model = MeanModel(a.prob).fit(a, np.ones_like(a.ybar))
    var.fit(a, model, True)
    Z = seen[2]
    assert Z.shape[1] == np.linalg.matrix_rank(Z)
    assert_allclose(Z @ np.linalg.lstsq(Z, X, rcond=None)[0], X, atol=1e-9)
    assert_array_equal(var.axes[2], [0, 1, 2, 4])


@pytest.mark.parametrize("domain", ["box", "profile"])
def test_route_c_linear_units_leaf_orthogonality_and_hessian(domain):
    d = 12
    U = np.random.default_rng(100).random((30, d))
    Z = Variance(SimpleNamespace(domain_type=domain))._map(U)
    axes = np.array([1, 2, 3, 4] if domain == "box" else [1, 2, d, d+1])
    units = np.sqrt(12*np.where(axes < d, 1, d))
    for k in (np.ones(len(U)), np.tile([1., 2.], len(U)//2)):
        t = k*np.linspace(.3, 2., len(U))
        ch = variance._Channel(Z, k, t, {1: (0, .5)}, axes, "C", 1., None, d)
        assert_array_equal(ch.units, units)
        assert_allclose(ch.smooth(Z), (Z[:, axes]-.5)*units, atol=1e-14)
        X = ch.design(Z)
        assert X.shape == (len(U), 6)
        # Repeat each block row once per contrast degree.
        expanded = np.repeat(X, k.astype(int), axis=0)
        assert_allclose(expanded[:, :2].T @ expanded[:, 2:], 0., atol=1e-12)
        leaf = X[:, :2]
        centers = variance._center(leaf.T @ t, leaf.T @ k, 1.)
        _, _, H = contrast(ch.theta, X, k, t, 2, centers)
        assert np.linalg.eigvalsh(H).min() > 0.
        assert_allclose(H @ ch.cov, np.eye(6), atol=1e-12)


@pytest.mark.parametrize("route,spread,margin,reference", [
    ("B", 1.04114, 2.70, .825663), ("C", .81619, 2.34, .798529)])
def test_steep_lognormal_boundary_against_quad(route, spread, margin, reference):
    a, var = unit_triplicates(route)
    query = np.ones((1, a.prob.dim))
    ch = var.channels[2]
    X = ch.design(query)
    assert_allclose(X @ ch.theta, 0., atol=1e-12)
    fitted = np.sqrt((X @ ch.cov @ X.T).item())
    # Check the fitted dispersion and the fixed quadrature reference separately.
    for scale in (fitted, spread):
        ch.cov *= (scale / np.sqrt((X @ ch.cov @ X.T).item()))**2
        nodes = var.quadrature(query)
        assert nodes[0].shape == (1, 64)
        theta, p = gaussian(0., .05, np.array([-margin]), np.array([.2]), *nodes)
        def integrate(f):
            return quad(lambda z: norm.pdf(z)*f(np.exp(scale*z)), -12., 12., epsabs=1e-12)[0]
        exact = integrate(lambda v: ndtr((margin-ndtri(.95)*np.sqrt(v))/.2))
        exact_theta = integrate(lambda v: ndtr(-margin/np.sqrt(v+.2**2)))
        assert abs(p[0]-exact) < 1e-3 and abs(theta[0]-exact_theta) < 1e-3
        if scale == spread:
            assert abs(exact-reference) < 2e-6 and p[0] >= .75
        # A visited site has a shifted and rescaled lognormal variance.
        _, local = gaussian(0., .05, np.array([-margin]), np.array([.2]),
                            *var.quadrature(query, np.array([0])))
        truth = integrate(lambda v: ndtr((margin-ndtri(.95)*np.sqrt((2+16*v)/18))/.2))
        assert abs(local[0]-truth) < 1e-3


def test_steep_inverse_gamma_boundary_against_quad():
    V, w = ig_nodes(np.array([2.]), np.array([1.]))
    assert V.shape == (1, 32) and w.size == 32
    law = invgamma(2., scale=1.)
    exact = quad(lambda v: law.pdf(v)*ndtr((1.68-ndtri(.95)*np.sqrt(v))/.05),
                 0., np.inf, epsabs=1e-12)[0]
    _, p = gaussian(0., .05, np.array([-1.68]), np.array([.05]), V, w)
    assert abs(exact-.750023) < 1e-6 and abs(p[0]-exact) < 1e-3
    assert p[0] >= .75


@pytest.mark.parametrize("sd", [.02, 1.])
def test_inverse_gamma_feasibility_across_latent_scales(sd):
    p = problem()
    a = Archive(p)
    var = Variance(p).fit(a, None, False)
    nodes = var.quadrature(np.ones((1, p.dim)))
    _, prob = gaussian(0., .05, np.array([-1.68]), np.array([sd]), *nodes)
    law = invgamma(2., scale=1.)
    exact = quad(lambda v: law.pdf(v)*ndtr((1.68-ndtri(.95)*np.sqrt(v))/sd),
                 0., np.inf, epsabs=1e-12, epsrel=1e-12)[0]
    assert abs(prob[0]-exact) < 1e-4
    if sd == .02:
        assert abs(exact-.750832) < 1e-6 and prob[0] > .75
    # A new discretionary pair changes the offset and multiplier, keeping the IG prior.
    clean = Archive(p)
    a.add(p.x_lower, [[0., 0., -.5], [0., 0., .5]], 0, is_discretionary_pair=True)
    var = Variance(p, no_cross_site_var_update=True).fit(a, None, False, clean)
    _, local = gaussian(0., .05, np.array([-1.68]), np.array([sd]), *var.quadrature(a.u, np.array([0])))
    ref = quad(lambda v: law.pdf(v)*ndtr((1.68-ndtri(.95)*np.sqrt((.5+16*v)/17))/sd),
               0., np.inf, epsabs=1e-12, epsrel=1e-12)[0]
    assert abs(local[0]-ref) < 1e-4


def test_shifted_lognormal_route_b_eligibility_reversal():
    p = problem()
    a, clean = Archive(p), Archive(p)
    for j in range(6):
        for arc in (a, clean):
            arc.add(p.x_lower+j, [[-1.]*3, [0.]*3, [1.]*3], 3*j)
    a.add(p.x_upper, [[-9.]*3, [9.]*3], 18, is_discretionary_pair=True)
    var = Variance(p, "B", no_cross_site_var_update=True)
    var.axes[2] = np.arange(4)
    var.fit(a, None, False, clean)
    nodes = var.quadrature(a.u[-1:], np.array([6]))
    loc, spread, offset = (x.item() for x in nodes[2])
    assert_allclose([loc, offset], [np.log(16/17), 162/17], atol=1e-12)
    _, prob = gaussian(0., .05, np.array([-6.30]), np.array([.60]), *nodes)
    def integrand(z):
        v = (162 + 16*np.exp(spread*z))/17
        return norm.pdf(z)*ndtr((6.30-ndtri(.95)*np.sqrt(v))/.60)
    exact = quad(integrand, -12., 12., epsabs=1e-12, epsrel=1e-12)[0]
    assert abs(exact-.744678) < 1e-6
    assert abs(prob[0]-exact) < 1e-4 and prob[0] < .75


@pytest.mark.parametrize("seed", range(100, 105))
def test_clustered_deterministic_precision_rebuild(seed):
    p = problem()
    a = Archive(p)
    schedule = runner.Schedule(p, 33, False, np.random.default_rng([seed, 0]))
    while a.n.sum() < 30:
        step = int(a.n.sum())
        x, n, _ = schedule.next(step, a)
        a.add(x, np.full((n, 3), p.normalize(x).sum()), step)
    model = MeanModel(p).fit(a, np.zeros_like(a.ybar))
    initial = model.rebuilds
    for j in range(3):
        x = np.array([j, 0, 0, 0, 0])
        a.add(x, np.full((1, 3), p.normalize(x).sum()), 30+j)
        model.fit(a, np.zeros_like(a.ybar), False)
        assert np.all(model.P.diagonal(axis1=1, axis2=2) > 0)
        assert np.all(model.lodo()[1] > 0)
        for o in range(3):
            K = model.kernel(a.u, a.u, o) + 1e-10*np.eye(len(a.n))
            inv_L = np.linalg.solve(np.linalg.cholesky(K), np.eye(len(a.n)))
            fresh = 1 / np.sum(inv_L**2, axis=0)
            assert_allclose(model.lodo()[1][:, o], fresh, rtol=1e-4, atol=1e-12)
    assert a.n.sum() == 33 and model.rebuilds > initial
    K = model.kernel(a.u, a.u, 0) + 1e-10*np.eye(len(a.n))
    assert_allclose(model.P[0].diagonal(), np.linalg.inv(K).diagonal(), rtol=2e-5)


def test_unstable_rank_one_noise_downdate_rebuilds():
    p = problem()
    a = Archive(p)
    # Beyond the first six sites, a single diagonal change uses the cached factor.
    for i in range(7):
        a.add(p.x_lower+i*10, np.ones((1, 3)), i)
    v = np.ones_like(a.ybar)
    model = MeanModel(p).fit(a, v)
    reference = model.P.copy()
    high = v.copy()
    high[0, 0] = 1e10
    model.fit(a, high, False)
    assert 1+(1-1e10)*model.P[0, 0, 0] < 1e-8
    count = model.rebuilds
    model.fit(a, v, False)
    assert model.rebuilds == count+1
    assert_allclose(model.P, reference, rtol=1e-12)


def test_funded_incumbent_cannot_be_broken_to_compare():
    opt = tiny_plan()
    plan, _ = opt.greedy(11)
    assert plan == [0, 4, 5, 3, 4, 5]
    draws = np.random.default_rng(11).standard_normal((24, 3))
    old = [[0, 2, 4, 5, 3, 4, 2], [3, 4, 5, 3, 4, 2]]
    values = [opt.kg(q, draws, .15).mean() for q in [plan, *old]]
    assert_allclose(values, [.12016245, .11437514, .11724501], atol=1e-8)
    saved = plan.copy()
    result, gains, flip = opt.compare(plan, np.random.default_rng(100), .15)
    assert plan == saved and result[1:] == saved[1:]
    assert len(gains) == 2 and result[0] == (2 if flip else 0)
    assert all(i >= opt.m for i in result[1:])


def test_no_opposite_payment_class_keeps_funded_plan():
    opt = tiny_plan()
    opt.paid[:] = True
    rng = np.random.default_rng(100)
    for plan in ([0], [4, 3, 2]):
        assert opt.compare(plan, rng, .15) == (plan, [], False)


def test_unflipped_kg_preserves_literal_funded_sequence():
    opt = tiny_plan()
    plan, _ = opt.greedy(4)
    chosen, gains, flip = opt.compare(plan, np.random.default_rng(6), .15)
    assert len(gains) == 2 and not flip
    assert chosen == plan == [0, 4, 2]


def test_funded_paid_pair_with_larger_gain_precedes_opening():
    opt = Plan(np.array([[0., .98], [.5, 0.]]), np.array([False, True]), np.array([-10., 0.]),
               np.ones(2), 1e-6*np.eye(2), .5*np.eye(2), np.full(2, ndtri(.95)/2),
               np.random.default_rng(11))
    assert (opt.value([]) - opt.value([3]))/2 > opt.value([]) - opt.value([0])
    assert opt.greedy(3)[0] == [3, 0]
    assert [opt.greedy(h)[0][0] for h in range(2, 16)] == [3]*14


@pytest.mark.parametrize("delta,flip_expected", [(0., False), (5e-13, False), (2e-12, True)])
def test_kg_immediate_sample_mean_threshold(monkeypatch, delta, flip_expected):
    opt = tiny_plan()
    plan, _ = opt.greedy(2)
    assert plan == [0, 1]
    def score(actions, normals, incumbent):
        # Large paired uncertainty does not change the sample-average decision.
        return np.tile([-.1, .1], 16) + delta if actions == [2] else np.zeros(32)
    monkeypatch.setattr(opt, "kg", score)
    chosen, gains, flip = opt.compare(plan, np.random.default_rng(100), .15)
    assert_allclose(gains, [0., delta], atol=1e-16, rtol=0)
    assert flip == flip_expected
    assert chosen == ([2, 1] if flip else plan)


def test_local_only_preserves_joint_discovery_and_restricts_future_updates():
    full = tiny_plan()
    local = Plan(full.f, full.paid, full.g, full.noise, full.M, full.L, full.t,
                 np.random.default_rng(51), local_only=True)
    for field in ("K", "w", "mass", "cover"):
        assert_array_equal(getattr(local, field), getattr(full, field))
    assert local.value([]) == full.value([])
    assert_array_equal(local.L, np.diag(full.L.diagonal()))
    M, L, _ = local.state([3])
    assert_array_equal(L[1:, 1:], local.L[1:, 1:])
    assert L[0, 0] < local.L[0, 0] and full.state([3])[1][1, 1] < full.L[1, 1]
    assert_allclose(local.K_plan-(M+L*np.outer(local.t, local.t)),
                    full.M-M+np.diag((local.L-L).diagonal()*local.t**2), atol=1e-14)
    assert_allclose(local.kg([], np.ones((32, 3)), 0.), local.kg([], np.zeros((32, 3)), 0.))


@pytest.mark.parametrize("name", ["ED-Staff-24", "Microgrid-BESS-24"])
def test_profile_constant_mode_tracks_uniform_level(name, monkeypatch):
    from engineering_cases.ed_staffing_24 import EDStaffing24Problem
    from engineering_cases import microgrid_bess_24 as grid
    monkeypatch.setattr(grid, "load_caiso_2024_splits", lambda: None)
    p = EDStaffing24Problem() if name == "ED-Staff-24" else grid.MicrogridBESS24Problem()
    model, a = MeanModel(p), Archive(p)
    assert_allclose(model.modes[:, 0], 1/np.sqrt(24))
    B = model.basis(model.ref)
    assert_allclose(B.T @ B/len(B), np.eye(B.shape[1]), atol=1e-10)
    for j, u in enumerate(model.ref):
        a.add(p.denormalize_to_int(u), np.full((1, 3), u.mean()), j)
    model.fit(a, np.full_like(a.ybar, .001))
    U = np.full((2, 24), [[.25], [.75]])
    assert_allclose(Variance(p)._map(U)[:, 24], [.25, .75])
    assert (np.diff(model.screen(U)[0], axis=0) > .4).all()


@pytest.mark.parametrize("name", ["HD-Nonlin-20", "HD-Sparse-20", "HD-Sparse-50"])
def test_active_subspace_kernel_is_projected_and_frozen(name):
    p = build_synthetic_suite()[name]
    model, a = MeanModel(p), Archive(p)
    for j, u in enumerate(model.ref):
        a.add(p.denormalize_to_int(u), [u[0], u[1], u[2]**2], j)
    model.fit(a, np.full_like(a.ybar, .01))
    assert model.rebuilds == 3*(len(model.menu)+1) and len(model.menu) == 4
    for o, params in enumerate(model.active):
        length, _, _ = params
        assert np.argmin(length) == o and np.isclose((1/length**2).sum(), .4**-2)
        residual = model._residual(model.ref, model.ref, params)
        assert_allclose(model.QB.T @ residual, 0, atol=1e-8)
    active = model.active
    a.add(p.x_lower, [1., 2., 3.], len(a.n))
    model.fit(a, np.full_like(a.ybar, .01), False)
    assert model.active is active


def test_raw_evaluates_only_twelve_isotropic_candidates(monkeypatch):
    p = problem()
    a = replicated(p)
    model = MeanModel(p, disable_compression=True)
    def forbid_active(*args):
        pytest.fail("Raw evaluated the active-subspace kernel")
    monkeypatch.setattr(model, "_active", forbid_active)
    model.fit(a, np.ones_like(a.ybar))
    assert not model.active and model.rebuilds == 12 and len(model.menu) == 4
    assert all(np.ndim(length) == 0 for length, _, _ in model.menu)
    assert all(any(choice is params for params in model.menu) for choice in model.choice)


def test_objective_kg_decision_invariant_to_units(monkeypatch):
    p = problem()
    a = Archive(p)
    a.add(np.full(5, 50), np.zeros(3), 0)
    pool = np.repeat(np.array([0, 25, 75, 100])[:, None], p.dim, axis=1)
    monkeypatch.setattr(acquisition, "proposals", lambda *_: pool)
    def select(scale):
        p.hv_ref = (1., scale)
        def cov(U, o):
            return np.diag((U[:, 0] == o)*([1., .64*scale**2][o]))
        def predict(U, ids=None):
            return np.zeros((len(U), 3)), np.tile([1., scale, 1.], (len(U), 1))
        model = SimpleNamespace(screen=predict, predict=predict, cov=cov)
        var = SimpleNamespace(axes=[], clean=None, predict=lambda U, ids=None: predict(U)[1]**2,
                              quadrature=lambda U, ids: (np.ones((len(U), 1)), np.ones(1)))
        var.shared = var
        snap = acquisition.report(a, model, var, Event(p))
        U = p.normalize(pool)
        raw = [objective_kg(np.zeros(4), cov(U, o), var.predict(U)[:, o]) for o in range(2)]
        policy = acquisition.Policy(np.random.default_rng(11), obj_only_kg=True)
        x, r, _ = policy.choose(a, model, var, snap, 3, False)
        assert r == 1
        return int(np.max(raw, axis=0).argmax()), x
    initial, x = select(1.)
    changed, y = select(2.)
    assert (initial, changed) == (0, 3)
    assert_array_equal(x, pool[0])
    assert_array_equal(y, x)


@pytest.mark.parametrize("budget,discretionary,reserve", [(300, 246, 25), (500, 436, 44), (800, 724, 72)])
def test_fixed_stage_reserve_excludes_mandatory(budget, discretionary, reserve):
    schedule = runner.Schedule(problem(), budget, False, np.random.default_rng(100))
    assert schedule.horizon(30) == discretionary
    assert schedule.reserve == reserve


def test_fixed_stage_matches_greedy_and_preserves_repeat_budget(monkeypatch):
    greedy, calls = Plan.greedy, []
    def record(self, H, openings_only=False, repeats_only=False):
        calls.append((H, openings_only, repeats_only))
        return greedy(self, H, openings_only, repeats_only)
    monkeypatch.setattr(Plan, "greedy", record)
    out = runner.optimize(problem(), 68, "SCAP-A-FixedStage")
    # Three mandatory pairs, the last one falling inside the three-call reserve.
    assert calls == [(h, True, False) for h in range(32, 3, -1)] + [(3, False, True), (1, False, True)]
    assert [(b["kind"], b["cost"]) for b in out["actions"][-3:]] == [
        ("repeat", 2), ("mandatory", 2), ("repeat", 1)]
    assert sum(b["kind"] == "open" for b in out["actions"]) == 29


def test_fixed_stage_optimizes_paid_actions_instead_of_front_leader(monkeypatch):
    p = problem()
    a = Archive(p)
    for i, x in enumerate((p.x_lower, p.x_upper)):
        a.add(x, np.zeros(3), i)
    prob = np.array([.99, .90])
    pool = np.repeat(np.array([20, 40, 60, 80])[:, None], p.dim, axis=1)
    monkeypatch.setattr(acquisition, "proposals", lambda *_: pool)
    def predict(U, ids=None):
        mu = np.zeros((len(U), 3))
        mu[:, :2] = (.1 + .4*U[:, :1])*p.hv_ref
        mu[:, 2] = p.tau_e - ndtri(1-p.alpha) - 10*(U[:, 0] == 0)
        # Keep the original planning covariance fixed under the diagonal lift.
        return mu, np.full_like(mu, np.sqrt(.1))
    model = SimpleNamespace(screen=predict, predict=predict, cov=lambda U, o: .1*np.eye(len(U)))
    var = SimpleNamespace(axes=[], local_only=False, log_cov=lambda U, ids: np.eye(len(U)),
                          predict=lambda U, ids=None: np.ones((len(U), 3)))
    var.shared = var
    event = Event(p)
    monkeypatch.setattr(event, "predict", lambda U, ids, *_: (np.where(ids >= 0, prob[ids], .5),))
    snap = acquisition.report(a, model, var, event)
    assert_array_equal(snap[2].indices, [0])
    greedy, recorded = Plan.greedy, []
    def capture(opt, H, **kwargs):
        assert kwargs == {"repeats_only": True}
        plan, gap = greedy(opt, H, **kwargs)
        recorded.append((opt, plan, gap))
        return plan, gap
    monkeypatch.setattr(Plan, "greedy", capture)
    policy = acquisition.Policy(np.random.default_rng(100), fixed_stage=True)
    x, cost, diag = policy.choose(a, model, var, snap, 2, final_stage=True)
    opt, plan, gap = recorded[0]
    paid = np.flatnonzero(opt.paid)
    allowed = np.r_[paid, paid+opt.m]
    gain = [(opt.value([])-opt.value([j]))/(1+j//opt.m) for j in allowed]
    assert gain[-1] > max(gain[:-1]) and plan == [allowed[-1]]
    assert_array_equal(x, p.x_upper)
    assert cost == 2 and diag == dict(conv_gap=gap, slate_size=opt.m)
    g = opt.gradient(plan)
    lower = 2*min(0., min(g[allowed]/(1+allowed//opt.m)))
    assert gap == pytest.approx(g[plan].sum() - lower, abs=1e-12)
    assert all(opt.paid[j % opt.m] for j in greedy(opt, 5, repeats_only=True)[0])


def test_repeat_fallback_when_slate_has_no_paid_sites():
    opt = tiny_plan()
    opt.paid[:] = False
    assert opt.greedy(2, repeats_only=True) == opt.greedy(2, openings_only=True)


def test_proposals_no_duplicates_and_finite_lattice_exhaustion(monkeypatch):
    # Tiny 2x2 lattice (4 total designs) forces split < 768 and eventual pool exhaustion.
    base = problem()
    tiny = SimpleNamespace(
        dim=2, x_lower=np.zeros(2, int), x_upper=np.ones(2, int), tau_e=0., alpha=.05,
        hv_ref=np.array([1.2, 1.5]), domain_type="box", deterministic_channels=(False,)*3,
        normalize=lambda X: np.asarray(X, float),
        denormalize_to_int=lambda U: np.clip(np.rint(U), 0, 1).astype(int),
        simulate=lambda x, rng: np.array([.4, .5, -.5]),
    )
    a = Archive(tiny)
    a.add(np.array([0, 0]), np.tile([.4, .5, -.5], (2, 1)), 0)
    var = Variance(tiny).fit(a, None, False)
    model = MeanModel(tiny).fit(a, var.predict(a.u, np.array([0])), True)
    pool = proposals(a, model, var.axes, np.array([.9]), np.random.default_rng(0))
    assert len(pool) == len({tuple(r) for r in pool}) <= 3
    for pt in ([0, 1], [1, 0], [1, 1]):
        a.add(np.array(pt), np.tile([.4, .5, -.5], (2, 1)), int(a.n.sum()))
    var.fit(a, None, False)
    model.fit(a, var.predict(a.u, np.arange(4)), True)
    assert len(proposals(a, model, var.axes, np.full(4, .9), np.random.default_rng(0))) == 0
    snap = acquisition.report(a, model, var, Event(tiny))
    x, r, _ = acquisition.Policy(np.random.default_rng(0)).choose(a, model, var, snap, 4, False)
    assert tuple(x) in a.index and r in (1, 2)


@pytest.mark.parametrize("route", "ABC")
def test_no_cross_site_var_kernel_ranking_invariance(route, monkeypatch):
    pair_steps = {30, 32, 34, 38, 40, 42}
    res = {}
    for spread in (.5, 9.):
        p = problem()
        x0 = runner.Schedule(p, 47, False, np.random.default_rng([102, 0])).next(0, None)[0]
        x_open = np.full(5, 60, int)
        def fake_choose(policy, a, model, var, snap, H, final_stage, _x0=x0, _xo=x_open):
            t = int(a.n.sum())
            return (_x0, 2, {}) if t in pair_steps else ((_x0, 1, {}) if t in (44, 45) else (_xo, 1, {}))
        monkeypatch.setattr(acquisition.Policy, "choose", fake_choose)
        call_i = [0]
        def sim(x, rng, _sp=spread):
            t = call_i[0]; call_i[0] += 1
            g = (x.sum() - 296.) / 100.
            d = 2. if t in (44, 45) else (-_sp if t in pair_steps else (_sp if (t - 1) in pair_steps else 0.))
            return np.array([.3, .5, g + d])
        p.simulate = sim
        res[spread] = runner.optimize(runner.BlackBoxProblem(p), 47, f"SCAP-{route}-NoCrossSiteVar", 102)["actions"][-1]
    assert res[.5]["feature"] == res[9.]["feature"] and res[.5]["forecast"] == res[9.]["forecast"]


@pytest.mark.parametrize("pair,alpha,mu,sd,expected", [
    (9., .50, -6.30, .60, float(ndtr(6.30/.60))),
    (9., .95, 5.14, 0., .740910530),
    (18., .05, -11.02, .54, .749772228),
])
def test_quadrature_edge_quantiles_and_shifted_boundary(pair, alpha, mu, sd, expected):
    p = problem()
    a, clean = Archive(p), Archive(p)
    for j in range(6):
        for arc in (a, clean):
            arc.add(p.x_lower+j, [[-1.]*3, [0.]*3, [1.]*3], 3*j)
    a.add(p.x_upper, [[-pair]*3, [pair]*3], 18, is_discretionary_pair=True)
    var = Variance(p, "B", no_cross_site_var_update=True)
    var.axes[2] = np.arange(4)
    var.fit(a, None, False, clean)
    _, got = gaussian(0., alpha, np.array([mu]), np.array([sd]), *var.quadrature(a.u[-1:], np.array([6])))
    assert abs(got[0] - expected) < 1e-6


def test_high_eligibility_full_selector():
    from time import perf_counter
    axis = np.linspace(.01, .99, 800)
    f = np.column_stack((axis, axis[::-1]))
    start = perf_counter()
    sol = solve_coverage_all_deletions(f, np.ones(len(f)))
    elapsed = perf_counter()-start
    assert len(sol.indices) == 800
    assert_allclose(sol.value, np.diff(axis, append=1.) @ (1-axis[::-1]))
    print("800 eligible sites, DP seconds", elapsed)


def test_n800_single_thread_runtime(capsys):
    import os
    import psutil
    from threadpoolctl import threadpool_info
    from time import perf_counter
    start = perf_counter()
    times = []
    for name in ("Het-RZDT2", "HD-Nonlin-20"):
        out = runner.run_single_experiment(name, 800, "SCAP-A", 100)
        for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
            assert os.environ[key] == "1"
        assert all(pool["num_threads"] == 1 for pool in threadpool_info() if pool["user_api"] == "blas")
        assert out["total_evals"] == sum(a["cost"] for a in out["actions"]) == 800
        assert max(a.get("slate_size", 0) for a in out["actions"]) <= 63
        for key in ("hv", "hv_ratio", "gd_feas", "gd_nd", "igd_feas", "cvr", "u_cov",
                    "u_excl", "mix_loss", "conv_gap_mean"):
            assert np.isfinite(out[key]), (name, key, out[key])
        assert np.isfinite(out["expert_losses"]).all()
        assert len(out["report_inputs"]) == 800
        assert len([a for a in out["actions"] if a["kind"] == "mandatory"]) == 23
        times.append(out["total_time_sec"])
        eligible = [np.sum((p >= .75) & (f < 1).all(1)) for f, p in out["report_inputs"]]
        mem = psutil.Process().memory_info()
        print(name, {k: out[k] for k in ("wall_time_sec", "eval_time_sec", "total_time_sec",
              "block_p50_sec", "block_max_sec", "factor_rebuilds", "timing", "n_unique", "n_fresh_pairs",
              "n_splits_accepted", "cross_site_var_updates", "kg_flips", "conv_gap_mean",
              "hv", "hv_ratio", "gd_feas", "gd_nd", "igd_feas", "cvr", "u_cov", "u_excl",
              "unresolved_admissions", "pending_splits")},
              "report size", len(out["recommended_x"]), "peak eligible", max(eligible),
              "process peak MiB", getattr(mem, "peak_wset", mem.rss)/2**20, flush=True)
    elapsed = perf_counter()-start
    with capsys.disabled():
        print(f"N=800 Het-RZDT2 {times[0]:.3f}s, HD-Nonlin-20 {times[1]:.3f}s, combined {elapsed:.3f}s")
    assert elapsed < 200.


def test_stage2a_r2_manifest_telemetry_and_mock_gate(monkeypatch):
    """Exercise the unmodified outcome gate with a synthetic passing panel, entirely in memory."""
    import json
    from pathlib import Path
    import runpy
    import sys
    from cluster.scap_hetkg_dev_20261229 import analyze_scap_dev_on_hpc as analysis, build_stage2_pilot as pilot

    files = {}
    with monkeypatch.context() as build:
        build.setattr(sys, "argv", ["build_stage2_pilot.py", "--phase", "stage2a_r2"])
        build.setattr(Path, "mkdir", lambda *args, **kw: None)
        build.setattr(Path, "write_text", lambda p, text, **kw: files.update({p.relative_to(pilot.OUT_DIR).as_posix(): text}))
        pilot.main()
    manifest = json.loads(files["manifests/stage2a_r2_200_runs.json"])
    canary = json.loads(files["manifests/stage2a_r2_canary_1_run.json"])
    assert manifest["phase"] == "stage2a_r2" and manifest["routes"] == ["SCAP-A", "SCAP-C"]
    assert manifest["n_items"] == 200 and manifest["num_shards"] == 40
    assert canary["phase"] == "stage2a_r2_canary" and canary["n_items"] == 1
    assert [i["item_key"] for i in canary["items"]] == ["Microgrid-BESS-24|B300|SCAP-A|s100"]
    shards = analysis._expected_shards(manifest)
    assert len(shards) == 40 and all(s["n_expected"] == 5 for s in shards.values())
    for name, n in [("stage2a_r2_40_tasks.jsonl", 40), ("stage2a_r2_canary_1_task.jsonl", 1)]:
        tasks = [json.loads(line) for line in files[name].splitlines()]
        assert len(tasks) == n and all(t["allowed_nodes"] == pilot.SLURM_NODES for t in tasks)
        assert all(t["cpu"] == 1 and "stage2a_r2" in t["cmd"] for t in tasks)

    rows = []
    for item in manifest["items"]:
        name = item["problem"]
        ops = name in pilot.OPS_PROBLEMS
        sites = [[0]*5, [100, 0, 0, 0, 0]] if name == "Het-RZDT2" else [[0]*analysis._problem(name).dim]
        rows.append(dict(item, u_cov=.8, hv=.8*float(np.prod(analysis._problem(name).hv_ref)),
                         hv_ratio=None if ops else .999, cvr=0., gd_feas=None, igd_feas=None,
                         wall_time_sec=float(item["seed"]-99), n_splits_accepted=int(name != "Homo-Null-20"),
                         cross_site_var_updates=1, n_fresh_pairs=2, kg_flips=1, n_reported=len(sites),
                         recommended_x=sites, recommended_visit_counts=[1]*len(sites),
                         n_optional_repeat_actions=2, n_optional_repeat_calls=3, n_funded_repeat=1,
                         n_kg_compares=4, mix_loss_identity_err=1e-14))
    # No receipt or result file is created. This tests the summary interface only.
    cert = dict(scap_source_sha256=manifest["scap_source_sha256"], complete=True, errors=[], missing_count=0,
                expected_items=manifest["n_items"], valid_items=len(rows), expected_shards=manifest["num_shards"],
                valid_receipts=len(shards), receipts_found=len(shards))
    summary, md = analysis.summarize(manifest, rows, cert, *analysis.load_frozen_baselines())
    assert "Mechanism telemetry" in md
    telemetry = summary["mechanism_telemetry"]
    for route in manifest["routes"]:
        times = summary["route_summary"][route]
        assert (times["mean_wall_sec"], times["max_wall_sec"]) == (3., 5.)
        stats = telemetry["routes"][route]
        assert (stats["null_splits_total"], stats["non_null_splits_total"]) == (0, 85)
        assert (stats["optional_repeat_actions_mean"], stats["optional_repeat_calls_mean"]) == (2, 3)
        assert (stats["funded_repeat_mean"], stats["kg_compares_mean"]) == (1, 4)
        assert stats["max_mix_loss_identity_err"] == 1e-14
        assert telemetry["cells"]["Het-RZDT2|B300"][route]["dual_island_seeds"] == 5
        assert abs(telemetry["cells"]["ED-Staff-24|B300"][route]["failed_only_coverage_area"]) < 1e-14

    base = Path(__file__).resolve().parents[2] / "workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes"
    gate, ref = base / "attachments/SCAP_R2_Gate.py", base / "stage2a_results/stage2a_summary.json"
    virtual = Path("mock_stage2a_r2_summary.json")
    read_bytes = Path.read_bytes
    payload = json.dumps(summary, allow_nan=False).encode()
    monkeypatch.setattr(Path, "read_bytes", lambda p: payload if p == virtual else read_bytes(p))
    monkeypatch.setattr(sys, "argv", [str(gate), str(ref), str(virtual)])
    print("Synthetic schema check only")
    runpy.run_path(str(gate), run_name="__main__")


def test_compact_action_accounting_and_terminal_mechanisms():
    from cluster.scap_hetkg_dev_20261229 import analyze_scap_dev_on_hpc as analysis
    from cluster.scap_hetkg_dev_20261229.run_scap_shard import _compact_record

    left, middle, right = ([i, 0, 0, 0, 0] for i in (0, 50, 100))
    actions = [dict(kind="init", x=left, cost=3), dict(kind="mandatory", x=left, cost=2),
               dict(kind="repeat", x=left, cost=2, kg=[1., 0.], funded_repeat=True, slate_size=63),
               dict(kind="open", x=right, cost=2, kg=[0., 1.], funded_repeat=True, slate_size=32),
               dict(kind="open", x=middle, cost=1)]
    item = dict(item_key="fixture", idx=0, problem="Het-RZDT2", budget=10, method="SCAP-A", seed=100, n_oos=1000)
    out = dict(actions=actions, trace=[], total_evals=10, n_unique=3, recommended_x=[right, middle, left],
               hv=.8, hv_ratio=.82, gd_feas=0., gd_nd=0., igd_feas=0., cvr=1/3, u_cov=.4, u_excl=0.,
               n_fresh_pairs=3, n_splits_accepted=0, cross_site_var_updates=0, conv_gap_mean=0., kg_flips=1,
               pending_splits=0, factor_rebuilds=0, unresolved_admissions=0, expert_losses=[1., 1.],
               mix_loss=1., variance_axes=[], block_p50_sec=0., block_max_sec=0., timing={},
               wall_time_sec=1., eval_time_sec=0., total_time_sec=1.)
    r = _compact_record(item, out, "fixture", "fixture")
    assert r["max_slate_size"] == 63
    # The two feasible endpoints contribute even if the report omits one.
    prob = problem()
    endpoints = prob.true_means(np.array([left, right]))[:, :2] / prob.hv_ref
    area = realized_utilities(endpoints, [True, True]).h_pos * np.prod(prob.hv_ref)
    partial = _compact_record(item, dict(out, recommended_x=[left]), "fixture", "fixture")
    for record in (r, partial):
        assert record["archive_oracle_hv"] == pytest.approx(area, abs=1e-12)
        assert record["archive_oracle_hv_ratio"] == pytest.approx(area/prob.reference_front()[2], abs=1e-12)
    ops_item = dict(item, problem="Microgrid-BESS-24")
    ops_row = _compact_record(ops_item, dict(out, hv_ratio=None), "fixture", "fixture")
    assert ops_row["archive_oracle_hv"] is ops_row["archive_oracle_hv_ratio"] is None
    assert r["recommended_visit_counts"] == [2, 1, 7]
    assert (r["n_optional_actions"], r["n_optional_repeat_actions"], r["n_optional_repeat_calls"]) == (3, 1, 2)
    assert (r["n_optional_open_actions"], r["n_optional_open_calls"]) == (2, 3)
    assert (r["n_kg_compares"], r["n_funded_repeat"], r["mix_loss_identity_err"]) == (2, 2, 0.)
    stats = analysis._terminal_mechanisms(r)
    assert stats["infeasible_singletons"] == 1 and stats["dual_island"]
    assert stats["failed_only_coverage_area"] == pytest.approx((.8/1.8-.4)/3)
    legacy = dict(problem=r["problem"], hv=.5, u_cov=.2, recommended_x=[left, middle], n_splits_accepted=1)
    old = analysis._terminal_mechanisms(legacy)
    assert old["infeasible_singletons"] is None and not old["dual_island"]
    assert analysis._mechanism_summary([legacy])["optional_repeat_actions_mean"] is None
    ops = [dict(problem="Microgrid-BESS-24", n_reported=n, hv=hv, n_splits_accepted=0)
           for n, hv in [(0, 0.), (2, 0.), (2, .01)]]
    counts = analysis._mechanism_summary(ops)
    assert counts["empty_report_seeds"] == counts["nonempty_infeasible_seeds"] == counts["positive_hv_seeds"] == 1
