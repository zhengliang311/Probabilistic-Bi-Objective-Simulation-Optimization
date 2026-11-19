"""Finish prescribed public-information comparisons from unchanged saved rows.

The optional mean of pointwise ratios is deliberately absent: it was never a
prescribed metric and is distinct from the retained ratio of mean variances.
No sequence, information matrix, response or recommendation is regenerated.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import time

from .sampling_design_information import principal_minor_psd

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60,240,960)
METHODS = ('existing_fixed_order','greedy_information_order')
ORIGINAL_READY_SHA = '77beb4fae00552742ceeef6c2e28866f687ec7d9763ae21c48cb7a8fab856516'
ORIGINAL_FAILURE_SHA = '8f9cd11df508c8b6d12455b4aa65ee5bcc9ec5bd10f581d34b038b7727c6e54b'
TOTAL_TIME_LIMIT = 1800
AUDITOR = 'reviews/audit_sampling_design_information.py'
NEW_SOURCES = ('research_v3/finalize_sampling_design_information.py',
    'research_v3/tests/test_sampling_design_finalizer.py',
    'reviews/sampling_design_recovery_protocol.md',
    'reviews/sampling_design_recovery_scope_review.md')


def load(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def utc(): return datetime.now(timezone.utc).isoformat()


def save(path, value, replace=False):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w' if replace else 'x',encoding='utf-8',newline='\n') as handle:
        json.dump(value,handle,ensure_ascii=False,indent=2);handle.write('\n')


def prescribed_comparison(old_record,new_record):
    if old_record['public_identity']!=new_record['public_identity'] or old_record['budget']!=new_record['budget']:
        raise ValueError('Require matching public domain and budget')
    old=tuple(tuple(F(v) for v in row) for row in old_record['covariance_factor_exact'])
    new=tuple(tuple(F(v) for v in row) for row in new_record['covariance_factor_exact'])
    if len(old)!=len(new) or any(len(row)!=len(old) for row in (*old,*new)):
        raise ValueError('Require consistent square covariance matrices')
    difference=tuple(tuple(a-b for a,b in zip(x,y)) for x,y in zip(old,new))
    psd=principal_minor_psd(difference)
    h_old,h_new=[tuple(F(v) for v in record['h_exact']) for record in (old_record,new_record)]
    if not h_old or len(h_old)!=len(h_new) or any(v<=0 for v in (*h_old,*h_new)):
        raise ValueError('Require matching positive physical variance arrays')
    ratios=tuple(b/a for a,b in zip(h_old,h_new))
    minimum,maximum=min(ratios),max(ratios)
    return {'public_identity':old_record['public_identity'],'budget':old_record['budget'],
        'old_matrix_sha256':old_record['matrix_sha256'],'new_matrix_sha256':new_record['matrix_sha256'],
        'h_pointwise_new_over_old_exact':[str(v) for v in ratios],
        'h_pointwise_ratio_statistics':{'minimum_exact':str(minimum),'maximum_exact':str(maximum),
            'minimum_keys':[i for i,v in enumerate(ratios) if v==minimum],
            'maximum_keys':[i for i,v in enumerate(ratios) if v==maximum]},
        'h_decreased_count':sum(b<a for a,b in zip(h_old,h_new)),
        'h_equal_count':sum(b==a for a,b in zip(h_old,h_new)),
        'h_increased_count':sum(b>a for a,b in zip(h_old,h_new)),
        'h_mean_new_over_old_exact':str(sum(h_new,F(0))/sum(h_old,F(0))),
        'h_maximum_new_over_old_exact':str(max(h_new)/max(h_old)),
        'determinant_new_over_old_exact':str(F(new_record['determinant_exact'])/F(old_record['determinant_exact'])),
        'covariance_difference_exact':[[str(v) for v in row] for row in difference],
        'covariance_difference_psd':psd['is_psd'],'principal_minors':psd['principal_minors'],
        'covariance_comparison_scope':'old M^{-1} minus new M^{-1}; all linear directions only if all principal minors nonnegative',
        'ratio_scope':'variance ratios, not standard-deviation ratios; ell ratios coincide because scales are fixed',
        'performance_scope':'public information geometry only; no risk, feasibility, hypervolume or success calculation',
        'unprescribed_pointwise_ratio_mean_omitted':True,'response_values_read':0,'new_simulator_calls':0}


def inside(path):
    path=Path(path).resolve()
    if not path.is_relative_to(ROOT.resolve()) or path==ROOT.resolve():
        raise ValueError('Use a dedicated directory inside this research workspace')
    return path


def original_state(source):
    source=inside(source)
    if sha(source/'ready.json')!=ORIGINAL_READY_SHA or sha(source/'failure.json')!=ORIGINAL_FAILURE_SHA:
        raise ValueError('This recovery is restricted to the preserved final-summary failure')
    ready=load(source/'ready.json');failure=load(source/'failure.json')
    expected={'initial_design_keys':6,'steps_completed':954,'selection_records_saved':954,
        'candidate_scores_evaluated':2520945,'rows_completed':6,'comparisons_completed':0,
        'response_values_parsed':0,'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    if failure['exception']!='ValueError' or '4300 digits' not in failure['message'] or failure['counts']!=expected:
        raise ValueError('Unexpected failure scope or completed work')
    if any((source/n).exists() for n in ('summary.json','results.json','comparisons','resource_limit.json')):
        raise ValueError('The original failed execution must retain its original incomplete status')
    for name,value in ready['new_source_hashes'].items():
        if sha(ROOT/name)!=value or sha(source/'source_snapshot'/name)!=value:
            raise ValueError('Original computation source changed: '+name)
    for name,value in ready['input_hashes'].items():
        if sha(source/name)!=value: raise ValueError('Original prepared input changed: '+name)
    for name,value in ready['predecessor_hashes'].items():
        if sha(ROOT/name)!=value: raise ValueError('Prior public source changed: '+name)
    names=['ready.json','failure.json','started.json','selection_steps.jsonl','selected_order.json',
        'initial_state.json','checkpoint.json','incomplete_state.json','public_inputs.json','protocol.json']
    names += [f'rows/{m}_n{n}.json' for m in METHODS for n in BUDGETS]
    inherited={str((source/n).relative_to(ROOT).as_posix()):sha(source/n) for n in names}
    inherited.update(ready['predecessor_hashes'])
    inherited.update(ready['new_source_hashes'])
    for n,value in ready['new_source_hashes'].items():
        inherited[(source/'source_snapshot'/n).relative_to(ROOT).as_posix()]=value
    return failure,inherited


def prepare(source,output):
    source,output=inside(source),inside(output)
    if source==output: raise ValueError('Recovery requires a separate new directory')
    output.mkdir(parents=True,exist_ok=False);tick=time.monotonic()
    failure,inherited=original_state(source)
    sources={}
    for name in NEW_SOURCES:
        target=output/'source_snapshot'/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes());sources[name]=sha(target)
    previous=failure['execution_body_seconds']
    if not 0<previous<TOTAL_TIME_LIMIT: raise ValueError('No execution resource remains')
    protocol={'role':'finish_prescribed_comparisons_from_preserved_public_rows',
        'source_directory':source.relative_to(ROOT).as_posix(),'budgets':list(BUDGETS),'methods':list(METHODS),
        'original_failure_sha256':sha(source/'failure.json'),'original_ready_sha256':sha(source/'ready.json'),
        'previous_execution_body_seconds':previous,'total_execution_body_time_limit_seconds':TOTAL_TIME_LIMIT,
        'remaining_execution_body_time_limit_seconds':TOTAL_TIME_LIMIT-previous,
        'omitted_extra_field':'h_pointwise_ratio_statistics.mean_exact',
        'retained_metrics':'all prescribed individual ratios, extrema, ratio of h means, ratio of h maxima, determinant ratio and all 63 principal minors',
        'recomputed_selection_steps':0,'recomputed_matrix_rows':0,'new_comparisons':3,
        'response_values_parsed':0,'new_simulator_calls':0,'new_fits':0,'new_recommendations':0,
        'new_source_hashes':sources,'inherited_hashes':inherited}
    save(output/'protocol.json',protocol)
    ready={'new_source_hashes':sources,'inherited_hashes':inherited,
        'input_hashes':{'protocol.json':sha(output/'protocol.json')},'prepared_at_utc':utc(),
        'preparation_seconds':time.monotonic()-tick,'original_ready_sha256':sha(source/'ready.json')}
    save(output/'ready.json',ready)
    return {'status':'prepared_recovery','seconds':ready['preparation_seconds']}


def execute(source,output,pre_audit):
    source,output=inside(source),inside(output)
    if any((output/n).exists() for n in ('started.json','results.json','summary.json','failure.json','resource_limit.json')):
        raise ValueError('Recovery already started; no automatic retry or overwrite')
    ready=load(output/'ready.json');protocol=load(output/'protocol.json')
    if protocol['source_directory']!=source.relative_to(ROOT).as_posix(): raise ValueError('Original source mismatch')
    for name,value in ready['new_source_hashes'].items():
        if sha(ROOT/name)!=value or sha(output/'source_snapshot'/name)!=value: raise ValueError('Recovery source changed')
    if set(ready['new_source_hashes'])!=set(NEW_SOURCES): raise ValueError('Incomplete recovery source inventory')
    for name,value in ready['input_hashes'].items():
        if sha(output/name)!=value: raise ValueError('Recovery input changed')
    failure,inherited=original_state(source)
    if inherited!=ready['inherited_hashes']: raise ValueError('Inherited results changed')
    pre=load(pre_audit)
    if pre['status']!='passed' or pre['prepared_ready_sha256']!=sha(output/'ready.json') or pre['audit_source_sha256']!=sha(ROOT/AUDITOR):
        raise ValueError('Independent recovery preparation check required')
    tick=time.monotonic();previous=failure['execution_body_seconds']
    save(output/'started.json',{'started_at_utc':utc(),'ready_sha256':sha(output/'ready.json'),
        'pre_audit_path':str(Path(pre_audit).resolve()),'pre_audit_sha256':sha(pre_audit),
        'source_directory':source.relative_to(ROOT).as_posix(),'previous_execution_body_seconds':previous})
    counts=dict(failure['counts']); new_counts={'steps_completed':0,'candidate_scores_evaluated':0,
        'matrix_rows_computed':0,'comparisons_completed':0,'response_values_parsed':0,
        'new_simulator_calls':0,'new_fits':0,'new_recommendations':0}
    comparisons=[]
    def checkpoint(status):
        save(output/'checkpoint.json',{'status':status,'counts':counts,'new_counts':new_counts,
            'recovery_execution_body_seconds':time.monotonic()-tick,
            'cumulative_execution_body_seconds':previous+time.monotonic()-tick,'updated_at_utc':utc()},replace=True)
    def guard():
        if previous+time.monotonic()-tick>=TOTAL_TIME_LIMIT: raise TimeoutError('Original cumulative execution resource limit reached')
    try:
        rows=[{'method':m,'budget':n,'path':f'rows/{m}_n{n}.json',
               'sha256':sha(source/f'rows/{m}_n{n}.json')} for m in METHODS for n in BUDGETS]
        for n in BUDGETS:
            guard();comparison_tick=time.monotonic()
            record=prescribed_comparison(load(source/f'rows/{METHODS[0]}_n{n}.json'),load(source/f'rows/{METHODS[1]}_n{n}.json'))
            record['comparison_seconds']=time.monotonic()-comparison_tick
            name=f'comparisons/n{n}.json';save(output/name,record)
            comparisons.append({'budget':n,'path':name,'sha256':sha(output/name)})
            counts['comparisons_completed']+=1;new_counts['comparisons_completed']+=1
            checkpoint('comparing');guard()
        save(output/'results.json',rows)
        summary={'status':'complete_public_information_diagnostic','source_directory':source.relative_to(ROOT).as_posix(),
            'recovery_scope':'preserved full sequence and six rows; only three prescribed comparisons newly computed',
            'counts':counts,'new_counts':new_counts,'budgets':list(BUDGETS),'methods':list(METHODS),
            'rows':rows,'comparisons':comparisons,'public_identity':load(source/'public_inputs.json')['public_identity'],
            'original_failure_sha256':sha(source/'failure.json'),'previous_execution_body_seconds':previous,
            'recovery_execution_body_seconds':time.monotonic()-tick,'execution_body_seconds':previous+time.monotonic()-tick,
            'selected_order_sha256':sha(source/'selected_order.json'),'selection_steps_sha256':sha(source/'selection_steps.jsonl'),
            'completed_at_utc':utc(),'overall_research_goal_achieved':False,'submission_ready':False}
        save(output/'summary.json',summary);checkpoint('complete')
        return {'status':summary['status'],'counts':counts,'new_counts':new_counts,
                'cumulative_seconds':summary['execution_body_seconds']}
    except Exception as exc:
        status='resource_limit_incomplete' if isinstance(exc,TimeoutError) else 'failed';checkpoint(status)
        saved={'status':status,'exception':type(exc).__name__,'message':str(exc),'counts':counts,'new_counts':new_counts,
            'previous_execution_body_seconds':previous,'recovery_execution_body_seconds':time.monotonic()-tick,
            'cumulative_execution_body_seconds':previous+time.monotonic()-tick,'no_automatic_retry':True}
        save(output/('resource_limit.json' if isinstance(exc,TimeoutError) else 'failure.json'),saved)
        if isinstance(exc,TimeoutError): return saved
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('prepare','execute'))
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--pre-audit',type=Path,default=Path('reviews/sampling_design_recovery_pre_execution_audit.json'))
    args=parser.parse_args()
    result=prepare(args.source,args.output) if args.mode=='prepare' else execute(args.source,args.output,args.pre_audit)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__': main()
