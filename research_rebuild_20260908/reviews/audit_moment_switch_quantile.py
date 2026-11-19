"""Independent audit of Gaussian moments and switching corrections.

Only frozen independent mathematical helpers are imported. No production
integrator, random generator, estimator or old numerical reference is executed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import heapq
import importlib.util
import json
import math
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
HELPER_PATH=ROOT/'reviews/audit_second_order_quantile.py'
HELPER_SHA='4da9fc614bc9b42e726a722cda053cdd76afc46fe53dbf22ad72ce6d40fcb624'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def helper():
    assert sha(HELPER_PATH)==HELPER_SHA
    spec=importlib.util.spec_from_file_location('independent_frozen_second_order_helpers',HELPER_PATH)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


prev=helper()
old=prev.old
OLD_REFERENCES=prev.OLD_REFERENCES
OLD_REFERENCES_SHA=prev.OLD_REFERENCES_SHA
OLD_AUDIT=prev.OLD_AUDIT
OLD_AUDIT_SHA=prev.OLD_AUDIT_SHA
ZERO_FIELDS=prev.ZERO_FIELDS
PREVIOUS_AUDIT='reviews/second_order_quantile_output_independent_audit.json'
PREVIOUS_AUDIT_SHA='ea5d04800aadbb82e7806ec3b6d842f447f1da15008ccfe490aaff714f317b2c'
interval=prev.interval
add=prev.interval_add
multiply=prev.interval_multiply
encloses=prev.encloses_exact


def subtract(a,b):return a[0]-b[1],a[1]-b[0]
def scale(a,b):return multiply(a,(F(b),F(b)))
def interval_sum(values):
    result=(F(0),F(0))
    for value in values:result=add(result,value)
    return result


def numeric_moments(box):
    """Independent signed truncated central moments, with full off-diagonals."""
    rank=len(box);mass=[];first=[];second=[]
    for lower,upper in box:
        l,u=old.m(lower),old.m(upper);center=(l+u)/2
        mu=old.normal_cdf(u)-old.normal_cdf(l)
        dl,du=prev.normal_density(l),prev.normal_density(u)
        mass.append(mu)
        first.append(dl-du-center*mu)
        second.append((1+center*center)*mu+(l-2*center)*dl-(u-2*center)*du)
    M=[first[j]*mp.fprod(mass[k] for k in range(rank) if k!=j) for j in range(rank)]
    J=[[second[j]*mp.fprod(mass[k] for k in range(rank) if k!=j) if j==i else
        first[j]*first[i]*mp.fprod(mass[k] for k in range(rank) if k not in (i,j))
        for i in range(rank)] for j in range(rank)]
    return mp.fprod(mass),M,J


def numeric_h1(rlo,rhi,degrees):
    assert rlo<=rhi
    points=[max(mp.mpf(0),rlo),max(mp.mpf(0),rhi)]
    stationary=mp.sqrt(mp.mpf(degrees-1)/degrees)
    if rlo<=stationary<=rhi:points.append(stationary)
    return max(abs(prev.extended_sf_derivatives(x,degrees)[1]) for x in points)


def numeric_difference_moments(box,direction,center_value):
    mu,M,J=numeric_moments(box)
    alpha=center_value*mu+sum(e*m for e,m in zip(direction,M))
    beta=center_value**2*mu+2*center_value*sum(e*m for e,m in zip(direction,M))
    beta+=sum(direction[j]*direction[k]*J[j][k] for j in range(len(box)) for k in range(len(box)))
    return mu,alpha,beta


def numeric_positive_part_one_dimension(box,slope,center_value):
    lower,upper=map(old.m,box[0]);center=(lower+upper)/2
    if slope==0:return max(mp.mpf(0),center_value)*(old.normal_cdf(upper)-old.normal_cdf(lower))
    root=center-center_value/slope
    if slope>0:lower=max(lower,root)
    else:upper=min(upper,root)
    if upper<=lower:return mp.mpf(0)
    mu=old.normal_cdf(upper)-old.normal_cdf(lower)
    centered=prev.normal_density(lower)-prev.normal_density(upper)-center*mu
    return center_value*mu+slope*centered


def synthetic_fixtures():
    started=time.monotonic();scalar_integrals=0;positive_cases=0
    with mp.workdps(90):
        for box in ([[F(-2),F(2)]],[[F(0),F(2)]],[[F(-2),F(0)]],[[F(3),F(3001,1000)]]):
            mu,M,J=numeric_moments(box);l,u=map(old.m,box[0]);center=(l+u)/2
            for power,value in ((0,mu),(1,M[0]),(2,J[0][0])):
                direct=mp.quad(lambda z:(z-center)**power*prev.normal_density(z),[l,u]);scalar_integrals+=1
                assert abs(direct-value)<mp.mpf('1e-78')
            for slope in (mp.mpf(-2),mp.mpf(0),mp.mpf(3)):
                for d in (mp.mpf('-0.2'),mp.mpf(0),mp.mpf('0.4')):
                    _,alpha,beta=numeric_difference_moments(box,[slope],d)
                    actual=numeric_positive_part_one_dimension(box,slope,d)
                    bound=(alpha+mp.sqrt(max(mp.mpf(0),mu*beta)))/2
                    assert actual>=-mp.mpf('1e-78') and actual<=bound+mp.mpf('1e-78')
                    positive_cases+=1
        box=[[F(0),F(2)],[F(-2),F(0)]]
        mu,M,J=numeric_moments(box)
        assert M[0]<0<M[1] and J[0][1]==J[1][0]<0
        b=[mp.mpf(1),mp.mpf(1)]
        quadratic=sum(b[j]*b[k]*J[j][k] for j in range(2) for k in range(2))
        assert 0<=quadratic<J[0][0]+J[1][1] and quadratic<=4*mu
        assert J[0][0]*J[1][1]-J[0][1]**2>=0
        for degrees in (7,8):
            lo,hi=mp.mpf('-0.2'),mp.mpf(2)
            bound=numeric_h1(lo,hi,degrees)
            for j in range(81):assert abs(prev.extended_sf_derivatives(lo+(hi-lo)*j/80,degrees)[1])<=bound+mp.mpf('1e-78')
        assert subtract((F(-2),F(3)),(F(4),F(5)))==(F(-7),F(-1))
        assert scale((F(-2),F(3)),F(-2))==(F(-6),F(4))
        schema=synthetic_saved_moment_checks()
    return {'status':'passed_synthetic_mathematical_checks','audit_mode':'fixtures',
            'synthetic_scalar_moment_integrals':scalar_integrals,'one_dimensional_positive_part_cases':positive_cases,
            'signed_cross_moment_cases':1,'h1_degrees_checked':[7,8],
            'saved_interval_schema_fixture_checks':schema,
            'formal_geometry_executions':0,'new_reference_integrals':0,'old_reference_integrals_repeated':0,
            'rng_calls':0,'new_scalar_responses':0,'performance_results_parsed':0,
            'elapsed_seconds':time.monotonic()-started}


def square_interval(value):
    lo,hi=value
    return (F(0) if lo<=0<=hi else min(lo*lo,hi*hi),max(lo*lo,hi*hi))


def check_nonnegative(recorded,raw):
    lo,hi=interval(raw);assert hi>=0
    assert interval(recorded)==(max(F(0),lo),hi)


def check_saved_moments(record,box,mass,counts):
    assert interval(record['mass_interval'])==mass
    mu,M,J=numeric_moments(box);old.contains_numeric(mass,mu)
    factors=record['one_dimensional_factors'];assert len(factors)==len(box)
    for item,(l,u) in zip(factors,box):
        center=(l+u)/2
        assert (F(item['left_exact']),F(item['right_exact']),F(item['midpoint_exact']))==(l,u,center)
        p=interval(item['mass_interval']);dl=interval(item['density_left_interval']);du=interval(item['density_right_interval'])
        old.contains_numeric(p,old.normal_cdf(old.m(u))-old.normal_cdf(old.m(l)))
        old.contains_numeric(dl,prev.normal_density(old.m(l)));old.contains_numeric(du,prev.normal_density(old.m(u)))
        first=subtract(subtract(dl,du),scale(p,center))
        encloses(item['first_central_interval'],first)
        raw=subtract(add(scale(p,1+center**2),scale(dl,l-2*center)),scale(du,u-2*center))
        encloses(item['second_central_raw_interval'],raw)
        check_nonnegative(item['second_central_interval'],item['second_central_raw_interval'])
    firsts=record['first_central_moment_intervals'];seconds=record['second_central_moment_intervals']
    assert len(firsts)==len(seconds)==len(box) and all(len(row)==len(box) for row in seconds)
    for i in range(len(box)):
        expected=interval(factors[i]['first_central_interval'])
        for k in range(len(box)):
            if k!=i:expected=multiply(expected,interval(factors[k]['mass_interval']))
        encloses(firsts[i],expected);old.contains_numeric(firsts[i],M[i])
        for j in range(len(box)):
            expected=interval(factors[i]['second_central_interval']) if i==j else multiply(
                interval(factors[i]['first_central_interval']),interval(factors[j]['first_central_interval']))
            for k in range(len(box)):
                if k not in (i,j):expected=multiply(expected,interval(factors[k]['mass_interval']))
            encloses(seconds[i][j],expected);old.contains_numeric(seconds[i][j],J[i][j])
            assert interval(seconds[i][j])==interval(seconds[j][i])
    counts['gaussian_moment_nodes']+=1;counts['univariate_moment_factor_records']+=len(box)
    counts['first_central_moment_records']+=len(box);counts['second_central_moment_entries']+=len(box)**2
    return firsts,seconds,(mu,M,J)


def check_quadratic(record,coefficients,matrix,actual_matrix=None,actual_coefficients=None):
    terms=record['signed_terms'];expected_indices=[(i,j) for i in range(len(coefficients)) for j in range(i,len(coefficients))]
    assert [(r['i'],r['j']) for r in terms]==expected_indices
    total=(F(0),F(0))
    for item,(i,j) in zip(terms,expected_indices):
        if i==j:expected=multiply(square_interval(interval(coefficients[i])),interval(matrix[i][i]));mult=1
        else:expected=scale(multiply(multiply(interval(coefficients[i]),interval(coefficients[j])),interval(matrix[i][j])),2);mult=2
        assert item['multiplicity']==mult
        encloses(item['interval'],expected);total=add(total,interval(item['interval']))
    encloses(record['raw_interval'],total)
    check_nonnegative(record['nonnegative_interval'],record['raw_interval'])
    if actual_matrix is not None:
        actual=sum(actual_coefficients[i]*actual_coefficients[j]*actual_matrix[i][j]
                   for i in range(len(coefficients)) for j in range(len(coefficients)))
        old.contains_numeric(record['nonnegative_interval'],actual)
    return interval(record['nonnegative_interval'])


def first_derivative_abs(r,degrees):
    if r<=0:return mp.mpf(0)
    coefficient=2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
    return coefficient*r**(degrees-1)*mp.exp(-degrees*r*r/2)


def check_h1(record,degrees,expected_range,counts):
    assert interval(record['argument_interval'])==expected_range
    lo,hi=expected_range
    if hi<=0:
        assert F(record['upper_exact'])==0 and record['candidates']==[]
        return F(0)
    counts['positive_range_h1_requests']+=1
    candidates=record['candidates'];bykind={row['kind']:row for row in candidates}
    assert len(bykind)==len(candidates) and {'left_endpoint','right_endpoint'}<=set(bykind)
    assert set(bykind)<={'left_endpoint','right_endpoint','positive_stationary_point'}
    for name,point in [('left_endpoint',old.m(max(F(0),lo))),('right_endpoint',old.m(hi))]:
        old.contains_numeric(bykind[name]['argument_interval'],point)
        old.contains_numeric(bykind[name]['absolute_derivative_interval'],first_derivative_abs(point,degrees))
    peak=mp.sqrt(mp.mpf(degrees-1)/degrees)
    if old.m(max(F(0),lo))+mp.mpf('1e-65')<peak<old.m(hi)-mp.mpf('1e-65'):assert 'positive_stationary_point' in bykind
    if 'positive_stationary_point' in bykind:
        row=bykind['positive_stationary_point'];a,b=interval(row['argument_interval'])
        assert 0<=a and a*a<=F(degrees-1,degrees)<=b*b and b>=max(F(0),lo) and a<=hi
        old.contains_numeric(row['absolute_derivative_interval'],first_derivative_abs(peak,degrees))
    upper=F(record['upper_exact'])
    assert upper==max(interval(row['absolute_derivative_interval'])[1] for row in candidates)
    assert old.m(upper)>=numeric_h1(old.m(lo),old.m(hi),degrees)-mp.mpf('1e-65')
    counts['h1_candidates_checked']+=len(candidates)
    return upper


def check_positive_part(record,line,anchor,true_line,true_anchor,box,mass,firsts,seconds,true_moments,counts):
    assert record['other_key']==line['key']
    expected_intercept=subtract(interval(line['intercept_interval']),interval(anchor['intercept_interval']))
    encloses(record['difference_intercept_interval'],expected_intercept)
    shared=line['rational_slope_factors'] is not None and anchor['rational_slope_factors'] is not None and line['shared_slope_bases']==anchor['shared_slope_bases']
    slopes=record['difference_slope_intervals'];assert len(slopes)==len(box)
    for j,saved in enumerate(slopes):
        expected=scale(interval(line['shared_slope_bases'][j]),F(line['rational_slope_factors'][j])-F(anchor['rational_slope_factors'][j])) if shared else subtract(
            interval(line['slope_intervals'][j]),interval(anchor['slope_intervals'][j]))
        encloses(saved,expected)
    intercept=interval(record['difference_intercept_interval'])
    center=[(a+b)/2 for a,b in box]
    expected_range=add(intercept,interval_sum(multiply(interval(e),(a,b)) for e,(a,b) in zip(slopes,box)))
    expected_center=add(intercept,interval_sum(scale(interval(e),m) for e,m in zip(slopes,center)))
    encloses(record['difference_range_interval'],expected_range);encloses(record['difference_center_interval'],expected_center)
    linear=interval_sum(multiply(interval(e),interval(m)) for e,m in zip(slopes,firsts))
    encloses(record['linear_central_integral_interval'],linear)
    true_e=[x-y for x,y in zip(true_line[1],true_anchor[1])]
    true_d=true_line[0]-true_anchor[0]+sum(e*old.m(m) for e,m in zip(true_e,center))
    quadratic=check_quadratic(record['quadratic_moment'],slopes,seconds,true_moments[2],true_e)
    d=interval(record['difference_center_interval']);lin=interval(record['linear_central_integral_interval'])
    encloses(record['alpha_interval'],add(multiply(d,mass),lin))
    expected_beta=add(add(multiply(square_interval(d),mass),scale(multiply(d,lin),2)),quadratic)
    encloses(record['beta_raw_interval'],expected_beta);check_nonnegative(record['beta_interval'],record['beta_raw_interval'])
    mu,M,J=true_moments
    actual_alpha=true_d*mu+sum(e*m for e,m in zip(true_e,M))
    actual_beta=true_d**2*mu+2*true_d*sum(e*m for e,m in zip(true_e,M))+sum(true_e[j]*true_e[k]*J[j][k] for j in range(len(box)) for k in range(len(box)))
    old.contains_numeric(record['alpha_interval'],actual_alpha);old.contains_numeric(record['beta_interval'],actual_beta)
    alpha=interval(record['alpha_interval']);beta=interval(record['beta_interval']);cauchy=interval(record['cauchy_positive_part_interval'])
    rootlo=2*cauchy[0]-alpha[0];roothi=2*cauchy[1]-alpha[1]
    assert roothi>=0 and roothi**2>=mass[1]*beta[1]
    assert rootlo<=0 or rootlo**2<=mass[0]*beta[0]
    expected_cauchy=(actual_alpha+mp.sqrt(max(mp.mpf(0),mu*actual_beta)))/2
    old.contains_numeric(cauchy,expected_cauchy)
    rlo,rhi=interval(record['difference_range_interval']);range_upper=mass[1]*max(F(0),rhi)
    assert F(record['range_positive_part_upper_exact'])==range_upper and cauchy[1]>=0
    if rhi<=0:status='proved_nonpositive';upper=F(0)
    elif rlo>=0:status='proved_nonnegative';assert alpha[1]>=0;upper=min(alpha[1],range_upper)
    else:status='sign_unresolved_moment_bound';upper=min(cauchy[1],range_upper)
    assert record['status']==status and F(record['positive_part_upper_exact'])==upper>=0
    if len(box)==1:
        actual=numeric_positive_part_one_dimension(box,true_e[0],true_d)
        assert actual<=old.m(upper)+mp.mpf('1e-65')
    counts['positive_part_records_checked']+=1;counts['positive_part_'+status]+=1
    counts['quadratic_signed_terms_checked']+=len(record['quadratic_moment']['signed_terms'])
    return upper


def check_new_leaf(item,box,geometry,c,lines,true_lines,mass,moment_data,counts):
    # The explicit retained old stage is checked as an OLD mathematical object.
    # Its result is never used as evidence that the new moment correction passed.
    previous=dict(item);previous['branch_status']=item['old_branch_status']
    previous['final_interval']=item['same_cell_previous_interval']
    old_counts=Counter()
    previous_bound=prev.check_one_record(previous,mass,box,geometry,c,lines,true_lines,old_counts)
    counts.update({'old_'+k:v for k,v in old_counts.items()})
    stages=item['stage_intervals']
    assert stages['range']==item['integral_interval'] and stages['previous_second_order']==item['same_cell_previous_interval']
    prior=item['old_branch_status'];detail=item['moment_switch']
    if prior=='verified_zero':
        assert detail is None and stages['moment_without_switch'] is None and stages['switch_corrected'] is None
        assert item['branch_status']=='verified_zero' and interval(item['final_interval'])==previous_bound
        assert stages['final']==item['final_interval'];counts['new_verified_zero']+=1
        return previous_bound
    assert detail is not None and moment_data is not None
    firsts,seconds,true_moments=moment_data;center=[(a+b)/2 for a,b in box]
    anchor_key=detail['anchor_key'];assert anchor_key in lines
    if prior=='verified_active':assert anchor_key==item['active_key']
    else:
        expected=min(lines,key=lambda key:(-prev.range_of_saved_line(lines[key],[[m,m] for m in center])[0],key))
        assert anchor_key==expected
    assert detail['anchor_activity_proven']==(prior=='verified_active')
    anchor=lines[anchor_key];true=true_lines[anchor_key]
    middle=interval(detail['midpoint_argument_interval']);value=interval(detail['value_interval']);derivative=interval(detail['first_derivative_interval'])
    encloses(middle,prev.range_of_saved_line(anchor,[[m,m] for m in center]))
    actual_mid=true[0]+sum(b*old.m(m) for b,m in zip(true[1],center))
    old.contains_numeric(middle,actual_mid)
    for point in (old.m(middle[0]),old.m(middle[1]),actual_mid):
        g,d,_=prev.extended_sf_derivatives(point,geometry['degrees'])
        old.contains_numeric(value,g);old.contains_numeric(derivative,d)
    linear_moment=interval_sum(multiply(interval(b),interval(m)) for b,m in zip(anchor['slope_intervals'],firsts))
    encloses(detail['linear_integral_interval'],add(multiply(value,mass),multiply(derivative,linear_moment)))
    actual_linear=prev.extended_sf_derivatives(actual_mid,geometry['degrees'])[0]*true_moments[0]
    actual_linear+=prev.extended_sf_derivatives(actual_mid,geometry['degrees'])[1]*sum(b*m for b,m in zip(true[1],true_moments[1]))
    old.contains_numeric(detail['linear_integral_interval'],actual_linear)
    line_ranges={row['key']:interval(row['interval']) for row in item['line_ranges']}
    counts['new_h2_candidates_checked']+=prev.check_hessian(detail['second_derivative_bound'],geometry['degrees'],line_ranges[anchor_key])
    quadratic=check_quadratic(detail['quadratic_central_moment'],anchor['slope_intervals'],seconds,true_moments[2],true[1])
    counts['quadratic_signed_terms_checked']+=len(detail['quadratic_central_moment']['signed_terms'])
    displacement=sum(max(abs(a),abs(b))*(u-l)/2 for (a,b),(l,u) in zip(map(interval,anchor['slope_intervals']),box))
    old_second=mass[1]*displacement**2;used=min(quadratic[1],old_second);h2=F(detail['second_derivative_bound']['upper_exact'])
    assert F(detail['box_displacement_second_moment_upper_exact'])==old_second
    assert F(detail['used_second_moment_upper_exact'])==used
    assert F(detail['old_remainder_upper_exact'])==h2*old_second/2
    assert F(detail['moment_remainder_upper_exact'])==h2*used/2
    linear=interval(detail['linear_integral_interval']);remainder=h2*used/2
    encloses(detail['anchor_taylor_interval'],(linear[0]-remainder,linear[1]+remainder))
    tlo,thi=interval(detail['anchor_taylor_interval']);anchor_bounds=(max(F(0),tlo),min(mass[1],thi))
    assert interval(detail['anchor_integral_interval'])==interval(stages['moment_without_switch'])==anchor_bounds
    assert anchor_bounds[0]<=anchor_bounds[1]
    if prior=='verified_active':
        assert detail['first_derivative_bound_for_switch'] is None and detail['positive_part_records']==[]
        assert item['branch_status']=='verified_active';penalty=F(0)
        for key in ('midpoint_argument_interval','value_interval','first_derivative_interval','linear_integral_interval','second_derivative_bound'):
            assert detail[key]==item['taylor'][key]
    else:
        assert item['branch_status']=='moment_switch_corrected'
        all_values=(min(v[0] for v in line_ranges.values()),max(v[1] for v in line_ranges.values()))
        h1=check_h1(detail['first_derivative_bound_for_switch'],geometry['degrees'],all_values,counts)
        parts=detail['positive_part_records'];assert [row['other_key'] for row in parts]==[key for key in sorted(lines) if key!=anchor_key]
        penalty=h1*sum((check_positive_part(row,lines[row['other_key']],anchor,true_lines[row['other_key']],true,box,mass,
                            firsts,seconds,true_moments,counts) for row in parts),F(0))
        counts['new_center_function_requests']+=1
        if middle[1]>0:counts['new_survival_interval_requests']+=1
    assert F(detail['switch_penalty_upper_exact'])==penalty>=0
    corrected=(max(F(0),anchor_bounds[0]-penalty),anchor_bounds[1])
    assert interval(stages['switch_corrected'])==corrected and corrected[0]<=corrected[1]
    final=(max(previous_bound[0],corrected[0]),min(previous_bound[1],corrected[1]))
    assert final[0]<=final[1] and interval(item['final_interval'])==interval(stages['final'])==final
    counts['new_'+item['branch_status']]+=1;counts['moment_anchor_records_checked']+=1
    return final


def check_node(node,geometry,criticals,numeric,families,counts):
    box=[list(map(F,pair)) for pair in node['box']]
    assert len(box)==geometry['rank'] and all(-6<=a<b<=6 for a,b in box)
    if geometry['rank']==2:assert box[1][0]>=0
    mass=interval(node['mass_interval']);assert 0<=mass[0]<=mass[1]<=1
    old.contains_numeric(mass,old.normal_box_mass(box))
    assert len(node['cdf_enclosures'])==len(node['intrinsic_bounds'])==5
    moment_data=check_saved_moments(node['gaussian_moments'],box,mass,counts) if node['gaussian_moments'] is not None else None
    bounds=[]
    for row,c,lines,true,recorded in zip(node['cdf_enclosures'],criticals,families,numeric,node['intrinsic_bounds']):
        final=check_new_leaf(row,box,geometry,c,lines,true,mass,moment_data,counts)
        assert final==interval(recorded);bounds.append(final)
    assert (moment_data is not None)==any(row['old_branch_status']!='verified_zero' for row in node['cdf_enclosures'])
    return box,bounds


def check_cost_counts(state,geometry,counts):
    nodes=state['nodes'];n=len(nodes)
    committed=Counter(row['branch_status'] for node in nodes for row in node['cdf_enclosures'])
    leaf_counts=Counter(row['branch_status'] for index in state['leaf_ids'] for row in nodes[index]['cdf_enclosures'])
    assert state['committed_branch_status_counts']==dict(committed) and state['leaf_branch_status_counts']==dict(leaf_counts)
    cost=state['cost_counts'];assert cost['node_enclosure_count']==n and cost['committed_critical_enclosures']==n*5
    prior_active=counts['old_verified_active'];prior_fallback=counts['old_unresolved_range_fallback']
    anchors=counts['moment_anchor_records_checked']
    expected={'node_enclosure_attempts':n,'critical_enclosure_attempts':n*5,
              'survival_interval_requests':counts['old_survival_interval_requests']+counts['new_survival_interval_requests'],
              'verified_zero_attempts':counts['old_verified_zero'],
              'activity_verification_attempts':prior_active+prior_fallback,
              'taylor_enclosure_attempts':prior_active,
              'center_function_attempts':prior_active+counts['new_center_function_requests'],
              'range_fallback_attempts':prior_fallback,
              'full_gaussian_moment_attempts':counts['gaussian_moment_nodes'],
              'moment_anchor_attempts':anchors,'moment_remainder_attempts':anchors,
              'switch_correction_attempts':prior_fallback,
              'first_derivative_bound_attempts':prior_fallback,
              'positive_part_moment_attempts':counts['positive_part_records_checked']}
    assert cost['all_attempts']=={k:v for k,v in expected.items() if v}
    for prefix,total in [('sf_scalar',2*expected['survival_interval_requests']),
                         ('normal_endpoint',2*geometry['rank']*(n+counts['gaussian_moment_nodes'])),
                         ('normal_density',2*geometry['rank']*counts['gaussian_moment_nodes'])]:
        assert cost[prefix+'_cache_misses_since_initialization']+cost[prefix+'_cache_hits_since_initialization']==total,prefix
    assert cost['first_derivative_peak_cache_hits_since_initialization']+cost['first_derivative_peak_cache_misses_since_initialization']==counts['positive_range_h1_requests']
    assert cost['response_calls']==cost['simulation_calls']==0
    return leaf_counts


def check_partition(state,geometry,criticals):
    assert list(map(F,state['critical_values_exact']))==criticals and F(state['radius_exact'])==6
    factor=1 if geometry['rank']==1 else 2
    assert state['fold_factor']==factor
    numeric,families=prev.check_families(state,geometry,criticals)
    nodes=state['nodes'];assert [n['id'] for n in nodes]==list(range(len(nodes)))
    boxes,originals,counts={},{},Counter()
    for node in nodes:
        boxes[node['id']],originals[node['id']]=check_node(node,geometry,criticals,numeric,families,counts)
    assert boxes[0]==([[F(-6),F(6)]] if factor==1 else [[F(-6),F(6)],[F(0),F(6)]])
    assert nodes[0]['parent_id'] is None
    leaves={0};current={0:list(originals[0])};children={};heap=[(-max(b-a for a,b in originals[0]),0)]
    next_id=1
    for index,step in enumerate(state['split_trace'],1):
        assert step['step_index']==index
        priority,parent=heapq.heappop(heap)
        assert parent in leaves and step['parent_id']==parent and F(step['priority_width_exact'])==-priority
        box=boxes[parent]
        axis=max(range(geometry['rank']),key=lambda j:(box[j][1]-box[j][0],-j));mid=sum(box[axis],F(0))/2
        assert step['axis']==axis and F(step['midpoint_exact'])==mid
        ids=step['children_ids'];assert ids==[next_id,next_id+1] and nodes[parent]['children']==ids
        for side,child in enumerate(ids):
            target=[pair[:] for pair in box]
            target[axis]=[box[axis][0],mid] if side==0 else [mid,box[axis][1]]
            assert boxes[child]==target and nodes[child]['parent_id']==parent
            current[child]=list(originals[child]);leaves.add(child)
            heapq.heappush(heap,(-max(b-a for a,b in originals[child]),child))
        children[parent]=ids;leaves.remove(parent);next_id+=2
        here=parent
        while here is not None:
            if here in children:
                first,second=children[here];new=[]
                for raw,a,b in zip(originals[here],current[first],current[second]):
                    lo=max(raw[0],a[0]+b[0]);hi=min(raw[1],a[1]+b[1]);assert lo<=hi
                    new.append((lo,hi))
                current[here]=new
            here=nodes[here]['parent_id']
        assert list(map(interval,step['root_inside_bounds_after']))==current[0]
        assert list(map(interval,step['root_unfolded_inside_bounds_after']))==[(factor*a,factor*b) for a,b in current[0]]
        assert step['root_inside_bounds_after_scope']=='stored_root_folded_domain' and step['step_seconds']>=0
    assert next_id==len(nodes) and sorted(leaves)==state['leaf_ids']
    assert len(leaves)==len(state['split_trace'])+1==state['leaf_count']<=65536
    assert state['step_count']==len(state['split_trace'])
    for node in nodes:
        assert list(map(interval,node['effective_bounds']))==current[node['id']]
        assert bool(node['children'])==(node['id'] not in leaves)
    root=current[0];full=[(factor*a,factor*b) for a,b in root]
    tail=max(F(0),1-factor*interval(nodes[0]['mass_interval'])[0])
    assert F(state['tail_mass_upper_exact'])==tail and 0<=tail<=F(1,10**6)
    assert list(map(interval,state['folded_inside_probability_bounds']))==root
    assert list(map(interval,state['inside_probability_bounds']))==full
    assert list(map(interval,state['probability_bounds']))==[(a,min(F(1),b+tail)) for a,b in full]
    width=max(b-a for a,b in full)
    assert F(state['maximum_inside_width_exact'])==width
    assert state['target_precision_met']==(width<=F(1,10000) and tail<=F(1,1000000))
    leaf_counts=check_cost_counts(state,geometry,counts)
    volume=sum((__import__('functools').reduce(lambda x,y:x*y,(b-a for a,b in boxes[i]),F(1)) for i in leaves),F(0))
    assert volume*factor==F(12)**geometry['rank']
    return {'nodes_checked':len(nodes),'leaf_boxes_checked':len(leaves),'represented_original_domain_regions':len(leaves)*factor,
            'split_steps_replayed_exactly':len(state['split_trace']),'conditional_probability_records_checked':len(nodes)*5,
            'fold_factor':factor,'folded_volume_exact':str(volume),'full_domain_volume_exact':str(volume*factor),
            'internal_width_exact':str(width),'tail_upper_exact':str(tail),'mathematical_record_counts':dict(counts),
            'committed_branch_status_counts':state['committed_branch_status_counts'],'leaf_branch_status_counts':dict(leaf_counts)}




def check_moment_diagnostics(record,state):
    factor=state['fold_factor']
    assert record['fold_factor']==factor and record['new_integral_evaluations']==0 and len(record['rows'])==5
    for index,(critical,saved) in enumerate(zip(state['critical_values_exact'],record['rows'])):
        previous_width=final_width=old_remainders=moment_remainders=penalties=F(0)
        improved=moment_improved=0
        for leaf_id in state['leaf_ids']:
            row=state['nodes'][leaf_id]['cdf_enclosures'][index]
            previous=interval(row['same_cell_previous_interval']);final=interval(row['final_interval'])
            assert previous[0]<=final[0]<=final[1]<=previous[1]
            assert row['stage_intervals']['previous_second_order']==row['same_cell_previous_interval']
            assert row['stage_intervals']['final']==row['final_interval']
            before,after=previous[1]-previous[0],final[1]-final[0]
            previous_width+=before*factor;final_width+=after*factor;improved+=after<before
            detail=row['moment_switch']
            if detail is not None:
                old_u=F(detail['old_remainder_upper_exact']);new_u=F(detail['moment_remainder_upper_exact'])
                penalty=F(detail['switch_penalty_upper_exact']);assert 0<=new_u<=old_u and penalty>=0
                old_remainders+=factor*old_u;moment_remainders+=factor*new_u;penalties+=factor*penalty
                moment_improved+=new_u<old_u
        expected={'critical_exact':F(critical),'full_domain_previous_leaf_width_sum_exact':previous_width,
                  'full_domain_final_leaf_width_sum_exact':final_width,
                  'full_domain_same_cell_width_reduction_exact':previous_width-final_width,
                  'strictly_improved_same_cell_leaf_count':improved,
                  'strictly_improved_remainder_leaf_count':moment_improved,
                  'full_domain_old_remainder_upper_sum_exact':old_remainders,
                  'full_domain_moment_remainder_upper_sum_exact':moment_remainders,
                  'full_domain_switch_penalty_upper_sum_exact':penalties}
        assert set(saved)==set(expected)
        assert {k:F(v) for k,v in saved.items()}==expected
    return 5


def _pair(value):return list(map(str,value))


def _enclose_mpf(value):
    denominator=10**70;n=int(mp.floor(value*denominator))
    return F(n-10,denominator),F(n+11,denominator)


def _sqrt_exact_interval(value):
    denominator=10**80;lo,hi=value;assert lo>=0
    a=math.isqrt(lo.numerator*denominator**2//lo.denominator)
    b=math.isqrt(hi.numerator*denominator**2//hi.denominator)+1
    return F(a,denominator),F(b,denominator)


def _synthetic_moment_record(box):
    factors=[]
    for l,u in box:
        m=(l+u)/2;p=_enclose_mpf(old.normal_cdf(old.m(u))-old.normal_cdf(old.m(l)))
        dl=_enclose_mpf(prev.normal_density(old.m(l)));du=_enclose_mpf(prev.normal_density(old.m(u)))
        first=subtract(subtract(dl,du),scale(p,m))
        raw=subtract(add(scale(p,1+m*m),scale(dl,l-2*m)),scale(du,u-2*m))
        factors.append({'left_exact':str(l),'right_exact':str(u),'midpoint_exact':str(m),'mass_interval':_pair(p),
                        'density_left_interval':_pair(dl),'density_right_interval':_pair(du),'first_central_interval':_pair(first),
                        'second_central_raw_interval':_pair(raw),'second_central_interval':_pair((max(F(0),raw[0]),raw[1]))})
    mass=(F(1),F(1));M=[];J=[]
    for item in factors:mass=multiply(mass,interval(item['mass_interval']))
    for i in range(len(box)):
        first=interval(factors[i]['first_central_interval']);row=[]
        for k in range(len(box)):
            if k!=i:first=multiply(first,interval(factors[k]['mass_interval']))
        M.append(_pair(first))
        for j in range(len(box)):
            second=interval(factors[i]['second_central_interval']) if i==j else multiply(interval(factors[i]['first_central_interval']),interval(factors[j]['first_central_interval']))
            for k in range(len(box)):
                if k not in (i,j):second=multiply(second,interval(factors[k]['mass_interval']))
            row.append(_pair(second))
        J.append(row)
    return {'mass_interval':_pair(mass),'one_dimensional_factors':factors,
            'first_central_moment_intervals':M,'second_central_moment_intervals':J}


def _synthetic_quadratic(coefficients,matrix):
    terms=[];total=(F(0),F(0))
    for i in range(len(coefficients)):
        for j in range(i,len(coefficients)):
            value=multiply(square_interval(interval(coefficients[i])),interval(matrix[i][i])) if i==j else scale(multiply(multiply(interval(coefficients[i]),interval(coefficients[j])),interval(matrix[i][j])),2)
            total=add(total,value)
            terms.append({'i':i,'j':j,'multiplicity':1 if i==j else 2,'interval':_pair(value)})
    return {'raw_interval':_pair(total),'nonnegative_interval':_pair((max(F(0),total[0]),total[1])),'signed_terms':terms}


def synthetic_saved_moment_checks():
    counts=Counter();box=[[F(0),F(2)],[F(-2),F(0)]];record=_synthetic_moment_record(box)
    firsts,seconds,actual=check_saved_moments(record,box,interval(record['mass_interval']),counts)
    coefficients=[['1','1'],['1','1']]
    quadratic=_synthetic_quadratic(coefficients,seconds)
    check_quadratic(quadratic,coefficients,seconds,actual[2],[mp.mpf(1),mp.mpf(1)])
    malformed=json.loads(json.dumps(quadratic));malformed['signed_terms'][1]['multiplicity']=1
    try:check_quadratic(malformed,coefficients,seconds)
    except AssertionError:pass
    else:raise AssertionError('An omitted quadratic cross-term multiplicity was not rejected')
    box=[[F(-1),F(1)]];record=_synthetic_moment_record(box);mass=interval(record['mass_interval'])
    firsts,seconds,actual=check_saved_moments(record,box,mass,counts)
    anchor={'key':0,'intercept_interval':['0','0'],'slope_intervals':[['0','0']],
            'rational_slope_factors':None,'shared_slope_bases':None}
    for d in (F(-3),F(0),F(3)):
        line={'key':1,'intercept_interval':[str(d),str(d)],'slope_intervals':[['1','1']],
              'rational_slope_factors':None,'shared_slope_bases':None}
        lin=interval(firsts[0]);q=_synthetic_quadratic(line['slope_intervals'],seconds);qiv=interval(q['nonnegative_interval'])
        alpha=add(scale(mass,d),lin);raw_beta=add(add(scale(mass,d*d),scale(lin,2*d)),qiv)
        beta=(max(F(0),raw_beta[0]),raw_beta[1]);cauchy=scale(add(alpha,_sqrt_exact_interval(multiply(mass,beta))),F(1,2))
        rang=(d-1,d+1);range_upper=mass[1]*max(F(0),rang[1])
        if rang[1]<=0:status='proved_nonpositive';upper=F(0)
        elif rang[0]>=0:status='proved_nonnegative';upper=min(alpha[1],range_upper)
        else:status='sign_unresolved_moment_bound';upper=min(cauchy[1],range_upper)
        row={'other_key':1,'difference_intercept_interval':[str(d),str(d)],'difference_slope_intervals':[['1','1']],
             'difference_range_interval':_pair(rang),'difference_center_interval':[str(d),str(d)],
             'linear_central_integral_interval':_pair(lin),'quadratic_moment':q,'alpha_interval':_pair(alpha),
             'beta_raw_interval':_pair(raw_beta),'beta_interval':_pair(beta),'cauchy_positive_part_interval':_pair(cauchy),
             'range_positive_part_upper_exact':str(range_upper),'status':status,'positive_part_upper_exact':str(upper)}
        check_positive_part(row,line,anchor,(old.m(d),[mp.mpf(1)]),(mp.mpf(0),[mp.mpf(0)]),box,mass,firsts,seconds,actual,counts)
    return {'signed_moment_schema_boxes':2,'positive_part_saved_schema_cases':3,'cross_term_omission_rejections':1}


def compare_prior(rank,result,state):
    previous=old.read_json(ROOT/f'outputs/second_order_quantile_feasibility/rank{rank}/result.json')
    assert previous['critical_values_exact']==result['critical_values_exact']
    assert previous['shared_seconds_limit']==result['shared_seconds_limit']==120
    assert previous['live_leaf_limit']==result['live_leaf_limit']==65536
    rows=[]
    for c,prior,current,prior_inside,current_inside in zip(state['critical_values_exact'],previous['final_summary']['probability_bounds'],
            state['probability_bounds'],previous['final_summary']['inside_probability_bounds'],state['inside_probability_bounds']):
        plo,phi=interval(prior);lo,hi=interval(current);pa,pb=interval(prior_inside);a,b=interval(current_inside)
        # Different valid partitions need not be nested; genuine disjointness is an audit concern.
        assert max(plo,lo)<=min(phi,hi)
        rows.append({'rank':rank,'critical_exact':c,'old_probability_bounds':list(map(str,(plo,phi))),
                     'new_probability_bounds':list(map(str,(lo,hi))),
                     'old_inside_width_exact':str(pb-pa),'new_inside_width_exact':str(b-a),
                     'new_to_old_inside_width_ratio_exact':str((b-a)/(pb-pa)),
                     'old_stop_reason':previous['stop_reason'],'new_stop_reason':result['stop_reason']})
    return rows



def full_audit(source):
    source=Path(source).resolve();started=time.monotonic()
    complete=old.read_json(source/'complete.json')
    assert complete['status']=='completed' and complete['formal_geometry_executions']==2
    for name,digest in complete['files'].items():
        path=(source/name).resolve();assert path.is_relative_to(source) and sha(path)==digest,name
    protocol=old.read_json(source/'protocol.json')
    assert protocol['ranks_in_execution_order']==[1,2] and protocol['formal_executions_per_rank']==1
    assert protocol['five_c_values_share_partition_and_geometry_seconds_limit'] is True
    assert protocol['seconds_per_geometry_including_preparation']==120 and protocol['max_live_leaves_per_geometry']==65536
    assert F(protocol['radius_exact'])==6 and protocol['fixed_c_prefix_exact']==['0','2','4','8']
    assert F(protocol['inside_width_target_exact'])==F(1,10000) and F(protocol['tail_target_exact'])==F(1,1000000)
    assert protocol['fold_factors_by_rank']=={'1':1,'2':2}
    assert protocol['previous_integrals_repeated']==protocol['new_reference_integrals']==0
    for name,digest in protocol['source_hashes'].items():assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==digest,name
    for name,digest in protocol['pre_execution_evidence_hashes'].items():
        assert sha(ROOT/name)==digest and str(old.read_json(ROOT/name)['status']).startswith('passed'),name
    preservation=old.read_json(ROOT/'audit/moment_switch_quantile_preservation_precheck.json')
    assert preservation['status']=='passed'
    for name,digest in protocol['previous_artifact_hashes'].items():
        assert sha(ROOT/name)==digest==preservation['file_sha256'][name],name
    assert protocol['previous_artifact_hashes'][PREVIOUS_AUDIT]==PREVIOUS_AUDIT_SHA
    assert protocol['previous_artifact_hashes'][OLD_REFERENCES.relative_to(ROOT).as_posix()]==OLD_REFERENCES_SHA
    assert protocol['previous_artifact_hashes'][OLD_AUDIT.relative_to(ROOT).as_posix()]==OLD_AUDIT_SHA
    events=[json.loads(s) for s in (source/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [(x['event'],x['rank']) for x in events]==[('geometry_started',1),('geometry_completed',1),('geometry_started',2),('geometry_completed',2)]
    summary=old.read_json(source/'summary.json')
    assert summary['status']=='completed' and summary['formal_geometry_executions']==2
    assert summary['no_claim_of_high_dimensional_or_performance_success'] is True
    checks=[];comparisons=[]
    with mp.workdps(90):
        for rank in (1,2):
            directory=source/f'rank{rank}';bindings=old.read_json(directory/'complete.json')
            assert bindings['status']=='completed' and bindings['rank']==rank
            for name,digest in bindings['files'].items():assert sha(directory/name)==digest
            saved=old.read_json(directory/'geometry.json');geometry=old.check_geometry(saved,rank)
            baseline=old.read_json(directory/'baseline.json');criticals,calchecks=old.check_baseline(baseline,geometry)
            assert F(protocol['expected_c0_exact'][str(rank)])==criticals[-1]
            assert baseline==old.read_json(ROOT/f'outputs/second_order_quantile_feasibility/rank{rank}/baseline.json')
            state=old.read_json(directory/'partition.json');assert state['geometry']==saved
            check=check_partition(state,geometry,criticals)
            result=old.read_json(directory/'result.json');check.update(prev.check_run(result,state))
            check['final_leaf_moment_diagnostics_checked']=check_moment_diagnostics(result['moment_switch_diagnostics'],state)
            assert bindings['stop_reason']==result['stop_reason']==events[2*rank-1]['stop_reason']
            assert events[2*rank-1]['compute_seconds']==result['compute_seconds']
            assert summary['geometries'][rank-1]=={k:v for k,v in result.items() if k not in ('timed_split_trace','initial_summary')}
            cost=old.read_json(directory/'costs.json')
            for key in ('compute_seconds','geometry_baseline_and_partition_initialization_seconds'):assert cost[key]==result[key]
            assert cost['state_conversion_and_four_artifact_writes_seconds']>=0
            assert cost['serialization_excludes_this_cost_file_and_hash_binding'] is True
            assert cost['serialization_includes_final_leaf_diagnostics'] is True
            check.update(rank=rank,quantile_cdf_records_independently_checked=calchecks,
                         production_probability_bounds=state['probability_bounds'])
            checks.append(check);comparisons.extend(compare_prior(rank,result,state))
            print(json.dumps({'audit_progress_rank_completed':rank,'nodes':check['nodes_checked'],'elapsed_seconds':time.monotonic()-started}),flush=True)
    for obj in (protocol,summary,complete):assert all(obj[key]==0 for key in ZERO_FIELDS)
    references=prev.compare_prior_references(comparisons)
    return {'status':'passed_numeric_validity_reusing_prior_reference_only','audit_mode':'full',
            'source_directory':source.relative_to(ROOT).as_posix(),'source_complete_sha256':sha(source/'complete.json'),
            'summary_sha256':sha(source/'summary.json'),'protocol_sha256':sha(source/'protocol.json'),'events_sha256':sha(source/'events.jsonl'),
            'output_sha256':complete['files'],'production_source_hashes':protocol['source_hashes'],
            'audit_source_sha256':sha(__file__),'geometry_checks':checks,'comparison_rows':comparisons,
            'reference_reuse':references,'reference_conditions_unfinished':3,'new_reference_integrals':0,
            'new_scalar_responses':0,'raw_response_values_parsed':0,'performance_results_parsed':0,
            'new_statistical_fits':0,'new_recommendations':0,'rng_calls':0,'old_integrals_repeated':0,
            'audit_unresolved_count':0,
            'exact_scope':'Public rational identities and exact saved interval algebra for all signed Gaussian M/J entries, bJb terms, H1/H2 candidate upper maxima, positive-part alpha/beta/Cauchy/range bounds, switching penalty direction, old/moment/corrected/final intersections; full binary partition, priorities and ancestor intersections, fold/tail accounting, counters, both final-leaf diagnostics and source/event identities.',
            'high_precision_scope':'90-digit independent actual directions, all Gaussian masses, signed first and second moments, actual bJb, alpha/beta, SF/value/derivative/H1/H2 endpoints and stationary points, plus exact-form one-dimensional positive-part integrals, with 1e-65 numerical containment tolerance. This is not a second whole-box outward arithmetic proof.',
            'prior_reference_scope':references['scope'],'elapsed_seconds_total':time.monotonic()-started}




def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['fixtures','full'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    if args.mode=='full' and args.source is None:parser.error('--source required for full')
    result=synthetic_fixtures() if args.mode=='fixtures' else full_audit(args.source)
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),audit_source_sha256=sha(__file__),
                  pure_helper_sha256=HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
