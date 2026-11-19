"""Independent second-order directional probability audit; no RNG or fits.

Only pure functions from the frozen independent first-order auditor are reused.
The earlier 180-second quadrature reference is read, never executed or extended.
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
from pathlib import Path
import time

import mpmath as mp

ROOT=Path(__file__).resolve().parents[1]
PURE_HELPER=ROOT/'reviews/audit_directional_quantile_numeric.py'
PURE_HELPER_SHA='46f826c8375880ce9e1cbc2600b968ca1e8441deeb7d72b7101118e4caffd104'
OLD_REFERENCES=ROOT/'reviews/directional_quantile_reference_integrals.json'
OLD_REFERENCES_SHA='2a1f23a45981a5883c9c7b187d9ae4072ade9703e5638e4a9d3b5464e45643fa'
OLD_AUDIT=ROOT/'reviews/directional_quantile_output_independent_audit.json'
OLD_AUDIT_SHA='5e9609933862cf169bb83d07c770a87202b8225d857eb76a3c99fcdbda816324'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper():
    assert sha(PURE_HELPER)==PURE_HELPER_SHA
    spec=importlib.util.spec_from_file_location('frozen_independent_direction_helpers',PURE_HELPER)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old=load_helper()


def interval(value):
    return old.interval_pair(value)


def interval_add(a,b):
    return a[0]+b[0],a[1]+b[1]


def interval_multiply(a,b):
    values=[a[i]*b[j] for i in (0,1) for j in (0,1)]
    return min(values),max(values)


def normal_density(x):
    return mp.exp(-x*x/2)/mp.sqrt(2*mp.pi)


def exact_box_midpoint(box):
    return [sum((F(x) for x in pair),F(0))/2 for pair in box]


def gaussian_centered_moments(box):
    probabilities=[old.normal_cdf(old.m(b))-old.normal_cdf(old.m(a)) for a,b in box]
    mid=exact_box_midpoint(box)
    result=[]
    for j,(a,b) in enumerate(box):
        marginal=normal_density(old.m(a))-normal_density(old.m(b))-old.m(mid[j])*probabilities[j]
        result.append(marginal*mp.fprod(p for i,p in enumerate(probabilities) if i!=j))
    return result


def extended_sf_derivatives(r,degrees):
    """Independent formulas for g and its two derivatives, including r<=0."""
    if r<=0:
        return mp.mpf(1),mp.mpf(0),mp.mpf(0)
    coefficient=2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
    exponential=mp.exp(-degrees*r*r/2)
    return (old.chi_square_survival(degrees*r*r,degrees),
            -coefficient*r**(degrees-1)*exponential,
            coefficient*r**(degrees-2)*exponential*(degrees*r*r-(degrees-1)))


def hessian_supremum(lower,upper,degrees):
    lower=max(mp.mpf(0),lower);upper=max(mp.mpf(0),upper)
    assert lower<=upper
    candidates=[lower,upper]
    for sign in (-1,1):
        root=mp.sqrt((2*degrees-1+sign*mp.sqrt(8*degrees-7))/(2*degrees))
        if lower<=root<=upper:
            candidates.append(root)
    return max(abs(second_derivative_only(x,degrees)) for x in candidates)


def second_derivative_only(r,degrees):
    if r<=0:return mp.mpf(0)
    coefficient=2*(mp.mpf(degrees)/2)**(mp.mpf(degrees)/2)/mp.gamma(mp.mpf(degrees)/2)
    return coefficient*r**(degrees-2)*mp.exp(-degrees*r*r/2)*(degrees*r*r-(degrees-1))


def numeric_reduced_lines(geometry,critical):
    """Two p1 envelope extremes or five p2 folded lines, with exact original keys."""
    directions=old.numeric_directions(geometry)
    c=old.m(critical)
    if geometry['rank']==1:
        selected=(0,4)  # s_max representative key 0, s_min representative key 4.
        return {i:(k/(c+k),[-d[0]/(c+k)]) for i in selected for d,k in [directions[i]]}
    return {i:(k/(c+k),[-d[0]/(c+k),abs(d[1])/(c+k)])
            for i in range(5) for d,k in [directions[i]]}


def affine_range(line,box):
    intercept,slopes=line
    lower=upper=intercept
    for slope,(left,right) in zip(slopes,box):
        values=[slope*old.m(left),slope*old.m(right)]
        lower+=min(values);upper+=max(values)
    return lower,upper


def range_of_saved_line(line,box):
    value=interval(line['intercept_interval'])
    for slope,pair in zip(line['slope_intervals'],box):
        value=interval_add(value,interval_multiply(interval(slope),tuple(map(F,pair))))
    return value


def encloses_exact(saved,expected):
    lower,upper=interval(saved)
    assert lower<=expected[0]<=expected[1]<=upper


def check_families(state,geometry,criticals):
    rank=geometry['rank'];meta=state['preprocessing']
    assert meta['rank']==rank and meta['root_policy']=='one_root_no_presplits'
    if rank==1:
        assert meta['kind']=='p1_exact_extreme_k_identity'
        assert meta['retained_keys']==[0,4] and meta['minimum_k_key']==4 and meta['maximum_k_key']==0
        groups={str(s):[i for i,v in enumerate(geometry['scales']) if v==s] for s in sorted(set(geometry['scales']))}
        assert meta['equal_k_groups']==groups
        assert all(geometry['h'][i]==geometry['h'][0] for i in range(9))
        assert min(geometry['scales'])==geometry['scales'][4] and max(geometry['scales'])==geometry['scales'][0]
    else:
        assert meta['kind']=='p2_symmetry_max_fold' and meta['fold_axis']==1 and meta['fold_factor']==2
        groups=[{'absolute_t_exact':str(t),'source_keys':[i for i,v in enumerate(geometry['t']) if abs(v)==t],
                 'representative_key':min(i for i,v in enumerate(geometry['t']) if abs(v)==t)} for t in sorted(set(map(abs,geometry['t'])))]
        assert meta['groups']==groups
        assert geometry['C'][0][1]==geometry['C'][1][0]==0
    assert len(state['affine_families'])==len(criticals)==5
    numeric=[];saved=[]
    for c,family in zip(criticals,state['affine_families']):
        assert F(family['critical_exact'])==c
        true=numeric_reduced_lines(geometry,c)
        assert [v['key'] for v in family['lines']]==sorted(true)
        bykey={item['key']:item for item in family['lines']}
        for key,line in bykey.items():
            source=[key] if key==4 else [key,8-key]
            assert line['source_keys']==source
            intercept,slopes=true[key]
            old.contains_numeric(line['intercept_interval'],intercept)
            assert len(line['slope_intervals'])==rank
            for x,iv in zip(slopes,line['slope_intervals']):old.contains_numeric(iv,x)
            if c==0:assert interval(line['intercept_interval'])==(F(1),F(1))
            if c==0 and rank==2:
                t=abs(geometry['t'][key]);scale=geometry['scales'][key]
                factors=[-1/(old.Z*scale),t/(old.Z*scale)]
                assert list(map(F,line['rational_slope_factors']))==factors
                for j,(factor,base,sloped) in enumerate(zip(factors,line['shared_slope_bases'],line['slope_intervals'])):
                    lo,hi=interval(base)
                    assert 0<lo and lo*lo<=geometry['C'][j][j]<=hi*hi
                    encloses_exact(sloped,interval_multiply((factor,factor),(lo,hi)))
            else:
                assert line['rational_slope_factors'] is None and line['shared_slope_bases'] is None
        numeric.append(true);saved.append(bykey)
    return numeric,saved


def check_hessian(record,degrees,expected_range):
    argument=interval(record['argument_interval'])
    assert argument==expected_range
    lower,upper=argument
    if upper<=0:
        assert F(record['upper_exact'])==0 and record['candidates']==[]
        return 0
    positive_lower=max(F(0),lower)
    candidates=record['candidates'];bykind={v['kind']:v for v in candidates}
    assert len(bykind)==len(candidates) and {'left_endpoint','right_endpoint'}<=set(bykind)
    assert set(bykind)<={'left_endpoint','right_endpoint','stationary_minus','stationary_plus'}
    for name,point in [('left_endpoint',old.m(positive_lower)),('right_endpoint',old.m(upper))]:
        item=bykind[name]
        old.contains_numeric(item['argument_interval'],point)
        old.contains_numeric(item['second_derivative_interval'],second_derivative_only(point,degrees))
    for sign,name in [(-1,'stationary_minus'),(1,'stationary_plus')]:
        point=mp.sqrt((2*degrees-1+sign*mp.sqrt(8*degrees-7))/(2*degrees))
        if old.m(positive_lower)+mp.mpf('1e-65')<point<old.m(upper)-mp.mpf('1e-65'):
            assert name in bykind
        if name in bykind:
            item=bykind[name]
            old.contains_numeric(item['argument_interval'],point)
            old.contains_numeric(item['second_derivative_interval'],second_derivative_only(point,degrees))
            a,b=interval(item['argument_interval'])
            assert b>=positive_lower and a<=upper
    for item in candidates:
        a,b=interval(item['second_derivative_interval'])
        assert F(item['absolute_upper_exact'])==max(abs(a),abs(b))
    bound=F(record['upper_exact'])
    assert bound==max(F(item['absolute_upper_exact']) for item in candidates)
    actual=hessian_supremum(old.m(lower),old.m(upper),degrees)
    assert old.m(bound)>=actual-mp.mpf('1e-65')
    return len(candidates)


def check_one_record(item,mass,box,geometry,c,lines,true_lines,counts):
    assert F(item['critical_exact'])==c
    assert [v['key'] for v in item['line_ranges']]==sorted(lines)
    ranges={v['key']:interval(v['interval']) for v in item['line_ranges']}
    for key in lines:
        expected=range_of_saved_line(lines[key],box)
        encloses_exact(ranges[key],expected)
        lower,upper=affine_range(true_lines[key],box)
        assert old.m(ranges[key][0])<=lower+mp.mpf('1e-65')
        assert old.m(ranges[key][1])>=upper-mp.mpf('1e-65')
    rlo,rhi=interval(item['r_interval'])
    assert rlo==max(F(0),max(v[0] for v in ranges.values()))
    assert rhi==max(F(0),max(v[1] for v in ranges.values()))
    qlo,qhi=interval(item['chi_square_argument_interval'])
    assert 0<=qlo<=geometry['degrees']*rlo*rlo and qhi>=geometry['degrees']*rhi*rhi
    sflo,sfhi=interval(item['survival_interval'])
    assert 0<=sflo<=sfhi<=1
    assert old.m(sflo)<=old.chi_square_survival(old.m(qhi),geometry['degrees'])+mp.mpf('1e-65')
    assert old.m(sfhi)>=old.chi_square_survival(old.m(qlo),geometry['degrees'])-mp.mpf('1e-65')
    original=interval(item['integral_interval'])
    assert 0<=original[0]<=mass[0]*sflo and mass[1]*sfhi<=original[1]<=1
    counts['survival_interval_requests']+=1
    status=item['branch_status'];counts[status]+=1
    final=interval(item['final_interval'])
    if max(v[1] for v in ranges.values())<=0:
        assert status=='verified_zero' and item['active_key'] is None and item['branch_proof'] is None and item['taylor'] is None
        assert final==mass
        return final
    assert status in ('verified_active','unresolved_range_fallback')
    proof=item['branch_proof'];chosen=None
    if geometry['rank']==1:
        assert proof['kind']=='p1_exact_switch' and F(proof['switch_exact'])==-c
        if box[0][1]<=-c:
            chosen=4;expected_status='left_of_exact_switch'
        elif box[0][0]>=-c:
            chosen=0;expected_status='right_of_exact_switch'
        else:expected_status='unresolved_crossing'
        assert proof['status']==expected_status
        if chosen is not None:assert proof['minimum_k_key']==4 and proof['maximum_k_key']==0
    else:
        assert proof['kind']=='all_affine_differences_nonnegative'
        midpoint=[(a+b)/2 for a,b in box]
        centerboxes=[[x,x] for x in midpoint]
        proposed=min(lines,key=lambda key:(-range_of_saved_line(lines[key],centerboxes)[0],key))
        assert proof['proposed_key']==proposed
        checks=proof['checks']
        assert [v['other_key'] for v in checks]==[key for key in sorted(lines) if key!=proposed]
        for row in checks:
            key=row['other_key']
            difference=interval(row['difference_interval'])
            first,second=lines[proposed],lines[key]
            ia,ib=interval(first['intercept_interval']),interval(second['intercept_interval'])
            exact_difference=(ia[0]-ib[1],ia[1]-ib[0])
            for j,coordinate in enumerate(box):
                if first['rational_slope_factors'] is not None and second['rational_slope_factors'] is not None and first['shared_slope_bases']==second['shared_slope_bases']:
                    delta=F(first['rational_slope_factors'][j])-F(second['rational_slope_factors'][j])
                    slope=interval_multiply((delta,delta),interval(first['shared_slope_bases'][j]))
                else:
                    sa,sb=interval(first['slope_intervals'][j]),interval(second['slope_intervals'][j])
                    slope=sa[0]-sb[1],sa[1]-sb[0]
                exact_difference=interval_add(exact_difference,interval_multiply(slope,coordinate))
            encloses_exact(difference,exact_difference)
            a,bs=true_lines[proposed];d,es=true_lines[key]
            lower,upper=affine_range((a-d,[b-e for b,e in zip(bs,es)]),box)
            assert old.m(difference[0])<=lower+mp.mpf('1e-65')
            assert old.m(difference[1])>=upper-mp.mpf('1e-65')
            counts['affine_difference_proofs']+=1
        verified=all(interval(row['difference_interval'])[0]>=0 for row in checks)
        assert proof['status']==('verified' if verified else 'unresolved')
        if verified:chosen=proposed
    if chosen is None:
        assert status=='unresolved_range_fallback' and item['active_key'] is None and item['taylor'] is None
        assert final==original
        return final
    assert status=='verified_active' and item['active_key']==chosen
    taylor=item['taylor'];line=lines[chosen];true=true_lines[chosen]
    midpoint=[(a+b)/2 for a,b in box]
    midbox=[[x,x] for x in midpoint]
    middle_interval=interval(taylor['midpoint_argument_interval'])
    encloses_exact(middle_interval,range_of_saved_line(line,midbox))
    middle=true[0]+sum(b*old.m(x) for b,x in zip(true[1],midpoint))
    old.contains_numeric(middle_interval,middle)
    value,derivative,_=extended_sf_derivatives(middle,geometry['degrees'])
    old.contains_numeric(taylor['value_interval'],value)
    old.contains_numeric(taylor['first_derivative_interval'],derivative)
    for endpoint in middle_interval:
        g,d,_=extended_sf_derivatives(old.m(endpoint),geometry['degrees'])
        old.contains_numeric(taylor['value_interval'],g)
        old.contains_numeric(taylor['first_derivative_interval'],d)
    stationary=mp.sqrt(mp.mpf(geometry['degrees']-1)/geometry['degrees'])
    if old.m(middle_interval[0])<=stationary<=old.m(middle_interval[1]):
        old.contains_numeric(taylor['first_derivative_interval'],extended_sf_derivatives(stationary,geometry['degrees'])[1])
    if middle_interval[1]<=0:
        assert interval(taylor['value_interval'])==(F(1),F(1))
        assert interval(taylor['first_derivative_interval'])==(F(0),F(0))
        counts['nonpositive_midpoint_constant_extensions']+=1
    else:counts['survival_interval_requests']+=1
    moments=gaussian_centered_moments(box)
    assert len(taylor['central_moment_intervals'])==geometry['rank']
    for actual,enclosure in zip(moments,taylor['central_moment_intervals']):old.contains_numeric(enclosure,actual)
    counts['gaussian_centered_moment_records']+=len(moments)
    expected_linear=(F(0),F(0))
    for slope,moment in zip(line['slope_intervals'],taylor['central_moment_intervals']):
        expected_linear=interval_add(expected_linear,interval_multiply(interval(slope),interval(moment)))
    encloses_exact(taylor['linear_moment_interval'],expected_linear)
    expected_integral=interval_add(interval_multiply(interval(taylor['value_interval']),mass),
                                  interval_multiply(interval(taylor['first_derivative_interval']),interval(taylor['linear_moment_interval'])))
    encloses_exact(taylor['linear_integral_interval'],expected_integral)
    active_range=ranges[chosen]
    counts['hessian_candidates_checked']+=check_hessian(taylor['second_derivative_bound'],geometry['degrees'],active_range)
    displacement=sum(max(abs(a),abs(b))*(right-left)/2 for (a,b),(left,right) in zip(map(interval,line['slope_intervals']),box))
    assert F(taylor['maximum_displacement_exact'])==displacement
    remainder=F(taylor['second_derivative_bound']['upper_exact'])*displacement**2*mass[1]/2
    assert F(taylor['remainder_upper_exact'])==remainder
    linear=interval(taylor['linear_integral_interval'])
    expected_taylor=linear[0]-remainder,linear[1]+remainder
    encloses_exact(taylor['interval'],expected_taylor)
    a,b=interval(taylor['interval'])
    expected_final=max(F(0),original[0],a),min(mass[1],original[1],b)
    assert expected_final[0]<=expected_final[1] and final==expected_final
    assert original[0]<=final[0]<=final[1]<=original[1]
    return final


def check_node(node,geometry,criticals,numeric,families,counts):
    box=[list(map(F,pair)) for pair in node['box']]
    assert len(box)==geometry['rank'] and all(-6<=a<b<=6 for a,b in box)
    if geometry['rank']==2:assert box[1][0]>=0
    mass=interval(node['mass_interval']);assert 0<=mass[0]<=mass[1]<=1
    old.contains_numeric(mass,old.normal_box_mass(box))
    assert len(node['cdf_enclosures'])==len(node['intrinsic_bounds'])==5
    bounds=[]
    for item,c,lines,true,recorded in zip(node['cdf_enclosures'],criticals,families,numeric,node['intrinsic_bounds']):
        final=check_one_record(item,mass,box,geometry,c,lines,true,counts)
        assert final==interval(recorded)
        bounds.append(final)
    if any(row['branch_status']=='verified_active' for row in node['cdf_enclosures']):counts['nodes_with_moments']+=1
    return box,bounds


def check_partition(state,geometry,criticals):
    assert list(map(F,state['critical_values_exact']))==criticals and F(state['radius_exact'])==6
    factor=1 if geometry['rank']==1 else 2
    assert state['fold_factor']==factor
    numeric,families=check_families(state,geometry,criticals)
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
    statuses=('verified_zero','verified_active','unresolved_range_fallback')
    assert state['committed_branch_status_counts']=={key:counts[key] for key in statuses if counts[key]}
    leaf_counts=Counter(row['branch_status'] for index in leaves for row in nodes[index]['cdf_enclosures'])
    assert state['leaf_branch_status_counts']==dict(leaf_counts)
    cost=state['cost_counts'];assert cost['node_enclosure_count']==len(nodes) and cost['committed_critical_enclosures']==len(nodes)*5
    attempts={'node_enclosure_attempts':len(nodes),'critical_enclosure_attempts':len(nodes)*5,
              'survival_interval_requests':counts['survival_interval_requests'],
              'verified_zero_attempts':counts['verified_zero'],
              'activity_verification_attempts':counts['verified_active']+counts['unresolved_range_fallback'],
              'taylor_enclosure_attempts':counts['verified_active'],'center_function_attempts':counts['verified_active'],
              'range_fallback_attempts':counts['unresolved_range_fallback']}
    assert cost['all_attempts']=={key:value for key,value in attempts.items() if value}
    for prefix,total in [('sf_scalar',2*counts['survival_interval_requests']),
                         ('normal_endpoint',2*geometry['rank']*(len(nodes)+counts['nodes_with_moments'])),
                         ('normal_density',2*geometry['rank']*counts['nodes_with_moments'])]:
        assert cost[prefix+'_cache_misses_since_initialization']+cost[prefix+'_cache_hits_since_initialization']==total,prefix
    assert cost['response_calls']==cost['simulation_calls']==0
    volume=sum((__import__('functools').reduce(lambda x,y:x*y,(b-a for a,b in boxes[i]),F(1)) for i in leaves),F(0))
    assert volume*factor==F(12)**geometry['rank']
    return {'nodes_checked':len(nodes),'leaf_boxes_checked':len(leaves),'represented_original_domain_regions':len(leaves)*factor,
            'split_steps_replayed_exactly':len(state['split_trace']),'conditional_probability_records_checked':len(nodes)*5,
            'fold_factor':factor,'folded_volume_exact':str(volume),'full_domain_volume_exact':str(volume*factor),
            'internal_width_exact':str(width),'tail_upper_exact':str(tail),'mathematical_record_counts':dict(counts),
            'committed_branch_status_counts':state['committed_branch_status_counts'],'leaf_branch_status_counts':dict(leaf_counts)}


def check_branch_diagnostics(record,state):
    factor=state['fold_factor'];assert record['fold_factor']==factor and record['new_integral_evaluations']==0
    assert len(record['rows'])==5
    for index,(c,saved) in enumerate(zip(state['critical_values_exact'],record['rows'])):
        statuses=Counter();finals=Counter();originals=Counter();tight=0
        for leaf in state['leaf_ids']:
            row=state['nodes'][leaf]['cdf_enclosures'][index]
            status=row['branch_status'];statuses[status]+=1
            a,b=interval(row['integral_interval']);d,e=interval(row['final_interval'])
            assert 0<=e-d<=b-a
            originals[status]+=(b-a)*factor;finals[status]+=(e-d)*factor;tight+=(e-d<b-a)
        lo,hi=interval(state['inside_probability_bounds'][index]);root_width=hi-lo
        assert F(saved['critical_exact'])==F(c) and saved['leaf_status_counts']==dict(statuses)
        assert saved['strictly_tightened_leaf_count']==tight
        assert {k:F(v) for k,v in saved['full_domain_final_leaf_width_sums_by_status_exact'].items()}==dict(finals)
        assert {k:F(v) for k,v in saved['full_domain_original_leaf_width_sums_by_status_exact'].items()}==dict(originals)
        assert F(saved['full_domain_final_leaf_width_sum_exact'])==sum(finals.values(),F(0))
        assert F(saved['full_domain_original_leaf_width_sum_exact'])==sum(originals.values(),F(0))
        assert F(saved['actual_tree_inside_width_exact'])==root_width
        assert F(saved['additional_tree_intersection_width_reduction_exact'])==sum(finals.values(),F(0))-root_width>=0
    return 5


ZERO_FIELDS=('new_scalar_responses','old_response_values_parsed','new_statistical_fits','new_recommendations',
             'new_performance_evaluations','real_domain_calibrations','random_generator_calls')


def check_run(result,state):
    assert result['status']=='completed' and result['rank']==state['geometry']['rank']
    factor=state['fold_factor']
    assert result['design_count']==result['sample_count']==result['candidate_levels']==9
    assert result['control_variables']==1 and result['residual_degrees_of_freedom']==9-result['rank']
    assert result['fold_factor']==factor and result['represented_original_domain_regions']==state['leaf_count']*factor
    assert result['shared_seconds_limit']==120 and result['live_leaf_limit']==65536
    assert F(result['truncation_radius_exact'])==6 and F(result['inside_width_target_exact'])==F(1,10000)
    assert F(result['tail_target_exact'])==F(1,1000000)
    final=result['final_summary']
    for key,value in final.items():assert state[key]==value,key
    assert result['critical_values_exact']==state['critical_values_exact']
    assert len(result['timed_split_trace'])==len(state['split_trace'])
    initial=result['initial_summary'];folded=list(map(interval,state['nodes'][0]['intrinsic_bounds']))
    bounds=[(factor*a,factor*b) for a,b in folded];tail=F(state['tail_mass_upper_exact'])
    assert initial['leaf_count']==1 and initial['step_count']==0 and initial['fold_factor']==factor
    assert list(map(interval,initial['folded_inside_probability_bounds']))==folded
    assert list(map(interval,initial['inside_probability_bounds']))==bounds
    assert F(initial['tail_mass_upper_exact'])==tail
    assert list(map(interval,initial['probability_bounds']))==[(a,min(F(1),b+tail)) for a,b in bounds]
    assert F(initial['maximum_inside_width_exact'])==max(b-a for a,b in bounds)
    previous=result['geometry_baseline_and_partition_initialization_seconds'];overruns=0
    for index,(timed,step) in enumerate(zip(result['timed_split_trace'],state['split_trace']),1):
        assert index<65536 and max(b-a for a,b in bounds)>F(1,10000)
        assert timed['split']==step
        before,after=timed['before_seconds'],timed['after_seconds']
        assert 0<=previous<=before<120 and before<=after
        assert abs(timed['atomic_step_seconds']-(after-before))<1e-10
        assert step['step_seconds']<=timed['atomic_step_seconds']+1e-9
        assert timed['leaf_count_after']==index+1
        bounds=list(map(interval,step['root_unfolded_inside_bounds_after']))
        assert timed['inside_probability_bounds_after']==step['root_unfolded_inside_bounds_after']
        assert F(timed['maximum_inside_width_exact_after'])==max(b-a for a,b in bounds)
        overruns+=before<120<=after;previous=after
    elapsed=result['compute_seconds']
    assert elapsed>=previous and abs(result['deadline_overrun_seconds']-max(0,elapsed-120))<1e-9
    assert overruns==result['splits_started_before_deadline_and_finished_after']<=1
    reason='precision_target_met' if final['target_precision_met'] else ('leaf_budget_exhausted' if final['leaf_count']>=65536 else 'time_budget_exhausted')
    assert result['stop_reason']==reason
    if reason=='time_budget_exhausted':assert elapsed>=120
    assert all(result[key]==0 for key in ZERO_FIELDS)
    return {'stop_reason':reason,'compute_seconds':elapsed,'atomic_deadline_overruns':overruns,
            'final_leaf_branch_diagnostics_checked':check_branch_diagnostics(result['branch_diagnostics'],state)}


def compare_prior(rank,result,state):
    previous=old.read_json(ROOT/f'outputs/directional_quantile_feasibility/rank{rank}/result.json')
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


def compare_prior_references(comparisons):
    assert sha(ROOT/OLD_REFERENCES)==OLD_REFERENCES_SHA and sha(ROOT/OLD_AUDIT)==OLD_AUDIT_SHA
    refs=old.read_json(ROOT/OLD_REFERENCES);prior=old.read_json(ROOT/OLD_AUDIT)
    assert str(prior['status']).startswith('passed') and prior['reference_sha256']==OLD_REFERENCES_SHA
    assert len(refs['rows'])==10
    bykey={(r['rank'],r['critical_exact']):r for r in comparisons};records=[];completed=0;unfinished=0
    with mp.workdps(50):
        for ref in refs['rows']:
            key=(ref['rank'],ref['critical_exact']);cmp=bykey[key]
            record={'rank':ref['rank'],'critical_exact':ref['critical_exact'],'prior_status':ref['status'],
                    'prior_estimate_count':len(ref['estimates']),'new_probability_bounds':cmp['new_probability_bounds']}
            if ref['status']=='both_fixed_orders_completed':
                completed+=1;val=mp.mpf(ref['estimates'][-1]['value']);difference=mp.mpf(ref['absolute_order_difference'])
                tail=mp.mpf(ref['outside_box_probability_reference']);lo,hi=map(F,cmp['new_probability_bounds'])
                consistency=val+tail+difference>=old.m(lo) and val-difference<=old.m(hi)
                record['last_order_plus_tail_and_order_difference_intersects_new']=bool(consistency)
                assert consistency,key
            else:unfinished+=1;record['comparison_not_promoted_to_completed_reference']=True
            records.append(record)
    assert completed==7 and unfinished==3
    return {'prior_reference_path':OLD_REFERENCES.relative_to(ROOT).as_posix(),'prior_reference_sha256':OLD_REFERENCES_SHA,
            'prior_independent_audit_sha256':OLD_AUDIT_SHA,'conditions_retained':10,
            'prior_double_order_conditions_completed':completed,'prior_conditions_unfinished':unfinished,
            'new_reference_integrals':0,'rows':records,
            'scope':'Reuse only of stored 50-digit references: two-order differences and truncation estimates are diagnostic, not a second outward integral proof; no unfinished condition is completed here.'}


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
    for name,digest in protocol['previous_artifact_hashes'].items():assert sha(ROOT/name)==digest,name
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
            assert baseline==old.read_json(ROOT/f'outputs/directional_quantile_feasibility/rank{rank}/baseline.json')
            state=old.read_json(directory/'partition.json');assert state['geometry']==saved
            check=check_partition(state,geometry,criticals)
            result=old.read_json(directory/'result.json');check.update(check_run(result,state))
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
    references=compare_prior_references(comparisons)
    return {'status':'passed_numeric_validity_reusing_prior_reference_only','audit_mode':'full',
            'source_directory':source.relative_to(ROOT).as_posix(),'source_complete_sha256':sha(source/'complete.json'),
            'summary_sha256':sha(source/'summary.json'),'protocol_sha256':sha(source/'protocol.json'),'events_sha256':sha(source/'events.jsonl'),
            'output_sha256':complete['files'],'production_source_hashes':protocol['source_hashes'],
            'audit_source_sha256':sha(__file__),'geometry_checks':checks,'comparison_rows':comparisons,
            'reference_reuse':references,'reference_conditions_unfinished':3,'new_reference_integrals':0,
            'new_scalar_responses':0,'raw_response_values_parsed':0,'performance_results_parsed':0,
            'new_statistical_fits':0,'new_recommendations':0,'rng_calls':0,'old_integrals_repeated':0,
            'audit_unresolved_count':0,
            'exact_scope':'Public rational Gram/inverse/normalization identities; folding and reduced line identities; saved affine difference interval algebra; full binary partition, priorities, every ancestor intersection, fold/tail accounting, H2 candidate maxima from saved interval endpoints, displacement/remainder algebra, Taylor/range intersections, counters and all final-leaf branch diagnostics; source/event identities.',
            'high_precision_scope':'90-digit independent actual directions, all Gaussian masses/moments, SF/value/derivative endpoints and stationary points, H2 critical locations and values, with 1e-65 numerical containment tolerance. This is not a second whole-box outward arithmetic proof.',
            'prior_reference_scope':references['scope'],'elapsed_seconds_total':time.monotonic()-started}


def fixtures():
    started=time.monotonic()
    with mp.workdps(90):
        for degrees in (7,8):
            assert extended_sf_derivatives(mp.mpf(-1),degrees)==(mp.mpf(1),mp.mpf(0),mp.mpf(0))
            assert extended_sf_derivatives(mp.mpf(0),degrees)==(mp.mpf(1),mp.mpf(0),mp.mpf(0))
            for r in (mp.mpf('0.2'),mp.mpf('0.8'),mp.mpf('1.7')):
                fun=lambda x:old.chi_square_survival(degrees*x*x,degrees)
                _,first,second=extended_sf_derivatives(r,degrees)
                assert abs(mp.diff(fun,r)-first)<mp.mpf('1e-75')
                assert abs(mp.diff(fun,r,2)-second)<mp.mpf('1e-75')
            supremum=hessian_supremum(mp.mpf(-2),mp.mpf(3),degrees)
            for j in range(61):
                assert abs(extended_sf_derivatives(mp.mpf(j)/20,degrees)[2])<=supremum+mp.mpf('1e-75')
        symmetric=[[F(-2),F(2)]]
        assert abs(gaussian_centered_moments(symmetric)[0])<mp.mpf('1e-80')
        assert gaussian_centered_moments([[F(0),F(2)]])[0]<0
        assert gaussian_centered_moments([[F(-2),F(0)]])[0]>0
        for rank in (1,2):
            geometry=old.public_geometry(rank)
            for c in map(F,(0,2,4,8,10)):
                reduced=numeric_reduced_lines(geometry,c)
                for x in (F(-5),F(-1),F(0),F(1),F(5)):
                    for y in ((F(0),F(1),F(4)) if rank==2 else (F(0),)):
                        point=[old.m(x)]+([old.m(y)] if rank==2 else [])
                        original=max([mp.mpf(0)]+[(k-sum(a*z for a,z in zip(d,point)))/(old.m(c)+k) for d,k in old.numeric_directions(geometry)])
                        folded=max([mp.mpf(0)]+[a+sum(b*z for b,z in zip(slopes,point)) for a,slopes in reduced.values()])
                        assert abs(original-folded)<mp.mpf('1e-75')
        # A center winner fails to dominate throughout this box.
        assert affine_range((mp.mpf('0.1'),[mp.mpf(1)]),[[F(-1),F(1)]])[0]<0
        assert interval_multiply((F(-2),F(-1)),(F(-3),F(4)))==(F(-8),F(6))
    return {'status':'passed_synthetic_mathematical_checks','audit_mode':'fixtures',
            'derivative_points_independently_differentiated':6,
            'centered_moment_sign_cases':3,'reduced_envelope_synthetic_points':100,
            'new_scalar_responses':0,'new_recommendations':0,'new_reference_integrals':0,
            'formal_geometry_executions':0,'rng_calls':0,
            'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['fixtures','full'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--source',type=Path)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    if args.mode=='full' and args.source is None:parser.error('--source is required for full mode')
    result=fixtures() if args.mode=='fixtures' else full_audit(args.source)
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),
                  audit_source_sha256=sha(__file__),pure_helper_sha256=PURE_HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2)
        stream.write('\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main()
