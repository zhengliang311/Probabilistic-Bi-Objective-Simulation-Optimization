"""Analytic, development-only v6 allocation witnesses. No runs or simulator calls.

Usage: python -B v7_proj.py /path/to/repo  (commit 5865618)
Needs NumPy, SciPy, and threadpoolctl. This analyzes constructed states, not
the prevalence of failures on HPC trajectories. The third test holds future
resolution fixed to isolate a first-draw location change.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
if not __debug__:
    raise ValueError("Enable assertions")
for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from types import SimpleNamespace

proj = Path(sys.argv[1]).resolve() / "s_hetmoo_2026"
manifest = json.loads((proj / "cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json").read_text())
assert manifest["v6_source_sha256"] == "7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018"
for rel in ["s_hetmoo_v6/allocation_v6.py", "s_hetmoo_v6/surrogate_v6.py", "s_hetmoo_v3/fh_chv_kg.py"]:
    assert hashlib.sha256((proj / rel).read_bytes()).hexdigest() == manifest[rel]
sys.path.insert(0, str(proj))
from s_hetmoo_v6 import allocation_v6 as alloc, surrogate_v6 as gp

za = ndtri(.05)
horizon = np.arange(1, 9)


def phi(x):
    return np.exp(-.5 * x * x) / np.sqrt(2 * np.pi)


def test_quadrature():
    # A near-resolved site, unit physical area, eight identical one-call rivals.
    q = .1
    rho = np.sqrt(30 * horizon / (1 + 30 * horizon))
    G = np.r_[0., alloc.option_value(1., q, rho)]
    F = .03 * np.arange(9)
    state = alloc.JobState(np.zeros(2), np.zeros(2), np.ones(2), q, rho, 0.,
                           np.empty((0, 2)), incumbent=False)
    static = (G[1:] + F[-2::-1]).max()
    gh = alloc.probe_value(state, G, F)
    upper = F[7] + G[-1]  # holds since the conditional option is nondecreasing
    def integrand(z):
        conditional = alloc.conditional_gains(state, np.array([0., 0., z]))
        return phi(z) * (conditional + F[-2::-1]).max()
    edge = (ndtri(.75)*np.sqrt(1-rho[0]**2) - q) / rho[0]
    value, err = quad(integrand, -10, 10, points=[-.2, 0., edge, .1, .2],
                      limit=250, epsabs=1.e-9, epsrel=1.e-9)
    assert static <= value <= upper < gh - .18
    return dict(static=static, numerical_integral=value, integral_error_estimate=err,
                upper_bound=upper, v6_estimate=gh)


def test_admission():
    # Conditional-on-location Gaussian integration avoids a sharp step in h.
    m, vh, vm = -1.65, .5, 1.e-6
    V = np.array([np.diag([vm, vh])])
    pi = gp.chance_and_event_probability(np.array([m]), np.zeros(1), V, None, 0., za)[0][0]
    def integrand(x):
        mu = m + np.sqrt(vm)*x
        if mu >= 0.:
            return 0.
        B = (mu/za)**2
        if B <= np.exp(gp.LOW):
            return 0.
        if B >= np.exp(gp.HIGH):
            return phi(x)
        upper_h = np.log(B - np.exp(gp.LOW)) - np.log1p(-B*np.exp(-gp.HIGH))
        return phi(x) * ndtr(upper_h / np.sqrt(vh))
    accurate, err = quad(integrand, -10, 10, epsabs=1.e-12, epsrel=1.e-12)
    assert accurate < .51 and pi > .75
    return dict(v6_admission=pi, numerical_admission=accurate, integral_error_estimate=err)


def test_probe():
    # Local independent Gaussian site. The Gaussian magnitude and log-scale
    # rank-one transitions reduce to these two diagonal precision updates.
    m, h = np.array([-1.6]), np.zeros(1)
    V = np.array([np.diag([.01, .5])])
    gauss = SimpleNamespace(tail=False, joint=False)
    J, grad = gp.observation_info(gauss, m, h, V, 0., za)
    p = gp.chance_and_event_probability(m, h, V, None, 0., za)[0][0]
    rho = alloc.resolution(V, J, grad, np.zeros(1), horizon)[0]
    future = np.sqrt((rho**2-rho[0]**2)/(1-rho[0]**2))
    post = np.linalg.inv(np.linalg.inv(V) + J)
    sd = np.exp(.5*gp.link(h))[0]
    f = sd**2 / (V[0,0,0]+sd**2)
    output = []
    for e in [-3., 1.]:
        y = m[0]+sd*e
        sc = np.array([e/sd, .5*(e**2*f-1)*f*gp.link_deriv(h)[0]])
        updated = np.array([m[0],h[0]])+post[0]@sc
        actual_q = ndtri(gp.chance_and_event_probability(
            updated[:1], updated[1:], post, None, 0., za)[0][0])
        z = ndtri(1.-gp.predict_cdf_at_value(gauss, (m,h,V), y, 0., za))
        proxy_q = (ndtri(p)+rho[0]*z)/np.sqrt(1-rho[0]**2)
        def duration(q):
            return int(np.argmax(alloc.option_value(1., q, future)+.01*(8-horizon)))+1
        output.append(dict(residual=e, proxy_pi=ndtr(proxy_q), site_pi=ndtr(actual_q),
                           proxy_duration=duration(proxy_q), site_duration=duration(actual_q)))
    assert [(d["proxy_duration"],d["site_duration"]) for d in output] == [(8,1),(1,8)]
    return output


def test_island_geometry():
    # Closed-form check from synthetic_suite.py. No truths are passed to a policy.
    u = np.arange(101) / 100.
    feasible = (.04-(u[:,None]-.5)**2-
                za*.015*np.exp(2*(1-u[:,None])+.5*u[None,:]) <= 0.)
    rows = np.where(feasible.any(1))[0]
    assert rows.tolist() == list(range(5)) + list(range(78,101))
    limits = [int(np.max(np.where(row))) for row in feasible[:5]]
    assert limits == [28,22,16,10,3]
    return dict(left_u2_max_index_by_u0=limits, left_count=int(feasible[:5].sum()),
                right_count=int(feasible[78:].sum()), pair_count=int(feasible.size))


if __name__ == "__main__":
    print(json.dumps(dict(quadrature=test_quadrature(), admission=test_admission(),
                          probe=test_probe(), geometry=test_island_geometry()), indent=2))
