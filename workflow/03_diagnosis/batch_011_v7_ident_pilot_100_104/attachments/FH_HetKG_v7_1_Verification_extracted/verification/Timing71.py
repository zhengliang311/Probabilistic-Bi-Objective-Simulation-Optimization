"""Summarize local screening prototype. No simulator or OOS access."""
from pathlib import Path
import json,statistics as st
records = [json.loads(p.read_text()) for p in sorted((Path(__file__).resolve().parent/'smoke').glob('*.json'))]
assert len(records)==15 and {(r['case'],r['seed'],r['B']) for r in records}=={(p,s,800) for p in ('RZ','ED','MG') for s in range(100,105)}
ans={}
for name in ['ED','MG','RZ','pooled']:
    data=[r for r in records if r['case']==name or name=='pooled']
    a=ans[name]={}
    for key in ['timing','n_admitted','nrep','max_calls','lambda_final','support_failure_count','rebuild_interrupt_count']:
        v=[r[key] for r in data]
        a[key]=dict(mean=st.mean(v),lo=min(v),hi=max(v))
        if name!='pooled': a[key]['values']=v
    a['breakdown']={k:st.mean(r['wall_breakdown'][k] for r in data) for k in data[0]['wall_breakdown']}
    if name=='RZ':
        a['synthetic']={k:st.mean(r['synthetic'][k] for r in data) for k in data[0]['synthetic']}
        a['HV']=[r['synthetic']['hv_ratio'] for r in data]
print(json.dumps(ans,indent=2))
