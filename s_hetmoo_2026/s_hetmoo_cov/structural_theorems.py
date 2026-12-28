"""Deterministic checks for the four structural results. No simulator calls.

Run from s_hetmoo_2026 with python -B -m s_hetmoo_cov.structural_theorems --quick.
Quick mode keeps every fixture and times each solver once.
"""
import argparse
from itertools import combinations, product
import json
from math import exp, pi, sqrt
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from threadpoolctl import threadpool_limits

from s_hetmoo_v3.fh_chv_kg import realized_utility
from s_hetmoo_v8.analytic_switch_v8 import K, T, analytic_switch_score
from s_hetmoo_v8.pareto_dp_v8 import (
    solve_robust_pareto_all_deletions as legacy,
    solve_robust_pareto_cubic as legacy_cubic,
)
from .coverage_dp import (
    coverage_and_deletions, evaluate_sharp_w, forbid_pair_value, realized_utilities,
    solve_coverage_all_deletions as sharp, solve_coverage_cubic_ref,
)


def _check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def _close(actual, expected, tol=1e-12):
    if not abs(actual - expected) <= tol:
        raise AssertionError((actual, expected, tol))


def verify_theorem1():
    """Integrate the fixture independently on a lattice of 100 equal cells."""
    sites = np.array([[2, 8], [3, 6], [5, 3], [5, 3], [8, 2], [6, 5]])
    grid = np.indices((10, 10)).reshape(2, -1).T
    cover = (sites[:, None] <= grid).all(2)
    max_error = 0.
    for count, assignment in enumerate(product((-1, 0, 1), repeat=len(sites)), 1):
        state = np.array(assignment)
        use = state >= 0
        f, ok = sites[use] / 10, state[use] == 1
        depth = cover[use].sum(0)
        success = cover[state == 1].any(0)
        u = realized_utilities(f, ok)
        expected = ((depth > 0), success, (depth == 1) & ~success, (depth >= 2) & ~success)
        for value, mask in zip((u.h_all, u.h_pos, u.b_excl, u.b_ge2), expected):
            _close(value, mask.mean(), 1e-14)
        _close(u.u_cov, (4*success.sum() - 3*expected[0].sum()) / 100, 1e-14)
        _close(u.redundancy_bonus, 3*expected[3].sum() / 100, 1e-14)
        _close(u.u_excl, (success.sum() - 3*expected[2].sum()) / 100, 1e-14)
        max_error = max(max_error, abs(u.u_excl - realized_utility(f, ok)),
                        abs(u.u_excl - (u.u_cov + u.redundancy_bonus)))
        _close(max_error, 0., 1e-14)

    f = np.array([[.9436, .8502], [.9432, .8504]])
    areas = (1 - f).prod(1)
    overlap = (1 - f.max(0)).prod()
    for actual, expected in zip((*areas, overlap), (.00844872, .00849728, .00843744)):
        _close(actual, expected, 1e-14)
    p = .78
    sol = legacy(f, [p, p])
    neutral = evaluate_sharp_w(f, [p, p], [0, 1])
    premium = 3 * (1 - p) * overlap
    _close(sol.lower, .0065897376, 1e-14)
    _close(neutral, .0010210272, 1e-14)
    _close(sol.lower - neutral, premium, 1e-14)
    _close(sol.lower, p * realized_utility(f, [True]*2)
           + (1-p) * realized_utility(f, [False]*2))
    _close(legacy(f, [.75, .75]).lower, .75 * overlap)
    mg = dict(sites=[211, 226], illustrative_p=p, areas=areas.tolist(), overlap=overlap,
              best_singleton=max(sol.deletion_values), legacy=sol.lower, neutral=neutral,
              bonus=premium)

    f, probs = np.array([[.1, .5], [.5, .1]]), np.array([.75, .9])
    base = legacy(f, probs)
    jump = base.lower - base.deletion_values[0]
    _close(jump, .075)
    args = f, probs, base, 0, f[0], np.zeros(2), .75
    _close(analytic_switch_score(*args, 0.), 0., 1e-14)
    weak = analytic_switch_score(*args, 1e-14)
    _close(weak, -jump / 2, 2e-15)
    curve = []
    for p in (.7499, .75, .7501):
        old, new = legacy(f, [p, .9]).lower, sharp(f, [p, .9]).value
        _close(old, .27 if p < .75 else .345 + .8 * (p - .75))
        _close(new, .27 + .8 * max(0., p - .75))
        curve.append(dict(p=p, legacy=old, coverage=new))
    return dict(assignments=count, max_error=max_error, mg=mg, jump=jump,
                weak_signal_limit=weak, threshold_curve=curve)


def _normal_integral(func, lower, cuts=()):
    # The omitted standard normal tails beyond 12 have total mass below 4e-33.
    return quad(lambda z: func(z) * exp(-.5 * z*z) / sqrt(2*pi),
                max(-12., lower), 12., points=cuts, epsabs=1e-15, epsrel=1e-12)[0]


def _ranking(r, vanishing):
    f = np.array([[.4, .6], [.6, .4], [.2, .7]])
    c, beta, area, overlap = .75, .25, .24, .16
    paid = r*r if vanishing else r
    zc = ndtri(c)
    g = zc - paid
    prior, other = ndtr(g), c + beta * sqrt(r)

    def posterior(z, a):
        return ndtr((g + a*z) / sqrt(1 - a*a))

    def cutoff(a):
        return paid / a - zc * a / (1 + sqrt(1 - a*a))

    ca, cb = cutoff(paid), cutoff(r)
    k = _normal_integral(lambda z: posterior(z, r) - c, cb)
    kd = _normal_integral(lambda z: ndtr((ndtri(other) + r*z) / sqrt(1-r*r)) - c,
                          (zc * sqrt(1-r*r) - ndtri(other)) / r)
    _close(float(K(prior, r, c)), k)
    _close(float(T(prior, r, c)), ndtr(-cb), max(2e-12, 3e-16 / r))
    _close(float(K(other, r, c)), kd)
    local, alt = area * k / beta, area * kd / beta
    base = legacy(f[:1], [prior])
    for j, p, expected in ((0, prior, local), (1, prior, local), (2, other, alt)):
        score = analytic_switch_score(f[:1], np.array([prior]), base, j, f[j], [0., 0.], p, r)
        _close(score, expected, 2e-12)

    def joint(z):
        pa, pb = posterior(z, paid), posterior(z, r)
        if z < cb:
            return 0.
        if z < ca:
            return area * (pb - c) / beta
        return (area - overlap) * (pa + pb - 2*c) / beta + overlap * max(pa, pb)

    for z in (-2., 0., .25, .7, 1., 1.25, 2.5, 5.):
        _close(legacy(f[:2], [posterior(z, paid), posterior(z, r)]).lower, joint(z))
    coupled = _normal_integral(joint, cb, [ca] if vanishing else [])
    if not vanishing:
        _close(coupled, 2*(area-overlap)*k/beta + overlap*(c*ndtr(-cb) + k))
    _check(alt > local and (coupled > alt or (vanishing and r == .01)), (r, coupled, alt, local))
    return dict(r=r, correlation=r if vanishing else 1., paid_loading=paid,
                simultaneous_threshold=ca, local_b=local, alternative_d=alt, coupled_b=coupled,
                relative_loss=1 - alt / max(alt, coupled))


def verify_theorem2():
    """Compare independent Gaussian integrals to v8 prices and pointwise optima."""
    fixed = [_ranking(r, False) for r in (.005, .001, .0001, .00001, .000001)]
    weak = [_ranking(r, True) for r in (.01, .001, .0001)]
    limit = .16 * .75 * ndtr(-1.)
    _close(fixed[-1]["coupled_b"], limit, 4e-8)
    _close(weak[-1]["coupled_b"], limit, 1e-5)
    return dict(fixed_correlation=fixed, vanishing_correlation=weak, limit=limit)


def verify_theorem3(trials=1000, seed=1703):
    """Finite martingales with unequal masses, varying supports and fixed geometry."""
    rng = np.random.default_rng(seed)
    min_gain, max_excess, clone_error = np.inf, -np.inf, 0.
    for trial in range(trials):
        n, k = rng.integers(1, 15), rng.integers(2, 7)
        beta = rng.uniform(.05, 1.)
        f = rng.uniform(-.2, 1.2, size=(n, 2))
        if trial % 3 == 0:
            f = f.round(1)
        weights = rng.dirichlet(np.ones(k))
        states = rng.uniform(max(0., 1 - 2*beta), 1., size=(k, n))
        p = weights @ states
        other = rng.random(n)
        current = sharp(f, p, beta).value
        i = rng.integers(n)
        fc, pc = np.vstack((f, f[i])), np.append(p, p[i])
        clone = sharp(fc, pc, beta).value
        ok = rng.random(n) < p
        realized = realized_utilities(f, ok, beta).u_cov
        duplicate = realized_utilities(fc, np.append(ok, ok[i]), beta).u_cov
        clone_error = max(clone_error, abs(current - clone), abs(realized - duplicate))
        diff = abs(current - sharp(f, other, beta).value)
        bound = np.maximum(1-f, 0.).prod(1) @ abs(p-other) / beta
        max_excess = max(max_excess, diff - bound)
        expected = weights @ [sharp(f, state, beta).value for state in states]
        min_gain = min(min_gain, expected - current)
        _check(max(clone_error, max_excess, -min_gain) <= 1e-12, (trial, seed))
    return dict(trials=trials, seed=seed, max_clone_error=clone_error,
                max_lipschitz_excess=max_excess, min_expected_gain=min_gain)


def _grid_reports(f):
    """Enumerate every strict path and its disjoint cells in integer area units."""
    order = sorted(range(len(f)), key=lambda j: f[j][0])
    for size in range(len(f)+1):
        for path in combinations(order, size):
            if not all(f[i][0] < f[j][0] and f[i][1] > f[j][1]
                       for i, j in zip(path, path[1:])):
                continue
            xs, ys = [sorted({10, *(f[i][d] for i in path)}) for d in (0, 1)]
            cells = []
            for x, right in zip(xs, xs[1:]):
                for y, top in zip(ys, ys[1:]):
                    cover = tuple(i for i in path if f[i][0] <= x and f[i][1] <= y)
                    if cover:
                        cells.append(((right-x)*(top-y), cover))
            yield path, cells


def _score_cells(cells, q):
    return sum(a * max(q[i] for i in cover) for a, cover in cells)


def _exhaustive():
    fixtures = (
        ((1, 2, 3, 4, 5, 6), (7, 6, 5, 4, 3, 2)),
        ((1, 2, 3, 4, 5, 6), (3, 7, 2, 6, 5, 1)),
        ((1, 2, 2, 4, 4, 6), (6, 6, 2, 7, 4, 4)),
    )
    archives = reports = deletions = 0
    for x, y in fixtures:
        points = list(zip(x, y))
        paths = dict(_grid_reports(points))
        # Dyadic normalization keeps integer comparisons exact even in binary64.
        f = 1. - (10 - np.array(points)) / 16
        scale = 16 * 16 * 8
        for q in product((0, 3, 5), repeat=6):
            values = {path: _score_cells(cells, q) for path, cells in paths.items()}
            best = max(values.values())
            deleted = tuple(max(v for path, v in values.items() if i not in path) for i in range(6))
            _check(coverage_and_deletions(x, y, q) == (best, deleted), (points, q))
            p = .75 + np.array(q) / 32
            for solver in (solve_coverage_cubic_ref, sharp):
                result = solver(f, p)
                witness = tuple(result.indices)
                _check(result.value * scale == best == values.get(witness)
                       and tuple(result.deletion_values * scale) == deleted,
                       (solver.__name__, points, q, result))
                _close(evaluate_sharp_w(f, p, witness), result.value, 1e-12)
            archives += 1
            reports += len(paths)
            deletions += 6
    _check((archives, reports, deletions) == (2187, 73629, 13122), "fixture counts")
    return dict(archives=archives, reports=reports, deletions=deletions)


def _pairs(trials=50):
    rng = np.random.default_rng(1704)
    queries = 0
    for trial in range(trials):
        n = rng.integers(3, 10)
        f = rng.integers(0, 10, (n, 2))
        if trial % 4 == 0:
            f = np.column_stack((np.arange(n), np.arange(n)[::-1]))
        q = rng.integers(0, 9, n).tolist()
        sol = sharp(f / 10, .75 + np.array(q) / 32)
        values = [(path, _score_cells(cells, q)) for path, cells in _grid_reports(f.tolist())]
        for i, j in combinations(range(n), 2):
            oracle = max(v for path, v in values if i not in path or j not in path)
            _close(forbid_pair_value(sol, i, j), oracle / 800)
            queries += 1
    return dict(pair_archives=trials, pair_queries=queries)


def _scaling(repeats):
    rng = np.random.default_rng(1705)
    rows = []
    for m in (25, 50, 100, 200, 400, 600):
        x = np.arange(1, m+1) / (m+1)
        for kind, f in (("chain", np.column_stack((x, 1-x))), ("cloud", rng.random((m, 2)))):
            p = rng.uniform(.75, 1., m)

            def timed(solver):
                times = []
                for _ in range(repeats):
                    start = perf_counter()
                    sol = solver(f, p)
                    times.append(1000 * (perf_counter() - start))
                return sol, float(np.median(times))

            cubic, t0 = timed(legacy_cubic)
            fast, t1 = timed(legacy)
            err = float(np.max(np.abs(cubic.deletion_values - fast.deletion_values)))
            _close(cubic.lower, fast.lower)
            _close(err, 0.)
            t2 = None
            if m <= 400:
                sol, t2 = timed(sharp)
                _close(evaluate_sharp_w(f, p, sol.indices), sol.value)
            rows.append(dict(m=m, geometry=kind, l2_cubic_ms=t0, l2_fast_ms=t1,
                             w_ms=t2, max_l2_deletion_error=err))
    return rows


def verify_theorem4_and_scaling(quick=False):
    """Time medians on fully eligible archives, including all deletion queries."""
    with threadpool_limits(1):
        repeats = 1 if quick else 3
        return dict(**_exhaustive(), **_pairs(), repeats=repeats, scaling=_scaling(repeats))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="One timing per solver and archive")
    parser.add_argument("--out-json", type=Path)
    args = parser.parse_args(argv)
    with threadpool_limits(1):
        result = dict(theorem1=verify_theorem1(), theorem2=verify_theorem2(),
                      theorem3=verify_theorem3(), theorem4=verify_theorem4_and_scaling(args.quick))
    report = json.dumps(result, indent=2, allow_nan=False)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
