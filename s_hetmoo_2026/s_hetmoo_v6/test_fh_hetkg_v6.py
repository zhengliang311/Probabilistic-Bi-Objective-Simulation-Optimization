"""Numerical, decision, execution and development-manifest invariants."""
from copy import deepcopy
from types import SimpleNamespace
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import linprog, OptimizeResult
from scipy.integrate import quad
from scipy.special import ndtr, ndtri, log_ndtr
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from s_hetmoo_v6 import allocation_v6 as alloc, surrogate_v6 as gp, runner_v6 as worker
from s_hetmoo_v6 import optimizer_v6 as opt
from s_hetmoo_v6.optimizer_v6 import empirical_safeguard
from cluster.fh_hetkg_v6_dev_20261227 import analyze_v6_dev_on_hpc as analysis
from cluster.fh_hetkg_v6_dev_20261227 import build_v6_dev_pilot as build


@pytest.fixture(scope="module", autouse=True)
def single_thread():
    with threadpool_limits(limits=1):
        yield


def belief(f, p, variance=1., information=1.):
    f,p = np.asarray(f,float),np.asarray(p,float)
    V = np.full((len(p),1,1),variance)
    J = np.full_like(V,information)
    return (f,np.zeros_like(f),np.ones_like(f),p,ndtri(p),V,J,np.ones((len(p),1)),
            np.zeros(len(p)),np.empty((len(p),0)))


def test_t1_no_free_revelation():
    def gain(v,j):
        obs = belief([[0.,0.]],[.75],v,j)
        return alloc.repeat_curves(obs,[0],8)[0]
    assert (gain(1.,0.) == 0.).all() and (gain(0.,1.) == 0.).all()
    path = [gain(e**2,1.)[0,0] for e in (1e-2,1e-4,1e-6,1e-8)]
    assert (np.diff(path)<0).all() and 0 <= path[-1] < 1e-7
    rho = alloc.resolution(np.ones((1,1,1)),np.ones((1,1,1)),np.ones((1,1)),[2.],[1])
    assert rho.item() == pytest.approx(np.sqrt(1/6))

    state = alloc.JobState(np.array([.2, .3]), np.zeros(2), np.ones(2), ndtri(.95),
                           np.zeros(8), .448, np.empty((0, 2)))
    for z in [[0, 0, 0], [-2, 3, 8]]:
        np.testing.assert_array_equal(alloc.conditional_gains(state, z), 0.)
    outside = np.arange(9)*.15
    assert alloc.probe_value(state, np.zeros(9), outside) == outside[-2]


@pytest.mark.parametrize("tilt",[False,True])
def test_t2_credited_vs_delivered(tilt):
    rng = np.random.default_rng(100)
    U = rng.random((20,4))
    raw = rng.normal(size=(19,4))+U[:19,:1]
    m = gp.ConstraintModel(tau=1.5,use_tail_gp=tilt,tail_mode="always_tilt")
    m.fit(U[:19],np.full(19,4),raw.mean(1),4*raw.var(1),raw)
    assert m.active_var==0 and m.active_state.C[0,0]>0
    if tilt:
        assert m.active_tail
        history = m.tilt_state.history
        assert len(history)>1 and np.all(np.diff(history)<0)
        assert np.linalg.norm(m.theta)>0
    else:
        assert np.all(m.theta==0)
    # A new FITC site, its repeat and an old site exercise the conditional
    # regression, the site-specific remainder and cross-covariance updates.
    for i,y in [(19,1.9),(19,.1),(0,.3)]:
        _,_,V,J,d,vp,_,_ = m.predict_chance(U[i])
        rho = alloc.resolution(V,J,d,vp,[1])[0,0]
        m.prequential_score_step(U[i],y,i)
        m.update(U[i],y,i)
        W = m.predict_chance(U[i])[2]
        exact = np.linalg.solve(np.eye(V.shape[-1])+V@J,V)
        np.testing.assert_allclose(W,exact,atol=1e-12,rtol=0)
        assert np.all(W[0].diagonal()<V[0].diagonal())
        observed = (d[0]@(V-W)[0]@d[0])/(d[0]@V[0]@d[0]+vp[0])
        assert rho**2 == pytest.approx(observed,abs=1e-10)


def test_t3_exact_attenuation():
    za,h,r = ndtri(.05),.5625,1.7
    def calc(k):
        return gp.attenuated_tilt(za,h,za,[0.,k])
    k = 2*np.log(r)
    value,da,dk = calc(k)
    assert ndtr(value) == pytest.approx(.155028,abs=1e-6)
    assert da == pytest.approx(1/np.sqrt(1+r*r*h))
    assert dk>0 and abs(dk-(calc(k+1e-5)[0]-calc(k-1e-5)[0])/2e-5) < 1e-9


def test_t4_bounded_scores_plateau_and_surprise():
    for tau in [None,.25]:
        grid = gp.score_grid(tau)
        t,w = grid
        assert len(t)==15+int(tau is not None) and w.sum()==pytest.approx(1.)
        if tau is not None:
            assert t[-1]==tau and w[-1]==.5
        true,proxy = ndtr(t),ndtr(t+.4)
        loss = lambda f: w@(true*(1-f)**2+(1-true)*f**2)
        assert loss(proxy)-loss(true)==pytest.approx(w@(true-proxy)**2)
        assert loss(proxy)>loss(true)
    U = np.random.default_rng(100).random((10,3))
    m = gp.ConstraintModel(tau=3.65)
    raw = np.full((10,2),3.10)
    m.fit(U,np.full(10,2),raw.mean(1),np.zeros(10),raw)
    for y in [3.10]*13+[15.]:
        before = m.D
        assert -1<=m.prequential_score_step(U[1],y,1)<=0
        assert -1<=m.D-before<=1 and -1<=m.last_tail_increment<=1
        assert m.active_var==0
        m.update(U[1],y,1)
        for state in m.all_states:
            assert np.isfinite(np.linalg.cholesky(state.C)).all()
            assert np.isfinite(state.x).all()
        assert (m.predict()[2]>0).all()
        assert all(np.isfinite(v).all() for v in m.predict_chance())


def test_conditional_site_score_and_fisher():
    tau, za = .7, ndtri(.05)
    for h in [-1., gp.HIGH-.2]:
        x = np.array([-.1, h, .35, -.2])
        for y in [1.3, -.35]:
            def objective(x):
                mu, h, a, k = x
                eta = gp.link(h)
                z = (mu-tau)*np.exp(-eta/2)
                g = za+a+np.exp(k/2)*(z-za)
                s = 1 if y > tau else -1
                return -.5*(eta+(y-mu)**2*np.exp(-eta))+log_ndtr(s*g)-log_ndtr(s*z)
            diff = [(objective(x-2*d)-8*objective(x-d)+8*objective(x+d)-objective(x+2*d))
                    /.0012 for d in np.eye(4)*1e-4]
            np.testing.assert_allclose(gp.conditional_score(y, x[0], h, x[2:], tau, za),
                                       diff, atol=1e-9, rtol=0.)
        state = SimpleNamespace(tail=True, joint=True, theta=x[2:])
        J = gp.observation_info(state, x[:1], x[1:2], np.eye(4)[None], tau, za)[0][0]
        assert np.linalg.eigvalsh(J).min() >= -1e-12
        # Integrate u u' over the two sides independently of the Fisher implementation.
        sd = np.exp(gp.link(h)/2)
        z = (x[0]-tau)/sd
        g = za+x[2]+np.exp(x[3]/2)*(z-za)
        nodes, weights = np.polynomial.legendre.leggauss(48)
        second = np.zeros((4, 4))
        for l, r, sign in [(-11., -z, -1), (-z, 11., 1)]:
            for u, w in zip(nodes*(r-l)/2+(l+r)/2, weights*(r-l)/2):
                score = gp.conditional_score(x[0]+u*sd, x[0], h, x[2:], tau, za)
                density = np.exp(-u*u/2)/np.sqrt(2*np.pi)*ndtr(sign*g)/ndtr(sign*z)
                second += w*density*np.outer(score, score)
        np.testing.assert_allclose(J, second, atol=1e-11, rtol=1e-11)


def _sample_model(tau=1., **kwargs):
    rng = np.random.default_rng(101)
    U = rng.random((24, 4))
    raw = rng.normal(size=(24, 4))+U[:, :1]
    m = gp.ConstraintModel(tau=tau, **kwargs)
    data = U, np.full(24, 4), raw.mean(1), 4*raw.var(1), raw
    m.fit(*data)
    return m, data


def test_rare_admission_preserves_site_ranking():
    model, data = _sample_model(tau=0., use_tail_gp=False)
    sites = [0, 4]
    chance = model.predict_chance(data[0][sites])
    np.testing.assert_allclose(chance[0], [2.21425e-28, 3.77366e-20], rtol=1e-5, atol=0.)
    np.testing.assert_allclose(chance[1], [-10.98669, -9.11950], rtol=0., atol=1e-4)
    f = np.full((2, 2), .2)
    obs = f, np.zeros_like(f), np.ones_like(f), *chance[:-1]
    np.testing.assert_allclose(alloc.entry_scores(obs, 8)[0], [-287.51769, -210.85311],
                               rtol=0., atol=1e-4)
    plan = alloc.whole_block_plan(8, obs, None, [])
    assert sites[plan.index] == 4 and plan.static_block == 8


def test_admission_both_tails_and_deterministic_boundaries():
    model = gp.ConstraintModel(alpha=.5, use_tail_gp=False)
    model.unit = 1.
    model.active_state = SimpleNamespace(tail=False, joint=False, theta=None)
    h = np.zeros(6)
    mu = np.array([37., -37., np.sqrt(2e100), -np.sqrt(2e100), 1., -1.])
    V = np.zeros((6, 2, 2))
    V[:4, 0, 0] = 1.
    model._local = lambda U: (mu, h, V, None, None, None)
    pi, q = model.predict_chance()[:2]
    expected = model.za*np.exp(.5*gp.link(h[:4]))-mu[:4]
    np.testing.assert_allclose(q[:4], expected, rtol=1e-13)
    np.testing.assert_allclose(pi[:4], np.exp(log_ndtr(expected)), rtol=1e-12, atol=0.)
    np.testing.assert_array_equal(pi[4:], [0., 1.])
    np.testing.assert_array_equal(q[4:], [-np.inf, np.inf])
    for rho in (0., .5, 1.):
        np.testing.assert_array_equal(alloc.option_value(1., q[4:], rho), [0., 1.])


def test_atomic_rollback():
    m, data = _sample_model(tail_mode="always_tilt")
    state = m.active_state
    assert state.joint
    local = state.local(m._design(data[0][0]))
    old = deepcopy(state)
    gp.assimilate(state, local, 0, 1e7, m.threshold, m.za)
    assert state.needs_rebuild and state.inference_exception_count == 1
    for a, b in [(state, old), (state.site, old.site)]:
        for name, values in vars(b).items():
            if isinstance(values, np.ndarray):
                np.testing.assert_array_equal(getattr(a, name), values)


def test_fractional_site_mean_and_covariance(monkeypatch):
    m, data = _sample_model(tail_mode="always_tilt")
    assert m.active_state.joint
    # Conditioning can be resolved by a half-powered observation.
    V0 = np.diag([0.,1.5e12,1.,1.])[None]
    assert gp.site_power(V0,np.eye(4)[None],np.zeros(1))[0] == .5
    monkeypatch.setattr(gp, "site_power", lambda V,J,vc: np.full(len(V),.5))
    for i, y in [(0,1.01),(0,.99),(8,1.2)]:
        x = data[0][i]
        state = m.active_state
        mu,h,V = state.local(m._design(x))[:3]
        J = m.predict_chance(x)[3][0]
        prior = np.r_[mu,h,state.theta]
        u = gp.conditional_score((y-m.offset)/m.unit,mu[0],h[0],state.theta,m.threshold,m.za)
        post = np.linalg.solve(np.eye(4)+V[0]@J,V[0])
        m.prequential_score_step(x,y,i)
        m.update(x,y,i)
        a,b,W = state.local(m._design(x))[:3]
        np.testing.assert_allclose(W[0],post,rtol=0,atol=1e-12)
        np.testing.assert_allclose(np.r_[a,b,state.theta],prior+post@(.5*u),rtol=0,atol=1e-12)


def test_objective_variance_score_integrates_location_uncertainty():
    U = np.random.default_rng(102).random((16,4))
    m = gp.ResponseGP(use_heteroscedastic=False)
    m.fit(U[:-1], np.full(15,2), U[:-1,0], np.zeros(15))
    state = m.active_state
    u = U[-1]
    mu,h,V = state.local(m._design(u))[:3]
    # Standardize by the actual fitted predictive SD on this smooth surface.
    residual = 1.25*np.sqrt(V[0,0,0]+np.exp(gp.link(h.item())))
    raw_y = m.offset+m.unit*(mu.item()+residual)
    def likelihood(t):
        variance = V[0,0,0]+np.exp(gp.link(t))
        return -.5*(np.log(variance)+residual**2/variance)
    eps = 1e-5
    score = (likelihood(h.item()+eps)-likelihood(h.item()-eps))/(2*eps)
    J = gp.observation_info(state,mu,h,V,0.,0.)[0][0]
    sd2 = np.exp(gp.link(h.item()))
    assert J[1,1] == pytest.approx(.5*(gp.link_deriv(h.item())*sd2/(V[0,0,0]+sd2))**2)
    m.prequential_score_step(u,raw_y,15)
    m.update(u,raw_y,15)
    assert m.inference_exception_count == 0
    assert state.x[0]-h.item() == pytest.approx(state.C[0,0]*score, abs=1e-9)
    expected = np.linalg.solve(np.eye(2)+V[0]@J,V[0])
    np.testing.assert_allclose(m._local(u)[2][0],expected,rtol=0,atol=1e-12)


def _gaussian_constraint_fixture():
    rng = np.random.default_rng(102)
    U = rng.random((25,4))
    raw = (np.sin(6*U[:-1,:1]+4*U[:-1,2:3])
           + .003*np.exp(2*U[:-1,1:2])*rng.normal(size=(24,4)))
    m = gp.ConstraintModel(use_tail_gp=False)
    m.fit(U[:-1],np.full(24,4),raw.mean(1),4*raw.var(1))
    return m, U[-1]


def test_constraint_gaussian_states_marginal_score_and_covariance():
    m, u = _gaussian_constraint_fixture()
    # A fresh site with a 20-noise-SD innovation in the heteroscedastic state.
    mu,h = m.gauss_states[1].local(m._design(u))[:2]
    y = m.offset+m.unit*(mu.item()+20*np.exp(.5*gp.link(h.item())))
    m.prequential_score_step(u,y,24)
    m.update(u,y,24)
    assert m.inference_exception_count == 0
    for state,local in zip(m.gauss_states,m.before):
        mu,h,V = local[:3]
        assert not state.tail and V[0,0,1] == 0.
        sd2 = np.exp(gp.link(h.item()))
        total = V[0,0,0]+sd2
        fraction = sd2/total
        residual = (y-m.offset)/m.unit-mu.item()
        slope = gp.link_deriv(h.item())*fraction
        score = .5*slope*(residual**2/total-1)
        fisher = np.diag([1/sd2,.5*slope**2])
        J = gp.observation_info(state,mu,h,V,m.threshold,m.za)[0][0]
        np.testing.assert_allclose(J,fisher,rtol=1e-14,atol=0.)
        post = np.linalg.solve(np.eye(2)+V[0]@fisher,V[0])
        _,updated,W = state.local(m._design(u))[:3]
        assert abs(updated.item()-h.item()-post[1,1]*score) < 1e-12
        assert np.max(np.abs(W[0]-post)) < 1e-12


def test_cut_infeasible_moment():
    pi, mean, variance = .90825937, .8248098, .08992429
    lo, hi = .2, mean+variance/(mean-.2)
    p = np.array([lo, hi])
    w = np.array([hi-mean, mean-lo])/(hi-lo)
    assert w@(p-mean)**2 > pi*(1-pi)
    adjusted = gp.kl_project_cut_probs(w, p, pi)
    assert abs(w@adjusted-pi) < 1e-12
    projected, drift, bad, direct = gp.cut_moments(w[None], p[None], np.array([pi]))
    assert bad[0] and drift[0] == pytest.approx(mean-pi)
    assert projected[0] == pytest.approx(w@(adjusted-pi)**2, abs=1e-12)
    assert 0 <= projected[0] <= pi*(1-pi)
    target = w@np.maximum(4*(p-.75), 0)
    assert direct[0] == pytest.approx(target)
    raw = belief([[.2,.3]], [pi])
    cut = np.column_stack([np.full((1,8), .4), direct])
    gain = alloc.repeat_curves((*raw[:-1], cut), [0], 1)[0].item()
    assert gain == pytest.approx(.56*(target-4*(pi-.75)))
    # A downward drift can make direct utility negative. Preserve the loss.
    cut[0,-1] = .1
    loss = alloc.repeat_curves((*raw[:-1], cut), [0], 1)[0].item()
    assert loss == pytest.approx(.56*(.1-4*(pi-.75))) and loss < 0


def test_independent_experts_switch_and_diffuse_basis():
    m, data = _sample_model()
    U = data[0]
    assert not m.active_tail and m.active_state is m.gauss_states[0]
    assert len(m.gauss_states) == 2 and len(m.all_states) == 3
    assert not m.tilt_state.fallback
    for gaussian in m.gauss_states:
        assert not gaussian.tail and gaussian.site is not m.tilt_state.site
        assert not np.shares_memory(gaussian.C, m.tilt_state.C)
    y, i = 1.6, 1
    obs = (y-m.offset)/m.unit
    def loss(state, grid):
        local = state.local(m._design(U[i]))
        forecast = gp.predictive_cdf(state, local, grid, m.threshold, m.za)
        return gp.cdf_score(forecast, obs, grid)
    losses = [loss(s, m.grid) for s in [*m.gauss_states, m.tilt_state]]
    basis_loss = loss(m.gauss_states[0], m.basis_grid)
    old = [s.C.copy() for s in m.all_states]
    assert m.prequential_score_step(U[i], y, i) == pytest.approx(-basis_loss)
    assert m.D == pytest.approx(losses[0]-losses[1])
    assert m.D_tail == pytest.approx(losses[0]-losses[2])
    m.update(U[i], y, i)
    assert all(not np.array_equal(c, s.C) for c,s in zip(old,m.all_states))
    for sign in (1, -1):
        m.D, m.D_tail = -1., sign
        m.fit(*data)
        assert m.active_tail == (sign > 0)
        assert m.active_state is (m.tilt_state if sign > 0 else m.gauss_states[0])
    assert m.tail_switch_count == 2
    hom, _ = _sample_model(use_heteroscedastic=False)
    assert len(hom.gauss_states) == 1 and len(hom.all_states) == 2


def test_full_cdf_and_joint_event():
    za, tau = ndtri(.05), .4
    theta = np.array([.3, 2*np.log(1.7)])
    state = SimpleNamespace(tail=True, theta=theta)
    mu, h = np.array([-.1]), np.array([.2])
    sigma = np.exp(gp.link(h)/2)
    V = np.diag([.5625*sigma.item()**2, 0., 0., 0.])[None]
    pi, event = gp.chance_and_event_probability(mu, h, V, theta, tau, za)
    t = gp.attenuated_tilt((mu-tau)/sigma, .5625, za, theta)[0]
    np.testing.assert_allclose(event, ndtr(t), atol=1e-12, rtol=0)
    V[:] = 0.
    exact_pi, _ = gp.chance_and_event_probability(mu, h, V, theta, tau, za)
    assert exact_pi.item() == 0
    V = np.diag([.35, .3, .25, .2])[None]
    V[0,0,2] = V[0,2,0] = -.15
    grid = gp.score_grid(tau)
    local = mu,h,V
    forecast = gp.predictive_cdf(state, local, grid, tau, za)
    assert np.all(np.diff(forecast[np.argsort(grid[0])]) >= -1e-13)
    for t, cdf in zip(grid[0],forecast):
        assert gp.predict_cdf_at_value(state,local,t,tau,za) == pytest.approx(cdf, abs=1e-12)
    _, event = gp.chance_and_event_probability(mu,h,V,theta,tau,za)
    assert 1-forecast[-1] == pytest.approx(event.item(),abs=1e-12)
    V[0, 2:, :] = 0
    V[0, :, 2:] = 0
    plug = gp.predictive_cdf(state,local,grid,tau,za)
    assert np.linalg.norm(plug-forecast) > .001


def test_projection_and_anchor_reduction():
    p = worker._build_problem("HD-Spectral-30")
    m = gp.projection_lattice(p)
    assert m.shape == (128, 30)
    np.testing.assert_array_equal(m, gp.projection_lattice(p))
    def prefix(mode):
        cfg = opt.FHHetKGConfig(anchor_mode=mode)
        return opt._initial(p, cfg, np.random.default_rng(100), m)
    x, y = prefix("farthest"), prefix("opt_var")
    assert len(x) == len(y) == 42
    np.testing.assert_array_equal(x[:36],y[:36])
    assert len(np.unique(y[36:],axis=0)) == 6
    frames = []
    for basis in ("box", "spectral"):
        X = gp.transform_basis(p.normalize(x[:36]),basis)
        A = gp.linear((X-X.mean(0))/X.std(0))
        Z = (gp.transform_basis(m, basis)-X.mean(0))/X.std(0)
        assert np.linalg.matrix_rank(gp.linear(Z)) == 31
        D = gp.linear(Z)
        frames.append((A, D.T@D/len(D), np.eye(31)))
    chosen = []
    for row in y[36:]:
        # Direct precision inversions are independent of the rank-one design update.
        gains = np.zeros(36)
        for A, M, P in frames:
            gains += np.trace(M@np.linalg.inv(P))-np.trace(
                M@np.linalg.inv(P+.5*A[:,:,None]*A[:,None,:]),axis1=1,axis2=2)
        gains[chosen] = -np.inf
        i = gains.argmax()
        assert gains[i] > 0 and np.array_equal(x[i],row)
        chosen.append(i)
        for A, M, P in frames:
            P += .5*np.outer(A[i],A[i])


def _integrated_log_option(t, rho):
    """Shift the integration origin to the admission threshold and factor out phi(t)."""
    s, a = np.sqrt(1-rho*rho), ndtri(.75)
    value = quad(lambda u: np.exp(t*u-u*u/2)*(ndtr(a+rho*u/s)-.75),
                 0., np.inf, epsabs=1e-15)[0]
    return np.log(4*value)-t*t/2-.5*np.log(2*np.pi)


def test_positive_tail_and_marginal_option():
    np.testing.assert_array_equal(alloc._positive_part([-1., 1.], 0.), [0., 1.])
    assert np.isfinite(alloc._log_positive_part(-100., 1.))
    for rho, t in [(.4, -.9), (.1, -7.), (.55, -50.), (.99999, -4.1)]:
        s, a = np.sqrt(1-rho*rho), ndtri(.75)
        q = rho*t+s*a
        expected = _integrated_log_option(t, rho)
        assert abs(alloc.log_option_value(q,rho)-expected) < 1e-9
    q, r1 = ndtri(.65), .4
    for rb in (r1,.64,.89):
        cond = np.sqrt((rb*rb-r1*r1)/(1-r1*r1))
        def term(z):
            qp = (q+r1*z)/np.sqrt(1-r1*r1)
            return float(alloc.option_value(1.,qp,cond))*np.exp(-z*z/2)/np.sqrt(2*np.pi)
        pivot = (ndtri(.75)*np.sqrt(1-r1*r1)-q)/r1
        integrated = quad(term,-10,10,points=[pivot],epsabs=1e-10)[0]
        assert abs(integrated-alloc.option_value(1.,q,rb)) < 1e-9


def _integrated_log_excess(t):
    """Log E[(Z-t)+] for t>0, integrating at Z=t+u/t to remove the tiny density."""
    integral = quad(lambda u: u*np.exp(-u-.5*(u/t)**2), 0., np.inf, epsabs=1e-14,
                    epsrel=1e-13)[0]
    return -.5*t*t+np.log(integral/(np.sqrt(2*np.pi)*t*t))


def test_positive_tail_continuity_and_portfolio_order():
    z = np.array([-30.00001, -29.99999, np.nextafter(-25., -np.inf), -25., -25.+1e-12])
    logs = alloc._log_positive_part(z, 1.)
    assert np.all(np.diff(logs) > 0.)
    assert np.expm1(logs[-1]-logs[-3]) < 1e-10
    reference = [_integrated_log_excess(-t) for t in z]
    assert np.max(np.abs(np.expm1(logs-reference))) < 1e-10
    obs = belief([[1.3000001, .8], [1.2999999, .8]], [.6, .6])
    obs[1][:, 0], obs[2][:, 0] = .01, .99  # one-draw spread .01
    plan = alloc.whole_block_plan(1, obs, None, [])
    assert obs[0][plan.index, 0] == 1.2999999


def test_empty_physical_front_and_symmetric_execution():
    old = belief([[.7,.6]],[.65])
    new = belief([[.99,.99]],[.15])
    for mode in ["recourse", "commit"]:
        p = alloc.whole_block_plan(8, old, new, [], alloc_mode=mode)
        assert p.kind == "replicate" and p.F_static > .058
    k = np.array([[0.]*7+[1.,1.]])
    e = np.array([[0.]+[1e-6]*8])
    p = alloc.block_decision(k, e)
    assert p.kind == "replicate" and p.block == 7
    blocked = belief([[1.02,.8]], [.9])
    assert alloc._areas(blocked, [], np.array([1]))[0].item() == 0.
    blocked[1][0,0] = .04
    assert alloc._areas(blocked, [], np.array([1]))[0].item() == pytest.approx(.00152781,abs=1e-8)
    assert alloc.whole_block_plan(8, blocked, new, []).kind == "replicate"
    blocked[1][:] = 0.
    assert alloc.whole_block_plan(8, blocked, None, []).kind == "replicate"
    assert alloc.whole_block_plan(8, blocked, blocked, []).kind == "open"


def _integrated_rare_gain(b, f1=3., z=None):
    """Independent physical area and admission integrals for the .004 fixture."""
    v = .004
    variance = v*v/(v+1/b)
    gap, q, rho2 = f1-1., ndtri(.6), b/(b+1)
    if z is not None:
        s1 = v/np.sqrt(v+1.)
        variance -= s1**2
        gap += s1*z[0]
        q, rho2 = np.sqrt(2)*q+z[2], (b-1)/(b+1)
    sd = np.sqrt(variance)
    r, s = np.sqrt([rho2, 1.-rho2])
    edge = (s*ndtri(.75)-q)/r
    integral = quad(lambda x: (ndtr((q+r*x)/s)-.75)*np.exp(-.5*x*x),
                    edge, np.inf, epsabs=1e-14)[0]
    return _integrated_log_excess(gap/sd)+np.log(.2*sd*4*integral/np.sqrt(2*np.pi))


def test_rare_conditional_recourse_and_control_variate():
    rare = belief([[3., .8]], [.6])
    rare[1][0, 0] = .004
    plan = alloc.whole_block_plan(8, rare, belief([[1.1, .2]], [.999]), [])
    assert plan.kind == "replicate" and plan.static_block == 8
    assert plan.log_shift == pytest.approx(_integrated_rare_gain(8), abs=1e-8)
    job = plan.j_state
    draws = alloc._conditional_log(job, alloc._OBJECTIVE, alloc._NODES)
    assert draws.max()-plan.log_shift < -750
    G = np.r_[np.zeros(8), 1.]
    assert alloc.probe_value(job, G, plan.F_minus_j, plan.log_shift) == 1.
    for z in np.array([[0., 0., 0.], [-1., .3, -.5], [1.2, -.9, 2.]]):
        logs = alloc._conditional_log(job, z[None, :2], z[2:])[0]
        expected = [_integrated_rare_gain(b, z=z) for b in range(2, 9)]
        assert logs[0] == -np.inf
        np.testing.assert_allclose(logs[1:], expected, rtol=0., atol=1e-8)
        branch = alloc.resolve_probe_continuation(plan, z)
        assert branch.block == 8 and branch.released == 0
        assert branch.branch_lp_gap == branch.upper == branch.value == 0.
        np.testing.assert_array_equal(branch.gains, 0.)
        np.testing.assert_allclose([branch.log_shift, branch.log_value, branch.log_upper],
                                   expected[-1], rtol=0., atol=1e-8)


def test_rare_outside_option_survives_static_underflow():
    obs = belief([[3., .8], [3.0001, .8]], [.6, .6])
    obs[1][:, 0] = .004
    plan = alloc.whole_block_plan(8, obs, None, [])
    assert plan.index == 0 and plan.static_block == 8
    # After the neutral probe the rival's seven draws beat finishing the first job.
    rival = _integrated_rare_gain(7, f1=3.0001)
    assert _integrated_rare_gain(8, z=np.zeros(3)) < rival < plan.log_shift-750.
    branch = alloc.resolve_probe_continuation(plan, np.zeros(3))
    assert branch.block == 1 and branch.released == 7
    np.testing.assert_allclose([branch.log_value, branch.log_upper], rival, rtol=0., atol=1e-8)


def test_unshifted_gaussian_probe_preserves_rare_continuation():
    model, u = _gaussian_constraint_fixture()
    f = np.full((1, 2), .2)
    opening = f, np.zeros_like(f), np.ones_like(f), *model.predict_chance(u)[:-1]
    rare = belief([[3., .8]], [.6])
    rare[1][0, 0] = .004
    plan = alloc.whole_block_plan(8, rare, opening, [])
    assert plan.kind == "open" and plan.log_shift == 0.
    assert plan.F_static == pytest.approx(.2532811005, abs=1e-9)
    z = np.array([0., 0., -2.5])
    branch = alloc.resolve_probe_continuation(plan, z)
    assert branch.block == 8 and branch.released == 0

    # Condition on the first draw and integrate the remaining admission option.
    r1, r8 = plan.j_state.rho[[0, -1]]
    q = (plan.j_state.q+r1*z[2])/np.sqrt(1.-r1**2)
    r = np.sqrt((r8**2-r1**2)/(1.-r1**2))
    t = (q-np.sqrt(1.-r*r)*ndtri(.75))/r
    expected = np.log(.8**2)+_integrated_log_option(t, r)
    assert expected == pytest.approx(-811.787867, abs=1e-6)
    np.testing.assert_allclose([branch.log_shift, branch.log_value, branch.log_upper],
                               expected, rtol=0., atol=1e-8)
    assert branch.value == branch.upper == branch.branch_lp_gap == 0.
    np.testing.assert_array_equal(branch.gains, 0.)
    outside, rivals = plan.residual_logs
    np.testing.assert_allclose([outside[0], rivals[0, 7]], _integrated_rare_gain(7),
                               rtol=0., atol=1e-8)


def test_representable_outside_preserves_underflowed_rival():
    obs = belief([[3., .8], [.99, .99]], [.6, .15])
    obs[1][0, 0] = .004
    plan = alloc.whole_block_plan(8, obs, belief([[.2, .2]], [.6]), [])
    assert plan.kind == "open" and plan.log_shift == 0.
    assert plan.F_minus_j[7] > np.finfo(float).tiny and plan.rivals_G[0, 7] == 0.
    outside, rivals = plan.residual_logs
    np.testing.assert_allclose(np.exp(outside), plan.F_minus_j[7::-1], rtol=1e-13, atol=0.)
    np.testing.assert_allclose(rivals[0, 1:], [_integrated_rare_gain(b) for b in range(1, 8)],
                               rtol=0., atol=1e-8)


def test_zero_continuation_has_negative_infinite_logs():
    obs = belief([[.8, .2]], [.6])
    obs[1][0, 0], obs[2][0, 0] = .04, 0.
    plan = alloc.whole_block_plan(8, obs, None, [])
    # The first draw reveals an objective outside the box with no residual uncertainty.
    branch = alloc.resolve_probe_continuation(plan, [2., 0., 0.])
    assert branch.log_shift == 0. and branch.log_value == branch.log_upper == -np.inf
    assert branch.value == branch.upper == branch.branch_lp_gap == 0.
    np.testing.assert_array_equal(branch.gains, 0.)


def _lp(G):
    n, b = G.shape
    A = np.column_stack((-np.tile(np.arange(b),n), -np.repeat(np.eye(n),b,axis=0)))
    result = linprog(np.r_[b-1,np.ones(n)],A_ub=A,b_ub=-G.ravel(),method="highs")
    assert result.success
    return result.fun


def _brute(G, h):
    schedules = np.array([b for b in product(range(h+1),repeat=len(G)) if sum(b) <= h])
    return G[np.arange(len(G)),schedules].sum(1).max()


@pytest.mark.parametrize("h",range(1,6))
def test_portfolio_probe_exclusion_and_branch_lp(h):
    rng = np.random.default_rng(100)
    for _ in range(4):
        G = np.column_stack((np.zeros(4),rng.uniform(-.1,1.,(4,h))))
        F, blocks, minus, price, gap = alloc.portfolio(G,h)
        assert abs(F-_brute(G,h)) <= 1e-12 and blocks.sum() <= h
        assert abs(F-G[np.arange(4),blocks].sum()) <= 1e-12
        assert abs(F+gap-_lp(G)) <= 1e-12
        assert abs(h*price+(G-price*np.arange(h+1)).max(1).sum()-F-gap) <= 1e-12
        for j in range(4):
            for c in range(h+1):
                assert abs(minus[j,c]-_brute(np.delete(G,j,0),c)) < 1e-12
    old = belief([[.6,.4],[.4,.6]],[.7,.65])
    fresh = belief([[.85,.2],[.31,.66]],[.35,.6])
    fresh[1][:] = .03
    p = alloc.whole_block_plan(h,old,fresh,[])
    full = np.vstack([alloc.opening_curves(x, [], h)[0] for x in [fresh, old]])
    G = np.column_stack((np.zeros(4),full))
    F, blocks, minus, _, _ = alloc.portfolio(G,h)
    assert abs(p.F_static-F) < 1e-12 and p.Q_value >= p.F_static-1e-12
    assert p.omission_bound == pytest.approx(max(0., max(
        (minus[j,h-1]+G[j,h]-F for j in range(4) if not blocks[j]), default=0.)))
    masses = np.array([1,4,1])/6
    nodes = np.sqrt(3)*np.array([-1.,0.,1.])
    values = []
    for j in np.flatnonzero(blocks):
        x, k = (fresh,j) if j < 2 else (old,j-2)
        job = alloc.JobState(*(a[k] for a in x[:3]),x[4][k],
                             alloc._rho(x,np.arange(1,h+1))[k],0.,np.empty((0,2)))
        b0 = np.argmax(G[j,1:]+minus[j,h-1::-1])
        rivals = np.delete(G,j,0)
        outside = [_brute(rivals,c) for c in range(h)]
        Q = F
        for ix in product(range(3),repeat=3):
            z = nodes[list(ix)]
            g = alloc.conditional_gains(job,z)
            W = g+outside[::-1]
            Q += masses[list(ix)].prod()*(W.max()-W[b0])
        values.append(Q)
    assert abs(p.Q_value-max(values)) < 1e-12
    for z in [[-1.,.3,-.5], [1.2,-.9,2.]]:
        r = alloc.resolve_probe_continuation(p,z)
        g = alloc.conditional_gains(p.j_state,z)
        W = g+[_brute(p.rivals_G,c) for c in reversed(range(h))]
        assert r.block == W.argmax()+1 and r.block+r.released == h
        assert min(r.value, r.upper, r.branch_lp_gap, r.gains.min()) >= 0.
        np.testing.assert_allclose(r.gains, g, rtol=1e-12, atol=0.)
        assert abs(r.value-W.max()) < 1e-12
        dyn = np.vstack([g-g[0], p.rivals_G[:,:h]])
        assert abs(r.upper-g[0]-_lp(dyn)) < 1e-12
        assert abs(r.branch_lp_gap-r.upper+r.value) < 1e-12


def test_rare_control_variate_and_static_lp_counterexample():
    q = -.9159747417379732
    rho = .5*np.sqrt(np.arange(1,4)/3)
    s = alloc.JobState(np.zeros(2),np.zeros(2),np.ones(2),q,rho,0.,np.empty((0,2)))
    G = np.r_[0.,alloc.option_value(1.,q,rho)]
    assert alloc.probe_value(s,G,np.zeros(4)) >= G[-1] > .00024
    G = np.array([[0.,0.,0.,.5],[0.,0.,.4,.4]])
    F, _, minus, *_ = alloc.portfolio(G,3)
    adaptive = np.mean((np.array([[0.,0.,1.],[0.,0.,0.]])+minus[0,2::-1]).max(1))
    assert F == .5 and adaptive == .7
    assert alloc.lp_dual_bound(G,3) == pytest.approx(17/30)


def test_t10_dependent_coverage():
    f = np.array([[.1,.8],[.3,.6],[.5,.35],[.8,.15]])
    states = np.array([[1,1,1,1],[1,0,1,0],[0,1,0,1],[0,0,0,0]],bool)
    mass = np.array([.72,.1,.13,.05])
    p = mass@states
    joint = ((~states).T*mass)@(~states)
    bound = np.minimum.outer(1-p,1-p)
    assert np.all(joint<=bound+1e-15)
    result = alloc.select_two_cover_frontier(f,p,joint)
    robust = alloc.select_two_cover_frontier(f,p)
    subsets = [np.flatnonzero(bits) for bits in product((0,1),repeat=4)]
    def expected(ids):
        return sum(w*alloc.realized_utility(f[ids],s[ids]) for w,s in zip(mass,states))
    def strips(ids,bad):
        value = 0.
        for j,i in enumerate(ids):
            top = f[ids[j-1],1] if j else 1.
            right = f[ids[j+1],0] if j+1<len(ids) else 1.
            value += (right-f[i,0])*((top-f[i,1])*(p[i]-.75)/.25+
                                     (1-top)*(1-bad[ids[j-1],i]))
        return value
    for surface,score in [(joint,result.lower),(bound,robust.lower),(0*joint,result.upper)]:
        assert score==pytest.approx(max(strips(ids,surface) for ids in subsets))
    assert result.robust_opt==pytest.approx(robust.lower)
    assert expected(result.indices)==pytest.approx(max(map(expected,subsets)))
    assert robust.lower<=result.lower<=result.upper
    # A feasible independent law for which the two maximizing paths differ.
    f = np.array([[.544, .527], [.570, .486], [.696, .457], [.896, .450]])
    p = np.array([.998, .994, .848, .830])
    bound = np.minimum.outer(1-p,1-p)
    bad = np.outer(1-p,1-p)
    np.fill_diagonal(bad,1-p)
    result = alloc.select_two_cover_frontier(f,p,bad)
    assert result.robust_returned == pytest.approx(strips(result.indices,bound))
    assert result.robust_opt == pytest.approx(max(strips(ids,bound) for ids in subsets))
    assert result.upper >= result.robust_opt > result.robust_returned
    assert alloc.shortlist_cap(800)==48 and alloc.shortlist_cap(2305)==49


def test_t11_empirical_projection():
    means = np.array([[.3,.4],[.25,.65]])
    p = np.array([.1,.9])
    distances = []
    for n in (4,5,100000,10000000):
        f,prob = empirical_safeguard(np.ones((2,2)),p,means,np.full(2,n),[0,n//2],
                                     np.array([.1,.2]),.05)
        if n==4:
            np.testing.assert_array_equal(f,1.)
            np.testing.assert_array_equal(p,prob)
        distances.append(max(abs(f-means).max(),1-prob[0],prob[1]))
    assert distances[-1]<distances[-2]<.04 and distances[-1]<.005


def test_t5_link_and_sparse_log_variance():
    h = np.r_[np.linspace(-30,20,200),gp.LOW,gp.HIGH]
    assert gp.link(-1e6)==gp.LOW and gp.link(1e6)==gp.HIGH
    assert np.all((gp.LOW<=gp.link(h))&(gp.link(h)<=gp.HIGH+1e-14))
    np.testing.assert_allclose(gp.link_deriv(h),(gp.link(h+1e-5)-gp.link(h-1e-5))/2e-5,
                               atol=5e-10)
    rng = np.random.default_rng(100)
    U = rng.random((200,30))
    Z = gp.transform_basis(U,"spectral")
    b = np.zeros(30)
    b[[0,4,20]] = [1.4,-1.9,2.1]
    raw = Z[:,1,None]+rng.normal(size=(200,6))*np.exp(.5*Z@b)[:,None]
    m = gp.ResponseGP("spectral")
    m.steps,m.D = 12,1.
    m.fit(U,np.full(200,6),raw.mean(1),raw.var(1)*6)
    assert m.active_var==1 and m.ntrend == 3
    np.testing.assert_allclose(gp.linear(m.proj_Z).T@m.field(m.proj_Z),0.,atol=1e-10)
    test = rng.random((1000,30))
    errors = m.predict_log_var(test)[0]-gp.transform_basis(test,"spectral")@b
    assert np.sqrt(np.mean(errors**2))<=.35
    s = m.active_state
    P = np.linalg.inv(s.C)
    i = np.arange(1,m.ntrend+1)
    j = np.delete(np.arange(len(s.C)),i)
    schur = P[np.ix_(i,i)]-P[np.ix_(i,j)]@np.linalg.solve(P[np.ix_(j,j)],P[np.ix_(j,i)])
    np.testing.assert_allclose(m.trend_info_I_b,schur,atol=1e-10)
    assert m.trend_info_R_b > 0


def test_projected_kkt_and_single_warm_restart(monkeypatch):
    assert gp.projected_kkt(np.zeros(2), np.array([4.,-.1]), [(0.,None),(None,0.)]) == 0.
    starts = []
    def trial(fun, x, options, **kwargs):
        starts.append((float(x[0]), options["maxiter"], options["ftol"]))
        a = np.array([float(x[0])*.5])
        val, g = fun(a)
        return OptimizeResult(x=a, fun=val, jac=g, nit=1, status=0, message="ftol")
    monkeypatch.setattr(gp,"minimize",trial)
    def fun(x):
        return 2.+x@x, 2*x
    result = gp.stationary_fit(fun,np.array([1.]),8)
    assert starts == [(1.,8,1e-7),(.5,8,1e-9)]
    assert result.fun == 2.0625 and not result.phase["qualified"]
    assert result.phase["projected_gradient"] == .5
    result = gp.stationary_fit(fun,np.array([.0001]),8)
    assert len(starts) == 3 and result.phase["qualified"]


def test_kernel_amplitude_prior_and_gradient(monkeypatch):
    rng = np.random.default_rng(100)
    X = rng.random((16,4))-.5
    n = rng.integers(1,5,len(X))
    y = rng.normal(size=len(X))
    sse = rng.random(len(X))*(n-1)
    d = X.shape[1]
    center = .5*np.log(6/d)
    # Inspect the actual isotropic and ARD losses at fixed pivots.
    losses = []
    def capture(fun,start,budget,bounds,**kwargs):
        assert bounds[:2] == [(-5.5,4.),(-8.5,3.)]
        np.testing.assert_array_equal(start[:2],[-5.5,3.])
        losses.append(fun)
        return OptimizeResult(x=start,phase={"qualified": True})
    monkeypatch.setattr(gp,"stationary_fit",capture)
    start = np.r_[-12.,8.,np.full(d,center)]
    _,_,ids,_ = gp.fit_kernel(X,n,y,sse,start,0.,True)

    def reference(p):
        lengths = np.broadcast_to(p[3:],(d,))
        _,_,B,rem = gp.mean_features(X,np.r_[p[:2],lengths],ids)
        ell = gp.reml(B,rem,gp.link(p[2]),n,y,sse)[0]
        return (-ell + np.sum((lengths-center)**2)/8
                + p[0]**2/18 + (p[1]+2.5)**2/24.5)

    iso,ard = losses
    for loss,p in [(iso,np.array([-.6,-1.7,.2,-.3])),
                   (ard,np.array([-.6,-1.7,.2,-.3,.4,.1,-.5]))]:
        value,gradient = loss(p)
        assert abs(value-reference(p)) < 1e-12
        eps = 1e-5
        fd = [(reference(p+v)-reference(p-v))/(2*eps) for v in eps*np.eye(len(p))]
        assert np.max(np.abs(gradient-fd)) < 1e-8


def test_kernel_recovers_from_collapsed_amplitudes_on_standardized_noise():
    rng = np.random.default_rng(101)
    X = rng.random((32,24))
    X -= X.mean(0)
    raw = rng.normal(size=(32,2))
    raw = (raw-raw.mean())/raw.std()
    start = np.r_[-12.,-12.,np.full(24,np.log(.5))]
    params,_,_,info = gp.fit_kernel(X,np.full(32,2.),raw.mean(1),2*raw.var(1),start,0.,True)
    assert info["qualified"]
    assert np.all(params[:2] > [-5.5,-8.5])


def test_exact_pivots_jitter_and_qualified_restore(monkeypatch):
    rng = np.random.default_rng(102)
    U = rng.random((110,4))
    y = np.sin(3*U[:,0])
    m = gp.ResponseGP(use_heteroscedastic=False)
    calls = []
    original = gp.mean_features
    def capture(X,params,ids=None,**kw):
        result = original(X,params,ids,**kw)
        calls.append(result[0].copy())
        return result
    monkeypatch.setattr(gp, "mean_features", capture)
    m.fit(U,np.full(len(y),2),y,np.full(len(y),.01))
    assert len(calls)>2 and all(np.array_equal(ids,m.pivot_ids) for ids in calls)
    X = U-m.center
    _, L, B, d, *_ = original(X,m.params,m.pivot_ids,derivatives=True)
    for a,b in [(L,m.L),(B,m.B[:len(y)]),(d,m.d[:len(y)])]:
        np.testing.assert_array_equal(a,b)
    np.testing.assert_allclose(L@L.T,gp.kernel(m.Z,m.Z,m.params)+np.eye(len(L))*1e-11,
                               rtol=1e-12,atol=1e-13)
    last = m.last_qualified_params.copy()
    last_level = m.gauss_states[0].scale.coef.copy()
    solve = gp.stationary_fit
    def failed(fun,start,budget,*args,**kw):
        fit = solve(fun,start,budget,*args,**kw)
        if budget == 55 or len(start) == 1:
            fit.phase["qualified"] = False
            fit.x[:] = -1.
        return fit
    monkeypatch.setattr(gp, "stationary_fit", failed)
    m.fit(U[:-1],np.full(len(y)-1,2),y[:-1],np.full(len(y)-1,.01))
    np.testing.assert_array_equal(m.params,last)
    np.testing.assert_array_equal(m.gauss_states[0].scale.coef,last_level)
    assert len(m.predict()[0]) == 109 and m.ard_history[-1]["degraded"]
    assert m.fit_nonconverged_count > 0


def test_reml_singletons_and_rank_update():
    rng = np.random.default_rng(100)
    B = gp.linear(rng.normal(size=(14,5)))
    rem = rng.uniform(.01,.15,14)
    n = rng.integers(1,4,size=14)
    n[:5] = 1
    y,eta = rng.normal(size=(2,14))
    sse = rng.chisquare(1,14)*(n-1)
    obj,score,*_ = gp.reml(B,rem,eta,n,y,sse)
    def dense(e):
        C = B[:,1:]@B[:,1:].T+np.diag(rem+np.exp(e)/n)
        W = np.linalg.inv(C)
        P = W-np.outer(W.sum(1),W.sum(1))/W.sum()
        return -.5*(np.linalg.slogdet(C)[1]+np.log(W.sum())+y@P@y+
                    np.log(n).sum()+(n-1)@e+sse@np.exp(-e))
    assert obj==pytest.approx(dense(eta))
    diff = [(dense(eta+row)-dense(eta-row))/2e-5 for row in 1e-5*np.eye(len(n))]
    np.testing.assert_allclose(score,diff,atol=1e-8)
    p = n*np.exp(-eta)
    sites = gp.Sites(B,rem,p,p*y)
    trial = sites.trial(1,2.,-.4,None)
    sites.coef,sites.slope,sites.cross[1],sites.p[1],sites.h[1],sites.L = trial
    rebuilt = gp.Sites(B,rem,sites.p,sites.h)
    np.testing.assert_allclose(sites.coef,rebuilt.coef,atol=1e-12)
    np.testing.assert_allclose(sites.L,rebuilt.L,atol=1e-12)


def test_small_lattice_exhaustion():
    p = SimpleNamespace(dim=2,x_lower=np.zeros(2,int),x_upper=np.ones(2,int))
    model = SimpleNamespace(basis="box",phi=np.ones(2))
    seen = {np.array(x,int).tobytes() for x in [(0,0),(1,1)]}
    for n in [2,0]:
        pool, source = opt._pool(p,opt.FHHetKGConfig(),[model],np.array([[0,0]]),
                                 np.eye(2),seen,np.random.default_rng(100))
        assert len(pool) == len(source) == n
    assert len(seen) == 4


@pytest.mark.parametrize("method", worker.FH_HETKG_V6_VARIANTS)
def test_live_arms_and_accounting(method):
    budget = 60
    r = worker.run_single_experiment("Het-RZDT2",budget,method,100,record_trace=True)
    json.dumps(r,allow_nan=False)
    extra = r["extra"]
    assert r["total_evals"] == budget == r["n_unique_designs"]+r["n_replications"]
    jobs = extra["per_decision"]
    assert r["committed_block_hist"] == r["delivered_block_hist"]
    assert sum(b*c for b,c in r["delivered_block_hist"].items())+r["n_audits"] == budget-extra["n_init"]
    assert r["released_capacity_total"] == sum(j["reserved"]-j["committed"] for j in jobs)
    actions = extra["decision_trace"]
    assert [v["step"] for j in actions for v in j["draws"]] == list(range(extra["n_init"]+1,budget+1))
    for j in actions:
        assert j["committed_block"] == j["delivered_block"] == len(j["draws"])
        assert not any(draw["rebuild"] for draw in j["draws"][:-1])
    if method.endswith("Unrep"):
        assert r["n_replications"] == 0
    if method.endswith("FixedStage"):
        assert all((j["kind"]=="open") == (j["step"]<=54) for j in jobs)
    if method.endswith("Commit"):
        assert all(j["reserved"]==j["committed"] and j["z_obs"] is None for j in jobs)
    if method.endswith("Gauss"):
        assert r["prequential_D_tail"] == 0 and not r["active_tail_final"]
    if method.endswith("Hom"):
        assert r["tau_eta3"] == 0 and r["prequential_D_var3"] == 0
    if method == "FH-HetKG":
        assert any(j["z_obs"] and j["released"]>0 for j in jobs)
    item = dict(problem=r["problem"],budget=budget,method=method,seed=100,idx=0)
    binding = worker.shard_binding([item],worker.V6_SOURCE_SHA256)
    r["_manifest_idx"] = 0
    worker.validate_v6_record(r,item,binding)
    for key,wrong in [("v6_source_sha256","stale"),("config",{}),("total_evals",59),
                      ("two_cover_gap_frechet",-1.),("u_beta_certified",-123.)]:
        with pytest.raises(ValueError):
            worker.validate_v6_record(dict(r,**{key:wrong}),item,binding)
    jobs[0]["delivered"] += 1
    with pytest.raises(ValueError):
        worker.validate_accounting(r)


def test_lock_scores_only_first_visits(monkeypatch):
    cfg = opt.FHHetKGConfig(total_budget=84,n_candidates=20,record_trace=True)
    observations = []
    def record(original):
        def step(self, u, y, i):
            result = original(self, u, y, i)
            observations.append((self.basis,i==self.m,result))
            return result
        return step
    monkeypatch.setattr(gp.ResponseGP,"prequential_score_step",record(gp.ResponseGP.prequential_score_step))
    m = opt.FHHetKGOptimizer(worker._build_problem("Homo-Null-20"), cfg).run(100)
    lock = min(84//3,m.n_init_evals+2*len(np.unique(opt._initial(
        worker._build_problem("Homo-Null-20"), cfg, np.random.default_rng(100)),axis=0)))
    assert lock == m.extra["basis_lock_step"]
    prefix = observations[:6*(lock-m.n_init_evals)]
    assert len(prefix) and len(prefix)%6 == 0
    assert m.extra["basis_new_sites_count"] == sum(new for _,new,_ in prefix)//6
    delta = sum(score*(1 if b=="spectral" else -1) for b,new,score in prefix if new)/3
    assert m.basis_delta_pred == pytest.approx(delta)
    assert m.basis_locked == ("spectral" if delta>0 else "box")
    assert all(j["step"]>lock or j["step"]+j["reserved"]<=lock+1 for j in m.extra["per_decision"])


def test_rebuild_follows_rollback_after_job(monkeypatch):
    original = gp.assimilate
    rejected = []
    def fail_once(state, local, i, y, tau, za):
        if not rejected and state.joint:
            rejected.append(i)
            y = 1e8
        return original(state,local,i,y,tau,za)
    monkeypatch.setattr(gp, "assimilate", fail_once)
    cfg = opt.FHHetKGConfig(total_budget=48,n_candidates=24,record_trace=True)
    r = opt.FHHetKGOptimizer(worker._build_problem("Het-RZDT2"),cfg).run(100)
    assert rejected and r.extra["inference_exception_count"] >= 1
    first = r.extra["decision_trace"][0]
    assert first["draws"][-1]["rebuild"]
    assert all(not draw["rebuild"] for draw in first["draws"][:-1])
    assert r.total_evals == 48


def test_first_eligible_step_censoring():
    key = ("Microgrid-BESS-24", 300, analysis.FH)
    runs = [dict(problem=key[0], budget=key[1], method=key[2], seed=seed,
                 hv=.5, cvr=0., u_beta=.5, first_eligible_step=step)
            for seed, step in enumerate([100, 200, None, 300, None], 100)]
    row = analysis._summarize(runs)[0][key]
    assert row["first_eligible_step_mean"] == 240.4
    assert row["first_eligible_step_uncensored_mean"] == 200.
    for run in runs:
        run["first_eligible_step"] = None
    row = analysis._summarize(runs)[0][key]
    assert row["first_eligible_step_mean"] == 301.
    assert row["first_eligible_step_uncensored_mean"] is None
    for run in runs:
        del run["first_eligible_step"]
    row = analysis._summarize(runs)[0][key]
    assert row["first_eligible_step_mean"] is row["first_eligible_step_uncensored_mean"] is None


def test_optimizer_rejects_off_panel_seeds_before_rng(monkeypatch):
    prob = worker._build_problem("Het-RZDT2")
    optimizer = opt.FHHetKGOptimizer(prob, opt.FHHetKGConfig(total_budget=60))
    def forbidden(*args, **kwargs):
        pytest.fail("Off-panel seed reached the RNG or simulator")
    monkeypatch.setattr(np.random, "SeedSequence", forbidden)
    monkeypatch.setattr(prob, "simulate", forbidden)
    for seed in (99, 105, True, 100., np.int64(99), *range(300, 320)):
        with pytest.raises(ValueError, match="Only development seeds 100 through 104 are allowed"):
            optimizer.run(seed)


def test_dev_only_and_shard_coverage():
    assert worker.DEV_SEEDS == opt.DEV_SEEDS == range(100,105)
    for seed in [99,105,*range(300,320)]:
        with pytest.raises(ValueError):
            worker.run_single_experiment("Het-RZDT2",60,"FH-HetKG",seed)
        with pytest.raises(ValueError):
            worker.shard_binding([dict(seed=seed)],worker.V6_SOURCE_SHA256)
    assert len(worker.FH_HETKG_V6_VARIANTS) == 9
    for method,flags in worker.FH_HETKG_V6_VARIANTS.items():
        assert len(flags) == int(method!="FH-HetKG")
    items = build.build_items()
    assert len(items) == len({i["item_key"] for i in items}) == 705
    assert {i["seed"] for i in items} == set(worker.DEV_SEEDS)
    tasks = build._shard_lpt(items)
    assert len(tasks) == 45 and all(t["allowed_nodes"]==build.SLURM_NODES for t in tasks)
    def covered(t):
        tokens = t["cmd"].split()
        return range(*(int(tokens[tokens.index(k)+1]) for k in ("--start","--end")))
    assert [k for task in tasks for k in covered(task)] == list(range(705))
    assert [i["item_key"] for i in items if i["item_key"]==build.CANARY_KEY] == [build.CANARY_KEY]
