"""Independent public-geometry and radial-calibration audit.

No production mathematical module, observation parser, sampler or inference
function is imported. The completed-output audit checks saved scalar evidence,
integration trees and the critical-value bisection; it never reruns integration.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Context, Decimal, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import heapq
from itertools import product
import json
from math import lcm
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
PUBLIC_PATH='outputs/full_domain_budget_performance/public_model.json'
PREPARED_PATH='outputs/full_domain_budget_performance/prepared_designs.json'
PUBLIC_SHA='8aa04692255e4b865f0c7033a77e73341856d9ca1ffe05575fd4237beabfff2e'
PREPARED_SHA='cd56d44f48d6c8c783be4d5192fb6a0c06402be4d6609b2370d9154117e4a923'
Z=F(1281551565545,10**12)
NU=3119
TARGET=F(19,20)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def interval(values):
    assert len(values)==2
    a,b=map(F,values);assert a<=b
    return a,b


def add(a,b):return a[0]+b[0],a[1]+b[1]
def subtract(a,b):return a[0]-b[1],a[1]-b[0]
def multiply(a,b):
    values=[x*y for x in a for y in b]
    return min(values),max(values)
def divide(a,b):
    assert b[0]>0
    return multiply(a,(1/b[1],1/b[0]))
def square(a):
    return (F(0) if a[0]<=0<=a[1] else min(x*x for x in a),max(x*x for x in a))
def encloses(saved,expected):
    a,b=interval(saved);assert a<=expected[0]<=expected[1]<=b
def probability(values):
    a,b=interval(values);assert 0<=a<=b<=1
    return a,b
def m(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator
def contains_numeric(saved,value,tolerance='1e-65'):
    a,b=interval(saved);tol=mp.mpf(tolerance)
    assert m(a)-tol<=value<=m(b)+tol,(str(a),str(value),str(b))


def inverse(matrix):
    n=len(matrix)
    assert n and all(len(row)==n for row in matrix)
    work=[[F(value) for value in row]+[F(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    for column in range(n):
        pivot=next(row for row in range(column,n) if work[row][column])
        work[column],work[pivot]=work[pivot],work[column]
        value=work[column][column];work[column]=[x/value for x in work[column]]
        for row in range(n):
            if row!=column:
                coefficient=work[row][column]
                if coefficient:work[row]=[a-coefficient*b for a,b in zip(work[row],work[column])]
    assert [row[:n] for row in work]==[[F(i==j) for j in range(n)] for i in range(n)]
    return [row[n:] for row in work]


def public_geometry(public,prepared):
    """Rebuild the entire public Gram and inverse using an independent integer scaling."""
    controls=list(product(range(5),repeat=5))
    features=[(F(1),*(F(value,4) for value in row)) for row in controls]
    assert [tuple(map(F,row)) for row in public['features']]==features
    scales=[]
    for row in controls:
        a,r,b,d,h=(F(value,4) for value in row)
        scales.append(F(52,100)-F(8,100)*r-F(6,100)*b-F(7,100)*d-F(4,100)*h+F(4,100)*a*(1-a))
    assert list(map(F,public['scales']))==scales and all(s>0 for s in scales)
    assert public['regression_rank']==6 and prepared['regression_rank']==6
    assert prepared['sample_size']==3125 and prepared['degrees']==NU
    assert prepared['sampling_keys']==list(range(3125))
    assert prepared['public_identity']==public['public_identity']
    assert list(map(F,public['intercept_bounds']))==[F(-7,10),F(-1,5)]
    assert list(map(F,public['variance_bounds']))==[F(1,2),F(8,5)]
    assert all(F(value)==0 for value in public['offsets'])
    scaled_s=[s*400 for s in scales];assert all(value.denominator==1 for value in scaled_s)
    denominators=[int(value)**2 for value in scaled_s]
    common=lcm(*denominators)
    A=[[0]*6 for _ in range(6)]
    integer_features=[(4,*row) for row in controls]
    for f,denominator in zip(integer_features,denominators):
        weight=common//denominator
        for i in range(6):
            for j in range(i,6):A[i][j]+=weight*f[i]*f[j]
    for i in range(6):
        for j in range(i):A[i][j]=A[j][i]
    precision=[[F(10000*value,common) for value in row] for row in A]
    Ai=inverse(A);inverse_denominator=lcm(*(x.denominator for row in Ai for x in row))
    B=[[int(value*inverse_denominator) for value in row] for row in Ai]
    covariance=[[F(common*value,10000*inverse_denominator) for value in row] for row in B]
    assert precision==[list(map(F,row)) for row in prepared['precision_matrix_exact']]
    assert covariance==[list(map(F,row)) for row in prepared['inverse_precision_exact']]
    assert [[sum((precision[i][k]*covariance[k][j] for k in range(6)),F(0)) for j in range(6)] for i in range(6)]==[[F(i==j) for j in range(6)] for i in range(6)]
    h_values=[];hat=[]
    for f,denominator in zip(integer_features,denominators):
        quadratic=sum(f[i]*B[i][j]*f[j] for i in range(6) for j in range(6))
        value=F(common*quadratic,160000*inverse_denominator)
        h_values.append(value);hat.append(F(common*quadratic,inverse_denominator*denominator))
    assert all(value>0 for value in h_values) and all(0<value<=1 for value in hat)
    assert sum(hat,F(0))==6
    assert prepared['geometry_columns']==['leverage','intercept_covariance','slope_leverage','conditional_leverage']
    assert len(prepared['design_geometry_exact'])==3125
    for f,value,saved in zip(integer_features,h_values,prepared['design_geometry_exact']):
        w=F(common*sum(f[i]*B[i][0] for i in range(6)),40000*inverse_denominator)
        slope=F(common*sum(f[i]*B[i][j]*f[j] for i in range(1,6) for j in range(1,6)),160000*inverse_denominator)
        conditional=value-w*w/covariance[0][0]
        assert list(map(F,saved))==[value,w,slope,conditional]
    squares=[Z*Z*s*s/h for s,h in zip(scales,h_values)]
    minimum,maximum=min(squares),max(squares)
    return {'features':features,'scales':scales,'precision':precision,'covariance':covariance,
            'h':h_values,'hat':hat,'k_squared':squares,
            'minimum_keys':[i for i,value in enumerate(squares) if value==minimum],
            'maximum_keys':[i for i,value in enumerate(squares) if value==maximum]}


def check_geometry(saved,public,prepared):
    rebuilt=public_geometry(public,prepared)
    for key,value in dict(rank=6,degrees=NU,sample_count=3125,design_count=3125,control_variables=5,
                          candidate_levels_per_variable=[5]*5,public_identity=public['public_identity'],
                          prepared_identity=prepared['prepared_identity'],sampling_keys=list(range(3125)),
                          matrix_entries_reconstructed=36,public_leverages_reconstructed=3125,public_scale_count=3125).items():assert saved[key]==value,key
    assert list(map(F,saved['levels_exact']))==[F(i,4) for i in range(5)] and F(saved['z_plus_exact'])==Z
    assert [list(map(F,row)) for row in saved['precision_matrix_exact']]==rebuilt['precision']
    assert [list(map(F,row)) for row in saved['inverse_precision_exact']]==rebuilt['covariance']
    assert list(map(F,saved['h_exact']))==rebuilt['h']
    assert list(map(F,saved['hat_diagonal_exact']))==rebuilt['hat'] and F(saved['hat_trace_exact'])==6
    assert list(map(F,saved['k_squared_exact']))==rebuilt['k_squared']
    for prefix,function in [('min',min),('max',max)]:
        value=function(rebuilt['k_squared']);root=interval(saved['k_'+prefix+'_interval'])
        assert 0<root[0] and root[0]**2<=value<=root[1]**2
        assert F(saved['k_'+prefix+'_squared_exact'])==value
        assert saved['k_'+prefix+'_keys']==[i for i,item in enumerate(rebuilt['k_squared']) if item==value]
    assert saved['matrix_inverse_and_full_record_identity_verified'] is True
    for key in ('new_scalar_responses','old_response_values_parsed','new_statistical_fits','new_recommendations','random_generator_calls'):assert saved[key]==0
    return rebuilt


def numeric_chi_square6_cdf(q):
    q=m(q);assert q>=0
    u=q/2
    return 1-mp.exp(-u)*(1+u+u*u/2)


def numeric_radial_survival(h):
    h=m(h);assert h>=0
    u=h*h/2
    return mp.exp(-u)*(1+u+u*u/2)


@lru_cache(maxsize=16384)
def _numeric_chi_square3119_cdf(q,digits):
    q=m(q);assert q>=0
    return mp.gammainc(mp.mpf(NU)/2,0,q/2,regularized=True)


def numeric_chi_square3119_cdf(q):return _numeric_chi_square3119_cdf(F(q),mp.mp.dps)


def numeric_radial_ratio(h,c,k_min,k_max):
    h,c=m(h),m(c)
    if h==c:return mp.mpf(1)
    k=k_max if h<c else k_min
    return (h+k)/(c+k)


def radial_ratio_interval(h,c,k_min,k_max):
    h,c=F(h),F(c);assert h>=0 and c>=0
    if h==c:return F(1),F(1)
    lo,hi=interval(k_max if h<c else k_min)
    assert lo>0
    values=[(h+k)/(c+k) for k in (lo,hi)]
    return min(values),max(values)


def reliable_sign(bounds):
    a,b=probability(bounds)
    return 'below_target' if b<TARGET else 'at_or_above_target' if a>=TARGET else 'undetermined'


def directed_recurrence(initial,argument,terms):
    """Independent 90-digit directed recurrence from saved outward inputs.

    This verifies positive rational recurrence algebra. The initial exponential
    and normal-CDF evidence is separately checked numerically, so this does not
    turn the whole independent audit into a second transcendental proof.
    """
    assert 0<=terms<=1559
    down=Context(prec=90,rounding=ROUND_FLOOR);up=Context(prec=90,rounding=ROUND_CEILING)
    def convert(value,context):
        value=F(value)
        return context.divide(Decimal(value.numerator),Decimal(value.denominator))
    qlo,qhi=interval(argument);tlo,thi=interval(initial)
    assert 0<=qlo<=qhi and 0<=tlo<=thi
    ulo=down.divide(convert(qlo,down),Decimal(2));uhi=up.divide(convert(qhi,up),Decimal(2))
    left,right=convert(tlo,down),convert(thi,up);slo=shi=Decimal(0)
    for j in range(terms):
        slo=down.add(slo,left);shi=up.add(shi,right)
        if j+1<terms:
            denominator=Decimal(2*j+3)/Decimal(2)
            left=down.divide(down.multiply(left,ulo),denominator)
            right=up.divide(up.multiply(right,uhi),denominator)
    return (F(slo),F(shi)),(F(left),F(right))


def check_point_record(record,counts):
    q=F(record['q_exact']);assert q>=0 and record['degrees']==NU and record['precision']==80
    assert 0<=record['before_seconds']<600<=10**6
    assert record['after_seconds']>=record['before_seconds']
    assert abs(record['atomic_seconds']-(record['after_seconds']-record['before_seconds']))<1e-9
    terms,updates=record['recurrence_terms_completed'],record['recurrence_updates_completed']
    assert type(terms) is int and type(updates) is int and 0<=terms<=1559 and 0<=updates<=1558
    counts['point_records_checked']+=1;counts['recurrence_terms_accounted']+=terms;counts['recurrence_updates_accounted']+=updates
    if q==0 and record['status']=='completed':
        assert record['zero_argument_identity'] is True and terms==updates==0
        assert record['normal_base_interval'] is record['initial_term_interval'] is record['correction_interval'] is None
        assert interval(record['raw_cdf_interval'])==probability(record['cdf_interval'])==(F(0),F(0))
        counts['zero_argument_identities']+=1
    elif record['status']=='completed':
        assert record['zero_argument_identity'] is False and terms==1559 and updates==1558
        argument=interval(record['argument_interval']);assert argument[0]<=q<=argument[1]
        base=interval(record['normal_base_interval']);initial=interval(record['initial_term_interval'])
        contains_numeric(base,mp.erf(mp.sqrt(m(q)/2)))
        contains_numeric(initial,2*mp.sqrt(m(q)/(2*mp.pi))*mp.exp(-m(q)/2))
        expected,_=directed_recurrence(initial,argument,terms)
        encloses(record['correction_interval'],expected)
        raw=interval(record['raw_cdf_interval']);encloses(raw,subtract(base,interval(record['correction_interval'])))
        assert probability(record['cdf_interval'])==(max(F(0),raw[0]),min(F(1),raw[1]))
        contains_numeric(record['cdf_interval'],numeric_chi_square3119_cdf(q))
        counts['complete_directed_recurrences_checked']+=1;counts['independent_gamma_point_checks']+=1
    else:
        assert record['status']=='failed' and record['failure'] is not None and record['cdf_interval'] is None
        assert updates in (max(0,terms-1),min(terms,1558))
        if 'initial_term_interval' in record:
            expected,current=directed_recurrence(record['initial_term_interval'],record['argument_interval'],terms)
            if record.get('partial_correction_interval') is not None:encloses(record['partial_correction_interval'],expected)
        counts['failed_point_records_preserved']+=1
    if record['status']=='completed':
        assert record['failure'] is None
        assert record['finished_after_deadline']==(record['after_seconds']>=600)
        return probability(record['cdf_interval'])
    return None


def check_engine(engine):
    assert engine['degrees']==NU and engine['precision']==80
    assert engine['point_limit']==8192 and engine['shared_seconds_limit']==600
    assert engine['simulation_evaluations']==engine['statistical_fits']==engine['recommendations']==0
    cost=engine['counts'];assert all(type(value) is int and value>=0 for value in cost.values())
    points=engine['point_records'];chi6=engine['chi6_records'];counts=Counter();by_q={};point_map={};chi6_map={}
    assert [row['point_id'] for row in points]==list(range(len(points)))
    last_before=F(0)
    for row in points:
        assert row['before_seconds']>=last_before;last_before=row['after_seconds']
        cdf=check_point_record(row,counts)
        if cdf is not None:
            q=F(row['q_exact']);assert q not in by_q
            by_q[q]=cdf;point_map[row['point_id']]=row
    assert [row['chi6_id'] for row in chi6]==list(range(len(chi6)))
    for row in chi6:
        assert row['precision']==80 and 0<=row['before_seconds']<600 and row['after_seconds']>=row['before_seconds']
        q=F(row['q_exact']);assert q>=0
        if row['status']=='completed':
            value=probability(row['sf_interval']);contains_numeric(value,1-numeric_chi_square6_cdf(q))
            if q==0:assert value==(F(1),F(1))
            assert q not in chi6_map;chi6_map[q]=row
            counts['chi6_finite_formula_records_checked']+=1
        else:
            assert row['status']=='failed' and 'exception_type' in row
            counts['failed_chi6_records_preserved']+=1
    events=engine['budget_events']
    for event in events:
        assert event['point_limit']==8192 and 0<=event['point_attempts']<=8192
        if event['reason']=='point_budget_exhausted':assert event['point_attempts']==8192 and event['elapsed_seconds']<600
        else:assert event['reason']=='time_budget_exhausted' and event['elapsed_seconds']>=600
    by_operation=Counter(event['operation'] for event in events)
    assert cost['budget_rejections']==len(events)
    assert cost['point_attempts']==len(points)<=8192
    assert cost['point_completed']==len(point_map)
    assert cost['point_failed']==sum(row['status']=='failed' for row in points)
    assert cost['point_completed']+cost['point_failed']==len(points)
    assert cost['cache_misses']==len(points)+by_operation['uncached_cdf_point']
    assert cost['cdf_point_requests']==cost['cache_hits']+cost['cache_misses']+by_operation['cdf_point_request']
    assert cost['recurrence_terms_completed']==counts['recurrence_terms_accounted']
    assert cost['recurrence_updates_completed']==counts['recurrence_updates_accounted']
    assert cost['chi6_formula_attempts']==len(chi6)
    assert cost['chi6_formula_completed']==len(chi6_map)
    assert cost['chi6_formula_failed']==sum(row['status']=='failed' for row in chi6)
    assert cost['chi6_sf_requests']==cost['chi6_cache_hits']+len(chi6)+by_operation['chi_square6_sf']+by_operation['chi_square6_finite_formula']
    cache=engine['cdf_cache_entries'];assert len(cache)==len(point_map)
    assert [row['point_id'] for row in cache]==list(point_map)
    for row in cache:
        assert row['degrees']==NU and row['precision']==80
        assert F(row['q_exact'])==F(point_map[row['point_id']]['q_exact'])
    if not cost['point_failed'] and not cost['chi6_formula_failed']:
        positive_points=sum(F(row['q_exact'])>0 for row in points)
        positive_chi6=sum(F(row['q_exact'])>0 for row in chi6)
        assert cost['normal_cdf_requests']==positive_points
        assert cost['explicit_sqrt_requests']==2*positive_points
        assert cost['explicit_exp_requests']==positive_points+positive_chi6
    all_ends=[row['after_seconds'] for row in points+chi6]+[event['elapsed_seconds'] for event in events]
    assert engine['elapsed_seconds']>=max(all_ends,default=0)
    def lookup(name,q):
        q=F(q)
        if name=='chi_square_3119':return by_q[q]
        sf=interval(chi6_map[q]['sf_interval']);return 1-sf[1],1-sf[0]
    return {'counts':dict(counts),'engine_counts_verified':cost,'point_map':point_map,'chi6_map':chi6_map,'lookup':lookup}


def check_quantile_trace(entry,cdf_lookup=None):
    """Reconstruct partial or complete fixed expansion/bisection evidence."""
    name=entry['name'];assert name in ('chi_square_6','chi_square_3119')
    target=F(39,40) if name=='chi_square_6' else F(1,40)
    assert F(entry['target_exact'])==target and F(entry['width_target_exact'])==F(1,10**10)
    assert entry['maximum_expansions']==32 and entry['maximum_bisections']==96
    lower,upper=F(0),F(1);lower_cdf=(F(0),F(0));upper_cdf=None
    expansions=bisections=0;phase='upper';partial=False;undetermined=False;verified=0
    for index,row in enumerate(entry['trace']):
        assert not partial and not undetermined
        assert row['operation']==('quantile_upper_' if phase=='upper' else 'quantile_midpoint_')+name
        expected=upper if phase=='upper' else (lower+upper)/2
        assert F(row['argument_exact'])==expected
        assert 'counts_before' in row
        if 'cdf_interval' not in row:
            assert index==len(entry['trace'])-1 and 'counts_after' not in row
            partial=True;break
        value=probability(row['cdf_interval']);assert 'counts_after' in row
        reference=numeric_chi_square6_cdf(expected) if name=='chi_square_6' else numeric_chi_square3119_cdf(expected)
        contains_numeric(value,reference)
        if cdf_lookup is not None:
            expected_value=interval(cdf_lookup(name,expected))
            if name=='chi_square_3119':assert value==expected_value
            else:encloses(value,expected_value)
        verified+=1
        if phase=='upper':
            assert expansions<=32
            upper_cdf=value
            if value[0]>=target:
                phase='midpoint'
            else:
                if value[1]<=target:lower,lower_cdf=upper,value
                else:
                    assert entry['status']=='undetermined' and index==len(entry['trace'])-1
                    undetermined=True;continue
                if expansions==32:
                    assert entry['status']=='upper_not_proved' and index==len(entry['trace'])-1
                else:upper*=2;expansions+=1;upper_cdf=None
        else:
            assert upper-lower>F(1,10**10) and bisections<96
            if value[0]>=target:
                upper,upper_cdf=expected,value;action='move_upper'
            elif value[1]<=target:
                lower,lower_cdf=expected,value;action='move_lower'
            else:
                assert entry['status']=='undetermined' and index==len(entry['trace'])-1
                assert 'action' not in row;undetermined=True;continue
            assert row['action']==action and list(map(F,row['bracket_after_exact']))==[lower,upper]
            bisections+=1
    assert F(entry['lower_exact'])==lower and F(entry['upper_exact'])==upper
    assert interval(entry['lower_cdf_interval'])==lower_cdf
    if upper_cdf is not None:
        assert interval(entry['upper_cdf_interval'])==upper_cdf
        assert F(entry['upper_cdf_argument_exact'])==upper
    else:assert entry['upper_cdf_interval'] is None and entry['upper_cdf_argument_exact'] is None
    assert entry['upper_verified']==(phase=='midpoint')
    if 'bisections_completed' in entry:assert entry['bisections_completed']==bisections
    if entry['status']=='completed':
        assert not partial and not undetermined and phase=='midpoint'
        assert lower_cdf[1]<=target<=upper_cdf[0]
        assert F(entry['width_exact'])==upper-lower<=F(1,10**10)
    return {'name':name,'status':entry['status'],'complete_cdf_evidence_checked':verified,
            'incomplete_cdf_attempt_retained':partial,'bisections_checked':bisections,
            'lower_exact':str(lower),'upper_exact':str(upper)}


def check_preparation(record,geometry,cdf_lookup=None):
    """Validate partial preparation without inventing an initial double bracket."""
    entries=record.get('quantile_records',[])
    assert len(entries)<=2
    assert [item['name'] for item in entries]==['chi_square_6','chi_square_3119'][:len(entries)]
    checks=[check_quantile_trace(item,cdf_lookup) for item in entries]
    if len(entries)==2:assert entries[0]['status']=='completed'
    if 'c0_exact' not in record:
        assert record.get('valid_upper_bound_preserved',False) is False
        assert 'initial_bracket' not in record
        return {'quantile_checks':checks,'valid_analytic_upper':False,'initial_bracket_verified':False}
    assert len(entries)==2 and all(item['status']=='completed' for item in entries)
    q_h,q=entries;b=F(record['b_radius_upper_exact']);r0=F(record['r_scale_lower_exact'])
    K=F(record['k_max_upper_exact']);c0=F(record['c0_exact'])
    b_root,r_root=interval(record['b_root_interval']),interval(record['r_root_interval'])
    assert 0<b_root[0] and b_root[0]**2<=F(q_h['upper_exact'])<=b_root[1]**2 and b==b_root[1]
    assert F(q['lower_exact'])>0 and 0<r_root[0]
    assert r_root[0]**2<=F(q['lower_exact'])/NU<=r_root[1]**2
    assert r0==min(F(1),r_root[0]) and 0<r0<=1
    assert K==F(geometry['k_max_interval'][1]) and K*K>=F(geometry['k_max_squared_exact'])
    raw=b/r0+K*(1/r0-1)
    assert F(record['c0_unrounded_exact'])==raw
    scaled=raw*10**12;expected=F(-(-scaled.numerator//scaled.denominator),10**12)
    assert c0==expected and c0>=raw>0
    evidence=record['c0_cdf_evidence']
    assert evidence['kind']=='independent_radial_and_scale_events'
    assert F(evidence['event_lower_exact'])==F(39,40)
    assert probability(evidence['probability_interval'])==(F(39,40)**2,F(1))
    assert record['valid_upper_bound_preserved'] is True
    bracket_ok=False
    if 'cdf_upper_bound_at_zero' in record:
        zero=probability(record['cdf_upper_bound_at_zero']);assert zero[0]==0
        contains_numeric((F(0),zero[1]),1-numeric_chi_square3119_cdf(F(NU)))
        if cdf_lookup is not None:assert zero[1]==1-interval(cdf_lookup('chi_square_3119',F(NU)))[0]
    if 'initial_bracket' in record:
        bracket=record['initial_bracket'];assert record['status']=='completed'
        assert F(bracket['lower_exact'])==0 and F(bracket['upper_exact'])==c0
        assert interval(bracket['lower_cdf_interval'])==interval(record['cdf_upper_bound_at_zero'])
        assert probability(bracket['upper_cdf_interval'])==(F(1521,1600),F(1))
        assert reliable_sign(bracket['lower_cdf_interval'])=='below_target'
        assert reliable_sign(bracket['upper_cdf_interval'])=='at_or_above_target'
        assert bracket['lower_source']=={'kind':'radial_zero_bounded_by_sf_at_degrees'}
        assert bracket['upper_source']=={'kind':'independent_radial_and_scale_events'}
        bracket_ok=True
    return {'quantile_checks':checks,'valid_analytic_upper':True,'initial_bracket_verified':bracket_ok,
            'c0_exact':str(c0),'analytic_cdf_lower_exact':'1521/1600',
            'scope':'c0 is justified by independent-event probability, not by a radial numerical integral.'}


def check_ratio(record,h,c,geometry):
    assert F(record['h_exact'])==h and F(record['critical_exact'])==c
    result=interval(record['ratio_interval'])
    if h==c:
        assert record['branch']=='h_equals_c_identity' and record['k_interval'] is None
        assert result==(F(1),F(1))
    else:
        key='k_max' if h<c else 'k_min';assert record['branch']==key
        k=interval(record['k_interval']);assert k==interval(geometry[key+'_interval'])
        values=tuple((h+value)/(c+value) for value in k)
        assert tuple(map(F,record['exact_endpoint_ratios']))==values
        encloses(result,(min(values),max(values)))
    assert result[0]>0
    return result


def check_sf(record,engine):
    argument=interval(record['argument_interval']);assert argument[0]>=0
    ids=record['point_ids'];assert len(ids)==2
    records=[engine['point_map'][index] for index in ids]
    assert [F(item['q_exact']) for item in records]==list(argument)
    cdf=(interval(records[0]['cdf_interval'])[0],interval(records[1]['cdf_interval'])[1])
    assert interval(record['cdf_interval'])==cdf
    sf=probability(record['sf_interval']);encloses(sf,(1-cdf[1],1-cdf[0]))
    return argument,sf


def check_mass(record,left,right,engine):
    assert F(record['left_exact'])==left and F(record['right_exact'])==right
    endpoints=[engine['chi6_map'][value*value] for value in (left,right)]
    assert record['chi6_point_ids']==[item['chi6_id'] for item in endpoints]
    a,b=[interval(item['sf_interval']) for item in endpoints]
    assert interval(record['left_survival_interval'])==a and interval(record['right_survival_interval'])==b
    raw=interval(record['raw_mass_interval']);encloses(raw,subtract(a,b))
    mass=probability(record['mass_interval']);assert mass==(max(F(0),raw[0]),min(F(1),raw[1]))
    contains_numeric(mass,numeric_radial_survival(left)-numeric_radial_survival(right))
    return mass


def check_node(node,geometry,c,engine,*,complete=True):
    left,right=F(node['left_exact']),F(node['right_exact'])
    assert 0<=left<right<=8 and list(map(F,node['box']))==[left,right]
    assert F(node['critical_exact'])==c
    if 'radial_mass_record' not in node:
        assert not complete and 'intrinsic_bounds' not in node
        return None
    mass=check_mass(node['radial_mass_record'],left,right,engine)
    assert interval(node['mass_interval'])==mass
    endpoints=node['endpoint_records'];assert len(endpoints)<=2
    if complete:assert len(endpoints)==2
    sfs=[]
    for h,endpoint in zip((left,right),endpoints):
        ratio=check_ratio(endpoint['ratio'],h,c,geometry)
        argument,sf=check_sf(endpoint['chi_square_sf'],engine)
        encloses(argument,multiply((F(NU),F(NU)),square(ratio)))
        sfs.append(sf)
    if 'intrinsic_bounds' not in node:
        assert not complete
        return None
    assert len(endpoints)==2 and len(node['intrinsic_bounds'])==1
    integrand=probability(node['integrand_interval']);assert integrand==(sfs[1][0],sfs[0][1])
    bound=probability(node['intrinsic_bounds'][0]);encloses(bound,multiply(integrand,mass))
    assert F(node['priority_width_exact'])==bound[1]-bound[0]
    return bound


def check_partition(state,geometry,c,engine):
    assert F(state['radius_exact'])==8 and list(map(F,state['critical_values_exact']))==[c]
    small=state['geometry']
    for key in ('rank','degrees','sample_count','public_identity','prepared_identity'):assert small[key]==geometry[key]
    for prefix in ('k_min','k_max'):
        assert F(small[prefix+'_squared_exact'])==F(geometry[prefix+'_squared_exact'])
        assert interval(small[prefix+'_interval'])==interval(geometry[prefix+'_interval'])
    nodes=state['nodes'];assert nodes and [row['id'] for row in nodes]==list(range(len(nodes)))
    raw={row['id']:check_node(row,small,c,engine) for row in nodes}
    assert nodes[0]['parent_id'] is None and list(map(F,nodes[0]['box']))==[F(0),F(8)]
    current={0:raw[0]};leaves={0};heap=[(-(raw[0][1]-raw[0][0]),0)];children={};next_id=1
    for index,step in enumerate(state['split_trace'],1):
        assert step['step_index']==index and step['leaf_count_before']==index
        priority,parent=heapq.heappop(heap);assert parent in leaves and step['selected_node_id']==parent
        left,right=map(F,nodes[parent]['box'])
        special=index==1 and 0<c<8
        middle=c if special else (left+right)/2
        assert F(step['split_at_exact'])==middle
        assert step['split_kind']==('critical_branch_split' if special else 'interval_midpoint')
        assert list(map(interval,step['root_inside_bounds_before']))==[current[0]]
        ids=step['children'];assert ids==[next_id,next_id+1] and nodes[parent]['children']==ids
        for cid,box in zip(ids,([left,middle],[middle,right])):
            assert list(map(F,nodes[cid]['box']))==box and nodes[cid]['parent_id']==parent
            current[cid]=raw[cid];leaves.add(cid)
            heapq.heappush(heap,(-(raw[cid][1]-raw[cid][0]),cid))
        children[parent]=ids;leaves.remove(parent);next_id+=2
        here=parent
        while here is not None:
            if here in children:
                a,b=children[here];combined=add(current[a],current[b]);prior=current[here]
                refined=max(prior[0],combined[0]),min(prior[1],combined[1]);assert refined[0]<=refined[1]
                current[here]=refined
            here=nodes[here]['parent_id']
        assert list(map(interval,step['root_inside_bounds_after']))==[current[0]]
        assert step['leaf_count_after']==len(leaves)
    assert next_id==len(nodes) and sorted(leaves)==state['leaf_ids']
    assert len(leaves)==state['leaf_count']==len(state['split_trace'])+1
    assert state['step_count']==len(state['split_trace']) and state['committed_node_count']==len(nodes)
    assert state['special_split_pending']==(0<c<8 and state['step_count']==0)
    for node in nodes:
        assert list(map(interval,node['effective_bounds']))==[current[node['id']]]
        assert bool(node['children'])==(node['id'] not in leaves)
    assert sum((F(nodes[i]['right_exact'])-F(nodes[i]['left_exact']) for i in leaves),F(0))==8
    tail=interval(engine['chi6_map'][F(64)]['sf_interval'])
    assert interval(state['tail_mass_interval'])==tail and F(state['tail_mass_upper_exact'])==tail[1]<=F(1,1000000)
    inside=current[0];full=(inside[0],min(F(1),inside[1]+tail[1]))
    assert list(map(interval,state['inside_probability_bounds']))==[inside]
    assert list(map(interval,state['probability_bounds']))==[full]
    assert F(state['maximum_inside_width_exact'])==inside[1]-inside[0]
    assert state['simulation_evaluations']==0
    return {'committed_nodes_checked':len(nodes),'leaf_boxes_checked':len(leaves),'split_steps_checked':len(state['split_trace']),
            'special_critical_splits_checked':int(0<c<8 and bool(state['split_trace'])),
            'full_radial_cdf_interval':list(map(str,full)),'tail_upper_exact':str(tail[1])}


def partial_nodes(partial):
    """Collect only explicit uncommitted nodes; nested scalar errors stay separate."""
    complete=[];unfinished=[]
    def visit(value):
        if isinstance(value,dict):
            for key,item in value.items():
                if key=='completed_uncommitted_children':complete.extend(item)
                elif key=='partial_node':unfinished.append(item)
                elif key not in ('preserved_summary','point_record','record'):visit(item)
        elif isinstance(value,list):
            for item in value:visit(item)
    visit(partial)
    return complete,unfinished


def synthetic_fixtures():
    started=time.monotonic()
    A=[[F(3),F(1)],[F(1),F(2)]];C=inverse(A)
    assert C==[[F(2,5),F(-1,5)],[F(-1,5),F(3,5)]]
    assert radial_ratio_interval(F(3),F(3),(F(1),F(2)),(F(4),F(5)))==(F(1),F(1))
    assert radial_ratio_interval(F(1),F(3),(F(1),F(2)),(F(4),F(5)))==(F(5,7),F(3,4))
    assert radial_ratio_interval(F(5),F(3),(F(1),F(2)),(F(4),F(5)))==(F(7,5),F(3,2))
    assert reliable_sign(['94/100','19/20'])=='undetermined'
    assert reliable_sign(['19/20','97/100'])=='at_or_above_target'
    assert F(39,40)**2==F(1521,1600)>TARGET
    assert F(700,2**16)>F(1,100)  # Sixteen halvings alone do not prove the goal.
    return {'status':'passed_synthetic_radial_contract','audit_mode':'fixtures',
            'exact_inverse_fixture':1,'radial_ratio_branch_fixtures':3,'probability_boundary_fixtures':2,
            'sixteen_halvings_not_unconditional_precision':True,
            'new_integrals_executed':0,'new_reference_integrals':0,'new_scalar_responses':0,
            'raw_response_values_parsed':0,'rng_calls':0,'elapsed_seconds':time.monotonic()-started}


def audit_completed_output():
    """Check the actual completed study before using its simultaneous upper bound."""
    started=time.monotonic();mp.mp.dps=90
    output=ROOT/'outputs/radial_quantile_calibration'
    result=read(output/'result.json');geometry=read(output/'geometry.json')
    preparation=read(output/'preparation.json');inversion=read(output/'inversion.json')
    raw_engine=read(output/'engine.json');costs=read(output/'costs.json')
    assert result['status']=='completed' and result['failure'] is None
    public=read(ROOT/PUBLIC_PATH);prepared=read(ROOT/PREPARED_PATH)['full_domain']['3125']
    check_geometry(geometry,public,prepared)
    print('Independent public geometry reconstructed.',flush=True)
    engine=check_engine(raw_engine)
    print('Saved chi-square scalar evidence and operation counts checked.',flush=True)
    prep=check_preparation(preparation,geometry,engine['lookup'])
    assert prep['valid_analytic_upper'] and prep['initial_bracket_verified']
    assert inversion['initial_bracket']==preparation['initial_bracket']
    assert inversion['counts_before_inversion']==preparation['counts_at_end']
    bracket=dict(inversion['initial_bracket']);total=Counter();rows=[]
    counts=preparation['counts_at_end'];leaves=0;previous_time=0
    for index,query in enumerate(inversion['query_records']):
        assert query['query_id']==index and query['status']=='decided' and query['partial_record'] is None
        assert query['bracket_before']==bracket and query['counts_before']==counts
        assert query['cumulative_leaf_count_before_root']==leaves
        c=(F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
        assert F(query['critical_exact'])==c
        assert 0<=previous_time<=query['started_seconds']<600
        directory=output/'queries'/f'query{index:03d}'
        assert read(directory/'record.json')==query
        state=read(directory/'partition.json')
        checked=check_partition(state,geometry,c,engine)
        for key in ('committed_nodes_checked','leaf_boxes_checked','split_steps_checked','special_critical_splits_checked'):
            total[key]+=checked[key]
        for key,value in query['final_summary'].items():assert state[key]==value,key
        initial=query['initial_summary'];trace=query['decision_trace'];timed=query['timed_split_trace']
        assert initial['leaf_count']==1 and initial['step_count']==0
        assert len(trace)==state['step_count']+1 and len(timed)==state['step_count']
        assert initial['probability_bounds'][0]==trace[0]['cdf_interval']
        assert query['final_summary']['probability_bounds'][0]==trace[-1]['cdf_interval']
        root=interval(state['nodes'][0]['intrinsic_bounds'][0]);tail=F(state['tail_mass_upper_exact'])
        assert interval(trace[0]['cdf_interval'])==(root[0],min(F(1),root[1]+tail))
        last_counts=initial['engine_counts'];last_time=query['root_completed_seconds']
        for split_index,row in enumerate(trace):
            if split_index:
                item=timed[split_index-1];step=state['split_trace'][split_index-1]
                assert item['split']==step and item['counts_before']==last_counts
                assert item['counts_after']==step['engine_counts_after']==row['counts']
                assert last_time<=item['before_seconds']<600 and item['before_seconds']<=item['after_seconds']
                inside=interval(step['root_inside_bounds_after'][0])
                expected=(inside[0],min(F(1),inside[1]+tail))
                assert interval(row['cdf_interval'])==expected
                assert list(map(interval,item['probability_bounds_after']))==[expected]
                assert item['cumulative_leaf_count_after']==leaves+split_index+1
                last_time=item['after_seconds']
            else:assert row['counts']==last_counts
            assert row['after_successful_splits']==split_index
            assert row['cumulative_leaf_count']==leaves+split_index+1
            assert row['observed_at_seconds']>=last_time
            expected_sign=reliable_sign(row['cdf_interval']);assert row['decision']==expected_sign
            assert (expected_sign=='undetermined')==(split_index+1<len(trace))
            last_counts=row['counts'];last_time=row['observed_at_seconds']
        assert query['decision']==trace[-1]['decision']
        assert query['decision_cdf_interval']==trace[-1]['cdf_interval']
        assert interval(query['decision_cdf_interval'])==interval(checked['full_radial_cdf_interval'])
        endpoint='lower' if query['decision']=='below_target' else 'upper'
        bracket[endpoint+'_exact']=str(c)
        bracket[endpoint+'_cdf_interval']=query['decision_cdf_interval']
        bracket[endpoint+'_source']={'kind':'radial_query','query_id':index}
        assert query['bracket_after']==bracket
        assert reliable_sign(bracket['lower_cdf_interval'])=='below_target'
        assert reliable_sign(bracket['upper_cdf_interval'])=='at_or_above_target'
        leaves+=state['leaf_count'];counts=query['counts_at_end']
        assert counts==state['engine_counts']==last_counts
        assert query['cumulative_leaf_count_at_end']==leaves<=65536
        assert state['cost_counts']=={key:counts[key]-query['counts_before'][key] for key in counts}
        assert query['terminal_seconds']>=last_time
        previous_time=query['terminal_seconds']
        rows.append({'query_id':index,'critical_exact':str(c),'decision':query['decision'],
                     'cdf_interval':query['decision_cdf_interval'],'leaf_count':state['leaf_count']})
    n=len(rows);width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
    assert inversion['final_bracket']==result['final_bracket']==bracket
    assert inversion['status']=='completed' and inversion['failure'] is None
    assert inversion['query_count']==result['query_count']==n
    assert inversion['successful_bisections']==result['successful_bisections']==n<=16
    assert inversion['maximum_successful_bisections']==16 and inversion['cumulative_leaf_limit']==65536
    assert inversion['cumulative_leaf_count']==result['cumulative_leaf_count']==leaves
    assert inversion['counts_at_end']==result['final_engine_counts']==raw_engine['counts']==counts
    assert counts['node_attempts']==counts['node_completed']==total['committed_nodes_checked']
    assert counts['split_attempts']==counts['split_completed']==total['split_steps_checked']
    assert total['leaf_boxes_checked']==leaves and leaves==n+counts['split_completed']
    assert F(inversion['critical_bracket_width_exact'])==F(result['critical_bracket_width_exact'])==width
    assert width<=F(inversion['critical_width_target_exact'])==F(1,100)
    assert result['radial_critical_precision_met'] is inversion['radial_critical_precision_met'] is True
    assert result['valid_upper_bound_preserved'] is inversion['valid_upper_bound_preserved'] is True
    assert result['stop_reason']==inversion['stop_reason']=='radial_critical_precision_met'
    assert F(result['final_upper_exact'])==F(bracket['upper_exact'])
    c0=F(preparation['c0_exact']);upper=F(bracket['upper_exact'])
    assert F(result['c0_exact'])==c0 and F(result['upper_reduction_exact'])==c0-upper>0
    assert F(result['relative_upper_reduction_exact'])==(c0-upper)/c0
    assert result['upper_strictly_smaller_than_c0'] is True
    assert previous_time<=inversion['compute_seconds']<=result['compute_seconds']<600
    assert costs['compute_seconds']==result['compute_seconds']
    assert costs['state_materializations_during_calibration']==0
    assert costs['mathematical_preparation_included_in_compute'] is True
    assert result['deadline_overrun_seconds']==0 and result['preparation_status']=='completed'
    for key in ('new_scalar_responses','old_response_values_parsed','new_statistical_fits',
                'new_recommendations','new_performance_evaluations','random_generator_calls','simulation_evaluation_budget_used'):
        assert result[key]==0
    return {'status':'passed_independent_radial_output_check','checked_at_utc':datetime.now(timezone.utc).isoformat(),
            'valid_for_fixed_design_simultaneous_upper_bound':True,
            'rank':6,'degrees':NU,'candidate_count':3125,'sample_count':3125,
            'critical_upper_exact':str(upper),'radial_critical_bracket':bracket,
            'radial_bracket_width_exact':str(width),'relative_upper_reduction_exact':str((c0-upper)/c0),
            'geometry_entries_rebuilt':3125,'scalar_evidence_checks':engine['counts'],
            'integration_structure_checks':dict(total),'query_count':n,'queries':rows,
            'uncached_scalar_attempts':counts['point_attempts'],'cumulative_leaves':leaves,
            'calibration_compute_seconds':result['compute_seconds'],
            'new_integrals_executed':0,'new_scalar_responses':0,'raw_response_values_parsed':0,'rng_calls':0,
            'limitations':['The bracket encloses the conservative radial quantile, not the exact finite-direction quantile.',
                           'Transcendental spot values are independently checked with 90-digit mpmath; rigorous interval validity also uses the existing directed-arithmetic derivation.',
                           'This checks calibration validity and accounting, not optimization quality or recommendation performance.'],
            'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['fixtures','completed-output'],required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    result=synthetic_fixtures() if args.mode=='fixtures' else audit_completed_output()
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat())
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
