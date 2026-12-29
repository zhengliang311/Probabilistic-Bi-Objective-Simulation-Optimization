"""Compare the 10 B800 dev operational paths before summarizing OOS results."""
from pathlib import Path
import json,statistics as st
path=Path(__file__).resolve().parent
ans={}
for case in ('ED','MG'):
    a=[]
    for seed in range(100,105):
        name=f'{case}_{seed}.json'
        u,v=(json.loads((path/k/name).read_text()) for k in ('smoke','ops'))
        assert u['path_sha']==v['path_sha'] and u['seed']==v['seed']==seed
        assert v['case']==u['case']==case and v['B']==u['B']==800
        assert all(u[k]==v[k] for k in ['lambda_final','n_admitted','nrep','nrec'])
        a.append(dict(seed=seed,**v['operational'],fallback=int(v['n_admitted']==0),timing=v['timing']))
    ans[case]=dict(seeds=a,means={k:st.mean(x[k] for x in a) for k in a[0] if k!='seed'})
print(json.dumps(ans,indent=2))
