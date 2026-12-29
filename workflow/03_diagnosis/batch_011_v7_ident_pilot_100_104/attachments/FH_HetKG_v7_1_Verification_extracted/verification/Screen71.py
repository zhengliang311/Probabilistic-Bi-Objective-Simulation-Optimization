"""Compare the two B800 development screens, with equal weighting of seeds."""
import statistics as st,json
from pathlib import Path
root=Path(__file__).resolve().parent
report={}
for name in ['fast','full_screen']:
    cells=report[name]={}
    for case in ['ED','MG','RZ']:
        rows=[]
        for seed in range(100,105):
            def get(k):
                r=json.loads((root/k/f'{case}_{seed}.json').read_text())
                assert r['case']==case and r['seed']==seed and r['B']==800
                return r
            d=get('smoke' if name=='fast' else 'fullscreen')
            assert d['arm']==('smoke' if name=='fast' else 'full_screen')
            if case=='RZ':
                score=d['synthetic']; hv=score['hv_ratio'];cvr=score['cvr']
            else:
                r=get('ops') if name=='fast' else d
                assert d['path_sha']==r['path_sha']
                score=r['operational'];hv=score['oos_hv_strict'];cvr=score['oos_cvr_strict']
            rows.append(dict(hv=hv,cvr=cvr,utility=score['u_beta'],seconds=d['timing'],
                    screen=d['wall_breakdown']['candidate_pred'],oos=score.get('oos_evals',0),
                    support=d['support_failure_count'],interrupt=d['rebuild_interrupt_count'],
                    lam=d['lambda_final'],admitted=d['n_admitted'],fb=int(d['n_admitted']==0),
                    nrep=d['nrep'],max_calls=d['max_calls']))
        cells[case]=dict(seeds=rows,means={k:st.mean(x[k] for x in rows) for k in rows[0]})
    runs=[r for z in cells.values() for r in z['seeds']]
    cells['pooled']=dict(seconds=st.mean(x['seconds'] for x in runs),max_time=max(x['seconds'] for x in runs),
             oos=sum(x['oos'] for x in runs),fb=sum(x['fb'] for x in runs),
             support=sum(x['support'] for x in runs),interrupt=sum(x['interrupt'] for x in runs))
print(json.dumps(report,indent=2))
