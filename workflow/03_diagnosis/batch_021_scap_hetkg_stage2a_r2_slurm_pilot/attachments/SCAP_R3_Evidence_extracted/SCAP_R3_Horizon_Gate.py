"""Outcome gate only. Do not read blind records. Example
python SCAP_R3_Horizon_Gate.py stage2a_r2_summary.json SCAP_R2_Targets.csv
python SCAP_R3_Horizon_Gate.py stage2a_r2_summary.json SCAP_R2_Targets.csv stage2a_r3_summary.json
An optional --table PATH creates a new R2 eligibility/coverage audit CSV.
Raw receipts, probe replays, split channel and nested-run tests remain independent gates.
"""
import argparse,csv,hashlib,io,json,math
from pathlib import Path
from statistics import mean

SEEDS={str(i) for i in range(100,105)}
ARMS=('SCAP-A','SCAP-C')
REF='f5a6dc6c6911d65a424c367cd03c586c7839ceb802512a10f9213087d7ba0995'
CSV='f664d894d5fd378f352ebfe0e450147f89b3d74b9ab3531e257d972b143b0006'
CORE='ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b'
AREAS={'ED-Staff-24':1.55*1.50,'Microgrid-BESS-24':1.30*1.15,'HD-Spectral-30':1.50*1.80,'Het-RZDT2':1.20*1.50,
       'HD-Nonlin-20':1.30*1.60,'HD-Skewed-20':1.30*1.60,'Homo-Null-20':1.30*1.60}
def require(t,msg):
    if not t:
        raise ValueError(msg)

def read(path,h):
    raw=path.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==h,'Input differs from frozen '+path.name)
    return raw

def verify(data,targets):
    c=data['certificate']
    require(c['complete'] and not c['errors'] and c['missing_count']==0 and c['valid_items']==c['expected_items']==200
            and c['valid_receipts']==c['receipts_found']==c['expected_shards']==40,'certificate')
    require(set(data['cells'])==set(targets),'cell scope')
    for k,cell in data['cells'].items():
        t=targets[k]
        require((cell['problem'],cell['budget'])==(t['problem'],int(t['budget'])) and set(cell['methods'])==set(ARMS),k)
        for arm,m in cell['methods'].items():
            rows=m['per_seed']
            require(set(rows)==SEEDS and m['n']==5 and m['hv_disp_unit']==t['unit'],k+' rows')
            for field in ('u_cov','hv_disp','hv_raw','cvr'):
                vals=[r[field] for r in rows.values()]
                require(all(math.isfinite(x) for x in vals) and abs(mean(vals)-m[field])<1e-10,k+' '+field)
                if field=='cvr':
                    require(min(vals)>=0 and max(vals)<=1,'CVR')
                if field.startswith('hv'):
                    require(min(vals)>=0,'HV')
            b=(m['hv_raw']/AREAS[cell['problem']]-m['u_cov'])/3
            measured=data['mechanism_telemetry']['cells'][k][arm]['failed_only_coverage_area']
            require(b>=-1e-10 and abs(measured-b)<1e-10,'coverage unit mismatch')

def score(data,ref,targets,arm):
    issues,table,gaps,series=[],[],{},{}
    wins,prune=0,0
    for key,c in data['cells'].items():
        t=targets[key]
        p,N=c['problem'],c['budget']
        m=c['methods'][arm]
        u,hv=m['u_cov'],m['hv_disp']
        h=m['hv_raw']/AREAS[p]
        b=(h-u)/3
        n=sum(x['hv_raw']>0 for x in m['per_seed'].values())
        baseline=float(t['best_U']) if t['best_U'] else None
        hurdle=max(0,baseline) if baseline is not None else None
        win=hurdle is not None and u>hurdle and n>=3
        ceiling=hurdle is not None and h>hurdle and n>=3
        wins+=int(win)
        prune+=int(ceiling)
        floor=float(t['min_HV_display'])
        if p=='HD-Nonlin-20':
            floor=max(floor,.96 if N==300 else .98)
        if p=='HD-Spectral-30':
            floor=max(floor,.96)
        left=float(t['min_U'])
        flags={'U':u>left if t['strict_U']=='True' else u>=left,
               'HV':hv>=floor,'CVR':m['cvr']<=float(t['max_CVR']),'service':n>=int(t['min_positive_HV']),
               'downside':not t['min_seed_U'] or min(r['u_cov'] for r in m['per_seed'].values())>=float(t['min_seed_U'])}
        if not all(flags.values()):
            issues.append((key,[a for a,f in flags.items() if not f]))
        series.setdefault(p,{})[N]=u
        r2=ref['cells'][key]['methods']['SCAP-A']['per_seed']
        gaps[key]={s:r['u_cov']-r2[s]['u_cov'] for s,r in m['per_seed'].items()}
        scale=h/hv if hv>0 else None
        table.append(dict(arm=arm,cell=key,U=u,HV_display=hv,failed_only_b=b,feasible_normalized_h=h,
                          positive_seeds=n,best6=baseline,wins=win,can_win_pruning_only=ceiling,
                          required_HV_if_b_zero=hurdle/scale if hurdle is not None and scale else None,
                          required_HV_at_current_b=(hurdle+3*b)/scale if hurdle is not None and scale else None,
                          R3_min_HV=floor))
    adj=[(p,x,y,levels[y]-levels[x]) for p,levels in series.items() for x,y in zip(sorted(levels),sorted(levels)[1:])]
    require(len(adj)==13,'adjacent comparisons')
    drops=[d for d in adj if d[3]<-1e-12]
    if drops:
        issues.append(('standalone budget inversions',drops))
    loso=[mean(x[s] for x in gaps.values() for s in sorted(SEEDS-{j})) for j in sorted(SEEDS)]
    if min(loso)<=0:
        issues.append(('LOSO vs R2-A',min(loso)))
    if wins<13:
        issues.append(('wins below 13',wins))
    tr=data['mechanism_telemetry']['routes'][arm]
    if not (0<=tr['null_splits_total']<=2 and tr['non_null_splits_total']>0 and tr['max_mix_loss_identity_err']<1e-9):
        issues.append('split/mixture telemetry')
    for N in [300,500,800]:
        if data['mechanism_telemetry']['cells'][f'Het-RZDT2|B{N}'][arm]['dual_island_seeds']<4:
            issues.append(('dual-island',N))
    s=data['route_summary'][arm]
    if not (0<s['mean_wall_sec']<=90 and 0<s['max_wall_sec']<=300):
        issues.append('timing')
    print(arm,'wins',wins,'pruning ceiling',prune,'inversions',len(drops),'min LOSO',round(min(loso),6),
          'FAIL' if issues else 'OUTCOMES ONLY PASS')
    for x in issues:
        print(' ',x)
    return not issues,table

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('r2',type=Path)
    a.add_argument('targets',type=Path)
    a.add_argument('r3',type=Path,nargs='?')
    a.add_argument('--table',type=Path)
    args=a.parse_args()
    ref=json.loads(read(args.r2,REF))
    goals={r['problem']+'|B'+r['budget']:r for r in csv.DictReader(io.StringIO(read(args.targets,CSV).decode()))}
    verify(ref,goals)
    data=ref
    if args.r3:
        data=json.loads(args.r3.read_bytes())
        require(data['certificate']['scap_source_sha256']==CORE and data['certificate']['phase']=='stage2a_r3','freeze R3 hash and phase')
        verify(data,goals)
    else:
        print('R2 negative control only')
    result=[score(data,ref,goals,arm) for arm in ARMS]
    if args.table:
        require(not args.r3,'table requires R2 as negative control')
        rows=sum((r for _,r in result),[])
        with args.table.open('x',newline='') as f:
            out=csv.DictWriter(f,fieldnames=rows[0].keys())
            out.writeheader()
            out.writerows(rows)
    if args.r3 and not any(ok for ok,_ in result):
        raise SystemExit(1)
if __name__=='__main__':
    main()
