"""Finite decisions, numerical witnesses and paid execution."""
from copy import deepcopy
from itertools import product
from types import SimpleNamespace
import json
from pathlib import Path
import sys

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.special import ndtr, ndtri, log_ndtr, roots_hermitenorm
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from s_hetmoo_v7 import allocation_v7 as alloc, surrogate_v7 as gp
from s_hetmoo_v7 import optimizer_v7 as opt, runner_v7 as worker
from cluster.fh_hetkg_v7_dev_20261227 import build_v7_dev_pilot as build
from cluster.fh_hetkg_v7_dev_20261227 import analyze_v7_dev_on_hpc as analysis


@pytest.fixture(scope="module", autouse=True)
def single_thread():
    with threadpool_limits(limits=1):
        yield


# Runner and panel tests
def test_runner_rejects_off_panel_before_problem_or_rng(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("invalid seed reached the problem or random stream")

    monkeypatch.setattr(worker, "_build_problem", forbidden)
    monkeypatch.setattr(np.random, "SeedSequence", forbidden)
    assert worker.DEV_SEEDS == opt.DEV_SEEDS == range(100, 105)
    for seed in (99, 105, True, "100", 100., None, 300, np.timedelta64(100, "ns")):
        with pytest.raises(ValueError):
            worker.run_single_experiment("Het-RZDT2", 60, "FH-HetKG", seed)
        with pytest.raises(ValueError):
            worker.shard_binding([dict(seed=seed)], worker.V7_SOURCE_SHA256)


def test_panels_match_lease_ranges_and_frozen_dependencies():
    from cluster.fh_hetkg_v7_dev_20261227 import build_v7_ident_pilot as ident

    frozen = build.frozen_dependencies()
    assert len(frozen) == 55 and "engineering_cases/ed24_pilot_summary.json" not in frozen
    for module, n, shards, cells in ((ident, 360, 24, 9), (build, 960, 60, 17)):
        items = module.build_items()
        assert len(items) == len({i["item_key"] for i in items}) == n
        assert len({(i["problem"], i["budget"]) for i in items}) == cells
        assert {i["seed"] for i in items} == set(worker.DEV_SEEDS)
        assert {i["method"] for i in items} == set(module.PANEL.methods)
        tasks = module._shard_lpt(items)
        assert len(tasks) == shards
        covered = []
        for task in tasks:
            args = task["cmd"].split()
            assert task["allowed_nodes"] == build.SLURM_NODES and task["cpu"] == 4
            covered.extend(range(*(int(args[args.index(k)+1]) for k in ("--start", "--end"))))
        assert covered == [i["idx"] for i in items] == list(range(n))


def test_gate_boundaries_and_joint_inversions():
    fh = analysis.FH
    summary, comparisons = {}, {}
    for p, b in analysis.CELLS:
        for m in (*build.PANEL.methods, analysis.PARENT, *analysis.EXTERNAL):
            if m == fh + "-NoBasis" and p not in ("ED-Staff-24", "HD-Spectral-30"):
                continue
            row = dict(hv_mean=.95 if m == fh else .945, cvr_mean=0. if m == fh else .01,
                       logvar3_rmse_mean=.35 if b == 300 else .33, u_beta_mean=.5,
                       wall_time_sec_mean=396. if m == analysis.PARENT else 99.,
                       hv95_count=5, hv99_count=0, two_island_count=5, u_beta_certified_mean=.5,
                       no_eligible_in_box_count=0, lp_dual_gap_mean=0., branch_lp_gap_mean=0.,
                       stopping_lp_gap_mean=0., omission_bound_mean=0., rebuild_interrupt_count_mean=0.,
                       lambda_final_mean=.5)
            summary[p, b, m] = row
            if m != fh:
                comparisons[p, b, m] = dict(hv_diff=.005, cvr_diff=-.01, u_beta_diff=.01)
    gates, _ = analysis._gate_report(summary, comparisons, {})
    assert all(gates[k] == "PASS" for k in ("G1", "G2", "G3", "G4", "pooled_under_100s"))
    assert gates["G5"] == "PENDING"
    summary["HD-Skewed-20", 500, fh + "-Gauss"]["cvr_mean"] = 0.
    comparisons["ED-Staff-24", 800, fh + "-Unrep"].update(hv_diff=-.1, u_beta_diff=-.1)
    comparisons["ED-Staff-24", 800, fh + "-Hom"].update(hv_diff=-.1, u_beta_diff=0.)
    assert analysis.inversion_counts(comparisons) == dict(FixedStage=0, Hom=0, Gauss=0, Unrep=1, NoBasis=0)
    gates, _ = analysis._gate_report(summary, comparisons, {})
    assert gates["G3"] == gates[fh + "_vs_Gauss"] == "FAIL"


# Numerical witnesses

def _menu_belief(lam):
    f = np.array([[.2, .35], [.2, .35], [3., .35]])
    v = np.full_like(f, .01)
    noise = np.full_like(f, .01)
    noise[1, 0] = v[1, 0] = 0.
    V = np.tile(np.diag([.05, .3] + ([.05, .04] if lam else [])), (3, 1, 1))
    aux = np.zeros((3, 12))
    aux[:, 0], aux[:, 4], aux[:, 6] = -2., lam, ndtri(.05)
    aux[:, 7], aux[:, 8], aux[:, 11] = 1.2, 2., 1.2
    pi = np.array([.85, .85, .9])
    aux[:, 9], aux[:, 10] = np.log(pi), np.log1p(-pi)
    return f, v, noise, pi, ndtri(pi), V, aux


@pytest.mark.parametrize("lam", [0., .35, 1.])
def test_stratified_atoms_and_frozen_physical_bins(lam):
    data = _menu_belief(lam)
    atoms = alloc.constraint_atoms(data[5], data[-1])
    w = np.exp(atoms.log_weights)
    np.testing.assert_allclose(w.sum(1), 1., atol=1e-12, rtol=0.)
    np.testing.assert_allclose((w*atoms.feasible).sum(1), data[3], atol=1e-12, rtol=0.)
    np.testing.assert_array_equal(np.exp(atoms.log_event) <= .05, atoms.feasible)
    tab = alloc.build_tables(8, 16, data, data, [], allow_replication=False, ref=(2., 3.))
    obj, con, rare = tab.partitions
    assert [obj.kind, con.kind, rare.kind] == ["objective", "constraint", "entry"]
    assert obj.bin([0., 0., obj.tau]) == obj.bin([2., 0., obj.tau]) == 1
    assert obj.bin([0., 0., obj.safe_cut]) == 2 and obj.bin([2., 0., obj.safe_cut]) == 3
    assert con.bin([0., 0., con.tau+.1]) == 0
    assert con.bin([0., 0., con.split]) == 3 and con.bin([0., 0., con.tau]) == 1
    assert con.bin([0., 0., con.safe_cut]) == 2
    assert rare.refined and rare.bin([2.*rare.corner[0], 0., rare.split]) == 3
    assert rare.split == rare.tau and tab.log_P[2, 0, 1] == -np.inf
    for j in range(3):
        _replay_partition(tab, j, data, j)
    assert np.isfinite(tab.log_G[2, 1:]).any()
    np.testing.assert_allclose(tab.P[:, 0, 0], (w*np.exp(atoms.log_event)).sum(1),
                               atol=1e-13, rtol=0.)
    assert np.ptp(tab.P[1, 0, 1:]) < 1e-12
    np.testing.assert_allclose(tab.f[1, :, 0], data[0][1, 0], atol=0., rtol=0.)
    # Reconstruct all four probabilities from the exact frozen constraints,
    # then condition on two favorable safe readings at the same site.
    z = (np.array([con.split, con.safe_cut])[:, None]-data[-1][1, 7])/data[-1][1, 8]
    low, upper = (np.exp(atoms.log_safe[1]) * ndtr((z-atoms.mu[1])/atoms.sd[1])
                  / ndtr(-atoms.mu[1]/atoms.sd[1]))
    post = w[1]*low**2
    post /= post.sum()
    node = tab.grid.CHILD[tab.grid.CHILD[0, 3], 3]
    event = np.exp(atoms.log_event[1])
    bins = np.stack([event, 1.-event-upper, upper-low, low], axis=1)
    np.testing.assert_allclose(tab.P[1, node], post @ bins,
                               atol=1e-12, rtol=0.)
    assert abs(tab.pi[1, node]-post@atoms.feasible[1]) < 1e-12
    assert abs((post-w[1])@atoms.sd[1]) > 1e-6


def _replay_partition(tab, j, data, i):
    """Integrate continuous intervals and replay every finite reading in raw units."""
    spec = tab.partitions[j]
    f, v, noise, _, _, V, aux = (x[i:i+1] for x in data)
    con = alloc.constraint_atoms(V, aux)
    w = np.exp(con.log_weights[0])
    w /= w.sum()
    tau, offset, unit = aux[0, 5], aux[0, 7], aux[0, 8]
    mu, sd = con.mu[0], con.sd[0]
    event = w @ np.exp(con.log_event[0])
    safe = w @ np.exp(con.log_safe[0])

    def below(raw):
        z = ((raw-offset)/unit-mu)/sd
        return w @ np.exp(con.log_safe[0]+log_ndtr(z)-log_ndtr((tau-mu)/sd))

    deep = safe if spec.safe_cut == spec.tau else below(spec.safe_cut)
    replay = np.zeros(4)
    replay[spec.bin([0., 0., spec.tau+1.])] += event
    replay[spec.bin([0., 0., spec.tau])] += safe-deep
    if spec.kind == "constraint":
        low = below(spec.split)
        replay[spec.bin([0., 0., spec.split])] += low
        replay[spec.bin([0., 0., spec.safe_cut])] += deep-low
    else:
        corner = alloc._entry_corner(f, v, spec.front, np.array([-1]))
        loc, lw = alloc._objective_atoms(f, v, corner)
        weights = np.exp(lw[0])
        weights /= weights.sum()
        if spec.kind == "objective":
            readings = (loc[0, :, None] + np.sqrt(noise[0])*
                        np.array(list(product(alloc._NOISE, repeat=2))))*spec.ref
            counts = np.array([[spec.bin([x, y, spec.safe_cut]) for x, y in row]
                               for row in readings])
            replay += deep*(weights @ (counts[..., None] == np.arange(4)).mean(1))
        else:
            # The entry experiment integrates each side of the corner analytically.
            delta = spec.corner-loc[0]
            z = np.divide(delta, np.sqrt(noise), where=noise > 0.,
                          out=np.where(delta > 0., np.inf, -np.inf))
            hit = weights @ ndtr(z).prod(1)
            for inside, mass in ((True, hit), (False, 1.-hit)):
                point = np.where(np.isfinite(spec.corner), spec.corner, 0.) + (-1 if inside else 1)
                replay[spec.bin([*(point*spec.ref), spec.safe_cut])] += deep*mass
    np.testing.assert_allclose(tab.P[j, 0], replay, atol=1e-15, rtol=0.)


@pytest.mark.parametrize("ref", [(1.2, 1.5), (1., 1.)])
def test_incumbent_cutoff_ties_and_joint_entry(ref):
    data = tuple(x[:1].copy() for x in _menu_belief(0.))
    data[0][0] = [.7, .7]
    tab = alloc.build_tables(8, 16, data, None, [0], ref=ref)
    assert tab.partitions[0].kind == "objective" and not len(tab.partitions[0].front)
    _replay_partition(tab, 0, data, 0)
    data[3][0], data[4][0] = .05, ndtri(.05)
    data[-1][0, 9:11] = np.log([.05, .95])
    tab = alloc.build_tables(8, 16, data, None, [], ref=ref)
    spec = tab.partitions[0]
    assert spec.kind == "entry" and spec.safe_cut < spec.tau
    assert spec.bin([0., 0., spec.tau]) == 1
    _replay_partition(tab, 0, data, 0)


@pytest.mark.parametrize("method", ["FH-HetKG", "FH-HetKG-TwoSite"])
def test_selected_raw_partitions(monkeypatch, method):
    menus = {}
    kinds = []
    build_tables = opt.build_tables
    def capture(h, H, existing, openings, *args, **kwargs):
        menus.update(open=openings, replicate=existing)
        return build_tables(h, H, existing, openings, *args, **kwargs)
    key = "two_site_plan" if method.endswith("TwoSite") else "stopping_plan"
    plan = getattr(opt, key)
    def replay(tab, *args):
        selection = plan(tab, *args)
        for j in (selection.probes if key == "two_site_plan" else (selection.job,)):
            source, i = tab.indices[j]
            _replay_partition(tab, j, menus[source], i)
            kinds.append(tab.partitions[j].kind)
        return selection
    monkeypatch.setattr(opt, "build_tables", capture)
    monkeypatch.setattr(opt, key, replay)
    worker.run_single_experiment("Het-RZDT2", 60, method, 100)
    assert "objective" in kinds


def _experiment(h, rng, jobs=5):
    n = 12
    return alloc.count_tables(alloc.COUNT_GRIDS[h],
        np.log(rng.dirichlet(np.ones(n),jobs)),
        np.log(rng.dirichlet(np.ones(4),(jobs,n))),
        rng.uniform(size=(jobs,n))<.7, rng.uniform(size=(jobs,n,2)),
        np.empty((0,2)), np.full(jobs,-1), np.arange(jobs)%2==0)


def test_stopping_tree_tower_and_lp():
    tab = _experiment(8,np.random.default_rng(103))
    grid = tab.grid
    assert grid.N.shape == grid.CHILD.shape == (495,4)
    assert sum(grid.multinomial) == 87381
    assert np.allclose(tab.P.sum(2),1.)
    H = 16
    value,blocks,minus,upper,_ = alloc._portfolio_data(tab,H)
    assert (upper>=minus-1e-13).all() and blocks.sum()<=H
    q,bounds,mask,_ = alloc.stopping_values(tab,H,minus,upper)
    plan = alloc.stopping_plan(tab,H)
    assert plan.Q_value >= value and plan.lp_upper_gap <= plan.outside_gap + 1e-12
    assert (bounds-q <= (upper-minus).max(1)+1e-12).all()
    j = plan.job
    visited = 0

    def ordered(node,depth):
        nonlocal visited
        visited += 1
        stop = tab.L[j,node]-tab.L0[j]+minus[j,H-depth]
        if depth==8:
            return stop
        cont = sum(tab.P[j,node,k]*ordered(child,depth+1)
                   for k,child in enumerate(grid.CHILD[node]))
        if depth:
            assert mask[j,node] == (stop>=cont)
        return max(stop,cont) if depth else cont

    assert abs(q[j]-ordered(0,0)) == 0.
    assert visited==87381
    for b in range(1,9):
        v = tab.L.copy()
        for layer in grid.layers[b-1::-1]:
            v[:,layer] = (tab.P[:,layer]*v[:,grid.CHILD[layer]]).sum(2)
        assert np.max(abs(v[:,0]-tab.L0-tab.G[:,b])) < 1e-13
    curves = alloc.conditional_curves(tab)
    assert np.max(abs(np.einsum("jk,jkb->jb",tab.P[:,0],curves)-tab.G[:,1:])) < 1e-13


def test_pair_probes_against_exhaustive_and_fractional_bound():
    rng = np.random.default_rng(101)
    errors = []
    for _ in range(20):
        tab = _experiment(3,rng,4)
        G,H = tab.G,6
        _,_,outside,_,_ = alloc._portfolio_data(tab,H)
        C = alloc.conditional_curves(tab)
        best = 0.
        for r in (1,2):
            probes = np.arange(4)[:,None] if r==1 else np.column_stack(np.triu_indices(4,1))
            q,lp,_,bins,suffix,v,u,bound,_ = alloc._branches(
                tab,H,probes,C,alloc._increment_slopes(C),outside)
            assert list(map(tuple,bins)) == list(product(range(4),repeat=r))
            best = max(best,q.max())
            assert (lp>=q-1e-12).all() and (u-v<=bound+1e-12).all()
            for i,p in enumerate(probes):
                rivals = np.delete(G,p,axis=0)
                durations = np.array([k for k in product(range(3),repeat=r)
                                      if sum(k)<=H-r])
                orders = np.array([a for a in product(range(4),repeat=4-r)])
                alt = np.max(np.where(durations.sum(1)[:,None]+orders.sum(1)<=H-r,
                                       rivals[np.arange(len(rivals)),orders].sum(1),-np.inf),axis=1)
                for z,outcome in enumerate(bins):
                    rows = C[p,outcome]
                    enum = rows[np.arange(r),durations].sum(1)+alt
                    errors.append(abs(v[i,z]-enum.max()))
                    assert enum[(durations==suffix[i,z]).all(1)][0] >= enum.max()-1e-12
                    assert u[i,z]>=v[i,z]-1e-12
                    # Independent LP dual: all possible supporting prices.
                    base = rows[:,0]
                    increments = np.vstack((rivals,np.pad(rows-base[:,None],((0,0),(0,1)),
                                                         constant_values=-np.inf)))
                    prices = [0.]
                    for row in increments:
                        prices.extend((row[b]-row[a])/(b-a) for b in range(1,4)
                                      for a in range(b) if row[b]>row[a])
                    price = np.array(prices)
                    dual = (price*(H-r) + (increments[None]-price[:,None,None]*np.arange(4)).max(2).sum(1))
                    assert abs(base.sum()+dual.min()-u[i,z]) < 1e-12
        plan = alloc.two_site_plan(tab,H)
        assert plan.Q_value == pytest.approx(best,abs=1e-12)
        for z in product(range(4),repeat=len(plan.probes)):
            branch = alloc.resolve_two_site_continuation(plan,z)
            assert branch.branch_lp_gap<=branch.fractional_bound+1e-12
    assert len(errors)==2240 and max(errors)<1e-12


def test_singleton_physical_deletion_keeps_log_rival():
    grid = alloc.COUNT_GRIDS[8]
    # Feasible and infeasible prior mass 3:1. An extremely rare observation
    # discloses feasibility. Deleting the only incumbent gives an empty front.
    lw = np.log([[.75,.25],[.75,.25]])
    bins = np.full((2,2,4),-np.inf)
    bins[:,:,1] = 0.
    bins[:,0,0] = [-935.,-795.]
    tab = alloc.count_tables(grid,lw,bins,np.array([[1,0],[1,0]]),
        np.array([[[.4,.4]]*2,[[.2,.2]]*2]),np.array([[.4,.4]]),
        np.array([0,-1]),np.array([True,False]))
    assert tab.L0[0]==0. and tab.G.max()==0.
    assert np.isfinite(tab.log_G[:,1:]).all()
    assert tab.log_G[1,7] > tab.log_G[0,8]
    plan = alloc.stopping_plan(tab,8)
    assert plan.job==1 and np.isfinite(plan.log_Q)
    assert np.isfinite(alloc.two_site_plan(tab,8).log_Q)


# Inference tests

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


@pytest.mark.parametrize("m,y,before,after", [
    (-1.8, -3.8, .5896401891391686, .2431301385291864),
    (-2.1, -4.1, .7334635348468745, .3999699612168819)])
def test_delivered_site_checks(m, y, before, after):
    B = np.ones((1,1))
    design = B, np.zeros(1), B, slice(1)
    scale = SimpleNamespace(A=B, coef=np.zeros(1), cov=np.array([[.6]]), field=None)
    state = gp.State(scale, B, design[1], np.array([np.exp(gp.link(0.))/.01]),
                     np.array([m]), None, None, SimpleNamespace())
    local = state.local(design)
    _check_admission(local[0][0], local[1][0], local[2][0], before)
    assert gp.assimilate(state, local, 0, y, 0., ndtri(.05)) == 1.
    mu, h, V = state.local(design)[:3]
    _check_admission(mu[0], h[0], V[0], after)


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


def test_marginal_limit_derivatives_and_block_information():
    h,m,theta,za = 0.,-1.6,np.array([.2,-.3]),ndtri(.05)
    noise = np.exp(gp.link(h))
    v = 4*noise
    nodes,w = np.polynomial.hermite_e.hermegauss(32)
    w /= w.sum()
    y = m+np.sqrt(v+noise)*nodes
    score = gp.marginal_score(y,m,v,h,theta,0.,za,0.)
    info = gp.marginal_fisher(m,v,h,theta,0.,za,0.)
    assert abs(w@score[:,1])<1e-10
    np.testing.assert_allclose((score.T*w)@score,info,atol=1e-12)
    np.testing.assert_allclose(gp.marginal_score(y,m,v,h,theta,0.,za,1e-14),score,atol=1e-10,rtol=0.)
    np.testing.assert_allclose(gp.marginal_fisher(m,v,h,theta,0.,za,1e-14),info,atol=1e-10)
    for b in range(1,9):
        C = noise*np.eye(b)+v
        M = np.linalg.solve(C,np.eye(b)*noise*gp.link_deriv(h))
        assert abs(gp.block_scale_information_gaussian(h,v,b)-np.trace(M@M)/2)<1e-12
    x = np.r_[m,h,theta]
    def f(p):
        return gp.marginal_logpdf(-.3,p[0],v,p[1],p[2:],0.,za,.35)
    fd = [(f(x+d)-f(x-d))/2e-5 for d in np.eye(4)*1e-5]
    np.testing.assert_allclose(fd,gp.marginal_score(-.3,m,v,h,theta,0.,za,.35),atol=1e-8)


def test_kernel_boundaries_rank_and_stationarity(monkeypatch):
    rng = np.random.default_rng(101)
    X = rng.random((32,4))-.5
    X[:,3] = X[:,1]
    c = np.mean((gp.sobol_measure(4)-.5)**2)
    for w in (0.,.4,1.):
        p = np.r_[.6,w,np.zeros(4)]
        ids,L,B,rem = gp.mean_features(X,p,c=c)
        exact = gp.kernel(X,X,p,c)
        np.testing.assert_allclose(B[:,1:]@B[:,1:].T+np.diag(rem),exact,atol=5e-10)
        B2,r2 = gp.new_features(X,X[ids],p,L,c)
        np.testing.assert_allclose(B2,B,atol=1e-13)
        np.testing.assert_allclose(r2,rem,atol=1e-13)
    calls = []
    fit = gp.stationary_fit
    def capture(fun,start,budget,*args,**kwargs):
        val,g = fun(start)
        fd = [(fun(start+d)[0]-fun(start-d)[0])/2e-5 for d in np.eye(len(start))*1e-5]
        np.testing.assert_allclose(g,fd,atol=2e-6)
        calls.append(val)
        return fit(fun,start,budget,*args,**kwargs)
    monkeypatch.setattr(gp,"stationary_fit",capture)
    p,level,ids,info = gp.fit_kernel(X,np.full(len(X),2.),rng.normal(size=len(X)),
        np.ones(len(X)),np.r_[0.,.4,np.zeros(4)],0.,True,c=c)
    assert len(calls)==3 and info["pivot_ids"]==ids.tolist()
    assert -5.5<=p[0]<=4. and 0.<=p[1]<=1.
    assert info["projected_gradient"]<=1e-3
    assert info["objective"] == min(s["objective"] for s in info["phases"].values() if s["qualified"])


def test_deterministic_interpolation_and_reversion():
    rng = np.random.default_rng(102)
    U = rng.random((16,4))
    n,y = np.full(16,2.),np.sin(U[:,0]*4)
    model = gp.ResponseGP(allow_deterministic=True)
    model.fit(U,n,y,np.zeros(16))
    assert model.deterministic and not model.gauss_states
    assert not ({"pilot","slab"} & model.ard_history[-1]["phases"].keys())
    assert np.all(np.array(model.predict(U)[1:])==0.)
    assert np.array_equal(model.predict()[0],y)
    assert model.predict(rng.random(4))[1][0]>0.
    obs = y[0]+.1
    model.prequential_score_step(U[0],obs,0)
    model.update(U[0],obs,0)
    assert model.needs_rebuild
    n[0] += 1
    y[0] += .1/n[0]
    sse = np.zeros(len(n))
    sse[0] = .1*(obs-y[0])
    model.fit(U,n,y,sse)
    assert not model.deterministic and np.all(model.predict()[2]>0.)
    m = gp.ConstraintModel(use_tail_gp=False)
    m.fit(U,n,y,np.zeros(16))
    assert not m.deterministic
    model.fit(U,np.ones(len(n)),y,np.zeros(16))
    assert not model.deterministic


def test_common_shadow_score_and_rebuild():
    rng = np.random.default_rng(102)
    U = rng.random((20,3))
    raw = rng.normal(size=(20,3))-.8
    model = gp.ConstraintModel()
    stats = (U,np.full(20,3.),raw.mean(1),raw.var(1)*3)
    model.fit(*stats,raw)
    assert model.lambda_t==0 and not model.active_state.tail and model.tilt_state.tail
    x,y = U[0],-.25
    model.prequential_score_step(x,y,0)
    sd = model.before[len(model.gauss_states)]
    normal,tilt = [gp.predictive_cdf(model.tilt_state,sd,model.grid,
                       model.threshold,model.za,lam) for lam in (0.,1.)]
    t,w = model.grid
    assert model.den == pytest.approx(w@((tilt-normal)**2))
    assert model.num == pytest.approx((w*(tilt-normal))@(((y-model.offset)/model.unit<=t)-normal))
    model.num,model.den = .35,1.
    model.fit(*stats,raw)
    assert model.lambda_t==.35 and model.tilt_state.lam==1. and model.active_state.lam==.35
    model.num = 1e-7
    assert model._choose_lambda()==0.


# Execution tests

def test_two_cover_returned_frechet_and_strict_reference():
    f = np.array([[.544,.527],[.570,.486],[.696,.457],[.896,.450],[1.,0.],[0.,1.]])
    p = np.array([.998,.994,.848,.830,1.,1.])
    independent = np.outer(1-p,1-p)
    np.fill_diagonal(independent,1-p)
    report = alloc.select_two_cover_frontier(f,p,independent)
    assert set(report.eligible)==set(range(4))
    def robust(ids):
        area = 0.
        for j,i in enumerate(ids):
            top = f[ids[j-1],1] if j else 1.
            right = f[ids[j+1],0] if j+1<len(ids) else 1.
            both = max(p[i],p[ids[j-1]])
            area += (right-f[i,0])*((top-f[i,1])*(p[i]-.75)/.25+(1-top)*both)
        return area
    assert report.robust_returned==pytest.approx(robust(report.indices))
    assert report.robust_opt==pytest.approx(max(robust(np.flatnonzero(bits))
                                              for bits in product((0,1),repeat=4)))
    assert report.upper>=report.robust_opt>report.robust_returned


def test_prefix_lock_uses_only_first_visits(monkeypatch):
    observed = []
    original = gp.ResponseGP.prequential_score_step
    def step(self,u,y,i):
        score = original(self,u,y,i)
        observed.append((self.basis,i==self.m,score))
        return score
    monkeypatch.setattr(gp.ResponseGP,"prequential_score_step",step)
    run = worker.run_single_experiment("HD-Spectral-30",84,"FH-HetKG",100,record_trace=True)
    meta = run["extra"]
    t0 = meta["n_init"]
    lock = min(84//3,t0+2*(t0-6))
    assert meta["basis_lock_step"]==lock
    prefix = observed[:6*(lock-t0)]
    assert meta["basis_new_sites_count"]==sum(new for _,new,_ in prefix)//6
    delta = sum(s if b=="spectral" else -s for b,new,s in prefix if new)/3.
    assert meta["basis_delta_pred"]==pytest.approx(delta,abs=1e-12)
    assert meta["basis_locked"]==("spectral" if delta>0. else "box")
    assert all(not (j["step"]<=lock<j["step"]+j["reserved"]-1)
               for j in meta["per_decision"])


def test_source_check_preserves_expected_run_identities(monkeypatch):
    """A valid source receipt must leave all 360 identification IDs payable."""
    import hashlib
    from cluster.fh_hetkg_v7_dev_20261227 import build_v7_ident_pilot as pilot
    items = pilot.build_items()
    manifest = pilot.MANIFEST
    source = build.frozen_dependencies()
    for name in (*worker.V7_SOURCES,*build.CLUSTER_SOURCES):
        source[name] = hashlib.sha256((build.ROOT/name).read_bytes()).hexdigest()
    source["v7_source_sha256"] = worker.V7_SOURCE_SHA256
    content = {manifest:json.dumps(dict(name=pilot.PROJECT,items=items,n_items=len(items),
                   dev_seeds=list(worker.DEV_SEEDS),v7_source_sha256=worker.V7_SOURCE_SHA256)),
               build.SOURCE_MANIFEST:json.dumps(source)}
    original = Path.read_text
    def read(path,**kwargs):
        if path in content:
            return content[path]
        if path.parent == shards:
            raise FileNotFoundError
        return original(path,**kwargs)
    shards = Path("memory-only-shards")
    monkeypatch.setattr(Path,"read_text",read)
    records,cert = analysis._load_records(manifest,shards,builder=pilot)
    assert not records and not cert["complete"]
    assert "invalid_source_manifest_count" not in cert
    assert cert["expected"]==cert["missing_count"]==360
    assert cert["required_receipts"]==cert["missing_or_invalid_receipts_count"]==24


def test_reciprocal_narrow_scale():
    V = np.diag([.2,.001])[None]
    lp,ln,_ = gp.chance_log_and_event_probability(np.array([-2.]),np.zeros(1),V,None,0.,ndtri(.05))
    assert abs(np.exp(lp[0])-.78596989)<1e-7 and np.exp(ln[0])<.25


def test_support_failure_forces_raw_rebuild(monkeypatch):
    original = opt.build_tables
    calls = []
    def impossible(*args,**kw):
        tab = original(*args,**kw)
        if not calls:
            tab.log_P[:,0] = -np.inf
            calls.append(True)
        return tab
    monkeypatch.setattr(opt,"build_tables",impossible)
    row = worker.run_single_experiment("Het-RZDT2",32,"FH-HetKG",100,record_trace=True)
    assert row["support_failure_count"]==1
    job = row["extra"]["per_decision"][0]
    assert job["delivered"]==1 and job["support_failure"]
    assert row["extra"]["decision_trace"][0]["draws"][0]["rebuild"]
    worker.validate_accounting(row)


def test_optimizer_seed_guard_before_rng(monkeypatch):
    def forbidden(*args,**kw):
        pytest.fail("RNG initialized for non-development seed")
    monkeypatch.setattr(np.random,"SeedSequence",forbidden)
    for seed in [True,99,100.,105,300,"100",None,np.timedelta64(100,"ns")]:
        with pytest.raises(ValueError):
            opt.FHHetKGOptimizer(None).run(seed)


def test_minimax_and_canonical_tie(monkeypatch):
    U = np.array([[0.],[.25],[.75],[1.]])
    monkeypatch.setattr(opt,"farthest_anchors",lambda *args:[2,3])
    monkeypatch.setattr(opt,"optimal_anchors",lambda *args:[0,1])
    assert opt.minimax_anchors(U,U,2,False)==[0,1]
    monkeypatch.undo()
    rng = np.random.default_rng(103)
    U = rng.random((21,8))
    proj = gp.sobol_measure(8)
    choices = [opt.farthest_anchors(U,6),opt.optimal_anchors(U,proj,6)]
    def criteria(ids):
        R = np.linalg.norm(U[:,None]-U[ids],axis=-1).min(1).max()
        A = 0.
        for X,I,M in opt._frames(U,proj,True):
            A += np.trace(M@np.linalg.inv(I+.5*X[ids].T@X[ids]))
        return R,A
    costs = np.array([criteria(ids) for ids in choices])
    idx = (costs/costs.min(0)).max(1).argmin()
    assert opt.minimax_anchors(U,proj,6)==choices[idx]


def test_noiseless_precision_matches_dense_reml():
    rng = np.random.default_rng(103)
    X = rng.random((112,5))
    y = rng.normal(size=len(X))
    for count in (24,len(X)):
        ids,_,B,d = gp.mean_features(X[:count],np.r_[.1,.6,np.zeros(5)],c=.3,deterministic=True)
        ell,a,diag,T = gp._noiseless_reml(B,d,y[:count],ids)
        C = B[:,1:]@B[:,1:].T+np.diag(d+1e-10)
        W = np.linalg.inv(C)
        P = W-np.outer(W.sum(0),W.sum(1))/W.sum()
        expected = -.5*(np.linalg.slogdet(C)[1]+np.log(W.sum())+y[:count]@P@y[:count])
        np.testing.assert_allclose(ell,expected,rtol=1e-9)
        for actual,reference in ((a,P@y[:count]),(diag,P.diagonal()),(T,P@B)):
            np.testing.assert_allclose(actual,reference,atol=2e-8)


@pytest.mark.parametrize("method",opt.FH_HETKG_V7_VARIANTS)
def test_paid_execution_and_receipt(method):
    item = dict(problem="Het-RZDT2",budget=60,method=method,seed=100,idx=0,
                item_key=method,record_trace=True)
    raw = worker._exec_item(item)
    row = json.loads(json.dumps(raw,allow_nan=False))
    worker.validate_v7_record(row,item,worker.shard_binding([item],worker.V7_SOURCE_SHA256))
    extra = row["extra"]
    assert row["support_failure_count"]==0
    assert row["committed_block_hist"]==row["delivered_block_hist"]==row["episode_len_hist"]
    assert sum(int(b)*n for b,n in row["episode_len_hist"].items())+row["n_audits"]==60-extra["n_init"]
    assert len(extra["lambda_history"])==extra["n_rebuilds"]
    assert row["lambda_final"]==extra["lambda_history"][-1]
    assert 0<=row["lambda_final"]<=1
    jobs = extra["per_decision"]
    assert all(j["released"]==j["reserved"]-j["delivered"] for j in jobs)
    steps = [t["step"] for d in extra["decision_trace"] for t in d["draws"]]
    assert steps==list(range(extra["n_init"]+1,61))
    if method.endswith("Unrep"):
        assert row["n_unique_designs"]==60
    if method.endswith("SingleH"):
        assert all(j["H"]==j["h"] for j in jobs)
    if method.endswith("FixedStage"):
        assert all(j["delivered"]==1 for j in jobs)
    if method.endswith("Gauss"):
        assert set(row["lambda_history"])=={0.}
    if method.endswith("AlwaysTilt"):
        assert set(row["lambda_history"])=={1.}
    if method.endswith("NoBasis"):
        assert row["basis_locked"]=="box"
    if method.endswith("TwoSite"):
        for j in jobs:
            if not (j["support_failure"] or j["rebuild_interrupt"]):
                assert j["delivered"]==len(j["probes"])+sum(j["suffix"])
                assert j["branch_lp_gap"]<=j.get("fractional_bound",0.)+1e-12


@pytest.mark.parametrize("interrupt", [1, 2, 4])
def test_interrupted_two_site_record_mutations(monkeypatch, interrupt):
    update = gp.ConstraintModel.update
    draws = 0
    def rebuild(self, *args):
        nonlocal draws
        update(self, *args)
        draws += 1
        if draws == interrupt:
            self.active_state.needs_rebuild = True
    monkeypatch.setattr(gp.ConstraintModel, "update", rebuild)
    item = dict(problem="Het-RZDT2", budget=60, method="FH-HetKG-TwoSite", seed=100,
                idx=0, item_key="interrupt", record_trace=False)
    binding = worker.shard_binding([item], worker.V7_SOURCE_SHA256)
    original = json.loads(json.dumps(worker._exec_item(item), allow_nan=False))
    analysis._validate_row(original, item, binding)
    job = original["extra"]["per_decision"][0]
    assert job["rebuild_interrupt"] and job["delivered"] == interrupt
    assert len(job["probes"]) == 2 and job["reserved"] == 16

    def reject(fields=None, **episode):
        row = deepcopy(original)
        for key, value in (fields or {}).items():
            row[key] = value
            if key in row["extra"]:
                row["extra"][key] = value
        row["extra"]["per_decision"][0].update(episode)
        for validate in (worker.validate_v7_record, analysis._validate_row):
            with pytest.raises(ValueError):
                validate(row, item, binding)
        if not fields or "v7_source_sha256" not in fields:
            with pytest.raises(ValueError):
                worker.validate_accounting(row)

    if interrupt == 1:
        # The second reserved probe was never delivered. Counting it would
        # leave room for an audit repeat that this record cannot contain.
        reject(dict(n_audit_repeats=1))
    if interrupt <= 2:
        assert job["suffix"] == []
        reject(suffix=[0, 0])
        return
    assert len(job["suffix"]) == 2 and sum(job["suffix"]) >= 2
    for suffix in ([], [0,0], [7], [-1,7], [8,0]):
        reject(suffix=suffix)
    reject(bins=job["bins"][:-1])
    reject(bins=[4]+job["bins"][1:])
    reject(released=job["released"]+1)
    reject(branch_lp_gap=job["fractional_bound"]+1.)
    reject(dict(v7_source_sha256="changed"))
    reject(dict(n_replications=-1, n_unique_designs=61))
    reject(dict(n_replications=60, n_unique_designs=0))
    reject(dict(total_physical_evals=0))
    reject(dict(n_audit_repeats=65))
    reject(dict(n_seq_rep=65))
    reject(dict(n_seq_rep=original["n_seq_rep"]-1))

    # Both mutations balance the aggregate accounting but contradict delivery.
    extra = original["extra"]
    assert original["n_audit_repeats"] == 0 and original["n_audits"] == 2
    reject(dict(n_audit_repeats=1))
    initial_reps = extra["n_init"]-extra["n_init_unique"]
    reject(dict(n_seq_rep=0, n_seq_explore=item["budget"]-extra["n_init"],
                n_unique_designs=item["budget"]-initial_reps, n_replications=initial_reps))


def test_operational_physical_counts():
    row = dict(problem="ED-Staff-24", budget=300, total_evals=300, n_replications=120,
               n_unique_designs=180, oos_evals=1000, total_physical_evals=1300)
    worker.validate_budget(row)
    with pytest.raises(ValueError):
        worker.validate_budget(dict(row, total_physical_evals=300))
    with pytest.raises(ValueError):
        worker.validate_budget(dict(row, oos_evals=-1, total_physical_evals=299))


def test_atomic_rollback_and_episode_interrupt(monkeypatch):
    original = gp.assimilate
    recorded = []
    def fail_once(state,local,i,y,tau,za):
        if recorded or not state.tail:
            return original(state,local,i,y,tau,za)
        saved = [a.copy() for a in (state.C,state.x,state.site.coef,state.site.L)]
        result = original(state,local,i,np.nan,tau,za)
        for a,b in zip(saved,(state.C,state.x,state.site.coef,state.site.L)):
            np.testing.assert_array_equal(a,b)
        recorded.append(state.needs_rebuild)
        return result
    monkeypatch.setattr(gp,"assimilate",fail_once)
    row = worker.run_single_experiment("Het-RZDT2",32,"FH-HetKG-TwoSite",100)
    assert recorded==[True]
    assert row["rebuild_interrupt_count"]>=1
    assert row["extra"]["per_decision"][0]["delivered"]==1
    worker.validate_accounting(row)



