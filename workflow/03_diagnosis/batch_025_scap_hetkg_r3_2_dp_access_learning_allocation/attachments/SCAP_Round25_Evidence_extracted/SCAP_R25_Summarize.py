"""Read the local Linux replay rows, with missing panels always explicit."""
import json, os
from pathlib import Path
from statistics import mean
from SCAP_R25_Ledger import validate, CELLS, SEEDS, paired, BATCH, FILES
from collections import Counter
def main():
    repo=Path(os.getenv('SCAP_ROOT','R25'))
    old={(r['arm'],r['cell'],r['mode'],r['seed']):r for f in FILES for r in json.loads((repo/BATCH/f).read_bytes())['runs']}
    rows={}
    for f in sorted(Path("rows25").glob("*.json")):
        r=json.loads(f.read_bytes())
        key=(f.name.split('_')[0],r['cell'],r['mode'],r['seed'])
        assert key not in rows and f.stem=='_'.join(map(str,key))
        validate(r)
        rows[key]=r
    result={}
    for a in sorted({t[0] for t in rows}):
        data=result[a]={}
        def panel(c,m='Full'):
            return [rows[(a,c,m,s)] for s in SEEDS if (a,c,m,s) in rows]
        rr=[v for k,v in rows.items() if k[0]==a]
        data['n']=len(rr)
        assert len(set(r.get('sha') for r in rr))==1
        data['core']=rr[0].get('sha')
        data['loc']=rr[0].get('loc')
        diff=[]
        for x in rr:
            t=old.get(tuple(x[k] for k in ('arm','cell','mode','seed')))
            if t is None:continue
            if any(abs(x[k]-t[k])>1e-10 for k in ('hv_disp','u_cov','cvr')+(() if x['arch'] is None else ('arch',))):
                diff.append([x['cell'],x['mode'],x['seed'],x['u_cov']-t['u_cov'],x['hv_disp']-t['hv_disp'],x['cvr']-t['cvr']])
        data['metric_drift']=diff
        cells=data['cells']={}
        for c in range(6):
            p=panel(c)
            if len(p)!=5: continue
            m=cells[c]={k:mean(x[k] for x in p) for k in ['u_cov','hv_disp','arch','cvr','unique','repeat_calls'] if p[0][k]!=None}
            m.update(dual=sum(x['dual'] or 0 for x in p),pos=sum(x['pos_hv'] for x in p),splits=[sum(x['splits'][i] for x in p) for i in range(3)],by_seed=[x['hv_disp'] for x in p])
            if c==0:ok=m['pos']>=4 and m['u_cov']>0 and m['cvr']<=.25
            if c==1:ok=m['dual']>=4 and m['hv_disp']>=.96
            if c in (2,3):ok=m['arch']>=(.98 if c==2 else .955) and m['cvr']<=.10
            if c==4:ok=not sum(m['splits']) and m['cvr']<=.10
            if c==5:ok=m['u_cov']>=.15 and m['pos']==5
            m['pass']=ok
        data['pass_count']=sum(s['pass'] for s in cells.values())
        for contrast,mode,idx in [('DX','NoCross',[0,2,3]),('DP','NoSplit',[2,3])]:
            if all(len(panel(i))==len(panel(i,mode))==5 for i in idx):
                diffs=[[x['u_cov']-y['u_cov'] for x,y in zip(panel(i),panel(i,mode),strict=True)] for i in idx]
                data[contrast]={'pooled':paired([mean(z) for z in zip(*diffs,strict=True)]),'cells':[paired(z) for z in diffs]}
        data['all_gates']=(data['pass_count']==6 and cells[2]['splits'][2]+cells[3]['splits'][2]>=1 and all(k in data and min(data[k]['pooled'][t] for t in ('mean','min_loso'))>0 for k in ('DX','DP')))
    print(json.dumps(result,indent=1,allow_nan=False))
if __name__=='__main__':main()
