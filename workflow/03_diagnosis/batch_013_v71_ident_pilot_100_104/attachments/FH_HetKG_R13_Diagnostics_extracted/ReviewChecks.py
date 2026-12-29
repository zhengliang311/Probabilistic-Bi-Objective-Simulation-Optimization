"""Recompute published contrasts plus local probes. python ReviewChecks.py REPO_ROOT"""
from pathlib import Path
import json,re,csv,sys,math
from statistics import mean
from scipy.stats import binom
root=Path(sys.argv[1])
H=root/'workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary'
P=Path(__file__).resolve().parent
def read(path):return path.read_text(encoding='utf-8-sig')
def load(p):return json.loads(read(p))
cert=load(H/'MERGE_CERT_v7_1_ident.json')
assert cert['valid']==630 and cert['dev_seeds']==list(range(100,105))
res=dict(gates=cert['gates'],misses=list(cert['phase_1_targets'].values()).count('MISSED'))
data=list(csv.DictReader(read(H/'v7_1_ident_summary.csv').splitlines()))
vs=list(csv.DictReader(read(H/'v7_1_ident_vs_fh_hetkg.csv').splitlines()))
F='FH-HetKG'
t={(d['problem'],int(d['budget']),d['method']):d for d in data}
assert len(t)==126 and sum(int(r['n_seeds']) for r in data)==630 and len(vs)==117
cells=sorted(set(k[:2] for k in t))
arms=sorted(set(k[2] for k in t if k[2].startswith(F)))
res['win_counts']={}
for a in arms[1:]:
    changes=[[s*(float(t[*k,a][col])-float(t[*k,F][col])) for k in cells] for col,s in zip(('hv_mean','cvr_mean','u_beta_mean','u_beta_certified_mean'),(1,-1,1,1))]
    res['win_counts'][a]=[sum(v>0 for v in z) for z in changes]+[sum(min(v[:3])>0 for v in zip(*changes))]
res['time']={a:{s:mean(float(t[*k,a][s]) for k in cells if k[1]==800) for s in ('wall_time_sec_mean','rebuild_sec_mean','candidate_pred_sec_mean','allocation_sec_mean','online_update_sec_mean')} for a in arms}
res['rz']={f'{b} {a}':[int(t['Het-RZDT2',b,a][s+'_count']) for s in ('left_proposed','left_shortlisted','left_positive','left_sampled','left_eligible','left_admitted','left_retained','right_retained','two_island','hv99')]+[float(t['Het-RZDT2',b,a]['n_unique_designs_mean'])] for b in (300,800) for a in arms}
res['gaps']={}
for x in vs:
    if x['comparator']!='SHetKG' or x['problem'] not in cert['ops_refs']:continue
    hv=-float(x['hv_diff'])/math.prod(cert['ops_refs'][x['problem']]['hv_ref'])
    du=-float(x['u_beta_diff'])
    res['gaps'][x['problem']+x['budget']]=dict(parent_u_advantage=du,strict_coverage=hv,penalty=du-hv,full_hv_wtl=[int(x['hv_'+k]) for k in ('wins','ties','losses')])
D={}
for line in read(H/'forensic_autopsy.txt').splitlines():
    if line.startswith('=== 3.'):case=line.split()[2];D[case]={}
    m=re.match(r'\s+(FH-\S+)\s+HV=(\[.+?\]) CVR=(\[.+?\]) U=(\[.+?\])',line)
    if m:D[case][m[1]]=list(map(json.loads,m.groups()[1:]))
res['loo_rounded']={}
for k,z in D.items():
    for a in z:
        if a==F:continue
        pairs=[[s*(r-l) for l,r in zip(f,y)] for s,f,y in zip((1,-1,1),z[F],z[a])]
        res['loo_rounded'][k+' '+a]=[[round((sum(d)-v)/4,7) for v in d] for d in pairs]
O={}
for line in read(H/'ops_recommended_fronts.txt').splitlines():
    if line.startswith('==='):case=' '.join(line.split()[1:3])
    if line.startswith('  ['):arm=line.strip()[1:-1];O[case,arm]={}
    m=re.search(r's=(\d+) HV=(\S+) CVR=(\S+) U=(\S+) nrec=(\d+) no_el=(\S+) viol_probs=(\[.*?\]) rec_pfeas=(\[.*?\])',line)
    if m:O[case,arm][int(m[1])]=dict(hv=float(m[2]),cvr=float(m[3]),u=float(m[4]),fb=m[6]=='True',v=json.loads(m[7]),p=json.loads(m[8]))
res['ops_fronts_rounded']={' '.join(k):v for k,v in O.items()}
ed=O['ED-Staff-24 B=800','v7.1-Full']
res['ed102']=[dict(k=round(1000*q),p_feas=p,tail=float(binom.sf(round(1000*q)-1,1000,.05))) for q,p in zip(ed[102]['v'],ed[102]['p'])]
res['ed_groups']={}
for k,subset in [('all',list(ed)),('ex102',[100,101,103,104]),('102',[102])]:
    v=[q for i in subset for q in ed[i]['v']]
    p=[q for i in subset for q in ed[i]['p']]
    res['ed_groups'][k]=dict(n=len(p),observed=sum(q>.05 for q in v),latent=sum(1-q for q in p),mean_v=mean(v),mean_p=mean(p))
res['local']={}
for name in ['ED','MG','RZ']:
    screens=[load(P/f'runs/{name}_{i}.json') for i in range(100,105)]
    rows=[m for x in screens for m in x['rows']]
    audits=[m for x in screens for m in x['tracked']]
    def count(pred):return sum(pred(z) for z in rows)
    r=dict(sample=len(rows),top1=count(lambda z:z['exact_top1_in_retained']),audits=len(audits),
           tracked_top=sum(z['exact_top1_in_retained'] for z in audits),top4changed=count(lambda z:z['top4_overlap']!=4),
           pool_changed=count(lambda z:z['polish_pool_changed']),sign_change=count(lambda z:z['base']['x']!=z['sign']),
           commit_change=count(lambda z:z['base']['x']!=z['commit']),missing_exact_set=count(lambda z:z['exact_set_recall']<1))
    for b,c in [('base','exactsep'),('exactsep','joint'),('joint','alljoint'),('base','alljoint')]:
        r[b+'_'+c]=dict(change=count(lambda z:z[b]['x']!=z[c]['x']),kind=count(lambda z:z[b]['kind']!=z[c]['kind']),
         size=count(lambda z:z[b]['n']!=z[c]['n']),even_if_hit=count(lambda z:z['exact_top1_in_retained'] and z[b]['x']!=z[c]['x']),
         value_change=count(lambda z:not math.isclose(z[b]['value'],z[c]['value'],abs_tol=1e-14,rel_tol=1e-9)))
    z=load(P/f'aux/{name}_102_300_stop.json')
    assert screens[2]['path']==z['path']
    r['mask102']=z['summary']
    for arm in ('base','latent'):
        pilots=[load(P/f'pilot/{name}_{i}_300_{arm}.json') for i in range(100,105)]
        if arm=='base':assert all(u['path']==v['path'] for u,v in zip(screens,pilots))
        r[arm]={k:mean(x[k] for x in pilots) for k in ('unique','paid_repeat_calls','open_extra','hv','cvr','utility','fb','oos','support','interrupt')}
        r[arm]['other_repeats']=[300-x['unique']-x['paid_repeat_calls']-x['open_extra'] for x in pilots]
        r[arm]['seedhv']=[x['hv'] for x in pilots]
        r[arm]['seedu']=[x['utility'] for x in pilots]
    res['local'][name]=r
print(json.dumps(res,indent=2,allow_nan=False))

