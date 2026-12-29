"""Read-only shadow pricing on three c64 histories. Chosen site IDs are post hoc diagnostics.
No shadow price, analytical label, benchmark coordinate or diagnostic site ID enters any action.
"""
from Replay25 import A,C,D
import numpy as np
from copy import deepcopy
from pathlib import Path
import json
def shadow(seed,target):
    original=json.loads(Path(f'rztrace_{seed}.json').read_bytes())
    r=A.configure_64(A.ARM)
    Plan=r["Policy"].choose.__globals__["Plan"]
    comp,report=Plan.compare,r["report"]
    steps,last=[],{}
    def capture(a,m,v,e):
        out=report(a,m,v,e)
        last.update(a=a,p=out[1])
        return out
    def check(self,plan,rng,base,X,H):
        copy_rng=deepcopy(rng)
        choice,scores,flip=comp(self,plan,rng,base,X,H)
        a,p=last['a'],last['p']
        if a.n.sum()<100:return choice,scores,flip
        m=self.m
        ix=np.flatnonzero(self.paid)
        paid=[a.index[tuple(X[j])] for j in ix]
        geom,u=self.f[ix],p[paid]
        win=D.inside(geom,np.maximum(u,np.eye(len(u))))
        selected=D.solve(geom,u).indices
        # Compare two nominations. One uses exact frozen single-label information for unselected sites.
        # The other uses the maximum achievable conditional gain ignoring the probability of success.
        upside=win-base
        upside[selected]=0.
        prize=u*upside
        i=paid.index(target)
        j=int(ix[i])
        z=copy_rng.standard_normal((32,m))
        draws=np.vstack((z,-z))
        def score(r,k):
            return float(self.kg([j+(r-1)*m]*k,draws,base).mean()/(k*r))
        prices=[score(r,min(2,H//r)) for r in (1,2) if H>=r]
        steps.append(dict(t=int(a.n.sum()),H=int(H),p=float(u[i]),target=target,
                      original_best=float(max(scores)),original_choice=int(choice[0]),
                      single=prices[0],pair=prices[1] if len(prices)>1 else None,
                      champion=paid[prize.argmax()] if prize.max()>1.e-12 else None,
                      potential=paid[upside.argmax()] if upside.max()>1.e-12 else None,
                      prize=float(prize[i]),upside=float(upside[i]),
                      observation_cost_to_exhaust=H,full_horizon_pair=score(2,H//2) if H>=2 else None))
        return choice,scores,flip
    Plan.compare=check
    r["report"]=capture
    o=r['optimize'](D.problem(1),300,'SCAP-C',seed)
    hist=[x for x in original['states'] if x['t']>=100]
    for x,y in zip(hist,steps,strict=True):
        assert x['t']==y['t'] and x['chosen']==y['original_choice']
        assert max(h['kg'] for h in x['menu'])==y['original_best']
    assert o['n_unique']==original['unique']
    return steps
def summary(rows):
    t=rows[0]['target']
    eligible=[x for x in rows if x['H']>=2]
    def won(x,k):
        return x[k]>=1.e-12 and x[k]>x['original_best']
    return dict(n=len(rows),eligible=len(eligible),
                champion=sum(x['champion']==t for x in eligible),
                potential=sum(x['potential']==t for x in eligible),
                champ_wins=sum(x['champion']==t and won(x,'pair') for x in eligible),
                positive={k:sum(x[k]>=1.e-12 for x in eligible) for k in ('single','pair','full_horizon_pair')},
                wins={k:sum(won(x,k) for x in eligible) for k in ('single','pair','full_horizon_pair')})
if __name__=='__main__':
    for seed,i in ((104,23),(100,18),(102,18)):
        q=shadow(seed,i)
        Path(f'shadow_{seed}.json').write_text(json.dumps(dict(rows=q,summary=summary(q)),allow_nan=False))
        print(seed,summary(q),flush=True)
