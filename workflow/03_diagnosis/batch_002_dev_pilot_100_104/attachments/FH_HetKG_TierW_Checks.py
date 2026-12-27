"""FH-HetKG Tier-W deterministic audit for aeff15a (also 11a95fc).

Usage: python FH_HetKG_TierW_Checks.py /path/to/repo
Accepts the repository root or s_hetmoo_2026 directory. Uses numpy, scipy and
threadpoolctl plus the pinned source tree. No simulation, random seed, run
record, private data, network, or write to the project is needed.
"""
import hashlib
import itertools
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import binom

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
if (ROOT / "s_hetmoo_2026").is_dir():
    ROOT = ROOT / "s_hetmoo_2026"
FILES = {
    "s_hetmoo_v3/fh_chv_kg.py": "2e41fc475ad0a6390210dbcbf490a2265360fed5a904a0a80273430b1c4f029c",
    "s_hetmoo_v3/joint_hetgp.py": "48ca5122073c29b243990d58bca5d494ef8b8236a852a7c37b708b40f1d87770",
    "s_hetmoo_v3/optimizer_v3.py": "369dcc76cf7163c5164cb3cdfe5077fa2f688dd1c8cfc134bec793ac3422d34c",
    "s_hetmoo_v3/tail_gp.py": "1e3316d5fbedc04cae56adc7c86855b5d83a95cb22acd7b986a1d70bbde6a18a",
    "s_hetmoo_v3/runner_v3.py": "b99ee5a86d100130b53ea55fc18a76706df90f6162fdf0f221d29a28c4b2546f",
    "benchmarks/synthetic_suite.py": "74958bfa22166c8a8e602a3a053c91b829454f416e20590c5cc501097841db3f",
    "phase0_tan_errata/problems.py": "c37de518ba53d41b8769325aff8dcae338f2ff8f82bbc8d7d2c35a0b86c26c12",
}
for file, expected in FILES.items():
    if hashlib.sha256((ROOT / file).read_bytes()).hexdigest() != expected:
        raise ValueError("Pinned bytes required for " + file + " (check line endings)")
sys.path.insert(0, str(ROOT))
from s_hetmoo_v3 import fh_chv_kg as kg
from s_hetmoo_v3 import joint_hetgp as gp
from s_hetmoo_v3.optimizer_v3 import FHHetKGConfig, _allocation
from benchmarks.synthetic_suite import build_synthetic_suite
from phase0_tan_errata.problems import compute_hv_2d


def check(condition):
    if not condition:
        raise AssertionError("check failed")


def close(a, b, tol=1e-10):
    np.testing.assert_allclose(a, b, rtol=tol, atol=tol)


def expected(f, q):
    """Exact expected scored utility under independent site indicators."""
    q = np.asarray(q)
    return sum(np.prod(np.where(b, q, 1-q)) * kg.realized_utility(f, b)
               for b in itertools.product((False, True), repeat=len(q)))


def utility_checks():
    a = np.array([[.1, .2], [.2, .1]])
    check(len(kg.select_bayes_optimal_frontier(a, [.7, .7])[0]) == 0)
    close(expected(a, [.7, .7]), .5504)
    d = np.array([[.1, .1], [.2, .2]])
    close(kg.select_bayes_optimal_frontier(d, [.76, 1.])[0], [0])
    close(expected(d[:1], [.76]), .0324)
    close(expected(d[1:], [1.]), .64)
    # Check the same phenomenon when both options pass a 99% floor.
    e = np.array([[.1, .1], [.11, .11]])
    check(expected(e[:1], [.991]) < expected(e[1:], [1.]))
    # Directly compare the proposed two-cover bound and exact finite-strip sum.
    f = np.array([[.05, .86], [.17, .65], [.38, .31], [.49, .28], [.95, .11]])
    p = np.array([.83, .75, .97, .77, .95])
    count = 0
    for size in range(1, len(p)+1):
        for ids in itertools.combinations(range(len(p)), size):
            x, y = f[list(ids)].T
            q = p[list(ids)]
            h, exact, lower, gap = 0., 0., 0., 0.
            for j, dx in enumerate(np.diff(x, append=1.)):
                h = q[j]*(1-y[j])+(1-q[j])*h
                penalty = 3*(1-q[j])*((y[j-1] if j else 1.)-y[j])
                h2 = q[j]*(1-y[j])
                if j:
                    h2 += (1-q[j])*q[j-1]*(1-y[j-1])
                if j >= 2:
                    gap += dx*(1-y[j-2])*(1-q[j])*(1-q[j-1])
                exact += dx*(h-penalty)
                lower += dx*(h2-penalty)
            close(exact, expected(f[list(ids)], q))
            check(-1e-12 <= exact-lower <= gap+1e-12)
            count += 1
    print("Utility counterexamples 0 vs .5504 and .0324 vs .64. Strip checks", count)


def allocation_checks():
    q = np.array([0.])
    z = ndtri(.05)
    ch = tuple(np.array([v]) for v in (.075, .075, 1., 0., z, 0., z))
    b = np.arange(1, 9)[:, None]
    rho = kg.projected_rho(*ch, b=b)
    close(rho**2, .075*b/(1+.075*b))
    cum = kg.compute_kg_rep(1., q, rho).ravel()
    marginal = np.diff(cum, prepend=0.)
    demand = kg.compute_certification_demand(np.array([1.]), q, *ch, eps_cert=.001, budget=800)
    _, _, binding = _allocation(FHHetKGConfig(total_budget=800), 1,
                                np.array([[0., 0.]]), q, ch, np.array([], dtype=int))
    check(demand == 0 and not binding and marginal[0] < .001 < marginal[1])
    close(cum[-1], .07732419, 1e-8)
    vals = kg.compute_kg_exp(1., q, rho)
    close(vals.ravel(), cum)
    print("Demand", demand, "8-draw value", cum[-1], "marginals", marginal)
    # Frozen opportunity cost example. This is a recurrence test only.
    curves = np.vstack([np.r_[0., cum], .004*np.arange(9), .03*(1-np.exp(-np.arange(9)))])
    value = np.zeros(9)
    for curve in curves:
        value = np.array([np.max(value[h::-1]+curve[:h+1]) for h in range(9)])
    brute = max(sum(curves[j, k] for j, k in enumerate(ks))
                for ks in itertools.product(range(9), repeat=3) if sum(ks) <= 8)
    close(value[-1], brute)
    print("Frozen knapsack vs enumeration", value[-1], brute)
    print("Gaussian EHVI with one outside-reference mean",
          kg.compute_ehvi_2d(1.1, .2, .4, .2, np.empty((0, 2))))
    check(kg.compute_ehvi_2d(1.1, .2, .4, .2, np.empty((0, 2))) > 0)


def variance_checks():
    # A direct finite-difference score test and independent raw REML contraction.
    n = np.array([2., 3., 1., 2.])
    y = np.array([.3, .7, .2, .5, .4, -.2, .8, .1])
    ids = np.repeat(np.arange(4), n.astype(int))
    means = np.bincount(ids, y) / n
    sse = np.bincount(ids, (y-means[ids])**2)
    eta = np.array([-.4, -1.1, .3, -.8])
    a = np.arange(4)[:, None]
    K = gp.matern52(a, a, np.array([.7]))
    args = n, sse, means, K
    ell, g, W, _, _ = gp.variance_likelihood(eta, *args)
    C = K[np.ix_(ids, ids)] + np.diag(np.exp(eta[ids]))
    inv = np.linalg.inv(C)
    v = inv.sum(axis=1)
    P = inv-np.outer(v, v)/v.sum()
    close(ell, -.5*(np.linalg.slogdet(C)[1]+np.log(v.sum())+y@P@y))
    dif = np.eye(4)*1e-5
    fn = lambda e: gp.variance_likelihood(e, *args)
    close(g, [(fn(eta+d)[0]-fn(eta-d)[0])/2e-5 for d in dif], 1e-8)
    obs = -np.array([(fn(eta+d)[1]-fn(eta-d)[1])/2e-5 for d in dif])
    check(np.linalg.norm(W-obs) > .1)
    print("REML and score agree. Fisher vs observed norm", np.linalg.norm(W-obs))
    print("Screen one coordinate", np.log(.01/.5)**2/8)


def tail_checks():
    za = ndtri(.05)
    boundary = 1+np.log(.05)
    print("Required shift at center and at boundary", ndtri(np.exp(-1)), za-boundary)
    exact = .877*ndtr(1)+.123*ndtr(.1/np.sqrt(.17))
    projected = ndtr(.1/np.sqrt(.01+.123*.16))
    check(exact > .75 > projected)
    print("Mixture vs projected admission", exact, projected)
    print("OOS false rejection at p=.05", binom.sf(50, 1000, .05))
    # New signed threshold tilt, integral and raw-vs-compressed likelihood.
    mu, sd, tau, shift = .3, .7, 1.1, .35
    z = (mu-tau)/sd
    def density(y, sign):
        return (np.exp(-.5*((y-mu)/sd)**2)/(np.sqrt(2*np.pi)*sd)
                * ndtr(sign*(z+shift))/ndtr(sign*z))
    lo = quad(density, -np.inf, tau, args=(-1,))[0]
    hi = quad(density, tau, np.inf, args=(1,))[0]
    close(lo+hi, 1.)
    close(hi, ndtr(z+shift))
    y = np.array([.3, .7, 1.1, 1.7, 1.8])
    count = (y > tau).sum()
    signs = np.where(y > tau, 1, -1)
    actual = np.log(density(y, signs)).sum()
    comp = -len(y)*np.log(sd*np.sqrt(2*np.pi))
    comp -= (((y-y.mean())**2).sum()+len(y)*(y.mean()-mu)**2)/(2*sd**2)
    for sign, n in ((1, count), (-1, len(y)-count)):
        comp += n*np.log(ndtr(sign*(z+shift))/ndtr(sign*z))
    close(comp, actual)
    print("Threshold tilt integral and probability", lo+hi, hi)


def geometry():
    # Analytic reference only, no design proposed and no simulation.
    p = build_synthetic_suite()["Het-RZDT2"]
    X, f, hv = p.reference_front()
    close(hv, .974393)
    close(X[:, 0], np.r_[0:5, 78:101])
    ratios = [compute_hv_2d(f[mask], p.hv_ref)/hv for mask in (X[:, 0] < 50, X[:, 0] > 50)]
    print("RZDT2 reference HV", hv, "single-island ceilings", ratios,
          "one miss upper bound", (4+max(ratios))/5)
    x, y = f.T
    r1, r2 = p.hv_ref
    M = (x[None, :]-x[:, None])*(r2-y[:, None])
    M[np.tril_indices(len(x))] = -np.inf
    score = np.zeros(len(x))
    best = []
    for k in range(1, len(x)+1):
        best.append(np.max(score+(r1-x)*(r2-y))/hv)
        score = np.max(M+score[:, None], axis=0)
    close(best[-1], 1.)
    print("Minimum exact-front points for .9925 and .9961",
          [int(np.searchsorted(best, u))+1 for u in (.9925, .9961)])
    print("Best ratios at k=7,8,10,11", [best[k-1] for k in (7,8,10,11)])
    check(best[6] < .9925 < best[7] and best[9] < .9961 < best[10])



def two_cover_dp(f, p, both_bad, upper=False):
    """Optimize a two-cover bound for fixed means and known pair probabilities.

    Points must be sorted by increasing first coordinate. Each node keeps
    nondominated labels (cumulative reporting risk, utility so far, path).
    Intended for small reference cases, not a production implementation.
    """
    n = len(f)
    x, y = f.T
    states = {}
    winner = (-np.inf, ())

    def insert(key, cost, reward, path):
        labels = states.setdefault(key, [])
        if any(c <= cost and v >= reward for c, v, _ in labels):
            return
        labels[:] = [(c, v, a) for c, v, a in labels if c < cost or v > reward]
        labels.append((cost, reward, path))

    for j in range(n):
        if p[j] >= .75 and x[j] < 1 and y[j] < 1:
            insert((-1, j), .99-p[j], 0., (j,))
    for j in range(n):
        for i in range(-1, j):
            height = p[j]*(1-y[j])
            prev = 1. if i == -1 else y[i]
            if i != -1:
                rescue = (1-p[j])-both_bad[i, j]
                if upper:
                    rescue += both_bad[i, j]
                height += rescue*(1-prev)
            rate = height-3*(1-p[j])*(prev-y[j])
            for cost, value, path in states.get((i, j), ()):
                total = value+(1-x[j])*rate
                if cost <= 1e-12 and total > winner[0]:
                    winner = (total, path)
                for l in range(j+1, n):
                    if x[j] < x[l] < 1 and y[l] < y[j] and p[l] >= .75:
                        insert((j, l), cost+.99-p[l], value+(x[l]-x[j])*rate, path+(l,))
    return winner


def correlated_decisions():
    f = np.array([[.03, .85], [.05, .87], [.2, .62], [.35, .4],
                  [.36, .401], [.59, .32], [.91, .05]])
    # Shared shock creates dependence. Some designs are dominated but safer.
    mass = np.array([.947, .014, .019, .010, .007, .003])
    ok = np.ones((len(mass), len(f)), dtype=bool)
    for j, indices in enumerate(([0, 2, 3], [0, 3], [2, 3, 5], [5, 6], [0, 2, 3, 4, 5, 6]), 1):
        ok[j, indices] = False
    p = mass @ ok
    bad = (~ok).astype(float)
    both_bad = (bad.T*mass) @ bad
    lower, path = two_cover_dp(f, p, both_bad)
    upper, _ = two_cover_dp(f, p, both_bad, upper=True)
    optimum = (-np.inf, ())
    actual = None
    for mask in range(1, 2**len(f)):
        ids = [i for i in range(len(f)) if mask & (1 << i)]
        if (np.any(np.diff(f[ids, 1]) >= 0) or min(p[ids]) < .75
                or p[ids].mean() < .99-1e-12):
            continue
        w = sum(a*kg.realized_utility(f[ids], b[ids]) for a, b in zip(mass, ok))
        optimum = max(optimum, (w, tuple(ids)))
        if tuple(ids) == path:
            actual = w
    check(actual is not None and lower <= actual+1e-12)
    check(actual <= optimum[0]+1e-12 and optimum[0] <= upper+1e-12)
    print("Correlated risk-constrained set lower / actual / optimum / upper",
          lower, actual, optimum[0], upper, "selected indices", path)


def order_examples():
    # Two equally likely exploration signals. The preferred verification flips.
    payoffs = np.array([[.2, .9], [.6, .4]])
    D = payoffs.max(axis=1).mean()-payoffs.mean(axis=0).max()
    diff = payoffs[:, 1]-payoffs[:, 0]
    close(D, (abs(diff).mean()-abs(diff.mean()))/2)
    # A repeat identifies the productive region but cannot itself open it.
    first_probe = np.eye(3).max(axis=1).mean()
    first_open = max(sum(k in (a, b) for k in range(3))/3
                     for a in range(3) for b in range(3))
    close(first_probe, 1.)
    close(first_open, 2/3)
    print("Value of waiting in separable case", D, "probe-first advantage", first_probe-first_open)


if __name__ == "__main__":
    utility_checks()
    allocation_checks()
    variance_checks()
    tail_checks()
    geometry()
    correlated_decisions()
    order_examples()
    print("All deterministic checks passed.")
