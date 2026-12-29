"""Post-run attribution and matched first choices. All coordinates and truth below are observer-only."""
from R26_Forensics import OUT,read,Counter,dump,mean,P,np,Path,panel
def attribution(a,s):
    z=a['part2']['RZ']['by_seed'][str(s)]
    t=read(OUT/f'trace_1_{s}.json.gz')
    sites=z['sites']
    X=np.array([sites[str(i)]['x'] for i in range(len(sites))])
    f,p=np.array(t['f']),np.array(t['p'])
    prob=P.B.build_synthetic_suite()['Het-RZDT2']
    ok=prob.is_truly_feasible(X)
    mu,sigma=prob.true_means_and_stds(X)
    def value(i,u):
        ps=p.copy()
        ps[i]=u
        ids=P.acq.solve(f,ps).indices
        return (float(P.B.compute_hv_2d(mu[ids[ok[ids]],:2],prob.hv_ref)/.974393),bool(i in ids))
    targets=[]
    for i,x in enumerate(X):
        if np.any(x[1:]) or not (x[0]==0 or 78<=x[0]<=82):continue
        counts=Counter()
        for q in t['steps']:
            if x.tolist() not in q['X']:continue
            j=q['X'].index(x.tolist())
            if not q['paid'][j]:continue
            counts['paid_slate']+=1
            counts['upsides']+=int(q['label']==j)
            counts['paid_menu']+=int(any(h%q['m']==j for h in q['menu'])) if 'm' in q else int(any(h%len(q['X'])==j for h in q['menu']))
            counts['short']+=int(q['short']%len(q['X'])==j)
            counts['selected']+=int(q['chosen']%len(q['X'])==j)
        assert abs(value(i,p[i])[0]-z['reported'])<1.e-12
        v,included=value(i,1.)
        targets.append(dict(id=i,x1=x[0],n=sites[str(i)]['n'],p=p[i],**counts,H_if_one=v,one_included=included,change=v-z['reported']))
    return targets
def summarize_shadow(c):
    aggregate=Counter()
    rows=[]
    mn=0.
    for s in range(100,105):
        states=read(OUT/f'trace_{c}_{s}.json.gz')['steps']
        shadow=read(OUT/f'path_a_{c}_{s}.json.gz')
        v=Counter()
        for x,q in zip(shadow,states,strict=True):
            assert q['chosen']==x['original'] and q['short']==x['short']
            m=len(q['X'])
            v.update(['states'])
            paid=lambda h:int(q['paid'][h%m])
            cost=lambda h:1+h//m
            for name in ['original','short','short_centered','alternative','greedy']:
                h=x[name]
                v[name+'_pay']+=paid(h)
                v[name+'_repeat_cost']+=cost(h)*paid(h)
            a=x['alternative']
            v.update(dict(changed=int(a!=q['chosen']),multi_first_tie=int(x['same_best_count_other_first']),duplicate_plans=x['menu_size']-x['unique_counts'],
                          num_prices=x['menu_size'],all_nonpositive=int(x['max_score']<1e-12),change_control=int(x['short_centered']!=q['short']),
                          adopts_b=int(x['b']==a),old_adopts_b=int(x['b']==x['original']),
                          paid_to_new=int(paid(q['chosen']) and not paid(a)),new_to_paid=int(not paid(q['chosen']) and paid(a)),
                          priced_depth=int(x['depth'] is not None),multiple_pairs=int((x['depth'] or 0)>1),
                          deeper_than_1_and_interior=int(1<(x['depth'] or 0)<q['H']//2)))
            mn=min(mn,x['min_score'])
            if c==1 and x['b']!=None and not any(q['X'][x['b']%m]):
                v.update(dict(origin_b=1,origin_b_mult=int(x['depth']>1),origin_b_wins=int(a==x['b']),old_origin_b_wins=int(x['original']==x['b'])))
            if x['b']!=None and x['depth']>1 and a==x['b']:
                z=[j['price'] for j in x['candidate_scores'] if j['h']==a]
                v['strict_multi_win']+=int(len(z)==2 and z[1]>z[0]+1.e-12)
            # Confront the structural nonnegativity property under the realized solver.
            assert mn>-1.e-10
        aggregate.update(v)
        rows.append(v)
    return dict(total=aggregate,per_seed=rows,min_centered_score=mn)
def per_fields(a):
    prev=read(P.RESULTS)
    biggest={}
    def compare(x,y,prefix=''):
        if isinstance(x,dict):
            assert x.keys()==y.keys()
            for k in x:
                if k!='wall_sec':compare(x[k],y[k],prefix+'/'+k)
        elif x!=y:
            assert type(x)==float and type(y)==float
            biggest[prefix]=max(abs(x-y),biggest.get(prefix,0))
    for r in prev['runs']:compare(r,read(OUT/f"run_{r['cell']}_{r['seed']}.json"))
    return biggest
if __name__=='__main__':
    data=read(OUT/'audit.json')
    a={s:attribution(data,s) for s in range(100,105)}
    report=dict(worst_diff=per_fields(data),targets=a,pathA={name:summarize_shadow(c) for c,name in [(1,'RZ'),(5,'ED')]})
    dump(OUT/'synthesis.json',report)
    for k,v in report['pathA'].items():print(k,v['total'],v['min_centered_score'])
    for s,ts in a.items():
        for t in ts:
            print(s,*[round(t.get(k,0),6) for k in ('id','x1','n','p','paid_slate','upsides','paid_menu','short','selected','H_if_one','change')])
