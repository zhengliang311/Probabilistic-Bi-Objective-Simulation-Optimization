"""Linux or Windows diagnostic at c41900a. Run at repository root.
python -W error SCAP_R3_2_Drift.py run 5 104 Full > output.json
python -W error SCAP_R3_2_Drift.py diff first.json second.json
No fitting or decision rule is changed. Entries are in the order of optional decision states.
"""
import os,sys,platform,hashlib,json
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
if sys.argv[1]=='diff':
    a,b=[json.loads(Path(p).read_bytes()) for p in sys.argv[2:4]]
    assert a['key']==b['key']
    print(a['key'])
    print(a['environment'],b['environment'])
    for k in a['trace'][0]:
        for row,col in zip(a['trace'],b['trace']):
            if row[k]!=col[k]:
                print('first mismatch',k,row['paid_calls'],col['paid_calls'],str(row[k])[:105],str(col[k])[:105])
                break
    if len(a['trace'])!=len(b['trace']):print('trace lengths',len(a['trace']),len(b['trace']))
    print('metrics',a['metrics'],b['metrics'])
    sys.exit()
if sys.argv[1]!='run':raise ValueError('run or diff required')
sys.path.insert(0,str(Path.cwd()/'workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation'))
import run_exp_b as B
from threadpoolctl import threadpool_info
j,s,m=int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
if j not in range(6) or s not in B.SEEDS or m not in ('Full','NoCross'):raise ValueError('dev only')
np=B.np
name,N=B.CELLS[j]
if j in B.BANKS:
    factory,det,_=B.BANKS[j]
    prob=factory()
else:prob,det=B.build_synthetic_suite()[name],None
def hashv(x):
    if isinstance(x,dict):return hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest()[:24]
    a=np.asarray(x)
    return hashlib.sha256(a.astype('<i8' if a.dtype.kind in 'uib' else '<f8').tobytes()).hexdigest()[:24]
tr=[]
def capture(state):
    opt=state['opt']
    H=state['H']
    M,L=opt.M,opt.L
    t2=opt.t**2
    v=M.diagonal()+t2*L.diagonal()
    single=v[:,None]-M*M/(M.diagonal()+opt.noise)
    pair=v[:,None]-M*M/(M.diagonal()+opt.noise/2)-t2[:,None]*L*L/(2+L.diagonal())
    base=opt.w@np.sqrt(v.clip(0))
    disc=opt.mass@opt.cover
    gain=base-opt.w@np.sqrt(single.clip(0))+disc
    if H>=2:gain=np.r_[gain,(base-opt.w@np.sqrt(pair.clip(0))+disc)/2]
    order=np.argsort(-gain,kind='stable')
    p=state['p']
    tr.append(dict(paid_calls=int(state['a'].n.sum()),axes=[ax.tolist() for ax in state['var'].axes],
           q=state['e'].q,scores=hashv(p),eligible=hashv(p>=.75),front=hashv(state['front']),
           pool=hashv(state['pool']),short=hashv(state['short']),new=hashv(state['new']),old=hashv(state['old']),
           X=hashv(state['X']),M=hashv(M),L=hashv(L),discovery=hashv(disc),
           after_draw=hashv(state['rng'].bit_generator.state),winner=int(order[0]),
           winner_x=hashv(state['X'][order[0]%opt.m]),cost=int(1+order[0]//opt.m),top=float(gain[order[0]]),
           gap=float(gain[order[0]]-gain[order[1]]) if len(order)>1 else None))
r,_=B.configure('Base',None,capture)
md='SCAP-C' if m=='Full' else 'SCAP-C-NoCrossSiteVar'
o=r['optimize'](B.runner.BlackBoxProblem(prob,det),N,md,s)
steps={x['step']:x for x in o['actions']}
for row in tr:
    step=steps[row['paid_calls']]
    row.update(kg=step.get('kg'),flip=step.get('kg_flip'),action=[step['cost'],hashv(step['x'])],observation=hashv(step['y']))
ref=B.SUMMARY['cells'][f'{name}|B{N}']['methods'][md]
metrics=B.evaluate(j,s,prob,o,ref)
env=dict(platform=platform.system(),python=platform.python_version(),numpy=np.__version__,scipy=B.scipy.__version__,
         blas=[{k:f.get(k) for k in ('internal_api','version','architecture','num_threads')} for f in threadpool_info()])
print(json.dumps(dict(key=[j,s,m],environment=env,metrics=metrics,trace=tr),allow_nan=False,default=lambda v:v.tolist()))
