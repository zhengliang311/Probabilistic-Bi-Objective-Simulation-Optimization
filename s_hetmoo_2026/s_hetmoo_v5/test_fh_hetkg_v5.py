"""Numerical, decision, execution and development-manifest invariants."""
import hashlib
import json
import sys
import tarfile
from itertools import product
from pathlib import Path

import numpy as np
import pytest
from scipy.special import ndtr, ndtri
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from s_hetmoo_v5 import allocation_v5 as alloc, surrogate_v5 as gp, runner_v5 as worker
from s_hetmoo_v5.optimizer_v5 import empirical_safeguard
from cluster.fh_hetkg_v5_dev_20261227 import build_v5_dev_pilot as build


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


@pytest.mark.parametrize("tilt",[False,True])
def test_t2_credited_vs_delivered(tilt):
    rng = np.random.default_rng(100)
    U = rng.random((20,4))
    raw = rng.normal(size=(19,4))+U[:19,:1]
    m = gp.ConstraintModel(tau=1.5,use_tail_gp=tilt)
    m.fit(U[:19],np.full(19,4),raw.mean(1),4*raw.var(1),raw)
    assert m.active==0 and m.states[0].C[0,0]>0
    if tilt:
        history = m.states[0].history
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
        np.testing.assert_allclose(W,exact,atol=1e-11,rtol=1e-9)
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
    assert dk>0 and dk==pytest.approx((calc(k+1e-5)[0]-calc(k-1e-5)[0])/2e-5,abs=1e-9)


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
        assert m.active==0
        m.update(U[1],y,1)
        for state in m.states:
            assert np.isfinite(np.linalg.cholesky(state.C)).all()
            assert np.isfinite(state.x).all()
        assert (m.predict()[2]>0).all()
        assert all(np.isfinite(v).all() for v in m.predict_chance())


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
    assert m.active==1
    np.testing.assert_allclose(gp.linear(m.init).T@m.field(m.init),0.,atol=1e-10)
    test = rng.random((1000,30))
    errors = m.predict_log_var(test)[0]-gp.transform_basis(test,"spectral")@b
    assert np.sqrt(np.mean(errors**2))<=.35


def test_t6_dense_endpoint():
    assert np.array_equal(alloc.block_grid(127),np.arange(9))
    b = np.arange(128)
    repeat = alloc.option_value(1.,ndtri(.75),np.sqrt(b/(b+50.)))
    assert repeat[-1]-repeat[-2] < .02 < repeat[-1]-repeat[64]
    plan = alloc.block_decision(repeat[None,:],np.where(b>0,.02,0.)[None,:])
    assert (plan.kind,plan.block)==("open",1)


def test_t7_integer_portfolio_and_lp():
    G = np.array([[0.,.03,.12,.15,.18],[0.,.08,.10,.13,.16],[0.,.01,.05,.16,.17]])
    h = 4
    rng = np.random.default_rng(100)
    for curves in [G,*(np.column_stack((np.zeros(4),rng.random((4,h)))) for _ in range(8))]:
        n = len(curves)
        schedules = np.array([b for b in product(range(h+1),repeat=n) if sum(b)<=h])
        values = curves[np.arange(n),schedules].sum(1)
        best,blocks,losses,price,gap = alloc.portfolio(curves,h)
        assert best==pytest.approx(values.max()) and sum(blocks)<=h
        assert curves[np.arange(n),blocks].sum()==pytest.approx(best)
        for j in range(n):
            assert losses[j]==pytest.approx(best-values[schedules[:,j]==0].max())
        slopes = [0.]+[(row[j]-row[i])/(j-i) for row in curves for j in range(h+1) for i in range(j)]
        def dual(x):
            return h*x+(curves-x*np.arange(h+1)).max(1).sum()
        assert dual(price)==pytest.approx(min(dual(x) for x in slopes if x>=0))
        assert gap==pytest.approx(dual(price)-best) and 0<=gap<=np.ptp(curves,axis=1).max()
        if curves is G:
            assert best==pytest.approx(.24) and gap==pytest.approx(.04/3)
            assert np.count_nonzero(blocks)==2


def test_t8_contingent_revelation():
    tree = [np.zeros((1,1)),np.zeros((1,2)),np.array([[1.,1.,0.,0.]])]
    rate = alloc.stopping_index(tree,np.array([.5,.5]))
    assert rate.item()==pytest.approx(1/3,abs=1e-6)
    assert rate.item()>tree[-1].mean()/2==.25


def test_t9_empty_physical_front():
    existing = belief([[.1,.1],[1.3,.1]],[.73,.99],1.,3.)
    new = belief([[1.2,.1],[1.1,.1]],[.99,.99],1.,3.)
    plan = alloc.whole_block_plan(8,existing,new,[])
    assert (plan.kind,plan.index,plan.block,plan.value)==("open",1,1,0.)
    plan = alloc.whole_block_plan(8,existing,new,[],alloc_mode="stopping")
    assert (plan.kind,plan.index,plan.block)==("replicate",0,1) and plan.value>0
    for rate in [.2,.4]:
        assert alloc.stopping_decision([rate,.9],[.4],[True,False]).kind=="open"
    assert alloc.stopping_decision([.41,.9],[.4],[True,False]).kind=="replicate"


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
    assert result.lower_frechet==pytest.approx(robust.lower)
    assert expected(result.indices)==pytest.approx(max(map(expected,subsets)))
    assert robust.lower<=result.lower<=result.upper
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


@pytest.mark.parametrize("method",worker.FH_HETKG_V5_VARIANTS)
def test_t12_live_arms(method):
    r = worker.run_single_experiment("Het-RZDT2",120,method,100,record_trace=True)
    json.dumps(r,allow_nan=False)
    extra = r["extra"]
    assert r["total_evals"]==120 and r["n_unique_designs"]+r["n_replications"]==120
    assert r["planned_block_hist"]==r["delivered_block_hist"]
    assert sum(b*n for b,n in r["delivered_block_hist"].items())+r["n_audits"]+extra["n_init"]==120
    decisions = extra["decision_trace"]
    assert [v["step"] for j in decisions for v in j["draws"]]==list(range(extra["n_init"]+1,121))
    for j in decisions:
        assert j["planned_block"]==j["delivered_block"]==len(j["draws"])
        assert j["delivered_block"]<=8
        if method.endswith(("Stop","Myopic","Unrep")):
            assert j["delivered_block"]==1
        if j["action"]=="audit":
            assert j["step"]-extra["n_init"] in {25,36,49,64,81,100}
        if method=="FH-HetKG" and j["no_eligible_in_box"] and j["action"]!="audit":
            assert j["action"]=="open" and j["planned_block"]==1
    if method.endswith("Unrep"):
        assert r["n_replications"]==0 and extra["n_seq_rep"]==0
    if method.endswith("FixedStage"):
        assert extra["n_init"]==round(.17*120)
        assert all(j["action"]!="replicate" for j in decisions if j["step"]<=108)
        assert all(j["action"] in ("replicate","audit") for j in decisions if j["step"]>108)
    if method.endswith("Gauss"):
        assert r["prequential_D_tail"]==0
    if method.endswith("Hom"):
        assert r["tau_eta3"]==0 and r["prequential_D_var3"]==0
    item = dict(problem=r["problem"],budget=120,method=method,seed=100,idx=0)
    binding = worker.shard_binding([item],worker.V5_SOURCE_SHA256)
    r["_manifest_idx"] = 0
    worker.validate_v5_record(r,item,binding)
    for key,wrong in [("v5_source_sha256","stale"),("config",{}),("total_evals",119)]:
        with pytest.raises(ValueError):
            worker.validate_v5_record(dict(r,**{key:wrong}),item,binding)


def test_t12_bundle_and_lease_map():
    assert len(worker.FH_HETKG_V5_VARIANTS)==9
    for method,flags in worker.FH_HETKG_V5_VARIANTS.items():
        assert len(flags)==int(method!="FH-HetKG")
    build.main()
    panel = json.loads(build.MANIFEST.read_text(encoding="utf-8"))
    items = panel["items"]
    assert len(items)==len({i["item_key"] for i in items})==705
    assert {i["seed"] for i in items}==set(range(100,105))
    assert {i["method"] for i in items}==set(worker.FH_HETKG_V5_VARIANTS)
    assert all(i["idx"]==k for k,i in enumerate(items))
    def tasks(name):
        return [json.loads(line) for line in (build.OUT_DIR/name).read_text(encoding="utf8").splitlines()]
    shards = tasks("dev_panel_45_tasks.jsonl")
    assert len(shards)==45
    assert all(t["allowed_nodes"]==[f"slurm_node{i:03d}" for i in range(1,7)] for t in shards)
    def covered(t):
        tokens = t["cmd"].split()
        return range(*(int(tokens[tokens.index(k)+1]) for k in ("--start","--end")))
    assert [k for task in shards for k in covered(task)]==list(range(705))
    canary, = tasks("dev_canary_1_task.jsonl")
    idx, = covered(canary)
    assert canary["allowed_nodes"]==["slurm_node001"]
    assert items[idx]["item_key"]=="Microgrid-BESS-24|B300|FH-HetKG|s100"
    hashes = json.loads(build.SOURCE_MANIFEST.read_text(encoding="utf8"))
    assert panel["v5_source_sha256"]==worker.V5_SOURCE_SHA256==worker.v5_source_sha256(hashes)
    with tarfile.open(build.OUT_DIR/"source_bundle_fh_hetkg_v5_dev.tar.gz") as archive:
        for key,digest in hashes.items():
            if key!="v5_source_sha256":
                assert hashlib.sha256(archive.extractfile(key).read()).hexdigest()==digest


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
    sites.update(1,2.,-.4)
    rebuilt = gp.Sites(B,rem,sites.p,sites.h)
    np.testing.assert_allclose(sites.coef,rebuilt.coef,atol=1e-12)
    np.testing.assert_allclose(sites.L,rebuilt.L,atol=1e-12)


def test_cdf_monotone_and_gaussian_nesting():
    from types import SimpleNamespace
    grid = gp.score_grid(0.)
    local = (np.array([0.]),np.array([-6.]),np.diag([1.,.2,.2,.2])[None])
    state = SimpleNamespace(tail=True,theta=np.array([.5,.5]))
    gaussian,tilted = gp.predictive_cdf(state,local,grid,0.,ndtri(.05))
    for distribution in [gaussian,tilted]:
        assert (np.diff(distribution[np.argsort(grid[0])])>=-1e-14).all()
        assert (distribution>=0.).all() and (distribution<=1.).all()
    state.theta[:] = 0.
    base,nested = gp.predictive_cdf(state,local,grid,0.,ndtri(.05))
    np.testing.assert_allclose(base,nested,atol=1e-14)


def test_cut_matches_common_outcome_filter():
    from copy import deepcopy
    from scipy.special import owens_t
    rng = np.random.default_rng(100)
    u = rng.random((16,3))
    y = rng.normal(size=(16,3))
    model = gp.ConstraintModel(tau=1.,tail_mode="cut_tilt")
    model.fit(u,np.full(16,3),y.mean(1),y.var(1)*3,y)
    pi,q,V,J,_,_,rhos,_ = model.predict_chance(u[0])
    mu,h,_ = model._local(u[0])[:3]
    sd = np.exp(.5*gp.link(h[0]))
    spread = np.sqrt(sd**2+V[0,0,0])
    t = gp.attenuated_tilt((mu[0]-model.threshold)/sd,V[0,0,0]/sd**2,model.za,model.theta)[0]
    probs,weights = [],[]
    for sign in (-1,1):
        for node,mass in zip(gp.GH,gp.GW):
            c = ndtr(sign*(mu[0]-model.threshold)/spread)
            obs = mu[0]-sign*spread*ndtri(c*ndtr(node))
            trial = deepcopy(model)
            value = trial.offset+trial.unit*obs
            trial.prequential_score_step(u[0],value,0)
            trial.update(u[0],value,0)
            probs.append(trial.predict_chance(u[0])[0][0])
            weights.append(mass*ndtr(sign*t))
    c = rhos[0,0]**2
    implied = pi*(1-pi)-2*owens_t(q,np.sqrt((1-c)/(1+c)))
    actual = np.average((np.array(probs)-np.average(probs,weights=weights))**2,weights=weights)
    assert actual>0 and actual==pytest.approx(implied.item(),abs=1e-6)
