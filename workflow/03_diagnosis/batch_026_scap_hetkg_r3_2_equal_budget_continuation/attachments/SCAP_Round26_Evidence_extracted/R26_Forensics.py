"""Read-only checks on completed development files. No simulator calls."""
from R26_Part2 import OUT, P, np, json, gzip, dump, Path
from collections import Counter
from statistics import mean
from itertools import chain
def read(p):
    if p.suffix=='.gz':return json.loads(gzip.decompress(p.read_bytes()))
    return json.loads(p.read_bytes())
def panel(v):
    return dict(by_seed=v,mean=mean(v),LOSO=[mean(v[:i]+v[i+1:]) for i in range(len(v))])
def part1():
    refs=read(P.ref.OUTPUT)['runs']
    runs=[read(OUT/f'shadow_{c}_{s}.json.gz') for c in (1,5) for s in range(100,105)]
    drift={}
    for x in runs:
        y=next(y for y in refs if P.C.identity(y)==P.C.identity(x['replay']))
        z=x['replay']
        diff=[k for k in y if k!='wall_sec' and (abs(z[k]-y[k])>1.e-12 if isinstance(y[k],float) else z[k]!=y[k])]
        if diff:drift[f"{x['cell']},{x['seed']}"]=diff
    def group(ss):
        variants={}
        steps=[q for r in ss for q in r['steps']]
        for r in ss:
            for q in r['steps']:
                for name,v in q['variants'].items():
                    variants.setdefault(name,[]).append((r['seed'],q,v))
        def agg(t):
            a=[v for s,q,v in t]
            diff=[v for v in a if not v['a_eq_b']]
            return dict(n=len(a),degen=sum(v['degen'] for v in a),max_tie=max((abs(v['delta']) for v in a if v['degen']),default=0),
                        wins=sum(v['delta_pos'] for v in a),sig=sum(v['delta_sig'] for v in a),
                        wins_when_same=sum(v['delta_pos'] and v['a_eq_b'] for v in a),
                        switchable=len(diff),switches=sum(v['delta_pos'] for v in diff),switch_gt2se=sum(v['delta_sig'] for v in diff),
                        net_fresh=mean(v['fresh_opp_cost'] for v in a),mean_delta=mean(v['delta'] for v in a),
                        gain=mean(v['elig_gain'] for v in a),never_b=sum(v['delta_pos'] and v['first_report_b_enters']==v['elig_b_on_na']==0 for v in a),
                        prefix_alone=sum(v['b_in_nb_count']==v['k'] for v in a),max_depth=max(v['b_in_nb_count'] for v in a),
                        wins_by_seed=dict(Counter(s for s,q,v in t if v['delta_pos'])),sig_by_seed=dict(Counter(s for s,q,v in t if v['delta_sig'])))
        return dict(n=len(steps),eligible=sum(q['H']>=2 for q in steps),duplicates=sum(q['duplicate_slate_rows_count'] for q in steps),
                    variants={k:agg(a) for k,a in variants.items()},
                    late={k:agg(u) for k,a in variants.items() if (u:=[t for t in a if t[0] in (100,102,104) and t[1]['t']>=100 and t[2].get('is_all_zero_left')])})
    return dict(completions=sum(r['completions_checked'] for r in runs),same_platform_max=max(r['max_abs_diff'] for r in runs),
                diff_from_committed=drift,ED=group(runs[5:]),RZ=group(runs[:5]))
def actions(c,seed,run):
    x=read(OUT/f'trace_{c}_{seed}.json.gz')
    acts=x['actions']
    opt=[a for a in acts if a['kind'] in ('open','repeat')]
    total=Counter()
    sites={}
    assert sum(a['cost'] for a in acts)==300 and sum(a['cost'] for a in opt)==246
    for a in acts:
        i=a['site']
        w=sites.setdefault(i,dict(x=a['x'],n=0,p=x['p'][i],reported=a['x'] in x['reported'],counts=Counter()))
        assert w['x']==a['x']
        w['n']+=a['cost']
    for a,q in zip(opt,x['steps'],strict=True):
        site,cost=a['site'],a['cost']
        m=len(q['X'])
        def old(h):return q['paid'][h%m]
        def cls(h):return 'paid' if old(h) else 'fresh'
        g,b,h=(q[k] for k in ('greedy','short','chosen'))
        flip=b!=h
        assert (flip and old(h) and h>=m) or not flip
        assert old(h)==(a['kind']=='repeat')
        assert q['H']>=cost
        total.update(['decisions','->'.join(map(cls,(g,b,h))),'greedy_'+cls(g),'short_'+cls(b),'chosen_'+cls(h)])
        total['tie']+=q['tie']
        total['checked']+=int(q['delta'] is not None)
        total['same_action']+=int(q['label']!=None and b==m+q['label'])
        total['no_challenger']+=int(q['label']==None)
        total['short_fallback']+=int(max(q['kg'])<1e-12)
        total['short_repeat_cost']+=int(old(b))*(1+b//m)
        total['short_open_cost']+=int(not old(b))*(1+b//m)
        if flip:
            total['flip_'+cls(b)+str(1+b//m)]+=1
            total['flip_repeat_cost_increment']+=2-(1+b//m)*old(b)
            total['flip_clear_2se']+=int(q['delta']>2*q['cont_se'])
        if old(h):
            pc=q['archive_p'][site]
            assert pc==q['p'][h%m]
            f=np.array(q['f'])
            paid=np.array(q['paid'])
            dom=((f<=f[h%m]).all(1)&(f<f[h%m]).any(1)&paid&(np.array(q['p'])>=.75)).any()
            fresh=[v for j,v in zip(q['menu'],q['kg']) if not old(j)]
            assert fresh
            bestfresh=max(fresh)
            stat=Counter(repeats=cost,eligible=cost*(pc>=.75),in_report=cost*(site in q['report']),dominated=cost*bool(dom),
                         short_retained=cost*int(not flip),flip=cost*int(flip),retained_elig=cost*int(not flip and pc>=.75),
                         retained_report=cost*int(not flip and site in q['report']),retained_dom=cost*int(not flip and dom),
                         fresh_nonpositive=cost*int(not flip and bestfresh<=1e-12),
                         short_switched_from_fresh=cost*int(not flip and not old(g)),
                         weak_MC=cost*int(not flip and max(q['kg'])<=2*q['short_mc'][q['menu'].index(h)][1]))
            total.update(stat)
            sites[site]['counts'].update(stat)
        if c==1:
            for z in range(78,83):
                pt=[z,0,0,0,0]
                total[f'proposal_{z}']+=int(z in q['pool_axis'])
                total[f'fresh_{z}']+=int(any(y==pt and not old(j) for j,y in enumerate(q['X'])))
                total[f'menu_{z}']+=int(any(q['X'][j%m]==pt and not old(j) for j in q['menu']))
    assert total['repeats']==run['repeat_calls'] and total['short_repeat_cost']+total['flip_repeat_cost_increment']==total['repeats']
    assert total['flip']==2*run['audit']['cont_flips']
    assert total['checked']==run['audit']['cont_checked']
    extra={}
    if c==1:
        prob=P.B.build_synthetic_suite()['Het-RZDT2']
        X=np.array([sites[i]['x'] for i in range(len(sites))])
        mu,sd=prob.true_means_and_stds(X)
        ok=prob.is_truly_feasible(X)
        p=np.array(x['p'])
        R=np.array([sites[i]['reported'] for i in range(len(sites))])
        left=X[:,0]<50
        def hv(mask):return float(P.B.compute_hv_2d(mu[mask & ok,:2],prob.hv_ref)/.974393)
        def ids(mask):return np.flatnonzero(mask).tolist()
        def edge(mask):
            ix=ids(mask & ok & ~left)
            return min((int(X[i,0]) for i in ix),default=None)
        A,E,V=hv(ok),hv(p>=.75),hv(R)
        assert abs(A-run['arch'])<1.e-12 and abs(V-run['hv_disp'])<1.e-12
        L,T=hv(R|left),hv(R|~left)
        for i,w in sites.items():
            samples=np.array([y for a in acts if a['site']==i for y in a['y']])[:,2]
            w.update(true_feasible=bool(ok[i]),true_mean=mu[i],terminal_fitted=x['f'][i],K=sum(a['cost']-1 for a in acts if a['site']==i),
                     mean_g=float(samples.mean()),s_g=float(samples.std(ddof=1)) if len(samples)>1 else None)
        extra=dict(archive=A,eligible=E,reported=V,loss_discovery=1-A,loss_elig=A-E,loss_selection=E-V,
                   recovery_left_only=L-V,recovery_right_only=T-V,shapley_right=(T-V+A-L)/2,
                   rightmost_left=edge(R),edge_paid=edge(ok),edge_eligible=edge(p>=.75),edge_report=edge(R),
                   on_axis=[i for i in ids((X[:,0]>=78)&(X[:,0]<=82)&(X[:,1:]==0).all(1))],
                   early_right=ids((X[:,0]>=78)&(X[:,0]<=82)&ok),sites=sites)
        extra.pop('rightmost_left')
    return dict(counts=total,**extra)
def part2():
    refs=P.baselines()
    original=read(P.RESULTS)
    result={}
    for c in (1,5):
        rows=[read(OUT/f'run_{c}_{s}.json') for s in range(100,105)]
        old=sorted([x for x in original['runs'] if x['cell']==c],key=lambda x:x['seed'])
        drift=[[x['seed'],[k for k in x if k!='wall_sec' and x[k]!=y[k]]] for x,y in zip(rows,old,strict=True)]
        fields=['hv_disp','u_cov','cvr','unique','repeat_calls']+(['arch','omission','charge','discovered'] if c==1 else [])
        cell={k:panel([x[k] for x in rows]) for k in fields}
        for name,v in refs.items():
            targets=sorted([x for x in v['runs'] if x['cell']==c and x['mode']=='Full'],key=lambda x:x['seed'])
            cell[name]={k:panel([x[k]-y[k] for x,y in zip(rows,targets,strict=True)]) for k in fields}
        byseed={x['seed']:actions(c,x['seed'],x) for x in rows}
        total=Counter()
        for v in byseed.values():total.update(v['counts'])
        if c==1:
            for k in ('loss_discovery','loss_elig','loss_selection','recovery_left_only','recovery_right_only','shapley_right'):
                cell[k]=panel([v[k] for v in byseed.values()])
        card=sum(x['dual' if c==1 else 'pos_hv'] for x in rows)
        ok=(cell['hv_disp']['mean']>=.96 and card>=4) if c==1 else (cell['u_cov']['mean']>=.15 and card==5)
        result['RZ' if c==1 else 'ED']=dict(drift=drift,card=card,passed=ok,metrics=cell,by_seed=byseed,counts=total)
    return result
if __name__=='__main__':
    result=dict(part1=part1(),part2=part2())
    dump(OUT/'audit.json',result)
    print('Done',result['part1']['completions'])
    for k,v in result['part2'].items():print(k,v['drift'],v['card'],v['passed'],v['counts'])
