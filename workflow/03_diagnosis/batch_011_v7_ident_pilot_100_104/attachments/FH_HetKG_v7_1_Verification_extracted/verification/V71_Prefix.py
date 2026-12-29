"""Compare pre-decision v7 and 1B menus after paid minimax pilots. No OOS."""
from Hybrid71 import setup, hybrid, summarize_table
import sys, json, numpy as np
setup(sys.argv[1])
import Hybrid71 as z
a,o,r=z.a,z.o,z.r
class EndPilot(Exception): pass
ans=[]
def inspect(*args,**kwargs):
    t=a.build_tables(*args,**kwargs)
    s=hybrid(*args,**kwargs)
    assert s.keys==t.keys
    def extra(T):
        stats=summarize_table(T)
        f=T.f
        stats.update(prior_range=[float(T.pi[:,0].min()),float(T.pi[:,0].max())],
                     moved=int(np.any(np.abs(f-f[:,:1])>1e-12,axis=(1,2)).sum()),
                     b8=int((T.G[:,8]>0).sum()),root_job=int(a.stopping_plan(T,args[1]).job))
        return stats
    ans.append(dict(case=code,seed=seed,v7=extra(t),analytic=extra(s)))
    raise EndPilot
o.build_tables=inspect
for code in ['Het-RZDT2','ED-Staff-24','Microgrid-BESS-24','Homo-Null-20']:
    p=r._build_problem(code)
    for seed in range(100,105):
        B=500 if code=='Homo-Null-20' else 300
        try:o.FHHetKGOptimizer(p,o.FHHetKGConfig(total_budget=B)).run(seed)
        except EndPilot:pass
print(json.dumps(ans,allow_nan=False,indent=2))

