"""Read the 40 local diagnostic outputs only. Does not run the optimizer."""
import json,statistics as st
from pathlib import Path
root=Path(__file__).parent
result={}
for code in ['RZ','ED','MG','HN']:
    arms={}
    for arm in ['hybrid','joint']:
        rows=[]
        for seed in range(100,105):
            B=500 if code=='HN' else 300
            d=json.loads((root/'paired'/f'{code}_{seed}_{B}_{arm}.json').read_text())
            assert d['arm']==arm and d['case']==code and d['B']==B and d['seed']==seed
            op=code in ['ED','MG']
            x=d['operational'] if op else d['synthetic']
            u=x['u_beta']
            rows.append(dict(hv=x['oos_hv_strict' if op else 'hv_ratio'],cvr=x['oos_cvr_strict' if op else 'cvr'],
                      u=u,cert=u if d['n_admitted'] else 0,fb=int(not d['n_admitted']),nrep=d['nrep'],
                      max_calls=d['max_calls'],interrupt=d['rebuild_interrupt_count'],support=d['support_failure_count'],
                      rare=d['rare_standard_fallback'],oos=x.get('oos_evals',0),jobs=d['events']))
        arms[arm]=dict(means={k:st.mean(r[k] for r in rows) for k in rows[0]},seeds=rows)
    arms['wins_hybrid_vs_joint']={k:sum((a[k]-b[k])*s>0 for a,b in zip(arms['hybrid']['seeds'],arms['joint']['seeds']))
                                  for k,s in [('hv',1),('cvr',-1),('u',1)]}
    result[code]=arms
print(json.dumps(result,indent=2))

