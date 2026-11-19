"""Independent provenance and exact-structure audit of the fixed curved panel.

Only standard-library exact arithmetic is used. Production probability and
integration modules are neither imported nor executed; historical integrals
are read, never recomputed. The separate mathematical audit checks enclosures.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORLDS = ((F(-1,20), F(3,5)), (F(-1,20), F(7,5)),
          (F(1,5), F(3,5)), (F(1,5), F(7,5)))
BUDGETS = (12,24,32)
KAPPAS = (F(1,200), F(1,100), F(1,50), F(3,100), F(1,20))
RHOS = (F(1,2), F(4,5), F(9,10), F(1))
ZPLUS = F(1281551565545,10**12)
CRITICALS = {12:(F(22009851601,10**10),F(38157482522,10**10)),
             24:(F(20686576105,10**10),F(116885519224,10**10)),
             32:(F(20395134464,10**10),F(175387385814,10**10))}
INPUT_FILES = (
    'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json',
    'outputs/constructive_attainment_diagnostic/results.json',
    'reviews/location_scale_margin_quality_diagnostic.json',
    'reviews/margin_existing_sources_check_20260909.json',
)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probability_pair(value):
    assert isinstance(value,list) and len(value)==2
    lower,upper=map(F,value)
    assert 0<=lower<=upper<=1
    return lower,upper


def public_problem():
    means,scales,objectives=[],[],[]
    for i in range(8):
        for j in range(4):
            u,r=F(i,7),F(j,3)
            means.append(-F(31,50)-F(13,100)*r+F(3,50)*u)
            scales.append(F(53,100)-F(9,50)*u-F(2,25)*r)
            objectives.append((F(1,20)+F(3,4)*u+F(3,20)*r,
                               F(1,20)+F(3,4)*(1-u)+F(3,20)*r))
    order=tuple(sorted(range(32),key=lambda key:(scales[key]**2,key)))
    precisions={n:sum((1/scales[key]**2 for key in order[:n]),F(0)) for n in BUDGETS}
    return tuple(means),tuple(scales),tuple(objectives),order,precisions


def unique_map(rows,key):
    result={}
    for row in rows:
        identity=key(row)
        assert identity not in result, f'duplicate identity: {identity}'
        result[identity]=row
    return result


def audit_inputs(root=ROOT):
    kl_rows=read(root/INPUT_FILES[0])
    full_rows=read(root/INPUT_FILES[1])
    margin_data=read(root/INPUT_FILES[2])
    checked_margin=read(root/INPUT_FILES[3])
    assert len(kl_rows)==48 and len(full_rows)==60
    quality_rows=[row for row in full_rows if row['kind']=='quality']
    nonempty_rows=[row for row in full_rows if row['kind']=='nonempty']
    assert len(quality_rows)==48 and len(nonempty_rows)==12
    key=lambda row:(row['world'],row['budget'],F(row['rho']))
    kl=unique_map(kl_rows,key)
    full=unique_map(quality_rows,key)
    expected={(w,n,rho) for w in range(4) for n in BUDGETS for rho in RHOS}
    assert set(kl)==set(full)==expected
    margin=unique_map(margin_data['rows'],lambda row:(row['world_index'],F(row['kappa'])))
    expected_margin={(w,kappa) for w in range(4) for kappa in (F(0),*KAPPAS)}
    assert len(margin_data['rows'])==24 and set(margin)==expected_margin
    check=unique_map(checked_margin['rows'],lambda row:(row['world'],F(row['kappa'])))
    assert checked_margin['status']=='passed' and set(check)==expected_margin
    for relative,expected_sha in checked_margin['source_hashes'].items():
        assert sha(root/relative)==expected_sha, f'historical margin source changed: {relative}'
    means,scales,objectives,order,precisions=public_problem()
    h0={world:F(margin[world,F(0)]['optimal_hypervolume_exact']) for world in range(4)}
    assert all(value>0 for value in h0.values())
    for (world,kappa),row in margin.items():
        assert (F(row['theta']),F(row['variance_multiplier']))==WORLDS[world]
        assert F(row['probability_requirement'])==F(9,10)+kappa
        old=check[world,kappa]
        assert tuple(map(F,old['source_parameter']))==WORLDS[world]
        assert F(old['h0_exact'])==h0[world]
        assert F(old['h_kappa_exact'])==F(row['optimal_hypervolume_exact'])
        assert old['feasible_keys']==row['feasible_keys']
        assert old['all_optimal_portfolios']==row['all_optimal_portfolios']
    for identity in expected:
        world,n,rho=identity
        k,c=kl[identity],full[identity]
        assert tuple(map(F,k['source_parameter']))==WORLDS[world]
        assert tuple(map(F,c['source_parameter']))==WORLDS[world]
        assert F(k['source_optimum_lower_exact'])==h0[world]==F(c['h0_upper_exact'])
        assert F(k['geometric_threshold_exact'])==rho*h0[world]==F(c['geometric_threshold_exact'])
        assert tuple(c['sampling_keys'])==order[:n]
        assert F(c['precision'])==precisions[n]
        upper=F(k['inversion']['success_probability_upper_exact'])
        assert 0<=upper<=1 and F(c['information_success_upper'])==upper
        lo,hi=probability_pair(c['coverage_event_probability_interval'])
        assert F(c['safe_event_success_lower'])==lo<=upper
        assert F(c['attainability_gap'])==upper-lo
        if k['selected_candidate_index'] is not None:
            cap=k['capacity']
            assert tuple(cap['largest_information_design_keys'])==order[:n]
            assert F(cap['top_precision_sum_exact'])==precisions[n]
    report={
        'status':'PASS', 'checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'audit_source_sha256':sha(Path(__file__)),
        'source_hashes':{rel:sha(root/rel) for rel in INPUT_FILES},
        'kl_quality_rows':48,'historical_full_rows':60,'historical_quality_rows_used':48,
        'historical_nonempty_rows_excluded':12,'fixed_margin_rows_including_zero':24,
        'expected_new_condition_rows':240,
        'worlds':[[str(x) for x in world] for world in WORLDS],
        'sample_sizes':list(BUDGETS),'positive_margins':[str(x) for x in KAPPAS],
        'quality_ratios':[str(x) for x in RHOS],
        'public_sampling_order':list(order),
        'precisions':{str(n):str(value) for n,value in precisions.items()},
        'source_H0_exact':{str(w):str(value) for w,value in h0.items()},
        'public_designs':32,'new_simulation_calls':0,'observed_response_reads':0,
        'historical_integrals_recomputed':0,'new_CDF_enclosures_computed':0,
        'scope':'Exact identity/source/H0/threshold/order/precision checks only; no panel result or probability enclosure audit yet.'}
    return report,kl,full,margin


def write_new(path,value):
    path=path.resolve()
    if path.exists():
        raise ValueError('Choose a new audit output; previous records are immutable')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8') as handle:
        handle.write(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs-only',action='store_true',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.resolve().exists():
        raise ValueError('Choose a new audit output')
    report,_,_,_=audit_inputs()
    write_new(args.output,report)
    print(json.dumps({'status':report['status'],'expected_new_condition_rows':240,
                      'historical_integrals_recomputed':0},ensure_ascii=False))


if __name__=='__main__':
    main()
