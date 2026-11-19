"""Same-family LR comparison using audited outward sufficient statistics.

No raw responses are parsed, no fit is repeated, and no random draw is made.
Previous development results informed this method choice: ordinary binomial
references here are not selection-adjusted or independent confirmation.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import nullcontext
from decimal import Decimal
from fractions import Fraction as F
import json
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.stats import beta

from .certified_numeric import Interval
from .regression_information import RegressionPublicProblem, load_prepared_design
from .regression_lr_distribution import critical_values
from .regression_lr_information import recommend_from_snapshot
from .run_regression_information import sha, load, save, event, exact_hv, binomial_reference

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT/'outputs/regression_information_ablation'
ORIGINAL = ROOT/'outputs/medium_budget_development'
OLD_ARM = 'unknown_slopes_ellipsoid'
METHODS = ('ellipsoid_and_variance_upper', 'joint_likelihood_region')
BUDGETS = (60, 240, 960)
RHOS = (F(1,2), F(4,5), F(9,10), F(1))
TOLERANCE = F(1,10**8)
QUANTUM = F(1,10**12)
MAX_EVALUATIONS = 12
WORKERS = 1
_WORKER_INPUTS = None
NEW_SOURCES = ('research_v3/run_regression_lr.py', 'research_v3/regression_lr_distribution.py',
    'research_v3/regression_lr_information.py', 'research_v3/regression_information.py',
    'research_v3/regression_distributions.py', 'research_v3/budget_distributions.py',
    'research_v3/certified_numeric.py', 'research_v3/budget_hypervolume.py',
    'research_v3/run_regression_information.py', 'reviews/regression_lr_protocol.md',
    'reviews/regression_lr_design_review.md', 'reviews/regression_joint_likelihood_candidate.md',
    'reviews/regression_lr_distribution_proof.md', 'reviews/regression_lr_information_implementation_review.md')


def public_model(record):
    p=RegressionPublicProblem(**{k:record[k] for k in ('features','scales','objectives','offsets',
                                                      'intercept_bounds','variance_bounds','capacity')})
    if p.rank!=6 or p.public_identity!=record['public_identity']:
        raise ValueError('Require the unchanged public rank-six model')
    return p


def check_sources(hashes):
    for name, value in hashes.items():
        if sha(ROOT/name)!=value: raise ValueError('Historical source changed: '+name)


def predecessor():
    """Bind all imported statistics to the completed original-response audit."""
    names=[PREVIOUS/x for x in ('protocol.json','ready.json','public_models.json','prepared_designs.json',
                                'results.json','summary.json','analysis_events.jsonl')]
    names += [PREVIOUS/'source_inputs'/x for x in ('protocol.json','geometry.json')]
    names += [ROOT/'reviews/regression_information_output_independent_audit.json',
              ROOT/'audit/regression_information_delivery_validation.json']
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in names}
    audit=load(ROOT/'reviews/regression_information_output_independent_audit.json')
    delivery=load(ROOT/'audit/regression_information_delivery_validation.json')
    if audit['status']!='passed' or delivery['status']!='passed': raise ValueError('Prior complete audit required')
    for path in names:
        name=path.relative_to(ROOT).as_posix()
        if name in delivery['file_sha256'] and sha(path)!=delivery['file_sha256'][name]:
            raise ValueError('Previously delivered file changed: '+name)
    for stem,suffix in (('results','.json'),('summary','.json'),('analysis_events','.jsonl')):
        if sha(PREVIOUS/(stem+suffix))!=audit[stem+'_sha256']:
            raise ValueError('Prior audited result changed')
    ready=load(PREVIOUS/'ready.json')
    if ready['input_hashes']!=audit['prepared_input_hashes']:
        raise ValueError('Prior input identity mismatch')
    for name,value in ready['input_hashes'].items():
        if sha(PREVIOUS/name)!=value: raise ValueError('Prior prepared input changed')
        hashes[(PREVIOUS/name).relative_to(ROOT).as_posix()]=value
    for name,value in ready['new_source_hashes'].items():
        if sha(ROOT/name)!=value or sha(PREVIOUS/'source_snapshot'/name)!=value:
            raise ValueError('Prior audited source changed: '+name)
        hashes[name]=value
        hashes[(PREVIOUS/'source_snapshot'/name).relative_to(ROOT).as_posix()]=value
    for name,value in ready['old_source_hashes'].items():
        if sha(ORIGINAL/name)!=value: raise ValueError('Underlying original source changed')
        hashes[(ORIGINAL/name).relative_to(ROOT).as_posix()]=value
        if name!='events.jsonl':
            path=PREVIOUS/'source_inputs'/name
            if sha(path)!=value: raise ValueError('Prior source copy changed')
            hashes[path.relative_to(ROOT).as_posix()]=value
    if audit['exact_WLS_coefficient_and_SSE_states_checked']!=1152 or audit['raw_response_records_read']!=184320:
        raise ValueError('Require prior full saved-response WLS audit')
    rows=[r for r in load(PREVIOUS/'results.json') if r['arm']==OLD_ARM]
    if len(rows)!=576 or {(r['world_index'],r['seed'],r['budget']) for r in rows}!={
        (w,s,n) for w in range(3) for s in range(64) for n in BUDGETS}:
        raise ValueError('Require all original p6 rows')
    saved={}
    with (PREVIOUS/'analysis_events.jsonl').open(encoding='utf-8') as handle:
        for line in handle:
            row=json.loads(line)
            if row['event']=='recommendation_saved' and row['arm']==OLD_ARM:
                key=(row['world_index'],row['seed'],row['budget'])
                if key in saved: raise ValueError('Duplicate old p6 event')
                saved[key]=row
    inputs=[]
    for row in rows:
        key=(row['world_index'],row['seed'],row['budget']);e=saved[key]
        path=(PREVIOUS/row['recommendation_path']).resolve()
        if not path.is_relative_to(PREVIOUS/'recommendations'):
            raise ValueError('Unexpected old recommendation path')
        if (row['recommendation_path']!=e['path'] or sha(path)!=row['recommendation_sha256']
                or sha(path)!=e['sha256']): raise ValueError('Audited recommendation identity changed')
        rec=load(path)
        if (rec['regression_rank']!=6 or rec['degrees']!=row['budget']-6
                or (rec['world_index'],rec['seed'],rec['budget'])!=key or rec['arm']!=OLD_ARM):
            raise ValueError('Unexpected saved sufficient-statistic identity')
        hashes[path.relative_to(ROOT).as_posix()]=sha(path)
        inputs.append({k:row[k] for k in ('world_index','seed','run_id','budget')}|{
            'source_recommendation':path.relative_to(ROOT).as_posix(),'source_sha256':sha(path),
            'public_identity':rec['public_identity'],'regression_rank':6,'degrees':rec['degrees'],
            'coefficient_estimate_intervals':rec['coefficient_estimate_intervals'],
            'sse_interval':rec['sse_interval'],'sse_natural_interval':rec['sse_natural_interval'],
            'sse_nonnegative_intersection_applied':rec['sse_nonnegative_intersection_applied']})
    return hashes,inputs,rows


def prepare(output):
    output=Path(output).resolve()
    if not output.is_relative_to(ROOT): raise ValueError('Output must remain in research directory')
    output.mkdir(parents=True,exist_ok=False);tick=time.monotonic()
    sources={}
    for name in NEW_SOURCES:
        target=output/'source_snapshot'/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes());sources[name]=sha(target)
    # Calibration depends only on prescribed N and is saved before any old fit is read.
    calibration={str(n):critical_values(n) for n in BUDGETS}
    save(output/'calibration.json',calibration)
    # Reading these prior records does not expose their content to the new learner.
    old_hashes,inputs,baseline=predecessor()
    public_record=load(PREVIOUS/'public_models.json')[OLD_ARM]
    public=public_model(public_record)
    designs=load(PREVIOUS/'prepared_designs.json')[OLD_ARM]
    for n in BUDGETS: load_prepared_design(public,designs[str(n)])
    if any(x['public_identity']!=public.public_identity for x in inputs):
        raise ValueError('Statistical inputs belong to a different public model')
    protocol={'role':'same_family_post_development_selection_LR_comparison',
        'methods':METHODS,'new_method':METHODS[1],'historical_baseline':METHODS[0],
        'model_rank':6,'unknown_quantities_including_variance':7,'decision_dimensions':5,
        'levels_per_dimension':[5]*5,'design_count':3125,'budgets':BUDGETS,'rhos':RHOS,
        'worlds':load(PREVIOUS/'protocol.json')['worlds'],'seeds':list(range(64)),
        'beta':'9/10','delta':'1/20','capacity':3,'optimization_tolerance_exact':TOLERANCE,
        'max_evaluations_per_design':MAX_EVALUATIONS,'risk_quantum_exact':QUANTUM,
        'compute_workers':WORKERS,'parallel_scope':'serial pure numerical computation; three budgets saved before evaluation; no cross-path prefetch',
        'expected_statistical_inputs':576,'expected_new_recommendations':576,'reused_baseline_recommendations':576,
        'underlying_historical_response_count':184320,'underlying_noise_paths':192,
        'formal_raw_response_values_read':0,'new_simulator_calls':0,'new_independent_confirmation_samples':0,
        'underlying_raw_event_file_bytes_hashed_only':True,
        'new_source_hashes':sources,'predecessor_hashes':old_hashes,
        'statistic_scope':'audited outward enclosures of exact original binary64 WLS statistics; no midpoint substitution',
        'selection_scope':'same_data_development; ordinary_binomial_references_not_selection_adjusted_or_independent_confirmation',
        'risk_scope':'fixed_prespecified_N_correct_ideal_Gaussian_family; no_optional_stopping_or_all_looks_joint',
        'source_access':'prepare authenticates prior result metadata; new learner receives only public model and coefficient/SSE intervals',
        'failure_policy':'stop_preserve_no_overwrite_no_automatic_replay_no_resampling',
        'environment':{'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__}}
    save(output/'protocol.json',protocol)
    save(output/'public_model.json',public_record);save(output/'prepared_designs.json',designs)
    save(output/'statistical_inputs.json',inputs);save(output/'baseline_results.json',baseline)
    for name in ('protocol.json','geometry.json'):
        target=output/'evaluation_inputs'/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((PREVIOUS/'source_inputs'/name).read_bytes())
    names=('protocol.json','public_model.json','prepared_designs.json','statistical_inputs.json',
           'baseline_results.json','calibration.json','evaluation_inputs/protocol.json','evaluation_inputs/geometry.json')
    ready={'new_source_hashes':sources,'predecessor_hashes':old_hashes,
           'input_hashes':{n:sha(output/n) for n in names},'preparation_seconds':time.monotonic()-tick,
           'statistical_inputs_reused':576,'raw_response_values_parsed':0,'new_simulator_calls':0}
    save(output/'ready.json',ready)
    return {'status':'prepared','seconds':ready['preparation_seconds'],'statistical_inputs':576,'raw_response_values_read':0,'new_draws':0}


def snapshot(record):
    def interval(pair):
        return Interval(*(Decimal(x) for x in pair))
    return {'coefficient_intervals':tuple(interval(p) for p in record['coefficient_estimate_intervals']),
            'sse':interval(record['sse_interval']),'sse_natural':interval(record['sse_natural_interval']),
            'sse_nonnegative_intersection_applied':record['sse_nonnegative_intersection_applied']}


def evaluate(public,rec,truth):
    if (truth['uncertain_keys'] or truth['feasible_keys']!=truth['possibly_feasible_keys']
            or F(truth['optimum_lower_exact'])<=0 or F(truth['optimum_lower_exact'])!=F(truth['optimum_upper_exact'])):
        raise ValueError('Require fully classified truth and strictly positive exact H0')
    selected=rec['recommended_keys'];feasible=set(truth['feasible_keys']);h0=F(truth['optimum_lower_exact'])
    if (len(selected)>public.capacity or len(set(selected))!=len(selected)
            or any(type(k) is not int or not 0<=k<len(public.features) for k in selected)
            or not set(selected)<=set(rec['accepted_keys'])):
        raise ValueError('Invalid recommendation keys or acceptance relation')
    abstained=rec['empty_parameter_intersection'] or rec.get('numerical_abstention',False)
    if abstained and (selected or rec['accepted_keys'] or rec['upper_risk_grid']):
        raise ValueError('Whole-run abstention must have no accepted or recommended designs or numeric grid')
    hv=exact_hv(public.objectives,[k for k in selected if k in feasible])
    unsafe=any(k not in feasible for k in selected);empty=not selected
    if not rec['upper_risk_grid'] and not abstained:
        raise ValueError('An absent grid requires explicit set or numerical abstention')
    if rec['upper_risk_grid'] and len(rec['upper_risk_grid'])!=3125: raise ValueError('Incomplete grid')
    return {'unsafe':unsafe,'empty':empty,'feasible_hypervolume_exact':str(hv),
        'relative_hypervolume_exact':str(hv/h0),'relative_hypervolume':float(hv/h0),
        'feasible_hypervolume_loss_exact':str(h0-hv),'feasible_hypervolume_loss':float(h0-hv),
        'safe_quality_success':{str(r):not empty and not unsafe and hv>=r*h0 for r in RHOS},
        'accepted_count':len(rec['accepted_keys']),'empty_parameter_intersection':rec['empty_parameter_intersection'],
        'numerical_abstention':rec.get('numerical_abstention',False),
        'ambiguous_numeric_designs_abstained':rec['ambiguous_numeric_designs_abstained']}


def summarize(rows):
    index={(r['world_index'],r['seed'],r['budget'],r['method']):r for r in rows}
    expected={(w,s,n,m) for w in range(3) for s in range(64) for n in BUDGETS for m in METHODS}
    if len(index)!=len(rows) or set(index)!=expected: raise ValueError('Incomplete or duplicate comparison rows')
    cells=[];pairs=[];budget_pairs=[]
    for w in range(3):
        for n in BUDGETS:
            for method in METHODS:
                chosen=[index[w,s,n,method] for s in range(64)]
                cell={'world_index':w,'budget':n,'method':method,'replications':64}
                for metric in ('unsafe','empty'):
                    k=sum(r[metric] for r in chosen)
                    cell[metric]={'count':k,'proportion':k/64,'ordinary_unadjusted_95_binomial_reference':binomial_reference(k,64)}
                k=cell['unsafe']['count'];cell['unsafe']['ordinary_unadjusted_one_sided_95_upper']=1. if k==64 else float(beta.ppf(.95,k+1,64-k))
                cell['success']={}
                for rho in RHOS:
                    k=sum(r['safe_quality_success'][str(rho)] for r in chosen)
                    cell['success'][str(rho)]={'count':k,'proportion':k/64,'ordinary_unadjusted_95_binomial_reference':binomial_reference(k,64)}
                for field in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','inference_seconds'):
                    cell['mean_'+field]=float(np.mean([r[field] for r in chosen]))
                cell['empty_parameter_intersection_count']=sum(r['empty_parameter_intersection'] for r in chosen)
                cell['numerical_abstention_count']=sum(r.get('numerical_abstention',False) for r in chosen)
                cell['ambiguous_numeric_designs_abstained']=sum(r['ambiguous_numeric_designs_abstained'] for r in chosen)
                cells.append(cell)
            for rho in RHOS:
                d=[int(index[w,s,n,METHODS[1]]['safe_quality_success'][str(rho)])-int(index[w,s,n,METHODS[0]]['safe_quality_success'][str(rho)]) for s in range(64)]
                pairs.append({'world_index':w,'budget':n,'rho':str(rho),'joint_only_success':d.count(1),
                              'ellipsoid_only_success':d.count(-1),'same':d.count(0),'paired_difference':sum(d)/64})
        for method in METHODS:
            for low,high in zip(BUDGETS[:-1],BUDGETS[1:]):
                for rho in RHOS:
                    d=[int(index[w,s,high,method]['safe_quality_success'][str(rho)])-int(index[w,s,low,method]['safe_quality_success'][str(rho)]) for s in range(64)]
                    budget_pairs.append({'world_index':w,'method':method,'low_budget':low,'high_budget':high,'rho':str(rho),
                        'improved':d.count(1),'worsened':d.count(-1),'same':d.count(0),'paired_difference':sum(d)/64})
    return {'cells':cells,'paired_method_comparisons':pairs,'paired_budget_comparisons':budget_pairs}


def initialize_worker(public,designs,calibration):
    """Receive public immutable numerical inputs only; no files or evaluator."""
    global _WORKER_INPUTS
    _WORKER_INPUTS=(public,designs,calibration)


def compute_record(record):
    public,designs,calibration=_WORKER_INPUTS
    n=record['budget'];tick=time.monotonic()
    rec=recommend_from_snapshot(public,snapshot(record),designs[n],calibration[str(n)],
        optimization_tolerance=TOLERANCE,max_evaluations_per_design=MAX_EVALUATIONS,quantum=QUANTUM)
    return rec,time.monotonic()-tick


def numerical_record(record):
    return {k:record[k] for k in ('budget','coefficient_estimate_intervals','sse_interval',
                                  'sse_natural_interval','sse_nonnegative_intersection_applied')}


def execute(output,*,workers=WORKERS):
    output=Path(output).resolve();ready=load(output/'ready.json')
    if not output.is_relative_to(ROOT): raise ValueError('Output must remain in research directory')
    check_sources(ready['predecessor_hashes'])
    for name,value in ready['new_source_hashes'].items():
        if sha(ROOT/name)!=value or sha(output/'source_snapshot'/name)!=value: raise ValueError('Prepared source changed')
    for name,value in ready['input_hashes'].items():
        if sha(output/name)!=value: raise ValueError('Prepared input changed: '+name)
    if type(workers) is not int or not 1<=workers<=WORKERS: raise ValueError('Invalid compute worker count')
    if (output/'protocol.json').exists() and load(output/'protocol.json')['compute_workers']!=workers:
        raise ValueError('Compute workers differ from prepared protocol')
    save(output/'started.json',{'timestamp_ns':time.time_ns(),'ready_sha256':sha(output/'ready.json')})
    start=time.monotonic();rows=[];context={};counts={'statistical_inputs_submitted':0,'statistical_inputs_used':0,'new_recommendations':0,'paths_completed':0,
        'raw_response_values_read':0,'new_simulator_calls':0,'new_independent_confirmation_samples':0,'inference_seconds':0.,'evaluation_seconds':0.}
    try:
        public=public_model(load(output/'public_model.json'));cache=load(output/'prepared_designs.json')
        designs={n:load_prepared_design(public,cache[str(n)]) for n in BUDGETS}
        calibration=load(output/'calibration.json');inputs=load(output/'statistical_inputs.json')
        by_id={(r['world_index'],r['seed'],r['budget']):r for r in inputs}
        if len(by_id)!=576 or len(inputs)!=576: raise ValueError('Incomplete statistic inputs')
        initialize_worker(public,designs,calibration)
        pool_context=(ProcessPoolExecutor(max_workers=workers,initializer=initialize_worker,
                                         initargs=(public,designs,calibration)) if workers>1 else nullcontext(None))
        with pool_context as pool, (output/'events.jsonl').open('x',encoding='utf-8') as journal:
            for w in range(3):
                for seed in range(64):
                    run_id=f'world{w}_seed{seed:02d}';context={'world_index':w,'seed':seed,'run_id':run_id};saved=[]
                    path_records=[by_id[w,seed,n] for n in BUDGETS]
                    for record in path_records:
                        if record['run_id']!=run_id or record['public_identity']!=public.public_identity:
                            raise ValueError('Statistical input path/public identity mismatch')
                    # No evaluator objects or old decisions enter any worker task.
                    counts['statistical_inputs_submitted']+=len(path_records)
                    computed=([pool.submit(compute_record,numerical_record(r)) for r in path_records] if pool else None)
                    for j,n in enumerate(BUDGETS):
                        record=by_id[w,seed,n]
                        if record['run_id']!=run_id or record['public_identity']!=public.public_identity:
                            raise ValueError('Statistical input path/public identity mismatch')
                        rec,elapsed=computed[j].result() if pool else compute_record(numerical_record(record))
                        counts['statistical_inputs_used']+=1;counts['inference_seconds']+=elapsed
                        path=output/'recommendations'/f'{run_id}_n{n}.json'
                        save(path,{**context,'method':METHODS[1],'inference_seconds':elapsed,**rec})
                        digest=sha(path);counts['new_recommendations']+=1
                        event(journal,{'event':'recommendation_saved',**context,'budget':n,'path':path.relative_to(output).as_posix(),
                                      'sha256':digest,'statistic_source_sha256':record['source_sha256']})
                        saved.append((n,rec,path,digest,elapsed))
                    # All three new decisions precede evaluator access for this path.
                    tick=time.monotonic();truth=load(output/'evaluation_inputs/geometry.json')['worlds'][w];evaluated=[]
                    for n,rec,path,digest,elapsed in saved:
                        evaluated.append({**context,'budget':n,'method':METHODS[1],
                            'recommendation_path':path.relative_to(output).as_posix(),'recommendation_sha256':digest,
                            'inference_seconds':elapsed,**evaluate(public,rec,truth)})
                    rows.extend(evaluated);save(output/'evaluations'/f'{run_id}.json',evaluated)
                    counts['evaluation_seconds']+=time.monotonic()-tick;counts['paths_completed']+=1
                    event(journal,{'event':'run_evaluated',**context,'recommendations':3})
                    if counts['paths_completed']%8==0:
                        print(f'Completed {counts["paths_completed"]}/192 paths; new LR recommendations={counts["new_recommendations"]}; raw values parsed=0; new draws=0',flush=True)
        context={'operation':'final_aggregation'}
        if len(rows)!=576 or counts['statistical_inputs_used']!=576: raise ArithmeticError('Incomplete LR study')
        baseline=[dict(r,method=METHODS[0],source_role='reused_predecessor_p6_recommendation') for r in load(output/'baseline_results.json')]
        comparison=baseline+rows
        summary={'role':'same_family_post_development_selection_LR_comparison','counts':counts,
            'reused_baseline_recommendations':576,'comparison_records':len(comparison),'underlying_historical_raw_responses':184320,
            'underlying_paths':192,'preparation_seconds':ready['preparation_seconds'],'wall_seconds':time.monotonic()-start,
            'compute_workers':workers,'inference_time_scope':'sum of per-recommendation elapsed times; not complete-run wall time or measured CPU time; baseline times are historical',
            'protocol_sha256':sha(output/'protocol.json'),'events_sha256':sha(output/'events.jsonl'),
            'new_source_hashes':ready['new_source_hashes'],
            'selection_scope':'ordinary unadjusted binomial references on reused development observations; no independent confirmation',
            **summarize(comparison)}
        save(output/'results.json',rows);save(output/'comparison_results.json',comparison);save(output/'summary.json',summary)
    except BaseException as error:
        save(output/'failure.json',{'exception':type(error).__name__,'message':str(error),'context':context,'counts':counts,
                                   'no_resampling_or_automatic_replay':True})
        raise
    return {'status':'completed_same_data_comparison','counts':counts,'wall_seconds':summary['wall_seconds']}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('prepare','execute'))
    parser.add_argument('--output',required=True,type=Path);args=parser.parse_args()
    print(json.dumps((prepare if args.action=='prepare' else execute)(args.output),ensure_ascii=False,indent=2))


if __name__=='__main__': main()
