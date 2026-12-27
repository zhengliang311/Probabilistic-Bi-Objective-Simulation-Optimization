"""Reproducible numerical witnesses and end-to-end checks on local inputs."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import math
from time import perf_counter
from types import SimpleNamespace
import warnings

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import minimize_scalar
from scipy.special import ndtr, ndtri, log_ndtr
from scipy.stats import norm
from threadpoolctl import threadpool_limits

from s_hetmoo_v3.fh_chv_kg import realized_utility
from s_hetmoo_v7_2 import allocation_v7_2 as a, surrogate_v7_2 as gp
from s_hetmoo_v7_2 import optimizer_v7_2 as opt, runner_v7_2 as worker
from cluster.fh_hetkg_v7_2_dev_20261227 import analyze_v7_2_dev_on_hpc as analysis


ZA = ndtri(.05)
EMPTY = np.empty((0, 2))
PRIOR = np.array([.6, .4])
EMIT = np.array([[.4, .3, .2, .1], [.05, .15, .3, .5]])
REPORTS = np.array([[0., 1.], [0., -3.]])


@pytest.fixture(autouse=True, scope="module")
def one_thread():
    with threadpool_limits(limits=1, user_api="blas"):
        yield


@pytest.mark.parametrize("b,k", [(-.23, .73), (0., 0.), (1.1, -.87)])
def test_normalization_compression_and_jacobian(b, k):
    tau, mu, h = .11, -.37, -.6
    eta = gp.link(h)
    sigma = np.exp(.5*eta)
    z = (mu-tau)/sigma
    g = gp.crossing_g(z, b, k, ZA)
    assert (g <= ZA) == (z+b <= ZA)

    def logpdf(y):
        return gp.tilt_likelihood(1, y, 0., int(y > tau), mu, eta, tau, g)

    m1, m2 = [quad(lambda x: math.exp(logpdf(x)), l, r, epsabs=1e-13)[0]
              for l, r in ((-np.inf, tau), (tau, np.inf))]
    assert abs(m1+m2-1.) < 1e-12 and abs(m2-ndtr(g)) < 1e-12
    y = np.array([-1.6, -.3, .01, tau, .5, 1.7])
    raw = sum(norm.logpdf(t, mu, sigma) + (log_ndtr(g)-log_ndtr(z) if t > tau
              else log_ndtr(-g)-log_ndtr(-z)) for t in y)
    actual = gp.tilt_likelihood(len(y), y.mean(), y.var()*len(y), sum(y > tau), mu, eta, tau, g)
    assert abs(actual-raw) < 1e-13
    cost, grad = gp.tilt_prior(b, k)
    assert abs(cost-.5*((b*np.exp(k/2)/.75)**2+(k/.60)**2-k)) < 1e-14
    point = np.array([b, k])
    diff = [(gp.tilt_prior(*(point+d))[0]-gp.tilt_prior(*(point-d))[0])/2e-6
            for d in 1e-6*np.eye(2)]
    np.testing.assert_allclose(grad, diff, atol=1e-6, rtol=0.)


def _admit(mean, factor, diag=None):
    m, h, b, k = mean
    V = factor @ factor.T
    lp, lq = gp._admission(np.array([m]), np.array([h]), V[None], (b, k), 0., ZA, 1., diag)
    assert abs(np.exp(lp[0])+np.exp(lq[0])-1.) < 1e-13
    return np.exp(lp[0])


@pytest.mark.parametrize("m,h,b,x,y,s,t,r", [
    (-2., -.31, .21, .11, -.13, .42, .65, .24),
    (-.8, -.5, -.31, .85, -.45, .07, .84, .06),
    (-2.1, -.6, .05, -.08, .03, .025, 1.6, .01),
    (-1.5, -.2, .14, 0., 0., .31, 0., .12),
    (-1.5, -.2, .14, .21, .1, .0, .7, .12),
])
def test_scalar_admission_against_nested_normal_integrals(m, h, b, x, y, s, t, r):
    # Independent construction: h and b innovations integrated numerically,
    # location innovation integrated conditionally. The second direction
    # in the conditional plane is chosen to keep the inner integral smooth.
    F = np.array([[x, s, 0., 0.], [t, 0., 0., 0.], [y, 0., r, 0.], [.2, .1, -.4, .3]])

    def density(q):
        return math.exp(-.5*q*q)/math.sqrt(2*math.pi)

    def outer(q):
        u = math.sqrt((1+1e-4*math.exp(h+t*q))/(1e-6+math.exp(h+t*q)))
        gap = ZA-(m+x*q)*u-b-y*q
        large, small = max(s*u, r), min(s*u, r)
        inner = quad(lambda w: density(w)*ndtr((gap-small*w)/large),
                     -9., 9., epsabs=1e-11, epsrel=1e-11)[0]
        return density(q)*inner

    truth = quad(outer, -9., 9., epsabs=1e-10, epsrel=1e-10)[0]
    got = _admit((m, h, b, 2.8), F)
    assert abs(got-truth) < 2e-8
    assert abs(got-_admit((m, h, b, -4.), F)) < 1e-14


def test_singular_crossing_threshold_and_outward_fallback():
    F = np.zeros((4, 4))
    assert _admit((0., 0., ZA, .7), F) == 1.
    assert _admit((0., 0., np.nextafter(ZA, np.inf), .7), F) == 0.
    F[1, 0], F[2, 0] = .5, 1.
    for target in (.74, .76, .75-1e-8, .75+1e-8):
        b = ZA-ndtri(target)
        assert abs(_admit((0., -.2, b, .5), F)-target) < 1e-9
        lo, hi = gp._interval_admission(0., -.2, b, .5, 0., 1., [0.], [0.], 0., ZA)
        assert lo <= target <= hi and (lo >= .75 or hi < .75)
    lo, hi = gp._interval_admission(0., -.2, ZA-ndtri(.75), .5, 0., 1., [0.], [0.], 0., ZA,
                                    max_panels=12)
    assert lo < .75 <= hi
    diag = SimpleNamespace(beta=.25, admission_unresolved_count=0, admission_interval_count=0)
    p = _admit((0., -.2, ZA-ndtri(.75), .5), F, diag)
    assert abs(p-.75) < 1e-13 and diag.admission_interval_count == 1
    assert diag.admission_unresolved_count == 1


def test_gaussian_reduction_deterministic_and_random_scale():
    V = np.array([[[.2, .04], [.04, .31]], [[.2, 0.], [0., 0.]]])
    m, h = np.array([-1.8, -.6]), np.array([.1, -1.1])
    p = gp._admission(m, h, V, (0., 0.), 0., ZA, 0.)
    t = gp._admission(m, h, np.pad(V, ((0, 0), (0, 2), (0, 2))), (0., 0.), 0., ZA, 1.)
    np.testing.assert_allclose(np.exp(p), np.exp(t), rtol=0., atol=1e-14)
    assert abs(np.exp(p[0][1])-ndtr((ZA*np.exp(.5*gp.link(h[1]))-m[1])/np.sqrt(.2))) < 1e-14


def test_deterministic_scale_cancelling_margin_matches_atoms():
    u = 1.125
    h = np.log((1.-1e-6*u*u)/(u*u-1e-4))
    loading = np.array([1., 0., -u, 0.])
    V = np.outer(loading, loading)[None]
    lp, lq = gp._admission(np.array([0.]), np.array([h]), V, (ZA, 0.), 0., ZA, 1.)
    assert np.exp(lp[0]) == 1. and lq[0] == -np.inf
    aux = np.zeros((1, 12))
    aux[0, [1, 2, 6, 9, 10]] = h, ZA, ZA, lp[0], lq[0]
    atoms = a._endpoint_atoms(V, aux)
    assert not np.isfinite(atoms.log_weights[~atoms.feasible]).any()
    assert np.exp(atoms.log_weights[atoms.feasible]).sum() == pytest.approx(1.)


def test_predictable_weights_telescoping_and_future_perturbation():
    def score(bits):
        agg = gp.ExpertWeights()
        loss = np.zeros(3)
        history = []
        for i, bit in enumerate(bits):
            q = np.array([.1+.7*bits[:i].sum()/(1+i), .9-.6*bits[:i].sum()/(1+i)])
            f = np.log(np.stack((1-q, q), 1))
            history.append(np.r_[agg.log_weights, f[:, 1]])
            loss[2] -= np.logaddexp.reduce(agg.log_weights+f[:, bit])
            loss[:2] -= f[:, bit]
            agg.observe(f, int(bit))
            np.testing.assert_allclose(agg.losses, loss, atol=1e-12, rtol=0.)
            assert abs(loss[2]+np.logaddexp(*(-loss[:2]))-np.log(2)) < 1e-12
            assert loss[2] <= min(loss[:2])+np.log(2)+1e-12
        return np.array(history)

    seq = np.random.default_rng(101).integers(2, size=100)
    altered = seq.copy()
    altered[51:] = 1-altered[51:]
    np.testing.assert_array_equal(score(seq)[:52], score(altered)[:52])


def test_incremental_fitc_update_downdate_and_rebuild():
    rng = np.random.default_rng(102)
    B, d = rng.normal(size=(22, 7)), rng.uniform(0, .3, 22)
    prec, rhs = rng.uniform(2., 3., 22), rng.normal(size=22)
    sites = gp.Sites(B, d, prec, rhs)
    for i in rng.integers(0, 22, 80):
        dp, dy = rng.uniform(-.1, 1.), rng.normal()
        assert sites.append(i, dp, dy)
        prec[i] += dp
        rhs[i] += dy
        L, coef = gp.factor(B, prec/(1+d*prec), rhs/(1+d*prec))
        np.testing.assert_allclose(sites.L, L, rtol=0., atol=1e-11)
        np.testing.assert_allclose(sites.coef, coef, rtol=0., atol=1e-11)
    tiny = gp.Sites(np.eye(2), np.zeros(2), np.ones(2), np.zeros(2))
    prev = tiny.L.copy()
    assert not tiny.append(0, -3., 1.)
    assert tiny.needs_rebuild
    np.testing.assert_array_equal(tiny.L, prev)


def test_overflow_free_safe_quantile():
    x = SimpleNamespace(mu=np.array([[-38.4, 38.4]]), sd=np.ones((1, 2)),
                        log_safe=np.zeros((1, 2)), log_weights=np.log([[.5, .5]]))
    with warnings.catch_warnings(), np.errstate(over="raise", divide="raise", invalid="raise"):
        warnings.simplefilter("error")
        ans = a._safe_quantile(x, np.array([[110.]]), 1/3)[0, 0]
    assert abs(ans-(-37.96927270070454)) < 1e-10
    assert abs(.5*ndtr(ans+38.4)-1/3) < 1e-11


def _experiment(h, jobs):
    rng = np.random.default_rng(104)
    return a.count_tables(a.COUNT_GRIDS[h], np.log(rng.dirichlet(np.ones(12), jobs)),
                          np.log(rng.dirichlet(np.ones(4), (jobs, 12))), rng.random((jobs, 12)) < .7,
                          rng.random((jobs, 12, 2)), EMPTY, np.full(jobs, -1), np.arange(jobs)%2 == 0)


def test_physical_report_utility_feasible_subset_and_self_deletion():
    f = np.array([[.15, .5], [.5, .18], [.6, .5], [.15, .5], [1., 0.], [-.2, 1.1]])
    for n in range(1, len(f)+1):
        mask = np.array(list(product([False, True], repeat=n)))
        F = np.broadcast_to(f[:n], (*mask.shape, 2))
        got = a.report_utility(F, mask)
        want = [realized_utility(f[:n], row) for row in mask]
        np.testing.assert_allclose(got, want, atol=2e-15, rtol=0.)
    assert a.report_utility(np.array([[1., 0.], [0., 1.]]), np.array([True, True])) == 0.
    neg = np.array([[-.1, .3], [.2, .1]])
    for mask in ([False, False], [False, True], [True, False], [True, True]):
        np.testing.assert_allclose(a.report_utility(neg, mask), realized_utility(neg, mask), atol=2e-15, rtol=0.)
    np.testing.assert_allclose(a.report_utility(neg[:1], [False]), -2.31, atol=2e-15, rtol=0.)


def _reports(h, U=REPORTS, avail=(True, True), P=EMIT):
    return a.report_tables(a.COUNT_GRIDS[h], PRIOR, P[None], U[None], np.array([avail]))


def test_canonical_dominated_insertion_and_tiny_switch():
    pair = np.array([[.2, .3], [.8, .9]])
    base = a.report_utility(pair[:1], [True])
    for feasible in (False, True):
        added = a.report_utility(pair, [True, feasible])
        assert base == added
        t = a.report_tables(a.COUNT_GRIDS[2], np.full(32, 1/32), np.full((1, 32, 4), .25),
                            np.tile([base, added], (1, 32, 1)), [[True, False]])
        assert (t.G[0, 1:] == 0.).all()
        plan = a.stopping_plan(t, 2, pricing="rate")
        assert plan.rate == 0. and plan.log_Q == -np.inf
    # A dominated site exposed by deleting its only dominator still matters.
    assert a.report_utility(pair, [False, False]) > a.report_utility(pair[:1], [False])
    assert a.report_utility(pair[[0, 0]], [False, False]) == 0.
    # Perfectly informative symbols separate two nearly coincident reports.
    eps = 2.**-48
    U = np.array([[.5, .5+eps], [.5, .5-eps]])
    t = _reports(2, U, P=np.eye(4)[:2])
    assert 0. < a.stopping_plan(t, 2, pricing="rate").rate < 1e-14


def test_canonical_front_and_penalty_order():
    x = np.linspace(.01, .94, 13)
    points = np.column_stack((x, (1.-x)**2))
    ok = np.arange(len(x)) % 3 == 0
    base = a.report_utility(points, ok)
    np.testing.assert_allclose(base, realized_utility(points, ok), atol=2e-15, rtol=0.)
    order = np.random.default_rng(100).permutation(len(x))
    assert a.report_utility(points[order], ok[order]) == base
    # Move all useful strips across reduction boundaries without changing them.
    more = np.repeat([[.98, .99]], 11, axis=0)
    assert a.report_utility(np.vstack((points, more)), np.r_[ok, np.ones(11, bool)]) == base


def test_rare_strict_advantage_of_a_universally_optimal_paid_report():
    # The rare scenario is almost excluded at one node and can return later.
    U = np.array([[.3, .3], [.3, .300001]])
    bins = np.array([[.5, .5, 0., 0.], [1e-12, 1.-1e-12, 0., 0.]])
    t = _reports(8, U, P=bins)
    assert not t.switch_gains.any() and a.stopping_plan(t, 8, pricing="rate").rate == 0.


def test_reward_only_subnormal_never_switch():
    lp = np.log([[[.4, .3, .3, 1.], [.05, .15, .8, 1.]]])
    lp[:, :, 3] = -790.
    t = a.report_tables(a.COUNT_GRIDS[3], PRIOR, None, np.array([[[0., .7], [0., .2]]]),
                        [[True, True]], log_emissions=lp)
    assert not t.G.any() and t.P[0, 0, 3] == 0. and np.isfinite(t.log_P[0, 0, 3])
    plan = a.stopping_plan(t, 3, pricing="integer")
    assert plan.Q_value == 0. and plan.log_Q == -np.inf


def test_zero_illusion_positive_switch_and_unpaid_insertion():
    tab = _reports(8, np.array([[0., .7], [0., .05]]))
    assert (tab.G == 0.).all()
    sol = a.solve_rate_stopping(tab.grid, tab.P, tab.L, immediate=tab.switch_gains.sum(2), gains=tab.G)
    assert sol.rate == 0. and sol.explore
    sd = a._sd(np.array([[.02, 0.]]), np.array([[.02, 0.]]), [1])
    proxy = a._area(np.array([[.99, 0.]]), sd, EMPTY)[0, 0]-.01
    assert abs(proxy-.03509353) < 5e-9
    assert _reports(2).G[0, 1] > 0.
    fresh = _reports(2, np.array([[0., .7], [0., .05]]), (True, False))
    assert fresh.L0[0] == fresh.L[0, 0] == 0.
    assert abs(fresh.G[0, 1]-.44) < 1e-14


def _enumerate(grid, P, V):
    # All 2^(4+10) masks at depth 3, including unreachable histories.
    cols = np.arange(1, grid.layers[-1][0])
    choices = (np.arange(1 << len(cols))[:, None] >> np.arange(len(cols))) & 1
    w = np.broadcast_to(V, (len(choices), len(V))).copy()
    d = np.zeros_like(w)
    for n in reversed(cols):
        ix = grid.CHILD[n]
        w[:, n] = np.where(choices[:, n-1], w[:, ix] @ P[n], V[n])
        d[:, n] = np.where(choices[:, n-1], 1+d[:, ix] @ P[n], 0.)
    children = grid.CHILD[0]
    return np.max((w[:, children] @ P[0]-V[0])/(1+d[:, children] @ P[0]))


@pytest.mark.parametrize("h", [2, 3])
def test_fractional_snell_exhaustive_and_dual(h):
    tab = _reports(h)
    sol = a.solve_rate_stopping(tab.grid, tab.P, tab.L)
    oracle = _enumerate(tab.grid, tab.P[0], tab.L[0])
    assert abs(sol.rate-oracle) < 1e-13 and abs(sol.residual) <= 1e-12
    assert 1 <= sol.duration <= h and sol.rate >= sol.fixed_rate-1e-14
    if h == 2:
        assert abs(sol.rate-.21774193548387094) < 1e-14
        assert abs(sol.fixed_rate-.18) < 1e-14
    assert a.verify_rate_lp(tab.grid, tab.P, tab.L, sol.rate)
    assert not a.verify_rate_lp(tab.grid, tab.P, tab.L, sol.rate-.001)


def test_uninformative_observations_and_stop_on_tie():
    tab = _reports(3, P=np.full((2, 4), .25))
    sol = a.solve_rate_stopping(tab.grid, tab.P, tab.L)
    assert sol.rate == sol.fixed_rate == 0.
    assert sol.stop_mask[1:].all()
    V = np.tile(tab.grid.t, (2, 1))*.25
    sol = a.solve_rate_stopping(tab.grid, np.repeat(tab.P, 2, axis=0), V, site_keys=[(4,), (1,)])
    assert sol.rate == .25 and sol.duration == 1. and sol.job == 1
    assert sol.stop_mask[1:].all()


def test_zero_symbol_ordered_paths_and_log_domain():
    grid = a.COUNT_GRIDS[4]
    prob = np.array([[.2, .8, 0., 0.], [.65, .35, 0., 0.]])
    tab = _reports(4, P=prob)
    for path in product(range(2), repeat=4):
        weights = PRIOR.copy()
        state = 0
        for symbol in path:
            np.testing.assert_allclose(tab.P[0, state], weights @ prob, atol=1e-15, rtol=0.)
            weights *= prob[:, symbol]
            weights /= weights.sum()
            state = grid.CHILD[state, symbol]
        assert abs(tab.L[0, state]-max(weights @ REPORTS)) < 1e-14
    assert np.isfinite(tab.P).all() and np.isfinite(tab.L).all()
    tiny = np.array([[1., 1.e-240, 0., 0.], [1., 2.e-240, 0., 0.]])
    tab = _reports(4, P=tiny)
    node = np.flatnonzero(grid.N[:, 1] == 4)[0]
    assert abs(tab.P[0, node, 1]/1e-240-(.6+2*.4*16)/(.6+.4*16)) < 1e-12


@pytest.mark.parametrize("rho", [-.95, -.33, 0., .77, .95])
def test_copula_masses_limits_and_marginals(rho):
    x, y = np.meshgrid([0., .2, .5, .999, 1.], [0., .07, .5, .8, 1.])
    z = a.copula_bins(x, y, rho)
    assert np.isfinite(z).all() and (z >= 0.).all()
    np.testing.assert_allclose(z.sum(-1), 1., atol=2e-15, rtol=0.)
    np.testing.assert_allclose(z[..., 0]+z[..., 1], x, rtol=0., atol=2e-15)
    np.testing.assert_allclose(z[..., 0]+z[..., 2], y, rtol=0., atol=2e-15)
    assert abs(z[2, 2, 0]-(.25+np.arcsin(rho)/(2*np.pi))) < 2e-12


def test_first_draw_copula_history_is_predictable():
    x, y = np.array([[.7, .35]]), np.array([[.32, .65]])

    def path(bits, fitted=True):
        c = a.CopulaHistory(fitted=fitted)
        estimates = []
        for symbol in bits:
            estimates.append((c.rho, c.logscore_gain))
            c.update((x, y, PRIOR), 0, symbol)
        return np.array(estimates)

    seq = [0, 3]*8+[1, 2]*2
    one = path(seq)
    two = path(seq[:15]+[2, 1]*3)
    np.testing.assert_array_equal(one[:16], two[:16])
    assert one[0, 0] == 0. and 0 < one[15, 0] <= .95
    assert (path(seq, False) == 0.).all()


def test_incremental_copula_against_full_first_draw_likelihood():
    rng = np.random.default_rng(514)
    p, q = rng.uniform(.05, .95, (2, 720, 32))
    obs = rng.integers(0, 4, 720)
    w = np.full(32, 1/32)
    fit = a.CopulaHistory()
    start = perf_counter()
    for i, symbol in enumerate(obs):
        fit.update((p, q, w), i, symbol)
    elapsed = perf_counter()-start
    assert len(fit.history) == 720 and elapsed < 2.
    x = ndtri(np.where(obs[:, None] < 2, p, 1.-p))
    y = ndtri(np.where(obs[:, None] % 2 == 0, q, 1.-q))
    sign = np.where(np.isin(obs, [0, 3]), 1., -1.)[:, None]

    def nll(rho):
        return -np.log(a.bvnorm_cdf(x, y, sign*rho) @ w).sum()

    optimum = minimize_scalar(nll, bounds=(-.95, .95), method="bounded")
    assert optimum.success and abs(fit.rho-optimum.x) < 1e-3
    assert abs(nll(fit.rho)-optimum.fun) < 1e-4
    for k in (0, 19, 38):
        assert abs(fit.cum_ll[k]+nll(fit.rho_grid[k])) < 1e-10


def test_second_coordinate_sign_conditional_positive_parts():
    g = np.array([-2., -.1, 0., .2, 1.2])
    for v, noise in ((.3, .2), (1., 0.), (0., 1.), (0., 0.)):
        for t in (1, 2, 8):
            s = math.sqrt(t*v*v/(noise+t*v)) if v else 0.
            first = v/math.sqrt(v+noise) if v else 0.
            sd = np.full_like(g, s)
            signed = a.sign_parts(g, sd, first)
            np.testing.assert_allclose(signed.mean(0), a._positive_part(g, sd), atol=1e-13, rtol=0.)
            if v == 0.:
                np.testing.assert_allclose(signed, np.tile(np.maximum(g, 0.), (2, 1)), atol=1e-15)
            elif first == s:
                assert (signed[1, g <= 0.] == 0.).all()
            else:
                rho = first/s
                val = quad(lambda z: 2*(.2-s*z)*norm.pdf(z)*ndtr(rho*z/math.sqrt(1-rho**2)),
                           -10, .2/s)[0]
                assert abs(signed[1, 3]-val) < 1e-12
    np.testing.assert_allclose(a.sign_parts(g, 1., 0.)[0], a.sign_parts(g, 1., 0.)[1],
                               rtol=0., atol=1e-14)


def test_per_row_martingale_and_flat_opening():
    t = _experiment(3, 2)
    g = t.grid
    t.P[:] = [.07, .48, .2, .25]
    t.log_P = np.log(t.P)
    t.pi[:] = .83
    t.pi[0, g.layers[2]] += 2e-16
    t.pi[1, g.layers[2]] += 1.35e-13
    t.row_errors = np.array([2.22e-16, 1.35e-13])
    t.martingale_error = t.row_errors.max()
    t.L = (t.pi-.75)*4.
    t.L0[:] = 0.
    t.log_L = np.log(t.L)
    t.log_shift = 0.
    levels = np.ones((2, 4))
    t.detail = (None, None, None, None, t.L, None, levels)
    t.log_area = np.zeros_like(levels)
    t.log_step_area = np.full((2, 3), -np.inf)
    t.G, t.log_G = a._forward(g, t.P, t.L, t.L0, t.log_P, t.log_L,
                              flat=np.ones(2, bool), pi=t.pi)
    assert np.all(t.G[0, 1:] == t.G[0, 1]) and np.all(t.log_G[0, 1:] == t.log_G[0, 1])
    local, steps, _ = a._local_increments(t)
    assert not local[0].any() and not steps[0].any() and local[1].any()
    zero = np.zeros((2, 4))
    stop = a.stopping_values(t, 3, zero, zero)[2]
    assert stop[0, 1:].all()


def test_exact_commit_deletion_order_identical_jobs():
    t = _experiment(1, 5)
    t.L0[:] = 0.
    t.G[:, 1] = [.6, .1, .2, .6, .4]
    t.log_G = a._log(t.G)
    t.keys = ((7,), (3,), (8,), (1,), (4,))
    plan = a.stopping_plan(t, 5, "commit", pricing="commit")
    assert plan.job == 3 and (plan.blocks == 1).all()
    t.G[0, 1] = np.nextafter(.6, 1.)
    t.log_G = a._log(t.G)
    assert a.stopping_plan(t, 5, "commit", pricing="commit").job == 0


class SmallLattice:
    dim = 3
    tau_e, alpha = 0., .05
    x_lower, x_upper = np.zeros(3, int), np.full(3, 12)
    hv_ref = np.ones(2)

    @staticmethod
    def normalize(x):
        return np.asarray(x)/12.

    @staticmethod
    def denormalize_to_int(u):
        return np.rint(12*u).astype(int)

    def simulate(self, x, rng):
        u, v, w = self.normalize(x)
        return np.array([.2+.5*u, .7-.4*u+.04*rng.normal(), .15*v-.3+.18*rng.normal()+.04*w])


@pytest.fixture(scope="module")
def lattice_run():
    cfg = opt.FHHetKGConfig(total_budget=36, n_candidates=32, record_trace=True)
    return opt.FHHetKGOptimizer(SmallLattice(), cfg).run(100)


def test_shared_index_pair_marginals_and_atom_martingale(lattice_run):
    tail = lattice_run.tail_model
    pi, _, V, aux, _ = tail.predict_chance()
    w = np.exp(tail.experts.log_weights)
    p = np.exp(aux[:, [21, 33]])
    np.testing.assert_allclose(pi, p @ w, atol=1e-14, rtol=0.)
    ids = np.arange(min(len(pi), 6))
    both = np.zeros((len(ids), len(ids)))
    for j, model in enumerate(tail.endpoints):
        z = -ndtri(p[ids, j])
        both += w[j]*a.bvnorm_cdf(z[:, None], z[None, :], tail.correlation(ids, model))
    np.fill_diagonal(both, 1-pi[ids])
    np.testing.assert_allclose(tail.pair_failure(ids), both, atol=1e-12, rtol=0.)
    atoms = a.constraint_atoms(V[ids], aux[ids])
    weights = np.exp(atoms.log_weights)
    np.testing.assert_allclose(weights.sum(1), 1., atol=1e-14, rtol=0.)
    np.testing.assert_allclose((weights*atoms.feasible).sum(1), pi[ids], atol=1e-14, rtol=0.)
    np.testing.assert_allclose(weights[:, :weights.shape[1]//2].sum(1), w[0], atol=1e-14, rtol=0.)
    tau = aux[ids, 5:6]
    cb = a._bin_logs(atoms, tau, a._safe_quantile(atoms, tau, 2/3), a._safe_quantile(atoms, tau, 1/3))
    np.testing.assert_allclose(np.exp(cb).sum(2), 1., atol=1e-13, rtol=0.)
    g = a.COUNT_GRIDS[8]
    m, P, _ = a._posterior(g, atoms.log_weights, cb, atoms.feasible[..., None])
    n = g.layers[-1][0]
    nxt = np.sum(P[:, :n]*m[:, g.CHILD[:n], 0], axis=-1)
    assert np.max(abs(nxt-m[:, :n, 0])) <= 1e-13


@pytest.mark.parametrize("L", [32, 64, 128])
def test_coupled_scenario_mass_repeated_site_and_emissions(lattice_run, L):
    p = SmallLattice()
    models = lattice_run.models
    X = np.array([lattice_run.extra["init_coords"][0], [4, 1, 7], [4, 1, 7]])
    s = gp.coupled_scenarios(models, p.normalize(X), p.hv_ref, L)
    np.testing.assert_allclose([s.weights.sum(), s.weights[s.tilted].sum()],
                               [1., models[2].lambda_t], atol=1e-14, rtol=0.)
    assert s.f.shape == (L, 3, 2)
    assert np.ptp(s.f[:, 0, 0]) == 0.
    for q in (s.f, s.mu, s.sd, s.b, s.kappa, s.feasible, s.log_event):
        np.testing.assert_array_equal(q[:, 1], q[:, 2])
    assert not s.b[~s.tilted].any() and not s.kappa[~s.tilted].any()
    z = (s.mu-models[2].threshold)/s.sd
    np.testing.assert_array_equal(s.feasible, z+s.b <= ZA)
    obs = a.ConstraintAtoms(np.broadcast_to(np.log(s.weights), (3, L)),
                            *(v.T for v in (s.feasible, s.mu, s.sd, s.b, s.kappa, s.log_event, s.log_safe)))
    tau = np.full((3, 1), models[2].threshold)
    bins = np.exp(a._bin_logs(obs, tau, tau-.5, tau-1.))
    assert (bins >= 0.).all() and np.isfinite(bins).all()
    np.testing.assert_allclose(bins.sum(2), 1., atol=1e-14, rtol=0.)


@pytest.mark.parametrize("L", [32, 64])
def test_balanced_expert_nets_and_shared_feature_covariance(lattice_run, L):
    Z, tilted, mass = gp._scenario_plan(L, 1024, .375, .625)
    assert np.array_equal(Z[tilted], Z[~tilted])
    for mask, weight in ((tilted, .625), (~tilted, .375)):
        assert mass[mask].sum() == weight
        assert np.max(np.abs(Z[mask].mean(0))) < 1e-15
    for wt in (0., 1.):
        full, labels, w = gp._scenario_plan(L, 1024, 1.-wt, wt)
        assert (labels == bool(wt)).all() and (w == 1./L).all()
        assert np.max(np.abs(full.mean(0))) < 1e-15
    # Reconstruct objective 2 jointly at distinct sites. The same feature
    # coefficients drive both locations, with separate FITC residuals.
    models = lattice_run.models
    U = np.array([[.13, .44, .71], [.16, .45, .72]])
    s = gp.coupled_scenarios(models, U, np.ones(2), L)
    wg, wt = np.exp(models[2].experts.log_weights)
    assert s.weights[~s.tilted].sum() == wg and s.weights[s.tilted].sum() == wt
    model = models[1]
    mu, _, _, _, _, _, W, rem = model.active_state.local(model._design(U))
    start = models[0].B.shape[1]+len(U)
    end = start+W.shape[1]
    joint = Z[:, start:end] @ W.T + Z[:, end:end+len(U)]*np.sqrt(rem)
    observed = (s.f[:, :, 1]-model.offset)/model.unit-mu
    np.testing.assert_allclose(np.cov(observed.T), np.cov(joint.T), rtol=1e-13, atol=1e-15)
    np.testing.assert_array_equal(s.f[s.tilted], s.f[~s.tilted])


def test_calendar_validator_scenario_audit_and_raw_stream(lattice_run):
    r = lattice_run
    e = r.extra
    cfg = opt.FHHetKGConfig(total_budget=36, n_candidates=32, record_trace=True, scenario_audit=False)
    alt = opt.FHHetKGOptimizer(SmallLattice(), cfg).run(100)
    assert alt.extra["scenario_stability"] == [] and e["scenario_stability"]
    assert alt.extra["decision_trace"] == e["decision_trace"]
    assert r.total_evals == r.n_init_evals+r.n_seq_explore+r.n_seq_replicate
    assert abs(sum(e["wall_breakdown"].values())-r.wall_time_sec) < 1e-10
    assert set(worker.TIMERS) <= e["wall_breakdown"].keys()
    assert e["support_failure_count"] == e["admission_unresolved_count"] == 0
    assert e["n_audits"] >= 1
    assert 0. <= e["expected_oos_pass_prob_mean"] <= 1.
    stream = np.random.default_rng(np.random.SeedSequence(100).spawn(3)[0])
    problem = SmallLattice()
    initial = opt._initial(problem, cfg, np.random.default_rng(np.random.SeedSequence(100).spawn(3)[1]))
    for x in initial:
        problem.simulate(x, stream)
    for episode in e["decision_trace"]:
        for draw in episode["draws"]:
            np.testing.assert_array_equal(draw["y"], problem.simulate(draw["x"], stream))
    row = dict(e, problem="lattice", budget=36, total_evals=36, total_physical_evals=36,
               n_unique_designs=r.n_unique_designs, n_replications=36-r.n_unique_designs,
               n_rec=len(r.recommended_x), recommended_x=r.recommended_x.tolist(),
               config=worker.resolved_config(cfg), extra=e)
    worker.validate_accounting(row)
    for target, field in (("per_decision", "site_id"), ("per_decision", "released"),
                          ("audit_events", "step"), ("per_decision", "committed")):
        corrupt = deepcopy(row)
        corrupt["extra"][target][0][field] += 1
        with pytest.raises(ValueError):
            worker.validate_accounting(corrupt)
    paid = e["init_coords"][0]
    later = next(j["x"] for j in e["per_decision"] if j["kind"] == "open")
    visited = {tuple(z) for z in e["init_coords"]}
    visited.update(tuple(j["x"]) for j in e["per_decision"] + e["audit_events"])
    unpaid = next(list(x) for x in product(range(13), repeat=3) if x not in visited)
    for xs in ([paid, paid], [unpaid]):
        with pytest.raises(ValueError, match="distinct sites paid"):
            worker.validate_accounting(dict(row, n_rec=len(xs), recommended_x=xs))
    for xs in ([paid, paid], [later]):
        checkpoint = dict(evals=e["n_init"], n_rec=len(xs), recommended_x=xs)
        with pytest.raises(ValueError, match="distinct sites paid"):
            worker.validate_accounting(dict(row, extra=dict(e, trace=[checkpoint])))


@pytest.mark.parametrize("traced", [False, True])
def test_oos_counts_probabilities_and_checkpoint_union(traced):
    item = dict(idx=0, item_key="microgrid-test", problem="Microgrid-BESS-24", budget=48,
                seed=100, method="FH-HetKG-R-Joint0", n_oos=1000, record_trace=traced)
    row = worker._exec_item(item)
    binding = worker.shard_binding([item], worker.V72_SOURCE_SHA256)
    designs = {tuple(x) for s in (row, *row["extra"].get("trace", ())) for x in s["recommended_x"]}
    assert row["oos_evals"] == len(designs)*item["n_oos"]
    assert row["oos_final_evals"] == row["n_rec"]*item["n_oos"] > 0
    changed = list(row["oos_viol_probs"])
    changed[0] = float(changed[0] <= .05)
    mutations = [
        dict(oos_evals=0, total_physical_evals=48), dict(oos_final_evals=0),
        dict(oos_evals=row["oos_evals"]+1000, total_physical_evals=row["total_physical_evals"]+1000),
        dict(oos_viol_probs=changed), dict(n_oos_viol=row["n_oos_viol"]+1),
        dict(oos_cvr_strict=row["oos_cvr_strict"]+.001)]
    for validate in (worker.validate_v72_record, analysis._validate_row):
        validate(deepcopy(row), item, binding)
        for fields in mutations:
            with pytest.raises(ValueError):
                validate(dict(deepcopy(row), **fields), item, binding)
    if not traced:
        # Historical comparators pass through the analyzer without a v7.2 binding.
        analysis._validate_row(deepcopy(row), item, None)
        for fields in mutations:
            with pytest.raises(ValueError):
                analysis._validate_row(dict(deepcopy(row), **fields), item, None)
    worker.validate_cvr(dict(row, oos_viol_probs=[.05]*row["n_rec"],
                             n_feas_strict=row["n_rec"], n_oos_viol=0, oos_cvr_strict=0.))


def test_exact_mean_of_seed_rates():
    rows = [dict(n_oos_viol=v, n_rec=n) for v, n in zip([0, 0, 0, 0, 1], [5, 6, 7, 8, 20])]
    assert analysis.exact_cvr(rows) == Fraction(1, 100)
    assert analysis.exact_cvr(rows) <= Fraction(1, 100) < (1-19/20)/5


def test_firewall_and_registered_configs():
    assert worker.DEV_SEEDS == opt.DEV_SEEDS == [100, 101, 102, 103, 104]
    for seed in [*range(300, 320), 99, 105, 100., "100", True]:
        for check in (worker.check_seed, opt.check_seed):
            with pytest.raises(ValueError):
                check(seed)
    assert len(opt.FH_HETKG_V72_VARIANTS) == 17
    for args in opt.FH_HETKG_V72_VARIANTS.values():
        cfg = opt.FHHetKGConfig(**args)
        assert cfg.n_candidates == 640 and cfg.screen_mode == "joint"
    assert len(worker.V72_SOURCE_SHA256) == 64


@pytest.mark.parametrize("name", sorted(worker.OOS_OFFSETS))
def test_operational_front_needs_no_analytic_oracle(name):
    p = worker._build_problem(name)
    assert worker.island_metrics(p, [p.x_lower], []) == dict(
        left_last_lost_step=None, left_retained=None, both_islands=None)


def test_predictable_exceedance_is_not_admission():
    m, h, b, k = -1.2, -.4, .25, .8
    cov = np.diag([.14, 0., .35, 0.])[None]
    scale = np.exp(-gp.link(h)/2)
    for endpoint in (0., 1.):
        tilt = np.exp(k/2) if endpoint else 1.
        center = ZA+tilt*(m*scale-ZA+b*endpoint)
        spread = 1+tilt**2*(.14*scale**2+.35*endpoint)
        logs = gp._event_logs(np.array([m]), np.array([h]), cov, (b, k), 0., ZA, endpoint)
        pred = np.exp(logs[0, 1])
        assert abs(pred-ndtr(center/np.sqrt(spread))) < 1e-14
        admission = np.exp(gp._admission(np.array([m]), np.array([h]), cov,
                                         (b, k), 0., ZA, endpoint)[0][0])
        assert abs(pred-admission) > .02


def test_fresh_projection_agrees_with_full_lookup(lattice_run):
    x = np.array([[.1234, .221, .461], [.433, .99, .632]])
    ordinary = a.predict_menu(lattice_run.models, SmallLattice.hv_ref, x)
    fresh = a.predict_menu(lattice_run.models, SmallLattice.hv_ref, x, fresh=True)
    for old, cached in zip(ordinary, fresh):
        np.testing.assert_array_equal(old, cached)
    for model in lattice_run.models[:2]:
        if not model.deterministic:
            mu, h, C = model._local(x)[:3]
            truth = (model.offset+model.unit*mu, model.unit**2*C[:,0,0],
                     model.unit**2*np.exp(gp.link(h)))
            np.testing.assert_array_equal(model.predict(x, fresh=True), truth)


def test_frozen_reports_by_site_identity_and_paid_removal():
    sets, indices, available = a._report_library([0, 2], [1, 2], [(0, True), (3, False)])
    root = [{sets[k] for k in row[mask]} for row, mask in zip(indices, available)]
    assert frozenset([2]) in root[0] and frozenset([0, 1, 2]) in root[0]
    assert root[1] == {frozenset(), frozenset([0, 2]), frozenset([1, 2])}
    assert frozenset([3]) in {sets[k] for k in indices[1]}
    assert len(set(sets)) == len(sets)


def test_basis_switch_keeps_deployed_bit_history(monkeypatch):
    class Wider(SmallLattice):
        dim = 8
        x_lower, x_upper = np.zeros(8, int), np.full(8, 12)

        def simulate(self, x, rng):
            return super().simulate(x[:3], rng)

    observed = []
    original = gp.ConstraintModel.prequential_score_step

    def force_spectral(self, x, y, i):
        value = original(self, x, y, i)
        if self.basis == "box":
            observed.append(self.w_T_history[-1])
        return value+(100. if self.basis == "spectral" else 0.)

    monkeypatch.setattr(gp.ConstraintModel, "prequential_score_step", force_spectral)
    cfg = opt.FHHetKGConfig(total_budget=30, n_candidates=15, use_heteroscedastic=False)
    run = opt.FHHetKGOptimizer(Wider(), cfg).run(100)
    assert run.selected_basis == "spectral" and len(observed) > 0
    assert run.extra["w_T_history"][1:1+len(observed)] == observed
    e = run.extra
    assert abs(e["expert_logloss_agg"]+np.logaddexp(-e["expert_logloss_G"],
               -e["expert_logloss_T"])-np.log(2.)) < 1e-12
