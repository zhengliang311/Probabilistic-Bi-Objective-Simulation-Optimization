"""Reaggregate saved complete results only; no response/CDF/producer imports."""
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/regression_information_ablation'
OUTPUT=ROOT/'reviews/regression_information_interpretation_numeric_check.json'
ARMS=('known_slopes_ellipsoid','unknown_slopes_ellipsoid')
RHOS=('1/2','4/5','9/10','1')


def load(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUTPUT.exists(): raise FileExistsError(OUTPUT)
    rows=load(SOURCE/'results.json');summary=load(SOURCE/'summary.json')
    info=load(SOURCE/'information.json');cal=load(SOURCE/'calibration.json')
    index={(r['world_index'],r['arm'],r['budget'],r['seed']):r for r in rows}
    assert len(rows)==len(index)==1152
    expected={(w,a,n,s) for w in range(3) for a in ARMS for n in (60,240,960) for s in range(64)}
    assert set(index)==expected
    cells=[]
    for cell in summary['cells']:
        w,a,n=cell['world_index'],cell['arm'],cell['budget']
        batch=[index[w,a,n,s] for s in range(64)]
        counts={rho:sum(r['safe_quality_success'][rho] for r in batch) for rho in RHOS}
        assert counts=={rho:cell['success'][rho]['count'] for rho in RHOS}
        for label in ('unsafe','empty'):
            assert sum(r[label] for r in batch)==cell[label]['count']
        for r in batch:
            hv=F(r['relative_hypervolume_exact'])
            assert r['safe_quality_success']=={rho:not r['unsafe'] and not r['empty'] and hv>=F(rho) for rho in RHOS}
        for field in ('relative_hypervolume','mean_surface_rmse_diagnostic','mean_surface_max_abs_error_diagnostic','accepted_count'):
            assert math.isclose(math.fsum(r[field] for r in batch)/64,cell['mean_'+field],rel_tol=1e-13,abs_tol=1e-14)
        branches=Counter()
        for r in batch: branches.update(r['support_branch_counts'])
        assert dict(branches)==cell['support_branch_counts']
        cells.append({'world_index':w,'arm':a,'budget':n,'success_counts':counts,'unsafe':cell['unsafe']['count'],
                      'empty':cell['empty']['count'],'mean_relative_hypervolume':cell['mean_relative_hypervolume']})
    assert len(cells)==18
    for p in summary['paired_knowledge_comparisons']:
        differences=[int(index[p['world_index'],ARMS[1],p['budget'],s]['safe_quality_success'][p['rho']])
                     -int(index[p['world_index'],ARMS[0],p['budget'],s]['safe_quality_success'][p['rho']]) for s in range(64)]
        assert (differences.count(1),differences.count(-1),differences.count(0))==(p['unknown_only_success'],p['known_only_success'],p['same_outcome'])
        assert F.from_float(p['paired_difference_unknown_minus_known'])==F(sum(differences),64)
    for p in summary['paired_budget_comparisons']:
        differences=[int(index[p['world_index'],p['arm'],p['high_budget'],s]['safe_quality_success'][p['rho']])
                     -int(index[p['world_index'],p['arm'],p['low_budget'],s]['safe_quality_success'][p['rho']]) for s in range(64)]
        assert (differences.count(1),differences.count(-1),differences.count(0))==(p['improved'],p['worsened'],p['same'])
    assert len(summary['paired_knowledge_comparisons'])==36 and len(summary['paired_budget_comparisons'])==48
    diagnostic=[]
    for row in info:
        a,n=row['arm'],row['budget']
        hmean=F(row['mean_prediction_variance_factor_exact']);hmax=F(row['maximum_prediction_variance_factor_exact'])
        k=F(cal[a][str(n)]['ellipsoid_coefficient_upper'])
        diagnostic.append({'arm':a,'budget':n,'mean_h_exact':str(hmean),'max_h_exact':str(hmax),
                           'sqrt_mean_h_diagnostic':math.sqrt(float(hmean)),
                           'unclipped_mean_halfwidth_at_S_squared_1_and_mean_h':math.sqrt(float(k*hmean)),
                           'unclipped_mean_halfwidth_at_S_squared_1_and_max_h':math.sqrt(float(k*hmax))})
    result={'status':'PASS','scope':'Complete saved-result reaggregation and public design diagnostics; not a raw-response implementation audit',
        'source_hashes':{name:sha(SOURCE/name) for name in ('results.json','summary.json','information.json','calibration.json','protocol.json')},
        'records':len(rows),'cells_checked':18,'quality_counts_checked':72,'knowledge_pairs_checked':36,'budget_pairs_checked':48,
        'empty_recommendations':sum(r['empty'] for r in rows),'empty_parameter_intersections':sum(r['empty_parameter_intersection'] for r in rows),
        'ambiguous_numeric_designs':sum(r['ambiguous_numeric_designs_abstained'] for r in rows),
        'fallback_designs':sum(r['support_branch_counts'].get('conservative_prior_cauchy_outer',0) for r in rows),
        'unsafe_records':[{'run_id':r['run_id'],'arm':r['arm'],'budget':r['budget']} for r in rows if r['unsafe']],
        'cells':cells,'public_halfwidth_diagnostics':diagnostic,'new_random_responses':0,'raw_response_records_read':0,
        'statistical_scope':'same-data post-development-selection descriptive analysis; no selection-adjusted confidence claim',
        'audit_source_sha256':sha(Path(__file__))}
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('status','records','cells_checked','empty_recommendations','empty_parameter_intersections','fallback_designs')},indent=2))
    print(json.dumps([x for x in diagnostic if x['budget']==960],indent=2))


if __name__=='__main__': main()
