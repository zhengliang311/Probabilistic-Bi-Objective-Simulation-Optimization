"""Independent LR source, calibration and complete output audit.

No original response value or production inference function is read/called.
The previous exact saved-response audit is inherited only through hashes.
"""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
PREVIOUS=ROOT/'outputs/regression_information_ablation'
ORIGINAL=ROOT/'outputs/medium_budget_development'
ARM='unknown_slopes_ellipsoid'
METHODS=('ellipsoid_and_variance_upper','joint_likelihood_region')
BUDGETS=(60,240,960)
RHOS=('1/2','4/5','9/10','1')
mp.mp.dps=90


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def m(value):
    value=F(value);return mp.mpf(value.numerator)/value.denominator
def pair(value):
    lo,hi=map(F,value);assert lo<=hi;return lo,hi
def midpoint(value):
    lo,hi=pair(value);return (lo+hi)/2
def close(a,b): assert math.isclose(float(a),float(b),rel_tol=2e-11,abs_tol=3e-13),(a,b)
def contains(serial,value,tolerance='1e-75'):
    lo,hi=pair(serial);tol=mp.mpf(tolerance)
    assert m(lo)-tol<=value<=m(hi)+tol,(serial,mp.nstr(value,70))


_spec=importlib.util.spec_from_file_location('independent_preceding_regression_audit',
    ROOT/'reviews/audit_regression_information_output.py')
_prior=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_prior)
optimum=_prior.optimum


def root(c,n,side):
    lo,hi=(mp.mpf(1)/16,mp.mpf(1)) if side=='lower' else (mp.mpf(1),mp.mpf(4))
    for _ in range(265):
        x=(lo+hi)/2;g=n*(x-1-mp.log(x))
        if (g>c)==(side=='lower'): lo=x
        else: hi=x
    return (lo+hi)/2


@lru_cache(maxsize=None)
def independent_cdf(c_exact,n):
    """Direct convolution quadrature, not the producer antiderivative."""
    c=m(c_exact)
    if c==0: return mp.mpf(0)
    lower,upper=root(c,n,'lower'),root(c,n,'upper')
    nu=n-6;shape=mp.mpf(nu)/2
    constant=shape*mp.log(mp.mpf(n)/2)-mp.loggamma(shape)
    def integrand(x):
        h=c-n*(x-1-mp.log(x))
        if h<=0: return mp.mpf(0)
        conditional=mp.gammainc(3,0,h/2,regularized=True)
        density=mp.exp(constant+(shape-1)*mp.log(x)-n*x/2)
        return conditional*density
    return mp.quad(integrand,[lower,1,upper])


def calibration_check(record,n):
    assert record['sample_size']==n and record['regression_rank']==6 and record['degrees']==n-6
    assert record['verified'] is True and F(record['target'])==F(19,20) and F(record['delta'])==F(1,20)
    left,right=map(F,record['initial_critical_bracket']);assert (left,right)==(F(0),F(64))
    assert independent_cdf(right,n)>=m(F(19,20))
    checked=1
    for item in record['trace']:
        c=F(item['critical_exact']);assert c==(left+right)/2
        cdf=independent_cdf(c,n);contains(item['cdf_interval'],cdf)
        lo,hi=pair(item['cdf_interval']);assert hi-lo<=F(1,10**8)
        if item['action']=='move_upper':
            assert lo>=F(19,20);right=c
        else:
            assert item['action']=='move_lower' and hi<=F(19,20);left=c
        assert list(map(F,item['bracket_after']))==[left,right];checked+=1
    assert [left,right]==list(map(F,record['critical_bracket']))
    assert F(record['c_lower'])==left and F(record['c_upper'])==right
    assert right-left==F(record['critical_bracket_width_exact'])<=F(1,10**5)
    assert record['critical_bisections']==len(record['trace'])==23
    assert record['cdf_evaluations']==24 and record['root_bisections_per_side']==88
    for edge in ('lower','upper'):
        detail=record[edge+'_cdf_record'];c=F(detail['critical_exact'])
        assert c==(left if edge=='lower' else right)
        contains(detail['cdf_interval'],independent_cdf(c,n))
        roots=detail['root_enclosures']
        xboxes=[]
        for side in ('lower','upper'):
            box=list(map(F,roots['normalized_'+side+'_root_bracket']));xboxes.append(box)
            gl=n*(m(box[0])-1-mp.log(m(box[0])));gh=n*(m(box[1])-1-mp.log(m(box[1])))
            if side=='lower': assert gl>=m(c)>=gh
            else: assert gl<=m(c)<=gh
            assert roots[side+'_root_bisections']==88
        lower_root,upper_root=root(m(c),n,'lower'),root(m(c),n,'upper')
        for actual,box in zip((lower_root,upper_root),xboxes): assert m(box[0])<=actual<=m(box[1])
        mass=mp.gammainc(mp.mpf(n-6)/2,n*lower_root/2,n*upper_root/2,regularized=True)
        contains(detail['chi_square_mass_interval'],mass)
        contains(detail['erlang_correction_interval'],mass-independent_cdf(c,n))
        assert F(detail['cdf_width_exact'])==pair(detail['cdf_interval'])[1]-pair(detail['cdf_interval'])[0]
    assert pair(record['cdf_interval_at_lower'])[1]<=F(19,20)
    assert pair(record['cdf_interval_at_upper'])[0]>=F(19,20)
    return checked


def prepared(source,expected_workers=3):
    protocol,ready,model,designs,inputs,baseline,calibration=(read(source/name) for name in
        ('protocol.json','ready.json','public_model.json','prepared_designs.json','statistical_inputs.json',
         'baseline_results.json','calibration.json'))
    assert ready['new_source_hashes']==protocol['new_source_hashes']
    assert ready['predecessor_hashes']==protocol['predecessor_hashes']
    for name,value in ready['new_source_hashes'].items():
        assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==value,name
    for name,value in ready['predecessor_hashes'].items(): assert sha(ROOT/name)==value,name
    for name,value in ready['input_hashes'].items(): assert sha(source/name)==value,name
    prior_audit=read(ROOT/'reviews/regression_information_output_independent_audit.json')
    assert prior_audit['status']=='passed' and prior_audit['exact_WLS_coefficient_and_SSE_states_checked']==1152
    assert prior_audit['raw_response_records_read']==184320
    for name,field in (('results.json','results_sha256'),('summary.json','summary_sha256'),('analysis_events.jsonl','analysis_events_sha256')):
        assert sha(PREVIOUS/name)==prior_audit[field]
    assert sha(ORIGINAL/'events.jsonl')==prior_audit['source_events_sha256']
    # This response-free prior routine independently rechecks public matrices.
    inherited,inherited_data=_prior.preparation(PREVIOUS)
    assert model==inherited_data['models'][ARM]
    assert designs==read(PREVIOUS/'prepared_designs.json')[ARM]
    old_rows=[r for r in read(PREVIOUS/'results.json') if r['arm']==ARM]
    assert baseline==old_rows and len(inputs)==len(baseline)==576
    old_by_id={(r['world_index'],r['seed'],r['budget']):r for r in old_rows}
    expected={(w,s,n) for w in range(3) for s in range(64) for n in BUDGETS}
    assert set(old_by_id)==expected
    old_events={}
    for line in (PREVIOUS/'analysis_events.jsonl').open(encoding='utf-8'):
        event=json.loads(line)
        if event['event']=='recommendation_saved' and event['arm']==ARM:
            identity=(event['world_index'],event['seed'],event['budget'])
            assert identity not in old_events;old_events[identity]=event
    assert set(old_events)==expected
    snapshots={};allowed={'world_index','seed','run_id','budget','source_recommendation','source_sha256',
        'public_identity','regression_rank','degrees','coefficient_estimate_intervals','sse_interval',
        'sse_natural_interval','sse_nonnegative_intersection_applied'}
    for record in inputs:
        assert set(record)==allowed
        identity=(record['world_index'],record['seed'],record['budget']);assert identity not in snapshots
        old=old_by_id[identity];event=old_events[identity];path=ROOT/record['source_recommendation']
        assert path==PREVIOUS/old['recommendation_path']==PREVIOUS/event['path']
        assert sha(path)==record['source_sha256']==old['recommendation_sha256']==event['sha256']
        original=read(path)
        for field in ('world_index','seed','run_id','budget','public_identity','regression_rank','degrees',
                      'coefficient_estimate_intervals','sse_interval','sse_natural_interval','sse_nonnegative_intersection_applied'):
            assert record[field]==original[field]
        assert record['regression_rank']==6 and record['degrees']==record['budget']-6
        assert record['public_identity']==model['public_identity']
        snapshots[identity]=record
    assert set(snapshots)==expected
    assert protocol['methods']==list(METHODS) and protocol['new_method']==METHODS[1]
    assert protocol['budgets']==list(BUDGETS) and protocol['rhos']==list(RHOS) and protocol['seeds']==list(range(64))
    assert protocol['worlds']==[['-1/20','1'],['1/10','1'],['1/5','1']]
    assert protocol['compute_workers']==expected_workers and protocol['model_rank']==6
    assert F(protocol['optimization_tolerance_exact'])==F(1,10**8)
    assert F(protocol['risk_quantum_exact'])==F(1,10**12) and protocol['max_evaluations_per_design']==12
    assert protocol['expected_statistical_inputs']==protocol['expected_new_recommendations']==protocol['reused_baseline_recommendations']==576
    assert protocol['underlying_historical_response_count']==184320 and protocol['underlying_noise_paths']==192
    assert protocol['formal_raw_response_values_read']==protocol['new_simulator_calls']==protocol['new_independent_confirmation_samples']==0
    assert protocol['underlying_raw_event_file_bytes_hashed_only'] is True
    assert ready['statistical_inputs_reused']==576 and ready['raw_response_values_parsed']==ready['new_simulator_calls']==0
    for name in ('protocol.json','geometry.json'):
        assert sha(source/'evaluation_inputs'/name)==sha(PREVIOUS/'source_inputs'/name)
    cdf_checks=sum(calibration_check(calibration[str(n)],n) for n in BUDGETS)
    result={'status':'passed','raw_response_values_parsed':0,'sampler_calls':0,'statistical_inputs_bound':576,
        'source_response_count_inherited_from_exact_audit':184320,'source_independent_paths':192,
        'old_p6_recommendations_bound':576,'prepared_designs_checked':3,'new_calibrations_checked':3,
        'independent_LR_CDF_convolutions_checked':cdf_checks,'root_brackets_checked':12,
        'compute_workers':expected_workers,'prepared_input_hashes':ready['input_hashes'],
        'predecessor_hashes':ready['predecessor_hashes'],'new_source_hashes':ready['new_source_hashes'],
        'previous_exact_audit_sha256':sha(ROOT/'reviews/regression_information_output_independent_audit.json'),
        'source_events_sha256':prior_audit['source_events_sha256'],
        'prepared_scope':'exact equality and authenticated source chain for all 576 sufficient-statistic intervals; independent public-matrix arithmetic inherited from response-free predecessor preparation check; LR calibration by independent 90-digit direct convolution quadrature and monotone root bisection, not a new outward proof'}
    if expected_workers==1:
        failed=ROOT/'outputs/regression_joint_likelihood'
        failure=read(failed/'failure.json')
        assert failure['exception']=='PermissionError' and 'WinError 5' in failure['message']
        assert all(value==0 for value in failure['counts'].values())
        assert failure['no_resampling_or_automatic_replay'] is True
        assert not (failed/'results.json').exists() and not (failed/'analysis_events.jsonl').exists()
        for subdir in ('recommendations','evaluations'):
            assert not list((failed/subdir).glob('*.json'))
        original_ready=read(failed/'ready.json')
        original_protocol=read(failed/'protocol.json')
        assert original_protocol['compute_workers']==3
        for name in ('public_model.json','prepared_designs.json','statistical_inputs.json','baseline_results.json'):
            assert sha(source/name)==sha(failed/name)
        previous_calibration=read(failed/'calibration.json')
        for n in BUDGETS:
            before=dict(previous_calibration[str(n)]);after=dict(calibration[str(n)])
            before.pop('elapsed_seconds',None);after.pop('elapsed_seconds',None)
            assert before==after
        for name,value in ready['new_source_hashes'].items():
            if name not in ('research_v3/run_regression_lr.py','reviews/regression_lr_protocol.md'):
                assert value==original_ready['new_source_hashes'][name]
        result['preserved_parallel_startup_failure']={
            'path':str((failed/'failure.json').relative_to(ROOT)),
            'sha256':sha(failed/'failure.json'),'counts':failure['counts'],
            'no_method_output_before_deployment_change':True,
            'mathematical_source_and_statistical_input_equality_checked':True,
            'original_prepared_audit_sha256':sha(ROOT/'reviews/regression_lr_pre_execution_audit.json'),
            'original_auditor_execution_snapshot_sha256':sha(ROOT/'reviews/regression_lr_preparation_audit_execution_snapshot.py')}
    return result,{'protocol':protocol,'ready':ready,'model':model,'prepared_designs':designs,
        'snapshots':snapshots,'baseline':baseline,'baseline_by_id':old_by_id,
        'designs':inherited_data['designs'][ARM],'objectives':inherited_data['objectives'],
        'scales':inherited_data['scales'],'truth':inherited_data['truth'],'calibration':calibration}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/regression_joint_likelihood')
    parser.add_argument('--mode',choices=('prepared','full'),required=True)
    parser.add_argument('--expected-workers',type=int,choices=(1,3),default=3)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    started=time.monotonic();result,data=prepared(args.source,args.expected_workers)
    if args.mode=='full': result.update(full_audit(args.source,data))
    result.update(checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        elapsed_seconds=time.monotonic()-started,audit_mode=args.mode,audit_source_sha256=sha(Path(__file__)),
        production_inference_modules_imported=[],original_response_values_read=0)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:result[key] for key in ('status','audit_mode','elapsed_seconds','raw_response_values_parsed','sampler_calls')}))


if __name__=='__main__': main()
