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
        assert not (failed/'events.jsonl').exists()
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


NUMERIC_TOL=mp.mpf('1e-45')


def numeric_support(mean,mu,radius,h,w,conditional,cov,bounds):
    """Independent scalar support of an ellipsoid intersected with a slab."""
    low,high=bounds
    optimum=mu+w*mp.sqrt(max(mp.mpf(0),radius)/h)
    if low<=optimum<=high:
        return mean+mp.sqrt(h*radius),'unrestricted_slab_support'
    face=low if optimum<low else high
    remainder=radius-(face-mu)**2/cov
    if remainder < -NUMERIC_TOL: return None,'empty_slice'
    return mean+w*(face-mu)/cov+mp.sqrt(max(mp.mpf(0),conditional*remainder)),('lower_slab_face' if face==low else 'upper_slab_face')


def numeric_point(v,mean,mu,W,critical,n,h,w,conditional,cov,scale,bounds):
    """Independent 90-digit value, first and second derivative at a saved point.

    This evaluates the midpoint member of authenticated statistic intervals.
    It is a numerical cross-check, not new outward interval arithmetic.
    """
    low,high=bounds;z=m('1.281551565545');noise=z*scale*mp.sqrt(v)
    log=mp.log(n*v/W);radius=v*(critical+n-n*log)-W;dr=critical-n*log
    distance=max(mp.mpf(0),low-mu,mu-high)
    if radius<distance**2/cov:
        return None,None,None,'slice_not_proved_common_feasible'
    projection=mean+w*(min(high,max(low,mu))-mu)/cov+noise
    if radius<=0: return projection,None,None,'zero_radius_no_finite_tangent'
    support,branch=numeric_support(mean,mu,radius,h,w,conditional,cov,bounds)
    if support is None: return projection,None,None,'face_radius_unresolved'
    if branch=='unrestricted_slab_support': factor=h;remaining=radius
    else:
        face=low if branch=='lower_slab_face' else high
        factor=conditional;remaining=radius-(face-mu)**2/cov
    value=support+noise
    if factor==0: dh=mp.mpf(0);second_support=mp.mpf(0)
    elif remaining>0:
        dh=mp.sqrt(factor)/(2*mp.sqrt(remaining))
        second_support=-n*dh/v-mp.sqrt(factor)*dr**2/(4*remaining**mp.mpf('1.5'))
    else: return max(projection,value),None,None,'zero_face_radius_no_finite_tangent'
    derivative=dh*dr+z*scale/(2*mp.sqrt(v))
    second=second_support-z*scale/(4*v**mp.mpf('1.5'))
    assert second<0
    return max(projection,value),derivative,second,branch


def numeric_envelope(lines,bounds):
    """All intersections, independently recomputed at 90 digits."""
    candidates=list(bounds)
    for i,(a,b) in enumerate(lines):
        for c,d in lines[:i]:
            if a!=c:
                point=(d-b)/(a-c)
                if bounds[0]<=point<=bounds[1]: candidates.append(point)
    return max(min(a*x+b for a,b in lines) for x in candidates)


def risk_record(rec,snapshot,n,data,numeric):
    design=data['designs'][n]
    assert rec['budget']==n and rec['regression_rank']==6 and rec['degrees']==n-6
    assert rec['public_identity']==data['model']['public_identity']
    for field in ('coefficient_estimate_intervals','sse_interval'): assert rec[field]==snapshot[field]
    assert rec['new_simulator_calls']==rec['saved_response_records_read']==0 and rec['statistics_recomputed'] is False
    assert F(rec['critical_upper_exact'])==F(data['calibration'][str(n)]['c_upper'])
    assert F(rec['risk_quantum_exact'])==F(1,10**12) and F(rec['optimization_tolerance_exact'])==F(1,10**8)
    assert rec['max_evaluations_per_design']==12
    coef=tuple(m(midpoint(x)) for x in snapshot['coefficient_estimate_intervals'])
    W=m(midpoint(snapshot['sse_interval']));critical=m(rec['critical_upper_exact']);mu=coef[0]
    maxwidth=max(pair(x)[1]-pair(x)[0] for x in (*snapshot['coefficient_estimate_intervals'],snapshot['sse_interval']))
    numeric['max_statistic_interval_width']=max(numeric['max_statistic_interval_width'],maxwidth)
    contains(rec['variance_estimate_interval'],W/(n-6),tolerance='1e-70')
    vb=(m('1/2'),m('8/5'));ib=(m('-7/10'),m('-1/5'));cov=m(design['inverse'][0][0]);q=m('1e-12')
    vertex=min(vb[1],max(vb[0],W*mp.exp(critical/n)/n))
    radius=vertex*(critical+n-n*mp.log(n*vertex/W))-W
    reported_radius=m(rec['global_radius_upper_exact'])
    assert -NUMERIC_TOL<=reported_radius-radius<=NUMERIC_TOL
    distance=max(mp.mpf(0),ib[0]-mu,mu-ib[1])
    if rec['empty_parameter_intersection']:
        assert radius<distance**2/cov+NUMERIC_TOL
        assert rec['upper_risk_grid']==rec['accepted_keys']==rec['recommended_keys']==[]
        numeric['empty_parameter_records']+=1;return
    assert not rec['numerical_abstention'] and W>0 and radius>=distance**2/cov-NUMERIC_TOL
    assert rec['upper_risk_grid_status']=='full_domain'
    arrays=('upper_risk_grid','lower_risk_grid','per_design_gap_grid','optimization_converged',
            'evaluations_per_design','tangent_counts_per_design','proposal_variance_hex','additional_variance_points_exact')
    assert all(len(rec[k])==3125 for k in arrays)
    assert all(str(int(k))==k and 0<=int(k)<3125 for k in rec['proposal_variance_exact_overrides'])
    expected_accepted=[];last_branches=Counter();all_branches=Counter();missing=nonconverged=ambiguous=0
    maximum_gap=mp.mpf(0)
    for key,(phi,g,scale) in enumerate(zip(design['features'],data['_mp_geometry'][n],data['_mp_scales'])):
        h,w,sh,conditional=g;mean=sum((m(x)*b for x,b in zip(phi,coef)),mp.mpf(0))
        coarse,_=numeric_support(mean,mu,reported_radius,h,w,conditional,cov,ib)
        assert coarse is not None
        upper=coarse+m('1.281551565545')*scale*mp.sqrt(vb[1]);lower=None;lines=[]
        first=F(rec['proposal_variance_exact_overrides'].get(str(key),F.from_float(float.fromhex(rec['proposal_variance_hex'][key]))))
        if str(key) in rec['proposal_variance_exact_overrides']:
            assert F.from_float(float.fromhex(rec['proposal_variance_hex'][key]))!=first
            assert float(first).hex()==rec['proposal_variance_hex'][key]
            numeric['first_point_exact_overrides']+=1
        points=[first,*map(F,rec['additional_variance_points_exact'][key])]
        assert len(points)==len(set(points))==rec['evaluations_per_design'][key] and 1<=len(points)<=12
        assert all(F(1,2)<=point<=F(8,5) for point in points)
        for point in points:
            v=m(point);value,derivative,second,branch=numeric_point(v,mean,mu,W,critical,n,h,w,conditional,cov,scale,ib)
            all_branches[branch]+=1;numeric['point_evaluations_checked']+=1
            if value is not None: lower=value if lower is None else max(lower,value)
            if derivative is not None:
                lines.append((derivative,value-derivative*v))
                upper=min(upper,numeric_envelope(lines,vb))
                numeric['concave_tangents_checked']+=1
        last_branches[branch]+=1
        assert len(lines)==rec['tangent_counts_per_design'][key]
        up=rec['upper_risk_grid'][key];low=rec['lower_risk_grid'][key]
        assert type(up) is int
        assert -NUMERIC_TOL<=up*q-upper<=q+NUMERIC_TOL,(key,'upper',mp.nstr(up*q-upper,25))
        numeric['full_grid_entries_checked']+=1
        numeric['minimum_grid_boundary_distance']=min(numeric['minimum_grid_boundary_distance'],abs(upper/q-mp.nint(upper/q)))
        if low is None:
            assert lower is None;missing+=1;converged=False;assert rec['per_design_gap_grid'][key] is None
        else:
            assert type(low) is int and lower is not None and -NUMERIC_TOL<=lower-low*q<=q+NUMERIC_TOL
            assert rec['per_design_gap_grid'][key]==up-low
            assert upper>=lower-NUMERIC_TOL
            gap=upper-lower;maximum_gap=max(maximum_gap,gap)
            converged=gap<=m('1e-8')
            if abs(gap-m('1e-8'))<NUMERIC_TOL:
                numeric['audit_unresolved'].append({'budget':n,'key':key,'reason':'optimization_tolerance_contact'})
                converged=rec['optimization_converged'][key]
            assert converged==rec['optimization_converged'][key]
            numeric['minimum_grid_boundary_distance']=min(numeric['minimum_grid_boundary_distance'],abs(lower/q-mp.nint(lower/q)))
        if not converged: nonconverged+=1
        if up<=0: expected_accepted.append(key)
        elif lower is None or lower<=0: ambiguous+=1
    assert dict(last_branches)==rec['support_branch_counts']
    assert dict(all_branches)==rec['point_evaluation_branch_counts']
    assert missing==rec['missing_finite_lower_count'] and nonconverged==rec['nonconverged_design_count']
    assert ambiguous==rec['ambiguous_numeric_designs_abstained']
    if missing: assert rec['max_unrounded_gap_exact'] is None
    else: assert abs(maximum_gap-m(rec['max_unrounded_gap_exact']))<NUMERIC_TOL
    assert rec['status']==('complete_risk_bounds' if nonconverged==0 else 'valid_risk_bounds_with_unmet_optimization_precision')
    assert rec['accepted_keys']==expected_accepted
    cache_key=tuple(expected_accepted)
    if cache_key not in data['_hv_cache']:
        value,keys,frontier,combinations_checked=optimum(data['objectives'],cache_key)
        data['_hv_cache'][cache_key]=(value,keys)
        numeric['independent_portfolios_enumerated']+=combinations_checked
    value,keys=data['_hv_cache'][cache_key]
    assert F(rec['hypervolume_exact'])==value and tuple(rec['recommended_keys'])==keys
    numeric['last_branches'].update(last_branches);numeric['point_branches'].update(all_branches)
    numeric['nonconverged_designs']+=nonconverged;numeric['missing_finite_lower_designs']+=missing


def expected_evaluation(rec,w,data):
    truth=data['truth']['worlds'][w];feasible=set(truth['feasible_keys']);h0=F(truth['optimum_lower_exact'])
    assert truth['uncertain_keys']==[] and truth['feasible_keys']==truth['possibly_feasible_keys']
    assert h0==F(truth['optimum_upper_exact']) and h0>0
    selected=rec['recommended_keys'];hv=_prior.hv(data['objectives'],[k for k in selected if k in feasible])
    unsafe=any(k not in feasible for k in selected);empty=not selected
    return {'unsafe':unsafe,'empty':empty,'feasible_hypervolume_exact':str(hv),
        'relative_hypervolume_exact':str(hv/h0),'relative_hypervolume':float(hv/h0),
        'feasible_hypervolume_loss_exact':str(h0-hv),'feasible_hypervolume_loss':float(h0-hv),
        'safe_quality_success':{r:not unsafe and not empty and hv>=F(r)*h0 for r in RHOS},
        'accepted_count':len(rec['accepted_keys']),'empty_parameter_intersection':rec['empty_parameter_intersection'],
        'numerical_abstention':rec['numerical_abstention'],
        'ambiguous_numeric_designs_abstained':rec['ambiguous_numeric_designs_abstained']}


def summary_check(summary,rows):
    index={(r['world_index'],r['seed'],r['budget'],r['method']):r for r in rows}
    assert len(index)==len(rows)==1152
    assert len(summary['cells'])==18
    for cell in summary['cells']:
        w,n,method=cell['world_index'],cell['budget'],cell['method']
        selected=[index[w,s,n,method] for s in range(64)];assert cell['replications']==64
        for metric in ('unsafe','empty'): _prior.binomial_check(cell[metric],sum(r[metric] for r in selected))
        count=cell['unsafe']['count'];value=cell['unsafe']['ordinary_unadjusted_one_sided_95_upper']
        if count==64: assert value==1
        else: _prior.beta_check(value,count+1,64-count,.95)
        for rho in RHOS: _prior.binomial_check(cell['success'][rho],sum(r['safe_quality_success'][rho] for r in selected))
        for field in ('relative_hypervolume','feasible_hypervolume_loss','accepted_count','inference_seconds'):
            close(cell['mean_'+field],math.fsum(r[field] for r in selected)/64)
        for field in ('empty_parameter_intersection','numerical_abstention'):
            assert cell[field+'_count']==sum(r.get(field,False) for r in selected)
        assert cell['ambiguous_numeric_designs_abstained']==sum(r['ambiguous_numeric_designs_abstained'] for r in selected)
    seen=set()
    for row in summary['paired_method_comparisons']:
        w,n,rho=row['world_index'],row['budget'],row['rho'];assert (w,n,rho) not in seen;seen.add((w,n,rho))
        d=[int(index[w,s,n,METHODS[1]]['safe_quality_success'][rho])-int(index[w,s,n,METHODS[0]]['safe_quality_success'][rho]) for s in range(64)]
        assert row['joint_only_success']==d.count(1) and row['ellipsoid_only_success']==d.count(-1) and row['same']==d.count(0)
        close(row['paired_difference'],F(sum(d),64))
    assert seen=={(w,n,r) for w in range(3) for n in BUDGETS for r in RHOS}
    seen=set()
    for row in summary['paired_budget_comparisons']:
        w,method,lo,hi,rho=(row[k] for k in ('world_index','method','low_budget','high_budget','rho'))
        identity=(w,method,lo,hi,rho);assert identity not in seen;seen.add(identity)
        d=[int(index[w,s,hi,method]['safe_quality_success'][rho])-int(index[w,s,lo,method]['safe_quality_success'][rho]) for s in range(64)]
        assert row['improved']==d.count(1) and row['worsened']==d.count(-1) and row['same']==d.count(0)
        close(row['paired_difference'],F(sum(d),64))
    assert seen=={(w,method,lo,hi,rho) for w in range(3) for method in METHODS for lo,hi in ((60,240),(240,960)) for rho in RHOS}


def full_audit(source,data):
    data['_mp_geometry']={n:[tuple(map(m,g)) for g in data['designs'][n]['geometry']] for n in BUDGETS}
    data['_mp_scales']=tuple(map(m,data['scales']));data['_hv_cache']={}
    numeric={'full_grid_entries_checked':0,'point_evaluations_checked':0,'concave_tangents_checked':0,
        'first_point_exact_overrides':0,'independent_portfolios_enumerated':0,'empty_parameter_records':0,
        'max_statistic_interval_width':F(0),'minimum_grid_boundary_distance':mp.inf,
        'last_branches':Counter(),'point_branches':Counter(),'nonconverged_designs':0,
        'missing_finite_lower_designs':0,'audit_unresolved':[]}
    frozen={};expectations={};events=[];waited=0.;started=time.monotonic()
    def wait_until(predicate):
        nonlocal waited
        while not predicate():
            if (source/'failure.json').exists(): raise RuntimeError('Producer failure: '+str(source/'failure.json'))
            if not data.get('_wait_for_completion'): raise FileNotFoundError('Required completed producer record is absent')
            time.sleep(1);waited+=1
    for w in range(3):
        for seed in range(64):
            run_id=f'world{w}_seed{seed:02d}'
            for n in BUDGETS:
                identity=(w,seed,n)
                def is_saved():
                    nonlocal events
                    if not (source/'events.jsonl').exists(): return False
                    text=(source/'events.jsonl').read_text(encoding='utf-8')
                    # A final partial line is not a durable complete event.
                    events=[json.loads(line) for line in text.splitlines() if line.endswith('}')]
                    return any(e['event']=='recommendation_saved' and (e['world_index'],e['seed'],e['budget'])==identity for e in events)
                wait_until(is_saved)
                matching=[e for e in events if e['event']=='recommendation_saved' and (e['world_index'],e['seed'],e['budget'])==identity]
                assert len(matching)==1;event=matching[0];path=source/event['path']
                assert path==source/'recommendations'/f'{run_id}_n{n}.json'
                assert sha(path)==event['sha256'];snapshot=data['snapshots'][identity]
                assert event['statistic_source_sha256']==snapshot['source_sha256']
                rec=read(path);assert (rec['world_index'],rec['seed'],rec['run_id'],rec['method'])==(w,seed,run_id,METHODS[1])
                risk_record(rec,snapshot,n,data,numeric)
                frozen[identity]=(event['path'],event['sha256'],rec['inference_seconds'])
                expectations[identity]=expected_evaluation(rec,w,data)
                if len(frozen)%12==0:
                    print(f'Independently checked {len(frozen)}/576 recommendations; {numeric["full_grid_entries_checked"]} risk entries; elapsed {time.monotonic()-started:.1f}s',flush=True)
    wait_until(lambda:(source/'summary.json').exists())
    rows=read(source/'results.json');comparison=read(source/'comparison_results.json');summary=read(source/'summary.json')
    assert len(rows)==576 and len(comparison)==1152
    assert comparison==[dict(r,method=METHODS[0],source_role='reused_predecessor_p6_recommendation') for r in data['baseline']]+rows
    row_map={(r['world_index'],r['seed'],r['budget']):r for r in rows};assert set(row_map)==set(frozen)
    for identity,(name,digest,elapsed) in frozen.items():
        row=row_map[identity];assert sha(source/name)==digest==row['recommendation_sha256']
        assert row['recommendation_path']==name and row['inference_seconds']==elapsed
        for key,value in expectations[identity].items(): assert row[key]==value,(identity,key,row[key],value)
    events=[json.loads(line) for line in (source/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(events)==768
    position=0
    for w in range(3):
        for seed in range(64):
            run_id=f'world{w}_seed{seed:02d}'
            for n in BUDGETS:
                event=events[position];position+=1
                assert (event['event'],event['world_index'],event['seed'],event['budget'])==('recommendation_saved',w,seed,n)
                assert event['sha256']==frozen[w,seed,n][1]
            event=events[position];position+=1
            assert (event['event'],event['world_index'],event['seed'],event['recommendations'])==('run_evaluated',w,seed,3)
            assert read(source/'evaluations'/f'{run_id}.json')==[row_map[w,seed,n] for n in BUDGETS]
    counts=summary['counts']
    assert counts['statistical_inputs_submitted']==counts['statistical_inputs_used']==counts['new_recommendations']==576
    assert counts['paths_completed']==192 and counts['raw_response_values_read']==counts['new_simulator_calls']==counts['new_independent_confirmation_samples']==0
    close(counts['inference_seconds'],math.fsum(x[2] for x in frozen.values()))
    assert summary['compute_workers']==data['protocol']['compute_workers'] and summary['underlying_paths']==192
    assert summary['comparison_records']==1152 and summary['reused_baseline_recommendations']==576
    assert summary['underlying_historical_raw_responses']==184320
    assert summary['protocol_sha256']==sha(source/'protocol.json') and summary['events_sha256']==sha(source/'events.jsonl')
    assert summary['new_source_hashes']==data['ready']['new_source_hashes']
    assert read(source/'started.json')['ready_sha256']==sha(source/'ready.json')
    for name,value in data['ready']['input_hashes'].items(): assert sha(source/name)==value
    summary_check(summary,comparison)
    return {'status':'passed' if not numeric['audit_unresolved'] else 'audit_unresolved',
        'recommendations_checked':576,'full_risk_grid_entries_checked':numeric['full_grid_entries_checked'],
        'results_sha256':sha(source/'results.json'),'summary_sha256':sha(source/'summary.json'),
        'events_sha256':sha(source/'events.jsonl'),'comparison_results_sha256':sha(source/'comparison_results.json'),
        'raw_response_values_parsed':0,'sampler_calls':0,'evaluation_records_checked':576,
        'evaluation_files_checked':192,'analysis_events_checked':768,'comparison_records_checked':1152,
        'summary_cells_checked':18,'paired_method_cells_checked':36,'paired_budget_cells_checked':48,
        'binomial_reference_intervals_checked':108,'one_sided_binomial_bounds_checked':18,
        'point_evaluations_checked':numeric['point_evaluations_checked'],'concave_tangents_checked':numeric['concave_tangents_checked'],
        'first_point_exact_overrides_checked':numeric['first_point_exact_overrides'],
        'distinct_accepted_sets_checked':len(data['_hv_cache']),'independent_portfolios_enumerated':numeric['independent_portfolios_enumerated'],
        'nonconverged_designs':numeric['nonconverged_designs'],'missing_finite_lower_designs':numeric['missing_finite_lower_designs'],
        'empty_parameter_records':numeric['empty_parameter_records'],
        'support_branch_counts':dict(numeric['last_branches']),'point_evaluation_branch_counts':dict(numeric['point_branches']),
        'maximum_statistic_input_interval_width_exact':str(numeric['max_statistic_interval_width']),
        'minimum_scaled_grid_boundary_distance_numeric':mp.nstr(numeric['minimum_grid_boundary_distance'],60),
        'audit_unresolved':numeric['audit_unresolved'],'audit_unresolved_count':len(numeric['audit_unresolved']),
        'producer_wait_seconds':waited,'full_check_elapsed_seconds':time.monotonic()-started,
        'exact_scope':'all source and snapshot hashes; all 576 statistic interval records; saved variance point rational domains and identities; integer acceptance and complete independent frontier portfolio enumeration; all recommendation/evaluation/event joins; all rational feasible hypervolumes, losses, quality successes and paired counts. Original exact WLS audit inherited through authenticated hashes, not repeated.',
        'high_precision_scope':'all 1.8 million available risk entries and every saved point: independent 90-digit midpoint-member LR radius, constrained support, derivatives, negative second derivative, all-intersection global tangent envelope, feasible lower bound and quantization checks with 1e-45 numerical comparison tolerance. This is neither a second outward arithmetic proof for every member of input statistic intervals nor an additional 90-digit global optimizer; full-domain enclosure follows the independently reviewed concavity/tangent construction. Primitive calibration separately checked by direct convolution. Unadjusted binomial endpoints checked by independent beta CDF.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/regression_joint_likelihood')
    parser.add_argument('--mode',choices=('prepared','full'),required=True)
    parser.add_argument('--expected-workers',type=int,choices=(1,3),default=3)
    parser.add_argument('--wait-for-completion',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    started=time.monotonic();result,data=prepared(args.source,args.expected_workers)
    if args.mode=='full':
        data['_wait_for_completion']=args.wait_for_completion
        result.update(full_audit(args.source,data))
    result.update(checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        elapsed_seconds=time.monotonic()-started,audit_mode=args.mode,audit_source_sha256=sha(Path(__file__)),
        production_inference_modules_imported=[],original_response_values_read=0)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({key:result[key] for key in ('status','audit_mode','elapsed_seconds','raw_response_values_parsed','sampler_calls')}))


if __name__=='__main__': main()
