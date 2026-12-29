"""Within-site contrasts from the registered 36 paid minimax initializations only.
Usage: python -B V71_Anchor_Correlation.py /path/to/repo at edd602c.
"""
from pathlib import Path
import os,sys,hashlib,json
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
sys.dont_write_bytecode=True
if not __debug__:raise RuntimeError('Assertions required')
import numpy as np
proj=Path(sys.argv[1]).resolve()/'s_hetmoo_2026'
src=json.loads((proj/'cluster/fh_hetkg_v7_dev_20261227/SOURCE_MANIFEST_SHA256.json').read_text())
assert src['v7_source_sha256']=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
for f in list((proj/'s_hetmoo_v7').glob('*.py'))+[proj/x for x in ('s_hetmoo_v3/fh_chv_kg.py','phase0_tan_errata/problems.py','engineering_cases/ed_staffing_24.py','engineering_cases/microgrid_bess_24.py','data/caiso_2024/caiso_2024_hourly_sp15.csv')]:
    assert hashlib.sha256(f.read_bytes()).hexdigest()==src[f.relative_to(proj).as_posix()]
sys.path.insert(0,str(proj))
from s_hetmoo_v7 import optimizer_v7 as opt
from engineering_cases.ed_staffing_24 import EDStaffing24Problem
from engineering_cases.microgrid_bess_24 import MicrogridBESS24Problem
out={}
for name,p in [('ED',EDStaffing24Problem()),('MG',MicrogridBESS24Problem())]:
    rows=[]
    for seed in range(100,105):
        sim,rng,_=map(np.random.default_rng,np.random.SeedSequence(seed).spawn(3))
        X=opt._initial(p,opt.FHHetKGConfig(total_budget=300),rng,opt.projection_lattice(p))
        assert len(X)==36
        first={}
        for x in X:
            y=p.simulate(x,sim)
            if tuple(x) in first:rows.append(y-first[tuple(x)])
            else:first[tuple(x)]=y
    d=np.stack(rows)
    assert len(d)==30
    if name=='ED':assert np.all(d[:,0]==0.)
    out[name]=dict(n_pairs=len(d),correlations={f'{i+1},{j+1}':np.corrcoef(d[:,i],d[:,j])[0,1] for j in (1,2) for i in range(j) if d[:,i].std()>0})
print(json.dumps(out,indent=2,allow_nan=False))
