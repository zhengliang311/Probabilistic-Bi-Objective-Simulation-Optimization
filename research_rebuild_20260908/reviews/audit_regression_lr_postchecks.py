"""Exact supplementary checks of saved LR nonconvergence and paired risk grids.

No inference, optimization, calibration or response-value parsing is performed.
"""
from pathlib import Path
from fractions import Fraction as F
import argparse
import datetime
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/regression_joint_likelihood_serial')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();s=args.source
    if args.output.exists():raise FileExistsError(args.output)
    audit=read(ROOT/'reviews/regression_lr_output_independent_audit.json')
    assert audit['status']=='passed' and audit['results_sha256']==sha(s/'results.json')
    inputs=read(s/'statistical_inputs.json');results=read(s/'results.json');summary=read(s/'summary.json')
    index={(r['world_index'],r['seed'],r['budget']):r for r in results}
    expected={(w,seed,n) for w in range(3) for seed in range(64) for n in (60,240,960)}
    assert len(index)==len(results)==len(inputs)==576 and set(index)==expected
    assert {(c['world_index'],c['budget'],c['method']) for c in summary['cells']}=={
        (w,n,method) for w in range(3) for n in (60,240,960)
        for method in ('ellipsoid_and_variance_upper','joint_likelihood_region')}
    counts={'smaller':0,'equal':0,'larger':0};added=removed=0;items=[];pairs=[];min_d=max_d=None
    for item in inputs:
        identity=item['world_index'],item['seed'],item['budget'];row=index[identity]
        oldpath=ROOT/item['source_recommendation'];newpath=s/row['recommendation_path']
        assert sha(oldpath)==item['source_sha256'] and sha(newpath)==row['recommendation_sha256']
        old,new=read(oldpath),read(newpath)
        assert len(old['upper_risk_grid'])==len(new['upper_risk_grid'])==3125
        cell={'smaller':0,'equal':0,'larger':0}
        for key,(a,b) in enumerate(zip(new['upper_risk_grid'],old['upper_risk_grid'])):
            assert type(a) is int and type(b) is int
            d=a-b;name='smaller' if d<0 else 'larger' if d>0 else 'equal';cell[name]+=1;counts[name]+=1
            min_d=d if min_d is None else min(min_d,d);max_d=d if max_d is None else max(max_d,d)
            if not new['optimization_converged'][key]:
                detail={'path':newpath.relative_to(ROOT).as_posix(),'sha256':sha(newpath),
                    'world_index':identity[0],'seed':identity[1],'budget':identity[2],'key':key,
                    'upper_risk_grid':a,'lower_risk_grid':new['lower_risk_grid'][key],
                    'gap_grid':new['per_design_gap_grid'][key],'evaluations':new['evaluations_per_design'][key],
                    'tangents':new['tangent_counts_per_design'][key],
                    'accepted':key in new['accepted_keys'],'recommended':key in new['recommended_keys']}
                assert detail['lower_risk_grid']>0 and not detail['accepted'] and not detail['recommended']
                items.append(detail)
        oldset,newset=set(old['accepted_keys']),set(new['accepted_keys'])
        ad,rm=len(newset-oldset),len(oldset-newset);added+=ad;removed+=rm
        pairs.append({'world_index':identity[0],'seed':identity[1],'budget':identity[2],
            'risk_integer_sign_counts':cell,'newly_accepted':ad,'formerly_accepted_removed':rm})
    assert sum(counts.values())==1800000 and len(items)==audit['nonconverged_designs']
    result={'status':'passed','checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'audit_source_sha256':sha(Path(__file__)),'results_sha256':sha(s/'results.json'),
        'comparison_results_sha256':sha(s/'comparison_results.json'),'summary_sha256':sha(s/'summary.json'),
        'full_audit_sha256':sha(ROOT/'reviews/regression_lr_output_independent_audit.json'),
        'pairs_checked':576,'risk_integer_pairs_checked':1800000,'risk_integer_sign_counts':counts,
        'minimum_grid_difference':min_d,'maximum_grid_difference':max_d,
        'newly_accepted_design_entries':added,'formerly_accepted_removed_design_entries':removed,
        'nonconverged_designs':len(items),'accepted_nonconverged_designs':sum(x['accepted'] for x in items),
        'recommended_nonconverged_designs':sum(x['recommended'] for x in items),
        'all_nonconverged_lower_risk_integers_positive':all(x['lower_risk_grid']>0 for x in items),
        'nonconverged_records':items,'paired_rows':pairs,'summary_cell_identity_set_checked':True,
        'original_response_values_parsed':0,'sampler_calls':0,'new_inference_calls':0,
        'scope':'exact saved-integer comparisons, not confidence-set inclusion or a method-dominance theorem; a positive valid lower risk bound prevents robust acceptance under the same LR set even if optimization is refined'}
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','risk_integer_sign_counts','nonconverged_designs','formerly_accepted_removed_design_entries')}))

if __name__=='__main__':main()
