"""Passive v7 outside-price and menu diagnostics at edd602c.
Usage: python -B FH_HetKG_v71_Outside_Replay.py /path/to/repo MG 101 300 > MG.json
or replace MG by RZ. All alternate decisions are read-only on realized histories.
No OOS. Runtime under instrumentation is not a measurement of production latency.
"""
import os,sys,hashlib,json,platform
from pathlib import Path
from collections import Counter
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
sys.dont_write_bytecode=True
if not __debug__: raise RuntimeError("Enable assertions")
import numpy as np, scipy
from threadpoolctl import threadpool_info
repo=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
case,seed,B=sys.argv[2:5]; seed,B=int(seed),int(B)
if not (case in ('MG','RZ') and seed in range(100,105) and B in (300,800)):raise ValueError("Development only")
expected='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
man=json.loads((repo/'cluster/fh_hetkg_v7_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_bytes())
for k,v in man.items():
    if '/' in k:assert hashlib.sha256((repo/k).read_bytes()).hexdigest()==v,k
files={k:v for k,v in man.items() if k.startswith('s_hetmoo_v7/')}
assert len(files)==6 and hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()==expected
sys.path.insert(0,str(repo))
from s_hetmoo_v7 import allocation_v7 as a, optimizer_v7 as o
from benchmarks.synthetic_suite import build_synthetic_suite
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
problem=MicrogridBESS24Problem() if case=='MG' else build_synthetic_suite()['Het-RZDT2']
history=[]; cur={}
def capture(h,H,*args,**kwargs):
    tab=a.build_tables(h,H,*args,**kwargs)
    cur['smaller']=a.build_tables(h,h,*args,**kwargs) if H!=h else tab
    return tab
def information(tab,H,plan):
    j=plan.job
    F,blocks,minus,upper,rare=a._portfolio_data(tab,H)
    q,hi,masks,lq=a.stopping_values(tab,H,minus,upper,rare)
    log_prices=a._prices(tab.log_G,H,logs=True)[2][j]
    # Recompute log prices even when ordinary arithmetic sufficed. Slack
    # permits omitting all negative options. None denotes log zero.
    prices=log_prices[H-np.arange(1,tab.grid.h+1)]
    positive=np.isfinite(prices[0])
    fraction=float(-np.expm1(prices[-1]-prices[0])) if positive else None
    key=[int(x) for x in tab.keys[j]]
    return dict(selected=key,kind=tab.indices[j][0],menu=len(tab.G),Q=plan.Q_value,
                logQ=plan.log_Q if np.isfinite(plan.log_Q) else None,
                Q_tie=bool(plan.Q_value==0. and not np.isfinite(plan.log_Q)),
                F_static=F,static_block=plan.static_block,
                tie_candidates=int(np.sum((q==q[j])&(lq==lq[j]))),
                near_tied=int(np.sum(np.isclose(q,q[j],atol=0.,rtol=1.e-12))) if q[j]>0 else None,
                partition=tab.partitions[j].kind,rare_mode=rare is not None,
                unselected_LP_larger=bool(hi.max()>hi[j]+1e-13*abs(hi[j])),
                total_gain_rows=int(np.isfinite(tab.log_G).any(axis=1).sum()),
                occult_rows=int((~(tab.G>0).any(axis=1)&np.isfinite(tab.log_G).any(axis=1)).sum()),
                partition_counts=dict(Counter(p.kind for p in tab.partitions)),
                prices=[float(x) if np.isfinite(x) else None for x in prices],
                relative_price_span=fraction,flat=bool(np.all(prices==prices[0])),
                zero=not bool(positive),strict=bool((prices[1:]<prices[:-1]).all()))
def compare(tab,H,mode):
    small=cur['smaller']; h=tab.grid.h
    full=a.stopping_plan(tab,H,mode)
    horizon=a.stopping_plan(tab,h,mode)
    single=a.stopping_plan(small,h,mode)
    commit=a.stopping_plan(tab,H,'commit')
    info=information(tab,H,full)
    alt=information(tab,h,horizon)
    shrunk=information(small,h,single)
    static=information(tab,H,commit)
    def changed(x,y):
        if x['Q_tie'] and y['Q_tie']:return False
        return x['selected']!=y['selected'] or x['Q_tie']!=y['Q_tie']
    # Freeze the identity of the Full arm as well to test continuation.
    costs=a._prices(tab.log_G,h,logs=True)[2][full.job,::-1][1:]
    row=dict(h=h,H=H,full=info,horizon=alt,single=shrunk,commit=static,
             smaller_flat_for_full=bool((costs==costs[0]).all()),
             smaller_zero_for_full=bool(not np.isfinite(costs[0])),
             smaller_strict_for_full=bool((costs[1:]<costs[:-1]).all()),
             horizon_change=changed(info,alt),menu_change=changed(alt,shrunk),
             net_change=changed(info,shrunk),commit_change=changed(info,static),
             full_child=tab.grid.CHILD,small_mask=a.stopping_values(tab,h,*a._portfolio_data(tab,h)[2:])[2][full.job])
    # Check additive-constant invariance. A constant outside value cancels
    # exactly when summing normalized probabilities. Assess decisions on
    # the recorded path, without modifying the optimizer.
    j=full.job
    g=tab.grid
    _,_,outside=a._prices(tab.G,H)
    cost=outside[j]
    ordinary=tab.L[j]-tab.L0[j]+cost[H-g.t]
    centered=tab.L[j].copy()
    details={}
    for layer in g.layers[-2:0:-1]:
        successors=g.CHILD[layer]
        p=tab.P[j,layer]
        cont=(p*ordinary[successors]).sum(1)
        dt=H-g.t[layer]
        delta=cost[dt]-cost[dt-1]
        next_value=(p*centered[successors]).sum(1)-delta
        for i in np.where((centered[layer]>=next_value)!=(ordinary[layer]>=cont))[0]:
            k=layer[i]
            details[int(k)]=dict(t=int(g.t[k]),current=float(ordinary[k]),cont=float(cont[i]),
                centered_current=float(centered[k]),centered_cont=float(next_value[i]),
                price_delta=float(delta[i]),row_sum=float(p[i].sum()),
                maximum_reachable_terminal=None)
        ordinary[layer]=np.maximum(ordinary[layer],cont)
        centered[layer]=np.maximum(centered[layer],next_value)
    row['plateau_positive_linear']=bool(cost[H-1]==cost[H-h] and cost[H-1]>0)
    row['numeric_details']=details
    row['tmp_tab']=(tab.grid.N,tab.L[j].copy(),tab.log_L[j].copy()) if details else None
    history.append(row)
    return full
o.build_tables=capture
o.stopping_plan=compare
run=o.FHHetKGOptimizer(problem,o.FHHetKGConfig(total_budget=B)).run(seed)
jobs=run.extra['per_decision']
assert len(history)==len(jobs)
for row,job in zip(history,jobs):
    child=row.pop('full_child'); stop=row.pop('small_mask')
    row.update({k:job[k] for k in ('step','kind','x','bins','delivered','exploration_tie','rebuild_interrupt','support_failure')})
    assert row['exploration_tie']==row['full']['Q_tie']
    row['first_branch_disagreement']=None
    tab=row.pop('tmp_tab')
    details=row.pop('numeric_details')
    row['centered_discrepancies']=[]
    if details and not row['exploration_tie'] and not row['full']['rare_mode']:
        state=0; count_n,util,log_util=tab
        for t,binid in enumerate(row['bins'],1):
            state=child[state,binid]
            if state in details:
                suffix=(count_n>=count_n[state]).all(1)
                check=details[state]; check['maximum_reachable_terminal']=float(util[suffix].max())
                check['positive_log_domain_descendants']=int(np.isfinite(log_util[suffix]).sum())
                check['continued']=bool(t<row['delivered'])
                row['centered_discrepancies'].append(check)

    if not row['exploration_tie']:
        assert row['x']==row['full']['selected']
        state=0
        for t,binid in enumerate(row['bins'],1):
            state=child[state,binid]
            done=t==row['delivered']
            if done and (row['rebuild_interrupt'] or row['support_failure']):break
            if bool(stop[state])!=done:
                row['first_branch_disagreement']=t
                break
def stats(rows):
    out={k:sum(r[k] for r in rows) for k in ('horizon_change','menu_change','net_change','commit_change','smaller_flat_for_full','smaller_zero_for_full','smaller_strict_for_full')}
    for name in ('full','horizon','single'):
        out[name]={k:sum(r[name][k] for r in rows) for k in ('flat','zero','strict','rare_mode','Q_tie','unselected_LP_larger')}
        out[name]['multiple_exact_tie']=sum(r[name]['tie_candidates']>1 for r in rows)
        out[name]['mean_menu']=sum(r[name]['menu'] for r in rows)/max(1,len(rows))
    agrees=[r for r in rows if not r['horizon_change'] and not r['exploration_tie']]
    disc=[d for r in rows for d in r['centered_discrepancies']]
    return dict(n=len(rows),n_centered_discrepancies=len(disc),
                n_jobs_centered_discrepancies=sum(bool(r['centered_discrepancies']) for r in rows),
                n_no_terminal_continued=sum(d['continued'] and d['maximum_reachable_terminal']==0. for d in disc),
                fixed_site_branch_changes=sum(r['first_branch_disagreement'] is not None for r in rows),
                unchanged_site=len(agrees),unchanged_site_branch_changes=sum(r['first_branch_disagreement'] is not None for r in agrees),
                violation_then_continue=sum(0 in r['bins'][:-1] for r in rows),
                total_paid=sum(r['delivered'] for r in rows),**out)
result=dict(case=case,seed=seed,budget=B,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
            blas=[(i['version'],i.get('architecture')) for i in threadpool_info()],nrep=run.extra['n_seq_rep'],
            all=stats(history),H16=stats([r for r in history if r['H']==16 and not r['exploration_tie']]),
            changeable=stats([r for r in history if r['H']>r['h'] and not r['exploration_tie']]),
            rows=history)
print(json.dumps(result,allow_nan=False))
