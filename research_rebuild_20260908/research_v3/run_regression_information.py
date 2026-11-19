"""Same-data matched Gaussian regression information ablation; no sampler.

Methods were selected after previous development results. Outputs and ordinary
binomial reference intervals are exploratory, not independent confirmation or
selection-adjusted inference. Fixed-rule ideal-model theorems remain separate.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
import scipy
from scipy.stats import beta

from .regression_distributions import critical_values
from .regression_information import (RegressionPublicProblem, RegressionStatistics, prepare_design,
                                     load_prepared_design, recommend, DEFAULT_QUANTUM)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/medium_budget_development'
BUDGETS = (60, 240, 960)
ARMS = ('known_slopes_ellipsoid', 'unknown_slopes_ellipsoid')
HISTORICAL_METHODS = ('student_chi_square_rectangle', 'endpoint_noncentral_t_band')
RHOS = (F(1,2), F(4,5), F(9,10), F(1))
SOURCE_NAMES = ('protocol.json', 'geometry.json', 'information.json', 'ready.json', 'summary.json', 'events.jsonl')
NEW_SOURCES = ('research_v3/run_regression_information.py', 'research_v3/regression_information.py',
               'research_v3/regression_distributions.py', 'research_v3/budget_distributions.py',
               'research_v3/budget_hypervolume.py', 'research_v3/certified_numeric.py',
               'reviews/regression_information_protocol.md', 'reviews/regression_information_theory_review.md',
               'reviews/regression_information_design_review.md', 'reviews/regression_information_analysis_scope.md',
               'reviews/regression_information_implementation_review.md')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def serial(value):
    if isinstance(value, F): return str(value)
    if isinstance(value, dict): return {str(k):serial(v) for k,v in value.items()}
    if isinstance(value, (list,tuple)): return [serial(x) for x in value]
    if isinstance(value, np.generic): return value.item()
    return value


def save(path, record):
    path=Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): raise FileExistsError('Refusing to overwrite '+str(path))
    temporary=path.with_suffix(path.suffix+'.tmp')
    with temporary.open('x',encoding='utf-8') as handle:
        json.dump(serial(record),handle,ensure_ascii=False,indent=2,allow_nan=False)
        handle.flush();os.fsync(handle.fileno())
    os.replace(temporary,path)


def event(handle, record):
    handle.write(json.dumps(serial(record),ensure_ascii=False,allow_nan=False)+'\n')
    handle.flush();os.fsync(handle.fileno())


def public_models(old_protocol):
    old=old_protocol['public_problem']
    controls=tuple(tuple(row) for row in old['controls'])
    scales=tuple(map(F,old['scales']))
    objectives=tuple(tuple(map(F,row)) for row in old['objectives'])
    common={'scales':scales,'objectives':objectives,'intercept_bounds':tuple(F(x)-F(1,2) for x in old['theta_bounds']),
            'variance_bounds':tuple(map(F,old['variance_bounds'])),'capacity':old['capacity']}
    p1=RegressionPublicProblem(features=((F(1),),)*len(controls),
                              offsets=tuple(F(m)+F(1,2) for m in old['means']),**common)
    p6=RegressionPublicProblem(features=tuple((F(1),)+tuple(F(x,4) for x in row) for row in controls),
                              offsets=(F(0),)*len(controls),**common)
    return dict(zip(ARMS,(p1,p6)))


def prepare(output):
    output=Path(output).resolve()
    if not output.is_relative_to(ROOT): raise ValueError('Output must stay within the research workspace')
    output.mkdir(parents=True,exist_ok=False)
    started=time.monotonic()
    old_protocol=load(SOURCE/'protocol.json')
    previous_audit=load(ROOT/'reviews/medium_budget_output_independent_audit.json')
    if previous_audit['status']!='passed' or sha(SOURCE/'events.jsonl')!=previous_audit['events_sha256']:
        raise ValueError('Previously audited responses changed')
    if old_protocol['budgets']!=list(BUDGETS) or old_protocol['seeds']!=list(range(64)):
        raise ValueError('Unexpected source budgets or seeds')
    sources={}
    for name in NEW_SOURCES:
        destination=output/'source_snapshot'/name
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_bytes((ROOT/name).read_bytes())
        sources[name]=sha(destination)
    source_hashes={name:sha(SOURCE/name) for name in SOURCE_NAMES}
    protocol={'analysis_role':'same_data_post_development_selection_information_ablation',
              'source_directory':str(SOURCE),'source_hashes':source_hashes,'new_source_hashes':sources,
              'arms':ARMS,'mean_ranks':dict(zip(ARMS,(1,6))),'unknown_parameter_counts_including_variance':dict(zip(ARMS,(2,7))),
              'decision_dimensions':5,'levels_per_dimension':[5]*5,'design_count':3125,
              'budgets':BUDGETS,'seeds':list(range(64)),'worlds':old_protocol['fixed_worlds'],
              'order':old_protocol['order'],'beta':'9/10','delta':'1/20','capacity':3,'rhos':RHOS,
              'intercept_bounds':['-7/10','-1/5'],'variance_bounds':['1/2','8/5'],
              'unknown_slopes_domain':'R^5','risk_quantum_exact':str(DEFAULT_QUANTUM),
              'expected_source_runs':192,'expected_formal_response_records_read':184320,
              'expected_new_recommendations':1152,'expected_new_simulator_calls':0,
              'prior_root_log_format_preview_response_records':60,
              'risk_scope':'fixed_procedure_fresh_ideal_Gaussian_repeated_sampling_per_N; not_coverage_conditional_on_development_selection',
              'interval_scope':'ordinary_unadjusted_binomial_reference_intervals_on_reused_data; not_independent_or_selection_adjusted_confirmation',
              'truth_access':'new_p6_public_model_has_only_features_scales_objectives_zero_offsets_and_priors; all_six_run_recommendations_saved_before_evaluation',
              'failure_policy':'stop_and_preserve_no_resampling_no_automatic_replay',
              'environment':{'python':sys.version,'numpy':np.__version__,'scipy':scipy.__version__}}
    save(output/'protocol.json',protocol)
    for name in SOURCE_NAMES:
        if name!='events.jsonl':
            target=output/'source_inputs'/name;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((SOURCE/name).read_bytes())
    models=public_models(old_protocol)
    save(output/'public_models.json',{arm:model.as_dict() for arm,model in models.items()})
    designs,calibration,information={},{},[]
    for arm,public in models.items():
        designs[arm]={};calibration[arm]={}
        for n in BUDGETS:
            tick=time.monotonic()
            design=prepare_design(public,tuple(protocol['order'][:n]))
            designs[arm][str(n)]=design.as_dict()
            calibration[arm][str(n)]=critical_values(n-public.rank,regression_rank=public.rank)
            x=np.asarray([[float(v) for v in public.features[k]] for k in design.sampling_keys])
            x=x/np.asarray([float(public.scales[k]) for k in design.sampling_keys])[:,None]
            eig=np.linalg.eigvalsh(np.asarray([[float(v) for v in row] for row in design.precision_matrix]))
            h=design.leverages
            information.append({'arm':arm,'budget':n,'rank_exact':public.rank,'residual_degrees':design.degrees,
                'weighted_design_condition_number_diagnostic':float(np.linalg.cond(x)),
                'gram_eigenvalues_diagnostic':eig.tolist(),'minimum_prediction_variance_factor_exact':str(min(h)),
                'maximum_prediction_variance_factor_exact':str(max(h)),
                'mean_prediction_variance_factor_exact':str(sum(h,F(0))/len(h)),
                'sum_observed_normalized_leverages_exact':str(sum((h[k]/public.scales[k]**2 for k in design.sampling_keys),F(0))),
                'variance_estimator_cv':math.sqrt(2/design.degrees),
                'preparation_seconds':time.monotonic()-tick})
    save(output/'prepared_designs.json',designs)
    save(output/'calibration.json',calibration)
    save(output/'information.json',information)
    save(output/'prior_reference.json',{'known_slopes':load(output/'source_inputs/geometry.json')['prior'],
        'unknown_slopes':{'guaranteed_feasible_keys':[],'guaranteed_hypervolume_exact':'0',
        'argument':'Any nonzero normalized control permits an arbitrarily large mean through an unrestricted slope. At the zero design, allowed intercept -0.2 and v=1 yield -0.2+z0.9*0.52>0.'}})
    ready={'new_source_hashes':sources,'old_source_hashes':source_hashes,
           'input_hashes':{name:sha(output/name) for name in ('protocol.json','public_models.json','prepared_designs.json','calibration.json','information.json','prior_reference.json')},
           'preparation_seconds':time.monotonic()-started,'new_simulator_calls':0,
           'formal_response_records_parsed_by_prepare':0,'separate_root_format_preview_old_records':60}
    save(output/'ready.json',ready)
    return {'status':'prepared_no_new_simulation','seconds':ready['preparation_seconds'],'designs':len(information),
            'formal_response_records_parsed':0,'separate_prior_format_preview':60}


def source_runs(path, order, budgets=BUDGETS, replications=64, worlds=3):
    """Validate and yield each historical path once; never create responses."""
    expected=[(w,s,f'world{w}_seed{s:02d}') for w in range(worlds) for s in range(replications)]
    index=0;responses=[];pending=None;first_line=1;recommendations=set()
    with Path(path).open(encoding='utf-8') as handle:
        for line_number,line in enumerate(handle,1):
            row=json.loads(line)
            if index>=len(expected): raise ValueError('Unexpected additional source event')
            w,s,run_id=expected[index]
            if (row['world_index'],row['seed'],row['run_id'])!=(w,s,run_id):
                raise ValueError('Source run identity/order mismatch')
            kind=row['event']
            if kind=='reserved':
                if pending is not None or row['start_index']!=len(responses): raise ValueError('Overlapping or misaligned reservation')
                pending=tuple(row['keys'])
                if not pending or pending!=tuple(order[len(responses):len(responses)+len(pending)]):
                    raise ValueError('Source reservation differs from fixed no-repeat order')
            elif kind=='completed':
                if pending is None or row['start_index']!=len(responses) or tuple(x['key'] for x in row['responses'])!=pending:
                    raise ValueError('Source completion lacks matching reserved keys')
                for item in row['responses']:
                    value=float.fromhex(item['response_hex'])
                    if not math.isfinite(value) or value.hex()!=item['response_hex']:
                        raise ValueError('Source binary64 encoding is not canonical and finite')
                    responses.append((item['key'],value))
                pending=None
            elif kind=='recommendation_saved':
                identity=(row['budget'],row['method'])
                if (row['budget'] not in budgets or row['budget']!=len(responses)
                        or row['method'] not in HISTORICAL_METHODS or identity in recommendations):
                    raise ValueError('Historical recommendation identity mismatch')
                recommendations.add(identity)
            elif kind=='run_evaluated':
                if pending is not None or len(responses)!=max(budgets) or len(set(k for k,_ in responses))!=max(budgets):
                    raise ValueError('Incomplete or repeated historical path')
                if len(recommendations)!=2*len(budgets): raise ValueError('Missing historical recommendation events')
                yield {'world_index':w,'seed':s,'run_id':run_id,'responses':tuple(responses),
                       'source_first_line':first_line,'source_last_line':line_number}
                index+=1;responses=[];recommendations=set();first_line=line_number+1
            else: raise ValueError('Unknown source event')
    if index!=len(expected) or responses or pending is not None:
        raise ValueError('Source log ended before all complete paths')


def exact_hv(objectives, keys):
    value=F(0);previous=F(1)
    for key in sorted(keys,key=lambda k:(*objectives[k],k)):
        x,y=objectives[key]
        if y<previous:
            value+=(1-x)*(previous-y);previous=y
    return value


def evaluate(public,rec,truth,old_public,prior):
    if (truth['uncertain_keys'] or truth['feasible_keys']!=truth['possibly_feasible_keys']
            or F(truth['optimum_lower_exact'])<=0
            or F(truth['optimum_lower_exact'])!=F(truth['optimum_upper_exact'])):
        raise ValueError('Require fully classified truth and one strictly positive exact optimum')
    selected=rec['recommended_keys'];feasible=set(truth['feasible_keys'])
    unsafe=any(k not in feasible for k in selected);empty=not selected
    hv=exact_hv(public.objectives,[k for k in selected if k in feasible]);h0=F(truth['optimum_lower_exact'])
    theta=F(truth['theta']);variance=F(truth['variance'])
    if variance!=1: raise ValueError('This prespecified reuse has v=1; do not silently generalize evaluation')
    true_means=np.asarray([float(F(m)+theta) for m in old_public['means']])
    coefficients=np.asarray([float((F(lo)+F(hi))/2) for lo,hi in rec['coefficient_estimate_intervals']])
    prediction=np.asarray([[float(x) for x in row] for row in public.features])@coefficients+np.asarray([float(x) for x in public.offsets])
    mean_error=prediction-true_means
    grid=rec['upper_risk_grid'];q=F(rec['risk_quantum_exact'])
    if grid:
        if len(grid)!=len(public.features): raise ValueError('Incomplete full-risk grid')
        true_risk=true_means+float(F('1.2815515655445'))*np.asarray([float(s) for s in public.scales])
        excess=np.asarray([float(x*q) for x in grid])-true_risk
        risk_diagnostic={'minimum_excess':float(excess.min()),'mean_excess':float(excess.mean()),
                         'maximum_excess':float(excess.max()),'undercoverage_count_diagnostic':int((excess<0).sum())}
    else:
        if not rec['empty_parameter_intersection']: raise ValueError('Missing grid without parameter-set abstention')
        risk_diagnostic=None
    own_prior=F(prior['known_slopes']['optimum_lower_exact']) if public.rank==1 else F(0)
    return {'unsafe':unsafe,'empty':empty,'feasible_hypervolume_exact':str(hv),'relative_hypervolume_exact':str(hv/h0),
        'relative_hypervolume':float(hv/h0),'feasible_hypervolume_loss_exact':str(h0-hv),'feasible_hypervolume_loss':float(h0-hv),
        'safe_quality_success':{str(r):not empty and not unsafe and hv>=r*h0 for r in RHOS},
        'accepted_count':len(rec['accepted_keys']),'own_prior_relative_hypervolume':float(own_prior/h0),
        'gain_from_own_prior_exact':str(hv-own_prior),
        'mean_surface_rmse_diagnostic':float(np.sqrt(np.mean(mean_error**2))),
        'mean_surface_max_abs_error_diagnostic':float(np.max(abs(mean_error))),
        'variance_estimate_error_diagnostic':float((F(rec['variance_estimate_interval'][0])+F(rec['variance_estimate_interval'][1]))/2-variance),
        'risk_upper_excess_diagnostic':risk_diagnostic,'support_branch_counts':rec['support_branch_counts'],
        'empty_parameter_intersection':rec['empty_parameter_intersection'],
        'ambiguous_numeric_designs_abstained':rec['ambiguous_numeric_designs_abstained']}


def binomial_reference(k,n):
    return [0.0 if k==0 else float(beta.ppf(.025,k,n-k+1)),1.0 if k==n else float(beta.ppf(.975,k+1,n-k))]


def summarize(rows,*,replications=64,worlds=3,budgets=BUDGETS):
    cells=[];paired=[];budget_pairs=[]
    index={(r['world_index'],r['arm'],r['budget'],r['seed']):r for r in rows}
    if len(index)!=len(rows): raise ValueError('Duplicate new recommendation identity')
    for w in range(worlds):
        for n in budgets:
            for arm in ARMS:
                selected=[index[(w,arm,n,s)] for s in range(replications)]
                cell={'world_index':w,'budget':n,'arm':arm,'replications':replications}
                for metric in ('unsafe','empty'):
                    count=sum(r[metric] for r in selected)
                    cell[metric]={'count':count,'proportion':count/replications,'ordinary_unadjusted_95_binomial_reference':binomial_reference(count,replications)}
                k=cell['unsafe']['count']
                cell['unsafe']['ordinary_unadjusted_one_sided_95_upper']=1.0 if k==replications else float(beta.ppf(.95,k+1,replications-k))
                cell['success']={}
                for rho in RHOS:
                    count=sum(r['safe_quality_success'][str(rho)] for r in selected)
                    cell['success'][str(rho)]={'count':count,'proportion':count/replications,'ordinary_unadjusted_95_binomial_reference':binomial_reference(count,replications)}
                for metric in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','own_prior_relative_hypervolume',
                               'mean_surface_rmse_diagnostic','mean_surface_max_abs_error_diagnostic','inference_seconds'):
                    cell['mean_'+metric]=float(np.mean([r[metric] for r in selected]))
                branches=Counter()
                for r in selected: branches.update(r['support_branch_counts'])
                available=[r['risk_upper_excess_diagnostic'] for r in selected if r['risk_upper_excess_diagnostic'] is not None]
                cell['support_branch_counts']=dict(branches)
                cell['risk_grid_available_count']=len(available)
                cell['mean_risk_upper_excess_on_available_grids']=None if not available else float(np.mean([r['mean_excess'] for r in available]))
                cell['ambiguous_numeric_designs_abstained']=sum(r['ambiguous_numeric_designs_abstained'] for r in selected)
                cells.append(cell)
            for rho in RHOS:
                delta=[int(index[(w,ARMS[1],n,s)]['safe_quality_success'][str(rho)])-int(index[(w,ARMS[0],n,s)]['safe_quality_success'][str(rho)]) for s in range(replications)]
                paired.append({'world_index':w,'budget':n,'rho':str(rho),'unknown_only_success':delta.count(1),
                               'known_only_success':delta.count(-1),'same_outcome':delta.count(0),'paired_difference_unknown_minus_known':sum(delta)/replications})
        for arm in ARMS:
            for low,high in zip(budgets[:-1],budgets[1:]):
                for rho in RHOS:
                    delta=[int(index[(w,arm,high,s)]['safe_quality_success'][str(rho)])-int(index[(w,arm,low,s)]['safe_quality_success'][str(rho)]) for s in range(replications)]
                    budget_pairs.append({'world_index':w,'arm':arm,'low_budget':low,'high_budget':high,'rho':str(rho),
                        'improved':delta.count(1),'worsened':delta.count(-1),'same':delta.count(0),'paired_difference':sum(delta)/replications})
    if len(index)!=worlds*len(ARMS)*len(budgets)*replications: raise ValueError('Unexpected extra results')
    return {'cells':cells,'paired_knowledge_comparisons':paired,'paired_budget_comparisons':budget_pairs}


def execute(output):
    output=Path(output).resolve();ready=load(output/'ready.json')
    for name,digest in ready['new_source_hashes'].items():
        if sha(ROOT/name)!=digest or sha(output/'source_snapshot'/name)!=digest: raise ValueError('Prepared source changed: '+name)
    for name,digest in ready['old_source_hashes'].items():
        if sha(SOURCE/name)!=digest: raise ValueError('Historical source changed: '+name)
        if name!='events.jsonl' and sha(output/'source_inputs'/name)!=digest:
            raise ValueError('Copied historical input changed: '+name)
    for name,digest in ready['input_hashes'].items():
        if sha(output/name)!=digest: raise ValueError('Prepared input changed: '+name)
    save(output/'started.json',{'timestamp_ns':time.time_ns(),'ready_sha256':sha(output/'ready.json'),'new_simulator_calls':0})
    started=time.monotonic();counts={'formal_response_records_read':0,'runs_completed':0,'new_simulator_calls':0,
        'new_independent_confirmation_samples':0,'statistics_seconds':0.0,'inference_seconds':0.0,'evaluation_seconds':0.0}
    rows=[];context={'operation':'initialize'}
    try:
        old_protocol=load(output/'source_inputs/protocol.json');models=public_models(old_protocol)
        cached=load(output/'prepared_designs.json');calibration=load(output/'calibration.json')
        designs={arm:{n:load_prepared_design(models[arm],cached[arm][str(n)]) for n in BUDGETS} for arm in ARMS}
        with (output/'analysis_events.jsonl').open('x',encoding='utf-8') as journal:
            for source in source_runs(SOURCE/'events.jsonl',old_protocol['order']):
                context={k:source[k] for k in ('world_index','seed','run_id')}
                counts['formal_response_records_read']+=len(source['responses'])
                event(journal,{'event':'source_path_loaded',**context,'source_first_line':source['source_first_line'],
                    'source_last_line':source['source_last_line'],'response_count':len(source['responses'])})
                stats={arm:RegressionStatistics(models[arm]) for arm in ARMS};saved=[]
                for i,(key,response) in enumerate(source['responses'],1):
                    tick=time.monotonic()
                    for arm in ARMS: stats[arm].observe(key,response)
                    counts['statistics_seconds']+=time.monotonic()-tick
                    if i in BUDGETS:
                        for arm in ARMS:
                            tick=time.monotonic()
                            rec=recommend(models[arm],stats[arm],designs[arm][i],calibration[arm][str(i)],quantum=DEFAULT_QUANTUM)
                            elapsed=time.monotonic()-tick;counts['inference_seconds']+=elapsed
                            path=output/'recommendations'/f'{source["run_id"]}_n{i}_{arm}.json'
                            save(path,{**context,'arm':arm,'inference_seconds':elapsed,**rec})
                            digest=sha(path)
                            saved.append((arm,i,rec,path,digest,elapsed))
                            event(journal,{'event':'recommendation_saved',**context,'arm':arm,'budget':i,
                                           'path':str(path.relative_to(output)),'sha256':digest})
                # All new decisions for this path precede evaluator access.
                tick=time.monotonic()
                geometry=load(output/'source_inputs/geometry.json');prior=load(output/'prior_reference.json')
                evaluated=[]
                for arm,n,rec,path,digest,elapsed in saved:
                    row={**context,'arm':arm,'budget':n,'recommendation_path':str(path.relative_to(output)),
                         'recommendation_sha256':digest,'inference_seconds':elapsed,
                         **evaluate(models[arm],rec,geometry['worlds'][source['world_index']],old_protocol['public_problem'],prior)}
                    rows.append(row);evaluated.append(row)
                save(output/'evaluations'/f'{source["run_id"]}.json',evaluated)
                counts['evaluation_seconds']+=time.monotonic()-tick
                counts['runs_completed']+=1
                event(journal,{'event':'run_evaluated',**context,'recommendations':len(evaluated)})
                if counts['runs_completed']%8==0:
                    print(f'Completed {counts["runs_completed"]}/192 reused paths; old response records read={counts["formal_response_records_read"]}; new draws=0',flush=True)
        context={'operation':'final_aggregation'}
        if counts['formal_response_records_read']!=184320 or counts['runs_completed']!=192 or len(rows)!=1152:
            raise ArithmeticError('Incomplete reuse or recommendation counts')
        summary={'analysis_role':'same_data_post_development_selection_information_ablation','counts':counts,
            'method_budget_records':len(rows),'preparation_seconds':ready['preparation_seconds'],'wall_seconds':time.monotonic()-started,
            'protocol_sha256':sha(output/'protocol.json'),'source_events_sha256':sha(SOURCE/'events.jsonl'),
            'analysis_events_sha256':sha(output/'analysis_events.jsonl'),'new_source_hashes':ready['new_source_hashes'],
            'prior_root_format_preview_records':60,
            'inference_scope':'fixed-rule ideal-model theorem; ordinary CP reference intervals on reused development data are not postselection or independent confirmation',
            **summarize(rows)}
        save(output/'results.json',rows);save(output/'summary.json',summary)
    except BaseException as error:
        save(output/'failure.json',{'exception':type(error).__name__,'message':str(error),'context':context,'counts':counts,
                                   'no_resampling_or_automatic_replay':True})
        raise
    return {'status':'completed_same_data_development_only','counts':counts,'records':len(rows),'wall_seconds':summary['wall_seconds']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','execute'));parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    print(json.dumps((prepare if args.action=='prepare' else execute)(args.output),ensure_ascii=False,indent=2))


if __name__=='__main__': main()
