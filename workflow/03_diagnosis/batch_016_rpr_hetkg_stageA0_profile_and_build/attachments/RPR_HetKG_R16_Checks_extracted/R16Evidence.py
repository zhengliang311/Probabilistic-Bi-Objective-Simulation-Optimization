"""Verify the Round 16 compact results. Python 3.10+, scipy. No policy execution."""
import csv, hashlib, json, sys, math, re
from pathlib import Path
from statistics import mean
from scipy.stats import t

root=Path(sys.argv[1]).resolve()
batch=root/"workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build"
p6=batch/'hpc_stageA0_p6_outputs'
p5=batch/'hpc_stageA0_p5_outputs'
p3=batch/'hpc_stageA0_outputs'
source=root/'s_hetmoo_2026'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def jsonl(p): return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
def chk(a,b):assert math.isclose(a,b,abs_tol=1.e-15,rel_tol=1.e-12),(a,b)
doc=(batch/"05_plan_fidelity_and_integrity_audit.md").read_text()
source_rows=re.findall(r"^\| .(s_hetmoo_2026/[^ ]+?\.py). .*? \| .([0-9a-f]{16}). \|",doc,re.M)
assert len(source_rows)==11,source_rows
for name,prefix in source_rows:assert sha(root/name).startswith(prefix),name
h={str(p.relative_to(source)):sha(p) for p in sorted((source/'s_hetmoo_v8').glob('*.py'))}
assert len(h)==9
assert hashlib.sha256(json.dumps(h,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='4f1371848f260fb233c672ca25354ac952a154b2ca2150cc2dda0936c9e4122b'
print('11 dossier hash prefixes matched. Nine-file source digest',hashlib.sha256(json.dumps(h,sort_keys=True,separators=(',',':')).encode()).hexdigest())
frozen=json.loads((source/'cluster/fh_hetkg_v7_2_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
frozen={k:v for k,v in frozen.items() if '/' in k}
assert len(frozen)==65 and all(sha(source/k)==v for k,v in frozen.items())
print('65 frozen dependency hashes matched.')
def profile(p):return jsonl(p)[1]['A11']
p5times=[];finaltimes=[];nfits=0;pred_acq=0
rows=[]
for name in ['ED','MG','RZ']:
    m=json.loads((p6/f'A0_3b_merged_{name}_B800.json').read_text())
    assert m['seed']==100 and m['budget']==800 and not m['quick']
    print('\n',m['problem'])
    F=m['fractions']; summary=m['regret']
    assert [r['fraction'] for r in F]==[0,.25,.5,.75,.95]
    snaps=[r['snapshot'] for r in jsonl(p6/f'A0_3b_snap_{name}_B800.jsonl') if 'snapshot' in r]
    assert len(snaps)==5
    for a,b in zip(F,snaps):
        for k,l in [('spent','spent'),('current','lower'),('analytic','score'),('paid_sites','n_paid'),('actions','n_actions'),('eligible','n_eligible')]:chk(a[k],b[l])
    for res in range(2):
        levels=[r['levels'][res] for r in F]
        for row in levels:
            chk(row['best']['gain']-row['chosen']['gain'],row['loss'])
        L=[r['loss'] for r in levels]
        G=[max(0,r['best']['gain']) for r in levels]
        D=summary['levels'][res]
        chk(mean(L),D['mean_loss']);chk(mean(G),D['mean_positive_gain']);chk(sum(L)/sum(G),D['relative_loss'])
        assert all(r['reference_active'] for r in levels)
        assert D['identified']==(D['positive_gain_lcb']>0)
        assert D['exceeds_10pct']==(D['identified'] and D['contrast_lcb']>0)
        assert (D['relative_lcb']>.10)==D['exceeds_10pct']
        contrast=D['heldout_mean_loss']-.1*D['heldout_positive_gain']
        se=(contrast-D['contrast_lcb'])/t.ppf(.95,7)
        print('N',levels[0]['samples_per_scramble'],'pooled',sum(L)/sum(G),'heldout',D['heldout_mean_loss']/D['heldout_positive_gain'],'reported lower endpoint',D['relative_lcb'],'contrast',contrast,'implied SE',se)
    print('initial weight',G[0]/sum(G),'later state sensitivity',sum(L[1:])/sum(G[1:]),'decision',summary['decision'])
    for i,(fr,record) in enumerate(zip(F,levels)):
        row=dict(problem=name,fraction=fr['fraction'],best_gain=G[i],chosen_gain=record['chosen']['gain'],loss=L[i],local_loss_fraction=L[i]/G[i],loss_share=L[i]/sum(L),gain_share=G[i]/sum(G),omit_one_ratio=(sum(L)-L[i])/(sum(G)-G[i]),grid_winner=record['best']['site'],heldout_challenger=record['heldout_challenger']['site'])
        rows.append(row)
        print('f %.2f | local %7.2f%% | loss share %6.2f%% | gain share %6.2f%% | omit %.4f%%'%(fr['fraction'],100*L[i]/G[i],100*row['loss_share'],100*row['gain_share'],100*row['omit_one_ratio']))
    a=profile(p5/f'A0_4_profile_{name}_B800.jsonl')
    b=profile(p6/f'A0_4_p0zero_profile_{name}_B800.jsonl')
    cov=profile(p3/f'A0_3a_coverage_{name}_B800.jsonl')
    z=profile(p6/f'A0_3b_snap_{name}_B800.jsonl')
    for k in ['n_unique','n_exact_evals','n_eligible','n_admitted','n_seq_rep','n_audits']:
        assert b[k]==z[k]
    for k in ['expert_logloss_G','expert_logloss_T','expert_logloss_agg']:
        chk(b[k],z[k])
    diff=b['expert_logloss_T']-b['expert_logloss_G']
    assert diff<0 and b['fit_nonconverged_count']==0
    agg=-math.log((math.exp(-b['expert_logloss_T'])+math.exp(-b['expert_logloss_G']))/2)
    chk(agg,b['expert_logloss_agg'])
    nfits+=b['n_tail_fits']
    p5times.append(a['elapsed']);finaltimes.append(b['elapsed'])
    if name!='RZ':pred_acq+=sum(a['wall_breakdown'][k] for k in ['candidate_pred','acquisition'])
    print('T-G',diff,'T loss snapshot/final',z['expert_logloss_T'],b['expert_logloss_T'])
    print('A0.3a/p5/final uniques',cov['n_unique'],a['n_unique'],b['n_unique'],'exact calls p5/final',a['n_exact_evals'],b['n_exact_evals'])
    rep=jsonl(p3/f'A0_1_parent_{name}_B300.jsonl')[1]['A0.1']
    assert rep['identical'] and rep['rank_inversions']==0 and rep['max_opening_score_error']<=1e-9
assert nfits==2301
print('\nTail fits',nfits,'initial replay summaries checked.')
parent=[json.loads(p.read_text())['total_sec'] for p in (batch/'hpc_profiles').glob('parent*json')]
assert len(parent)==3
print('parent',mean(parent),'p5',mean(p5times),'final contended',mean(finaltimes))
print('P5 seconds to remove',sum(p5times)-300,'fraction ED/MG pred+acq',(sum(p5times)-300)/pred_acq)
print('Naive scaling ONLY, not a time estimator',mean(t/s for t,s in zip(finaltimes,[1.71,1.75,5.73])))
print('Dossier scramble-0 rounded contrasts, units 1e-6')
v=[197.72-286.18,196.26-283.82,561.06-381.61,748.28-364.48]
print('baseline, objective, feasibility, interaction, total',v[0],v[1]-v[0],v[2]-v[0],v[3]-v[2]-v[1]+v[0],v[3])
print('Raw holdout vectors are absent. Fieller confidence limits are read from compact reports, not re-estimated.')
if len(sys.argv)>2:
    with open(sys.argv[2],'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

