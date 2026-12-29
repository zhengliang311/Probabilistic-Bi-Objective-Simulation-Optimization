"""One prospective, short-horizon candidate. This script runs synthetic unit checks only.
Set SCAP_ROOT to the root of the cfca0dd checkout. No repository file is edited.
"""
import os,sys,json,ast
from pathlib import Path
root=Path(os.getenv('SCAP_ROOT','R27')).resolve()
sys.path.insert(0,str(next((root/'workflow/03_diagnosis').glob('batch_026*/exp_cont'))))
import run_part2_contq as P
import numpy as np
def sources():
    src=P.ref.sources_64()
    assert sum(P.manifest(src)[0].values())==1099
    a=src[P.acq]
    def change(before,after):
        nonlocal a
        assert a.count(before)==1,before
        a=a.replace(before,after)
    change("return info, sol.value", "return info, sol.value, selected")
    change("info, self.base = revelation", "self.p = p\n        info, self.base, self.selected = revelation")
    change("        menu = {plan[0]}", """        menu = {plan[0]}
        ids = np.flatnonzero(self.paid)
        if H >= 2 and len(ids):
            u = self.p[ids]
            win = inside(self.f[ids], np.maximum(u, np.eye(len(u))))
            prize = np.where(self.selected[ids], 0., u*(win-incumbent))
            j = min(range(len(ids)), key=lambda j: (-prize[j], tuple(X[ids[j]])))
            if prize[j] > 1e-12:
                menu.add(int(m+ids[j]))""")
    before=next(line for line in a.splitlines() if 'scores = {h: float(self.kg' in line)
    change(before,"""        scores = {}
        for h in sorted(menu, key=key):
            i, r = h % m, 1+h//m
            k = min(2, H//r)
            if k == 2 and not self.paid[i]:
                J = self.paid.copy()
                J[i] = True
                if inside(self.f[J], self.p[None, J])[0] - incumbent > 1e-12:
                    k = 1
            scores[h] = float(self.kg([h]*k, normals, incumbent).mean())/(k*r)""")
    src[P.acq]=a
    # Use the same whitespace-only compactor as R25 for mean_proposals. Check semantic identity.
    mp=Path(P.mean_proposals.__file__).read_text(encoding='utf-8')
    src[P.mean_proposals]=P.ref.D.compact(mp)
    assert ast.dump(ast.parse(mp))==ast.dump(ast.parse(src[P.mean_proposals]))
    loc,sha=P.manifest(src)
    assert sum(loc.values())<=1100
    return src
def configure(unsplit=False):
    """Bind in memory exactly as Round 26 does. Caller supplies registered evaluator and NoCross mode."""
    src=sources()
    if P.manifest(src)[1]!='fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b':
        raise ValueError('Review and freeze the LF-normalized source manifest before use')
    scopes={}
    for mod,body in src.items():
        scope=scopes[mod]=vars(mod).copy()
        exec(compile(body,mod.__file__,'exec'),scope)
    r,v,aq,mp=[scopes[m] for m in (P.runner,P.variance_event,P.acq,P.mean_proposals)]
    aq.update({k:mp[k] for k in ('initial_design','structural','proposals')})
    v['_matern']=mp['_matern']
    if unsplit:v['Variance']._screen=lambda *args:None
    r.update(Policy=aq['Policy'],Schedule=aq['Schedule'],report=aq['report'],Archive=mp['Archive'],
             MeanModel=mp['MeanModel'],Event=v['Event'],Variance=v['Variance'])
    return r
def checks():
    src=sources()
    loc,sha=P.manifest(src)
    aq=configure()['Policy'].choose.__globals__
    assert configure(True)['Variance']._screen() is None
    Plan,solve,inside=aq['Plan'],aq['solve'],aq['inside']
    baseline=P.ref.sources_64()
    assert src[P.runner]==baseline[P.runner] and src[P.variance_event]==baseline[P.variance_event]
    # Sentinel tests of nominated action, eligibility versus access, budget, RNG and per-call normalization.
    # Paid site 0 is selected, site 1 has upside but loses the ordinary nominations.
    # Fresh 2 has positive access, 3 is eligible and geometrically redundant.
    f=np.array([[.55,.25],[.25,.55],[.1,.85],[.85,.35]])
    paid=np.array([1,1,0,0],bool)
    p=np.array([.90,.2,.9,.80])
    X=np.array([[7],[2],[5],[4]])
    count=0
    for H in (1,2,3,4,5,17):
        for p2 in (.25,.75,.90):
            p[2]=p2
            ps=Plan(f,paid,np.zeros(4),np.ones(4),np.eye(4),np.eye(4),np.ones(4),np.random.default_rng(7),p)
            assert ps.selected.tolist()==[True,False,False,False]
            ps.nominees=[(0,np.array([1,0,1,0]))]
            if H>=2:ps.nominees.append((4,np.array([1,0,0,1])))
            calls={}
            def price(seq,normals,inc):
                assert len(set(seq))==1 and normals.shape==(64,4)
                assert np.array_equal(normals[:32],-normals[32:])
                h=seq[0]
                assert h not in calls
                calls[h]=len(seq)
                return np.full(64,(h+1)*len(seq)*(1+h//4))
            ps.kg=price
            rg=np.random.default_rng(1)
            action,scores,_=ps.compare([0],rg,ps.base,X,H)
            expected={0:min(2,H),2:1 if p2>.75 else min(2,H)}
            if H>=2:expected.update({4:min(2,H//2),7:min(2,H//2),5:min(2,H//2)})
            assert calls==expected and action==[max(expected)]
            assert sorted(scores)==sorted(h+1 for h in calls)
            rg2=np.random.default_rng(1)
            rg2.standard_normal((32,4))
            assert rg.bit_generator.state==rg2.bit_generator.state
            count+=1
    # Full compare on synthetic slates, including empty paid set, ties and fully paid slates.
    rng=np.random.default_rng(4279)
    err=0.
    tests=0
    for n in range(1,10):
        for hzn in (1,2,3,4,9):
            for size in {0,n//2,n}:
                f=rng.integers(0,12,(n,2))/10
                p=rng.choice([.05,.49,.75,.82,.9,.99],n)
                paid=np.arange(n)<size
                ps=Plan(f,paid,-aq['ndtri'](p)*np.sqrt(2.),np.ones(n),np.eye(n),np.eye(n),np.ones(n),rng,p)
                X=np.arange(n)[::-1,None]
                plan,_=ps.greedy(hzn)
                menu={plan[0]}
                for off,gains in ps.nominees:
                    for b in [True,False]:
                        candidates=np.flatnonzero(paid==b)
                        if len(candidates):menu.add(int(min(candidates,key=lambda i:(-gains[i],tuple(X[i])))+off))
                if size and hzn>=2:
                    gains=[]
                    for j in range(size):
                        lo=p[:size].copy()
                        lo[j]=0
                        hi=p[:size].copy()
                        hi[j]=1
                        w=solve(f[:size],hi).value
                        if not ps.selected[j]:
                            err=max(err,abs(solve(f[:size],lo).value-ps.base))
                            gains.append((p[j]*(w-ps.base),j))
                    if gains:
                        value,j=max(gains)
                        if value>1e-12:menu.add(n+j)
                raw=ps.kg
                observed={}
                def observe(seq,z,base):
                    j=seq[0]%n
                    r=1+seq[0]//n
                    mask=paid.copy()
                    mask[j]=True
                    v=solve(f[mask],p[mask]).value-base
                    assert v>=-1e-12
                    k=1 if v>1e-12 else min(2,hzn//r)
                    assert seq==[seq[0]]*k and k*r<=hzn
                    zval=raw(seq,z,base)
                    observed[seq[0]]=float(zval.mean())/(k*r)
                    return zval
                ps.kg=observe
                act,scores,_=ps.compare(plan,rng,ps.base,X,hzn)
                assert all(np.isfinite(scores)) and set(observed)==menu
                assert act==[plan[0] if max(scores)<1e-12 else max(observed,key=observed.get)]
                tests+=1
    assert err<1e-12
    return dict(files=loc,total=sum(loc.values()),manifest=sha,synthetic_menu_fixtures=count,
                synthetic_full_comparisons=tests,unselected_zero_error=err,benchmark_trajectories=0)
if __name__=='__main__':
    print(json.dumps(checks(),indent=2))
