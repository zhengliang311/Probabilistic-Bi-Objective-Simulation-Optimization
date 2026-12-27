"""Round 11 checks for the frozen experiments, online inference and calendar."""
from copy import deepcopy
from dataclasses import replace
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq, linprog
from scipy.special import log_ndtr, ndtr, ndtri, ndtri_exp, roots_hermitenorm
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from s_hetmoo_v7_1 import allocation_v7_1 as alloc, surrogate_v7_1 as gp
from s_hetmoo_v7_1 import optimizer_v7_1 as opt, runner_v7_1 as worker
from cluster.fh_hetkg_v7_1_dev_20261227 import build_v7_1_dev_pilot as build
from cluster.fh_hetkg_v7_1_dev_20261227 import build_v7_1_ident_pilot as ident
from cluster.fh_hetkg_v7_1_dev_20261227 import analyze_v7_1_dev_on_hpc as analysis

ZA = ndtri(.05)
EMPTY = np.empty((0, 2))
K = np.array([[.025, .225, .375, .375], [.075, .675, .125, .125]])


@pytest.fixture(scope="module", autouse=True)
def single_thread():
    with threadpool_limits(limits=1, user_api="blas"):
        yield


def _menu(lam=.35, V=None, m=-2., rows=1):
    if V is None:
        V = np.diag([.05, .3] + ([.05, .04] if lam else []))
    V = np.repeat(V[None], rows, axis=0)
    f = np.tile([.2, .35], (rows, 1))
    v = np.tile([0., .01], (rows, 1))
    aux = np.zeros((rows, 12))
    aux[:, [0, 4, 6, 7, 8, 11]] = m, lam, ZA, 1.2, 2., 1.2
    lp, lq = gp._admission(aux[:, 0], aux[:, 1], V, (0., 0.), 0., ZA, lam)
    aux[:, 9], aux[:, 10] = lp, lq
    return f, v, v.copy(), np.exp(lp), -ndtri_exp(lq), V, aux


def _open(data, h=8):
    return alloc.build_tables(h, h, data, data, [], allow_replication=False)


# 1. The finite observation law and its raw replay.
def _martingale(tab):
    g = tab.grid
    nodes = np.flatnonzero(g.t < g.h)
    P = tab.P[:, nodes]
    assert np.all(P >= 0.)
    np.testing.assert_allclose(P.sum(2), 1., atol=2e-12, rtol=0.)
    forecast = (tab.pi[:, g.CHILD[nodes]] * P).sum(2)
    np.testing.assert_allclose(forecast, tab.pi[:, nodes], atol=1e-10, rtol=0.)


@pytest.mark.parametrize("lam", [0., .35, 1.])
def test_frozen_raw_intervals_and_conditioning(lam):
    data = _menu(lam)
    atoms = alloc.constraint_atoms(*data[-2:])
    w = np.exp(atoms.log_weights[0])
    assert abs(w.sum()-1.) < 1e-13
    assert abs(w @ atoms.feasible[0]-data[3][0]) < 1e-13
    tab = _open(data)
    _martingale(tab)
    spec, = tab.partitions
    assert spec.split < spec.safe_cut < spec.tau
    for k, y in enumerate([np.nextafter(spec.tau, np.inf), spec.tau, spec.safe_cut, spec.split]):
        assert spec.bin([0., 0., y]) == spec.bin([1e6, -1., y]) == k
    # Recover the four raw masses independently from the truncated Gaussian.
    mu, sd = atoms.mu[0], atoms.sd[0]
    z = (np.array([spec.split, spec.safe_cut])[:, None]-1.2)/2.
    safe = np.exp(atoms.log_safe[0])
    low, high = safe * ndtr((z-mu)/sd)/ndtr(-mu/sd)
    p = np.column_stack((1.-safe, safe-high, high-low, low))
    np.testing.assert_allclose(tab.P[0, 0], w@p, atol=1e-13, rtol=0.)
    assert np.ptp(tab.P[0, 0, 1:]) < 1e-12
    post = w*low**2
    post /= post.sum()
    node = tab.grid.CHILD[tab.grid.CHILD[0, 3], 3]
    np.testing.assert_allclose(tab.P[0, node], post@p, atol=1e-12, rtol=0.)
    assert abs(tab.pi[0, node]-post@atoms.feasible[0]) < 1e-12
    assert (tab.P > 0).all() and not tab.L0.any()


def test_orientation_signs_rotations_and_singular_covariance():
    eigh = np.linalg.eigh
    for diag in ([.05, .3, .05, .04], [.08, .1, .1, .1], [.08, .1, .1, 0.]):
        V = np.diag(diag)
        if diag[1] == .1:
            V[0, 1] = V[1, 0] = .02
        data = _menu(V=V)
        reference = _open(data)
        if diag[1] == .3:
            assert abs(reference.pi[0, 0]-.7315612338) < 1e-9
        _martingale(reference)
        changes = [np.diag(s) for s in product((-1, 1), repeat=3)]
        if diag[1] == .1:
            for angle in (.37, .912, 2.27):
                c, s = np.cos(angle), np.sin(angle)
                changes.append(np.array([[1., 0., 0.], [0., c, s], [0., -s, c]]))
        for R in changes:
            def reorient(C):
                e, U = eigh(C)
                return e, U@R if C.shape[-1] == 3 else U
            with patch.object(np.linalg, "eigh", reorient):
                test = _open(data)
            for field in ("P", "pi", "G"):
                assert np.max(abs(getattr(reference, field)-getattr(test, field))) < 1e-13
    data[-2][0, 1, 1] = -.01
    with pytest.raises(ValueError):
        alloc.constraint_atoms(*data[-2:])


def test_deterministic_location_under_rotated_nuisance_support():
    load = np.array([.1, .2, .3])
    V = np.eye(4)
    V[0, 1:] = V[1:, 0] = load
    V[0, 0] = load@load
    data = _menu(V=V)
    reference = _open(data)
    eigh = np.linalg.eigh
    c, s = np.cos(.9), np.sin(.9)
    rotation = np.array([[c, -s, 0.], [s, c, 0.], [0., 0., 1.]])
    def rotate(C):
        eig, U = eigh(C)
        return eig, U@rotation
    with patch.object(np.linalg, "eigh", rotate):
        rotated = _open(data)
    for key in ("P", "pi", "G"):
        assert np.max(abs(getattr(reference, key)-getattr(rotated, key))) < 1e-13


def test_zero_schur_remainder_under_repeated_eigenvalue_rotations():
    V = np.eye(4)
    V[0, 0] = .75
    V[0, 1:] = V[1:, 0] = .5
    data = _menu(.35, V, m=-2.)
    reference = _open(data)
    eigh = np.linalg.eigh
    rng = np.random.default_rng(102)
    rotations = [np.linalg.qr(rng.standard_normal((3, 3)))[0] for _ in range(12)]
    rotations.extend(np.diag(s) for s in product((-1, 1), repeat=3))
    for R in rotations:
        def rotate(C):
            e, U = eigh(C)
            return e, U@R if C.shape[-1] == 3 else U
        with patch.object(np.linalg, "eigh", rotate):
            rotated = _open(data)
        for key in ("P", "pi", "G"):
            assert np.max(abs(getattr(reference, key)-getattr(rotated, key))) < 1e-13


def test_indefinite_joint_covariance_with_psd_nuisance_block():
    V = np.diag([0., .1, 0., 0.])
    V[0, 2:] = V[2:, 0] = 9e-8
    with pytest.raises(ValueError, match="Indefinite joint"):
        alloc.constraint_atoms(V[None], _menu(.35)[-1])


@pytest.mark.parametrize("m", [-2.6, -4.95])
def test_singular_offset_tail_and_paid_martingale(m):
    d = np.array([.35, 0., .19, 0.])
    data = _menu(.7, np.outer(d, d), m=m)
    data[1][:] = 0.
    con = alloc.constraint_atoms(*data[-2:])
    w = np.exp(con.log_weights)
    assert abs(w.sum()-1.) < 1e-13
    assert 0. < w[~con.feasible].sum() < 1.
    assert w[~con.feasible].sum() == pytest.approx(np.exp(data[-1][0, 10]), rel=1e-13, abs=0.)
    np.testing.assert_array_equal(con.feasible, con.log_event <= log_ndtr(ZA))
    np.testing.assert_allclose(con.a, (con.mu-m)*.19/.35, atol=1e-13, rtol=0.)
    tab = alloc.build_tables(8, 8, data, None, [0])
    assert tab.martingale_error < 1e-13
    direct = tab.P[0, 0] @ tab.L[0, tab.grid.CHILD[0]]-tab.L0[0]
    assert abs(direct-tab.G[0, 1]) < 1e-13

    # A mismatched calibrated root must retain the direct expectation.
    data[3][:] -= 6.25e-11
    tab = alloc.build_tables(1, 1, data, None, [0])
    assert 1e-13 < tab.martingale_error < 1e-10
    direct = tab.P[0, 0] @ tab.L[0, tab.grid.CHILD[0]]-tab.L0[0]
    assert direct > 1e-10 and abs(direct-tab.G[0, 1]) < 1e-13


def test_singular_tilt_keeps_finite_log_stratum_beyond_default_grid():
    data = _menu(1., np.diag([0., .01, .04, 0.]), m=-55.)
    con = alloc.constraint_atoms(*data[-2:])
    tail = np.logaddexp.reduce(con.log_weights[~con.feasible])
    assert np.isfinite(tail) and abs(tail-data[-1][0, 10]) < 1e-10
    np.testing.assert_array_equal(con.feasible, con.log_event <= log_ndtr(ZA))


def test_point_mass_prescreen_omission_covers_lost_best(monkeypatch):
    pool = np.arange(6)[:, None]
    f = np.array([[.2, .35], [.19, .385], [.28, .345], [.30, .35], [.31, .36], [.35, .37]])
    V, aux = _menu(1., np.zeros((4, 4)), m=-2.2, rows=6)[-2:]
    aux[0, 0] = -2.0497098112011014
    aux[:, 2:4] = theta = (.3, -.6)
    lp, lq = gp._admission(aux[:, 0], aux[:, 1], V, theta, 0., ZA, 1.)
    aux[:, 9], aux[:, 10] = lp, lq
    assert lp[0] == 0. and alloc._marginal_upper(V, aux)[0] == 1.

    def objective(j):
        return SimpleNamespace(predict=lambda u: (f[u[:, 0], j], np.zeros(len(u)), np.zeros(len(u))))
    def predict_chance(u):
        i = u[:, 0]
        return np.exp(lp[i]), -ndtri_exp(lq[i]), V[i], aux[i], None
    tail = SimpleNamespace(active_state=SimpleNamespace(lam=1., theta=theta), za=ZA, threshold=0.,
                           _local=lambda u: (aux[u[:, 0], 0], aux[u[:, 0], 1], V[u[:, 0]]),
                           predict_chance=predict_chance)
    models = [objective(0), objective(1), tail]
    p = SimpleNamespace(normalize=lambda x: x, x_lower=0, x_upper=5)
    cfg = opt.FHHetKGConfig(allow_replication=False)
    monkeypatch.setattr(opt, "_pool", lambda *args: (pool, ["uniform"]*6))
    monkeypatch.setattr(opt, "projected_lines", lambda *args: [])
    existing, ref = _menu(0.), np.ones(2)
    retained, exact, curves, reserves, _, omitted = opt._openings(
        p, cfg, models, existing, [], np.array([[-1]]), np.eye(1), {}, ref, 1, ref, None)
    assert 0 not in retained
    tab = alloc.build_tables(1, 1, existing, exact, [], allow_replication=False,
                             opening_data=curves, reserves=reserves, prescreen_bounds=omitted)
    best = _open(alloc.predict_menu(models, ref, pool), 1).G.max()
    assert abs(best-.52) < 1e-13 and abs(tab.G.max()-.49815) < 1e-13
    assert tab.omission_bound >= best-tab.G.max()


@pytest.mark.parametrize("lam", [0., .35, 1.])
def test_point_at_inclusive_admission_boundary(lam):
    dim = 4 if lam else 2
    data = _menu(lam, np.zeros((dim, dim)), m=ZA*np.exp(.5*gp.link(0.)))
    assert data[3][0] == 1.
    t = _open(data)
    _martingale(t)
    assert np.max(abs(t.pi-1.)) < 1e-13


@pytest.mark.parametrize("m,slope", [(.3, .125), (0., .125), (-2., -.25)])
def test_location_and_scale_share_the_singular_support(m, slope):
    v = np.array([slope, .5])
    data = _menu(0., np.outer(v, v), m=m)
    atoms = alloc.constraint_atoms(*data[-2:])
    w = np.exp(atoms.log_weights)
    actual = atoms.log_event <= log_ndtr(ZA)
    np.testing.assert_array_equal(actual[w > 0.], atoms.feasible[w > 0.])
    assert abs(w[actual].sum()-data[3][0]) < 1e-13
    np.testing.assert_allclose(atoms.sd, np.exp(.5*gp.link(.5*(atoms.mu-m)/slope)))
    _martingale(_open(data))


def test_targeted_split_and_zero_diagnostics():
    data = _menu(0., np.diag([.04, 0.]), m=-1.)
    with patch.object(alloc, "_posterior_edge", wraps=alloc._posterior_edge) as edge:
        tab = _open(data)
    assert edge.called and tab.pi.max() > .75
    spec, = tab.partitions
    assert spec.split < spec.safe_cut < spec.tau
    assert np.isfinite(tab.log_G[0]).any()
    _martingale(tab)
    invalid = _menu(0., np.zeros((2, 2)), m=1.)
    blocked = _open(invalid)
    data[0][0, 0] = 1.
    physical = _open(data)
    assert blocked.zero_reasons[0] and physical.zero_reasons[0]
    assert blocked.zero_reasons[0] != physical.zero_reasons[0]
    assert not np.any(blocked.G) and not np.any(physical.G)


def test_twenty_development_prefixes(monkeypatch):
    """Reconstruct each of the original first menus on the installed BLAS."""
    from s_hetmoo_v7 import allocation_v7 as old, optimizer_v7 as legacy

    class EndPilot(Exception):
        pass

    sizes = []
    references = ROOT.parent / "workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments"
    reference = references / "FH_HetKG_v7_1_Verification_extracted/verification/refined.json"
    archived = json.loads(reference.read_text(encoding="utf-8"))
    assert len(archived) == 20 and sum(r["menu"] for r in archived) == 473

    def capture(h, H, existing, openings, admitted, beta, allow, force, scale,
                reserves, curves, keys, ref):
        args = h, H, existing, openings, admitted, beta, allow, force, scale
        frozen = old._retain(*args, reserves, curves, keys)
        with patch.object(alloc, "_retain", return_value=frozen):
            table = alloc.build_tables(*args, reserves, curves, keys, ref)
        assert frozen[4] == table.indices and len(table.zero_reasons) == len(table.G)
        _martingale(table)
        for reason, g, log_g in zip(table.zero_reasons, table.G, table.log_G):
            if not (g > 0.).any():
                assert reason
            if not reason:
                assert np.isfinite(log_g).any()
        sizes.append(len(table.G))
        raise EndPilot

    monkeypatch.setattr(legacy, "build_tables", capture)
    for name, budget in (("Het-RZDT2", 300), ("ED-Staff-24", 300),
                         ("Microgrid-BESS-24", 300), ("Homo-Null-20", 500)):
        problem = worker._build_problem(name)
        for seed in opt.DEV_SEEDS:
            with pytest.raises(EndPilot):
                legacy.FHHetKGOptimizer(problem, legacy.FHHetKGConfig(total_budget=budget)).run(seed)
    assert len(sizes) == len(archived)
    print("Local v7 retained", sum(sizes), "rows. Menu count differences",
          [(r["case"], r["seed"], r["menu"], n) for r, n in zip(archived, sizes) if r["menu"] != n])


# 2. Physical geometry and first-draw conditioning.
def test_self_deletion_and_first_sign_identity():
    rng = np.random.default_rng(103)
    total = 0
    for m in (1, 2, 5, 12):
        path = np.column_stack((np.sort(rng.uniform(.1, .9, m)), np.sort(rng.uniform(.1, .9, m))[::-1]))
        v = rng.uniform(.005, .5, (m, 2))
        for no_noise in ((), (0,), (1,), (0, 1)):
            noise = rng.random((m, 2))
            noise[:, no_noise] = 0.
            sd = alloc._sd(v, noise, np.arange(9))
            assert not sd[:, 0].any()
            if no_noise:
                np.testing.assert_allclose(sd[:, 1:, no_noise]**2,
                    np.broadcast_to(v[:, None, no_noise], (m, 8, len(no_noise))), atol=1e-15)
            a = alloc._area(path, sd, path, np.arange(m))
            assert np.min(np.diff(a)) > -1e-14
            for j in range(m):
                explicit = alloc._area(path[j:j+1], sd[j:j+1], np.delete(path, j, axis=0))
                assert np.max(abs(explicit[0]-a[j])) < 1e-15
                total += 8
            data = _menu(0., rows=m)
            tab = alloc.build_tables(8, 8, (path, v, noise, *data[3:]), None, np.arange(m))
            marks = alloc.sign_areas(tab)
            assert marks.shape == (4, m, 8) and marks.min() >= 0.
            assert np.max(abs(marks.mean(0)-a[:, 1:])) < 1e-11
    assert total == 640


def test_area_zero_variance_identity_tiny_strip_and_numerical_integral():
    f = np.array([[.4, .4], [.4, .4], [.8, .8]])
    sd = alloc._sd(np.zeros_like(f), np.ones_like(f), np.arange(9))
    assert not sd.any()
    area = alloc._area(f, sd, f[:1], np.array([0, -1, -1]))
    assert np.max(abs(area[0]-.36)) < 1e-15 and not area[1:].any()
    eps = 2.**-44
    path = np.array([[.5, .5], [.5+eps, .3]])
    # Deletion of the first unperturbed member exposes a very narrow strip.
    narrow = alloc._area(path[:1], sd[:1], path, np.array([0]))[0, 0]
    assert abs(narrow/(eps/2)-1.) < 3e-15
    sd = alloc._sd(np.array([[.04, .09]]), np.array([[0., .4]]), np.arange(1, 9))
    assert np.all(sd[0, :, 0] == .2)
    val = alloc._area(np.array([[1., .9]]), sd, EMPTY)[0]
    def pos(g, s):
        return quad(lambda z: (g-s*z)*math.exp(-z*z/2)/math.sqrt(2*np.pi),
                    -np.inf, g/s, epsabs=1e-13)[0]
    assert np.max(abs(val-[pos(0., s)*pos(.1, t) for s, t in sd[0]])) < 1e-13


def test_conditional_integral_and_extreme_log_parts():
    phi0 = 1/math.sqrt(2*np.pi)
    for g, r in product((-.35, 0., .17, .9), (0., .2, .8, .999, 1.)):
        lo, hi = alloc.sign_parts(np.array(g), np.array(.4), np.array(.4*r))
        def integrand(z):
            w = ndtr(-z*r/math.sqrt(1-r*r)) if r < 1. else float(z <= 0.)
            return 2*(g-.4*z)*math.exp(-z*z/2)*phi0*w
        ref = quad(integrand, -np.inf, min(0., g/.4), epsabs=1e-13)[0]
        if g > 0:
            ref += quad(integrand, 0., g/.4, epsabs=1e-13)[0]
        assert abs(lo-ref) < 1e-11
        assert abs(.5*(lo+hi)-alloc._positive_part(g, .4)) < 1e-13

    # Shift the density by its edge log mass before integrating the small branch.
    for z in (25., 45., 100.):
        edge = -.5*z*z+math.log(phi0)
        def tail(t):
            return t*math.exp(-t-.5*(t/z)**2)
        oracle = edge-2*math.log(z)+math.log(quad(tail, 0., np.inf, epsabs=1e-13)[0])
        assert abs(alloc._log_positive_part(-z, 1.)-oracle) < 1e-10
        r = .6
        k = r/math.sqrt(1.-r*r)
        base = log_ndtr(-z*k)
        small = quad(lambda t: tail(t)*math.exp(log_ndtr(-k*(z+t/z))-base),
                     0., np.inf, epsabs=1e-13)[0]
        right = edge+base-2*math.log(z)+math.log(2*small)
        lo, hi = alloc._log_sign_parts(np.array(-z), np.array(1.), np.array(r))
        assert abs(hi-right) < 1e-9 and abs(lo-oracle-math.log(2.)) < 1e-10


# 3. Ordered histories, filtrations and two distinct LP certificates.
def _experiment(h, jobs=4):
    rng = np.random.default_rng(104)
    return alloc.count_tables(alloc.COUNT_GRIDS[h], np.log(rng.dirichlet(np.ones(12), jobs)),
        np.log(rng.dirichlet(np.ones(4), (jobs, 12))), rng.random((jobs, 12)) < .7,
        rng.random((jobs, 12, 2)), EMPTY, np.full(jobs, -1), np.arange(jobs)%2 == 0)


@pytest.mark.parametrize("h", range(1, 9))
def test_ordered_tree_vs_recombination_and_one_probe(h):
    g = alloc.COUNT_GRIDS[h]
    rows = [.62, .38]
    prob = rows*np.exp(g.N@np.log(K.T))
    prob /= prob.sum(1, keepdims=True)
    P = prob@K
    reward = np.maximum((prob[:, 0]-.75)/.25, 0.)*(1+g.t/10)
    table = replace(_experiment(h, 1), P=P[None], L=reward[None], L0=np.zeros(1),
                    log_P=np.log(P[None]), log_L=alloc._log(reward[None]))
    # The unconditional first-draw gain must match the substituted experiment.
    table.G, table.log_G = alloc._forward(g, table.P, table.L, table.L0, table.log_P, table.log_L)
    rng = np.random.default_rng(104)
    rival = np.column_stack((np.zeros(5), rng.uniform(0., .35, (5, h))))
    for H in (h, 2*h):
        outside = np.array([0.]+[alloc.portfolio(rival, c)[0] for c in range(1, H+1)])
        q = alloc.stopping_values(table, H, outside[None], outside[None])[0][0]
        # Non-recombining tree: Bayes weights are propagated from the parent,
        # without looking up the stored posterior or depth-specific masks.
        weights = np.array([rows])
        layers = []
        for t in range(h+1):
            pr = weights/weights.sum(1, keepdims=True)
            stop = (1+t/10)*np.maximum(0., (pr[:, 0]-.75)/.25)+outside[H-t]
            layers.append((stop, pr@K))
            weights = (weights[:, None]*K.T).reshape(-1, 2)
        visited = sum(len(x) for x, _ in layers)
        assert visited == (4**(h+1)-1)//3 == sum(g.multinomial)
        if h == 8:
            assert len(g.N) == 495 and visited == 87381
        value = layers[-1][0]
        fixed = value[:, None]
        for stop, p in layers[-2:0:-1]:
            value = np.maximum(stop, (value.reshape(-1, 4)*p).sum(1))
            fixed = np.column_stack((stop, (p[:, :, None]*fixed.reshape(len(p), 4, -1)).sum(1)))
        assert abs(q-layers[0][1][0]@value) < 1e-14
        assert q+1e-14 >= P[0]@fixed.max(1) >= (P[0]@fixed).max()-1e-14


def _lp(G, capacity):
    n, width = G.shape
    A = np.vstack((np.tile(np.arange(width), n), np.repeat(np.eye(n), width, axis=1)))
    sol = linprog(-G.ravel(), A_ub=A, b_ub=np.r_[capacity, np.ones(n)], method="highs")
    assert sol.success
    return -sol.fun


def _brute(G, H):
    blocks = np.array(list(product(range(G.shape[1]), repeat=len(G))))
    return G[np.arange(len(G)), blocks[blocks.sum(1) <= H]].sum(1).max()


def _uncentered(t, H, outside):
    V = t.L-t.L0[:, None]+outside[:, H-t.grid.t]
    for layer in t.grid.layers[-2:0:-1]:
        V[:, layer] = np.maximum(V[:, layer], (t.P[:, layer]*V[:, t.grid.CHILD[layer]]).sum(2))
    return (t.P[:, 0]*V[:, t.grid.CHILD[0]]).sum(1)


def test_integer_slack_and_independent_lp_certificates():
    G = np.array([[0., -.1, -.2, .7], [0., -.7, -.1, -.2], [0., .05, .4, .45]])
    for H in range(1, 7):
        value, blocks, _, _, gap = alloc.portfolio(G, H)
        assert abs(value-_brute(G, H)) < 1e-14
        assert abs(value+gap-_lp(G, H)) < 1e-12
        assert blocks.sum() <= H and blocks[1] == 0
    t = _experiment(3)
    for H in (3, 5, 6):
        G = t.G
        outside = np.zeros((len(G), H+1))
        upper = np.zeros_like(outside)
        for j in range(len(G)):
            for b in range(1, H+1):
                rivals = np.delete(G, j, axis=0)
                outside[j, b] = _brute(rivals, b)
                upper[j, b] = _lp(rivals, b)
        _, _, F, U, _ = alloc._portfolio_data(t, H)
        np.testing.assert_allclose(F, outside, atol=1e-13, rtol=0.)
        np.testing.assert_allclose(U, upper, atol=1e-12, rtol=0.)
        q = _uncentered(t, H, F)
        hi = _uncentered(t, H, U)
        plan = alloc.stopping_plan(t, H)
        j = plan.job
        assert plan.Q_value+1e-13 >= _brute(G, H)
        assert abs(plan.Q_value-q.max()) < 1e-12
        assert abs(plan.lp_upper_gap-(hi[j]-q[j])) < 1e-12
        assert abs(plan.global_lp_gap-(max(_lp(G, H), hi.max())-q[j])) < 1e-12


def test_commit_lp_price_on_a_rounded_static_tie():
    # The funded total differs by an ulp when restored in deletion order.
    rng = np.random.default_rng(165)
    t = alloc.count_tables(alloc.COUNT_GRIDS[5], np.log(rng.dirichlet(np.ones(12), 6)),
        np.log(rng.dirichlet(np.ones(4), (6, 12))), rng.random((6, 12)) < .8,
        rng.random((6, 12, 2)), EMPTY, np.full(6, -1), np.arange(6)%2 == 0)
    plan = alloc.stopping_plan(t, 5, "commit")
    U = alloc._portfolio_data(t, 5)[3]
    assert plan.lp_upper >= plan.Q_value
    assert abs(plan.lp_upper-_uncentered(t, 5, U)[plan.job]) < 1e-14


def _witness():
    g = alloc.COUNT_GRIDS[2]
    # First site has a noiseless objective with unit prior variance and mean 1.
    # Second site pays a deterministic .20. Both are still unopened.
    t = alloc.count_tables(g, np.log(np.full((2, 2), .5)), np.log([K, K]),
        np.array([[True, False], [True, True]]), np.array([[[1., 0.]]*2, [[.8, 0.]]*2]),
        EMPTY, np.full(2, -1), np.array([False, False]))
    f = np.array([[1., 0.], [.8, 0.]])
    sd = np.zeros((2, 2, 2))
    sd[0, :, 0] = 1.
    area = np.array([[0., 1./np.sqrt(2*np.pi), 1./np.sqrt(2*np.pi)], [.2, .2, .2]])
    fac = np.maximum(0., (t.pi-.75)/.25)
    t.detail = f, sd, EMPTY, np.full(2, -1), fac, np.ones(2), area
    t.L = area[:, g.t]*fac
    t.log_L = alloc._log(t.L)
    t.G, t.log_G = alloc._forward(g, t.P, t.L, t.L0, t.log_P, t.log_L)
    return t


def test_filtration_witness_and_branchwise_static_match():
    t = _witness()
    static = t.G.copy()
    base, marked = alloc.stopping_plan(t, 2), alloc.first_sign_plan(t, 2)
    full = .2+.5*quad(lambda z: (.375*z-.2)*math.exp(-.5*z*z)/math.sqrt(2*np.pi),
                      .2/.375, np.inf)[0]
    assert np.round([base.Q_value, marked.Q_value, full], 6).tolist() == [.2, .224802, .235195]
    np.testing.assert_array_equal(t.G, static)
    assert marked.job == 0 and marked.sign_masks.shape == (4, len(t.grid.t))
    favorable = t.grid.CHILD[0, 3]
    assert marked.sign_masks[:, favorable].tolist() == [False, False, True, True]
    _, _, F, U, _ = alloc._portfolio_data(t, 2)
    upper = []
    for sign in alloc.sign_areas(t):
        L = np.column_stack((t.detail[-1][:, 0], sign))[:, t.grid.t]*t.detail[4]
        upper.append(_uncentered(replace(t, L=L), 2, U))
    hi = np.mean(upper, axis=0)
    assert abs(marked.lp_upper-hi[0]) < 1e-12
    assert abs(marked.global_lp_gap-(max(_lp(t.G, 2), hi.max())-marked.Q_value)) < 1e-12


def test_marked_filtration_with_log_only_outside_rival():
    # The third site has positive value only in log coordinates. It cannot
    # displace either job in the two-call witness, nor disable sign stopping.
    t = _witness()
    f, sd, path, pos, fac, ref, area = t.detail
    f = np.vstack((f, [50., 0.]))
    sd = np.concatenate((sd, sd[:1]))
    fac = np.vstack((fac, fac[0]))
    t.detail = f, sd, path, np.append(pos, -1), fac, ref, np.vstack((area, np.zeros(3)))
    for field in ("P", "log_P", "pi", "L0"):
        data = getattr(t, field)
        setattr(t, field, np.concatenate((data, data[:1])))
    rare = alloc._log_positive_part(-49., 1.)+alloc._log(fac[-1])
    t.log_L = np.vstack((t.log_L, rare))
    t.L = np.exp(t.log_L)
    t.G, t.log_G = alloc._forward(t.grid, t.P, t.L, t.L0, t.log_P, t.log_L)
    assert t.G[2, 2] == 0. and np.isfinite(t.log_G[2, 2])
    assert alloc._portfolio_data(t, 2)[-1] is not None
    plan = alloc.first_sign_plan(t, 2)
    assert round(plan.Q_value, 6) == .224802
    assert plan.sign_masks[:, t.grid.CHILD[0, 3]].tolist() == [False, False, True, True]


# 4. The 17 episodes with zero reward on every descendant, centered_MG.json.
# The archive stores outside prices, bins and row sums (here in units of
# 2**-53 around one). For all-zero descendants only these sums are relevant.
MG_EPISODES = [
    (37, 16, '22', 2.39642531908263e-14, (0,)),
    (39, 16, '220', 6.3392034854927835e-12, (-1, 0)),
    (42, 16, '111', 5.282799321686508e-13, (0, 0)),
    (49, 12, '1111', 7.866843612687954e-13, (-1, -2, 4)),
    (73, 12, '10', 4.3197325783965064e-13, (-1,)),
    (104, 13, '11011', 3.537195160921566e-17, (2, 4, 2, 2)),
    (122, 14, '11111', 3.538996637495398e-29, (0, -1, 0, 0)),
    (138, 16, '11', 3.1760651845929793e-34, (0,)),
    (140, 16, '1011111', 5.516872238467474e-35, (0, -1, 2, -2, 0, 4)),
    (158, 16, '0111', 1.5279364861553777e-35, (2, 2, 0)),
    (162, 16, '01110111', 1.817578827920269e-38, (2, 0, 2, 2, 0, 0, 0)),
    (182, 16, '11111111', 1.8431659655841556e-44, (2, 2, 2, 0, 2, 2, 4)),
    (191, 14, '111', 1.961747123584059e-30, (0, 2)),
    (194, 11, '111', 8.295108865917651e-29, (0, 0)),
    (206, 16, '11111111', 6.2102080861555295e-19, (2, 2, 4, 4, 4, 2, 4)),
    (214, 16, '1111', 3.8816647450691986e-19, (2, 2, 0)),
    (262, 16, '13301', 5.156781500694681e-05, (0,)),
]


def test_microgrid_56_zero_prefixes_and_flat_outside_invariance():
    g = alloc.COUNT_GRIDS[8]
    n = 0
    for step, H, bins, price, errors in MG_EPISODES:
        t = _experiment(8, 1)
        start = len(bins)-len(errors)
        state = 0
        prefixes = []
        for depth, z in enumerate(bins[:-1], 1):
            state = g.CHILD[state, int(z)]
            if depth >= start:
                prefixes.append(state)
        t.L0[:] = 0.
        t.L[:] = 0.
        t.L[0, g.layers[-1]] = price
        dead = (g.N >= g.N[prefixes[0]]).all(1)
        t.L[0, dead] = 0.
        t.log_L = alloc._log(t.L)
        t.P[0, prefixes] = (1.+np.array(errors)[:, None]*2.**-53)/4
        t.log_P = alloc._log(t.P)
        assert len(prefixes) == len(errors)
        n += len(prefixes)
        F = np.full((1, H+1), price)
        zeros = np.zeros_like(F)
        for logs in (False, True):
            def mask(curve):
                return alloc.stopping_values(t, H, curve, curve, alloc._log(curve) if logs else None)[2]
            pay, free = mask(F), mask(zeros)
            assert pay[0, prefixes].all() and pay[0, dead].all(), step
            np.testing.assert_array_equal(pay, free)
    assert n == 56


@pytest.mark.parametrize("H", [8, 16])
def test_two_job_flat_tie_and_deletion_order(H):
    p = [.41017708811556275, .022901538930974775, .12270418494156043, .44421718801190213]
    q = .25*3**(1/7.5)
    t = alloc.count_tables(alloc.COUNT_GRIDS[8], np.log(np.full((2, 2), .5)),
        np.log([[p, p], [[q, *((1.-q)/3,)*3], [.25]*4]]), np.array([[1, 0], [1, 0]]),
        np.full((2, 2, 2), .5), EMPTY, np.full(2, -1), np.array([True, False]))
    assert not t.G[0].any() and not t.G[1, :8].any() and t.G[1, 8] > 0.
    v, _, minus, upper, logs = alloc._portfolio_data(t, H)
    Q, _, masks, _ = alloc.stopping_values(t, H, minus, upper, logs)
    assert masks[0].all() and abs(Q[1]-v) < 1e-19
    assert alloc.stopping_plan(t, H).job == alloc.stopping_plan(t, H, "commit").job == 1


@pytest.mark.parametrize("scale", [1., 2.**-100, 2.**-1030])
def test_stop_on_exact_positive_tie(scale):
    t = _experiment(2, 1)
    t.L0[:] = 0.
    t.L[:] = scale*t.grid.t
    t.log_L = alloc._log(t.L)
    t.P[:] = .25
    t.log_P = np.log(t.P)
    F = scale*np.arange(3)[None]
    _, _, stop, _ = alloc.stopping_values(t, 2, F, F)
    assert stop[0, t.grid.layers[1]].all()


@pytest.mark.parametrize("log_reward,stop", [(-801., True), (-799., False)])
def test_positive_price_hidden_by_large_portfolio(log_reward, stop):
    # Outside capacities 1,2 buy {1} and {1,exp(-800)}. Both rounded logs
    # are zero. The exact positive opportunity cost determines the sign.
    t = _experiment(2, 3)
    t.P[:] = .25
    t.log_P = np.log(t.P)
    t.L0[:] = 0.
    t.log_L[:] = -np.inf
    t.log_L[0, t.grid.layers[2]] = log_reward
    t.log_L[1, 1:] = 0.
    t.log_L[2, 1:] = -800.
    t.L = np.exp(t.log_L)
    t.log_G = np.array([[-np.inf, -np.inf, log_reward], [-np.inf, 0., 0.], [-np.inf, -800., -800.]])
    t.G = np.exp(t.log_G)
    _, _, F, U, logs = alloc._portfolio_data(t, 3)
    assert logs is not None and F[0, 1] == F[0, 2] == 1.
    masks = alloc.stopping_values(t, 3, F, U, logs)[2]
    assert (masks[0, t.grid.layers[1]] == stop).all()


def test_singleton_underflow_and_scaled_first_sign():
    lw = np.log([[.75, .25], [.75, .25]])
    bins = np.full((2, 2, 4), -np.inf)
    bins[:, :, 1] = 0.
    bins[:, 0, 0] = [-935., -795.]
    t = alloc.count_tables(alloc.COUNT_GRIDS[8], lw, bins, np.array([[1, 0], [1, 0]]),
        np.array([[[.4, .4]]*2, [[.2, .2]]*2]), np.array([[.4, .4]]),
        np.array([0, -1]), np.array([True, False]))
    assert not t.L0.any() and not t.G.any() and np.isfinite(t.log_G[:, 1:]).all()
    plan = alloc.stopping_plan(t, 8)
    assert plan.job == 1 and np.isfinite(plan.log_Q)
    # Both sites now have rare normal improvements. No unconditional branch
    # may stand in for the four signed decisions, even below float support.
    for z in (10., 50.):
        data = _menu(0., rows=2)
        data[0][:] = [[1.+z, 0.], [2.+z, 0.]]
        data[1][:] = [1., 0.]
        data[2][:] = 0.
        tab = _open(data)
        assert tab.log_shift < -27.
        signed = alloc.first_sign_plan(tab, 8)
        assert np.isfinite(signed.log_Q)
        assert signed.sign_masks.shape == (4, 495)
        assert signed.sign_masks[2:].all()
        assert signed.log_Q+1e-10 >= alloc.stopping_plan(tab, 8).log_Q


def test_positive_constant_subtrees_stop():
    # P0-08. Even a binary-exact kernel can round E[.4] up by one ulp.
    g = alloc.COUNT_GRIDS[2]
    t = alloc.count_tables(g, np.zeros((1, 1)), np.log(np.array([[[1., 1., 1., 29.]]])/32),
        np.ones((1, 1)), np.array([[[.6, 0.]]]), EMPTY, np.array([-1]), np.array([False]))
    t.P[:] = np.array([1., 1., 1., 29.])/32
    t.log_P = np.log(t.P)
    assert (t.L == .4).all()
    assert alloc.stopping_plan(t, 2).stop_mask[g.layers[1]].all()
    data = _menu(0., np.zeros((2, 2)), m=-1.71)
    data[1][:], data[2][:] = .01, 0.
    assert alloc.stopping_plan(_open(data, 2), 2).stop_mask[g.layers[1]].all()

    tab = _experiment(2, 2)
    tab.P[:] = .25
    tab.log_P[:] = np.log(.25)
    tab.L0[:] = 0.
    tab.log_L[0], tab.log_L[1] = np.log(.72), -901.139434
    tab.L = np.exp(tab.log_L)
    tab.G, tab.log_G = alloc._forward(g, tab.P, tab.L, tab.L0, tab.log_P, tab.log_L)
    _, _, F, U, logs = alloc._portfolio_data(tab, 2)
    assert logs[0, 1] == -901.139434
    assert alloc.stopping_values(tab, 2, F, U, logs)[2][0, g.layers[1]].all()


def test_shifted_positive_outside_price_and_strict_improvement():
    # P0-09. The binary difference survives adding 1/64, its logarithm does not.
    t = _experiment(2, 1)
    t.P[:] = .25
    t.log_P = np.log(t.P)
    t.L0[:] = 0.
    t.L[:] = 0.
    t.L[:, t.grid.layers[2]] = 2.**-59
    t.log_L = alloc._log(t.L)
    cost = np.arange(3)[None]*2.**-58
    for F in (cost, cost+1./64):
        for logs in (None, alloc._log(F)):
            assert alloc.stopping_values(t, 2, F, F, logs)[2].all()
    t.L[:, t.grid.layers[2]] = .1496033551505363
    t.log_L = alloc._log(t.L)
    F = np.arange(3)[None]*.1496033551505355
    assert not alloc.stopping_values(t, 2, F, F)[2][0, t.grid.layers[1]].any()


def test_close_roots_resolved_before_deletion_loss():
    # P0-10. The lower-valued job has a larger static deletion loss.
    g = alloc.COUNT_GRIDS[2]
    t = _experiment(2, 2)
    t.P[:] = .25
    t.P[:, g.CHILD[0]] = np.eye(4)
    t.log_P = alloc._log(t.P)
    t.L0[:] = 0.
    t.L[:] = 0.
    t.L[1, g.layers[1]] = .05
    t.L[1, g.layers[2]] = .1496033551505355
    t.L[0, g.CHILD[g.CHILD[0, :2], :2].diagonal()] = 2*(.1496033551505363-.025)
    t.log_L = alloc._log(t.L)
    t.G, t.log_G = alloc._forward(g, t.P, t.L, t.L0, t.log_P, t.log_L)
    assert alloc.stopping_plan(t, 2, "commit").job == 1
    plan = alloc.stopping_plan(t, 2)
    assert plan.job == 0 and plan.Q_value == .1496033551505363


@pytest.mark.parametrize("m,v,x,expected", [
    (-1.71, 0., 2., -59.460908676322205), (-1.75, .0001, 5., -812.2063549968199)])
def test_one_draw_paid_cancellation_and_signed_log_mean(m, v, x, expected):
    # P0-10/11. No sign-conditioned action remains after a single draw.
    old = _menu(0., np.eye(2)*.001, m=m)
    old[1][:], old[2][:] = v, .01
    new = _menu(0., np.eye(2)*.001, m=-2.)
    new[0][:], new[1][:], new[2][:] = [x, .15], .01, 0.
    t = alloc.build_tables(1, 1, old, new, [0])
    assert t.G[1, 1] == 0. and abs(t.log_G[0, 1]-expected) < 1e-10
    for mode in ("commit", "stopping", "first_sign"):
        plan = alloc.stopping_plan(t, 1, mode)
        assert plan.job == 0 and plan.blocks.tolist() == [1, 0]
        assert plan.lp_upper == plan.Q_value == t.G[0, 1]
        assert plan.log_Q == t.log_G[0, 1]


@pytest.mark.parametrize("h", [1, 8])
def test_extreme_strip_gains_and_lp_bound(h):
    # P0-12. The second CDF underflows before the positive part does.
    old = _menu(0., np.eye(2)*.001, m=-2.6)
    old[1][:] = 0.
    new = _menu(0., np.eye(2)*.001, m=-2., rows=2)
    new[0][:] = [[1.376, .15], [1.377, .15]]
    new[1][:], new[2][:] = [.0001, 0.], 0.
    t = alloc.build_tables(h, h, old, new, [0])
    assert 1.31e-315 < t.G[1, 1] < 1.32e-315 < t.G[0, 1]
    np.testing.assert_allclose(t.G, np.exp(t.log_G), rtol=1e-12, atol=0.)
    for mode in ("commit", "stopping", "first_sign"):
        plan = alloc.stopping_plan(t, h, mode)
        assert plan.lp_upper >= plan.Q_value > 0.
        if h == 1:
            assert plan.job == 0 and plan.Q_value == t.G[0, 1]


def test_paid_gain_avoids_subtraction_of_equal_values():
    g = alloc.COUNT_GRIDS[1]
    P = np.full((1, len(g.t), 4), 1./3)
    P[:, :, 0] = 1e-23
    pi = np.ones((1, len(g.t)))
    pi[0, g.CHILD[0, 0]] = .5
    G = np.zeros((1, 2))
    log_G = np.full_like(G, -np.inf)
    err = alloc._paid_gains(g, P, pi, .25, np.ones_like(G), np.array([True]), G, log_G, 0.)
    assert err <= 1e-10 and G[0, 1] == 1e-23 and log_G[0, 1] == np.log(1e-23)
    pi[0, 0] = .8
    G[0, 1] = .8
    err = alloc._paid_gains(g, P, pi, .25, np.ones_like(G), np.array([True]), G, log_G, 0.)
    assert err > 1e-10 and G[0, 1] == .8


@pytest.mark.parametrize("h,v,y,job", [
    *((h, 9e-5, .35, 0) for h in (1, 2, 8)),
    *((h, 0., .77, 0) for h in (1, 2, 8)),
    *((h, .01, .35, 1) for h in (1, 2))])
def test_paid_objective_tail_and_screen(h, v, y, job):
    old = _menu(0., np.eye(2)*.001, m=-1.71)
    old[0][:, 1], old[1][:], old[2][:] = y, v, .01
    new = _menu(0., np.eye(2)*.001, m=-2.)
    new[0][:], new[1][:], new[2][:] = [2., .15], .01, 0.
    t = alloc.build_tables(h, h, old, new, [0])
    assert (np.diff(t.G[1]) >= 0.).all()
    assert (t.pi[1] > .75).all()
    # Perfect feasibility makes the entire paid screen the objective gain.
    certain = (*old[:3], np.ones(1), *old[4:])
    screen = alloc._screen(certain, old[0], h, .25, None, np.array([0]))[0][0]
    bound = alloc.omission_bounds(certain, old[0], h, .25, positions=np.array([0]),
                                  paid=np.array([True]))
    assert math.isclose(bound[0], math.exp(screen[-1]), rel_tol=1e-12)
    if v == 0.:
        assert (t.G[1] == 0.).all() and np.isneginf(t.log_G[1]).all()
        assert np.isneginf(screen).all() and np.isneginf(t.log_step_area[1]).all()
    else:
        # Independent tail quadrature of the two factors of the rectangle.
        ref = []
        for b in range(1, h+1):
            s = v*math.sqrt(b/(b*v+.01))
            dx, dy = _tail_quadrature(.8, s), _tail_quadrature(1.-y, s)
            ref.append(np.logaddexp.reduce([math.log(1.-y)+dx, math.log(.8)+dy, dx+dy]))
        np.testing.assert_allclose(screen, ref, atol=2e-10, rtol=0.)
        paid = np.array(ref)+math.log((old[3][0]-.75)/.25)
        np.testing.assert_allclose(t.log_G[1, 1:], paid, atol=2e-10, rtol=0.)
        if v == 9e-5:
            assert paid[0] < -263156. and not t.G[1].any()
            assert not np.exp(t.log_step_area[1]).any()
        else:
            assert math.isclose(t.G[1, 1], 8.946363363e-23, rel_tol=1e-10)
            assert t.G[1, 1] > t.G[0, 1] > 1.501e-26
            np.testing.assert_allclose(t.G[1, 1:], np.exp(paid), rtol=1e-12, atol=0.)
            if h == 2:
                step = math.exp(ref[1])-math.exp(ref[0])
                assert math.isclose(math.exp(t.log_step_area[1, 1]), step, rel_tol=1e-12)
                _, marked = alloc._objective_logs(*t.detail[:4], signed=True)
                assert math.isclose(np.exp(marked[:, 1, 0]).mean(), step, rel_tol=1e-12)
    for mode in ("commit", "stopping", "first_sign"):
        plan = alloc.stopping_plan(t, h, mode)
        assert plan.job == job and plan.lp_upper >= plan.Q_value
        if job == 0:
            assert plan.Q_value == t.G[0, 1]


@pytest.mark.parametrize("v", [9e-5, .0013539686483436408])
def test_paid_log_only_step_compares_with_log_only_price(v):
    old = _menu(0., np.eye(2)*.001, m=-2.6)
    old[1][:], old[2][:] = v, .01
    t = alloc.build_tables(2, 2, old, None, [0])
    assert t.L0[0] > 0. and t.G.max() < np.finfo(float).tiny
    step = t.log_step_area[0, 1]
    assert np.isfinite(step) and step < -744.
    for offset in (-.001, .001):
        logs = np.array([[-np.inf, step+offset, step+offset]])
        outside = np.exp(logs)
        stop = alloc.stopping_values(t, 2, outside, outside, logs)[2]
        assert (stop[0, 1:5] == (offset > 0.)).all()


def test_opening_levels_preserve_direct_gaussian_integral():
    # Re-adding a large baseline can reorder equal opening portfolios.
    d = _menu(0., rows=3)
    d[0][:] = [[.2, .35], [.185, .485], [.57, .36]]
    d[1][:] = [[.0004, .0003], [.03, .005], [.01, .02]]
    d[2][:] = .01
    t = _open(d, 8)
    f, sd, front, pos, fac, ref, area = t.detail
    direct = alloc._area(f, sd, front, pos)
    np.testing.assert_array_equal(area[:, 1:], direct)
    np.testing.assert_array_equal(t.log_area[:, 1:], alloc._log_area(f, sd, front, pos, direct))


def test_paid_screen_log_only_feasibility():
    V = np.eye(2)[None]*.001
    chance = gp.chance_from_moments(np.zeros(1), np.zeros(1), V, (0., 0.), 0., ZA, 0., 1.2, 2., 1.2)
    data = (np.array([[.2, .35]]), np.zeros((1, 2)), np.ones((1, 2)), *chance)
    assert data[3][0] == 0. and np.isfinite(data[-1][0, 9])
    for front, pos in ((EMPTY, -1), (data[0], 0)):
        gain = alloc._screen(data, front, 1, .25, None, np.array([pos]))[0][0, 0]
        assert abs(gain-(math.log(.52)+data[-1][0, 9])) < 1e-11


def test_paid_log_only_constraint_crossing():
    g = alloc.COUNT_GRIDS[1]
    p = np.zeros((1, len(g.t), 4))
    p[..., 0] = 1.
    lp = alloc._log(p)
    lp[0, 0, 1] = -1200.
    pi = np.ones((1, len(g.t)))
    pi[0, g.CHILD[0, 1]] = .5
    G = np.zeros((1, 2))
    logs = alloc._log(G)
    alloc._paid_gains(g, p, pi, .25, np.ones_like(G), np.array([True]), G, logs, 0.,
                      log_P=lp, log_diff_area=logs[:, 1:].copy())
    assert G[0, 1] == 0. and logs[0, 1] == -1200.


def test_close_sd_positive_part_increment():
    a, b = .2, .2*(1.+1e-9)
    sd = np.array([[[a, 0.], [b, 0.], [b, 0.]]])
    _, logs = alloc._objective_logs(np.array([[.4, 0.]]), sd, EMPTY, np.array([-1]))
    integral = (b-a)*quad(lambda z: math.exp(-.5*(.6/(a+z*(b-a)))**2), 0., 1.)[0]
    assert math.isclose(math.exp(logs[0, 0]), integral/math.sqrt(2.*math.pi), rel_tol=1e-13)
    assert logs[0, 1] == -np.inf


def _rectangle_quadrature(f, sd, first, path):
    # Tensor quadrature of the realized rectangle outside the frontier.
    # Split at every corner and at the first-sign discontinuity.
    nodes, weights = np.polynomial.legendre.leggauss(36)
    def axis(i):
        cuts = np.unique(np.r_[-12., 0., 12., (np.r_[path[:, i], 1.]-f[i])/sd[i]])
        half = .5*np.diff(cuts)[:, None]
        z = (cuts[:-1, None]+half*(nodes+1.)).ravel()
        w = (half*weights).ravel()*np.exp(-.5*z*z)/math.sqrt(2.*math.pi)
        residual = math.sqrt(sd[i]**2-first[i]**2)
        lower = ndtr(-z*first[i]/residual) if residual else (z < 0.).astype(float)
        return f[i]+sd[i]*z, np.stack((w, 2*w*lower, 2*w*(1.-lower)))
    x, px = axis(0)
    y, py = axis(1)
    area = np.zeros((len(x), len(y)))
    left = -np.inf
    for right, top in zip(np.r_[path[:, 0], 1.], np.r_[1., path[:, 1]]):
        width = np.maximum(right-np.maximum(left, x), 0.)
        area += np.outer(width, np.maximum(top-y, 0.))
        left = right
    return px @ area @ py.T


def test_abel_increments_against_bivariate_quadrature():
    f = np.array([[.14, .72], [.39, .44], [.73, .17], [.52, .63]])
    front, pos = f[:3], np.array([0, 1, 2, -1])
    sd = np.broadcast_to([[.14, .17], [.19, .22]], (4, 2, 2))
    gains, steps = alloc._objective_logs(f, sd, front, pos)
    levels, signed = alloc._objective_logs(f, sd, front, pos, signed=True)
    for i, j in enumerate(pos):
        path = np.delete(front, j, axis=0) if j >= 0 else front
        base = ((front[j+1, 0] if j < 2 else 1.)-f[i, 0])*(
                (front[j-1, 1] if j else 1.)-f[i, 1]) if j >= 0 else 0.
        a, b = [_rectangle_quadrature(f[i], s, sd[i, 0], path) for s in sd[i]]
        np.testing.assert_allclose(np.exp(gains[i]), [a[0, 0]-base, b[0, 0]-base], atol=2e-14, rtol=0.)
        np.testing.assert_allclose(np.exp(steps[i, 0]), b[0, 0]-a[0, 0], atol=2e-14, rtol=0.)
        for k, q in enumerate((a, b)):
            np.testing.assert_allclose(np.exp(levels[:, i, k])-base,
                                       q[1:, 1:].ravel()-base, atol=2e-14, rtol=0.)
        np.testing.assert_allclose(np.exp(signed[:, i, 0]), (b-a)[1:, 1:].ravel(),
                                   atol=2e-14, rtol=0.)


# 5. Inference. Reuse the published v7 fixtures and their independent references.
def _check_admission(m, h, V, expected, theta=None, tau=0., lam=0., tol=1e-8):
    lp, ln = gp._admission(np.array([m]), np.array([h]), V[None], theta, tau, ndtri(.05), lam)
    assert abs(np.logaddexp(lp[0], ln[0])) < 1e-14
    actual = np.exp(lp[0])
    assert abs(actual-expected) < tol
    assert (actual >= .75) == (expected >= .75)
    return lp[0], ln[0]


@pytest.mark.parametrize("fitted", [False, True])
def test_full_tilt_against_nested_quad(fitted):
    m, h, theta, tau = -1.8, 0., (0., 0.), 0.
    V = np.diag([.01, .01, .25, .04])
    expected = .6196996886268461
    if fitted:
        # Pre-observation state of the audited AlwaysTilt run, Het-RZDT2 B60 s100.
        m, h, tau = -4.230623333169237, 1.1965631190264148, .6521308740122084
        theta = (.4823609061342513, -.46793455296619857)
        V = np.array([
            [.33504990966809306, -.0010548831354067, -.01158260516644454, .01131376869165879],
            [-.0010548831354067, .05735115829826164, -.02089712152153656, .02016306913617857],
            [-.01158260516644454, -.02089712152153656, .13272008413698988, -.08114730186969808],
            [.01131376869165879, .02016306913617857, -.08114730186969808, .1934883408582802]])
        expected = .740728561916419
    # Independent dense conditioning and adaptive integration in (h,kappa).
    a, k = theta
    Z, R = [1, 3], [0, 2]
    L = np.linalg.cholesky(V[np.ix_(Z, Z)])
    A = np.linalg.solve(L, V[np.ix_(Z, R)]).T
    cov = V[np.ix_(R, R)]-A@A.T
    za = ndtri(.05)
    def density(x, y):
        scale, slope = [h, k]+L@[x, y]
        loc, offset = [m, a]+A@[x, y]
        r = np.exp(slope/2)
        b = np.array([r*np.exp(-gp.link(scale)/2), 1.])
        gap = r*za-offset-b[0]*(loc-tau)
        return ndtr(gap/np.sqrt(b@cov@b))*np.exp(-.5*(x*x+y*y))/(2*np.pi)
    exact = quad(lambda x: quad(lambda y: density(x,y), -10., 10., epsabs=1e-11)[0],
                 -10., 10., epsabs=1e-11)[0]
    assert abs(exact-expected) < 1e-10
    _check_admission(m, h, V, exact, theta, tau, 1.)


@pytest.mark.parametrize("lam,expected", [(.5,.6959950470245228), (1.,.619604118206913)])
def test_uncertain_offset(lam, expected):
    V = np.diag([.01, 0., .25, 0.])
    _check_admission(-1.8, 0., V, expected, (0.,0.), lam=lam, tol=1e-6)


def test_mixed_tilt_broad_location_near_cutoff():
    sd = np.exp(.5*gp.link(0.))
    V = np.diag([(.75*sd)**2, 0., .16, 0.])
    _check_admission(-2.2*sd, 0., V, .7500586643284484, (0.,0.), lam=.5)


def _mixed_reference(m, h, V, theta, tau, lam, order):
    # Independent bisection and dense conditioning in (a,kappa,h,mu) order.
    perm = [2,3,1,0]
    L = np.linalg.cholesky(V[np.ix_(perm,perm)])
    x,w = roots_hermitenorm(order)
    w /= w.sum()
    a = theta[0]+L[0,0]*x[:,None]
    k = theta[1]+L[1,0]*x[:,None]+L[1,1]*x
    za,r = ndtri(.05),np.exp(.5*k)
    lo,hi = np.minimum(za,za-a/r),np.maximum(za,za-a/r)
    for _ in range(60):
        z = (lo+hi)/2
        below = (1-lam)*ndtr(z)+lam*ndtr(za+a+r*(z-za)) <= .05
        lo,hi = np.where(below,z,lo),np.where(below,hi,z)
    scale = h+L[2,0]*x[:,None]+L[2,1]*x
    loc = m+L[3,0]*x[:,None]+L[3,1]*x
    sd = np.exp(.5*gp.link(scale[...,None]+L[2,2]*x))
    q = (tau+sd*z[...,None]-loc[...,None]-L[3,2]*x)/L[3,3]
    return w @ (ndtr(q) @ w) @ w


@pytest.mark.parametrize("vm,vh,lam,m,expected", [
    (.75,.04,.35,-2.2920,.752423426), (.75,.04,.70,-2.3040,.750530389),
    (.50,.09,.35,-2.2064,.749767009), (.50,.09,.70,-2.2259,.749980569)])
def test_mixed_tilt_eligibility(vm, vh, lam, m, expected):
    V = np.diag([vm,vh,.16,.04])
    exact = _mixed_reference(m, 0., V, (0.,0.), 0., lam, 48)
    assert abs(exact-expected) < 5e-10
    _check_admission(m, 0., V, exact, (0.,0.), lam=lam)


def test_mixed_tilt_fitted_site():
    # Homo-Null-20 B160 s104, paid site 0 immediately after evaluation 49.
    m,h,tau = -.45769580226023915,-2.619540371653922,.14633788893766136
    theta,lam = (-.10244046914681249,-.0039151611180099485),.0876268028554962
    V = np.array([
        [.04705669758817083, -2.997222691723321e-7, 1.915231818046861e-5, 5.545673371878198e-6],
        [-2.997222691723321e-7, .04167749556349214, -.004928077976506019, .0010383247408076294],
        [1.915231818046861e-5, -.004928077976506019, .5396073949322372, -.009382650876514732],
        [5.545673371878198e-6, .0010383247408076294, -.009382650876514732, .3541142758670285]])
    exact = _mixed_reference(m, h, V, theta, tau, lam, 100)
    assert abs(exact-.751794374332) < 2e-12 and exact > .75
    _check_admission(m, h, V, exact, theta, tau, lam)


def test_mixed_tilt_narrow_and_fixed_locations():
    # High-order references integrating h analytically, including the
    # zero-variance limit. Both rows share the global tilt grid.
    V = np.array([np.diag([v,.5,.25,.04]) for v in (1e-8,0.)])
    lp,ln = gp._admission(np.full(2,-1.5), np.zeros(2), V, (0.,0.), 0., ndtri(.05), .5)
    np.testing.assert_allclose(np.exp(lp), [.38800327138535,.38800327202335], atol=1e-8, rtol=0.)
    np.testing.assert_allclose(np.logaddexp(lp,ln), 0., atol=1e-14)


def test_correlated_offset_and_location():
    V = np.diag([.05, 0., .25, 0.])
    V[0,2] = V[2,0] = .65*np.sqrt(.05*.25)
    _check_admission(-2., 0., V, .7027485366383595, (0.,0.), lam=1.)


@pytest.mark.parametrize("rho,expected", [(.95,.6284468454602419), (-.95,.8137219916054571),
                                           (-1.,.8364986637946671)])
def test_correlated_scale_and_location(rho, expected):
    V = np.diag([.17,.6])
    V[0,1] = V[1,0] = rho*np.sqrt(.17*.6)
    _check_admission(-2., 0., V, expected, tol=1e-12 if rho == -1. else 1e-6)


def test_rare_tail_log_mass():
    lp, _ = gp._admission(np.array([4.]), np.zeros(1), np.diag([.01,.5])[None],
                          None, 0., ndtri(.05), 0.)
    assert abs(lp[0]+873.326009) < .05


@pytest.mark.parametrize("m,v,h,a,k", [(-2.,4.,-13.,-1.,4.), (-1.,1.,-11.,-1.,-2.)])
def test_steep_tilt_schur_remainder(m, v, h, a, k):
    info = gp.marginal_fisher(m, v, h, (a,k), 0., ndtri(.05), 1.)
    assert np.isfinite(info).all() and 0. < 1.-v*info[0,0] < 1.


def test_fixed_location_scale_tilt_labels():
    V = np.diag([0.,0.,.05,.04])[None]
    aux = np.zeros((1,12))
    za = ndtri(.05)
    aux[0,[0,4,6,8]] = [-2.1,1.,za,1.]
    lp, ln = gp._admission(aux[:,0], aux[:,1], V, (0.,0.), 0., za, 1.)
    aux[0,9:11] = lp[0], ln[0]
    con = alloc.constraint_atoms(V, aux)
    z = con.mu/con.sd
    event = log_ndtr(za+con.a+np.exp(.5*con.kappa)*(z-za))
    np.testing.assert_array_equal(con.feasible, event <= np.log(.05))
    w = np.exp(con.log_weights)
    assert abs(w.sum()-1.) < 1e-14
    assert abs(w[~con.feasible].sum()-np.exp(ln[0])) < 1e-14
    assert 0. < w[~con.feasible].sum() < 1.


@pytest.mark.parametrize("m,v,vh,expected", [(-1.65,1e-6,.5,.503581),(-2.1,.01,.6,.733464)])
def test_admission_against_quad(m,v,vh,expected):
    za = ndtri(.05)
    V = np.diag([v,vh])[None]
    lp,ln,_ = gp.chance_log_and_event_probability(np.array([m]),np.zeros(1),V,None,0.,za)
    def integrand(x):
        boundary = za*np.exp(.5*gp.link(np.sqrt(vh)*x))
        return ndtr((boundary-m)/np.sqrt(v))*np.exp(-.5*x*x)/np.sqrt(2*np.pi)
    exact = quad(integrand,-11,11,points=[0.],epsabs=1e-12)[0]
    assert abs(lp[0]-np.log1p(-np.exp(ln[0]))) < 1e-12
    assert abs(np.exp(lp[0])-exact)<1e-6 and abs(exact-expected)<1e-6
    assert np.exp(lp[0]) < .75


def test_tilt_boundary_both_directions_and_point_masses():
    za = ndtri(.05)
    for lam,a in ((.35,.6),(1.,-3.)):
        theta = np.array([a,.2])
        crit = gp.conditional_boundary(a,.2,lam,za)
        assert abs((1-lam)*ndtr(crit)+lam*ndtr(za+a+np.exp(.1)*(crit-za))-.05) < 1e-13
        V = np.diag([0.,.64,0.,0.])[None]
        m = crit*np.exp(.5*gp.link(.25))
        lp,_,_ = gp.chance_log_and_event_probability(np.array([m]),np.zeros(1),V,theta,0.,za,lam)
        assert abs(np.exp(lp[0])-ndtr(-np.sign(crit)*.25/.8))<1e-12
    v = np.zeros((2,2,2))
    v[:,0,0] = 1.
    lp,ln,_ = gp.chance_log_and_event_probability(np.array([50.,-50.]),np.zeros(2),v,None,0.,za)
    assert np.isfinite(lp[0]) and np.isfinite(ln[1]) and max(lp[0],ln[1]) < -1000.


@pytest.mark.parametrize("lam",[0.,.35,1.])
def test_normalized_compressed_likelihood(lam):
    y = np.array([-.4,1.,3.,-1.,.5,0.])
    tau,mu,h,a,k,za = 0.,-.55,-.2,.64,.2,ndtri(.05)
    eta = gp.link(h)
    sd = np.exp(eta/2)
    z = (mu-tau)/sd
    g = za+a+np.exp(k/2)*(z-za)
    def density(t):
        s = 1 if t>tau else -1
        ratio = 1-lam+lam*ndtr(s*g)/ndtr(s*z)
        return np.exp(-.5*((t-mu)/sd)**2)/sd/np.sqrt(2*np.pi)*ratio
    assert abs(sum(quad(density,*interval)[0] for interval in
                   [(-np.inf,tau),(tau,np.inf)])-1.) < 1e-12
    ll = gp.tilt_likelihood(len(y),y.mean(),np.sum((y-y.mean())**2),
                            (y>tau).sum(),mu,eta,tau,g,lam)
    assert abs(ll-sum(np.log(density(t)) for t in y))<1e-12


@pytest.mark.parametrize("name,m,var,ref", [
    ("N", -2.0275732, [1e-8, .04, .49, .25], .750001101),
    ("D", -2.0238895, [0., .04, .49, .25], .748138298),
    ("P", -1.9568244, [.0009, .0049, .36, .04], .749593253),
])
def test_reciprocal_threshold(name, m, var, ref):
    def integrate(order):
        x, w = roots_hermitenorm(order)
        w /= w.sum()
        sm, sh, sa, sk = np.sqrt(var)
        z = (m+sm*x[:, None])/np.exp(.5*gp.link(sh*x[None]))
        q = (.05-.3*ndtr(z))/.70
        a = ndtri(q.clip(0., 1.))-ZA
        d = (a[..., None]-np.exp(.5*sk*x)*(z[..., None]-ZA))/sa
        return w@((ndtr(d)@w)@w)
    estimates = np.array([integrate(n) for n in (32, 64, 96)])
    assert np.max(abs(estimates-ref)) < 1e-9, name
    _check_admission(m, 0., np.diag(var), estimates[-1], (0., 0.), lam=.70, tol=1e-9)


@pytest.mark.parametrize("m,h,a,k,lam,tau,expected", [
    (-2.268740, .16, .12, -.13, .43, .05, .749000177),
    (-1.601135, -.34, -.14, .18, .81, .12, .751000079)])
def test_correlated_mixed_dense_reference(m, h, a, k, lam, tau, expected):
    B = np.array([[.55, 0., 0., 0.], [.12, .20, 0., 0.],
                  [-.18, .10, .35, 0.], [.09, -.08, .135, .29]])
    V = B@B.T
    ref = _mixed_reference(m, h, V, (a, k), tau, lam, 64)
    assert abs(ref-expected) < 1e-8
    _check_admission(m, h, V, ref, (a, k), tau, lam, tol=1e-6)


def test_correlated_rank_one_crossing():
    d = np.array([.35, .08, .19, .10])
    def crossing(x):
        z = (-1.8+.35*x)*np.exp(-.5*gp.link(.08*x))
        return .3*ndtr(z)+.7*ndtr(ZA+.19*x+np.exp(.05*x)*(z-ZA))-.05
    ref = ndtr(brentq(crossing, -8., 8.))
    _check_admission(-1.8, 0., np.outer(d, d), ref, (0., 0.), lam=.7, tol=1e-6)


@pytest.mark.parametrize("rank", range(5))
def test_covariance_support_and_point_mass(rank):
    var = np.zeros(4)
    var[:rank] = [.25, .03, .04, .02][:rank]
    V = np.diag(var)
    R, inv = gp.psd_root(V)
    np.testing.assert_allclose(R@R, V, atol=1e-15)
    np.testing.assert_allclose(R@inv, np.diag(var>0), atol=1e-15)
    m = -2.
    if rank == 0:
        _check_admission(m, 0., V, 1., (0., 0.), lam=.4)
        _check_admission(-1., 0., V, 0., (0., 0.), lam=.4)
        return
    # Integrate h, a and kappa with independent quadrature even when their
    # variances vanish. Location remains strictly stochastic on these rows.
    x, w = roots_hermitenorm(32)
    w /= w.sum()
    h, a, k = (np.sqrt(v)*x for v in var[1:])
    lo = np.minimum(ZA, ZA-a[:, None]/np.exp(.5*k))
    hi = np.maximum(ZA, ZA-a[:, None]/np.exp(.5*k))
    for _ in range(60):
        z = .5*(lo+hi)
        safe = .6*ndtr(z)+.4*ndtr(ZA+a[:, None]+np.exp(.5*k)*(z-ZA)) <= .05
        lo, hi = np.where(safe, z, lo), np.where(safe, hi, z)
    ref = w@(ndtr((z[..., None]*np.exp(.5*gp.link(h))-m)/.5)@w)@w
    _check_admission(m, 0., V, ref, (0., 0.), lam=.4, tol=1e-6)


def test_shrinkage_deployable_ties_clipping_and_raw_ablation():
    model = gp.ConstraintModel()
    model.num = model.den = 1.
    assert model._choose_lambda() == 0.
    model.steps = 1
    for a, b, v, d, expected in ((0., 0., 0., 0., 0.), (1., 1., 1., 2., 0.),
            (-1., 1., 0., 2., 0.), (.5, 1., 0., -.25, 0.),
            (1., 2., .5, 1., .25), (5., 2., 1., 3., 1.)):
        model.num, model.den, model.null_var, model.D_tail = a, b, v, d
        assert model._choose_lambda() == expected
    model.tail_mode = "raw_shrink_tilt"
    model.num, model.den, model.D_tail = .35, 1., -100.
    assert model._choose_lambda() == .35
    model.num = 1.e-6
    assert model._choose_lambda() == 0.


def _fit(model):
    rng = np.random.default_rng(102)
    U = rng.random((20, 3))
    y = rng.normal(size=(20, 3))-.8
    model.fit(U, np.full(20, 3.), y.mean(1), y.var(1)*3, y)
    return U


@pytest.mark.parametrize("basis", ["box", "spectral"])
def test_shadow_null_variance_and_deployed_loss_before_assimilation(basis):
    model = gp.ConstraintModel(basis=basis)
    U = _fit(model)
    assert model.lambda_t == 0. and not model.active_state.tail and model.tilt_state.tail
    A = B = V = C = deployed = 0.
    for i, y in enumerate((-.25, .45, -.8, -.92, 1.2)):
        t, w = model.grid
        x = U[i]
        j = len(model.gauss_states)
        before = model._before(x, i)
        def forecast(k, lam):
            return gp.predictive_cdf(model.all_states[k], before[k], model.grid,
                                     model.threshold, model.za, lam)
        N, T, G = forecast(j, 0.), forecast(j, 1.), forecast(model.active_var, 0.)
        I = ((y-model.offset)/model.unit <= t)
        d = w*(T-N)
        A += (I-N)@d
        B += (T-N)@d
        C += w@((G-I)**2-(N-I)**2)
        deployed += w@((G-I)**2)
        # Enumerate the categorical intervals of the ordered grid exactly.
        order = np.argsort(t)
        p = np.diff(np.r_[0., N[order], 1.])
        indicators = np.arange(len(p))[:, None] <= np.arange(len(t))
        V += p@(((indicators-N[order])@d[order])**2)
        altered = deepcopy(model)
        altered.prequential_score_step(x, -y, i)
        model.prequential_score_step(x, y, i)
        for k in range(len(model.all_states)):
            for component in range(3):
                np.testing.assert_array_equal(model.before[k][component], altered.before[k][component])
        np.testing.assert_allclose([model.num, model.den, model.null_var, model.D_tail, model.deployed_loss_sum],
                                   [A, B, V, C+2*A-B, deployed], rtol=0., atol=5e-14)
        model.update(x, y, i)
        assert model.tilt_state.episode is None


def _dense_block(h, m, v, samples):
    b = len(samples)
    S = np.exp(gp.link(h))
    C = np.eye(b)*S+v
    M = np.linalg.solve(C, np.eye(b)*S*gp.link_deriv(h))
    score = .5*((samples-m)@M@np.linalg.solve(C, samples-m)-np.trace(M))
    return score, .5*np.trace(M@M)


def test_fixed_cavity_prefix_replacement_against_dense_covariance():
    model = gp.ConstraintModel(use_tail_gp=False, use_heteroscedastic=False)
    U = _fit(model)
    state = model.active_state
    x0, C0 = state.x.copy(), state.C.copy()
    m, h, V, A = model._before(U[0], 0)[0][:4]
    samples = np.array([.13, -.86, 1.55, -.2, -.1, .9, .21, .24])
    for b in range(1, 9):
        prefix = samples[:b]
        obs = model.offset+model.unit*samples[b-1]
        model.prequential_score_step(U[0], obs, 0)
        model.update(U[0], obs, 0)
        ep = state.episode
        assert ep.i == 0 and ep.b == b
        expected = _dense_block(h[0], m[0], V[0, 0, 0], prefix)
        np.testing.assert_allclose([ep.score, ep.information], expected, atol=1e-12, rtol=0.)
        score, J = expected
        C = np.linalg.inv(np.linalg.inv(C0)+J*A.T@A)
        np.testing.assert_allclose(state.C, C, atol=1e-12, rtol=0.)
        np.testing.assert_allclose(state.x, x0+C@A[0]*score, atol=1e-12, rtol=0.)
        # The high-variance fixed cavity from V71_Admission_Checks.
        v = 4*np.exp(gp.link(0.))
        s = gp.block_scale_score_gaussian(0., 0., v, b, prefix.mean(), prefix.var()*b)
        J = gp.block_scale_information_gaussian(0., v, b)
        np.testing.assert_allclose([s, J], _dense_block(0., 0., v, prefix), atol=1e-12, rtol=0.)
    model.prequential_score_step(U[1], -.3, 1)
    model.update(U[1], -.3, 1)
    assert state.episode.i == state.episode.b == 1
    model.start_episode()
    assert state.episode is None
    _fit(model)
    assert model.active_state.episode is None


# 6. Conditioned kernel fits.
@pytest.mark.parametrize("deterministic", [False, True])
def test_kernel_fixed_pivot_gradients(deterministic):
    rng = np.random.default_rng(101)
    X = rng.uniform(-.5, .5, (24, 4))
    n = np.full(len(X), 3.)
    y = rng.normal(size=len(X))
    ids = np.array([0, 1, 3, 7, 9, 12, 19])
    c = .13
    loss = gp.kernel_loss(X, n, y, np.ones(len(X)), ids, c=c, deterministic=deterministic)
    p = np.r_[.1, .35, -.2, .2, -.3, .4, -.2]
    eps = 1.e-5
    for w in ((0., .35) if deterministic else (0., .35, 1.)):
        p[1] = w
        f, g = loss(p)
        finite = []
        for k, d in enumerate(eps*np.eye(len(p))):
            if k == 1 and w in (0., 1.):
                direction = 1.-2*w
                a, b = loss(p+direction*d)[0], loss(p+2*direction*d)[0]
                finite.append(direction*(-3*f+4*a-b)/(2*eps))
            else:
                finite.append((loss(p+d)[0]-loss(p-d)[0])/(2*eps))
        np.testing.assert_allclose(g, finite, rtol=3e-6, atol=3e-6)
        # Independent dense projection of the covariance derivative.
        _, _, B, d = gp.mean_features(X, np.r_[p[0], 0., p[3:]], ids, c=c, deterministic=True)
        M = B[:, 1:]@B[:, 1:].T+np.diag(d)
        A = np.exp(p[0])*X@X.T/(X.shape[1]*c)
        C = w*A+(1.-w)*M+np.diag(1e-10+np.zeros(len(X)) if deterministic else
                                     1e-10+np.exp(gp.link(p[2]))/n)
        W = np.linalg.inv(C)
        P = W-np.outer(W.sum(0), W.sum(1))/W.sum()
        dw = .5*np.sum((P-np.outer(P@y, P@y))*(A-M))
        assert abs(g[1]-dw) < 1e-8


@pytest.mark.parametrize("case", ["affine", "off_span", "nearly_singular", "noisy_linear"])
def test_support_profile_kkt_and_interpolation(case):
    rng = np.random.default_rng(100)
    U = rng.random((32, 4))
    if case == "nearly_singular":
        U[:, 3] = U[:, 1]+1.e-16*U[:, 3]
    noisy = case == "noisy_linear"
    y = .2+U@np.array([1., -2., .1, .8])
    if case == "off_span":
        y += .15*np.abs(U-np.roll(U, -1, axis=1)).sum(1)
    n = np.full(len(y), 2.)
    sse = np.full_like(y, .05 if noisy else 0.)
    model = gp.ResponseGP()
    model.fit(U, n, y, sse)
    info = model.ard_history[-1]
    assert bool(info["linear_out_of_support"]) == (case == "off_span")
    assert model.linear_out_of_support_count == int(case == "off_span")
    assert model.fixed_fallback_count == model.selected_fit_nonconverged_count == 0
    assert model.unqualified_interior_count == int(not info["phases"]["ard"]["qualified"])
    assert len(model.phi) == U.shape[1] and 0. <= model.params[1] <= 1.
    assert info["projected_gradient"] <= 1e-3
    assert info["objective"] == min(s["objective"] for s in info["phases"].values() if s["qualified"])
    for phase in ("linear", "matern", "ard"):
        fit = info["phases"][phase]
        if fit["qualified"]:
            assert fit["projected_gradient"] <= 1e-3
            if fit["weight"] == 0.:
                assert fit["weight_gradient"] >= -1e-3
            if fit["weight"] == 1.:
                assert fit["weight_gradient"] <= 1e-3
    assert model.deterministic == (not noisy)
    if not noisy:
        pred = model.predict(U)
        np.testing.assert_array_equal(pred[0], y)
        assert not np.any(pred[1:]) and info["source"] != "fixed"
        if case != "off_span":
            assert model.params[1] == 1.
    else:
        assert (model.predict(U)[2] > 0.).all()
    constraint = gp.ConstraintModel(use_tail_gp=False)
    constraint.fit(U, n, y, np.zeros_like(y))
    assert not constraint.deterministic


def test_clean_same_prefix_solver_timing():
    from s_hetmoo_v7 import surrogate_v7 as previous
    p = worker._build_problem("ED-Staff-24")
    sim, rng, _ = map(np.random.default_rng, np.random.SeedSequence(102).spawn(3))
    proj = gp.projection_lattice(p)
    X = opt._initial(p, opt.FHHetKGConfig(total_budget=300), rng, proj)
    observations = np.array([p.simulate(x, sim)[0] for x in X])
    _, idx, n = np.unique(X, axis=0, return_index=True, return_counts=True)
    order = np.argsort(idx)
    first = idx[order]
    U, n, y = p.normalize(X[first]), n[order], observations[first]
    times = []
    for module in (previous, gp):
        model = module.ResponseGP("box", proj_U=proj)
        start = perf_counter()
        model.fit(U, n, y, np.zeros(len(n)))
        times.append(perf_counter()-start)
        np.testing.assert_array_equal(model.predict()[0], y)
    print("ED s102 objective-one same-prefix seconds, v7 and v7.1", times)
    assert model.linear_out_of_support_count == 1


# 7. Calendar, method isolation, menu accounting and in-memory panel checks.
def test_strict_development_seed_guard(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Rejected seed reached the RNG or simulator")
    monkeypatch.setattr(worker, "_build_problem", forbidden)
    monkeypatch.setattr(np.random, "SeedSequence", forbidden)
    assert worker.DEV_SEEDS == opt.DEV_SEEDS == range(100, 105)
    for seed in (*range(100, 105), np.int64(101), np.uint32(103)):
        opt.check_seed(seed)
    bad = [99, 105, True, "100", 100., None, np.timedelta64(100, "ns"), np.bool_(True),
           np.float64(103), np.array(103), *range(300, 320)]
    for seed in bad:
        with pytest.raises(ValueError):
            worker.run_single_experiment("Het-RZDT2", 60, "FH-HetKG", seed)
        with pytest.raises(ValueError):
            worker.shard_binding([dict(seed=seed)], worker.V71_SOURCE_SHA256)
        with pytest.raises(ValueError):
            opt.FHHetKGOptimizer(None).run(seed)


def test_retention_independent_of_H_and_omitted_union():
    data = _menu(0., np.diag([.04, 0.]), m=-2., rows=16)
    data[0][:, 0] = np.linspace(.1, .9, 16)
    data[1][:] = 0.
    earlier = [.0001, .001, .55, .6]
    for marked in (False, True):
        def make(H):
            return alloc.build_tables(3, H, data, data, [], allow_replication=False,
                                      first_sign=marked, prescreen_bounds=earlier, reserves=[15])
        small, large = make(3), make(6)
        assert small.indices == large.indices == tuple(("open", i) for i in [0, 1, 2, 3, 4, 15])
        np.testing.assert_array_equal(small.G, large.G)
        bounds = (1.-data[0][5:15]).prod(1)
        if not marked:
            bounds *= data[3][5:15]
        for t, H in ((small, 3), (large, 6)):
            assert t.omitted_count == len(bounds)+len(earlier)
            assert abs(t.omission_bound-np.sort(np.r_[bounds, earlier])[-H:].sum()) < 1e-13
    paid = alloc.omission_bounds(data, EMPTY, 3, .25, paid=np.ones(16, bool))
    baseline = np.maximum(0., data[3]-.75)/.25
    np.testing.assert_allclose(paid, (data[3]-baseline)*(1.-data[0]).prod(1), atol=1e-13)


def _auxiliary_record():
    jobs = [dict(step=i+3, kind="open", site_id=i+2, x=[i+2], h=3-i, H=3-i,
                 reserved=3-i, committed=1, delivered=1, released=2-i,
                 bins=[2], static_block=1, lp_upper_gap=0., global_lp_gap=0., omission_bound=i*.1,
                 exploration_tie=False, support_failure=False, rebuild_interrupt=False) for i in range(3)]
    shared = dict(n_audits=0, n_audit_repeats=0, n_seq_rep=0, support_failure_count=0,
                  rebuild_interrupt_count=0, committed_block_hist={1: 3},
                  delivered_block_hist={1: 3}, episode_len_hist={1: 3},
                  reserved_block_hist={1: 1, 2: 1, 3: 1}, released_capacity_total=3,
                  omission_bound_mean=.1)
    extra = dict(per_decision=jobs, n_init=2, n_init_unique=2, n_seq_explore=3,
                 init_coords=[[0], [1]], audit_events=[], basis_lock_step=None, **shared)
    return dict(budget=5, problem="Het-RZDT2", n_unique_designs=5, n_replications=0,
                total_evals=5, total_physical_evals=5, extra=extra,
                config=dict(alloc_mode="stopping", allow_replication=True,
                            horizon_mode="single_job"), **shared)


def _rebalance(r, n):
    r.update(n_unique_designs=n, n_replications=5-n, n_seq_rep=5-n)
    r["extra"].update(n_seq_explore=n-2, n_seq_rep=5-n)


def test_auxiliary_inflated_and_deflated_calendar_mutations():
    r = _auxiliary_record()
    worker.validate_accounting(r)
    for n in (2, 3, 4):
        bad = deepcopy(r)
        _rebalance(bad, n)
        with pytest.raises(ValueError):
            worker.validate_accounting(bad)
    # One of the three nominal opens is actually a repeat. An inflated
    # five-unique record now balances every total while violating delivery.
    r["extra"]["per_decision"][1].update(kind="replicate", x=[0], site_id=0)
    r["extra"]["per_decision"][2].update(site_id=3)
    with pytest.raises(ValueError):
        worker.validate_accounting(r)
    _rebalance(r, 4)
    worker.validate_accounting(r)
    for change in (dict(site_id=1), dict(kind="open"), dict(x=[1]), dict(released=0),
                   dict(bins=[4]), dict(delivered=2), dict(rebuild_interrupt=True)):
        bad = deepcopy(r)
        bad["extra"]["per_decision"][1].update(change)
        with pytest.raises(ValueError):
            worker.validate_accounting(bad)


@pytest.mark.parametrize("method", ["FH-HetKG", "FH-HetKG-FirstSign"])
def test_paid_end_to_end_frozen_masks_and_raw_sign_replay(monkeypatch, method):
    signed = method.endswith("FirstSign")
    function = "first_sign_plan" if signed else "stopping_plan"
    plans = []
    def capture(table, H, *args):
        plan = getattr(alloc, function)(table, H, *args)
        masks = plan.sign_masks if signed else plan.stop_mask
        j = plan.job
        plans.append((masks, masks.copy(), table.partitions[j], table.detail[0][j].copy()))
        return plan
    monkeypatch.setattr(opt, function, capture)
    item = dict(problem="Het-RZDT2", budget=60, method=method, seed=100, idx=0,
                item_key=method, record_trace=True)
    row = json.loads(json.dumps(worker._exec_item(item), allow_nan=False))
    binding = worker.shard_binding([item], worker.V71_SOURCE_SHA256)
    worker.validate_v71_record(row, item, binding)
    extra = row["extra"]
    trace = {j["step"]: j["draws"] for j in extra["decision_trace"]}
    assert row["support_failure_count"] == 0 and row["n_audits"] == 2
    assert row["environment"]["cpu"] and row["environment"]["blas"]
    assert all(lib["num_threads"] == 1 for lib in row["environment"]["blas"])
    jobs = extra["per_decision"]
    assert len(plans) == len(jobs) and any(not j["exploration_tie"] for j in jobs)
    assert sum(len(draws) for draws in trace.values()) == 60-extra["n_init"]
    for j, (current, saved, partition, center) in zip(jobs, plans):
        np.testing.assert_array_equal(current, saved)
        assert j["H"] == j["h"] <= 8 and j["prescreen_count"] > 0
        if j["exploration_tie"]:
            assert j["delivered"] == 1 and j["kind"] == "open"
            continue
        draws = trace[j["step"]]
        if signed:
            bits = np.array(draws[0]["y"][:2])/partition.ref > center
            assert j["first_sign"] == 2*int(bits[0])+int(bits[1])
            saved = saved[j["first_sign"]]
        state = 0
        for k, draw in enumerate(draws):
            z = partition.bin(draw["y"])
            assert j["bins"][k] == z
            state = alloc.COUNT_GRIDS[j["h"]].CHILD[state, z]
            if not j["rebuild_interrupt"]:
                assert saved[state] == (k+1 == j["delivered"])
    for change in (dict(seed=104), dict(v71_source_sha256="changed"), dict(_manifest_idx=9)):
        with pytest.raises(ValueError):
            worker.validate_v71_record(dict(row, **change), item, binding)
    for name in ("step", "is_repeat", "x"):
        bad = deepcopy(row)
        event = bad["extra"]["audit_events"][0]
        event[name] = dict(step=1, is_repeat=not event["is_repeat"], x=extra["init_coords"][0])[name]
        with pytest.raises(ValueError):
            worker.validate_accounting(bad)
    # P0-14 and P1-02. Keep all calendar totals and both summary copies in sync.
    assert len(trace[15]) > 1
    for field in ("delivered_block", "committed_block", "rebuild", "omission_bound_mean"):
        bad = deepcopy(row)
        action = bad["extra"]["decision_trace"][0]
        if field == "rebuild":
            action["draws"][0]["rebuild"] = True
        elif field == "omission_bound_mean":
            bad[field] = bad["extra"][field] = row[field] + .01
        else:
            action[field] = 9
        with pytest.raises(ValueError):
            worker.validate_accounting(bad)
        with pytest.raises(ValueError):
            worker.validate_v71_record(bad, item, binding)
    reviews = extra["prescreen_audit"]
    assert [r["step"] for r in reviews] == [jobs[0]["step"], jobs[-1]["step"]]
    for review in reviews:
        job = next(j for j in jobs if j["step"] == review["step"])
        assert review["retained_open_count"] == job["opening_count"]
        assert review["pool_size"] == job["opening_count"] + job["prescreen_count"]


def test_prescreen_audit_matched_pool_and_unchanged_trajectory(monkeypatch):
    """P1-03. Compare all three milestones to a run with no diagnostic predictions."""
    p = worker._build_problem("ED-Staff-24")
    cfg = opt.FHHetKGConfig(total_budget=40, n_candidates=32, record_trace=True)
    # Compare the moments saved before a potential multi-draw final episode
    # with an independent, unscreened prediction on that same history.
    openings = opt._openings
    def compare_pool(*args):
        models, ref, mark, review = args[2], args[8], args[-2], args[-1]
        def observe(stage, pool):
            if stage == "proposed" and review is not None:
                review["expected"] = alloc.predict_menu(deepcopy(models), ref, p.normalize(pool))
            mark(stage, pool)
        result = openings(*args[:-2], observe, review)
        if review:
            expected = review.pop("expected")
            for actual, wanted in zip(alloc.predict_menu(moments=review["moments"]), expected):
                np.testing.assert_allclose(actual, wanted, rtol=1e-10, atol=1e-12)
        return result
    with monkeypatch.context() as context:
        context.setattr(opt, "_openings", compare_pool)
        reviewed = opt.FHHetKGOptimizer(p, cfg).run(100).extra
    jobs = reviewed["per_decision"]
    steps = [jobs[0]["step"], next(j["step"] for j in jobs if j["step"] > reviewed["basis_lock_step"]),
             jobs[-1]["step"]]
    assert [r["step"] for r in reviewed["prescreen_audit"]] == steps
    monkeypatch.setattr(opt, "_prescreen_review", lambda *args, **kw: {})
    plain = opt.FHHetKGOptimizer(p, cfg).run(100).extra
    for key in ("decision_trace", "per_decision", "audit_events", "admission_unresolved_count",
                "link_sat_low_count", "link_sat_high_count", "link_prox_count"):
        assert plain[key] == reviewed[key]


def test_prescreen_audit_missing_best():
    data = _menu(0., np.zeros((2, 2)), m=-2., rows=6)
    data[0][:, 0] = np.arange(6)/10.
    data[1][:] = data[2][:] = 0.
    # The cached proposal's approximate scores would miss the best site.
    data[3][0], data[4][0] = 0., -np.inf
    moments = data, 1.2, 2., 1.2
    review = opt._prescreen_review(15, opt.FHHetKGConfig(), None, moments=moments,
                                   selected=np.array([1, 2, 4]), front=EMPTY, h=1)
    assert review == dict(step=15, pool_size=6, retained_open_count=3,
                          exact_top1_in_retained=False, top_h2_recall=2./3.,
                          action_margin_diff=pytest.approx(.065))


def test_tail_rebuild_interrupt_and_atomic_rollback(monkeypatch):
    original = gp.assimilate
    recorded = []
    def fail_once(state, local, i, y, tau, za):
        if recorded or not state.tail:
            return original(state, local, i, y, tau, za)
        saved = [a.copy() for a in (state.C, state.x, state.site.coef, state.site.L)]
        result = original(state, local, i, np.nan, tau, za)
        for a, b in zip(saved, (state.C, state.x, state.site.coef, state.site.L)):
            np.testing.assert_array_equal(a, b)
        recorded.append(state.needs_rebuild)
        return result
    monkeypatch.setattr(gp, "assimilate", fail_once)
    row = worker.run_single_experiment("Het-RZDT2", 32, "FH-HetKG", 100, record_trace=True)
    job = row["extra"]["per_decision"][0]
    assert recorded == [True] and row["rebuild_interrupt_count"] >= 1
    assert job["rebuild_interrupt"] and job["delivered"] == 1
    worker.validate_accounting(row)
    row["extra"]["decision_trace"][0]["draws"][0]["rebuild"] = False
    with pytest.raises(ValueError):
        worker.validate_accounting(row)


def test_separate_fast_exact_survivors_and_matched_horizons(monkeypatch):
    first = {}
    class Finish(Exception):
        pass

    exact = []
    def predict(models, ref, U=None):
        data = alloc.predict_menu(models, ref, U)
        if U is not None:
            exact.append((len(U), data))
        return data
    monkeypatch.setattr(opt, "predict_menu", predict)
    def capture(h, H, existing, openings, admitted, *args, **kwargs):
        t = alloc.build_tables(h, H, existing, openings, admitted, *args, **kwargs)
        first[method] = h, H, t
        if method.endswith("JointScreen"):
            assert sum(n for n, _ in exact) == len(openings[0]) >= 640
            assert not len(kwargs["prescreen_bounds"])
        else:
            assert len(exact) == 1 and openings is exact[0][1]
            assert all(("open", j) in t.indices for j in range(exact[0][0]))
            assert all(("replicate", int(j)) in t.indices for j in admitted)
            assert exact[0][0]+len(kwargs["prescreen_bounds"]) >= 640
        raise Finish
    monkeypatch.setattr(opt, "build_tables", capture)
    for method in ("FH-HetKG", "FH-HetKG-DoubleH", "FH-HetKG-JointScreen"):
        exact.clear()
        with pytest.raises(Finish):
            worker.run_single_experiment("Het-RZDT2", 120, method, 100)
    h, H, t = first["FH-HetKG"]
    h2, H2, d = first["FH-HetKG-DoubleH"]
    assert h == h2 == H == 8 and H2 == 16
    assert t.keys == d.keys
    np.testing.assert_array_equal(t.G, d.G)


def test_panel_identity_ranges_and_resources():
    assert len(build.frozen_dependencies()) == 55
    assert len(opt.FH_HETKG_V71_VARIANTS) == 14
    assert len(worker.V71_SOURCES) == 6 and len(build.CLUSTER_SOURCES) == 3
    methods = tuple("FH-HetKG"+suffix for suffix in
                    ("", "-FirstSign", "-Commit", "-DoubleH", "-JointScreen", "-RawTilt", "-Gauss", "-Hom"))
    assert ident.PANEL.methods == methods
    for builder, n, shards, cells in ((ident, 360, 24, 9), (build, 1130, 60, 17)):
        items = builder.build_items()
        grid = {(i["problem"], i["budget"], i["method"], i["seed"]) for i in items}
        assert len(items) == len(grid) == len({i["item_key"] for i in items}) == n
        assert len({(i["problem"], i["budget"]) for i in items}) == cells
        assert {i["seed"] for i in items} == set(worker.DEV_SEEDS)
        assert {i["method"] for i in items} == set(builder.PANEL.methods)
        tasks = builder._shard_lpt(items)
        assert len(tasks) == shards
        covered = []
        for task in tasks:
            args = task["cmd"].split()
            assert task["allowed_nodes"] == [f"slurm_node{i:03d}" for i in range(1, 7)]
            assert (task["cpu"], task["ram_mb"], task["vram"]) == (4, 4096, 0)
            assert task["skip_launch_staging"] and task["max_auto_retry"] == 0
            covered.extend(range(*(int(args[args.index(k)+1]) for k in ("--start", "--end"))))
        assert covered == [i["idx"] for i in items] == list(range(n))
        canary = builder.PANEL.task(items[:1], canary=True)
        assert canary["allowed_nodes"] == ["slurm_node001"]


def test_merge_missing_duplicate_grid_seed_and_source(monkeypatch):
    items = ident.build_items()
    panel = dict(name=ident.PROJECT, items=items, n_items=len(items),
                 dev_seeds=list(worker.DEV_SEEDS), v71_source_sha256=worker.V71_SOURCE_SHA256)
    source = build.frozen_dependencies()
    for name in (*worker.V71_SOURCES, *build.CLUSTER_SOURCES):
        source[name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    source["v71_source_sha256"] = worker.V71_SOURCE_SHA256
    shards = Path("in-memory-shards")
    contents = {ident.MANIFEST: json.dumps(panel), build.SOURCE_MANIFEST: json.dumps(source)}
    original_read, original_exists = Path.read_text, Path.exists
    def read(path, **kwargs):
        if path in contents:
            return contents[path]
        if path.parent == shards:
            raise FileNotFoundError
        return original_read(path, **kwargs)
    def exists(path):
        return path in contents or original_exists(path)
    monkeypatch.setattr(Path, "read_text", read)
    monkeypatch.setattr(Path, "exists", exists)
    def load():
        return analysis._load_records(ident.MANIFEST, shards, builder=ident)
    rows, cert = load()
    assert not rows and not cert["complete"] and "invalid_source_manifest_count" not in cert
    assert cert["expected"] == cert["missing_count"] == 360
    assert cert["required_receipts"] == cert["missing_or_invalid_receipts_count"] == 24
    bad = json.dumps(dict(_item_key=items[0]["item_key"], seed=99))
    contents[shards/"shard_00000_00015.jsonl"] = bad+"\n"+bad
    _, cert = load()
    assert cert["duplicate_count"] == cert["invalid_count"] == 1
    source["v71_source_sha256"] = "changed"
    contents[build.SOURCE_MANIFEST] = json.dumps(source)
    assert load()[1]["invalid_source_manifest_count"] == 1
    items[1] = items[0]
    contents[ident.MANIFEST] = json.dumps(panel)
    with pytest.raises(ValueError):
        load()


@pytest.mark.parametrize("lam,m,V,ref", [
    pytest.param(0., -3.17103, np.diag([1.2**2, 1.5**2]), .7499942622026976,
                 id="P0-01-Gaussian"),
    pytest.param(1., -1.9522976163057721, np.diag([.05**2, .5**2, .05**2, .2**2]),
                 .751, id="P0-02-full-tilt"),
    pytest.param(.7, -2.15, np.array([[.35**2, 0., .99*.35*.5, 0.],
                                    [0., 0., 0., 0.],
                                    [.99*.35*.5, 0., .5**2, 0.],
                                    [0., 0., 0., 0.]]),
                 .7565397383098871, id="P0-03-correlated-mixed"),
    pytest.param(.7, -1.753, np.outer([.05, .05, .1, .1], [.05, .05, .1, .1]),
                 .7478713459929323, id="P0-04-rank-one"),
])
def test_audit_admission_crossings(lam, m, V, ref):
    model = gp.ConstraintModel()
    def probability(weight):
        lp, ln = gp._admission(np.array([m]), np.zeros(1), V[None],
                               (0., 0.), 0., ZA, weight, model)
        assert abs(np.logaddexp(lp[0], ln[0])) < 1e-14
        return np.exp(lp[0])
    p = probability(lam)
    assert abs(p-ref) < 1e-12
    assert (p >= .75) == (ref >= .75)
    if lam == 1.:
        assert abs(p-probability(1.-1e-9)) < 1e-9
    assert model.admission_unresolved_count == 0


def _check_scaled_stopping(t):
    assert t.log_shift < -27. and (t.pi > 1.-t.beta).all()
    _, _, outside, upper, logs = alloc._portfolio_data(t, 2)
    q, bound, stop, log_q = alloc.stopping_values(t, 2, outside, upper, logs)
    assert np.isfinite([q, bound, log_q]).all() and stop[0, 1:5].all()
    full, signed = alloc.stopping_plan(t, 2), alloc.first_sign_plan(t, 2)
    assert full.stop_mask[1:5].all() and signed.sign_masks[:, 1:5].all()
    for plan in (full, signed):
        assert np.isfinite([plan.Q_value, plan.lp_upper, plan.log_Q]).all()
        assert plan.lp_upper >= plan.Q_value


@pytest.mark.parametrize("x,v", [(1.07, .0001), (1.08, .0001), (1.7, .01), (1.7, .0001)])
def test_scaled_martingale_constant_area(x, v):
    # P0-08. A noiseless first draw exhausts all objective learning.
    d = _menu(0., np.eye(2)*.001, m=-1.75)
    d[0][:], d[1][:], d[2][:] = [x, .35], v, 0.
    t = _open(d, 2)
    assert t.log_area[0, 1] == t.log_area[0, 2] > -np.inf
    _check_scaled_stopping(t)


def test_scaled_martingale_overflow():
    # With beta=1 the admission factor itself can be subnormal.
    d = _menu(0., np.eye(2)*.001, m=-1.75)
    d[1][:] = d[2][:] = 0.
    t = _open(d, 2)
    fac = np.full_like(t.pi, 1e-310)
    log_L = t.log_area[:, t.grid.t] + np.log(fac)
    shift = log_L.max()
    assert (t.log_area-shift).max() > 700.
    L = np.exp(log_L-shift)
    G, log_G = alloc._forward(t.grid, t.P, L, t.L0, t.log_P, log_L, shift)
    detail = (*t.detail[:4], fac, *t.detail[5:])
    t = replace(t, beta=1., pi=fac, detail=detail, log_shift=shift, L=L, log_L=log_L,
                G=G, log_G=log_G)
    with np.errstate(over="raise", invalid="raise"):
        _check_scaled_stopping(t)
    assert abs(alloc.stopping_plan(t, 2).log_Q-shift) < 1e-12


def _tail_quadrature(gap, sigma):
    # Log E[(sigma Z - gap)+]. Substitute Z = z + u/z before integration.
    z = gap / sigma
    integral = quad(lambda u: u*math.exp(-u-.5*(u/z)**2), 0., np.inf,
                    epsabs=1e-13, epsrel=1e-13)[0]
    return -.5*z*z + math.log(sigma*integral / (math.sqrt(2.*math.pi)*z*z))


@pytest.mark.parametrize("h,x,y,paid_sd", [
    (2, 1.3822, 1.3825, 0.),
    *((h, 1.376, 1.377, 0.) for h in (1, 2, 3, 8)),
    (3, 2.0011, 2.00111, 0.), (3, 2.0011, 2.00111, .8/100.11)])
def test_paid_tail_roots(h, x, y, paid_sd):
    # P0-12. Noiseless gains plateau at draw one. At h=3 all three roots
    # tie, even if the rounded logarithms of two equivalent sums differ.
    old = _menu(0., np.eye(2)*.001, m=-2.6)
    old[1][:], old[2][:] = [paid_sd**2, 0.], 0.
    new = _menu(0., np.eye(2)*.001, m=-2., rows=2)
    new[0][:] = [[x, .15], [y, .15]]
    new[1][:], new[2][:] = [.0001, 0.], 0.
    t = alloc.build_tables(h, h, old, new, [0])
    # The incumbent (.2, .35) creates strips of heights .85 and .20.
    gains = [np.logaddexp(math.log(.65)+_tail_quadrature(z-.2, .01),
                          math.log(.20)+_tail_quadrature(z-1., .01)) for z in (x, y)]
    gains.append(math.log(.65)+_tail_quadrature(.8, paid_sd) if paid_sd else -np.inf)
    np.testing.assert_allclose(t.log_G[:, 1], gains, atol=1e-10, rtol=0.)
    _, _, outside, upper, logs = alloc._portfolio_data(t, h)
    roots = alloc.stopping_values(t, h, outside, upper, logs)[3]
    for i, gain in enumerate(gains):
        others = sorted(gains[:i]+gains[i+1:], reverse=True)
        reference = np.logaddexp.reduce([gain, *others[:h-1]])
        np.testing.assert_allclose(roots[i], reference, atol=1e-11, rtol=0.)
    expected = np.logaddexp.reduce(sorted(gains, reverse=True)[:h])
    if x == 1.3822:
        assert abs(expected - (-744.531099738295)) < 1e-10
    for mode in ("commit", "stopping", "first_sign"):
        plan = alloc.stopping_plan(t, h, mode)
        assert plan.job == (2 if paid_sd else 0)
        assert abs(plan.log_Q-expected) < 1e-10
        assert plan.lp_upper >= plan.Q_value >= 0.


def test_static_deletion_tie_with_rounded_normal_outside():
    # All three first purchases buy the same portfolio. A rounded .2+.4
    # can give the first root a spurious lead over .4 with outside .1+.2.
    t = _experiment(1, 3)
    t.L0[:] = 0.
    t.G[:, 1] = [.1, .2, .4]
    t.log_G = alloc._log(t.G)
    for mode in ("commit", "stopping", "first_sign"):
        assert alloc.stopping_plan(t, 3, mode).job == 2


def test_log_only_strict_static_even_when_log_totals_round_equal():
    # Nine equal jobs compete for eight units, so every deletion loss is
    # zero. Buying job 0 instead costs 1.42e-14 of the optimal portfolio.
    t = _experiment(1, 10)
    t.P[:] = .25
    t.log_P = np.log(t.P)
    t.L0[:] = 0.
    t.log_L[:] = -800.
    t.log_L[0] = np.nextafter(-800., -np.inf)
    t.L = np.exp(t.log_L)
    t.G, t.log_G = alloc._forward(t.grid, t.P, t.L, t.L0, t.log_P, t.log_L)
    assert t.log_G[0, 1] < t.log_G[1, 1]
    for mode in ("commit", "stopping", "first_sign"):
        plan = alloc.stopping_plan(t, 8, mode)
        assert plan.job == 1 and abs(plan.log_Q-(-800.+math.log(8.))) < 1e-12


def test_log_only_strict_continuation_beats_deletion_loss():
    # In units of exp(-800), both probes pay .25. Job 0 surely reaches 1.
    # Job 1 continues on one branch, earning .75*.5 + .25*(2.5+4e-11).
    t = _experiment(2, 2)
    g = t.grid
    t.P[:] = .25
    t.P[:, g.CHILD[0]] = np.eye(4)
    t.log_P = alloc._log(t.P)
    t.L0[:] = 0.
    t.log_L[:] = -np.inf
    t.log_L[:, g.layers[1]] = -800.+math.log(.25)
    t.log_L[0, g.layers[2]] = -800.
    t.log_L[1, g.CHILD[g.CHILD[0, 0], 0]] = -800.+math.log(2.5+4e-11)
    t.L = np.exp(t.log_L)
    t.G, t.log_G = alloc._forward(g, t.P, t.L, t.L0, t.log_P, t.log_L)
    assert alloc.stopping_plan(t, 2, "commit").job == 0
    plan = alloc.stopping_plan(t, 2)
    assert plan.job == 1 and abs(plan.log_Q-(-800.+math.log1p(1e-11))) < 1e-12
