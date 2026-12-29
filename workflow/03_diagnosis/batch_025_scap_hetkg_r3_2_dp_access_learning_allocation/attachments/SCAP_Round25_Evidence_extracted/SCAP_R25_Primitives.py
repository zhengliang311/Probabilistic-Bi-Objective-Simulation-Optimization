"""Independent finite fixtures for the original Round 25 source generators.

Run python -B -W error SCAP_R25_Primitives.py /path/to/fd00c45
Run only in the unpatched research checkout. No solver trajectories, simulator
calls, Slurm jobs, changes to the checkout, or confirmation data are required.
"""
import argparse
from itertools import combinations, combinations_with_replacement
import json
import os
from pathlib import Path
import platform
import sys

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
            "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS", "BLIS_NUM_THREADS"):
    os.environ[key] = "1"
sys.dont_write_bytecode = True

import numpy as np
import scipy
from scipy.special import ndtri
from threadpoolctl import threadpool_limits


def grid(f):
    """Lower-left corners of nonempty elementary cells and their complete cover."""
    bounds = [sorted({float(v) for v in c if v < 1} | {1.}) for c in f.T]
    for x, X in zip(bounds[0], bounds[0][1:]):
        for y, Y in zip(bounds[1], bounds[1][1:]):
            cover = {i for i, (a, b) in enumerate(f) if a <= x and b <= y}
            if cover:
                yield (X-x)*(Y-y), cover


def brute(f, p, cells):
    """Enumerate every eligible subset and integrate each legal antichain."""
    eligible = [i for i, (x, y) in enumerate(f) if x < 1 and y < 1 and p[i] >= .75]
    best = 0.
    for size in range(1, len(eligible)+1):
        for group in combinations(eligible, size):
            if any((f[i, 0]-f[j, 0])*(f[i, 1]-f[j, 1]) >= 0
                   for i, j in combinations(group, 2)):
                continue
            value = sum(a * max((4*p[i]-3 for i in group if i in cover), default=0.)
                        for a, cover in cells)
            best = max(best, value)
    return best


def independent_revelation(p, witness, scope, cells):
    """Explicitly remove each candidate from the fixed paid witness."""
    result = np.zeros_like(p)
    total = mass = 0.
    for area, cover in cells:
        active = cover.intersection(witness)
        top = max((4*p[i]-3 for i in active), default=0.)
        total += area*top
        mass += area
        gains = {}
        for i in cover:
            if scope[i]:
                backup = max((4*p[j]-3 for j in active if i != j), default=0.)
                gains[i] = max(0., p[i] + (1.-p[i])*backup - top)
        best = max(gains.values(), default=0.)
        winners = [i for i, r in gains.items() if r >= best-1e-12]
        for i in winners:
            result[i] += area*gains[i]/len(winners)
    assert total + result.sum() <= mass + 1e-12
    return result, total


def geometry_checks(D, J):
    split = J.configure_split(J.ARM)["Policy"].choose.__globals__["revelation_split"]
    rng = np.random.default_rng(100)
    coordinates = [-.125, 0., .25, .5, .75, .9, 1., 1.5]
    probabilities = [0., .22, .748, np.nextafter(.75, 0.), .75, np.nextafter(.75, 1.),
                     .8, .875, .9, .99, 1.]
    fixtures = [np.empty((0, 2)), np.array([[1., 0.], [.1, 1.1]]),
                np.array([[0., .8], [0., .5], [.3, .5], [.3, .5], [.6, .1]]),
                np.array([[i/8, (7-i)/8] for i in range(8)])]
    fixtures += [rng.choice(coordinates, (m, 2)) for m in range(1, 9) for _ in range(3)]
    dp_error = share_error = 0.
    values = shares = 0
    for f in fixtures:
        m = len(f)
        cells = list(grid(f))
        draws = rng.choice(probabilities, (24, m))
        draws[:3] = np.array([0., 1., .75])[:, None]
        bath = D.inside(f, draws)
        for p, score in zip(draws, bath):
            oracle = brute(f, p, cells)
            dp_error = max(dp_error, abs(score-oracle), abs(D.solve(f, p).value-oracle))
            values += 1
        if not m:
            continue
        for p in draws[1:6]:
            all_sites = np.ones(m, bool)
            for paid in (~all_sites, all_sites, rng.random(m)<.5):
                witness = set(np.flatnonzero(paid)[D.solve(f[paid], p[paid]).indices])
                j_all, j_paid, base = split(f, p, paid)
                for mask, other in ((paid, j_paid), (all_sites, j_all)):
                    ref, val = independent_revelation(p, witness, mask, cells)
                    actual, _, current = D.revelation(f, p, paid, mask)
                    share_error = max(share_error, abs(base-val), abs(current-val),
                                      np.max(abs(actual-ref)), np.max(abs(other-ref)))
                    shares += 1
    assert max(dp_error, share_error) < 1e-12
    return dict(draws=values, geometries=len(fixtures), dp_max_error=float(dp_error),
                scopes=shares, allocated_mass_max_error=float(share_error))


def limitations(D):
    f = np.array([[0., 0.], [.5, .5]])
    paid = np.array([True, False])
    p = np.array([.875, .8])
    info, _, base = D.revelation(f, p, paid, ~np.zeros_like(paid))
    values = [D.solve(f, np.array([p[0], v])).value for v in (0., p[1], 1.)]
    assert values == [base]*3 and abs(info[1]-.1) < 1e-14

    def tied(labels, delta=0.):
        m = len(labels)
        raw = np.full(m, .748)
        raw[-1] += delta
        fresh = np.zeros(m, bool)
        share = D.revelation(np.zeros((m, 2)), raw, fresh, ~fresh)[0]
        return np.bincount(labels, weights=share)

    unique, dup = tied([0, 1]), tied([0, 0, 1])
    assert np.allclose(unique, [.374, .374]) and dup[0] > unique[0]
    assert tied([0, 1], 5e-13)[0] > 0 and tied([0, 1], 2e-12)[0] == 0
    labels = np.array([0, 0, 1])
    copies = unique[labels]/np.bincount(labels)[labels]
    np.testing.assert_allclose(np.bincount(labels, weights=copies), unique)
    return dict(frozen_candidate_share=float(info[1]), strict_values=values,
                canonical_labels=unique.tolist(), raw_duplicate_labels=dup.tolist())


def plan_checks(C):
    """Check generated c64 Plan at fixed states, including the cost constraint."""
    runner = C.configure_64(C.ARM)
    Plan = runner["Policy"].choose.__globals__["Plan"]
    f = np.array([[0., .7], [.3, .3], [.8, 0.]])
    p = np.array([.24, .81, .748])
    noise = np.array([.4, .5, .65])
    M = np.eye(3)+.17
    L = np.eye(3)*.25+.2
    tangent = np.array([.38, .1, .5])
    g = -ndtri(p)*np.sqrt(M.diagonal()+L.diagonal()*tangent**2)
    n = len(p)
    max_cov_error = 0.
    tested = plans = 0
    for local in (False, True):
        for paid in (np.zeros(n, bool), np.ones(n, bool), np.array([False, True, False])):
            opt = Plan(f, paid, g, noise, M, L, tangent, np.random.default_rng(101), p, local)
            for h in range(2*n):
                i, r = h % n, 1+h//n
                for k in (1, 2):
                    Mp, Lp, opened = opt.state([h]*k)
                    u = M[:, i]/np.sqrt(M[i, i]+noise[i]/(k*r))
                    v = (r-1)*tangent*opt.L[:, i]/np.sqrt(opt.L[i, i]+2/k)
                    expected = np.outer(u, u)+np.outer(v, v)
                    actual = opt.K_plan-Mp-Lp*np.outer(tangent, tangent)
                    max_cov_error = max(max_cov_error, np.max(abs(expected-actual)))
                    assert np.array_equal(opened, paid | (np.arange(n)==i))
            leader = []
            for H in (1, 2, 3, 4):
                actions, gap = opt.greedy(H)
                assert sum(1+h//n for h in actions) == H and gap >= -1e-12
                if H >= 2:
                    leader.append(actions[0])
                J, grad = opt.value(actions), opt.gradient(actions)
                for k in range(H+1):
                    for alt in combinations_with_replacement(range(2*n), k):
                        if sum(1+h//n for h in alt) > H:
                            continue
                        delta = J-opt.value(list(alt))
                        linear = grad[actions].sum()-grad[list(alt)].sum()
                        assert delta <= linear+1e-12 and linear <= gap+1e-12
                        tested += 1
                plans += 1
            assert len(set(leader)) == 1
    assert max_cov_error < 1e-12
    return dict(pre_exchange_plans=plans, comparisons=tested, rank_update_max_error=float(max_cov_error))


def main():
    if not __debug__:
        raise RuntimeError("Checks require assertions. Omit -O.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    root = parser.parse_args().checkout.resolve()
    rd = root/"workflow"/"03_diagnosis"/"batch_025_scap_hetkg_r3_2_dp_access_learning_allocation"
    sys.path.insert(0, str(rd/"exp_dp_r2_refinement"))
    import run_dp4c_64anti as C
    import run_dp4j_splitnom as J
    assert Path(C.acq.__file__).resolve().is_relative_to(root)
    with threadpool_limits(limits=1):
        print(json.dumps(dict(python=platform.python_version(), numpy=np.__version__,
                              scipy=scipy.__version__, geometry=geometry_checks(C.D, J),
                              limits=limitations(C.D), plan=plan_checks(C),
                              result="PASS"), indent=2))


if __name__ == "__main__":
    main()
