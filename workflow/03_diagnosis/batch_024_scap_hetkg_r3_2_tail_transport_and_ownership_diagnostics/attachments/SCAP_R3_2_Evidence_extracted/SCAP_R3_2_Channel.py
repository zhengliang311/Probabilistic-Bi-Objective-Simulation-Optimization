"""Read-only matched channel intervention at c41900a. Run at repo root.
python -W error SCAP_R3_2_Channel.py P4_O2_exact 2 102 both
Arms are CombinedAdaptive, P4_O2_exact, F2_O2_exact or F2_O2. Cases 2 and 3 only.
"""
import os,sys,json,hashlib
from pathlib import Path
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
sys.path.insert(0,str(Path.cwd()/'workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen'))
import run_f2_o2_factorial as F
C,B,np=F.C,F.B,F.np
F.FACT_ARMS['CombinedAdaptive']='O1_exact'
arm,cell,seed,mode=sys.argv[1:5]
j,s=int(cell),int(seed)
if j not in B.HD or s not in B.SEEDS: raise ValueError('HD dev only')
allowed={'both':(0,1,2),'none':(),'G':(2,),'obj':(0,1)}[mode]
r=C.configure(arm) if arm=='P4_O2_exact' else F.configure_f2(arm)
name,N=B.CELLS[j]
prob=B.build_synthetic_suite()[name]
old=r['Variance']._screen
commits=[]
def screen(self,o,U,ids,k,t,root,refresh):
    if o not in allowed:return
    prev=set(self.trees[o])
    old(self,o,U,ids,k,t,root,refresh)
    for node in set(self.trees[o])-prev:
        commits.append(dict(o=o,node=node,axis=int(self.trees[o][node][0]),cut=float(self.trees[o][node][1]),
                            contrast_count=len(k),test=int(self.tests[o])))
r['Variance']._screen=screen
end={}
def report(a,model,var,event):
    if int(a.n.sum())==N:
        end.update(splits=[len(t) for t in var.trees],slopes=[len(ch.theta)-len(ch.labels) for ch in var.channels])
    return B.acq.report(a,model,var,event)
r['report']=report
o=r['optimize'](B.runner.BlackBoxProblem(prob),N,'SCAP-C',s)
assert sum(b['cost'] for b in o['actions'])==N
trajectory=[]
idx=0
for b in o['actions']:
    idx+=b['cost']>1
    for a in commits:
        if idx==a['contrast_count'] and 'call' not in a:
            a['call']=b['step']+b['cost']
    trajectory.append([b['step'],b['cost'],hashlib.sha256(str(b['x']).encode()).hexdigest()[:20]])
assert len(commits)==o['n_splits_accepted']
ref=B.SUMMARY['cells'][f'{name}|B{N}']['methods']['SCAP-C']
metrics=B.evaluate(j,s,prob,o,ref)
print(json.dumps(dict(arm=arm,case=j,seed=s,mode=mode,commits=commits,**metrics,**end,
                      pairs=o['n_fresh_pairs'],unique=o['n_unique'],trajectory=trajectory),
                 allow_nan=False,default=lambda x:x.tolist()))
