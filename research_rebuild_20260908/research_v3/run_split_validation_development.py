"""Fixed 9-by-32 paired development on existing, once-observed responses."""
import argparse
from decimal import Decimal
from fractions import Fraction as F
from functools import lru_cache
import gzip
import json
import time
from types import SimpleNamespace

from .certified_numeric import Interval as I
from .continuous_quality_bounds import _hv
from .directional_confirmation_summary import binomial_interval,moments,rate
from .multiple_answer_information import ROOT,PANEL,read,save
from .regression_information import RegressionStatistics
from .run_regression_lr import public_model
from .split_validation_recommendation import select_portfolio,validate_portfolio

GEOMETRY=ROOT/'outputs/split_validation_geometry'
SOURCE=ROOT/'outputs/model_structure_development'
OUTPUT=ROOT/'outputs/split_validation_development'
MODEL_IDS=tuple(f'g{g}_s{s}' for g in range(3) for s in range(3))
METHOD='split_validation'
BASELINES=('directional_tolerance','joint_likelihood')
RHOS=('1/2','4/5','9/10','1')


@lru_cache(maxsize=3)
def load_context(scale):
    public=public_model(read(PANEL/'public'/(scale+'.json.gz')))
    geometry=read(GEOMETRY/(scale+'_geometry.json.gz'))
    factors=read(GEOMETRY/(scale+'_factors.json.gz'))['rows']
    designs={}
    for part in ('selection','validation'):
        # RegressionStatistics needs only these fixed WLS design fields.
        designs[part]=SimpleNamespace(public=public,sampling_keys=tuple(geometry[part+'_keys']),
            inverse_precision=tuple(tuple(map(F,row)) for row in geometry[part+'_inverse_exact']))
    margins=tuple(I(*(Decimal(v) for v in row['validation_factor_interval'])) for row in factors)
    if [row['key'] for row in factors]!=list(range(3125)):
        raise ValueError('Saved validation factors are not aligned with the public domain')
    return public,designs,margins


def partition_responses(stream,public,selection_keys,counts):
    """Fit input for S only; retain V responses without a validation fit."""
    selected=set(selection_keys)
    statistics=RegressionStatistics(public)
    validation=[]
    for key,line in enumerate(stream):
        counts['response_records_read']+=1
        record=json.loads(line)
        response=float.fromhex(record[1])  # The stored generator value is unused.
        if key in selected:
            statistics.observe(key,response)
            counts['statistics_updates']+=1
        else:
            validation.append((key,response))
    if counts['response_records_read']!=len(public.features):
        raise ValueError('The source path does not contain the prescribed one response per design')
    return statistics,validation


def snapshot_record(value):
    pair=lambda x:[str(x.lo),str(x.hi)]
    return {'coefficient_estimate_intervals':[pair(x) for x in value['coefficient_intervals']],
        'sse_interval':pair(value['sse']),'sse_natural_interval':pair(value['sse_natural']),
        'sse_nonnegative_intersection_applied':value['sse_nonnegative_intersection_applied']}


def evaluate_subset(public,rec,truth):
    """Evaluate the actually validated subset without inventing a full risk grid."""
    if truth['uncertain_keys'] or truth['optimum_lower_exact']!=truth['optimum_upper_exact']:
        raise ValueError('The evaluation reference is not fully classified')
    keys=rec['recommended_keys']
    if (len(keys)>3 or len(set(keys))!=len(keys) or not set(keys)<=set(rec['accepted_keys'])
            or not set(keys)<=set(rec['selected_keys'])):
        raise ValueError('The recommendation is not a validated subset of the saved selection')
    feasible=set(truth['feasible_keys'])
    optimum=F(truth['optimum_lower_exact'])
    hv=_hv(public.objectives,[key for key in keys if key in feasible])
    unsafe=any(key not in feasible for key in keys)
    return {'unsafe':unsafe,'empty':not keys,'feasible_hypervolume_exact':str(hv),
        'relative_hypervolume_exact':str(hv/optimum),'relative_hypervolume':float(hv/optimum),
        'feasible_hypervolume_loss_exact':str(optimum-hv),
        'safe_quality_success':{rho:bool(keys) and not unsafe and hv>=F(rho)*optimum for rho in RHOS},
        'accepted_count':len(rec['accepted_keys']),'empty_parameter_intersection':False,
        'numerical_abstention':rec['numerical_abstention'],
        'ambiguous_numeric_designs_abstained':rec['ambiguous_numeric_designs_abstained']}


def run_pair(model_index,replication):
    model=MODEL_IDS[model_index]
    directory=OUTPUT/'models'/model/f'rep{replication:02d}'
    directory.mkdir(parents=True,exist_ok=False)
    origin=SOURCE/'models'/model/f'rep{replication:02d}'
    identity={'model_id':model,'model_index':model_index,'replication':replication}
    counts={'new_simulation_evaluations':0,'response_records_read':0,'statistics_updates':0,
        'statistical_fits':0,'saved_selections':0,'new_recommendations':0}
    start=time.perf_counter()
    try:
        reservation=read(origin/'reservation.json')
        if any(reservation[k]!=v for k,v in identity.items()) or reservation['reserved_keys']!=3125:
            raise ValueError('The source reservation does not match the intended paired path')
        public,designs,margins=load_context(model.split('_')[1])
        with gzip.open(origin/'responses.jsonl.gz','rt',encoding='utf-8') as stream:
            s_stat,buffer=partition_responses(stream,public,designs['selection'].sampling_keys,counts)
        s_snapshot=s_stat.snapshot(designs['selection']);counts['statistical_fits']+=1
        selection=select_portfolio(public,s_snapshot,margins)
        save(directory/'selection.json',dict(identity,**selection,statistics=snapshot_record(s_snapshot),
             source_response_path=str((origin/'responses.jsonl.gz').relative_to(ROOT))))
        counts['saved_selections']+=1
        # P is persisted before any validation sufficient statistic is formed.
        v_stat=RegressionStatistics(public)
        for key,response in buffer:
            v_stat.observe(key,response);counts['statistics_updates']+=1
        v_snapshot=v_stat.snapshot(designs['validation']);counts['statistical_fits']+=1
        rec=validate_portfolio(public,v_snapshot,margins,selection['selected_keys'])
        save(directory/'recommendation.json',dict(identity,**rec,statistics=snapshot_record(v_snapshot)))
        counts['new_recommendations']+=1
        # Only the evaluator now reads truth and the old paired outcomes.
        truth=next(t for t in read(PANEL/'evaluation_inputs/truths.json')['worlds'] if t['model_id']==model)
        old=read(origin/'evaluation.json')
        if any(old[k]!=v for k,v in identity.items()) or old['status']!='completed':
            raise ValueError('An old comparison record has the wrong paired identity or status')
        outcome=evaluate_subset(public,rec,truth)
        pre={'selected_keys':selection['selected_keys'],'recommended_keys':selection['selected_keys'],
             'accepted_keys':selection['selected_keys'],'numerical_abstention':selection['numerical_abstention'],
             'ambiguous_numeric_designs_abstained':selection['ambiguous_numeric_designs_abstained']}
        pre_outcome=evaluate_subset(public,pre,truth)
        counts.update(selection_risk_evaluations=selection['risk_evaluations'],
            validation_risk_evaluations=rec['risk_evaluations'],seconds=time.perf_counter()-start)
        row=dict(identity,status='completed',**{METHOD:outcome},
            **{method:old[method] for method in BASELINES},preselection_evaluation=pre_outcome,
            selection_size=len(selection['selected_keys']),validated_size=len(rec['recommended_keys']),
            deleted_keys=rec['deleted_keys'],selection_eligible_count=selection['eligible_count'],
            selection_status=selection['status'],validation_status=rec['status'],counts=counts)
        save(directory/'evaluation.json',row)
        return row
    except BaseException as error:
        save(directory/'failure.json',dict(identity,exception=type(error).__name__,message=str(error),
             counts=counts,seconds=time.perf_counter()-start))
        raise


def prepare():
    OUTPUT.mkdir(parents=True,exist_ok=False)
    save(OUTPUT/'protocol.json',{'model_ids':list(MODEL_IDS),'replications_per_model':32,
        'method':METHOD,'primary_baseline':BASELINES[0],'secondary_baseline':BASELINES[1],
        'source':str(SOURCE.relative_to(ROOT)),'geometry':str(GEOMETRY.relative_to(ROOT)),
        'budget_per_method':3125,'selection_size':782,'validation_size':2343,'capacity':3,
        'selection_rule':'maximize HV over designs predicted by S to pass the fixed validation bound',
        'validation_rule':'fit V after saving P, check only P, delete failures, no replacement or refit',
        'selection_degrees':776,'validation_degrees':2337,'primary_quality_ratio':'9/10',
        'quality_ratios':list(RHOS),'planned_response_records_reused':900000,
        'planned_statistical_fits':576,'planned_selections':288,'planned_new_recommendations':288,
        'new_simulation_evaluations':0,'scope':'Reused-observation paired development; not independent confirmation.'})


def execute(first):
    protocol=read(OUTPUT/'protocol.json')
    if protocol['model_ids']!=list(MODEL_IDS):
        raise ValueError('The model panel changed')
    if not first:
        check=read(OUTPUT/'first_run_independent_check.json')
        if check['status']!='passed':
            raise ValueError('The first-run implementation check has not passed')
    for index,model in enumerate(MODEL_IDS):
        for replication in ([0] if first else range(1,32)):
            run_pair(index,replication)
            if first or replication%8==0 or replication==31:
                print(json.dumps({'model_id':model,'replication_completed':replication,
                                  'new_simulation_evaluations':0}),flush=True)


def summarize(rows):
    expected={(model,r) for model in MODEL_IDS for r in range(32)}
    if len(rows)!=288 or {(r['model_id'],r['replication']) for r in rows}!=expected or any(r['status']!='completed' for r in rows):
        raise ValueError('Require all 288 completed paths without replacements or omitted failures')
    cells=[]
    for model in MODEL_IDS:
        chosen=sorted((r for r in rows if r['model_id']==model),key=lambda r:r['replication'])
        cell={'model_id':model,'replications':32,'methods':{},'comparisons':{}}
        for method in (METHOD,*BASELINES):
            out=[r[method] for r in chosen]
            cell['methods'][method]={'unsafe':rate(sum(x['unsafe'] for x in out),32),
                'empty':rate(sum(x['empty'] for x in out),32),
                'success_counts':{rho:sum(x['safe_quality_success'][rho] for x in out) for rho in RHOS},
                'relative_hypervolume':moments(x['relative_hypervolume_exact'] for x in out),
                'numerical_abstention_count':sum(x['numerical_abstention'] for x in out),
                'ambiguous_numeric_designs_abstained':sum(x['ambiguous_numeric_designs_abstained'] for x in out)}
        for baseline in BASELINES:
            differences=[F(r[METHOD]['relative_hypervolume_exact'])-F(r[baseline]['relative_hypervolume_exact']) for r in chosen]
            new_only=sum(r[METHOD]['safe_quality_success']['9/10'] and not r[baseline]['safe_quality_success']['9/10'] for r in chosen)
            old_only=sum(r[baseline]['safe_quality_success']['9/10'] and not r[METHOD]['safe_quality_success']['9/10'] for r in chosen)
            pi,mi=binomial_interval(new_only,32,error=.025),binomial_interval(old_only,32,error=.025)
            cell['comparisons'][baseline]={'new_only_success':new_only,'baseline_only_success':old_only,
                'success_difference_exact':str(F(new_only-old_only,32)),
                'pointwise_development_paired_difference_interval':[pi[0]-mi[1],pi[1]-mi[0]],
                'hypervolume_difference':moments(differences),'improved':sum(x>0 for x in differences),
                'worsened':sum(x<0 for x in differences),'unchanged':sum(x==0 for x in differences),
                'worsened_replications':[r['replication'] for r,x in zip(chosen,differences) if x<0]}
        cell['selection_and_deletion']={'selected_points':sum(r['selection_size'] for r in chosen),
            'validated_points':sum(r['validated_size'] for r in chosen),
            'deleted_points':sum(len(r['deleted_keys']) for r in chosen),
            'paths_with_deletion':sum(bool(r['deleted_keys']) for r in chosen),
            'preselection_success_counts':{rho:sum(r['preselection_evaluation']['safe_quality_success'][rho] for r in chosen) for rho in RHOS},
            'preselection_unsafe_count':sum(r['preselection_evaluation']['unsafe'] for r in chosen),
            'qualified_preselection_lost_after_validation':sum(
                r['preselection_evaluation']['safe_quality_success']['9/10'] and not r[METHOD]['safe_quality_success']['9/10'] for r in chosen),
            'unqualified_preselection_repaired_by_deletion':sum(
                not r['preselection_evaluation']['safe_quality_success']['9/10'] and r[METHOD]['safe_quality_success']['9/10'] for r in chosen),
            'primary_baseline_success_new_failure':{
                'preselection_already_unqualified':sum(r[BASELINES[0]]['safe_quality_success']['9/10']
                    and not r[METHOD]['safe_quality_success']['9/10']
                    and not r['preselection_evaluation']['safe_quality_success']['9/10'] for r in chosen),
                'qualified_preselection_lost_in_validation':sum(r[BASELINES[0]]['safe_quality_success']['9/10']
                    and not r[METHOD]['safe_quality_success']['9/10']
                    and r['preselection_evaluation']['safe_quality_success']['9/10'] for r in chosen)}}
        cells.append(cell)
    counters=('new_simulation_evaluations','response_records_read','statistics_updates','statistical_fits',
              'saved_selections','new_recommendations','selection_risk_evaluations','validation_risk_evaluations','seconds')
    counts={k:sum(r['counts'][k] for r in rows) for k in counters}
    if (counts['response_records_read'],counts['statistics_updates'],counts['statistical_fits'],counts['new_recommendations'])!=(900000,900000,576,288):
        raise ValueError('Actual costs do not match the fixed panel')
    return {'status':'completed','cells':cells,'counts':counts,'completed_paths':288,
        'budget_per_method':3125,'scope':'Same-data development. Pointwise numerical reference intervals are not independent confirmation or simultaneous across models.',
        'independent_check_response_reads_are_separate':True}


def collect():
    rows=[read(OUTPUT/'models'/model/f'rep{r:02d}'/'evaluation.json') for model in MODEL_IDS for r in range(32)]
    result=summarize(rows)
    save(OUTPUT/'results.json',rows);save(OUTPUT/'summary.json',result)
    print(json.dumps({'status':'completed','counts':result['counts'],
        'primary_success_counts':[{r['model_id']:{m:r['methods'][m]['success_counts']['9/10'] for m in (METHOD,*BASELINES)}} for r in result['cells']]}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('prepare','first','remaining','collect'))
    action=parser.parse_args().action
    if action=='prepare':prepare()
    elif action=='collect':collect()
    else:execute(action=='first')
