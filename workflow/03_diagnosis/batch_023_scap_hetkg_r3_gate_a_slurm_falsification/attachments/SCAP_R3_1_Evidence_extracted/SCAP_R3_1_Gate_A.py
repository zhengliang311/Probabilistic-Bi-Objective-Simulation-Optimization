"""Check one complete Gate A summary or a local replay directory.
python -W error SCAP_R3_1_Gate_A.py path_to_summary_or_folder
This does not replace receipt verification, timing, seed or channel-level audits.
Historical modes validate input digests. Use original uploaded summary bytes.
"""
from pathlib import Path
import argparse,hashlib,json,math
from statistics import mean
SEEDS=list(range(100,105))
CELLS=['Microgrid-BESS-24|B800','Het-RZDT2|B300','HD-Nonlin-20|B500','HD-Spectral-30|B500','Homo-Null-20|B800','ED-Staff-24|B300']
OLD={'gate_a_r3_imm':('c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2','3c38f845111f589d57a7eee5619b91d2c3cb61c01a60c0c202fe5db98d3edd94'),
     'gate_a_r3_hor':('ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b','97b6d5666d4226e58b658976fe6774a433e8d7b44c38d5479f6d60dc652e81b5')}
CAND={'fixed':'51f059b3179398677ad4f7d748277045da5359a0fcc6198485a5ee4dbf573807',
      'adaptive':'68762d221669f60cd1933dea7434e446f4f1d52dffd8e371217716f1ff765665'}
FULL='SCAP-C'
CONTROL=FULL+'-NoCrossSiteVar'
def require(ok,why):
    if not ok: raise ValueError(why)
def pull(path):
    local=path.is_dir()
    rows={}
    if local:
        require(len(list(path.glob('*.json')))==50,'exactly 50 local case files required')
        source=set()
    else:
        raw=path.read_bytes()
        data=json.loads(raw)
        c=data['certificate']
        phase=c['phase']
        if phase in OLD:
            core,sig=OLD[phase]
            require(hashlib.sha256(raw).hexdigest()==sig,'historical summary bytes')
        else:
            require(phase=='gate_a_r3_1','phase')
            core=CAND['adaptive']
        require(c['scap_source_sha256']==core and c['complete'] is True and not c['errors'] and c['missing_count']==0
                and c['valid_receipts']==c['receipts_found']==c['expected_shards']==10 and
                c['valid_items']==c['expected_items']==50,'certificate')
        require(set(data['cells'])==set(CELLS),'scope')
    for j,k in enumerate(CELLS):
        name,n=k.split('|B')
        methods=[FULL,CONTROL] if j in (0,2,3,4) else [FULL]
        if not local:
            cell=data['cells'][k]
            require((cell['problem'],cell['budget'])==(name,int(n)) and set(cell['methods'])==set(methods),k)
        for m in methods:
            if local:
                tag='Full' if m==FULL else 'NoCross'
                a=[]
                for s in SEEDS:
                    x=json.loads((path/f'{j}-{s}-{tag}.json').read_bytes())
                    require((x['problem'],x['N'],x['arm'],x['seed'])==(name,int(n),tag,s),k)
                    source.add(x['source'])
                    require(m==FULL or x['cross']==0,'leak')
                    a.append(x)
                arc=mean(r['arch'] for r in a) if j not in (0,5) else None
                dual=sum(r['dual'] for r in a) if j==1 else None
                obs=[(r['U'],r['HV'],r['CVR']) for r in a]
                pairs=mean(r['pairs'] for r in a)
                repeats=mean(r['repeat_calls'] for r in a)
            else:
                z=cell['methods'][m]
                tel=data['mechanism_telemetry']['cells'][k][m]
                require(z['n']==5 and set(z['per_seed'])==set(map(str,SEEDS)),k)
                require(z['hv_disp_unit']==('physical_hv' if j in (0,5) else 'hv_ratio'),k)
                require(0<=tel['max_mix_loss_identity_err']<1e-9 and 0<z['max_slate_size_max']<=63,'integrity')
                require(m==FULL or z['cross']==0,'NoCross propagation')
                vals=['u_cov','hv_disp','cvr','hv_raw']
                obs=[tuple(z['per_seed'][str(s)][field] for field in vals) for s in SEEDS]
                for i,field in enumerate(vals):
                    require(abs(mean(v[i] for v in obs)-z[field])<1e-10 and all(math.isfinite(v[i]) for v in obs),k+' '+field)
                require(j in (0,5) or abs(z['hv_ratio']-z['hv_disp'])<1e-10,k+' unit')
                arc,dual=z['archive_oracle_hv_ratio'],tel['dual_island_seeds']
                pairs,repeats=z['pairs'],tel['optional_repeat_calls_mean']
            require(all(math.isfinite(u+h+c) and 0<=c<=1 and h>=0 for u,h,c,*_ in obs),k)
            if j not in (0,5):
                require(math.isfinite(arc) and arc>=mean(v[1] for v in obs)-1e-9,k+' archive')
            rows[j,m]=(obs,arc,dual,pairs,repeats)
    if local:
        require(len(source)==1 and next(iter(source)) in CAND.values(),'mixed or unknown sources')
        print('LOCAL ONLY',next(iter(source)))
    else:print(phase,core)
    return rows,local or phase in OLD
def assess(rows):
    passed=[]
    for j,k in enumerate(CELLS):
        obs,arc,dual,pairs,repeats=rows[j,FULL]
        u,h,c=[mean(r[i] for r in obs) for i in range(3)]
        n=sum(r[1]>0 for r in obs)
        if j==0:ok=u>0 and c<=.25 and n>=4
        elif j==1:ok=h>=.96 and dual>=4
        elif j in (2,3):ok=arc>=(.98 if j==2 else .955) and c<=.10
        elif j==4:ok=c<=.10
        else:ok=u>=.15 and n==5
        passed.append(ok)
        print(k,'PASS' if ok else 'FAIL',f'U {u:.6f} HV {h:.6f} CVR {c:.6f} served {n} archive {arc} dual {dual} pairs {pairs} repeat_calls {repeats}')
    gaps={}
    for j in (0,2,3,4):
        a,b=[rows[j,m][0] for m in (FULL,CONTROL)]
        gaps[j]=[x[0]-y[0] for x,y in zip(a,b)]
        print(CELLS[j],'Full-NoCross',round(mean(gaps[j]),7),'positive',sum(t>0 for t in gaps[j]))
    byseed=[mean(gaps[j][i] for j in (0,2,3)) for i in range(5)]
    loso=[mean(byseed[:i]+byseed[i+1:]) for i in range(5)]
    print('heterogeneous',round(mean(byseed),7),'min LOSO',round(min(loso),7),'positive seed averages',sum(x>0 for x in byseed))
    print('OUTCOMES',sum(passed),'/6. Channel crossings and independent raw receipts still required.')
    return all(passed) and mean(byseed)>0
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path)
    args=ap.parse_args()
    rows,diagnostic=pull(args.source)
    ok=assess(rows)
    if not ok:
        print('HOLD')
        if not diagnostic:raise SystemExit(1)
