"""Matched decomposition. Inputs consist only of scored rows and the pinned JSONs."""
from pathlib import Path
from SCAP_R25_Ledger import BATCH, paired
import os,json
from statistics import mean
def load_arms():
    name='DP4c_K2_64Anti'
    vals=[json.loads(p.read_bytes()) for p in Path('rows25').glob('c64_*.json')]
    committed=json.loads((Path(os.getenv('SCAP_ROOT','R25'))/BATCH/'exp_dp_r2_refinement/dp4c_64anti_results.json').read_bytes())['runs']
    def lookup(q):
        out={(x['cell'],x['mode'],x['seed']):x for x in q}
        assert len(out)==len(q)==55 and all(x['arm']==name and x['seed'] in range(100,105) for x in q)
        return out
    return lookup(vals),lookup(committed)
def effects(r):
    ans={}
    for mode in ('NoCross','NoSplit'):
        cases={}
        for c in (2,3):
            st=[]
            for s in range(100,105):
                x,y=r[c,'Full',s],r[c,mode,s]
                diff={k:x[k]-y[k] for k in ('discovered','omission','charge','u_cov')}
                assert abs(diff['discovered']-diff['omission']-diff['charge']-diff['u_cov'])<1.e-12
                if not sum(x['splits']) and mode=='NoSplit':
                    assert x['blocks']==y['blocks'] and abs(diff['u_cov'])<1.e-12
                st.append(dict(seed=s,**diff,splits=x['splits']))
            cases[c]=dict(means={k:mean(v[k] for v in st) for k in diff},rows=st)
        ans[mode]=cases
    return ans
if __name__=='__main__':
    loc,old=load_arms()
    assert set(loc)==set(old)
    drift=[list(k) for k,x in sorted(loc.items()) if any(abs(x[j]-old[k][j])>1e-10 for j in ['hv_disp','u_cov','cvr']+(['arch'] if x['arch'] is not None else []))]
    controls=[x for (_,m,_),x in loc.items() if m=='NoCross']
    out=dict(linux=effects(loc),committed=effects(old),drift=drift,
             no_cross_pair_checks=sum(x['pair_checks'] for x in controls),
             no_cross_max_drift=max(x['max_other_variance_l1'] for x in controls))
    print(json.dumps(out,allow_nan=False,indent=1))
