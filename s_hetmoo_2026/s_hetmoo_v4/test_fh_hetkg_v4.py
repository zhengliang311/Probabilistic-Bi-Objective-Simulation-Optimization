"""Deterministic mathematical controls and local development checks."""
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import pytest
from numpy.testing import assert_allclose
from scipy.fft import dct
from scipy.integrate import quad
from scipy.special import ndtr, ndtri
from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from benchmarks.synthetic_suite import build_synthetic_suite
from phase0_tan_errata.problems import compute_hv_2d
from . import block_allocation as ba
from . import surrogate_v4 as gp
from .optimizer_v4 import FHHetKGConfig, FHHetKGOptimizer, projected_lines, _reference
from .runner_v4 import _build_problem, run_single_experiment


def _independent_utility(f, p):
    return sum(np.prod(np.where(ok, p, 1-p))*ba.realized_utility(f, ok)
               for ok in itertools.product((False, True), repeat=len(p)))


def test_shared_field_residual_and_amplitude_mixture():
    rng = np.random.default_rng(100)
    X = rng.random((20,4))
    model = gp.ResponseGP()
    model.fit(X[:18], np.full(18,3.), rng.normal(size=18), np.exp(2*X[:18,0]))
    weights = np.array([w for w,_ in model.slab_nodes])
    assert len(weights)==3 and np.all(weights>0)
    assert_allclose(weights.sum(),1.)
    ids = np.array([0,18,19,18])
    design = model._design(X[ids])
    V = design[2]
    Z,L,relevance,_ = model.map
    K = gp.variance_kernel(X[ids]-model.center,Z,relevance)
    d = 1.-np.diag(K@np.linalg.solve(L@L.T,K.T))
    assert abs(d[0])<1e-9 and d[1]>.01
    assert_allclose(model._field_residual(V),d,atol=1e-12)
    means, conditional = [], []
    for _, (a,b,C,tau) in model.slab_nodes:
        F = np.column_stack((np.full(len(V),2.),tau*V))
        means.append(a+V@b)
        conditional.append(F@C@F.T+tau**2*d*np.equal.outer(ids,ids))
    mean = weights@means
    between = np.asarray(means)-mean
    assert np.max(np.abs(between))>1e-4
    expected = np.einsum("i,ijk->jk",weights,conditional)+(between.T*weights)@between
    assert_allclose(model._eta(V,1),(mean,expected.diagonal()),atol=1e-12)
    assert_allclose(model._eta_cov(V,1,ids),expected,atol=1e-12)
    assert_allclose(expected[1,3],expected[1,1])
    # The unseen-site likelihood must use the full predictive scale variance.
    pred = model._predict(model._design(X[18]),1)
    full = gp.forecast(4.,*pred)
    omitted = gp.forecast(4.,*pred[:3],pred[3]-model.slab[3]**2*d[1])
    assert abs(full-omitted)>1e-4
    null = gp.forecast(4.,*model._predict(model._design(X[18]),0))
    model.prequential_score_step(X[18],4.)
    assert_allclose(model.D,full-null)


@pytest.mark.parametrize("gradient, budgets",[(.09,[20]),(.11,[20,15])])
def test_ard_extension_uses_projected_gradient(monkeypatch,gradient,budgets):
    from scipy.optimize import OptimizeResult
    calls = []
    def fit(loss,x,**kw):
        calls.append(kw["options"]["maxiter"])
        # A large raw derivative in the fixed log scale has zero projection.
        return OptimizeResult(x=x,jac=np.array([gradient,0.,5.,0.]),nit=calls[-1],
                              status=1,message="iteration limit")
    monkeypatch.setattr(gp,"minimize",fit)
    X = np.array([[0.],[1.]])
    _,_,info = gp.fit_kernel(X,np.ones(2),X[:,0],np.zeros(2),np.zeros(3),-4.,True,False)
    assert calls==budgets and info["iterations"]==sum(budgets)
    assert_allclose(info["projected_gradient"],gradient)
    assert info["reason"]=="iteration limit"


def test_eligibility_and_safer_backup():
    f = np.array([[.1, .2], [.2, .1]])
    assert_allclose(_independent_utility(f, np.array([.7, .7])), .5504)
    assert not len(ba.select_two_cover_frontier(f, [.7, .7]).indices)
    f = np.array([[.1, .1], [.2, .2]])
    assert_allclose(_independent_utility(f[:1], np.array([.76])), .0324)
    report = ba.select_two_cover_frontier(f, [.76, 1.])
    assert report.indices.tolist() == [1]
    assert_allclose([report.lower, report.upper], .64)
    assert ba.select_two_cover_frontier([f[0], [.11, .11]], [.991, 1.]).indices.tolist() == [1]
    empty = ba.select_two_cover_frontier(f, [.97, .98], max_exp_cvr=.01)
    assert empty.empty_risk_cap and not empty.no_eligible_in_box and empty.lower == 0.
    assert empty.eligible.tolist() == [0, 1] and not len(empty.indices)
    absent = ba.select_two_cover_frontier([[.1, .2], [.2, 1.]], [.74, 1.], max_exp_cvr=.01)
    assert absent.no_eligible_in_box and not absent.empty_risk_cap


def test_dominated_sites_can_form_the_optimal_antichain():
    f = np.array([[.10, .10], [.11, .20], [.20, .11]])
    for prob, cap, optimum in ((.8, None, .6432), (.99, .01, .778176)):
        p = np.full(3, prob)
        report = ba.select_two_cover_frontier(f, p, np.outer(1-p, 1-p), max_exp_cvr=cap)
        assert report.eligible.tolist() == [0, 1, 2]
        assert report.indices.tolist() == [1, 2]
        assert_allclose([report.lower, _independent_utility(f[1:], p[1:])], optimum, atol=1e-12)
    tied = ba.select_two_cover_frontier(f[[0, 0]], [.8, .9])
    assert tied.eligible.tolist() == [0, 1] and tied.indices.tolist() == [1]


def test_strip_identity_all_31_subsets():
    f = np.array([[.05, .86], [.17, .65], [.38, .31], [.49, .28], [.95, .11]])
    p = np.array([.83, .75, .97, .77, .95])
    for mask in range(1, 32):
        ids = np.flatnonzero(mask & (1 << np.arange(5)))
        x, y = f[ids].T
        q = p[ids]
        h = exact = lower = gap = 0.
        for j, width in enumerate(np.diff(x, append=1.)):
            h = q[j]*(1-y[j]) + (1-q[j])*h
            penalty = 3*(1-q[j])*((y[j-1] if j else 1.)-y[j])
            rescue = (1-q[j])*q[j-1]*(1-y[j-1]) if j else 0.
            exact += width*(h-penalty)
            lower += width*(q[j]*(1-y[j]) + rescue - penalty)
            if j >= 2:
                gap += width*(1-y[j-2])*(1-q[j])*(1-q[j-1])
        assert_allclose(exact, _independent_utility(f[ids], q), atol=1e-12, rtol=0)
        assert -1e-12 <= exact-lower <= gap+1e-12
        result = ba.select_two_cover_frontier(f[ids], q, np.outer(1-q, 1-q))
        assert result.lower >= lower-1e-12 and result.upper >= exact-1e-12


def test_correlated_two_cover_against_exhaustive_antichains():
    f = np.array([[.03, .85], [.05, .87], [.2, .62], [.35, .4],
                  [.36, .401], [.59, .32], [.91, .05]])
    mass = np.array([.947, .014, .019, .010, .007, .003])
    ok = np.ones((6, 7), bool)
    for j, ids in enumerate(([0, 2, 3], [0, 3], [2, 3, 5], [5, 6], [0, 2, 3, 4, 5, 6]), 1):
        ok[j, ids] = False
    p = mass @ ok
    bad = (~ok).astype(float)
    report = ba.select_two_cover_frontier(f, p, (bad.T*mass) @ bad, max_exp_cvr=.01)

    def expected(ids):
        return sum(w*ba.realized_utility(f[ids], row[ids]) for w, row in zip(mass, ok))

    optimum = 0.
    for mask in range(1, 128):
        ids = np.flatnonzero(mask & (1 << np.arange(7)))
        if np.all(np.diff(f[ids, 1]) < 0) and (.99-p[ids]).sum() <= 1e-12:
            optimum = max(optimum, expected(ids))
    assert not report.rounded and (.99-p[report.indices]).sum() <= 1e-12
    assert_allclose([report.lower, expected(report.indices), optimum, report.upper],
                    [.48743227, .48768187, .48768187, .488221], atol=1e-12, rtol=0)


def test_whole_block_capacity_and_rising_marginals():
    V, J = np.array([np.diag([.075, 0.])]), np.array([np.diag([1., .5])])
    grad = np.array([[1., 0.]])
    b = np.arange(9)
    rho = ba.resolution(V, J, grad, b)[0]
    assert_allclose(rho**2, .075*b/(1+.075*b))
    curve = ba.option_value(1., 0., rho)
    assert curve[1] < .001 < curve[2]-curve[1]
    assert_allclose(curve[8], .07732419, atol=1e-8, rtol=0)
    f = np.zeros((1, 2))
    channel = (np.array([.5]), np.array([0.]), V, J, grad)
    data = (f, f, np.ones_like(f), *channel[:2], *channel, *channel, np.zeros(1))
    plan = ba.whole_block_plan(8, data, None, [])
    assert plan.kind == "replicate" and plan.block == 8
    assert_allclose(plan.value, curve[8])
    assert ba.whole_block_plan(8, data, None, [], horizon_mode="myopic").block == 1
    assert ba.whole_block_plan(8, data, data, [], allow_replication=False).kind == "open"
    assert ba.block_grid(800).tolist() == [0, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 800]
    assert ba.block_grid(11).tolist() == [0, 1, 2, 4, 8, 11]
    assert ba.block_grid(64).tolist() == [0, 1, 2, 4, 8, 16, 32, 64]
    assert ba.whole_block_plan(64, data, None, []).block == 64
    curves = np.vstack((curve, .004*b, .03*(1-np.exp(-b))))
    fwd, bwd = ba.knapsack(curves, b, 8)
    brute = max(sum(curves[i, k] for i, k in enumerate(ks))
                for ks in itertools.product(b, repeat=3) if sum(ks) <= 8)
    assert_allclose([fwd[-1, 8], bwd[0, 8]], brute)
    opening = np.zeros((1, 9))
    opening[0, 8] = brute
    assert ba.block_decision(curves, opening, b, 8).kind == "replicate"
    opening[0, 8] += .001
    decision = ba.block_decision(curves, opening, b, 8)
    assert decision.kind == "open"
    assert_allclose(decision.opportunity_cost, brute)


def test_fixed_stage_early_lock_keeps_the_winner(monkeypatch):
    class EndOfInitialization(Exception):
        pass

    fits = []
    fit = gp.ConstraintModel.fit

    def record(model, U, n, *args, restart=False):
        fits.append((model, n.sum(), restart, model.steps, model.D, model.D_tail))
        if n.sum() == 85:
            raise EndOfInitialization
        fit(model, U, n, *args, restart=restart)

    monkeypatch.setattr(gp.ConstraintModel, "fit", record)
    config = FHHetKGConfig(total_budget=500, horizon_mode="fixed_stage")
    with pytest.raises(EndOfInitialization):
        FHHetKGOptimizer(_build_problem("Microgrid-BESS-24"), config).run(100)
    assert [r[1] for r in fits] == [28, 28, 64, 85]
    assert fits[2][0] in (fits[0][0], fits[1][0]) and fits[2][0] is fits[3][0]
    assert fits[2][2:4] == (True, 36)
    assert fits[3][2:] == (False, 0, 0., 0.)


@pytest.mark.parametrize("mode", ["tilt", "ordinal"])
def test_component_allocation_endpoints(mode):
    # Hold the fitted Gaussian location and variance fixed while switching the
    # observation law, so any difference is due to allocation alone.
    x = np.linspace(0., 1., 9)[:, None]
    model = gp.ConstraintModel(use_heteroscedastic=False, use_tail_gp=False)
    model.fit(x, np.full(9, 2.), x[:, 0]-.5, np.ones(9), np.c_[x[:, 0]-1., x[:, 0]])
    u = x[4:5]
    mu, _, noise = model.predict(u)
    model.tau = mu[0]-model.za*np.sqrt(noise[0])
    front = np.empty((0, 2))
    f = np.zeros((1, 2))

    def data():
        return (f, f, np.ones_like(f), *model.predict_chance(u)[:-1])

    gauss = data()
    plan0 = ba.whole_block_plan(64, gauss, None, [])
    score0 = ba.opening_scores(gauss, front, 64)
    model.tail, model.ordinal, model.steps = True, mode == "ordinal", 12
    if model.ordinal:
        model.bins = gp.Ordinal(np.linspace(-2.5, 2.5, 31), model.tau)
    dim = model._field(model.V[:1]).shape[-1] + int(not model.ordinal)
    model.theta = np.linspace(-.5, .6, dim)
    model.cov = .8*np.eye(dim)
    b = ba.block_grid(64)[1:]
    for w in (1e-12, .4, 1.-1e-12):
        model.D_tail = np.log(w/(1.-w))
        mixed = data()
        plan = ba.whole_block_plan(64, mixed, None, [])
        opening = ba.whole_block_plan(64, mixed, mixed, [], allow_replication=False)
        score = ba.opening_scores(mixed, front, 64)
        pure = [ba.option_value(1., q[:, None], ba.resolution(V, J, grad, b))[0]
                for q,V,J,grad in (gauss[6:10], mixed[11:15])]
        assert abs(pure[1][-1]-pure[0][-1]) > 1e-5
        expected = (1-w)*pure[0]+w*pure[1]
        current = max(0., 4*mixed[3][0]-3)
        assert plan.kind == "replicate" and plan.block == b[expected.argmax()]
        assert opening.kind == "open" and opening.block == b[expected.argmax()]
        assert_allclose(opening.value, expected.max(), atol=1e-12, rtol=0)
        assert_allclose([score[0], plan.value], [expected[-1], expected.max()-current],
                        atol=1e-12, rtol=0)
        if w < 1e-8:
            assert (plan.kind, plan.index, plan.block) == (plan0.kind, plan0.index, plan0.block)
            assert_allclose([score[0], plan.value], [score0[0], plan0.value], atol=1e-8, rtol=0)
        if w > 1-1e-8:
            alt = pure[1]
            assert_allclose([score[0], plan.value],
                            [alt[-1], alt.max()-max(0., 4*mixed[10][0]-3)], atol=1e-8, rtol=0)


def test_matched_objective_learning_and_fisher_projection():
    f = np.array([[.1, .9], [.45, .6], [.78, .08]])
    b = np.array([1, 4, 8])
    v, noise = np.full_like(f, .2), np.full_like(f, .3)
    area = ba._areas((f, v, noise), f, b, np.arange(len(f)))
    sd = .2/np.sqrt(.2+.3/b)
    for i, (x, y) in enumerate(f):
        expected = ba.compute_ehvi_2d(x, sd, y, sd, np.delete(f, i, axis=0))
        assert_allclose(area[i], expected, atol=1e-13, rtol=0)
    assert ba.compute_ehvi_2d(1.1, .2, .4, .2, np.empty((0, 2))) > 0
    V = np.array([[.5, .2], [.2, .3]])
    J = np.array([[1., -.1], [-.1, 2.]])
    g = np.array([.6, -.8])
    expected = [1-g@np.linalg.inv(np.linalg.inv(V)+k*J)@g/(g@V@g) for k in b]
    assert_allclose(ba.resolution(V[None], J[None], g[None], b)[0]**2, expected)
    assert_allclose(ba.option_value(.2, 0., 1., price=.3), .5*(.2+.3*.01))


def test_order_advantage_changes_sign():
    payoffs = np.array([[.2, .9], [.6, .4]])
    diff = payoffs[:, 1]-payoffs[:, 0]
    deferral = payoffs.max(axis=1).mean()-payoffs.mean(axis=0).max()
    assert_allclose(deferral, (abs(diff).mean()-abs(diff.mean()))/2)
    probe_first = np.eye(3).max(axis=1).mean()
    open_first = max(sum(k in (i, j) for k in range(3))/3 for i in range(3) for j in range(3))
    assert_allclose([deferral, open_first-probe_first], [.1, -1/3])


def test_rzdt2_island_and_cardinality_ceilings():
    problem = build_synthetic_suite()["Het-RZDT2"]
    X, f, hv = problem.reference_front()
    assert_allclose(hv, .974393)
    np.testing.assert_array_equal(X[:, 0], np.r_[0:5, 78:101])
    ratios = [compute_hv_2d(f[mask], problem.hv_ref)/hv for mask in (X[:, 0] < 50, X[:, 0] > 50)]
    assert_allclose(ratios, [.617687, .598521], atol=1e-6)
    x, y = f.T
    r1, r2 = problem.hv_ref
    transitions = (x[None, :]-x[:, None])*(r2-y[:, None])
    transitions[np.tril_indices(len(x))] = -np.inf
    score, best = np.zeros(len(x)), []
    for _ in x:
        best.append(np.max(score+(r1-x)*(r2-y))/hv)
        score = np.max(transitions+score[:, None], axis=0)
    assert_allclose(best[-1], 1.)
    assert best[6] < .9925 < best[7] and best[9] < .9961 < best[10]


def test_feature_reml_and_exact_curvatures():
    n = np.array([2.,3.,1.,2.])
    y = np.array([.3,.7,.2,.5,.4,-.2,.8,.1])
    ids = np.repeat(np.arange(4), n.astype(int))
    means = np.bincount(ids,y)/n
    sse = np.bincount(ids,(y-means[ids])**2)
    eta = np.array([-.4,-1.1,.3,-.8])
    X = np.arange(4.)[:,None]
    params = np.log([1.,.4,.7])
    _,_,B,r = gp.mean_features(X,params)
    K = gp.kernel(X,X,params)
    C = K[np.ix_(ids,ids)]+np.diag(np.exp(eta[ids]))
    inv = np.linalg.inv(C)
    v = inv.sum(1)
    P = inv-np.outer(v,v)/v.sum()
    raw = -.5*(np.linalg.slogdet(C)[1]+np.log(v.sum())+y@P@y)
    def f(e):
        return gp.reml(B,r,e,n,means,sse,True)
    ell,g,W,obs = f(eta)
    assert_allclose(ell,raw,atol=1e-9,rtol=0)
    for i,h in enumerate(1e-5*np.eye(4)):
        a,b = f(eta+h),f(eta-h)
        assert_allclose(g[i],(a[0]-b[0])/2e-5,atol=1e-8)
        assert_allclose(obs[i],(b[1]-a[1])/2e-5,atol=1e-8)
    assert np.linalg.norm(W-obs)>.1
    A = np.column_stack((np.ones(4),X))
    _,_,F,H,wd = gp.reml(B,r,eta,n,means,sse,True,project=A)
    assert_allclose(F,A.T@W@A,atol=1e-11)
    assert_allclose(H,A.T@obs@A,atol=1e-11)
    assert_allclose(wd,W.diagonal())


def test_online_shared_residual_and_common_scale():
    rng = np.random.default_rng(100)
    X = rng.random((105,6))
    n,y = np.full(101,2.),rng.normal(size=101)
    model = gp.ResponseGP(use_heteroscedastic=False)
    model.fit(X[:101],n,y,np.ones(101))
    assert model.B.shape[1]==97 and model.tau_eta==0
    assert np.all(model.predict_log_var()[1]>0)
    i = model.d[:101].argmax()
    assert model.d[i]>1e-10
    for j in (i,101,101,102,i):
        obs = rng.normal()
        score = model.prequential_score_step(X[j],obs)
        model.update(X[j],obs,j)
        assert np.isfinite(score)
        s = model.sites[0]
        fresh = gp.Sites(model.B,model.d,s.p,s.h)
        assert_allclose(s.L,fresh.L,atol=1e-9,rtol=0)
        assert_allclose(s.coef,fresh.coef,atol=1e-9,rtol=0)
        for full,mixed in zip(model.predict(),model.predict(X[[j,104,i]])):
            assert_allclose(mixed[[0,2]],full[[j,i]],atol=1e-10,rtol=0)
    model = gp.ResponseGP()
    model.fit(X[:8],n[:8],y[:8],np.zeros(8))
    assert model.tau_eta==0
    assert_allclose(model.predict()[2],1e-8)


def test_continuous_threshold_likelihood():
    mu,sd,tau = .3,.7,1.1
    z = (mu-tau)/sd
    g = z+.35
    def density(y):
        s = 1 if y>tau else -1
        return np.exp(-.5*((y-mu)/sd)**2)*ndtr(s*g)/(np.sqrt(2*np.pi)*sd*ndtr(s*z))
    lo = quad(density,-np.inf,tau,epsabs=1e-14,epsrel=1e-13)[0]
    hi = quad(density,tau,np.inf,epsabs=1e-14,epsrel=1e-13)[0]
    assert_allclose([lo+hi,hi],[1.,ndtr(g)],atol=1e-12,rtol=0)
    raw = np.array([.3,.7,1.1,1.7,1.8])
    ll = gp.tilt_likelihood(len(raw),raw.mean(),np.sum((raw-raw.mean())**2),
                            (raw>tau).sum(),mu,2*np.log(sd),tau,g)
    assert_allclose(ll,sum(np.log(density(y)) for y in raw),atol=1e-12,rtol=0)
    shift = ndtr(g)*gp.mills(z)-ndtr(-g)*gp.mills(-z)
    second = lambda y: density(y)*(y-mu-sd*shift)**2
    actual = quad(second,-np.inf,tau)[0]+quad(second,tau,np.inf)[0]
    assert_allclose(actual,sd**2*(1-z*shift-shift**2),atol=1e-12,rtol=0)


def test_one_draw_fisher_and_sign_reversal():
    z = np.linspace(-14,14,401)
    sd = np.linspace(.1,1.5,len(z))
    grad = np.column_stack((1/sd,-.5*z))
    J = gp.tilt_fisher(z,z,sd,grad)
    assert_allclose(J[:,0,0],1/sd**2,atol=1e-10,rtol=0)
    assert_allclose(J[:,1,1],.5,atol=1e-10,rtol=0)
    assert_allclose(J[:,0,1],0.,atol=1e-10,rtol=0)
    za = ndtri(.05)
    boundary = 1+np.log(.05)
    true = lambda t: ndtri(np.exp(t-1))-t
    assert true(0)<0<true(za) and true(boundary)>0
    r = 1+(true(0)-true(boundary))/(-boundary)
    a = true(0)+za*(r-1)
    assert r>0 and a>0 and a-(r-1)*za<0
    assert_allclose(a+(r-1)*(boundary-za),za-boundary)
    assert_allclose(binom.sf(50,1000,.05),.462471,atol=1e-6)


def test_fitted_signed_tilt_and_laplace_curvature():
    # Fixed quantiles of a shifted exponential avoid a random sign test.
    za = ndtri(.05)
    z = np.array([0.,za,1+np.log(.05)])
    raw = z[:,None]-1-np.log1p(-np.arange(1,3001)/3001)
    n = np.full(3,raw.shape[1],float)
    model = gp.ConstraintModel(use_heteroscedastic=False)
    X = np.array([[0.],[.5],[1.]])
    model.fit(X,n,raw.mean(1),n*raw.var(1),raw)
    a,r,_ = model._tilt(model.V[:3],z)
    delta = a+(r-1)*(z-za)
    assert delta[0]<0<delta[1] and delta[2]>0
    # Reconstruct the Gaussian pilot used before replacing its sites.
    base = gp.ResponseGP(use_heteroscedastic=False)
    base.fit(X,n,raw.mean(1),n*raw.var(1))
    mu,_,noise = base.predict()
    z = mu/np.sqrt(noise)
    A = model._field(model.V[:3])
    count = (raw>0).sum(1)
    def grad(v):
        slope = np.exp(.5*v[-1])
        g = z+A@v[:-1]+(slope-1)*(z-za)
        s = count*gp.mills(g)-(n-count)*gp.mills(-g)
        return v-np.r_[A.T@s,.5*slope*((z-za)@s)]
    H = np.array([(grad(model.theta+h)-grad(model.theta-h))/2e-5
                  for h in np.eye(len(model.theta))*1e-5])
    assert_allclose(H,np.linalg.inv(model.cov),rtol=1e-8,atol=1e-7)


def test_surprising_exceedance_uses_observed_curvature_and_damping():
    model = gp.ConstraintModel()
    V = np.array([[.65]])
    old = np.array([0.,0.,2*np.log(1.7)])
    C = np.diag([.75,.4,.9])
    model.theta,model.cov = old.copy(),C.copy()
    model.before_k = 0
    sd,var = 1.,.5625
    att = sd/np.sqrt(sd**2+var)
    z = model.za+(-8.2/att-model.za)/1.7
    model.prior = [tuple(np.array([v]) for v in (z,var,0.,0.))]
    A = model._field(V)[0]
    def g(t):
        return att*(model.za+A@t[:-1]+np.exp(.5*t[-1])*(z-model.za))
    assert_allclose(g(old),-8.2)
    model._update_tilt(V,1.)
    delta = model.theta-old
    norm2 = delta@np.linalg.solve(C,delta)
    assert 0 < norm2 <= 4+1e-12
    assert np.isfinite(np.exp(.5*model.theta[-1]))
    assert np.linalg.eigvalsh(model.cov).min()>0
    assert gp.log_ndtr(g(model.theta))-.5*norm2 >= gp.log_ndtr(g(old))
    T = att*np.r_[A,.5*1.7*(z-model.za)]
    m = gp.mills(g(old))
    expected = np.linalg.inv(C)+m*(m+g(old))*np.outer(T,T)
    assert_allclose(np.linalg.inv(model.cov),expected,atol=1e-12)


@pytest.mark.parametrize("mode",["tilt","ordinal"])
def test_prequential_joint_integration(mode):
    # Independent quadrature over the *prior* location, without conditioning on y.
    model = gp.ConstraintModel(tau=.15,tail_mode=mode)
    model.map = (None,None,None,np.array([.2]))
    V = np.array([[.35]])
    mu,v,eta,ve = -.12,.04,-.1,.025
    model.prior = [tuple(np.array([t]) for t in (mu,v,eta,ve))]
    y = .25
    d = .35**2*(1-.55**2)
    t,w = gp.roots_hermitenorm(16)
    w /= w.sum()
    loc = mu+np.sqrt(v)*t[:,None]
    sd = np.exp(.5*(eta+np.sqrt(ve)*t))
    if model.ordinal:
        model.bins = gp.Ordinal(np.linspace(-2,2,21),model.tau)
        model.theta = np.array([.6,-.25])
        model.cov = np.array([[.45,.16],[.16,.35]])
        A = model._field(V)[0]
        cov = A@model.cov@A.T+d*np.eye(2)
        assert_allclose(model._warp_cov(V,A[None])[0],cov)
        nodes = np.array(list(itertools.product(t,repeat=2)))
        h = A@model.theta+nodes@np.linalg.cholesky(cov).T
        cuts = model.bins.transform(h)[0]
        j = np.searchsorted(model.bins.cuts,y)
        def prob(c):
            return ndtr((c-loc[...,None])/sd[:,None])
        mass = prob(cuts[:,j])-prob(cuts[:,j-1])
        expected = w@(mass@np.outer(w,w).ravel())@w
        plug = model.bins.transform((A@model.theta)[None])[0][0]
        plug_mass = w@(prob(plug[j])-prob(plug[j-1]))[...,0]@w
    else:
        model.theta = np.array([.4,.3,.35])
        model.cov = np.array([[.38,0.,.12],[0.,.45,0.],[.12,0.,.22]])
        A = model._field(V)[0]
        z = (loc-model.tau)/sd
        base = np.exp(-.5*((loc-y)/sd)**2)/(sd*np.sqrt(2*np.pi)*ndtr(z))
        # Direct joint draws of the offset and log-slope include their cross term.
        joint = np.array([[A@model.cov[:-1,:-1]@A+d,A@model.cov[:-1,-1]],
                          [A@model.cov[:-1,-1],model.cov[-1,-1]]])
        nodes = np.array(list(itertools.product(t,repeat=2)))
        a,b = (nodes@np.linalg.cholesky(joint).T+[A@model.theta[:-1],model.theta[-1]]).T
        g = model.za+a+np.exp(.5*b)*(z[...,None]-model.za)
        expected = w@(base*(ndtr(g)@np.outer(w,w).ravel()))@w
        plug = model.za+A@model.theta[:-1]+np.exp(.5*model.theta[-1])*(z-model.za)
        plug_mass = w@(base*ndtr(plug))@w
    assert abs(plug_mass-expected)>1e-4
    assert_allclose(model._predictive_pair(V,y)[0,1],np.log(expected),atol=3e-6,rtol=0)


def test_prequential_scores_precede_the_update():
    rng = np.random.default_rng(100)
    X = rng.random((28,4))
    y = rng.normal(size=28)
    model = gp.ResponseGP()
    model.fit(X[:16],np.full(16,2.),y[:16],np.ones(16))
    D = 0.
    for i in range(16,28):
        design = model._design(X[i])
        pair = [gp.forecast(y[i],*model._predict(design,k)) for k in (0,1)]
        expected = pair[model.active]
        D += pair[1]-pair[0]
        assert_allclose(model.prequential_score_step(X[i],y[i],i),expected,atol=1e-12)
        model.update(X[i],y[i],i)
    assert_allclose(model.D,D,atol=1e-12)
    assert model.active==int(D>0)


def test_probabilities_not_projected_moments():
    p,q = gp.component_probability(ndtr(1),ndtr(.1/np.sqrt(.17)),.123)
    projection = ndtr(.1/np.sqrt(.01+.123*.16))
    assert_allclose([p,projection],[.811145,.719196],atol=5e-7)
    assert ndtr(q)>.75>projection


@pytest.mark.parametrize("tau",[-2.,.15,2.])
def test_ordinal_probability_fisher_and_null(tau):
    bins = gp.Ordinal(np.linspace(-2,2,21),tau)
    theta = np.r_[.1,-.3,np.linspace(-.4,.3,bins.dim)]
    def law(v):
        return bins.law(v[:1],np.exp(.5*v[1:2]),v[None,2:])
    lp,S,J,g,grad = law(theta)
    p = np.exp(lp[0])
    assert_allclose(p.sum(),1.,atol=1e-13,rtol=0)
    assert_allclose(p[bins.index+1:].sum(),ndtr(g[0]))
    dP = []
    for h in np.eye(len(theta))*1e-5:
        high,low = law(theta+h),law(theta-h)
        dP.append((np.exp(high[0][0])-np.exp(low[0][0]))/2e-5)
    dP = np.array(dP)
    assert_allclose(J[0],(dP/p)@dP.T,atol=2e-10,rtol=0)
    assert_allclose(S[0].T,dP/p,atol=1e-8)
    theta[2:] = 0.
    lp = law(theta)[0]
    sd = np.exp(theta[1]/2)
    expected = np.diff(np.r_[0.,ndtr((bins.cuts-theta[0])/sd),1.])
    assert_allclose(np.exp(lp[0]),expected,atol=1e-13)
    assert_allclose(np.ravel(bins.moments(theta[:1],np.array([sd]),lp)),[0.,1.],atol=1e-12)


@pytest.mark.filterwarnings("error::RuntimeWarning")
def test_extreme_ordinal_bins_and_moments():
    bins = gp.Ordinal(np.linspace(-2,2,21),.15)
    mu = np.r_[np.linspace(-39.,39.,157),-1e9,1e9]
    sd = np.ones_like(mu)
    for h in (np.zeros((len(mu),2)), np.tile([.5,-.4],(len(mu),1))):
        law = bins.law(mu,sd,h)
        for a in (*law,*bins.moments(mu,sd,law[0])):
            assert np.isfinite(a).all()
        assert_allclose(np.exp(law[0]).sum(1),1.,atol=1e-14,rtol=0)
    H = np.array([[-40.,-39.,39.,40.],[-40.,-40.+1e-10,39.,40.]])
    lp,lo,hi = gp._bin_terms(H,ratios=True)
    assert_allclose(gp.bin_logprob(H),lp)
    assert np.isfinite(lp).all()
    assert_allclose([hi[0,0],lo[0,-1],hi[0,1],lo[0,-2]],
                    gp.mills(np.array([-40.,-40.,-39.,-39.])),rtol=1e-12)
    assert_allclose(lp[1,1],-.5*(gp.LOG2PI+40**2)+np.log(H[1,1]-H[1,0]),atol=3e-9,rtol=0)


def test_ordinal_location_uses_pre_observation_weight():
    x = np.linspace(0.,1.,12)[:,None]
    draws = np.column_stack((x[:,0]-.8,x[:,0]+.2))
    model = gp.ConstraintModel(tail_mode="ordinal",use_heteroscedastic=False,tau=.12)
    model.fit(x,np.full(len(x),2.),draws.mean(1),2*draws.var(1),draws)
    model.steps,model.D_tail = 12,np.log(.3/.7)
    i,y = 5,.1
    model.prequential_score_step(x[i],y,i)
    assert_allclose(model.before_w,.3)
    mu,_,eta,_ = model.prior[0]
    warp = model._field(model.V[i:i+1])@model.theta
    j = np.searchsorted(model.bins.cuts,y)
    def natural(h):
        _,S,J,_,_ = model.bins.law(mu,np.exp(.5*eta),h)
        p = model.unit**2*J[0,0,0]
        return np.array([p,model.unit*S[0,j,0]+p*(mu[0]-model.offset)/model.unit])
    null,alt = natural(np.zeros_like(warp)),natural(warp)
    site = model.sites[0]
    before = np.array([site.p[i],site.h[i]])
    model.update(x[i],y,i)
    assert np.linalg.norm(alt-null)>1e-6
    assert_allclose([site.p[i],site.h[i]],before+.7*null+.3*alt,atol=1e-12)


def test_atom_and_lattice():
    y = np.r_[np.full(4,3.1),np.full(4,np.nextafter(3.1,4)),np.full(4,3.5)]
    bins = gp.Ordinal(y,3.65)
    assert np.all(np.diff(bins.cuts)>1e-12)
    assert np.searchsorted(bins.cuts,3.65)==bins.index
    for d in (5,20,24,30,50):
        axes = np.vstack((np.eye(d),dct(np.eye(d),axis=0,norm="ortho")))
        directions = np.vstack((axes,-axes))
        for val in (0,5,10):
            X = np.full(directions.shape,val,int)
            proposed = projected_lines(X,directions,0,10)
            assert np.all((proposed!=X).any(1))
    f = np.array([[1.3,.3],[1.1,.4]])
    assert_allclose(_reference(f,np.array([.8,.8]),.15,.25),[1.25,1.])
    assert_allclose(_reference(f-.2,np.array([.8,.8]),.15,.25),[1.,1.])


PROBLEMS = ["ED-Staff-24","Microgrid-BESS-24","Het-RZDT2","HD-Skewed-20","Homo-Null-20"]


@pytest.mark.parametrize("name",PROBLEMS[:2])
@pytest.mark.parametrize("method",["FH-HetKG-Ord","FH-HetKG"])
@pytest.mark.filterwarnings("error")
def test_operational_300(name,method):
    row = run_single_experiment(name,300,method,100)
    json.dumps(row,allow_nan=False)
    assert row["total_evals"] == 300
    scores = row["prequential_D_var3"],row["prequential_D_tail"]
    assert np.isfinite(scores).all()
    print(name,method,300,*scores,flush=True)


@pytest.mark.parametrize("name",PROBLEMS)
@pytest.mark.parametrize("method",["FH-HetKG","FH-HetKG-Ord","FH-HetKG-Risk01"])
@pytest.mark.filterwarnings("error::RuntimeWarning")
def test_integration(name,method):
    r = run_single_experiment(name,120,method,100)
    json.dumps(r,allow_nan=False)
    assert r["total_evals"]==120 and r["extra"]["n_audits"]==5
    assert 0 <= r["n_admitted"] <= r["n_eligible"] <= r["n_unique_designs"]
    assert r["no_eligible_in_box"] == (r["n_eligible"] == 0)
    assert r["empty_risk_cap"] == (r["n_eligible"] > 0 and r["n_admitted"] == 0)
    extra = r["extra"]
    assert sum(row["openings"]+row["replications"] for row in extra["allocation"]) == (
        120-extra["n_init"]-extra["n_audits"])
    assert sum(row["replications"] for row in extra["allocation"]) == (
        r["n_seq_rep"]-extra["n_audit_repeats"])
    assert r["u_beta_certified"]==(r["u_beta"] if r["n_admitted"] else 0.)
    assert r["total_evals"]==r["n_unique_designs"]+r["n_replications"]
    assert r["basis_locked"] in ("box","spectral")
    print(name,method,r["total_evals"],r["n_admitted"],r["wall_time_sec"])


@pytest.mark.filterwarnings("error::RuntimeWarning")
def test_runtime():
    times = []
    for name in PROBLEMS[:3]:
        result = FHHetKGOptimizer(_build_problem(name),FHHetKGConfig(total_budget=800)).run(100)
        assert result.total_evals==800 and result.extra["n_audits"]==23
        times.append(result.wall_time_sec)
        json.dumps(result.extra,allow_nan=False)
        print(name,result.total_evals,result.wall_time_sec,result.extra["wall_breakdown"],
              result.extra["prequential_D_var3"],result.extra["prequential_D_tail"],flush=True)
    print("Mean B800", np.mean(times), flush=True)
    assert max(times)<150 and np.mean(times)<150


def test_variant_and_build_binding_on_resume_and_merge(monkeypatch):
    import hashlib
    from tempfile import TemporaryDirectory
    from cluster.fh_hetkg_v4_dev_20261227 import analyze_v4_dev_on_hpc as analyze
    from . import runner_v4 as runner

    # Exercise a mixed-method shard through the real checkpoint and merge paths.
    builder = analyze.v4
    methods = ("FH-HetKG-Ord", "FH-HetKG-Myopic", "FH-HetKG-FixedStage")
    panel = builder.build_items()
    items = [dict(next(r for r in panel if r["method"] == method and r["problem"] == "Het-RZDT2"),
                  idx=i) for i, method in enumerate(methods)]
    monkeypatch.setattr(builder, "build_items", lambda: items)
    monkeypatch.setattr(builder, "_shard_lpt", lambda rows: [builder._task(rows)])
    source = {f"s_hetmoo_v4/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest()
              for p in Path(__file__).parent.glob("*.py")}
    source["v4_source_sha256"] = runner.v4_source_sha256(source)
    rows = []
    for item in items:
        cfg = runner.resolved_config(FHHetKGConfig(**runner.FH_HETKG_VARIANTS[item["method"]]))
        row = dict.fromkeys(runner.LOG_FIELDS, 0)
        row.update(item, _item_key=item["item_key"], _manifest_idx=item["idx"], config=cfg,
                   extra=dict(tail_mode=cfg["tail_mode"], horizon_mode=cfg["horizon_mode"]),
                   v4_source_sha256=source["v4_source_sha256"], total_evals=item["budget"],
                   hv_ratio=.5, cvr=0., u_beta=.5, u_beta_certified=.5, n_eligible=1, n_admitted=1,
                   n_rec=1, n_replications=1, basis_locked="box", wall_time_sec=1.,
                   wall_breakdown=dict.fromkeys(analyze.TIMERS, .1))
        rows.append(row)

    with TemporaryDirectory(dir=Path(__file__).parent) as directory:
        out = Path(directory)
        manifest = out / "panel.json"
        manifest.write_text(json.dumps(dict(name=builder.PROJECT, items=items, n_items=len(items),
                                            dev_seeds=builder.DEV_SEEDS)), encoding="utf-8")
        monkeypatch.setattr(builder, "SOURCE_MANIFEST", out / "SOURCE_MANIFEST_SHA256.json")
        builder.SOURCE_MANIFEST.write_text(json.dumps(source), encoding="utf-8")
        monkeypatch.setattr(sys, "argv", ["runner_v4", "--manifest", str(manifest), "--start", "0",
                                          "--end", "3", "--out-dir", str(out), "--workers", "1"])
        checkpoint = out / "shard_00000_00003.jsonl"
        receipt = out / "shard_00000_00003.done.json"

        def save_rows():
            checkpoint.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

        save_rows()
        runner.main()
        _, cert = analyze._load_records(manifest, out)
        assert cert["complete"] and cert["valid"] == 3 and cert["valid_receipts"] == 1
        for obj, field, wrong in ((rows[0]["config"], "tail_mode", "tilt"),
                                  (rows[1]["config"], "horizon_mode", "finite_horizon"),
                                  (rows[2]["extra"], "horizon_mode", "finite_horizon"),
                                  (rows[0]["config"], "use_tail_gp", 1),
                                  (rows[0], "v4_source_sha256", "stale")):
            old, obj[field] = obj[field], wrong
            save_rows()
            with pytest.raises(ValueError, match="mismatch"):
                runner.main()
            _, cert = analyze._load_records(manifest, out)
            assert not cert["complete"] and cert["invalid_count"] == 1
            obj[field] = old
        save_rows()
        done = json.loads(receipt.read_text(encoding="utf-8"))
        done["v4_source_sha256"] = "stale"
        receipt.write_text(json.dumps(done), encoding="utf-8")
        _, cert = analyze._load_records(manifest, out)
        assert not cert["complete"] and cert["valid_receipts"] == 0
        with pytest.raises(ValueError, match="receipt"):
            runner.main()
        failed = rows.pop()
        save_rows()
        failure = dict(item_key=failed["item_key"], config=failed["config"], v4_source_sha256="stale")
        (out / "shard_00000_00003.failures.json").write_text(json.dumps([failure]), encoding="utf-8")
        with pytest.raises(ValueError, match="source mismatch"):
            runner.main()

