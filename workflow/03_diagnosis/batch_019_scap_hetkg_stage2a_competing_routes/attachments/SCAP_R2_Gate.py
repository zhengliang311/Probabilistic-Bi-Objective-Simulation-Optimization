"""SCAP R2 dev-only outcome gate. Run on batch_019 and compatible R2 summary files.
  python SCAP_R2_Gate.py path/to/stage2a_summary.json --csv SCAP_R2_Targets.csv
  python SCAP_R2_Gate.py path/to/stage2a_summary.json path/to/r2_summary.json
This checks common summary fields, not raw receipts or mechanism telemetry. A pass
still needs the engineering and mechanism gates in SCAP_R2_Review.md.
"""
from pathlib import Path
from statistics import mean
import argparse, csv, hashlib, json, math

R1_SHA='b53a9257952d56c5e4d7e0010e324cec7cf51cd4bfb51db9249081906510377e'
KEYS=[str(i) for i in range(100,105)]
OPS=('ED-Staff-24','Microgrid-BESS-24')
HV={
    'Het-RZDT2':(.960,.975,.985),
    'HD-Nonlin-20':(.940,.950,.950),
    'HD-Skewed-20':(.920,.940,.940),
    'HD-Spectral-30':(.890,.920),
    'Homo-Null-20':(.935,.945,.950),
    'ED-Staff-24':(.440,.530,.580),
    'Microgrid-BESS-24':(.005,.012,.017),
}

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def verify(m):
    rows=m['per_seed']
    check(m['n']==5 and set(rows)==set(KEYS),'expected dev seeds 100 through 104 only')
    for key in ('u_cov','hv_raw','hv_disp','cvr'):
        x=[rows[s][key] for s in KEYS]
        check(all(math.isfinite(a) for a in x) and abs(m[key]-mean(x))<1e-10,key+' mean mismatch')
        if key=='cvr':
            check(min(x)>=0 and max(x)<=1,'invalid CVR')
        if key.startswith('hv'):
            check(min(x)>=0,'invalid HV')
    return rows

def target(c):
    p,B=c['problem'],c['budget']
    j=(300,500,800).index(B)
    a=c['methods']['SCAP-A']['u_cov']
    base=c['frozen_baselines']
    check(len(base) in (0,6) and c['has_all_6_baselines']==bool(base),'baseline count')
    winner=max(base,key=lambda k:base[k]['u_cov']) if base else None
    b=base[winner]['u_cov'] if base else None
    u=a+.6*max(0,b-a) if base else a
    cv,n,worst=.10,5,None
    if p=='Het-RZDT2':
        u,cv=b,.03
    if p==OPS[0]:
        u,cv,worst=(.150,.229,.250)[j], (.15,.05,.08)[j],-.05
    if p==OPS[1]:
        u,cv,n,worst=(.003,.008,b)[j],(.50,.30,.25)[j],(3,4,4)[j],-.01
    return dict(problem=p,budget=B,R1_A_U=a,R1_C_U=c['methods']['SCAP-C']['u_cov'],
                best_frozen=winner,best_U=b,min_U=u,strict_U=p=='Het-RZDT2' or (p==OPS[1] and j==2),
                min_HV_display=HV[p][j],unit=c['methods']['SCAP-A']['hv_disp_unit'],
                max_CVR=cv,min_positive_HV=n,min_seed_U=worst)

def evaluate(ref,data,route):
    wins=0
    issues=[]
    deltas={}
    for key,c in ref['cells'].items():
        t=target(c)
        d=data['cells'][key]
        check((d['problem'],d['budget'])==(t['problem'],t['budget']),key)
        m=d['methods'][route]
        check(m['hv_disp_unit']==t['unit'],'HV units mismatch')
        rows=verify(m)
        n=sum(x['hv_raw']>0 for x in rows.values())
        worst=min(x['u_cov'] for x in rows.values())
        u=m['u_cov']
        win=t['best_U'] is not None and u>max(0,t['best_U']) and n>=3
        wins+=int(win)
        criteria={'U': u>t['min_U'] if t['strict_U'] else u>=t['min_U'],
                  'HV':m['hv_disp']>=t['min_HV_display'],'CVR':m['cvr']<=t['max_CVR'],
                  'nonzero':n>=t['min_positive_HV'],
                  'downside':t['min_seed_U'] is None or worst>=t['min_seed_U']}
        bad=[k for k,v in criteria.items() if not v]
        if bad:
            issues.append((key,bad))
        r=c['methods']['SCAP-A']['per_seed']
        deltas[key]={s:rows[s]['u_cov']-r[s]['u_cov'] for s in KEYS}
    loso=[mean(d[s] for d in deltas.values() for s in KEYS if s!=omit) for omit in KEYS]
    if wins<12:
        issues.append(('positive wins',wins))
    if min(loso)<=0:
        issues.append(('minimum leave-one-seed-out gain',min(loso)))
    stat=data['route_summary'][route]
    if not (0<stat['mean_wall_sec']<=90 and 0<stat['max_wall_sec']<=300):
        issues.append(('runtime','outside limits'))
    null=sum(data['cells'][k]['methods'][route]['splits']*5 for k in deltas if k.startswith('Homo-Null-20|'))
    if not (0<=null<=2+1e-9):
        issues.append(('null splits',null))
    print(route, 'positive wins',wins,'of 17, min LOSO',round(min(loso),6),
          'SUMMARY FAIL' if issues else 'SUMMARY PASS ONLY')
    for failure in issues:
        print('  ',*failure)
    return not issues

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('r1',type=Path)
    parser.add_argument('r2',nargs='?',type=Path)
    parser.add_argument('--csv',type=Path)
    args=parser.parse_args()
    raw=args.r1.read_bytes().replace(b'\r\n',b'\n')
    check(hashlib.sha256(raw).hexdigest()==R1_SHA,'Use the pinned batch_019 summary')
    ref=json.loads(raw)
    table=[]
    for c in ref['cells'].values():
        for m in c['methods'].values():
            verify(m)
        table.append(target(c))
    check(len(table)==20 and sum(t['best_U'] is not None for t in table)==17,'reference scope')
    if args.csv:
        with args.csv.open('x',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=table[0])
            w.writeheader()
            w.writerows(table)
    data=json.loads(args.r2.read_bytes()) if args.r2 else ref
    if args.r2:
        check(data['cells'].keys()==ref['cells'].keys(),'R2 cell scope')
        cert=data['certificate']
        check(cert['complete'] and not cert['errors'] and cert['missing_count']==0 and
              cert['expected_items']==cert['valid_items']==200 and
              cert['expected_shards']==cert['valid_receipts']==cert['receipts_found']==40,
              'R2 certificate or shard count')
        check(all(set(c['methods'])=={'SCAP-A','SCAP-C'} for c in data['cells'].values()),'route set')
    else:
        print('R1 negative control only')
    passes=[evaluate(ref,data,'SCAP-'+r) for r in 'AC']
    if args.r2 and not any(passes):
        raise SystemExit(1)
if __name__=='__main__':
    main()
