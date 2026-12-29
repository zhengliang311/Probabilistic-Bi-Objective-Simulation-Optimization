"""Stage 1 statistical fixtures, policy checks and single-threaded timing."""
from itertools import combinations, product
from types import SimpleNamespace

from . import runner, acquisition_report as acquisition, variance_event as variance

import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import invgamma, norm, t

from benchmarks.synthetic_suite import build_synthetic_suite
from s_hetmoo_cov.coverage_dp import realized_utilities, solve_coverage_all_deletions
from .mean_proposals import Archive, MeanModel, compressed_nll
from .mean_proposals import initial_design, proposals
from .acquisition_report import Plan, coalesce, discovery, objective_kg
from .variance_event import (Event, Variance, contrast, gaussian, guard, ig_nodes,
                             nominate, score_info)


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


@pytest.mark.parametrize("panel,accept", [("matching", True), ("reversed", False),
                                           ("one_side", False)])
def test_forward_split_screen(panel, accept):
    p = problem()
    arc = replicated(p)
    model = MeanModel(p).fit(arc, np.ones_like(arc.ybar), True)
    var = Variance(p).fit(arc, model, True)
    assert var.pending[2] is not None
    for j in range(16):
        i = j % 2 if panel != "one_side" else 0
        scale = 10 if bool(i) != (panel == "reversed") else 1
        Y = np.tile([-1., 1.], (3, 1)).T * scale / np.sqrt(2)
        arc.add(arc.x_int[i], Y, 18 + 2 * j, True)
        if j == 14:
            var.fit(arc, None, False)
            assert not any(var.trees)
    model.fit(arc, np.ones_like(arc.ybar), True)
    var.fit(arc, model, True)
    assert bool(var.trees[2]) == accept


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
    assert_array_equal(event.beta, [0., -1.7])
    loss = np.zeros(2)
    mixture = 0.
    for b, outcomes in enumerate([(0, 1), (1, 1), (1,), (0, 0), (0,), (1, 0)]):
        mean = np.array([float(b - 2)])
        args = (arc.u[:1], np.array([0]), mean, np.ones(1), var, arc)
        _, rows, forecasts = event.predict(*args)
        row, forecast = rows[0].copy(), forecasts[0].copy()
        v = max(1e-12, var.predict(*args[:2])[0, 2])
        z = np.clip((p.tau_e - mean[0]) / max(np.sqrt(v + args[3][0]**2), 1e-6), -6., 6.)
        assert_array_equal(row, [1., z])
        if event.rows:
            X = np.array(event.rows)
            grad = X.T @ (variance.expit(X @ event.beta) - event.y) + event.beta - [0., -1.7]
            assert_allclose(grad, 0., atol=2e-6)
        # Re-scoring the same unseen block must consume no evidence.
        assert_array_equal(event.predict(*args)[2][0], forecast)
        assert_allclose(event.loss, loss, atol=1e-12)
        for hit in outcomes:
            prob = forecast if hit else 1 - forecast
            weights = np.exp(-loss)
            mixture -= np.log(weights @ prob / weights.sum())
            loss -= np.log(prob)
            event.observe(rows[0], forecasts[0], bool(hit))
            assert_array_equal(rows[0], row)
            assert_array_equal(forecasts[0], forecast)
            assert_allclose(event.loss, loss, atol=1e-12)
            assert abs(event.mix_loss - mixture) < 1e-12
            assert abs(mixture - (np.log(2) - np.logaddexp(*-loss))) < 1e-12
            assert mixture <= min(loss) + np.log(2) + 1e-12


def test_microgrid_clamped_plateau_initialization_and_recommendations(monkeypatch):
    report, scales = runner.report, []
    def capture(a, model, var, event):
        if a.n.sum() <= 18 and a.n.sum() % 3 == 0:
            v = var.shared.predict(a.u, np.arange(len(a.n)))[:, 2]
            expected = max(a.ybar[:, 2].std(), np.sqrt(np.maximum(v, 1e-12).mean() + 1e-10))
            assert model.scale[2] == pytest.approx(expected, rel=1e-12, abs=1e-15)
            scales.append(model.scale[2])
        return report(a, model, var, event)
    monkeypatch.setattr(runner, "report", capture)
    out = runner.run_single_experiment("Microgrid-BESS-24", 500, "SCAP-A", 100, n_oos=100)
    actions = out["actions"]
    assert_allclose(np.array(actions[0]["y"])[:, 2], [3.10]*3, atol=1e-14, rtol=0)
    assert actions[1]["step"] == 3 and actions[1]["feature"][1] == 6.
    assert all(abs(a["feature"][1]) <= 6. for a in actions)
    assert len(scales) == 6 and scales[0] < 2e-5 and min(scales[1:]) > .01
    assert out["total_evals"] == 500 and len(out["recommended_x"]) >= 1
    assert out["hv"] > .01 and out["u_cov"] > 0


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


def test_integrated_two_call_continuation(monkeypatch):
    opt = tiny_plan()
    seen = []
    original = opt.kg
    def record(plan, normals, baseline):
        seen.append((plan, normals.copy()))
        return original(plan, normals, baseline)
    monkeypatch.setattr(opt, "kg", record)
    for plan in ([3], [0, 1], [4, 0, 5], [1, 5, 0, 3], [2, 0, 1, 4], [0, 4, 0]):
        seen.clear()
        saved = plan.copy()
        result, gains, flip = opt.compare(plan, np.random.default_rng(11), .15)
        calls = lambda v: sum(1 + int(i >= opt.m) for i in v)
        assert saved == plan and sorted(seen[0][0]) == sorted(plan)
        assert len(seen) == 2 and seen[0][0][0] == plan[0]
        assert seen[0][0][1 if plan[0]>=3 else 2:] == seen[1][0][2 if plan[0]>=3 else 1:]
        if plan[0] >= 3:
            legal = ([i, j]+plan[1:] for i in (0, 1) for j in range(3) if i != j)
        else:
            k = next(i for i in range(1, len(plan)) if plan[i] < 3)
            assert seen[0][0][:2] == [plan[0], plan[k]]
            legal = ([i]+plan[1:k]+plan[k+1:] for i in range(3, 6))
        assert opt.value(seen[1][0]) == pytest.approx(min(map(opt.value, legal)))
        assert_array_equal(seen[0][1], seen[1][1])
        assert seen[0][1].shape == (32, 3)
        assert result == (seen[1][0] if flip else saved)
        payoffs = []
        for (actions, draws), gain in zip(seen, gains):
            assert calls(actions) == calls(plan)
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
        assert flip == (diff.mean() > 1.645*diff.std(ddof=1)/np.sqrt(32)+1e-12)
    monkeypatch.setattr(opt, "kg", lambda *args: np.full(32, -.02))
    chosen, gains, flip = opt.compare([3], np.random.default_rng(8), .1)
    assert not flip and chosen == [3] and gains == [-.02, -.02]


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
        pair = [[0., 0., -10-spread], [0., 0., -10+spread]]
        a.add(x, pair, 18, is_discretionary_pair=True)
        var.fit(a, None, False, clean)
        v = var.predict(a.u, ids)
        _, row, fc = forecast()
        assert_allclose(10/np.sqrt(v[0, 2]), 10.134234 if spread == .5 else 3.248931, atol=1e-6)
        shared = max(1e-12, var.shared.predict(a.u, ids)[0, 2])
        assert_array_equal(row[0], [1., np.clip(10/max(np.sqrt(shared + .2**2), 1e-6), -6., 6.)])
        e.observe(row[0], fc[0], False)
        for arc in (a, clean):
            arc.add(x, [[0., 0., -10.]], 20)
        var.fit(a, None, False, clean)
        p_other, *_ = e.predict(a.u[1:], ids[1:], -np.linspace(1., 3., 5), np.full(5, .2), var, a)
        assert abs(e.mix_loss - (np.log(2) - np.logaddexp(*-e.loss))) <= 1e-12
        assert e.mix_loss <= e.loss.min() + np.log(2) + 1e-12
        return v[0, 2], v[1:], p_other, row, fc, e.beta, e.cov, e.loss, e.mix_loss
    low, high = replay(.5), replay(9.)
    assert low[0] != high[0]
    for x, y in zip(low[1:], high[1:]):
        assert_array_equal(x, y)


def test_no_cross_site_var_production_mean_and_event(monkeypatch):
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
        return runner.optimize(runner.BlackBoxProblem(p), 46, "SCAP-A-NoCrossSiteVar", 100)
    low, high = replay(.5), replay(9.)
    assert low["actions"][18]["cost"] == 2 and low["actions"][19]["cost"] == 1
    assert low["actions"][18]["y"] != high["actions"][18]["y"]
    for u, v in zip(low["actions"][19:], high["actions"][19:]):
        assert u["feature"] == v["feature"] and u["forecast"] == v["forecast"]
    for (_, left), (_, right) in zip(low["report_inputs"][31:], high["report_inputs"][31:]):
        assert_array_equal(left[1:], right[1:])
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
def test_matern_anchors_and_smooth_nuisance_projection(route, monkeypatch):
    a, var = unit_triplicates(route)
    ch = var.channels[2]
    x = a.u[:, :4]
    t = np.sqrt(5.)*np.linalg.norm(x[:, None, :]-variance.ANCHORS, axis=2)
    psi = np.column_stack([x, (1+t+t*t/3)*np.exp(-t)])
    assert_allclose(ch.smooth(a.u), psi, rtol=1e-13)
    if route == "C":
        assert_allclose(ch.design(a.u)[:, 1:].mean(0), 0., atol=1e-14)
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


@pytest.mark.parametrize("route,spread,margin,reference", [
    ("B", 1.04114, 2.70, .825663), ("C", .81619, 2.34, .798529)])
def test_steep_lognormal_boundary_against_quad(route, spread, margin, reference):
    a, var = unit_triplicates(route)
    query = np.ones((1, a.prob.dim))
    ch = var.channels[2]
    X = ch.design(query)
    assert_allclose(X @ ch.theta, 0., atol=1e-12)
    fitted = np.sqrt((X @ ch.cov @ X.T).item())
    # Check the new Matérn fit and the exact pre-repair audit dispersion separately.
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
    result, gains, flip = opt.compare(plan, np.random.default_rng(11), .15)
    assert plan == result == saved and not flip and not gains


def test_unflipped_kg_preserves_literal_funded_sequence():
    opt = tiny_plan()
    plan, _ = opt.greedy(4)
    chosen, gains, flip = opt.compare(plan, np.random.default_rng(6), .15)
    assert len(gains) == 2 and not flip
    assert chosen == plan == [0, 4, 2]


def test_funded_opening_precedes_paid_pair():
    opt = Plan(np.array([[0., .98], [.5, 0.]]), np.array([False, True]), np.array([-10., 0.]),
               np.ones(2), 1e-6*np.eye(2), .5*np.eye(2), np.full(2, ndtri(.95)/2),
               np.random.default_rng(11))
    assert opt.greedy(3)[0] == [0, 3]


def test_kg_paired_standard_error_retains_unresolved_and_flips_resolved():
    opt = tiny_plan()
    plan, _ = opt.greedy(2)
    assert plan == [0, 1]
    for seed, flip_expected in ((11, False), (8, False), (0, True)):
        z = np.random.default_rng(seed).standard_normal((32, 3))
        diffs = opt.kg([3], z, .15)-opt.kg(plan, z, .15)
        if seed == 11:
            assert_allclose([diffs[:24].mean(), diffs[:24].std(ddof=1)/np.sqrt(24)],
                            [.016574, .015812], atol=5e-7)
        else:
            assert diffs.mean() > 0
        expected = diffs.mean() > 1.645*diffs.std(ddof=1)/np.sqrt(32)+1e-12
        chosen, gains, flip = opt.compare(plan, np.random.default_rng(seed), .15)
        assert gains[1]-gains[0] == pytest.approx(diffs.mean())
        assert flip == expected == flip_expected
        assert chosen == ([3] if flip else plan)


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
    f, prob = np.array([[.5, .5]]), np.array([.9])
    snap = (f, prob, solve_coverage_all_deletions(f, prob))
    pool = np.repeat(np.array([0, 25, 75, 100])[:, None], p.dim, axis=1)
    monkeypatch.setattr(acquisition, "proposals", lambda *_: pool)
    def select(scale):
        p.hv_ref = (1., scale)
        def cov(U, o):
            return np.diag((U[:, 0] == o)*([1., .64*scale**2][o]))
        def predict(U, ids=None):
            return np.zeros((len(U), 3)), np.tile([1., scale, 1.], (len(U), 1))
        model = SimpleNamespace(screen=predict, predict=predict, cov=cov)
        var = SimpleNamespace(axes=[], predict=lambda U, ids=None: predict(U)[1]**2)
        var.shared = var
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
    def record(self, H, retained=(), openings_only=False, repeats_only=False):
        calls.append((H, openings_only, repeats_only))
        return greedy(self, H, retained, openings_only, repeats_only)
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
    f, prob = np.array([[.1, .1], [.5, .5]]), np.array([.99, .90])
    sol = solve_coverage_all_deletions(f, prob)
    assert_array_equal(sol.indices, [0])
    pool = np.repeat(np.array([20, 40, 60, 80])[:, None], p.dim, axis=1)
    monkeypatch.setattr(acquisition, "proposals", lambda *_: pool)
    def predict(U, ids=None):
        mu = np.zeros((len(U), 3))
        mu[:, 2] = p.tau_e - ndtri(1-p.alpha) - 10*(U[:, 0] == 0)
        return mu, np.ones_like(mu)
    model = SimpleNamespace(screen=predict, predict=predict, cov=lambda U, o: .1*np.eye(len(U)))
    var = SimpleNamespace(axes=[], local_only=False, log_cov=lambda U, ids: np.eye(len(U)),
                          predict=lambda U, ids=None: np.ones((len(U), 3)))
    var.shared = var
    greedy, recorded = Plan.greedy, []
    def capture(opt, H, **kwargs):
        assert kwargs == {"repeats_only": True}
        plan, gap = greedy(opt, H, **kwargs)
        recorded.append((opt, plan, gap))
        return plan, gap
    monkeypatch.setattr(Plan, "greedy", capture)
    policy = acquisition.Policy(np.random.default_rng(100), fixed_stage=True)
    x, cost, diag = policy.choose(a, model, var, (f, prob, sol), 2, final_stage=True)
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


def test_n800_single_thread_runtime():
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
    print("N=800 end-to-end median, worst, combined wall seconds", np.median(times), max(times), elapsed)
    assert elapsed < 200.
