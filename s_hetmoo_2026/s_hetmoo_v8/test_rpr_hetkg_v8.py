"""Stage A0 checks. The discrete and integral oracles do not call the policy."""
from itertools import combinations, product
from math import asin, cos, exp, log, pi, sin, sqrt
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ndtr, ndtri, owens_t, roots_hermitenorm

from .pareto_dp_v8 import (
    solve_robust_pareto_all_deletions as solve,
    solve_robust_pareto_batch,
    solve_robust_pareto_cubic,
)


def _grid_values(points, probs):
    """Independent cell integral, with points already in strict path order."""
    lower = upper = worst = 0.0
    for j, (x, _) in enumerate(points):
        dx = (points[j + 1][0] if j + 1 < len(points) else 1) - x
        for i in range(j + 1):
            area = dx * ((points[i - 1][1] if i else 1) - points[i][1])
            covering = probs[i:j + 1]
            if len(covering) == 1:
                contribution = area * (4 * covering[0] - 3)
                lower += contribution
                upper += contribution
                worst += contribution
            else:
                lower += area * max(covering[-2:])
                worst += area * max(covering)
                upper += area
    return lower, upper, worst


def _enumerate(f, p):
    eligible = [i for i in range(len(p)) if p[i] >= .75 and max(f[i]) < 1]
    eligible.sort(key=lambda i: (f[i][0], -f[i][1], -p[i], i))
    paths = {}
    for n in range(len(eligible) + 1):
        for path in combinations(eligible, n):
            if all(f[i][0] < f[j][0] and f[i][1] > f[j][1]
                   for i, j in zip(path, path[1:])):
                paths[path] = _grid_values([f[i] for i in path], [p[i] for i in path])
    low = max(val[0] for val in paths.values())
    high = max(val[1] for val in paths.values())
    omit = [max(val[0] for path, val in paths.items() if i not in path)
            for i in range(len(p))]
    fast, oracle = solve(f, p), solve_robust_pareto_cubic(f, p)
    assert fast.lower == oracle.lower and fast.upper == oracle.upper
    np.testing.assert_array_equal(fast.deletion_values, oracle.deletion_values)
    for result in (fast, oracle):
        assert result.eligible.tolist() == eligible
        assert abs(result.lower - low) < 1e-12
        assert abs(result.upper - high) < 1e-12
        assert abs(paths[tuple(result.upper_indices)][1] - high) < 1e-12
        witness = paths[tuple(result.indices)]
        assert abs(witness[0] - low) < 1e-12
        assert abs(witness[2] - result.worst_returned) < 1e-12
        assert low - 1e-12 <= result.worst_returned <= high + 1e-12
        assert len(result.deletion_paths) == len(result.deletion_values) == len(p)
        for i, path in enumerate(result.deletion_paths):
            assert i not in path and abs(paths[path][0] - omit[i]) < 1e-12
            assert abs(result.deletion_values[i] - omit[i]) < 1e-12
            if i not in result.indices:
                assert result.deletion_values[i] == result.lower
    return len(paths)


def test_sparse_dp_orders_original_y_when_heights_round_equal():
    for y in (.30 - .20, np.nextafter(.10, 0.), .10, np.nextafter(.10, 1.)):
        assert 1. - y == 1. - .10
        for pad in (0, 61):  # also run the active-site bound at 64 eligible sites
            f = np.array([[.10, .10], [.50, y], [.08, .09]] + [[.99, .99]] * pad)
            p = np.array([.80, .80, .98] + [.75] * pad)
            fast, oracle = solve(f, p), solve_robust_pareto_cubic(f, p)
            assert fast.indices.tolist() == oracle.indices.tolist() == [2]
            assert fast.lower == oracle.lower == pytest.approx(.770224, abs=1.e-15)
            assert fast.upper == oracle.upper
            np.testing.assert_array_equal(fast.deletion_values, oracle.deletion_values)
            assert fast.deletion_paths == oracle.deletion_paths
            assert fast.deletion_values[2] == pytest.approx(.432 if y < .10 else .162, abs=1.e-15)
            assert fast.deletion_paths[2] == ((0, 1) if y < .10 else (0,))


def test_regret_signed_heldout_gain_and_independent_state_selection():
    from .analytic_switch_v8 import Menu
    from .stageA0_verify import _reference_report, regret_summary

    p = np.array([.9])
    state = SimpleNamespace(p=p, solution=solve([[.8, .8]], p), spent=30, score=0.)
    menu = Menu([0, 1], [[.8, .8], [.2, .2]], np.zeros((2, 2)), [.9, .5], [0., .2], [1, 1])
    noise = np.tile([1.e-4, -1.e-4], 8)
    gains = np.column_stack((noise, -.5 * noise))

    def report(g):
        return _reference_report(state, menu, 0, np.stack((g - 2.e-5, g), axis=-1), 9)

    for train, heldout in ((0., 0.), (1.e-4, 0.), (-1.e-4, 2.e-4)):
        g = gains.copy()
        g[:8] += train
        g[8:] += heldout
        summary = regret_summary([report(g) for _ in range(5)], quick=False)
        for level in summary["levels"]:
            assert level["heldout_mean_loss"] == pytest.approx(2.e-5)
            assert level["heldout_positive_gain"] == 0.
            assert level["positive_gain_lcb"] <= 0.
            assert level["identified"] is False and level["relative_lcb"] is None
        assert summary["decision"] == "unidentified"

    # One positive state and four inactive ones. Negative held-out draws
    # must enter both the Fieller denominator and the doubling contrast.
    summary = regret_summary([report(gains + 8.e-5)] + [report(gains)] * 4, quick=False)
    for level in summary["levels"]:
        assert level["heldout_positive_gain"] == pytest.approx(1.6e-5)
        assert level["identified"] is True and level["relative_lcb"] > .1
    assert summary["doubling_shift"] == pytest.approx(0., abs=1.e-18)
    assert summary["decision"] == "veto"


def test_all_six_point_archives():
    archives = paths = queries = 0
    for ys in ((7, 6, 5, 4, 3, 2), (3, 7, 2, 6, 5, 1), (6, 6, 2, 7, 4, 4)):
        f = [((i + 1) / 10, y / 10) for i, y in enumerate(ys)]
        for p in product((.75, .90, 1.), repeat=6):
            paths += _enumerate(f, p)
            archives += 1
            queries += len(p)
    assert (archives, paths, queries) == (2187, 75087, 13122)


def test_strict_ties_reference_and_safer_dominated_site():
    _enumerate([], [])
    _enumerate([(.1, .1)], [.75])
    _enumerate([(.5, .5), (.5, .5), (.5, .5), (.4, .5), (.5, .1), (1., -.3),
                (-.1, 1.2), (-.2, .8), (-.5, -.5)], [.9, 1., 1., .89, .91, 1., 1., .8, .74])
    f, p = [(.1, .1), (.2, .2)], [.76, 1.]
    _enumerate(f, p)
    best = solve(f, p)
    assert best.indices.tolist() == [1]
    assert best.deletion_values == pytest.approx([.64, .0324])
    triple = solve([(.1, .9), (.5, .5), (.9, .1)], [1., .95, .99])
    assert triple.worst_returned > triple.lower


def test_compact_dp_matches_full_graph_and_deletion_witnesses():
    rng = np.random.default_rng(101)
    for m in (30, 100):
        x = np.arange(m)/m
        for f in (np.column_stack((x, x[::-1])), rng.integers(-2, 17, (m, 2))/17.):
            p = rng.uniform(.75, 1., m)
            fast, full = solve(f, p), solve_robust_pareto_cubic(f, p)
            assert fast.lower == full.lower and fast.upper == full.upper
            np.testing.assert_array_equal(fast.deletion_values, full.deletion_values)
            assert fast.deletion_paths == full.deletion_paths


def test_sparse_dp_deletion_bound_and_wide_chains():
    rng = np.random.default_rng(100)
    for m in (200, 600, 400):
        if m == 400:
            # A known 17-site front plus points dominated by its vertices.
            x = np.linspace(.05, .85, 17)
            front = np.column_stack((x, x[::-1]))
            other = rng.uniform(front[rng.integers(17, size=m-17)], 1.)
            f = np.vstack((front, other))
            p = np.r_[np.ones(17), rng.uniform(.75, 1., m-17)]
        else:
            x = np.arange(m)/m
            f = np.column_stack((x, x[::-1]))
            p = rng.uniform(.75, 1., m)
        fast, full = solve(f, p), solve_robust_pareto_cubic(f, p)
        assert fast.lower == full.lower and fast.upper == full.upper
        np.testing.assert_array_equal(fast.eligible, full.eligible)
        np.testing.assert_array_equal(fast.deletion_values, full.deletion_values)
        assert fast.deletion_paths == full.deletion_paths


def test_coupled_batch_reference_matches_full_pair_dp():
    rng = np.random.default_rng(100)
    f = rng.integers(-2, 13, (128, 35, 2)) / 10
    p = rng.choice([0., .75, .95, 1.], size=f.shape[:2])
    p[0] = 0.
    # Exercise the reference-only branch bounds on dense eligible graphs.
    f[64:] = rng.uniform(-.1, 1., f[64:].shape)
    p[64:] = rng.uniform(.75, 1., p[64:].shape)
    # Force the batch bound to see both largely resolved and uncertain
    # archives. A safer, dominated alternative must survive the bound.
    f[1] = np.linspace(.1, .9, f.shape[1])[:, None]
    p[1] = .76
    p[1, 1] = 1.
    f[2:10] = rng.uniform(-.1, .99, size=f[2:10].shape)
    p[2:6] = rng.uniform(.75, 1., size=p[2:6].shape)
    p[6:10] = 1.
    np.testing.assert_allclose(solve_robust_pareto_batch(f, p),
                               [solve(x, y).lower for x, y in zip(f, p)],
                               atol=1e-12, rtol=0)


def test_reference_updates_other_sites_and_counts_a_repeat_once():
    """Check two coupled actions against a direct, per-draw archive rebuild."""
    from .analytic_switch_v8 import Menu
    from .stageA0_verify import _reference_draws

    f = np.array([[.16, .44], [.42, .14]])
    p = np.array([.76, .95])
    state = SimpleNamespace(p=p, f=f, solution=solve(f, p))
    all_f = np.vstack((f, [.24, .21]))
    all_p = np.r_[p, .78]
    v = np.full((3, 2), .04)
    noise = np.full_like(v, .02)
    cov = np.array([[.04, .016], [.016, .04], [-.01, .02]])
    corr = np.array([[1., .5], [.5, 1.], [-.6, .3]])
    b = np.array([1, 2])
    ids = np.array([0, 2])
    sd = .04 / np.sqrt(v[ids] + noise[ids]/b[:, None])
    menu = Menu(ids, all_f[ids], sd, all_p[ids], [.5, .7], b)
    z = np.array([[-.4, .5, -.6], [.3, -.3, .8], [0., 0., 0.]])
    actual = _reference_draws(state, (menu, 0, [cov, cov], v, noise, corr), z)
    for a, j in enumerate(ids):
        for r, signal in enumerate(z):
            load = cov[j]/sqrt(.04 + .02/b[a])
            coords = f + np.outer(load, signal[:2])
            rho = corr[j]*menu.rho[a]
            updated = ndtr((ndtri(p)+rho*signal[2])/np.sqrt(1.-rho*rho))
            if j == 2:
                coords = np.vstack((coords, all_f[j]+signal[:2]*sd[a]))
                new = ndtr((ndtri(all_p[j])+.7*signal[2])/sqrt(.51))
                updated = np.r_[updated, new]
            gain = (solve(coords, updated).lower-state.solution.lower)/b[a]
            assert abs(actual[a, r]-gain) < 1.e-12

    # Exercise the production grid with a nonzero scramble offset.
    from .stageA0_verify import _reference_estimates
    state.spent = 227
    inputs = menu, 0, [cov, cov], v, noise, corr
    joint = _reference_estimates(state, inputs, 100, 9, 0, 16)
    assert joint.shape == (16, 2, 2)
    parts = [_reference_estimates(state, inputs, 100, 9, i, i+4) for i in range(0, 16, 4)]
    np.testing.assert_array_equal(joint, np.concatenate(parts))


def _cdf_reference(a, b, r):
    if r == 1:
        return ndtr(min(a, b))
    if r == -1:
        return max(0., ndtr(a) - ndtr(-b))

    def density(theta):
        # Positive square decomposition avoids cancellation near |r|=1.
        return exp(-.5 * (a * a + ((b - a * sin(theta)) / cos(theta)) ** 2)) / (2 * pi)

    return ndtr(a) * ndtr(b) + quad(density, 0., asin(r), epsabs=2e-14, epsrel=1e-13)[0]


def test_bvnorm_grid_and_parent_regression():
    from .analytic_switch_v8 import bvnorm_cdf_exact

    axes = [-30., -6., -1., -.0030164324864, 0., .005, 1., 6., 30.]
    for a, b, r in product(axes, axes, [-1., -.99999, -.999, -.6, 0., .3, .999, .99999, 1.]):
        assert abs(bvnorm_cdf_exact(a, b, r) - _cdf_reference(a, b, r)) < 1e-11
    z, r = -.0030164324864, .99999
    owen = .5 * ndtr(z) + owens_t(z, r / sqrt(1 - r * r))
    assert abs(bvnorm_cdf_exact(0., z, r) - owen) < 1e-11


def test_far_tail_cdf_hinge_and_second_moment():
    from . import analytic_switch_v8 as sw, surrogate_v8 as sur

    # Reflect the second coordinate. The two joint tails partition the
    # smaller marginal, so even the smallest probability matters here.
    a, b, r = np.array(list(product([-8.50001, -10., -25.], [-2., 0., 1., 5.],
                                    [-.9999, -.3, .2, .9999]))).T
    np.testing.assert_array_equal(sw.bvnorm_cdf_exact(-a, b, -1.), ndtr(b)-ndtr(a))
    np.testing.assert_array_equal(sw.bvnorm_cdf_exact(a, b, 1.), ndtr(a))
    joint = sw.bvnorm_cdf_exact(a, b, r)
    other = sw.bvnorm_cdf_exact(-b, a, -r)
    np.testing.assert_allclose(joint + other, ndtr(a), rtol=1e-13, atol=0.)

    rho, t = np.array([.01, .2, .5, .95]), np.array([.75, .84, .9375, .8])
    q = rho*np.array([-60., -12., -9., -8.5001]) + ndtri(t)*np.sqrt(1.-rho*rho)
    p = ndtr(q)
    z, _ = sw._threshold(ndtri(p), rho, t, p)
    exact_log = sw._tail_log_hinge(ndtri(t), rho, z)
    np.testing.assert_allclose(sw.K(p, rho, t), np.exp(exact_log), rtol=1e-14, atol=0.)
    np.testing.assert_array_equal(sw.log_K(ndtri(p), rho, t, probability=p), exact_log)

    a = np.r_[a, -a, -8.5, 0., 2.]
    v = np.geomspace(100., .01, len(a))
    first = ndtr(a)
    ref = np.clip(first-2.*owens_t(a, 1./np.sqrt(1.+2.*v)), first**2, first)
    assert np.max(np.abs(sur._exact_second(a, v, first)-ref)) < 1e-16


def test_far_tail_bvnorm_limits():
    from .analytic_switch_v8 import bvnorm_cdf_exact

    assert bvnorm_cdf_exact(-9., 0., 1.) == pytest.approx(ndtr(-9.), rel=1.e-15, abs=0.)
    assert bvnorm_cdf_exact(10., -9., -1.) == ndtr(-9.)-ndtr(-10.)
    r = .99999999999999
    # Evaluate 2 T(12, h) directly at this narrow wedge.
    ref = exp(-72.)/pi * quad(lambda x: exp(-72.*x*x)/(1.+x*x), 0., sqrt((1.-r)/(1.+r)))[0]
    assert bvnorm_cdf_exact(-12., 12., -r) == pytest.approx(ref, rel=1.e-13, abs=0.)


@pytest.mark.parametrize("prune", [True, False])
@pytest.mark.parametrize("scalar, expected", [
    (False, [2.86102520970125e-26, 2.38788149688494e-23]),
    (True, [1.93208797971146e-24, 9.38973660256631e-22]),
])
def test_nonempty_far_tail_winner_and_underflow(prune, scalar, expected):
    from .analytic_switch_v8 import Menu, score_menu_with_pruning

    f, p = np.array([[.8, .8]]), np.array([.9])
    sol = solve(f, p)
    menu = Menu([0, 1, 2], [f[0], [.2, .2], [.2, .2]], np.zeros((3, 2)),
                [.9, .5, .5], [0., .07, .075], [1, 1, 1])
    result = score_menu_with_pruning(f, p, sol, menu, prune=prune, scalar=scalar)
    assert result.winner == 2
    np.testing.assert_allclose(result.scores, [0., *expected], rtol=1.e-12, atol=0.)
    menu.rho[1:] = [.01, .012]
    result = score_menu_with_pruning(f, p, sol, menu, prune=prune, scalar=scalar)
    assert result.winner == 2
    assert np.all(result.scores == 0.)
    assert -np.inf == result.log_scores[0] < result.log_scores[1] < result.log_scores[2] < -750.


def _paid_quadrature(f, p, site, sd, rho):
    """Full ordered fronts whose remaining sites form the deletion optimum."""
    import mpmath as mp

    with mp.workdps(45):
        f = [tuple(map(mp.mpf, point)) for point in f]
        p = list(map(mp.mpf, p))
        sd, rho = mp.mpf(sd), mp.mpf(rho)
        keep = [i for i in range(len(p)) if i != site]
        d = _grid_values([f[i] for i in keep], [p[i] for i in keep])[0]
        total = d - _grid_values(f, p)[0]

        # Tensor-product Gaussian quadrature of each order cell's mass and
        # conditional coordinates. Truncate the two axes at 14 SDs.
        def axis(k):
            mu = f[site][k]
            edges = sorted([f[i][k] for i in keep] + [1])
            lo = -14
            for edge in edges:
                hi = min(14, (edge-mu)/sd)
                if hi > lo:
                    w = mp.quadgl(mp.npdf, [lo, hi])
                    moment = mp.quadgl(lambda z: z*mp.npdf(z), [lo, hi])
                    yield mu + sd*moment/w, w
                    lo = hi

        def quantile(prob):
            return mp.sqrt(2)*mp.erfinv(2*prob-1)

        q, scale = quantile(p[site]), mp.sqrt(1-rho**2)
        for (x, wx), (y, wy) in product(axis(0), axis(1)):
            left = [i for i in keep if f[i][0] < x and f[i][1] > y]
            right = [i for i in keep if f[i][0] > x and f[i][1] < y]
            points = [f[i] for i in left] + [(x, y)] + [f[i] for i in right]

            def excess(prob):
                probs = [p[i] for i in left] + [prob] + [p[i] for i in right]
                return _grid_values(points, probs)[0] - d

            def integrand(z):
                return mp.npdf(z)*max(0, excess(mp.ncdf((q+rho*z)/scale)))

            # Integrate the decision directly, splitting at probability knots
            # and at a crossing of the deletion alternative within a segment.
            knots = sorted({mp.mpf(.75), mp.mpf(1), *(p[i] for i in left+right)})
            cuts = knots[:-1]
            for a, b in zip(knots, knots[1:]):
                u, v = excess(a), excess(b)
                if u < 0 < v:
                    cuts.append(a - u*(b-a)/(v-u))
            limits = sorted((scale*quantile(t)-q)/rho for t in cuts)
            total += wx*wy*mp.quadgl(integrand, [*(z for z in limits if z < 14), 14])
        return float(total)


@pytest.mark.parametrize("prune", [True, False])
def test_paid_put_tail_wins_over_both_openings(prune):
    from .analytic_switch_v8 import Menu, score_menu_with_pruning

    f, p = np.array([[.8, .8]]), np.array([.9])
    sol = solve(f, p)
    menu = Menu([0, 1, 2], [f[0], [.2, .2], [.2, .2]], np.zeros((3, 2)),
                [.9, .5, .5], [.075, .07, .075], [1, 1, 1])
    # Gaussian signal quadrature of .16*(.75-P')+ and 2.56*(P'-.759375)+.
    put = 1.077674262655363e-19
    for sd, paid in ((0., put), (.001, put), (.025, _paid_quadrature(f, p, 0, .025, .075))):
        menu.sds[0] = sd
        result = score_menu_with_pruning(f, p, sol, menu, prune=prune)
        assert result.winner == 0
        expected = [paid, 2.861025209701199e-26, 2.387881496884986e-23]
        np.testing.assert_allclose(result.scores, expected, rtol=1.e-10, atol=0.)

    # Here the dominant put is at the neighbour's .90, above the .75 cutoff.
    f, p = np.array([[.1, .5], [.5, .1]]), np.array([.95, .90])
    menu = Menu([0], f[:1], np.zeros((1, 2)), p[:1], [.045], [1])
    result = score_menu_with_pruning(f, p, solve(f, p), menu, prune=prune)
    assert result.scores[0] == pytest.approx(6.438381524337768e-20, rel=1.e-10, abs=0.)


@pytest.mark.parametrize("sd", [.005, .025])
@pytest.mark.parametrize("points, probabilities", [
    ([(.46, .54), (.5, .5)], [.77, .90]),
    ([(.3, .7), (.5, .5), (.7, .3)], [.77, .90, .77]),
])
def test_paid_repeat_nonempty_path_quadrature(points, probabilities, sd):
    from .analytic_switch_v8 import analytic_switch_score

    f, p = np.array(points), np.array(probabilities)
    sol = solve(f, p)
    assert sol.indices.tolist() == list(range(len(p)))
    assert sol.deletion_paths[1] == tuple(i for i in range(len(p)) if i != 1)
    expected = _paid_quadrature(f, p, 1, sd, .075)
    score = analytic_switch_score(f, p, sol, 1, f[1], (sd, sd), p[1], .075)
    assert abs(score/expected - 1.) < 1.e-10


def test_paid_repeat_clipped_mean_cell():
    from .analytic_switch_v8 import analytic_switch_score

    # Site 3 replaces site 1 after deletion. At the conditional means of
    # the central cell this alternative beats reinsertion at p=.9.
    f = np.array([[.3, .7], [.4, .4], [.7, .3], [.41, .41]])
    p = np.array([.77, .9, .77, .9])
    sol = solve(f, p)
    assert sol.indices.tolist() == [0, 1, 2] and sol.deletion_paths[1] == (0, 3, 2)
    args = (f, p, sol, 1, f[1], (.1, .1), p[1], .075, 1)
    assert analytic_switch_score(*args) == pytest.approx(_switch_reference(*args), rel=1.e-10, abs=0.)


@pytest.mark.parametrize("arm", ["A01", "A11", "A11-Commit"])
def test_positive_sd_paid_repeat_wins_live_screen(arm):
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem

    opt = RPRHetKGOptimizer(build_problem("Microgrid-BESS-24"), arm)
    opt.active_basis, opt.ref = "box", np.ones(2)
    opt.problem.normalize = lambda x: x
    opt.models = [SimpleNamespace(linear_terms=lambda Z: (),
                                  finish_variance=lambda v, rows: v[rows]) for _ in range(2)]

    def objectives(u, prefix, Z, cache, linear):
        var = np.zeros((len(u), 2))
        cache.extend(var.T)
        return np.full_like(var, .2), var, var

    f, p = np.array([[.8, .8]]), np.array([.9])
    paid = SimpleNamespace(pi=p, fields=(), nodes=None, rho=lambda b: np.array([.075]))
    openings = SimpleNamespace(pi=np.full(2, .5), rho=lambda b: np.array([.07, .075]))
    opt._objectives = objectives
    opt.tail_model = SimpleNamespace(poincare_bounds=lambda *args, **kw: paid,
                                     from_fields=lambda *args, **kw: paid,
                                     predict=lambda *args, **kw: openings)
    state = SimpleNamespace(f=f, x=f, p=p, solution=solve(f, p), horizons=(1,),
                            v=np.full_like(f, .025**2), noise=np.zeros_like(f), pred={"tail": paid})
    groups, *_ = opt._screen(state, np.zeros((2, 1)))
    (menu, result), = groups
    assert menu.site_ids[result.winner] == 0
    np.testing.assert_allclose(result.scores, [5.607831709823327e-19, 2.861025209701199e-26,
                                               2.387881496884986e-23], rtol=1.e-10, atol=0.)


def test_ei_negative_tails_against_quadrature_and_batch_sizes():
    import mpmath as mp
    from .analytic_switch_v8 import _ei

    distances = [10, 15, 20, 30]
    with mp.workdps(60):
        # Factor out phi(a) so quadrature resolves even the z=-30 tail.
        expected = [float(mp.npdf(a) * mp.quad(
            lambda u: u * mp.exp(-a*u - u*u/2), [0, mp.inf])) for a in distances]
    z = np.array([-10., -15., -20., -30., -37.4, -101., 0., 10.])
    pair = _ei(np.tile(z, (2, 1)), np.ones((2, 1)))
    np.testing.assert_allclose(pair[0, :4], expected, rtol=1.e-13, atol=0.)
    assert 5.e-308 < pair[0, 4] < 6.e-308
    for n in (512, 1600):
        got = _ei(np.tile(z, (n, 1)), np.ones((n, 1)))
        np.testing.assert_array_equal(got, np.broadcast_to(pair[0], got.shape))


def _tail_opening_sds(n):
    sd = np.full((n, 2), .01)
    sd[0], sd[1] = .03, .03125
    return sd


@pytest.mark.parametrize("prune", [True, False])
def test_scalar_opening_tail_winner_is_batch_invariant(prune):
    from .analytic_switch_v8 import Menu, score_menu_with_pruning

    f, p = np.array([[.2, .2]]), np.ones(1)
    sol = solve(f, p)
    for n in (2, 512, 1600):
        menu = Menu(np.arange(1, n+1), np.full((n, 2), .5), _tail_opening_sds(n),
                    np.full(n, .9), np.full(n, .1), np.ones(n))
        result = score_menu_with_pruning(f, p, sol, menu, scalar=True, prune=prune)
        assert result.winner == 1
        if n == 2:
            pair = result.scores
            np.testing.assert_allclose(pair, [1.345420845849369e-26, 7.646170171965472e-25],
                                       rtol=1.e-12, atol=0.)
        else:
            np.testing.assert_array_equal(result.scores[:2], pair)


def test_a00_screen_prices_256_tail_openings():
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem

    opt = RPRHetKGOptimizer(build_problem("Microgrid-BESS-24"), "A00")
    opt.active_basis, opt.ref, opt._best_raw = "box", np.ones(2), 0.
    opt.problem.normalize = lambda x: x
    opt.models = [SimpleNamespace(linear_terms=lambda Z: (),
                                  finish_variance=lambda v, rows: v[rows]) for _ in range(2)]

    def objectives(u, prefix, Z, cache, linear):
        var = _tail_opening_sds(len(u))**2
        cache.extend(var.T)
        return np.full_like(var, .5), var, np.zeros_like(var)

    def moments(pi, fields, **kwargs):
        return SimpleNamespace(nodes=None, rho=lambda b: np.full((len(b), len(pi)), .1))

    opt._objectives = objectives
    opt.tail_model = SimpleNamespace(
        prefix_admission=lambda u, Z, **kw: (np.full(len(u), .9), None),
        finish_admission=lambda saved, rows: (np.full(len(rows), .9), ()),
        poincare_bounds=moments, from_fields=moments)
    # Also use four strips so 256 rows reach the former 1,024-element cutoff.
    edge = 1.-1.e-13
    for f in (np.array([[.2, .2]]), np.array([[.1, edge], [.2, .2], [edge, .1]])):
        p = np.ones(len(f))
        state = SimpleNamespace(f=f, x=f, p=p, solution=solve(f, p), horizons=(1,),
                                proposals=(), tier_pruned=(0,)*5)
        assert len(state.solution.indices) == len(f)
        groups, *_ = opt._screen(state, np.zeros((256, 1)), polish=True)
        (menu, result), = groups
        assert len(menu.b) == 256 and menu.site_ids[result.winner] == len(f)+1
        assert result.scores[result.winner] == pytest.approx(7.646170171965472e-25,
                                                            rel=1.e-12, abs=0.)


def test_strip_ei_tail_mask_with_atoms_and_horizon_broadcast():
    from .analytic_switch_v8 import _ei

    rng = np.random.default_rng(16)
    diff = np.linspace(0., 1., 36) - rng.uniform(size=(1600, 1))
    sd = 10.**rng.uniform(-4., -2., size=(1600, 1))
    sd[::40] = 0.
    for a, b in ((diff, sd), (diff[:, None, :], sd[:, None, :]*np.array([[1.], [2.]]))):
        z = a/np.where(b > 0., b, 1.)
        full = np.where(b > 0., np.maximum(a*ndtr(z) + b*np.exp(-.5*z*z-.5*log(2*pi)), 0.),
                        np.maximum(a, 0.))
        assert np.max(np.abs(_ei(a, b)-full)) < 1e-15


def _phi(t):
    return exp(-.5 * t * t) / sqrt(2 * pi)


def _integrated_cells(mu, sd, coordinates):
    if sd == 0:
        return [(mu, 1.)] if mu < 1 else []
    cells = []
    left = -12.
    for edge in sorted(set(coordinates) | {1.}):
        right = min(12., (edge - mu) / sd)
        if right > left:
            w = quad(_phi, left, right, epsabs=2e-14)[0]
            moment = quad(lambda t: (mu + sd*t) * _phi(t), left, right, epsabs=2e-14)[0]
            cells.append((moment / w, w))
            left = right
    return cells


def _switch_reference(f, p, solution, j, mean, sd, admission, rho, b):
    """Numerically integrate the cell decision directly over Gaussian signals."""
    keep = [i for i in solution.indices if i != j]
    d = solution.deletion_values[j] if j < len(p) else solution.lower
    axes = [_integrated_cells(mean[k], sd[k], [f[i, k] for i in keep]) for k in (0, 1)]
    gain = d - solution.lower
    for (x, wx), (y, wy) in product(*axes):
        left = [i for i in keep if f[i, 0] < x and f[i, 1] > y]
        right = [i for i in keep if f[i, 0] > x and f[i, 1] < y]
        coords = [f[i] for i in left] + [(x, y)] + [f[i] for i in right]

        def inserted(q):
            probs = [p[i] for i in left] + [q] + [p[i] for i in right]
            return _grid_values(coords, probs)[0] - d

        if rho == 0 or admission in (0., 1.):
            value = max(0., inserted(admission)) if admission >= .75 else 0.
        elif rho == 1:
            value = admission * max(0., inserted(1.))
        else:
            base = ndtri(admission)
            scale = sqrt(1 - rho * rho)

            def integrand(z):
                posterior = ndtr((base + rho*z) / scale)
                return _phi(z) * max(0., inserted(posterior))

            # Supply only integration breakpoints. No analytic hinges or weights.
            cuts = [.75] + [p[i] for i in left + right if p[i] < 1]
            if inserted(.75) < 0 < inserted(1.):
                cuts.append(brentq(inserted, .75, 1.))
            lower = max(-12., (scale*ndtri(.75) - base) / rho)
            pts = [(scale*ndtri(t) - base) / rho for t in cuts]
            pts.extend((scale*t - base) / rho for t in (1., 3., 7., 11.))
            value = (quad(integrand, lower, 12., points=[z for z in pts if lower < z < 12],
                          epsabs=2e-13, epsrel=2e-13)[0] if lower < 12. else 0.)
        gain += wx * wy * value
    return gain / b


def test_switch_vs_adaptive_integral():
    from .analytic_switch_v8 import analytic_switch_score, updated_sd

    np.testing.assert_allclose(updated_sd(np.array([0., .04, .09]), np.array([0., 0., .18]), 2),
                               [0., .2, .3 / sqrt(2)], rtol=1e-14)
    f = np.array([[.10, .7], [.34, .42], [.64, .21], [.81, .12]])
    p = np.array([.94, .88, .95, .91])
    assert len(solve(f, p).indices) == 4
    for j, mean, sd, a, r, b in [
        (4, (.40, .45), (.25, .22), .68, .7, 1),
        (4, (1.07, .25), (.1, .11), .65, .99999, 2),
        (1, f[1], (.16, .13), p[1], .6, 4),
        (1, (.37, .43), (0., 0.), p[1], .6, 4),
        (1, (.37, .43), (.16, .13), p[1], .6, 4),
        (0, f[0], (.2, 0.), p[0], 1., 8),
        (4, (.34, .21), (0., 0.), .98, .2, 1),
        (4, (.5, .19), (0., 0.), 1., .6, 2),
        (4, (.08, .08), (.11, .31), 0., .9, 1),
        (4, (.3, .1), (.12, .08), .80, 0., 1),
        (3, f[3], (0., 0.), p[3], 0., 1),
        (4, (1., .1), (0., 0.), .97, .5, 1),
    ]:
        args = (f, p, solve(f, p), j, mean, sd, a, r, b)
        assert abs(analytic_switch_score(*args) - _switch_reference(*args)) < 1e-9
    for f, p, j, mean, sd, a, r in [
        (np.empty((0, 2)), np.array([]), 0, (.74, .21), (.38, .25), .51, .73),
        (np.array([[.1, .1], [.2, .2]]), np.array([.76, 1.]), 0, (.1, .1), (0., 0.), .76, .8),
        (np.array([[.1, .1]]), np.array([.76]), 1, (.2, .2), (0., 0.), .93, .75),
    ]:
        args = (f, p, solve(f, p), j, mean, sd, a, r, 1)
        assert abs(analytic_switch_score(*args) - _switch_reference(*args)) < 1e-9


def test_threshold_jump_and_limiting_forced_loss():
    from .analytic_switch_v8 import analytic_switch_score, T, K

    f = np.array([[.1, .5], [.5, .1]])
    p = np.array([.75, .90])
    result = solve(f, p)
    assert result.lower == pytest.approx(.345)
    assert result.lower - result.deletion_values[0] == pytest.approx(.075)
    args = f, p, result, 0, f[0], np.zeros(2), p[0]
    assert abs(analytic_switch_score(*args, 0.)) < 1e-14
    assert abs(analytic_switch_score(*args, 1e-10) + .0375) < 1e-9
    assert analytic_switch_score(*args, 1e-14) == pytest.approx(-.0375, abs=2.e-15)
    for a, r, t in product((0., .5, .75, 1.), (0., 1.), (0., .75, 1.)):
        prob = float(a >= t) if r == 0 or t == 0 else a
        hinge = max(a - t, 0.) if r == 0 else a * (1 - t)
        assert T(a, r, t) == pytest.approx(prob)
        assert K(a, r, t) == pytest.approx(hinge)


def test_empty_rare_tail_order_and_true_zero_ties():
    import mpmath as mp
    from .analytic_switch_v8 import Menu, log_K, score_menu_with_pruning

    with mp.workdps(45):
        for q, r in ((-4., .07), (-5., .11)):
            # Change variable Z = z0 + u/z0, factoring out the tiny N(0,1) density.
            scale = mp.sqrt(1 - mp.mpf(r)**2)
            z0 = (scale * mp.sqrt(2)*mp.erfinv(mp.mpf('.5')) - q) / r

            def tail(u):
                z = z0 + u/z0
                return (mp.ncdf((q + r*z) / scale) - .75) * mp.exp(-u - (u/z0)**2/2)

            integral = mp.quad(tail, [0, 1, mp.inf])
            ref = -z0*z0/2 + mp.log(integral / (z0 * mp.sqrt(2*mp.pi)))
            assert ref < -750 and abs(log_K(q, r, .75) - float(ref)) < 1e-9
    f, p = np.array([[.8, .8]]), np.array([.4])
    sol = solve(f, p)
    for a, rho in ((ndtr(np.array([-4.01, -4.])), .07), (np.array([.45, .6]), 0.)):
        menu = Menu(np.array([1, 2]), np.full((2, 2), .2), np.zeros((2, 2)), a,
                    np.full(2, rho), np.ones(2, dtype=int))
        result = score_menu_with_pruning(f, p, sol, menu)
        assert result.winner == 1 and np.all(result.scores == 0.)
        if rho:
            assert result.log_scores[0] < result.log_scores[1] < -750
        else:
            assert result.tie_ei[1] > result.tie_ei[0]


def test_scalar_exclusive_marginal_and_ehvi():
    from .analytic_switch_v8 import K, score_scalar_control

    f = np.array([[.1, .5], [.5, .1], [.3, .3]])
    p = np.array([.75, .90, .60])
    sol = solve(f, p)
    for j, delta in enumerate([.2, .2, .04]):
        score = score_scalar_control(f, p, sol, j, f[j], [.1, .1], p[j], .7, b=2)
        assert score == pytest.approx(delta * (K(p[j], .7, .75) - max(p[j] - .75, 0)) / .5)
    mean, sd = (.35, .22), (.11, .2)
    axes = [_integrated_cells(mean[k], sd[k], f[sol.indices, k]) for k in (0, 1)]
    ehvi = 0.
    for (x, wx), (y, wy) in product(*axes):
        # Three disjoint uncovered rectangles for this two-point front.
        a = max(0., .1-x) * (1-y)
        a += max(0., .5-max(.1, x)) * max(0., .5-y)
        a += (1-max(.5, x)) * max(0., .1-y)
        ehvi += wx * wy * a
    score = score_scalar_control(f, p, sol, 3, mean, sd, .62, .7, b=4)
    assert score == pytest.approx(ehvi * K(.62, .7, .75), abs=1e-12)


def test_empty_front_explores_only_after_zero_price_and_zero_margin():
    from .analytic_switch_v8 import Menu, score_menu_with_pruning
    from .optimizer_v8 import RPRHetKGOptimizer

    f, p = np.array([[.8, .8]]), np.array([.4])
    sol = solve(f, p)
    for scalar in (False, True):
        def price(ids):
            n = len(ids)
            menu = Menu(ids, np.full((n, 2), .8), np.zeros((n, 2)), np.full(n, .4),
                        np.zeros(n), np.ones(n))
            out = score_menu_with_pruning(f, p, sol, menu, scalar=scalar, top_k=0)
            assert (out.scores == 0.).all() and np.isneginf(out.log_scores).all()
            assert (out.tie_ei == 0.).all()
            return menu, out

        menu, out = price([0, 3, 1, 2])
        assert menu.site_ids[out.winner] == 1
        groups = [price([0]), price([3, 2]), price([1])]
        a, r = max(groups, key=lambda pair: RPRHetKGOptimizer._key(
            *pair, pair[1].winner, explore_from=len(p)))
        assert a.site_ids[r.winner] == 1


def test_full_reoptimization_bound_includes_alternative_paid_report():
    from .optimizer_v8 import RPRHetKGOptimizer, DecisionState, build_problem
    from .surrogate_v8 import SECTPTailAdapter

    f = np.array([[.25, .25], [.2, .2]])
    p = np.array([.95, .90])
    pool = np.array([[.15, .30], [.202, .202], [.9, .9]])
    sol = solve(f, p)
    opt = RPRHetKGOptimizer(build_problem("Microgrid-BESS-24"), "A01")
    opt.problem.normalize = lambda x: x
    opt.ref, opt.active_basis = np.ones(2), "box"
    opt._generate_candidates = lambda *args: pool
    opt._n_generated = len(pool)
    opt._polish_top_candidates = lambda *args: None
    opt.models = [SimpleNamespace(finish_variance=lambda saved, rows: saved[rows],
                                  linear_terms=lambda z: ()) for _ in range(2)]

    def objectives(u, prefix, Z, cache, linear):
        cache.extend(np.zeros_like(u).T)
        return u, np.zeros_like(u), np.zeros_like(u)

    opt._objectives = objectives
    tail = opt.tail_model = SECTPTailAdapter(.25)
    def constant(prob):
        return tail.from_fields(prob, (np.zeros_like(prob), np.zeros_like(prob)))
    tail.predict = lambda u, **kwargs: constant(np.ones(len(u)))
    state = DecisionState(2, f, f, np.zeros_like(f), np.zeros_like(f), p, sol,
                          {"tail": constant(p)}, (1,))
    _, job = opt._choose(state, np.random.default_rng(100))
    full = max(solve_robust_pareto_cubic(np.vstack((f, x)), np.r_[p, 1.]).lower
               for x in pool) - sol.lower
    assert job["score"] == pytest.approx(.186804)
    assert full == pytest.approx(.193)
    assert job["restricted_menu_width"] < 2.e-12
    assert job["restriction_bound"] >= full - job["score"] > .00619599


def _check_pruning(f, p, sol, menu, scalar=False):
    from .analytic_switch_v8 import score_menu_with_pruning

    full = score_menu_with_pruning(f, p, sol, menu, prune=False, scalar=scalar)
    fast = score_menu_with_pruning(f, p, sol, menu, scalar=scalar)
    assert fast.winner == full.winner
    np.testing.assert_array_equal(fast.top_openings, full.top_openings)
    assert len(set(menu.site_ids[fast.top_openings])) == 3
    assert fast.n_exact_evals + fast.n_pruned == full.n_exact_evals == len(menu.b)
    assert np.all(full.scores <= fast.upper_bounds)
    dropped = np.isnan(fast.scores)
    assert dropped.sum() == fast.n_pruned
    cutoff = np.where(menu.site_ids < len(p), full.scores[full.winner],
                      full.scores[full.top_openings[-1]])
    assert np.all(fast.upper_bounds[dropped] < cutoff[dropped] - 1e-12)
    np.testing.assert_allclose(fast.scores[~dropped], full.scores[~dropped], atol=1e-12, rtol=0)
    return full, fast


def _check_screen(opt, state, pool, menu, ref):
    from .analytic_switch_v8 import expected_area, T

    groups, n1, n2, _, full = opt._screen(state, pool)
    # Compare against the complete, unscreened deletion-plus-area bound.
    gap = np.zeros(len(menu.b))
    paid = menu.site_ids < len(state.p)
    gap[paid] = state.solution.deletion_values[menu.site_ids[paid]] - state.solution.lower
    exact = (gap + T(menu.admission, menu.rho, .75)*expected_area(menu.means, menu.sds))/menu.b
    assert full >= exact.max()
    assert n1 + n2 + sum(len(a.b) for a, _ in groups) == len(menu.b)
    # The offline menu is site-major. Check every returned paid and opening
    # score, including all priced horizons of every surviving repeat.
    priced = np.zeros(len(menu.b), dtype=bool)
    for a, out in groups:
        ix = len(state.horizons)*a.site_ids + np.searchsorted(state.horizons, a.b)
        kept = ~np.isnan(out.scores)
        priced[ix[kept]] = True
        np.testing.assert_allclose(out.scores[kept], ref.scores[ix[kept]], atol=1e-12, rtol=0.)
    # Check every omitted row against its own cutoff, including the
    # early prefix screens that never reach score_menu_with_pruning.
    threshold = np.where(menu.site_ids < len(state.p), ref.scores[ref.winner],
                         ref.scores[ref.top_openings[-1]])
    assert np.all(ref.scores[~priced] < threshold[~priced] - 1.e-12)
    start = None if len(state.solution.indices) else len(state.p)
    winner = max(opt._key(a, out, out.winner, explore_from=start) for a, out in groups)
    expected = opt._key(menu, ref, ref.winner, explore_from=start)
    assert winner[3:] == expected[3:]
    assert abs(winner[0]-expected[0]) < 1.e-12
    origins = sorted((opt._key(a, out, i) for a, out in groups for i in out.top_openings),
                     reverse=True)[:3]
    assert len(set(z[-2] for z in origins)) == 3
    assert [z[3:] for z in origins] == [opt._key(menu, ref, i)[3:] for i in ref.top_openings]
    np.testing.assert_allclose([z[0] for z in origins], ref.scores[ref.top_openings],
                               atol=1e-12, rtol=0.)


@pytest.mark.parametrize("arm", ["A00", "A10", "A01", "A11"])
def test_pruning_random_menus(arm):
    """Full-size random pools, including empty and strictly ordered fronts."""
    from .analytic_switch_v8 import Menu, StripGain, updated_sd, markov_admission, T
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem
    from .surrogate_v8 import CrossingTailModel, SECTPTailAdapter

    # Feed the policy the same random predictive distributions as the full
    # scorer. The prefix variance has an independent nonnegative remainder.
    base = SECTPTailAdapter if arm[1] == '0' else CrossingTailModel
    class Tail(base):
        def predict(self, U, is_train=False, second=True, *, Z=None, admission_only=False, linear=()):
            ix = U[:, 0].astype(int)
            fields = tuple(a[ix] for a in all_fields)
            if admission_only:
                assert not second
                return p[ix], fields
            return self.from_fields(p[ix], fields, second)

        def prefix_admission(self, U, Z, prefix_r=64, *, linear=()):
            ix = U[:, 0].astype(int)
            return np.minimum(1., p[ix]+.01), ix

        def finish_admission(self, cache, rows):
            ix = cache[rows]
            return p[ix], tuple(a[ix] for a in all_fields)

    opt = RPRHetKGOptimizer(build_problem("Microgrid-BESS-24"), arm)
    opt.problem.normalize = lambda x: x
    opt.active_basis = "box"
    opt.ref = np.ones(2)
    opt.tail_model = Tail(.25)
    opt.tail_model.tilt_cov = np.array([[.08, .02], [.02, .16]])
    opt.models = [SimpleNamespace(finish_variance=lambda arr, rows: arr[rows]) for _ in range(2)]
    opt.models[0].linear_terms = lambda Z: ()
    def predict(u, prefix, Z, cache, linear):
        cache.extend(v[8:].T)
        return f[8:], v[8:]+rng.uniform(0., .012, (1600, 2)), noise[8:]
    opt._objectives = predict

    rng = np.random.default_rng(100 + int(arm[1:], 2))
    paid_wins = pruned = 0
    count = 1608
    for i in range(52):
        f = rng.uniform(-.2, 1.25, (count, 2))
        p = rng.uniform(.2, 1., count)
        p[:8] = rng.uniform(.74, 1., 8) if i % 5 else .5
        if i == 1:
            # Force a winning repeat against tied zero-value openings.
            f[0], p[:8], p[8:] = .1, .72, 0.
        sol = solve(f[:8], p[:8])
        ids = np.repeat(np.arange(count), 4)
        b = np.tile([1, 2, 4, 8], count)
        v, noise = rng.uniform(0., .1, size=(2, count, 2))
        v[::13, 0] = 0.
        v[::19, 1] = 0.
        sd = updated_sd(v[ids], noise[ids], b[:, None])
        m = rng.normal(size=count)
        vm = rng.uniform(.01, 3., count)
        if i == 0:
            # All gains underflow, but log scores differ.
            p[8:] = .1
            m.fill(0.)
            vm.fill(1.e-6)
        if base is CrossingTailModel:
            wg = (1. if i == 0 else rng.random())
            opt.tail_model.weights = np.array([wg, 1.-wg])
            vh = np.zeros(count) if i == 0 else np.full(count, .1)
            all_fields = m, rng.normal(size=count), vm, np.zeros(count), vh
        else:
            all_fields = m, vm
        pred = opt.tail_model.from_fields(p, all_fields)
        menu = Menu(ids, f[ids], sd, p[ids], pred.rho(np.array([1, 2, 4, 8])[:, None]).T.ravel(), b)
        ref, fast = _check_pruning(f[:8], p[:8], sol, menu, opt.scalar)
        if i == 0:
            assert np.all(ref.scores == 0.) and np.isfinite(ref.log_scores[ref.winner])
        pruned += fast.n_pruned
        paid_wins += int(ids[ref.winner] < 8)
        gain = StripGain(f[sol.indices], p[sol.indices])
        exact = gain(menu.means, sd)
        mono = gain(menu.means, sd, prefix=True)
        wider = gain(menu.means, sd + rng.uniform(0., .2, sd.shape), prefix=True)
        assert np.all(exact <= mono + 1.e-13) and np.all(mono <= wider + 1.e-13)
        markov = markov_admission(menu.admission)
        assert np.all(T(menu.admission, menu.rho, .75) <= markov + 1.e-14)
        openings = ids >= 8
        assert np.all(fast.upper_bounds[openings] <= (markov*exact/b)[openings] + 2.e-12)
        state = SimpleNamespace(x=f[:8], f=f[:8], v=v[:8], noise=noise[:8], p=p[:8],
                                horizons=(1, 2, 4, 8), solution=sol,
                                pred={"tail": opt.tail_model.predict(np.arange(8)[:, None], second=False)})
        _check_screen(opt, state, np.arange(8, count)[:, None], menu, ref)
    assert paid_wins > 0
    if not opt.scalar:
        assert pruned > 0


def test_strip_dominated_insertion_and_closed_markov_atoms():
    from .analytic_switch_v8 import StripGain, analytic_switch_score, T, markov_admission

    f = np.array([[0., .50], [.1, .45], [.895, .001], [.9, 0.]])
    p = np.array([1., .76, .75, .90])
    sol = solve(f, p)
    np.testing.assert_array_equal(sol.indices, np.arange(4))
    xy = np.array([[.899999, .001001]])
    sd = np.zeros_like(xy)
    score = analytic_switch_score(f, p, sol, 4, xy[0], sd[0], 1., 0.)
    # Removing site 2 extends density .502 over a former .418 strip.
    assert score > .0100305811
    assert score <= StripGain(f, p)(xy, sd)[0]
    prob = np.array([0., .1, .75, .9, 1.])
    for rho in (0., 1.e-10, .5, 1.):
        assert np.all(T(prob, rho, .75) <= markov_admission(prob) + 1.e-15)


def test_admission_and_hinge_order():
    from .analytic_switch_v8 import T, T_upper, K

    # Include both sides of the jump at (p,rho)=(c,0).
    rng = np.random.default_rng(104)
    p = np.r_[0., 1., .75, np.nextafter(.75, 0.), np.nextafter(.75, 1.),
              rng.uniform(size=6000)]
    lo, hi = np.sort(rng.uniform(size=(2, len(p))), axis=0)
    lo[:5] = 0.
    hi[:5] = [1., 1., .5, 1.e-10, .99999]
    assert np.all(T(p, lo, .75) <= T_upper(p, hi) + 1.e-14)
    low = p < .75
    assert np.all(T_upper(p[low], hi[low]) <= p[low] + 1.e-14)
    for t in (.75, rng.uniform(.01, .99, len(p))):
        assert np.all(K(p, lo, t) <= K(p, hi, t) + 1.e-13)


def test_convex_switch_envelope_and_deletions():
    from .analytic_switch_v8 import (Menu, T, K, _cell_excess, certain_insertion_bounds,
                                     insertion_endpoints, envelope_upper, score_menu_with_pruning)

    rng = np.random.default_rng(101)
    atoms = np.array(list(product([0., .72, .75, .88, 1.], [0., .34, .99999, 1.])))
    a, r = atoms.T
    n = len(a)
    for trial in range(64):
        k = trial % 9
        f = np.column_stack((np.sort(rng.uniform(-.15, .97, k)),
                             np.sort(rng.uniform(-.15, .97, k))[::-1]))
        p = rng.choice([.75, .76, .88, .91, 1.], k)
        mean, sd = rng.uniform(-.1, 1.1, 2), rng.uniform(.07, .35, 2)
        if trial == 1:
            # Dominator at index 2 is removed. B_R(c) exceeds V.
            f = np.array([[0., .50], [.1, .45], [.895, .001], [.9, 0.]])
            p = np.array([1., .76, .75, .90])
            mean, sd = np.array([.899999, .001001]), np.zeros(2)
        elif k and trial % 4 == 0:
            mean, sd = f[0], np.zeros(2)
        sol = solve(f, p)
        for site in [len(p), *sol.indices[:1]]:
            keep = sol.indices[sol.indices != site]
            d = sol.lower if site == len(p) else sol.deletion_values[site]
            front, prob = f[keep], p[keep]
            a0, a1 = certain_insertion_bounds(front, prob, mean[None], sd[None], deletion=d)
            assert 0. <= a0[0] <= a1[0]
            if trial == 1 and site == len(p):
                assert a0[0] > .0004
            for q, endpoint in [(.75, a0), (1., a1)]:
                direct = _switch_reference(f, p, sol, site, mean, sd, q, 0., 1) + sol.lower - d
                assert abs(endpoint[0] - direct) < 1.e-12
                cell = _cell_excess(front[None], prob[None], mean[None], sd[None],
                                    np.array([q]), np.zeros(1), np.array([d]), .25)
                assert abs(endpoint[0] - cell[0]) < 1.e-14
            menu = Menu(np.full(n, site), np.tile(mean, (n, 1)), np.tile(sd, (n, 1)),
                        a, r, np.tile([1, 2, 4, 8], n//4))
            endpoints = insertion_endpoints(f, p, sol, menu)
            np.testing.assert_allclose(endpoints, np.tile([a0, a1], (1, n)), atol=1.e-14, rtol=0.)
            full = score_menu_with_pruning(f, p, sol, menu, prune=False)
            chord = a0*T(a, r, .75) + (a1-a0)*K(a, r, .75)/.25
            assert np.all(chord >= full.scores*menu.b + sol.lower - d - 1.e-12)
            exact_upper = envelope_upper(f, p, sol, menu, endpoints, exact=True)
            assert np.all(exact_upper >= full.scores)
            split = insertion_endpoints(f, p, sol, menu, split=True)
            if len(sol.indices):
                assert len(split) == 5
                for knot, value in zip((.8125, .875, .9375), split[2:]):
                    mid = _switch_reference(f, p, sol, site, mean, sd, knot, 0., 1) + sol.lower - d
                    np.testing.assert_allclose(value, mid, atol=1.e-12, rtol=0.)
                slopes = np.diff(np.stack((split[0], *split[2:], split[1])), axis=0)
                assert np.all(np.diff(slopes, axis=0, prepend=0.) >= -1.e-12)
            tighter = envelope_upper(f, p, sol, menu, split, exact=True)
            assert np.all(tighter >= full.scores) and np.all(tighter <= exact_upper)
            floor = np.median(tighter)
            staged = envelope_upper(f, p, sol, menu, split, exact=True, floor=floor, q=ndtri(a))
            retained = tighter >= floor-1.e-12
            np.testing.assert_array_equal(staged[retained], tighter[retained])
            assert np.all(staged[~retained] < floor-1.e-12)
            assert np.all(staged >= full.scores)
            menu.rho = (r + 1.)/2.
            assert np.all(envelope_upper(f, p, sol, menu, endpoints) >= full.scores)
            assert np.all(envelope_upper(f, p, sol, menu, split) >= full.scores)


def test_shared_strip_axes_and_floor():
    from .analytic_switch_v8 import StripGain

    rng = np.random.default_rng(101)
    front = np.array([[.12, .65], [.5, .45], [.81, .08]])
    gain = StripGain(front, np.array([.75, .92, 1.]))
    means = rng.uniform(-.15, 1.1, (72, 2))
    floor = np.array([.01, .02, .04, .08])
    for shared in ((0,), (1,), (0, 1), ()):
        sd = rng.uniform(0., .3, (len(means), 4, 2))
        sd[:8] = 0.
        for axis in shared:
            sd[:, :, axis] = sd[:, :1, axis]
        for prefix in (True, False):
            full = np.column_stack([gain(means, s, prefix=prefix) for s in sd.transpose(1, 0, 2)])
            joint = gain.horizons(means, sd, prefix=prefix)
            np.testing.assert_allclose(joint, full, atol=1.e-14, rtol=0.)
            partial = gain.horizons(means, sd, prefix=prefix, floor=floor)
            assert np.all(partial >= full-1.e-14)
            np.testing.assert_array_equal(partial >= floor, full >= floor)
        monotone = np.sort(sd, axis=1)
        for nh in range(1, 5):
            h = np.array([1, 2, 4, 8])[:nh]
            ref = gain.horizons(means, monotone[:, :nh], prefix=True) / h
            np.testing.assert_allclose(gain.prefix_max(means, monotone[:, :nh], h),
                                       ref.max(axis=1), atol=1.e-14, rtol=0.)


def _fixture(m):
    """Fixed-parameter lattice fixture from ParentCacheProbe, in raw units."""
    from s_hetmoo_v2.woodbury_reml import recondition_woodbury_reml_model

    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37,
              41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89]
    d = len(primes)
    x = np.floor(11 * np.mod(np.arange(1, m + 99)[:, None] * np.sqrt(primes), 1.)) / 10
    base = SimpleNamespace(basis_type="box", y_shift=.3, y_scale=1.2, z_center=np.full(d, .5),
                           dim=d, log_sf2=0., log_slin2=-1.,
                           log_phi=np.log(.05 + .2 * np.cos(np.arange(d)/3)**2),
                           psi_mean=np.zeros(d + 1), psi_std=np.ones(d + 1), sel_var_cols=[0, 1],
                           beta_eta=np.array([-2., .1, -.3]), c_kappa=1., jitter=1e-6,
                           ell_reml_hom=0., eta_bounds=(-6., 1.))
    n = 1. + (np.arange(m) % 7 == 0)
    y = np.sin(np.arange(m) * .42)
    sse = .1 * (n - 1)
    model = recondition_woodbury_reml_model(base, x[:m], n, y, sse)
    return model, x, n, y, sse


@pytest.mark.parametrize("m", [30, 120, 300])
def test_fixed_hyperparameter_edits_and_screening(m):
    from .surrogate_v8 import CachedWoodburyGP
    from s_hetmoo_v2.woodbury_reml import recondition_woodbury_reml_model

    base, x, n, y, ss = _fixture(m)
    cache = CachedWoodburyGP(base)
    legacy = CachedWoodburyGP(base, legacy_train_shortcut=True)
    nr, yr, sr = n.copy(), y.copy(), ss.copy()
    nr[3] += 1
    yr[3] = .7
    sr[3] += 2*(y[3] - .7)**2
    for counts, means, sse in ((nr, yr, sr), (np.r_[nr, 1.], np.r_[yr, .2], np.r_[sr, 0.])):
        train, query = x[:len(counts)], x[m+1:]
        full = recondition_woodbury_reml_model(base, train, counts, means, sse)
        cache.recondition(train, counts, means, sse)
        legacy.recondition(train, counts, means, sse)
        assert cache.fallback_count == legacy.fallback_count == 0
        assert cache.L_inv_T.flags.c_contiguous
        np.testing.assert_array_equal(cache.L_inv_T, cache.L_inv.T)
        for field in ("C_inv_1", "denom_1", "P_diag", "beta0", "Py", "L_inv", "cov_beta_eta",
                      "ell_reml", "eta_std_train"):
            np.testing.assert_allclose(getattr(cache, field), getattr(full, field), atol=1e-9, rtol=0)
        np.testing.assert_allclose(cache.L @ cache.L_inv, np.eye(len(train)), atol=1e-9, rtol=0)
        np.testing.assert_allclose(cache.W, full.L_inv.T @ full.L_inv, atol=1e-9, rtol=0)
        np.testing.assert_allclose(cache.predict_mean(query), full.predict_mean(query),
                                   atol=1e-9, rtol=0)
        np.testing.assert_allclose(cache.train_posteriors_and_lodo()[:2],
                                   full.predict_mean(train), atol=1e-9, rtol=0)
        np.testing.assert_allclose(legacy.train_posteriors_and_lodo(),
                                   full.train_posteriors_and_lodo(), atol=1e-11, rtol=0)
        gap = np.max(np.abs(cache.train_posteriors_and_lodo()[0]
                            - legacy.train_posteriors_and_lodo()[0]))
        assert cache.legacy_mean_gap == pytest.approx(gap, abs=1e-12) and gap > 1e-8
        mu, exact = cache.predict_mean(query)
        prev = np.inf
        for r in (0, 16, 64, len(counts) + 1):
            bound_mu, bound = cache.predict_mean_and_var_bound(query, r)
            np.testing.assert_allclose(bound_mu, mu, atol=1e-11, rtol=0)
            assert np.all(bound >= exact - 1e-12) and np.all(bound <= prev + 1e-12)
            prev = bound
        np.testing.assert_allclose(prev, exact, atol=1e-12, rtol=0)


def test_normalized_ratio_and_complete_batch_likelihood():
    from .surrogate_v8 import CachedWoodburyGP, CrossingTailModel, crossing_log_ratio

    tau, za = .25, ndtri(.05)
    for z, b, k in [(-1.45, .28, -.36), (.8, -.7, .42), (0., .17, 0.)]:
        def side(indicator):
            return exp(crossing_log_ratio(z, b, k, za, 1, indicator))

        mass = (side(0) * quad(_phi, -np.inf, -z, epsabs=1e-13, epsrel=1e-13)[0]
                + side(1) * quad(_phi, -z, np.inf, epsabs=1e-13, epsrel=1e-13)[0])
        assert abs(mass - 1.) < 1e-12

    base, x, n, y, ss = _fixture(15)
    gp = CachedWoodburyGP(base)
    obs = [np.array([m]) if count == 1 else m + np.array([-1., 1.]) * sqrt(s/2)
           for count, m, s in zip(n, y, ss)]
    model = CrossingTailModel(tau, alpha=.05).fit(gp, obs)
    sd = gp.y_scale * np.exp(gp.eta_std_train / 2)
    mu = y + np.linspace(-.2, .2, len(y))
    for b, k in [(0., 0.), (.37, -.16), (model.b, model.kappa)]:
        direct = 0.
        for m, s, draws in zip(mu, sd, obs):
            z = (m - tau) / s
            g = za + exp(k / 2) * (z - za + b)
            for datum in draws:
                sign = 1 if datum > tau else -1
                direct += log(_phi((datum - m) / s) / s * ndtr(sign*g) / ndtr(sign*z))
        assert abs(model.batch_log_likelihood(mu, b, k) - direct) < 1e-11
    u = x[:len(y)]
    pred = model.predict(u, is_train=True)
    for attr in ("pi", "qbar", "var_q", "experts"):
        np.testing.assert_allclose(getattr(pred, attr), getattr(model.predict(u), attr),
                                   rtol=0, atol=1e-9)
    assert np.all(pred.var_q >= .25 * np.diff(pred.experts, axis=1).ravel()**2 - 1e-12)
    by_endpoint = []
    for weight in ([1., 0.], [0., 1.]):
        model.weights = np.array(weight)
        by_endpoint.append(model.predict(u, is_train=True))
    g, t = by_endpoint
    np.testing.assert_allclose(pred.qbar, (g.qbar + t.qbar)/2, atol=1e-12, rtol=0)
    np.testing.assert_allclose(pred.pi, (g.pi + t.pi)/2, atol=1e-12, rtol=0)
    np.testing.assert_allclose(pred.var_q, (g.var_q + t.var_q)/2 + (g.qbar - t.qbar)**2/4,
                               atol=1e-12, rtol=0)
    lam = pred.var_q / (pred.qbar * (1 - pred.qbar))
    for b in (1, 2, 4, 8):
        np.testing.assert_allclose(pred.rho(b)**2, b*lam/(1 + (b - 1)*lam), atol=1e-13, rtol=0)


def test_dpotri_projections_match_triangular_solves():
    from . import surrogate_v8 as sur

    for m in (65, 120, 300):
        base, x, n, y, ss = _fixture(m)
        K = sur._matern52_and_derivs(x[:m], base.log_sf2, base.log_slin2,
                                     base.log_phi, base.z_center)[0]
        args = K, n, y, ss, base.eta_std_train
        ref = sur.reml._reml_primitives(*args)
        for work in (None, sur._REMLWork(y)):
            fast = sur._reml_primitives(*args, work=work)
            for got, expected in zip(fast[:4], ref[:4]):  # ell, P, Py, C_inv
                np.testing.assert_allclose(got, expected, atol=1.e-11, rtol=0.)
        ell, W, lam = sur._reml_primitives(*args, work=work, gradient=True)
        np.testing.assert_allclose(ell, ref[0], atol=1.e-11, rtol=0.)
        np.testing.assert_allclose(W, ref[1] - np.outer(ref[2], ref[2]), atol=1.e-11, rtol=0.)
        np.testing.assert_array_equal(lam, ref[4])


@pytest.mark.parametrize("m", [64, 72])
@pytest.mark.parametrize("basis", ["box", "spectral"])
def test_fast_reml_fit_matches_parent(basis, m):
    from .surrogate_v8 import fast_fit_woodbury_reml_model
    from s_hetmoo_v2.woodbury_reml import fit_woodbury_reml_model

    rng = np.random.default_rng(100)
    x = rng.random((m, 24))
    n = rng.integers(2, 6, m).astype(float)
    var = np.exp(-2 + 4*(x[:, 0]-.5))
    y = np.sin(x[:, 0]*6) + .6*x[:, 1] + rng.normal(size=m)*np.sqrt(var/n)
    ss = rng.chisquare(n-1)*var
    args = x, n, y, ss, basis
    warm = None
    for _ in range(2):
        parent = fit_woodbury_reml_model(*args, warm_state=warm)
        fast = fast_fit_woodbury_reml_model(*args, warm_state=warm)
        assert parent.sel_var_cols and parent.sel_var_cols == fast.sel_var_cols
        for field in ("log_sf2", "log_slin2", "log_phi", "beta_eta", "ell_reml", "ell_reml_hom"):
            # Large fits use dpotri even in cold starts. Verify the resulting
            # optimizer parameters and both likelihoods, including warm refits.
            atol = 1.e-8 if m <= 64 else 1.e-7
            np.testing.assert_allclose(getattr(fast, field), getattr(parent, field), atol=atol, rtol=0.)
        warm = dict(basis_type=basis, sel_var_cols=parent.sel_var_cols,
                    hom_params=np.r_[parent.log_sf2, parent.log_slin2, parent.log_phi, parent.beta_eta[0]])


def test_tilt_retry_has_identical_objective_at_change_of_coordinates():
    from . import surrogate_v8 as sur

    base, _, n, y, ss = _fixture(15)
    data = [[m] if count == 1 else [m - sqrt(s/2), m + sqrt(s/2)]
            for count, m, s in zip(n, y, ss)]
    attempts = []
    minimize = sur.minimize

    def retry(fun, x, **kwargs):
        assert fun(x)[0] == pytest.approx(0., abs=1.e-12)
        result = minimize(fun, x, **kwargs)
        attempts.append(result)
        return result

    gp = sur.CachedWoodburyGP(base)
    healthy = sur.CrossingTailModel(.25).fit(gp, data)
    step = sur._tilt_step
    with patch.object(sur, "minimize", retry), patch.object(
            sur, "_tilt_step", lambda *args: step(*args) if attempts else None):
        tail = sur.CrossingTailModel(.25).fit(gp, data)
    assert not tail.first_fit_success and tail.fit_success
    assert len(attempts) == 1 and attempts[0].fun < 0.
    assert tail.fit_cost == pytest.approx(healthy.fit_cost, abs=1.e-10)
    assert tail.fit_gradient < 1.e-7


def test_overflowing_newton_trial_backtracks_to_same_mode():
    """The longer Microgrid profile encountered an overflowing trial tilt."""
    from . import surrogate_v8 as sur

    args = np.array([[.2]]), np.zeros(1), np.ones(1), np.ones(1), ndtri(.05), np.zeros(3)
    ref = sur._tilt_newton(*args)
    step = sur._tilt_step
    initial = [np.array([0., 0., -2048.])]
    with patch.object(sur, "_tilt_step", lambda *a: initial.pop() if initial else step(*a)):
        x, cost, grad, _, failure = sur._tilt_newton(*args)
    assert failure is None and max(abs(grad)) < 1.e-9
    assert abs(cost-ref[1]) < 1.e-10
    np.testing.assert_allclose(x, ref[0], atol=1.e-9, rtol=0.)


@pytest.mark.parametrize("m", [15, 30, 120])
def test_newton_matches_original_penalized_likelihood(m):
    from . import surrogate_v8 as sur

    base, _, n, y, ss = _fixture(m)
    data = [[a] if count == 1 else [a - sqrt(s/2), a + sqrt(s/2)]
            for count, a, s in zip(n, y, ss)]
    gp = sur.CachedWoodburyGP(base)
    model = sur.CrossingTailModel(.25).fit(gp, data)
    sd = np.exp(.5 * model._h)
    z0 = (gp.train_posteriors_and_lodo()[0] - .25)/sd
    d = gp._nugget()
    P = gp.W - np.outer(gp.a, gp.a)/gp.D
    R = (np.diag(d) - np.outer(d, d)*P) * np.outer(gp.y_scale/sd, gp.y_scale/sd)
    scale = 1./np.sqrt(np.r_[np.maximum(R.diagonal(), 1.e-12), m, m])
    def objective(x):
        w, b, k = (x*scale)[:-2], x[-2]*scale[-2], x[-1]*scale[-1]
        s, za, E = np.exp(k/2), model.za, model._events
        z = z0 + R @ w
        g = za + s*(z-za+b)
        dz, dg = sur._ratio_gradient(z, g, n, E)
        cost = .5 * (w @ (R @ w) + (s*b/.75)**2 + (k/.6)**2 - k)
        cost -= sur.crossing_log_ratio(z, b, k, za, n, E).sum()
        grad = np.r_[R @ w - R @ (dz+s*dg), s*s*b/.75**2 - s*dg.sum(),
                     .5*((s*b/.75)**2-1.-dg @ (g-za)) + k/.6**2]
        return cost, grad*scale
    ref = sur.minimize(objective, np.zeros(m+2), jac=True, method="L-BFGS-B",
                       options=dict(maxiter=200, ftol=1.e-15, gtol=1.e-11))
    cost, grad = objective(np.r_[model._w, model.b, model.kappa]/scale)
    assert ref.success and model.fit_success
    assert abs(cost - ref.fun) <= 1.e-10 and abs(cost - model.fit_cost) <= 1.e-10
    assert np.max(abs(grad/scale)) < 1.e-7


def test_admission_against_conditional_two_dimensional_integral():
    from .surrogate_v8 import crossing_admission

    za, tau = ndtri(.05), .3
    for m, h, vm, vh, b, vb, cov in [(-.6, -1., .2, .28, -.1, .15, .08),
                                     (-.2, -2., .1, .74, .18, .32, -.04)]:
        def integrate(t):
            u = exp(-.5 * (h + sqrt(vh)*t))

            def conditional(w):
                mu, bm = m + sqrt(vm)*w, b + cov/sqrt(vm)*w
                return _phi(w) * ndtr((za - u*(mu - tau) - bm) / sqrt(vb - cov**2/vm))

            return _phi(t) * quad(conditional, -11., 11., epsabs=1e-12, epsrel=1e-12)[0]

        ref = quad(integrate, -11., 11., epsabs=1e-12, epsrel=1e-12)[0]
        assert abs(crossing_admission(m, h, vm, vh, b, vb, cov, tau, za) - ref) < 1e-9
    assert crossing_admission(-2., 0., 0., 0., 0., 0., 0., 0., za) == pytest.approx(1.)
    assert crossing_admission(-1., 0., 0., 0., 0., 0., 0., 0., za) == pytest.approx(0.)
    # Deterministic conditional location with a step between Hermite nodes.
    for trial in (-2., 2.):
        value = crossing_admission(trial, .01, 0., 1., za-trial, 0., 0., 0., za)
        assert abs(value - ndtr(np.sign(trial)*.01)) < 1e-12


def test_admission_16_against_48_and_quadrature():
    from .surrogate_v8 import crossing_admission

    za = ndtri(.05)
    for m, h, vm, vh, b, vb, cov in [
        (-.9, -1., .2, .28, -.1, .15, .08),
        (-.5, -2., .1, .74, .18, .32, -.04),
        (za, .01, .001, 1., 0., 0., 0.),
        (za, .01, 1.e-9, 1., 0., 0., 0.),
        (-za, -.01, 1.e-7, 1., 2.*za, 1.e-8, 0.),
        (-30., -2., .03, .03, .1, .02, 0.),
        (30., -2., .03, .03, -.1, .02, 0.),
    ]:
        def density(t):
            u = exp(-.5 * (h + sqrt(vh)*t))
            return _phi(t) * ndtr((za - b - m*u) / sqrt(vm*u*u + 2*u*cov + vb))

        root = (-2.*log((za-b)/m) - h)/sqrt(vh) if (za-b)*m > 0. else 0.
        points = [root + s*10.**i for i in range(-6, 1) for s in (-1., 0., 1.)]
        ref = quad(density, -11., 11., points=points, epsabs=1.e-13, epsrel=1.e-13)[0]
        args = m, h, vm, vh, b, vb, cov, 0., za
        fast, regular = (crossing_admission(*args, order=o) for o in (16, 48))
        assert max(abs(fast-ref), abs(regular-ref), abs(fast-regular)) <= 1.e-10


def test_prequential_telescope_and_owen_second_moment():
    from .surrogate_v8 import CrossingTailModel, probit_moments

    model = CrossingTailModel(0.)
    evidence = np.ones(2)
    rng = np.random.default_rng(102)
    for i in range(100):
        probs = rng.uniform(.02, .98, size=2)
        event = bool(rng.integers(2))
        evidence *= probs if event else 1 - probs
        model.observe(probs, event)
        np.testing.assert_allclose(model.weights, evidence / evidence.sum(), atol=1e-12, rtol=0)
        g, t, agg = model.losses
        np.testing.assert_allclose([g, t, agg], -np.log(np.r_[evidence, evidence.mean()]),
                                   atol=1e-11, rtol=0)
        assert agg <= min(g, t) + log(2.) + 1e-12
    x, w = roots_hermitenorm(160)
    w = w / sqrt(2*pi)
    for m, v in product([-7., -1.4, 0., 1., 7.], [0., .01, .8, 2., 5.]):
        values = ndtr(m + sqrt(v)*x)
        np.testing.assert_allclose(probit_moments(m, v), [w @ values, w @ values**2],
                                   atol=1e-10, rtol=0)


def test_poincare_single_and_mixture_tails():
    from . import surrogate_v8 as sur

    rng = np.random.default_rng(102)
    n = 6400
    m = rng.uniform(-40., 40., n)
    v = 10.**rng.uniform(-14., 3., n)
    v[::7] = 0.
    pi = rng.uniform(size=n)
    # Close to q=1, one ulp lost from q2 before division changes rho.
    m[1], v[1] = 5.721703388609512, 1.4593580267524908e-5
    q, q2 = sur.probit_moments(m, v)
    with patch.object(sur, "owens_t", side_effect=AssertionError("Owen in bound")):
        first, second = sur.probit_poincare(m, v)
    np.testing.assert_array_equal(q, first)
    assert np.all(second >= q2-1.e-14)
    np.testing.assert_array_equal(second[v == 0.], q2[v == 0.])

    def check(model, fields):
        exact = model.from_fields(pi, fields, active_only=True)
        with patch.object(sur, "owens_t", side_effect=AssertionError("Owen in bound")):
            lazy = model.from_fields(pi, fields, second=False)
            upper = model.poincare_bounds(pi, fields)
            saved = model.poincare_bounds(pi, fields, cache=lazy.nodes)
        assert lazy.var_q is None
        for pred in (upper, saved):
            np.testing.assert_array_equal(pred.qbar, exact.qbar)
            assert np.all(pred.var_q >= exact.var_q - 1.e-14)
            for b in [1, 2, 4, 8]:
                assert np.all(pred.rho(b) >= exact.rho(b)-1.e-14)
        rows = rng.choice(n, 37, replace=False)
        survivor = model.from_fields(pi[rows], tuple(a[rows] for a in fields), active_only=True,
                                     cache=upper.nodes, rows=rows)
        np.testing.assert_allclose(survivor.var_q, exact.var_q[rows], atol=1.e-14, rtol=0.)

    check(sur.SECTPTailAdapter(.25), (m, v))
    model = sur.CrossingTailModel(.25)
    assert model.moment_order == 10
    model.b, model.kappa = -.27, .22
    model.tilt_cov = np.array([[.2, -.06], [-.06, .09]])
    fields = m, rng.normal(size=n), v, rng.normal(size=n), rng.uniform(0., .45, n)
    for wg in (0., .41, 1.-1.e-13, 1.):
        model.weights = np.array([wg, 1.-wg])
        check(model, fields)


def test_prefix_admission_signs_atoms_and_tiny_weights():
    from . import surrogate_v8 as sur

    rng = np.random.default_rng(103)
    n = 240
    tau, za = .25, ndtri(.05)
    mg, mt = rng.normal(size=(2, n))
    mg[::5], mt[::7] = tau, tau
    vm = rng.uniform(.04, .9, n)
    vm[::11] = 0.
    prefix = vm+rng.uniform(0., 1., n)
    prefix[::3] = vm[::3]
    h, vh = rng.normal(size=n), rng.uniform(.0, 1., n)
    vh[::4] = 0.
    sectp = sur.SECTPTailAdapter(tau)
    zeta = mg - tau + za
    exact = ndtr(np.clip((za-zeta) / np.sqrt(np.maximum(vm, 1.e-10)), -10., 10.))
    bound = sectp.admission_bound((zeta, np.maximum(prefix, 1.e-10)))
    assert np.all(bound >= exact-1.e-13)
    assert np.all(bound[zeta < za] == 1.)

    crossing = sur.CrossingTailModel(tau)
    pg = sur.crossing_admission(mg, h, vm, vh, 0., 0., 0., tau, za, order=16)
    for b, vb in [(za-.1, .3), (za, .2), (za, 0.), (.2, .1)]:
        crossing.b = b
        crossing.tilt_cov = np.diag([vb, .2])
        pt = sur.crossing_admission(mt, h, vm, vh, b, vb, 0., tau, za, order=16)
        for wg in (0., 5.e-13, .58, 1.-5.e-13, 1.):
            crossing.weights = np.array([wg, 1.-wg])
            exact = np.clip(wg*pg + (1.-wg)*pt, 0., 1.)
            bound = crossing.admission_bound((mg, mt, prefix, h, vh))
            assert np.all(bound >= exact-1.e-13)
            assert np.all(bound[mg < tau] >= wg-1.e-14)
            if za > b:
                assert np.all(bound >= 1.-wg-1.e-14)
    # Both experts still enter exact admission for arbitrarily small
    # positive weights. Compare with the two separate quadrature calls.
    for wg in (5.e-13, .58, 1.-5.e-13):
        crossing.weights = np.array([wg, 1.-wg])
        with patch.object(sur, "_inverse_sd", wraps=sur._inverse_sd) as shared:
            exact = crossing._admission((mg, mt, vm, h, vh))
        np.testing.assert_array_equal(exact, np.clip(wg*pg+(1.-wg)*pt, 0., 1.))
        assert [call.args[-1] for call in shared.call_args_list] == [16, 8]


@pytest.mark.parametrize("arm", ["A00", "A10", "A01", "A11"])
def test_lazy_paid_and_fitted_prefix_menu(arm):
    from . import surrogate_v8 as sur
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem

    m = 96
    base, x, n, y, ss = _fixture(m)
    observations = [[a] if count == 1 else [a - sqrt(s/2), a + sqrt(s/2)]
                    for count, a, s in zip(n, y, ss)]
    opt = RPRHetKGOptimizer(build_problem("Microgrid-BESS-24"), arm)
    opt.models = [sur.CachedWoodburyGP(base) for _ in range(3)]
    opt.problem.normalize = lambda u: u
    opt.ref = np.ones(2)
    opt.deterministic = np.array([True, False])
    opt._sync_arrays = lambda: (x[:m], x[:m], n, np.column_stack((y, y, y)), ss)
    model = opt.tail_model.fit(opt.models[2], observations)
    with patch.object(sur, "owens_t", side_effect=AssertionError("eager paid moments")):
        state = opt._paid(int(n.sum()), (1, 2, 4, 8))
    assert state.pred["tail"].var_q is None
    pool = np.random.default_rng(102).random((1600, x.shape[1]))
    sample = pool[:84]
    rows = np.arange(3, 84, 2)
    with patch.object(model.gp, "_kernel", wraps=model.gp._kernel) as kernel:
        bound, cache = model.prefix_admission(sample, sample, prefix_r=64)
        actual, fields = model.finish_admission(cache, rows)
        assert kernel.call_count == 1
    expected = model.predict(sample)
    assert np.all(bound >= expected.pi - 1.e-13)
    np.testing.assert_allclose(actual, expected.pi[rows], atol=1.e-13, rtol=0.)
    for got, full in zip(fields, expected.fields):
        np.testing.assert_allclose(got, full[rows], atol=1.e-12, rtol=0.)
    raw = opt.menu_for(state, pool)
    paid = model.predict(x[:m], is_train=True)
    np.testing.assert_array_equal(raw.rho[:m*4].reshape(m, 4),
                                  np.column_stack([paid.rho(b) for b in state.horizons]))
    full, _ = _check_pruning(state.f, state.p, state.solution, raw, opt.scalar)
    _check_screen(opt, state, pool, raw, full)


PROBLEMS = ("ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2")


@pytest.mark.parametrize("basis", ["box", "spectral"])
def test_candidate_draws_match_parent(basis):
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem, parent

    rng = np.random.default_rng(102)
    for name in PROBLEMS:
        problem = build_problem(name)
        opt = RPRHetKGOptimizer(problem)
        opt.active_basis = basis
        assert opt.cfg.n_candidates == 1600
        opt.models = [SimpleNamespace(log_phi=rng.normal(size=problem.dim)) for _ in range(3)]
        x = problem.denormalize_to_int(rng.random((47, problem.dim)))
        pred = {key: rng.normal(size=len(x)) for key in ("mu1", "mu2", "m_zeta")}
        for front in ([], [1, 3, 8]):
            opt._key_to_idx = {tuple(row): i for i, row in enumerate(x.tolist())}
            left, right = (np.random.default_rng(100) for _ in range(2))
            expected = parent.SHetKGOptimizer._generate_candidates(opt, x, pred, front, left)
            got = opt._generate_candidates(x, pred, front, right)
            assert opt._n_generated == 1600
            assert np.array_equal(got, expected)
            assert left.bit_generator.state == right.bit_generator.state
            assert all(tuple(row) not in opt._key_to_idx for row in got.tolist())


@pytest.mark.parametrize("changed", ["opening_scores", "repeat_scores"])
def test_parent_replay_detects_level_shift_without_rank_reversal(changed):
    from .optimizer_v8 import _Replay

    replay = _Replay()
    for cached in (False, True):
        for field in ("opening_scores", "repeat_scores"):
            value = [.11, .21] if cached and field == changed else [.10, .20]
            replay.record(cached, 1, field, value)
        replay.record(cached, 1, "action", [1])
    result = replay.summary(1)
    assert result["discrete_identical"] is True and result["rank_inversions"] == 0
    assert result["numerically_equivalent"] is False and result["identical"] is False
    assert result["first_divergence"]["field"] == changed
    for kind in ("opening", "repeat"):
        assert result[f"max_{kind}_score_error"] == pytest.approx(.01 if changed == kind+"_scores" else 0.)


def test_parent_replay_detects_inline_discovery_repeat_shift():
    from .optimizer_v8 import CacheOnlyParentReplay, build_problem, parent, parent_equivalence

    run = CacheOnlyParentReplay.run
    changed = []

    def shifted_run(opt, seed):
        where = parent.np.where

        def shift_efi(*args):
            scores = where(*args)
            # Change only the cached parent's masked EFI vector, leaving
            # all predictive fields and the ordering of repeat sites intact.
            if (sum(opt._n) == 25 and len(args) == 3 and scores.shape == (19,)
                    and np.isscalar(args[2]) and args[2] == 0.):
                rank = np.argsort(scores)
                assert scores[18] > 0.
                scores[18] += 1.e-6
                np.testing.assert_array_equal(np.argsort(scores), rank)
                changed.append(18)
            return scores

        with patch.object(parent.np, "where", shift_efi):
            return run(opt, seed)

    with patch.object(CacheOnlyParentReplay, "run", shifted_run):
        match = parent_equivalence(build_problem("ED-Staff-24"), budget=80, seed=100)
    assert changed == [18]
    assert match["discrete_identical"] is True and match["rank_inversions"] == 0
    assert match["numerically_equivalent"] is False and match["identical"] is False
    assert match["first_divergence"]["field"] == "repeat_scores"
    assert match["first_divergence"]["step"] == 25
    assert match["max_repeat_score_error"] == pytest.approx(1.e-6, abs=1.e-12)


@pytest.mark.parametrize("name", PROBLEMS)
def test_parent_replay(name):
    from .optimizer_v8 import build_problem, parent_equivalence

    match = parent_equivalence(build_problem(name), budget=80, seed=100)
    assert match["identical"], match["first_divergence"]
    assert match["discrete_identical"] and match["numerically_equivalent"]
    assert max(match["max_opening_score_error"], match["max_repeat_score_error"]) <= 1.e-9
    assert match["events_compared"] >= 2 * 80
    assert match["parent"]["total_evals"] == match["cached"]["total_evals"] == 80


@pytest.mark.parametrize("name", PROBLEMS)
@pytest.mark.parametrize("arm", ["A00", "A10", "A01", "A11", "A11-Commit"])
def test_paid_runs_and_real_menus(name, arm):
    from .optimizer_v8 import RPRHetKGOptimizer, TIMERS, build_problem
    from .analytic_switch_v8 import score_menu_with_pruning

    checked = []

    def verify_first_menu(opt, state):
        regime = bool(len(state.solution.indices))
        if regime in checked:
            return
        # Recompute all proposals including any skipped by the variance bound.
        raw = opt.menu_for(state, state.proposals)
        full, fast = _check_pruning(state.f, state.p, state.solution, raw, opt.scalar)
        _check_screen(opt, state, state.proposals, raw, full)
        if regime and False not in checked:
            # Repeat the real opening menu with paid eligibility suppressed.
            from dataclasses import replace
            prob = np.minimum(state.p, .74)
            other = replace(state, p=prob, solution=solve(state.f, prob))
            alternate = opt.menu_for(other, state.proposals)
            _check_screen(opt, other, state.proposals, alternate,
                          _check_pruning(other.f, prob, other.solution, alternate, opt.scalar)[0])
            checked.append(False)
        np.testing.assert_array_equal(state.origins,
                                      raw.site_ids[fast.top_openings] - len(state.p))
        pool = (state.proposals if state.polish is None else
                np.vstack((state.proposals, state.polish)))
        all_jobs = opt.menu_for(state, pool)
        ref = score_menu_with_pruning(state.f, state.p, state.solution, all_jobs,
                                      prune=False, scalar=opt.scalar)
        # Parent polish includes its three origins. A raw and a polished
        # copy of one design can have distinct row numbers after rebatching.
        sites = np.vstack((state.x, pool))
        np.testing.assert_array_equal(sites[state.menu.site_ids[state.winner]],
                                      sites[all_jobs.site_ids[ref.winner]])
        assert state.menu.b[state.winner] == all_jobs.b[ref.winner]
        assert abs(state.score - ref.scores[ref.winner]) < 1e-12
        checked.append(regime)

    callback = verify_first_menu if arm != "A11-Commit" else None
    opt = RPRHetKGOptimizer(build_problem(name), arm, 70, trace_checkpoints=(35, 70),
                            on_decision=callback)
    result = opt.run(100)
    e = result.extra
    assert bool(checked) == (callback is not None)
    if arm == "A11":
        assert set(checked) == {True, False}
    assert result.total_evals == e["n_init"] + e["n_seq_explore"] + e["n_seq_rep"] == 70
    assert [r["evals"] for r in result.trace] == [35, 70]
    assert e["n_init"] == e["n_init_unique"] + len(e["anchors"]) == 22
    assert [a["step"] for a in e["audit_events"]] == [47, 58]
    assert [r["spent"] for r in e["refits"]] == [22, 37, 52, 67, 70]
    assert set(e["wall_breakdown"]) == set(TIMERS)
    assert sum(e["wall_breakdown"].values()) == pytest.approx(result.wall_time_sec)
    paid = {a["step"] for a in e["audit_events"]}
    for job in e["per_decision"]:
        assert job["b"] in (1, 2, 4, 8) and job["b"] <= job["horizon_limit"]
        assert job["delivered"] == (job["b"] if arm == "A11-Commit" else 1)
        assert job["n_generated"] == 1600 and job["n_origins"] == 3
        block = set(range(job["step"], job["step"] + job["delivered"]))
        assert not paid.intersection(block)
        paid.update(block)
    assert paid == set(range(e["n_init"] + 1, 71))
    if arm in ("A10", "A11", "A11-Commit"):
        assert e["fit_nonconverged_count"] == 0
        assert max(r["gradient"] for r in e["tail_fits"]) < 1.e-7
        assert len(e["prequential"]) == 70 - e["n_init"]
        assert e["expert_logloss_agg"] <= min(e["expert_logloss_G"],
                                               e["expert_logloss_T"]) + log(2.) + 1e-10


def test_dev_seed_allowlist():
    from .optimizer_v8 import DEV_SEEDS, check_seed

    assert DEV_SEEDS == [100, 101, 102, 103, 104]
    with pytest.raises(ValueError):
        check_seed(300)


@pytest.fixture(scope="module", autouse=True)
def protected_trees_unchanged():
    base = Path(__file__).resolve().parents[1]
    paths = [base / name for name in (
        "benchmarks", "engineering_cases", "baselines", "phase0_tan_errata", "data",
        "s_hetmoo_v2", "s_hetmoo_v3", "s_hetmoo_v4", "s_hetmoo_v5", "s_hetmoo_v6",
        "s_hetmoo_v7", "s_hetmoo_v7_1", "s_hetmoo_v7_2")]
    paths.extend((base / "cluster").glob("fh_hetkg*_dev_20261227"))
    assert len(paths) == 20
    def snapshot():
        tracked = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=no", "--",
             *(str(path.relative_to(base)) for path in paths)], cwd=base)
        assert not tracked, tracked.decode("utf-8")
        # Include untracked historical source bundles and ignored artifacts.
        return {file: (stat.st_size, stat.st_mtime_ns)
                for path in paths for file in path.rglob("*")
                if file.is_file() for stat in [file.stat()]}

    before = snapshot()
    with patch.object(sys, "dont_write_bytecode", True):
        yield
    assert snapshot() == before


# Pass 4 REML
def test_objective_gls_and_constraint_covariance():
    from .surrogate_v8 import CachedWoodburyGP

    base, x, n, y, ss = _fixture(120)
    objective = CachedWoodburyGP(base, need_var_cov=False)
    constraint = CachedWoodburyGP(base)
    n[3] += 1
    y[3] -= .1
    ss[3] += .02
    for counts, means, sse in ((n, y, ss), (np.r_[n, 1.], np.r_[y, .5], np.r_[ss, 0.])):
        train = x[:len(counts)]
        with patch.object(np.linalg, "inv", side_effect=AssertionError("objective Fisher inverse")):
            objective.recondition(train, counts, means, sse)
        constraint.recondition(train, counts, means, sse)
        assert objective.fallback_count == constraint.fallback_count == 0
        assert objective.cov_beta_eta is None
        for field in ("P_diag", "Py", "ell_reml", "beta0"):
            np.testing.assert_allclose(getattr(objective, field), getattr(constraint, field),
                                       atol=1.e-12, rtol=0.)
        np.testing.assert_allclose(objective.log_var_z(train, variance=False),
                                   constraint.log_var_z(train)[0], atol=1.e-12, rtol=0.)
        P = constraint.W - np.outer(constraint.a, constraint.a) / constraint.D
        lam = np.exp(constraint.eta_std_train) / counts
        info = .5 * np.outer(lam, lam) * (P * P) + np.diag(.5 * (counts - 1.))
        H = constraint._features(train)
        expected = base.c_kappa * np.linalg.inv(H.T @ info @ H + np.diag([.001, .08, .08]))
        np.testing.assert_allclose(constraint.cov_beta_eta, expected, atol=1.e-12, rtol=0.)


def test_shared_linear_kernel_and_reml_symmetry():
    from . import surrogate_v8 as sur

    base, x, *_ = _fixture(96)
    gps = [sur.CachedWoodburyGP(base) for _ in range(3)]
    query = x[96:]
    linear = gps[0].linear_terms(query)
    rows = np.arange(1, len(query), 3)
    for j, gp in enumerate(gps):
        gp.log_slin2 += j
        for ix in (slice(None), rows):
            z = query[ix]
            for shared, alone in zip(gp._kernel(z, *(a[ix] for a in linear)), gp._kernel(z)):
                np.testing.assert_allclose(shared, alone, atol=1.e-13, rtol=0.)
    z = np.random.default_rng(101).random((625, 24))
    args = z, .2, -2., np.full(24, -.5), z.mean(axis=0)
    actual = sur._matern52_and_derivs(*args, work=sur._REMLWork(z[:, 0]))
    for a, b in zip(actual[:4], sur.reml._matern52_and_derivs(*args)[:4]):
        np.testing.assert_allclose(a, a.T, atol=1.e-13, rtol=0.)
        np.testing.assert_allclose(a, b, atol=1.e-13, rtol=0.)


def test_reml_projection_workspace_and_homoscedastic_fit():
    from . import surrogate_v8 as sur

    rng = np.random.default_rng(101)
    x = rng.random((72, 12))
    y = np.sin(4*x[:, 2]) + .1*rng.normal(size=len(x))
    n = np.full(len(x), 3.)
    ss = .04*rng.chisquare(n - 1.)
    work = sur._REMLWork(y)
    for a in (-.2, .1, -.2):
        params = x, a, -2., np.full(x.shape[1], -1.), x.mean(axis=0)
        got = sur._matern52_and_derivs(*params, work=work)
        for value, ref in zip(got, sur.reml._matern52_and_derivs(*params)):
            np.testing.assert_allclose(value, ref, atol=1.e-13, rtol=0.)
        args = got[0], n, y, ss, np.full(len(n), a - 2.)
        fast = sur._reml_primitives(*args, work=work)
        for value, ref in zip(fast[:6], sur.reml._reml_primitives(*args)[:6]):
            np.testing.assert_allclose(value, ref, atol=1.e-11, rtol=0.)
    parent = sur.reml.fit_woodbury_reml_model(x, n, y, ss, use_heteroscedastic=False)
    fast = sur.fit_woodbury_reml_model(x, n, y, ss, use_heteroscedastic=False)
    assert fast.sel_var_cols == parent.sel_var_cols == []
    for field in ("log_sf2", "log_slin2", "log_phi", "beta_eta", "ell_reml", "ell_reml_hom",
                  "L_inv", "Py", "P_diag", "cov_beta_eta"):
        np.testing.assert_allclose(getattr(fast, field), getattr(parent, field), atol=1.e-7, rtol=0.)


# Pass 4 runner
def test_runner_stage_a1_manifest_and_dev_only_seeds():
    import json
    from tempfile import TemporaryDirectory
    from . import runner_v8 as runner
    from cluster.rpr_hetkg_v8_dev_20261228 import build_v8_stageA1_pilot as builder

    assert runner.DEV_SEEDS == (100, 101, 102, 103, 104)
    with TemporaryDirectory(dir=builder.OUT_DIR) as tmp:
        builder.main(["--output-dir", tmp])
        base = Path(tmp) / "manifests"
        panel = builder.load_panel(base / "stageA1_130_runs.json")
        canary = builder.load_panel(base / builder.CANARY_MANIFEST.name)
        assert len(canary["items"]) == 1
        assert canary["items"][0]["item_key"] == "ED-Staff-24|B300|A11|s100"
        runner.main(["--manifest", str(base / builder.CANARY_MANIFEST.name), "--verify-only"])
        assert panel["v8_source_sha256"] == runner.V8_SOURCE_SHA256
        cells = ("ED-Staff-24", "Microgrid-BESS-24", "Het-RZDT2")
        expected = set(product(cells, (300, 800), ("A00", "A10", "A01", "A11"), range(100, 105)))
        expected.update(product(cells[:2], (800,), ("A11-Commit",), range(100, 105)))
        assert len(panel["items"]) == len(expected) == 130
        assert {(i["problem"], i["budget"], i["method"], i["seed"]) for i in panel["items"]} == expected
        plans = [json.loads(s) for s in (Path(tmp) / "stageA1_16_tasks.jsonl").read_text(
            encoding="utf-8").splitlines()]
        assert len(plans) == 16
        covered = []
        for i, task in enumerate(plans):
            assert task["allowed_nodes"] == ["slurm_node001", "slurm_node003", "slurm_node004", "slurm_node005"]
            assert f"--shard-index {i} --num-shards 16" in task["cmd"]
            covered.extend(range(*runner.shard_range(panel, i, 16)))
        assert covered == list(range(130))
    for seed in (99, 105, 100.0, "100", *range(300, 320)):
        with pytest.raises(ValueError):
            runner.run_single_experiment("Het-RZDT2", 30, "A11", seed)
        panel["items"][-1]["seed"] = seed
        with pytest.raises(ValueError):
            builder.tasks(panel)


def test_runner_stage_a1_smoke_and_shard_receipt():
    import json
    from tempfile import TemporaryDirectory
    from . import runner_v8 as runner
    from cluster.rpr_hetkg_v8_dev_20261228 import build_v8_stageA1_pilot as builder

    item = dict(idx=0, item_key="Het-RZDT2|B50|A11-Commit|s100", problem="Het-RZDT2",
                method="A11-Commit", budget=50, seed=100, n_oos=1000)
    panel = dict(items=[item])
    with TemporaryDirectory(dir=builder.OUT_DIR) as tmp:
        root = Path(tmp)
        row, = runner.read_shard(panel, 0, 1, root, resume=True)
        with patch.object(runner, "run_single_experiment", side_effect=AssertionError("duplicate spending")):
            verified, = runner.read_shard(panel, 0, 1, root, resume=True)
        assert row["n_init"] + row["n_seq_rep"] + row["n_seq_explore"] == row["total_evals"] == 50
        assert row["n_audits"] == 1 and row["n_unique_designs"] + row["n_replications"] == 50
        assert row["true_hv"] > 0 and row["hv"] == row["hv_feas"]/row["true_hv"]
        assert row["cvr"] == row["n_viol"]/row["n_rec"]
        assert type(row["both_islands"]) is bool
        assert row["u_beta_certified"] == (0. if row["fallback"] else row["u_beta"])
        assert verified["offline_rescore_parent_selector"]["two_cover"]["hv"] == row["hv"]
        assert verified["offline_rescore_parent_selector"]["parent"]["n_rec"] > 0
        assert verified["cache_rebuilds"] == verified["admission_unresolved_count"] == 0
        receipt = root / (runner.shard_tag(panel, 0, 1) + ".done.json")
        done = json.loads(receipt.read_text(encoding="utf-8"))
        receipt.write_text(json.dumps(dict(done, v8_source_sha256="wrong")), encoding="utf-8")
        with pytest.raises(ValueError, match="receipt"):
            runner.read_shard(panel, 0, 1, root)


def test_runner_operational_paired_oos():
    from . import runner_v8 as runner

    with patch.object(runner, "_oos_metrics", wraps=runner._oos_metrics) as evaluator:
        row = runner.run_single_experiment("Microgrid-BESS-24", 28, "A11", 100)
    assert evaluator.call_count == 1
    prob, sets, draws, seed = evaluator.call_args.args
    assert prob.name == "Microgrid-BESS-24" and (draws, seed) == (1000, 920100)
    assert len(sets) == 2 and row["oos_evals"] == len(np.unique(np.vstack(sets), axis=0))*1000
    assert row["total_physical_evals"] == 28 + row["oos_evals"]
    assert row["hv"] == row["oos_hv_strict"] and row["cvr"] == row["n_oos_viol"]/row["n_rec"]
    assert row["n_oos_viol"] == sum(p > .05 for p in row["oos_viol_probs"])


# Pass 4 regret
def test_regret_batch_contiguous_draws_against_cubic():
    rng = np.random.default_rng(102)
    for m in (1, 9, 30, 72):
        f = rng.uniform(-.05, .99, size=(52, m, 2))
        p = rng.uniform(.75, 1., size=f.shape[:2])
        x = np.arange(m)/m
        f[:12] = np.column_stack((x, x[::-1]))
        f[12:30] = np.round(f[12:30], 1)
        p[20:32, ::2] = .75
        p[32:44] = 1.
        p[44:] = .5
        values = solve_robust_pareto_batch(f, p)
        oracle = [solve_robust_pareto_cubic(a, b).lower for a, b in zip(f, p)]
        np.testing.assert_allclose(values, oracle, atol=1.e-12, rtol=0.)


@pytest.mark.parametrize("tile_actions", [False, True])
def test_regret_sharded_cli_matches_quick_monolithic(capsys, tmp_path, monkeypatch, tile_actions):
    """Exercise the CLI on five small real states, keeping the full nested quick grid."""
    import json
    from . import stageA0_verify as verify
    from .analytic_switch_v8 import Menu

    # Bound unit-test runtime by replaying five frozen A11 decisions from a
    # short pilot. Keep paid and new actions, all horizons and the real winner.
    run = verify._profile_policy
    inputs = verify._reference_inputs

    def pilot(opt, seed):
        states = verify.FrozenStates(44)
        result = run(verify.RPRHetKGOptimizer(opt.problem, "A11", 44, on_decision=states), seed)
        opt.on_decision.records = states.records
        return result

    def compact(opt, s):
        menu, chosen, *rest = inputs(opt, s)
        rows = np.unique(np.r_[:8, len(menu.b)-8:len(menu.b), chosen])
        menu = Menu(**{k: a[rows] for k, a in vars(menu).items()})
        return (menu, int(rows.searchsorted(chosen)), *rest)

    monkeypatch.setattr(verify, "_profile_policy", pilot)
    monkeypatch.setattr(verify, "_reference_inputs", compact)
    estimates = []
    report = verify._reference_report

    def capture(s, menu, chosen, values, power):
        estimates.append(values.copy())
        return report(s, menu, chosen, values, power)

    monkeypatch.setattr(verify, "_reference_report", capture)
    snapshots, shards = tmp_path/"frozen", tmp_path/"shards"
    out = tmp_path/"out.json"
    cfg = ["--quick", "--problem", "Het-RZDT2", "--seed", "102"]
    verify.main([*cfg, "--stage", "regret"])
    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    expected = [r["A0.3b"] for r in lines if "A0.3b" in r]
    verify.main([*cfg, "--stage", "save-snapshots", "--snapshot-dir", str(snapshots)])

    def no_replay(*args, **kwargs):
        raise AssertionError("regret workers must not rerun A11")

    monkeypatch.setattr(verify, "RPRHetKGOptimizer", no_replay)
    merge = [*cfg, "--stage", "merge-regret", "--snapshot-dir", str(snapshots),
             "--shard-dir", str(shards), "--out-json", str(out)]
    for i in range(5):
        source = snapshots/f"Het-RZDT2_s102_frac{i}.npz"
        meta = json.loads(source.with_suffix(".json").read_text(encoding="utf-8"))
        assert meta["n_actions"] == expected[i]["actions"]
        width = meta["n_actions"]
        cut = width // 2
        intervals = [(0, cut), (cut, width)] if tile_actions else [(0, width)]
        if tile_actions and i == 0:
            for first, last in ((-1, cut), (cut, cut), (cut, width+1)):
                with pytest.raises(ValueError, match="action"):
                    verify.main(["--quick", "--stage", "regret-shard", "--snapshot-file", str(source),
                                 "--scramble-range", "0:4", "--action-start", str(first),
                                 "--action-end", str(last), "--out-file", str(shards/"bad.npz")])
        for first, last in intervals:
            bounds = (["--action-start", str(first), "--action-end", str(last)]
                      if tile_actions else [])
            a, b = (shards/f"{k}{i}_{first}.npz" for k in "ab")
            verify.main(["--quick", "--stage", "regret-shard", "--snapshot-file", str(source),
                         "--scramble-start", "4", "--scramble-end", "8",
                         *bounds, "--out-file", str(a)])
            if i == 4 and last == width:
                with pytest.raises(ValueError, match="Missing"):
                    verify.main(merge)
            verify.main([*cfg, "--stage", "regret-shard", "--snapshot-dir", str(snapshots),
                         "--fraction-idx", str(i), "--scramble-range", "0:4",
                         *bounds, "--out-file", str(b)])
            for path, start in ((a, 4), (b, 0)):
                with np.load(path) as tile:
                    assert (tile["action_start"], tile["action_end"]) == (first, last)
                    np.testing.assert_array_equal(tile["estimates"],
                                                  estimates[i][start:start+4, :, first:last])
    verify.main(merge)
    assert len(estimates) == 10
    for full, tiled in zip(estimates[:5], estimates[5:]):
        np.testing.assert_array_equal(full.view(np.uint64), tiled.view(np.uint64))
    result = json.loads(out.read_text(encoding="utf-8"))
    assert result["fractions"] == expected
    assert result["regret"] == lines[-1]["regret"]
    with np.load(shards/"b4_0.npz") as data:
        extra = dict(data)
    if tile_actions:
        extra["action_start"] += 1
        extra["action_end"] += 1
    np.savez(shards/"extra.npz", **extra)
    with pytest.raises(ValueError, match="duplicate"):
        verify.main(merge)
    for field in ("spent", "n_actions"):
        np.savez(shards/"extra.npz", **{**extra, field: extra[field]+1})
        with pytest.raises(ValueError, match="metadata"):
            verify.main(merge)



@pytest.mark.parametrize("name", PROBLEMS)
def test_polish_screen_real_pool_and_empty_survivors(name):
    from . import surrogate_v8 as sur
    from .optimizer_v8 import RPRHetKGOptimizer, build_problem
    from .analytic_switch_v8 import score_menu_with_pruning, T, expected_area

    seen = []

    def compare(opt, state):
        if seen or len(state.horizons) < 4:
            return
        pool = state.polish
        menu = opt.menu_for(state, pool, include_paid=False)
        full = score_menu_with_pruning(state.f, state.p, state.solution, menu, prune=False)
        opt._state = state
        floor = opt._best_raw
        scores = opt._score_explore_candidates(pool)
        full_bound = (T(menu.admission, menu.rho, .75)
                      * expected_area(menu.means, menu.sds) / menu.b).max()
        assert opt._polish_counts[-1] >= full_bound
        expected = full.scores.reshape(len(pool), -1).max(axis=1)
        assert abs(max(floor, scores.max()) - max(floor, expected.max())) < 1.e-12
        assert np.all(expected[np.isneginf(scores)] < floor - 1.e-12)
        if opt._polished is not None:
            live, out = opt._polished
            ids = live.site_ids - len(state.p) - len(state.proposals)
            rows = ids*len(state.horizons) + np.searchsorted(state.horizons, live.b)
            kept = np.isfinite(out.scores)
            np.testing.assert_allclose(out.scores[kept], full.scores[rows[kept]], rtol=0., atol=1.e-12)
            if expected.max() >= floor:
                assert rows[out.winner] == full.winner
        opt._best_raw = 1.e10
        with patch.object(sur, "owens_t", side_effect=AssertionError("eager second moment")):
            assert np.all(np.isneginf(opt._score_explore_candidates(pool)))
        assert opt._polished is None
        assert opt._polish_counts[-1] >= full_bound
        opt._state, opt._best_raw = None, floor
        seen.append(len(pool))

    RPRHetKGOptimizer(build_problem(name), "A11", 32, on_decision=compare).run(100)
    assert seen and seen[0] >= 3


def test_coarse_prefix_and_occupied_cells():
    from .analytic_switch_v8 import StripGain, _axis, _insertion_cells, updated_sd

    rng = np.random.default_rng(104)
    h = np.array([1, 2, 4, 8])
    means = rng.uniform(-.1, 1.2, (264, 2))
    v, noise = rng.uniform(0., .04, (2, len(means), 2))
    v[:64] = 0.
    noise[64:96] = 0.
    sd = updated_sd(v[:, None], noise[:, None], h[:, None])
    for k in (9, 36):
        f = np.column_stack((np.linspace(.01, .93, k), np.linspace(.96, .03, k)))
        p = rng.uniform(.75, 1., k)
        means[:k] = f
        gain = StripGain(f, p)
        full = (gain.horizons(means, sd, prefix=True) / h).max(1)
        coarse = gain.coarse_bound(means, sd[:, -1], 0.)
        assert np.all(coarse + 1.e-13 >= full)
        for floor in (.001, .04, .25):
            fast = gain.prefix_max(means, sd, h, floor)
            assert np.all(fast + 1.e-13 >= full)
            np.testing.assert_array_equal(fast >= floor, full >= floor)
        wx, wy = [_axis(np.broadcast_to(f[:, j], (len(means), k)), means[:, j], sd[:, 0, j], j == 1)[0]
                  for j in range(2)]
        rows, i, j = np.nonzero((wx[:, :, None] != 0.) & (wy[:, None, :] != 0.))
        got, mass = _insertion_cells(f, p, means, sd[:, 0], None, .25)[:2]
        np.testing.assert_array_equal(got, rows)
        np.testing.assert_array_equal(mass, wx[rows, i]*wy[rows, j])


def test_large_prefix_variance_completion():
    from .surrogate_v8 import CachedWoodburyGP

    base = _fixture(300)[0]
    gp = CachedWoodburyGP(base)
    query = np.random.default_rng(103).random((639, 24))
    cache = []
    mean, ub = gp.predict_z(query, 64, cache)
    ref_mean, ref_v = base.predict_mean(query)
    rows = np.arange(0, len(query), 2)
    np.testing.assert_allclose(mean, ref_mean, atol=1.e-11, rtol=0.)
    np.testing.assert_allclose(gp.finish_variance(cache[0], rows), ref_v[rows], atol=1.e-11, rtol=0.)
    assert np.all(ub >= ref_v - 1.e-12)


def test_stage_a1_verdict_strict_pairs_and_offline_reports(tmp_path):
    import json
    from cluster.rpr_hetkg_v8_dev_20261228 import analyze_v8_dev_on_hpc as analyzer

    records = []
    for p, b in analyzer.build.CELLS:
        rz = p == "Het-RZDT2"
        arms = [*analyzer.FACTORIAL, analyzer.PARENT, *analyzer.EXTERNAL]
        if b == 800 and not rz:
            arms.append("A11-Commit")
        for m, seed in product(arms, range(100, 105)):
            live = m == "A11"
            r = dict(problem=p, budget=b, method=m, seed=seed, hv=1. if live else .6,
                     u_beta=.55 if live else .5, n_rec=7, n_oos_viol=0 if live else 1,
                     both_islands=(live or seed >= 102) if rz else None,
                     wall_time_sec=99., _item_key=f"{p}|B{b}|{m}|s{seed}")
            if m in analyzer.worker.ARMS:
                r.update(fallback=False, u_beta_certified=r["u_beta"], **dict.fromkeys(analyzer.COUNTS, 0))
                r["offline_rescore_parent_selector"] = dict(two_cover=r.copy(), parent=r.copy())
            records.append(r)
    assert len(records) == 310
    full = analyzer._evaluate(records)
    assert full["STAGE_A1_SURVIVAL_VERDICT"] == "PASS"
    assert full["pooled_A11_B800"]["n"] == 15
    assert len(full["factorial"]) == 6 and sum(map(len, full["offline_rescore_parent_selector"].values())) == 26
    assert full["cells"]["ED-Staff-24 B=800"]["SHetKG"]["cvr_exact"] == "1/7"
    assert "STAGE_A1_SURVIVAL_VERDICT: PASS" in analyzer._markdown(dict(valid=310, cohorts={}, **full))
    # One high utility seed can lift the mean while leaving a zero LOO difference.
    for r in records:
        if r["method"] == "A11":
            r["wall_time_sec"] = 100.
            if r["problem"] == "ED-Staff-24" and r["budget"] == 800:
                r.update(u_beta=.6 if r["seed"] == 100 else .5, hv=.6)
    fail = analyzer._evaluate(records)
    assert fail["STAGE_A1_SURVIVAL_VERDICT"] == "FAIL" and not fail["pooled_A11_B800"]["under_100"]
    checks = fail["gates"]["ED-Staff-24 B=800"]["checks"]
    assert checks["utility"] and not checks["loo_SHetKG"] and not checks["loo_A11-Commit"]
    assert not checks["hv"]
    with pytest.raises(ValueError, match="310"):
        analyzer._evaluate(records[:-1])
    with pytest.raises(ValueError, match="Duplicate"):
        analyzer._evaluate(records+[records[0]])
    records[0]["seed"] = 300
    with pytest.raises(ValueError, match="development"):
        analyzer._evaluate(records)
    with pytest.raises(SystemExit) as error:
        analyzer.main(["--manifest", str(tmp_path/"absent.json"), "--out-dir", str(tmp_path)])
    assert error.value.code == 1
    missing = json.loads((tmp_path/"stageA1_certified_summary.json").read_text(encoding="utf-8"))
    assert not missing["complete"] and missing["STAGE_A1_SURVIVAL_VERDICT"] == "FAIL"
    assert "gates" not in missing


def test_offline_batch_hull_and_no_gcc_fallback():
    import shutil
    from . import _batch_dp_c_v8 as offline

    rng = np.random.default_rng(100)
    x = np.arange(100) / 100
    chain = np.column_stack((x, x[::-1]))
    cases = [
        (np.empty((2, 0, 2)), np.empty((2, 0))),
        (np.array([[[.2, .1]], [[.3, 1.]], [[.1, .1]]]), np.array([[.95], [1.], [.74]])),
        (np.array([[[.1, .1], [.2, .2]]]), np.array([[.76, 1.]])),
        (rng.uniform(-.2, 1.2, (64, 100, 2)), rng.uniform(.65, 1., (64, 100))),
        (rng.integers(-2, 13, (32, 100, 2))/10., rng.choice([.75, .95, 1.], (32, 100))),
        (np.repeat(chain[None], 8, axis=0), np.vstack((
            rng.uniform(.75, 1., (6, 100)), np.ones(100), np.full(100, np.nextafter(1., 0.))))),
    ]
    # Exercise the wide hull on 483 eligible sites, including near ties.
    x = np.arange(483)/483.
    f = np.broadcast_to(np.column_stack((x, x[::-1])), (3, 483, 2))
    p = rng.uniform(.75, 1., (3, 483))
    p[1] = np.nextafter(1., 0.)
    p[2] = .9 + rng.uniform(-1.e-14, 1.e-14, 483)
    cases.append((f, p))
    # All predecessors tied at x=0 have zero intercept but distinct slopes
    # into site 60. This forces a hull of collinear lines, beyond direct scan.
    tied = chain.copy()
    tied[:60, 0] = 0.
    cases.append((tied[None], np.full((1, 100), .75)))
    assert (offline._load() is not None) == (shutil.which("gcc") is not None)
    for f, p in cases:
        ids = solve(f[0], p[0]).indices
        expected = solve_robust_pareto_batch(f, p)
        actual = offline.solve_batch(f, p, ids)
        np.testing.assert_allclose(actual, expected, atol=1.e-12, rtol=0.)
        with patch.object(offline, "_load", return_value=None):
            np.testing.assert_array_equal(offline.solve_batch(f, p, ids), expected)


def test_regret_snapshot_witness_and_legacy_reconstruction(tmp_path):
    from . import stageA0_verify as verify
    from .analytic_switch_v8 import Menu

    f, p = np.array([[.1, .1], [.2, .2]]), np.array([.76, 1.])
    s = SimpleNamespace(f=f, p=p, spent=40, solution=solve(f, p), score=.2)
    states = SimpleNamespace(budget=300, records=[(0., None, s)])
    args = SimpleNamespace(problem="Het-RZDT2", seed=100, quick=True, snapshot_dir=tmp_path)
    menu = Menu([0, 1], f, f, p, [.5, .5], [1, 1])
    inputs = (menu, 0, [f, f], f, f, np.eye(2))
    with patch.object(verify, "_reference_inputs", return_value=inputs):
        verify._save_snapshots(args, states, 3, 8)
    path = verify._snapshot_path(args, 0)
    with patch.object(verify, "hull", wraps=verify.hull) as hull:
        _, saved, _ = verify._read_snapshot(path, args, 0, 3, 8, for_shard=True)
        hull.assert_not_called()
        np.testing.assert_array_equal(saved.solution.indices, [1])
        with np.load(path) as snapshot:
            legacy = {k: snapshot[k] for k in snapshot.files if k != "witness_ids"}
        np.savez(path, **legacy)
        _, restored, _ = verify._read_snapshot(path, args, 0, 3, 8, for_shard=True)
        hull.assert_called_once()
        np.testing.assert_array_equal(restored.solution.indices, [1])


def test_reflected_signal_row_6331_and_small_innovations():
    from . import surrogate_v8 as sur

    model = sur.SECTPTailAdapter(0.)
    m = np.array([-39.3540847021, 39.3540847021])
    v = np.full(2, 19.9174163525)
    pred = model.from_fields(model._admission(m, v), (m, v))
    np.testing.assert_allclose(pred.rho(1), .41538925, atol=1.e-7, rtol=0.)
    q, q2 = sur.probit_moments(m, v)
    np.testing.assert_allclose([q[0], q2[0]], [3.82579008e-18, 6.60133307e-19],
                               rtol=1.e-8, atol=0.)
    # Integrate the bivariate density over correlation to check variance
    # even when subtracting two Owen terms would round to zero.
    a, v = 15., .5
    ref = quad(lambda r: exp(-a*a/(1.+r))/(2.*pi*sqrt(1.-r*r)),
               0., v/(1.+v), epsabs=0., epsrel=1.e-11)[0]
    _, q2 = sur.probit_moments(a*-sqrt(1.+v), v)
    assert q2 == pytest.approx(ref + ndtr(-a)**2, rel=1.e-10, abs=0.)


def test_reflected_empty_front_winner_for_both_gaussian_endpoints():
    from . import surrogate_v8 as sur
    from .analytic_switch_v8 import Menu, score_menu_with_pruning

    a, v = np.array([8.6, 9.2]), np.array([9., 16.])
    m = a*np.sqrt(1.+v)
    f, p = np.array([[.8, .8]]), np.array([.4])
    s = ndtr(-a)
    rho = np.sqrt(1. - 2.*owens_t(a, 1./np.sqrt(1.+2.*v))/(s*(1.-s)))
    sectp, crossing = sur.SECTPTailAdapter(0.), sur.CrossingTailModel(0.)
    crossing.weights = np.array([1., 0.])
    fields = (m, m, v, np.zeros(2), np.zeros(2))
    for model, admission, params in ((sectp, sectp._admission(m, v), (m, v)),
                                     (crossing, crossing._admission(fields), fields)):
        pred = model.from_fields(admission, params, active_only=True)
        np.testing.assert_array_equal(pred.qbar, np.ones(2))
        np.testing.assert_allclose(pred.sbar, s, rtol=1.e-13, atol=0.)
        assert np.all(pred.experts[:, 0] == np.nextafter(1., 0.))
        np.testing.assert_allclose(pred.rho(1), rho, rtol=1.e-13, atol=0.)
        menu = Menu([1, 2], np.full((2, 2), .2), np.zeros((2, 2)), admission,
                    pred.rho(1), [1, 1])
        result = score_menu_with_pruning(f, p, solve(f, p), menu)
        np.testing.assert_allclose(result.log_scores, [-1165.3884, -535.9653],
                                   atol=5.e-5, rtol=0.)
        assert menu.site_ids[result.winner] == 2


def test_poincare_extreme_normalized_signals_and_mixtures():
    from . import surrogate_v8 as sur

    a, v = np.array(list(product(np.r_[np.arange(-30., 31.), -50., 50.],
                                 [0., 1.e-8, .01, .5, 9., 16., 100.]))).T
    m = a*np.sqrt(1.+v)
    p = np.full_like(a, .4)
    b = np.array([[1], [2], [4], [8]])
    def check(model, fields):
        exact = model.from_fields(p, fields).rho(b)
        upper = model.poincare_bounds(p, fields).rho(b)
        assert np.all((0. <= exact) & (exact <= 1.))
        assert np.all(upper >= exact - 1.e-13)
        return exact

    single = check(sur.SECTPTailAdapter(0.), (m, v))
    assert np.all(single[:, np.abs(a) == 50.] == 0.)
    crossing = sur.CrossingTailModel(0.)
    crossing.tilt_cov = np.array([[.2, -.06], [-.06, .09]])
    for w in (1.e-20, .41, 1.-1.e-13):
        crossing.weights = np.array([w, 1.-w])
        for tilted in (m, -m):
            check(crossing, (m, tilted, v, np.zeros_like(m), np.full_like(m, .2)))
