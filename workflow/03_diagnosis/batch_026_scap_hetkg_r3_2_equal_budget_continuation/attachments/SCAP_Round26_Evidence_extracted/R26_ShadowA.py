"""Exact playback of the ten Part 2 logs followed by off-policy pricing. No simulated observations."""
from R26_Part2 import P, np, OUT, dump, json, gzip, ProcessPoolExecutor, as_completed, deepcopy
import R26_PathA as proto
from copy import copy
def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))
def replay(c,s):
    assert c in (1,5) and s in range(100,105)
    log=read(OUT/f'trace_{c}_{s}.json.gz')
    samples=iter((t['x'],y) for t in log['actions'] for y in t['y'])
    if c==1:prob,det=P.B.build_synthetic_suite()['Het-RZDT2'],None
    else:
        factory,det,_=P.B.BANKS[c]
        prob=factory()
    box=P.runner.BlackBoxProblem(prob,det)
    def simulate(x,rng):
        point,y=next(samples)
        assert point==x.tolist()
        return np.asarray(y)
    box.simulate=simulate
    original=P.configure(P.ARM)
    frames=[]
    live=original['Policy'].choose.__globals__['Plan']
    old=live.compare
    def capture(self,plan,rng,inc,X,H):
        frames.append((self,plan,deepcopy(rng),X.copy(),H))
        return old(self,plan,rng,inc,X,H)
    live.compare=capture
    out=original['optimize'](box,300,'SCAP-C',s)
    assert next(samples,None) is None
    assert [(t['x'],t['cost']) for t in log['actions']]==[(t['x'],t['cost']) for t in out['actions']]
    assert np.array_equal(out['report_inputs'][-1][1],log['p'])
    # No policy action can use the shadow comparisons below. Playback has ended.
    aq=proto.config(P.ARM)['Policy'].choose.__globals__
    trial=aq['Plan']
    child=np.random.default_rng([s,1]).spawn(1)[0]
    result=[]
    for q,(frozen,plan,rng,X,H) in zip(log['steps'],frames,strict=True):
        m=len(X)
        assert q['X']==X.tolist() and q['H']==H
        t=object.__new__(trial)
        t.__dict__.update(frozen.__dict__)
        p=np.array(q['p'])
        info,t.slope,i,t.prize=aq['revelation'](t.f,p,t.paid,X)
        assert t.label==i and abs((p-.75)@t.slope-t.base)<1.e-11
        rec=[]
        def capture_price(seq,nc):
            assert sum(1+h//m for h in seq)==H
            value=trial.kg(t,seq,nc)
            assert min(value)>=-1.e-10
            rec.append((int(seq[0]),tuple(np.bincount(seq,minlength=2*m)),int(np.sum(~t.paid[np.unique(np.array(seq)%m)])),float(value.mean())))
            return value
        t.kg=capture_price
        choice,prices=t.compare(plan,child,X,H)
        bycount={}
        for h,ct,nfresh,price in rec:
            if ct in bycount:assert price==bycount[ct]
            bycount[ct]=price
        # A matched control variate check on exactly the original short-menu draws.
        z=rng.standard_normal((32,m))
        normals=np.vstack([z,-z])
        adj=[]
        for h in q['menu']:
            k=min(2,H//(1+h//m))
            v=trial.kg(t,[h]*k,normals)
            assert min(v)>=-1.e-10
            adj.append(float(v.mean())/(k*(1+h//m)))
        def leader(scores):
            return plan[0] if max(scores)<1.e-12 else q['menu'][np.argmax(scores)]
        assert leader(q['kg'])==q['short']
        dep=None if i is None or H<2 else t.depth(i,H)
        b=None if dep is None else m+i
        winner=next(tup for tup in rec if tup[3]>=max(prices)-1.e-12)
        assert choice==winner[0]
        result.append(dict(t=q['t'],H=H,menu_size=len(prices),unique_counts=len(bycount),
           same_best_count_other_first=any(ct==winner[1] and h!=choice for h,ct,_,_ in rec),
           alternative=choice,paid=bool(t.paid[choice%m]),distinct_fresh=winner[2],min_score=min(prices),max_score=max(prices),
           greedy=plan[0],greedy_paid=bool(t.paid[plan[0]%m]),b=b,depth=dep,original=q['chosen'],
           short=q['short'],short_paid=bool(t.paid[q['short']%m]),short_centered=leader(adj),
           centered_paid=bool(t.paid[leader(adj)%m]),centered_kg=adj,
           candidate_scores=[dict(h=h,price=pr,fresh=nf) for h,_,nf,pr in rec]))
    dump(OUT/f'path_a_{c}_{s}.json.gz',result)
    return c,s,len(result),sum(x['paid'] for x in result)
if __name__=='__main__':
    a=proto.check()
    assert a['total']<=1100
    dump(OUT/'prototype.json',a)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for j in as_completed([pool.submit(replay,c,s) for c in (1,5) for s in range(100,105)]):
            print(j.result(),flush=True)
