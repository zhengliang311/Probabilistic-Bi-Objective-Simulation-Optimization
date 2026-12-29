"""Independent reaggregation, immutable inputs only. SCAP_ROOT must contain workflow/ and s_hetmoo_2026/."""
import os,sys,json,gzip,hashlib,math,collections
from pathlib import Path
from statistics import mean
root=Path(os.getenv('SCAP_ROOT','R27')).resolve()
db=root/'workflow/03_diagnosis'
def path(g):return next(db.glob(g))
def read(g):return json.loads(path(g).read_bytes())
a=read('batch_027*/exp_patha*/*results.json')
b=read('batch_027*/exp_pathb*/*results.json')
prior=read('batch_026*/exp_cont/part2_contq_results.json')
c=read('batch_025*/exp_dp_r2_refinement/dp4c_64anti_results.json')
out={}
seeds=range(100,105)
def close(x,y):assert abs(x-y)<1e-12,(x,y)
def index(rows):
    d={(v['cell'],v['mode'],v['seed']):v for v in rows}
    assert len(d)==len(rows)
    return d
full='Full'
X='NoCross'
P='NoSplit'
keys={(i,m,s) for m,l in [(full,range(6)),(X,[0,2,3]),(P,[2,3])] for s in seeds for i in l}
assert len(keys)==55
Q=index(b['runs']+prior['runs'])
C=index(c['runs'])
A=index(a['runs'])
def files(prefix):return index([json.loads(f.read_bytes()) for f in db.glob('batch_025*/attachments/*/rows25/'+prefix+'_*.json')])
L=files('c64'); T=files('label64')
assert set(Q)==set(C)==set(L)==keys
assert set(A)=={(5,full,s) for s in seeds}
assert set(T)=={(1,full,s) for s in seeds}
assert set(index(prior['runs']))=={(i,full,s) for s in seeds for i in [1,5]}
assert b['non_releasing'] and b['platform_matched'] and b['environment']==prior['environment']
assert not prior['part2_passed'] and not prior['part3_executed']
assert not a['stage_a1a_passed'] and not a['stage_a1b_executed'] and not a['stage_a2_executed']
assert a['complete'] and b['complete']
npath=ncov=0
for o in [a,b]:
    assert sum(o['loc'].values())==o['total_loc']==1100
    for r in o['runs']:
        assert r['environment']==o['environment'] and r['manifest_sha256']==o['manifest_sha256']
        assert r['budget']==sum(int(k[-1])*v for k,v in r['blocks'].items())
        if 'action_path' in r:
            seq=r['action_path']
            assert hashlib.sha256(json.dumps(seq,separators=(',',':')).encode('ascii')).hexdigest()==r['action_seq_sha256']
            assert sum(cost for _,cost in seq)==r['budget']
            assert len(set(tuple(x) for x,_ in seq))==r['unique']
            npath+=1
        if h:=r.get('coverage_loss'):
            close(h['H_S'],r['hv_raw']/h['reference_hv'])
            assert h['H_D']+1e-12>=h['H_E']>=h['H_S']-1e-12
            close(1-h['H_S'],sum(h[k+'_loss'] for k in ['discovery','eligibility','selection']))
            ncov+=1
assert npath==40 and ncov==35
paired=0
for i in [2,3]:
    for s in seeds:
        r,w=Q[i,full,s],Q[i,P,s]
        assert w['slope_counts']==[4]*3 and not any(w['splits'])
        if not any(r['splits']):
            assert r['action_path']==w['action_path'] and r['u_cov']==w['u_cov']
            paired+=1
assert paired==4
xx=[r for (i,m,s),r in Q.items() if m==X]
assert all(r['cross']==r['nonzero_drift']==r['max_other_variance_l1']==0 for r in xx)
out['checks']={'new_budgets':50,'retained_hashes':npath,'decompositions':ncov,'inactive_path_identity':paired,'no_cross_checks':sum(r['pair_checks'] for r in xx)}
def fold(x):
    d=[mean(x[:i]+x[i+1:]) for i in range(len(x))]
    return dict(mean=mean(x),seeds=x,min_loso=min(d),max_loso=max(d),loso=d)
def vals(o,i,col='u_cov',m=full):return [o[i,m,s][col] for s in seeds]
def avg(o,i,col='u_cov',m=full):return mean(vals(o,i,col,m))
def summary(o,i,m=full):
    t={k:avg(o,i,k,m) for k in ('u_cov','hv_disp','cvr','charge','unique','repeat_calls','size')}
    if i not in [0,5]:t.update({k:avg(o,i,k,m) for k in ('arch','discovered','omission')})
    if i==1:t['dual']=sum(vals(o,i,'dual',m))
    t['positive']=sum(vals(o,i,'pos_hv',m))
    t['G']=sum(vals(o,i,'splits_G',m))
    t['splits']=sum(map(sum,vals(o,i,'splits',m)))
    t['open2']=mean(r.get('open2',0) for r in vals(o,i,'blocks',m))
    return t
def contrast(o,mode,cells):
    return fold([mean(o[i,full,s]['u_cov']-o[i,mode,s]['u_cov'] for i in cells) for s in seeds])
def diff(x,y):return [a-b for a,b in zip(x,y,strict=True)]
contrasts={'D_X':(X,[0,2,3]),'D_P':(P,[2,3])}
for name,o in [('profile',Q),('c64',C),('linux_c64',L)]:
    t=out[name]={}
    v=t['full']=[summary(o,i) for i in range(6)]
    t['utility']=mean(r['u_cov'] for r in v)
    t['passes']=[v[0]['u_cov']>0 and v[0]['cvr']<=.25 and v[0]['positive']>=4,v[1]['hv_disp']>=.960 and v[1]['dual']>=4,
        v[2]['arch']>=.98 and v[2]['cvr']<=.1,v[3]['arch']>=.955 and v[3]['cvr']<=.1,
        v[4]['splits']==0 and v[4]['cvr']<=.10,v[5]['u_cov']>=.15 and v[5]['positive']==5]
    for key,(mode,cells) in contrasts.items():
        t[key]=contrast(o,mode,cells)
        t[key+'_by_cell']={i:contrast(o,mode,[i]) for i in cells}
        if o is not L:
            ref=b['summary'][name][key]['pooled']
            for k in ('mean','min_loso'):close(t[key][k],ref[k])
            for x in diff(t[key]['seeds'],ref['by_seed'])+diff(t[key]['loso'],ref['loso']):close(x,0)
for key,(mode,cells) in contrasts.items():
    d=out['change_'+key]=fold(diff(out['profile'][key]['seeds'],out['c64'][key]['seeds']))
    for m in [full,mode]:
        d[m]=mean(avg(Q,i,'u_cov',m)-avg(C,i,'u_cov',m) for i in cells)
    close(d['mean'],d[full]-d[mode])
    d['control_share']=-d[mode]/d['mean']
out['SP_control_delta']={k:avg(Q,3,k,X)-avg(C,3,k,X) for k in ('u_cov','charge','discovered','omission')}
out['NL']={m:fold(diff(vals(Q,2,'arch',m),vals(C,2,'arch',m))) for m in [P,full]}
out['win_c64']=sum(C[i,full,s]['u_cov']>Q[i,full,s]['u_cov'] for s in seeds for i in range(6))
out['label64']={'summary':summary(T,1),'abs':fold(vals(T,1,'hv_disp')),'delta':fold(diff(vals(T,1,'hv_disp'),vals(L,1,'hv_disp')))}
out['A']={'summary':summary(A,5),'utility':fold(vals(A,5)),'no_charge':avg(A,5)+avg(A,5,'charge')}
for name,o in [('A',A),('C',C)]:
    for s in seeds:
        r=o[5,full,s]
        assert r['unique']==276-r['repeat_calls']-r['blocks'].get('open2',0)
    bs=vals(o,5,'blocks')
    out[name+'_paid']=[sum(v for row in bs for k,v in row.items() if k.startswith(m)) for m in ('repeat','open')]
a1=json.load(gzip.open('R27_Linux_A1a.json.gz'))
for v in a1['profiles']:
    orig=A[5,full,v['row']['seed']]
    assert v['matches_committed_actions']
    for k in ('u_cov','cvr','unique','hv_raw','charge','eligible','size'):close(v['row'][k],orig[k])
out['A']['depth']=a1['counts']
out['A']['switch_when_all_zero']=[(v['row']['seed'],z['H']) for v in a1['profiles'] for z in v['trace'] if z.get('no_bound') and z['winner']!=z['without_long']]
Path('R27_Ledger.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
print(out['checks'],out['A']['switch_when_all_zero'])
for k in ('change_D_X','change_D_P','NL','label64','SP_control_delta'):print(k,out[k])
