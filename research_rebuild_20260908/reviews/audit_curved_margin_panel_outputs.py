"""Read-only independent source, identity, cache, and partition audit.

No production module is imported and no CDF or old/new integral is evaluated.
Exact finite geometry is reconstructed independently of the production DP.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import heapq
from itertools import combinations
import json
from pathlib import Path

from audit_curved_margin_panel import (
    ROOT, WORLDS, BUDGETS, KAPPAS, RHOS, ZPLUS, CRITICALS,
    INPUT_FILES, read, sha, public_problem, audit_inputs, write_new,
)


SAT='proven_satisfied'
NO='proven_not_satisfied'
UNKNOWN='undetermined'
TOLERANCE=F(1,10**6)
MAX_LEAVES=4096


def pair(value,probability=False):
    assert isinstance(value,list) and len(value)==2
    lo,hi=map(F,value)
    assert lo<=hi
    if probability:
        assert 0<=lo<=hi<=1
    return lo,hi


def at_least(value,target):
    lo,hi=pair(value,True)
    return SAT if lo>=target else NO if hi<target else UNKNOWN


def at_most(value,target):
    lo,hi=pair(value,True)
    return SAT if hi<=target else NO if lo>target else UNKNOWN


def safe_child(base,relative):
    candidate=Path(relative)
    assert not candidate.is_absolute()
    final=(base/candidate).resolve()
    assert final.is_relative_to(base.resolve()) and final!=base.resolve()
    return final


def hypervolume(objectives,keys):
    """Independent rectangle-union inclusion/exclusion, at most three points."""
    keys=tuple(keys)
    assert len(keys)<=3 and len(keys)==len(set(keys))
    assert all(type(key) is int and 0<=key<32 for key in keys)
    area=F(0)
    for count in range(1,len(keys)+1):
        for selected in combinations(keys,count):
            area+=(-1)**(count+1)*(1-max(objectives[k][0] for k in selected))*(1-max(objectives[k][1] for k in selected))
    return area


@lru_cache(maxsize=1)
def catalog():
    objectives=public_problem()[2]
    values=[]
    for size in range(4):
        for keys in combinations(range(32),size):
            values.append((sum(1<<key for key in keys),hypervolume(objectives,keys)))
    assert len(values)==5489
    return tuple(values)


@lru_cache(maxsize=None)
def optimum(keys):
    allowed=sum(1<<key for key in keys)
    return max(value for mask,value in catalog() if mask&allowed==mask)


def check_portfolio(record,statuses,objectives):
    proven=tuple(k for k,s in enumerate(statuses) if s==SAT)
    possible=tuple(k for k,s in enumerate(statuses) if s!=NO)
    unknown=[k for k,s in enumerate(statuses) if s==UNKNOWN]
    assert record['proven_keys']==list(proven)
    assert record['possible_keys']==list(possible)
    assert record['undetermined_keys']==unknown
    lo,hi=F(record['H_L_exact']),F(record['H_U_exact'])
    assert lo==optimum(proven) and hi==optimum(possible)
    for field,eligible,value in [('lower_optimizer_keys',set(proven),lo),('upper_optimizer_keys',set(possible),hi)]:
        assert set(record[field])<=eligible
        assert hypervolume(objectives,record[field])==value
    return lo,hi


def check_geometry(record,world,kappa,rho,old_margin):
    means,scales,objectives,_,_=public_problem()
    theta,variance=WORLDS[world]
    assert F(record['source_parameter']['theta'])==theta
    assert F(record['source_parameter']['variance_multiplier'])==variance
    assert F(record['rho'])==rho and F(record['kappa'])==kappa
    assert record['capacity']==3 and F(record['beta'])==F(9,10)
    assert record['integrals_evaluated']==record['new_simulation_calls']==record['observed_response_reads']==0
    domain=record['public_domain']
    assert tuple(map(F,domain['theta_bounds']))==(F(-1,5),F(3,10))
    assert tuple(map(F,domain['variance_multiplier_bounds']))==(F(1,2),F(8,5))
    per_design=record['per_design']
    assert len(per_design)==32
    base_statuses=[]
    margin_statuses=[]
    true_base=set(old_margin[world,F(0)]['feasible_keys'])
    true_margin=set(old_margin[world,kappa]['feasible_keys'])
    for key,row in enumerate(per_design):
        assert row['key']==key
        lo,hi=pair(row['source_standardized_argument_interval'])
        exact_square=(-means[key]-theta)**2/(variance*scales[key]**2)
        assert -means[key]-theta>0 and 0<=lo and lo*lo<=exact_square<=hi*hi
        base=at_least(row['source_probability_interval'],F(9,10))
        margin=at_least(row['source_probability_interval'],F(9,10)+kappa)
        assert row['base_status']==base and row['margin_status']==margin
        for status,truth in [(base,true_base),(margin,true_margin)]:
            assert status!=SAT or key in truth
            assert status!=NO or key not in truth
        base_statuses.append(base)
        margin_statuses.append(margin)
    base_lo,base_hi=check_portfolio(record['base'],base_statuses,objectives)
    margin_lo,margin_hi=check_portfolio(record['margin'],margin_statuses,objectives)
    assert F(record['H_base_L'])==base_lo and F(record['H_base_U'])==base_hi
    assert F(record['H_margin_L'])==margin_lo and F(record['H_margin_U'])==margin_hi
    assert base_lo<=F(old_margin[world,F(0)]['optimal_hypervolume_exact'])<=base_hi
    assert margin_lo<=F(old_margin[world,kappa]['optimal_hypervolume_exact'])<=margin_hi
    threshold_rows=record['scale_thresholds']
    thresholds=sorted(set(scales),reverse=True)
    assert len(threshold_rows)==len(thresholds)
    selected=None
    for threshold,row in zip(thresholds,threshold_rows):
        assert F(row['minimum_scale_threshold_exact'])==threshold
        statuses=[s if scale>=threshold else NO for s,scale in zip(margin_statuses,scales)]
        lo,hi=check_portfolio(row,statuses,objectives)
        proven=lo>0 and lo>=rho*base_hi
        possible=(hi>=rho*base_lo) if base_lo>0 else None
        assert row['quality_proven']==proven
        assert row['possible_quality_not_excluded']==possible
        if proven and selected is None:
            selected=(threshold,row['lower_optimizer_keys'])
    expected=('relative_reference_undefined' if base_hi==0 else SAT if selected is not None
              else NO if base_lo>0 and margin_hi<rho*base_lo else UNKNOWN)
    assert record['quality_status']==expected
    if selected is None:
        assert record['selected_scale_threshold_exact'] is None
        assert record['selected_minimum_scale_exact'] is None
        assert record['proof_portfolio_keys']==[]
    else:
        threshold,keys=selected
        assert record['proof_portfolio_keys']==keys and keys
        assert F(record['selected_scale_threshold_exact'])==threshold
        actual_scale=min(scales[key] for key in keys)
        assert F(record['selected_minimum_scale_exact'])==actual_scale
        assert actual_scale>=threshold
        assert set(keys)<=true_margin
        assert hypervolume(objectives,keys)>=rho*base_hi>0
    return expected


def check_positive_root(interval,square):
    lo,hi=pair(interval)
    assert 0<=lo<=hi and lo*lo<=square<=hi*hi


def check_positive_root_sum(interval,first_square,second_square):
    lo,hi=pair(interval)
    assert 0<=lo<=hi
    product4=4*first_square*second_square
    lower_residual=lo*lo-first_square-second_square
    upper_residual=hi*hi-first_square-second_square
    assert lower_residual<=0 or lower_residual**2<=product4
    assert upper_residual>=0 and upper_residual**2>=product4


def check_leaf_algebra(row,degrees):
    left,right=F(row['left']),F(row['right'])
    assert 0<left<right<=256 and row['branch']=='finite_location'
    lo,hi=pair(row['integral_interval'],True)
    mid_lo,mid_hi=pair(row['midpoint_integrand_interval'])
    assert mid_lo>=0
    p_lo,p_hi=pair(row['conditional_probability_range'],True)
    mass_lo,mass_hi=pair(row['chi_square_mass_interval'],True)
    m2=F(row['second_derivative_bound_exact'])
    assert m2>=0
    width=right-left
    error=m2*width**3/24
    exact_lower=max(F(0),width*mid_lo-error,p_lo*mass_lo)
    exact_upper=min(width*mid_hi+error,p_hi*mass_hi,mass_hi)
    # Production Decimal endpoint operations may widen these exact operations.
    assert lo<=exact_lower and hi>=exact_upper
    parts={key:F(value) for key,value in row['derivative_bound_components'].items()}
    assert all(value>=0 for value in parts.values())
    shape=F(degrees,2)-1
    k1=max(abs(shape/left-F(1,2)),abs(shape/right-F(1,2)))
    candidates=[left,right]
    critical=2*(shape-1)
    if left<=critical<=right:
        candidates.append(critical)
    k2=max(abs(shape*(shape-1)/(q*q)-shape/q+F(1,4)) for q in candidates)
    assert parts['K1']==k1 and parts['K2']==k2 and parts['G0']==p_hi
    required=parts['fmax']*(parts['G2']+2*k1*parts['G1']+k2*parts['G0'])
    assert m2>=required
    return left,right,lo,hi


def check_integration(record,n,precision,scale,r):
    t,c=CRITICALS[n]
    assert record['sample_size']==n and record['degrees_of_freedom']==n-1
    assert F(record['precision_exact'])==precision and F(record['minimum_scale_exact'])==scale
    assert F(record['r_exact'])==r> ZPLUS
    assert not record['empty_event']
    assert F(record['tolerance_exact'])==TOLERANCE and record['max_leaves']==MAX_LEAVES
    assert F(record['tail_cutoff'])==256
    assert record['new_simulation_calls']==record['observed_response_reads']==0
    assert not any('safe_success_lower' in key for key in record)
    crit=record['critical_values']
    assert F(crit['student_upper_critical'])==t
    assert F(crit['chi_square_lower_critical'])==c
    assert F(crit['z_plus'])==ZPLUS
    maximum=c*(r/ZPLUS)**2
    right=min(F(256),maximum)
    assert F(record['q_max_exact'])==maximum
    assert F(record['finite_integration_upper_exact'])==right
    segments=record['initial_segments']
    assert len(segments)==1
    segment=segments[0]
    assert F(segment['left'])==c and F(segment['right'])==right
    assert segment['branch']=='finite_location'
    check_positive_root(segment['A_interval'],precision*scale**2*r**2)
    check_positive_root(segment['D_interval'],t*t/(n-1))
    check_positive_root_sum(segment['B_interval'],t*t/(n-1),precision*scale**2*ZPLUS**2/c)
    tail_lo,tail_hi=pair(record['tail_success_interval'],True)
    assert tail_lo==0
    if maximum<=256:
        assert tail_hi==0 and record['raw_tail_probability_interval'] is None
    else:
        assert tail_hi==pair(record['raw_tail_probability_interval'],True)[1]
    initial=record['initial_cell_intervals']
    assert len(initial)==1 and F(initial[0]['left'])==c and F(initial[0]['right'])==right
    first_lo,first_hi=pair(initial[0]['integral_interval'],True)
    active={0:(c,right,first_lo,first_hi)}
    heap=[(-(first_hi-first_lo),c,0)]
    lower,upper=first_lo,first_hi+tail_hi
    serial=1
    trace=record['split_trace']
    for count,step in enumerate(trace,1):
        assert min(F(1),upper)-lower>TOLERANCE and len(active)<MAX_LEAVES
        _,_,identity=heapq.heappop(heap)
        left,end,lo,hi=active.pop(identity)
        assert step['split']==count and F(step['parent_left'])==left and F(step['parent_right'])==end
        assert F(step['parent_uncertainty'])==hi-lo>0
        children=step['children']
        assert len(children)==2
        midpoint=(left+end)/2
        lower-=lo
        upper-=hi
        for child,(a,b) in zip(children,[(left,midpoint),(midpoint,end)]):
            assert F(child['left'])==a and F(child['right'])==b
            child_lo,child_hi=pair(child['integral_interval'],True)
            active[serial]=(a,b,child_lo,child_hi)
            heapq.heappush(heap,(-(child_hi-child_lo),a,serial))
            serial+=1
            lower+=child_lo
            upper+=child_hi
    ordered=sorted(active.values())
    leaves=record['final_leaves']
    assert len(leaves)==record['leaves']==len(ordered)==len(trace)+1<=MAX_LEAVES
    assert record['splits']==len(trace)
    assert [check_leaf_algebra(row,n-1) for row in leaves]==ordered
    assert ordered[0][0]==c and ordered[-1][1]==right
    assert all(a[1]==b[0] for a,b in zip(ordered,ordered[1:]))
    final_lo,final_hi=pair(record['integral_interval'],True)
    assert final_lo==lower==sum((row[2] for row in ordered),F(0))
    assert final_hi==min(F(1),upper)==min(F(1),sum((row[3] for row in ordered),tail_hi))
    width=final_hi-final_lo
    assert F(record['integral_width_exact'])==width
    assert record['converged']==(width<=TOLERANCE)
    if not record['converged']:
        assert len(ordered)==MAX_LEAVES or all(row[3]==row[2] for row in ordered)
    return {'leaves':len(leaves),'splits':len(trace),'converged':record['converged']}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')).hexdigest()


def check_quantiles(records):
    assert len(records)==5
    early=[]
    total=0
    for kappa,row in zip(KAPPAS,records):
        target=F(9,10)+kappa
        assert F(row['kappa'])==kappa and F(row['target'])==target
        assert pair(row['initial_bracket'])==(ZPLUS,F(2))
        left,right=ZPLUS,F(2)
        left_cdf=row['initial_left_CDF_interval']
        right_cdf=row['initial_right_CDF_interval']
        verified=at_most(left_cdf,target)==SAT and pair(right_cdf,True)[0]>target
        assert row['initial_bracket_proven']==row['initial_bracket_verified']==verified
        assert row['arithmetic_digits']==80 and row['configured_bisections']==40
        completed=0
        stopped=False
        for index,step in enumerate(row['trace'],1):
            assert verified and not stopped and index<=40 and step['step']==index
            assert F(step['left_before'])==left and F(step['right_before'])==right
            midpoint=(left+right)/2
            assert F(step['midpoint'])==midpoint
            lo,hi=pair(step['cdf_interval'],True)
            if hi<=target:
                action='move_left'
                left=midpoint
                left_cdf=step['cdf_interval']
                completed+=1
            elif lo>target:
                action='move_right'
                right=midpoint
                right_cdf=step['cdf_interval']
                completed+=1
            else:
                action='undetermined_stop'
                stopped=True
            assert step['action']==action
            assert F(step['left_after'])==left and F(step['right_after'])==right
            total+=1
        assert row['completed_bisections']==completed
        width=right-left
        assert pair(row['final_bracket'])==(left,right)
        assert F(row['bracket_width_exact'])==F(row['final_width_exact'])==width
        assert row['width_below_1e_12_proved']==(completed==40)
        if completed==40:
            assert width<F(1,10**12) and not stopped
        if verified:
            assert completed==40 or stopped
            assert F(row['r_exact'])==left and row['r_CDF_interval']==left_cdf
            assert row['r_status']==SAT and row['usable_for_positive_event']==(left>ZPLUS)
            assert pair(left_cdf,True)[1]<=target and pair(right_cdf,True)[0]>target
            assert row['termination_reason']==('early_CDF_interval_undetermined' if stopped else 'completed_40_bisections')
        else:
            assert not row['trace'] and row['r_exact'] is None and row['r_CDF_interval'] is None
            assert row['r_status']==UNKNOWN and not row['usable_for_positive_event']
            assert row['termination_reason']=='initial_bracket_unproved'
        if completed<40:
            early.append({'kappa':str(kappa),'completed_bisections':completed,'r_usable':row['usable_for_positive_event'],'reason':row['termination_reason']})
    return {'quantile_records':5,'trace_steps':total,'early_termination_records':early}


def local_import_closure(snapshot):
    """Derive local import closure from saved source, never executing it."""
    pending=['research_v3/run_curved_margin_panel.py']
    found=set()
    while pending:
        relative=pending.pop()
        if relative in found:
            continue
        path=safe_child(snapshot,relative)
        assert path.is_file(),relative
        found.add(relative)
        package=Path(relative).parent.parts
        init=Path(*package,'__init__.py').as_posix()
        if (ROOT/init).is_file() and init not in found:
            pending.append(init)
        tree=ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            candidates=[]
            if isinstance(node,ast.Import):
                candidates=[Path(*alias.name.split('.')) for alias in node.names]
            elif isinstance(node,ast.ImportFrom):
                prefix=package[:len(package)+1-node.level] if node.level else ()
                if node.module:
                    candidates=[Path(*prefix,*node.module.split('.'))]
                else:
                    candidates=[Path(*prefix,*alias.name.split('.')) for alias in node.names]
            for candidate in candidates:
                for file in (candidate.with_suffix('.py'),candidate/'__init__.py'):
                    relative_file=file.as_posix()
                    if (ROOT/file).is_file() and relative_file not in found:
                        pending.append(relative_file)
    return found


def check_sources(source,protocol):
    manifest=read(source/'source_manifest.json')
    assert sha(source/'source_manifest.json')==protocol['source_manifest_sha256']
    assert protocol['source_snapshot_current_prefix']=='source_snapshot/current/'
    assert manifest['historical']==protocol['historical_source_records']
    current=manifest['current']
    names=[row['source_path'] for row in current]
    assert len(set(names))==len(names) and set(names)==set(protocol['source_hashes'])
    runtime={}
    for row in current:
        relative=row['source_path']
        assert row['snapshot_path']=='source_snapshot/current/'+relative
        saved=safe_child(source,row['snapshot_path'])
        expected=protocol['source_hashes'][relative]
        assert sha(saved)==row['sha256']==expected
        assert sha(safe_child(ROOT,relative))==expected,relative
        if row['role']=='current_runtime':
            runtime[relative]=expected
        else:
            assert row['role']=='current_specification_or_analytical_input'
    assert set(runtime)==local_import_closure(source/'source_snapshot/current')
    assert runtime['research_v3/curved_margin_condition.py']=='655a5ffc47836be0cc96070af7705d75683787af0d9681d88ba13a9411da1d81'
    required={'reviews/curved_margin_fixed_panel_next_task.md','reviews/curved_margin_panel_inputs_independent_check.json',
              'reviews/curved_margin_panel_input_review.md','research_v3/tests/test_curved_margin_panel.py',
              'audit/curved_margin_panel_pytest_result.json',*INPUT_FILES}
    assert required<=set(names)
    studies=('gaussian_information_capacity_diagnostic','constructive_attainment_diagnostic')
    expected_history={}
    for study in studies:
        prior=read(source/'source_snapshot/current/outputs'/study/'protocol.json')
        expected_history.update({(study,name):digest for name,digest in prior['source_hashes'].items()})
    actual_history={}
    mismatches=[]
    for row in manifest['historical']:
        identity=(row['study'],row['source_path'])
        assert identity not in actual_history
        actual_history[identity]=row['sha256']
        assert row['snapshot_path']=='source_snapshot/historical/'+row['study']+'/'+row['source_path']
        assert sha(safe_child(source,row['snapshot_path']))==row['sha256']
        assert sha(safe_child(ROOT,row['copied_from']))==row['sha256']
        original=safe_child(ROOT,row['source_path'])
        matches=original.is_file() and sha(original)==row['sha256']
        assert matches==row['current_source_matches_historical']
        if not matches:
            mismatches.append({'study':identity[0],'source_path':identity[1]})
    assert actual_history==expected_history
    assert read(source/'prior_margin_reference.json')==read(ROOT/INPUT_FILES[3])
    return runtime,{'current_source_files':len(current),'runtime_source_files':len(runtime),
                    'historical_source_files':len(actual_history),'historical_files_different_from_current':mismatches}


def check_protocol(protocol):
    means,scales,objectives,order,precisions=public_problem()
    assert protocol['expected_rows']==240 and protocol['row_order']=='world, budget, kappa, rho'
    assert [tuple(map(F,p)) for p in protocol['source_worlds']]==list(WORLDS)
    assert protocol['budgets']==list(BUDGETS)
    assert tuple(map(F,protocol['kappas']))==KAPPAS and tuple(map(F,protocol['rhos']))==RHOS
    assert protocol['sampling_order']==list(order)
    assert tuple(map(F,protocol['public_means']))==means
    assert tuple(map(F,protocol['public_scales']))==scales
    assert tuple(tuple(map(F,p)) for p in protocol['public_objectives'])==objectives
    assert tuple(map(F,protocol['reference']))==(F(1),F(1)) and protocol['capacity']==3
    assert F(protocol['beta'])==F(9,10) and protocol['eta'] is None
    assert tuple(map(F,protocol['public_domain']['theta_bounds']))==(F(-1,5),F(3,10))
    assert tuple(map(F,protocol['public_domain']['variance_multiplier_bounds']))==(F(1,2),F(8,5))
    rule=protocol['quantile_rule']
    assert pair(rule['initial_bracket'])==(ZPLUS,F(2)) and rule['bisections']==40
    assert rule['fixed_before_conditions'] and rule['precision_digits']==80
    config=protocol['integration_configuration']
    assert F(config['tolerance'])==TOLERANCE and config['max_leaves']==MAX_LEAVES
    assert F(config['tail_cutoff'])==256 and config['arithmetic_digits']==80
    assert protocol['environment']['decimal_precision']==80
    assert protocol['r_does_not_depend_on']==['world','N','rho','geometry','responses','integral_result']
    assert protocol['new_simulation_calls']==protocol['replayed_response_calls']==protocol['external_evaluation_calls']==protocol['independent_confirmation_samples']==0
    assert protocol['observed_response_files_read']==[]
    return means,scales,objectives,order,precisions


def check_identity(identity,n,precision,scale,r,runtime):
    t,c=CRITICALS[n]
    assert identity['sample_size']==n and identity['degrees_of_freedom']==n-1
    assert F(identity['precision_exact'])==precision and F(identity['minimum_scale_exact'])==scale
    assert F(identity['r_exact'])==r and F(identity['student_critical_exact'])==t
    assert F(identity['chi_square_critical_exact'])==c and F(identity['z_plus_exact'])==ZPLUS
    assert F(identity['tolerance_exact'])==TOLERANCE and identity['max_leaves']==MAX_LEAVES
    assert F(identity['tail_cutoff'])==256 and identity['arithmetic_digits']==80
    assert identity['numerical_source_hashes']==runtime


def audit(source):
    protocol=read(source/'protocol.json')
    _,scales,_,order,precisions=check_protocol(protocol)
    input_report,information,full,margin=audit_inputs()
    assert input_report['status']=='PASS'
    runtime,source_report=check_sources(source,protocol)
    quantiles=read(source/'quantile_records.json')
    quantile_report=check_quantiles(quantiles)
    constants=read(source/'constants.json')
    assert set(constants)=={str(n) for n in BUDGETS}
    for n in BUDGETS:
        t,c=CRITICALS[n]
        assert constants[str(n)]['degrees_of_freedom']==n-1
        assert F(constants[str(n)]['student_upper_critical'])==t
        assert F(constants[str(n)]['chi_square_lower_critical'])==c
        assert F(constants[str(n)]['z_plus'])==ZPLUS
    rows=read(source/'results.json')
    expected=[(w,n,k,rho) for w in range(4) for n in BUDGETS for k in KAPPAS for rho in RHOS]
    assert len(rows)==240
    seen_geometry={}
    seen_integrals={}
    integral_ids={}
    expected_events=[('protocol_saved',{'sha256':sha(source/'protocol.json')}),
                     ('all_quantiles_saved',{'count':5,'sha256':sha(source/'quantile_records.json')}),
                     ('prior_comparisons_validated',{'information_rows':48,'full_quality_rows':48,'preserved_margin_rows':24})]
    stats={'evaluated_rows':0,'reused_rows':0,'positive_rows':0,'converged_rows':0,'final_leaves':0,'splits':0}
    failure_counts=Counter()
    for index,(row,identity) in enumerate(zip(rows,expected)):
        world,n,kappa,rho=identity
        condition_id=f'condition_{index:03d}'
        assert row['condition_id']==condition_id
        assert (row['world'],row['budget'],F(row['kappa']),F(row['rho']))==identity
        assert tuple(map(F,row['source_parameter']))==WORLDS[world]
        assert row['sampling_keys']==list(order[:n]) and F(row['precision_exact'])==precisions[n]
        assert row['new_simulation_calls']==row['observed_response_reads']==0
        assert row['eta'] is None and row['eta_status']=='not_specified' and row['application_requirement_proven'] is None
        expected_events.append(('condition_started',{'condition_id':condition_id,'world':world,'budget':n,'kappa':str(kappa),'rho':str(rho)}))
        quantile=quantiles[KAPPAS.index(kappa)]
        assert row['quantile_index']==KAPPAS.index(kappa)
        assert row['r_exact']==quantile['r_exact'] and row['r_status']==quantile['r_status']
        assert row['r_usable_for_positive_event']==quantile['usable_for_positive_event']
        geometry_key=(world,kappa,rho)
        geometry=row['geometry']
        if geometry_key not in seen_geometry:
            assert row['geometry_path']==f'geometry_records/geometry_{len(seen_geometry):03d}.json'
            check_geometry(geometry,world,kappa,rho,margin)
            geometry_file=read(safe_child(source,row['geometry_path']))
            assert geometry_file['world']==world and F(geometry_file['kappa'])==kappa and F(geometry_file['rho'])==rho
            assert geometry_file['geometry']==geometry
            seen_geometry[geometry_key]=(row['geometry_path'],geometry,geometry_file['old_margin_comparison'])
        geometry_path,saved_geometry,old_geometry_comparison=seen_geometry[geometry_key]
        assert row['geometry_path']==geometry_path and geometry==saved_geometry
        assert row['quality_status']==geometry['quality_status']
        valid=(geometry['quality_status']==SAT and quantile['r_status']==SAT and quantile['usable_for_positive_event'])
        assert row['integral_evaluated']==valid
        comparison=row['comparison']
        old_info,old_full=information[world,n,rho],full[world,n,rho]
        h0=F(margin[world,F(0)]['optimal_hypervolume_exact'])
        old_u=F(old_info['inversion']['success_probability_upper_exact'])
        old_l,old_h=pair(old_full['coverage_event_probability_interval'],True)
        assert F(comparison['source_h0_exact'])==h0 and F(comparison['geometric_target_exact'])==rho*h0
        assert F(comparison['information_success_upper_exact'])==old_u
        assert comparison['old_full_event_probability_interval']==old_full['coverage_event_probability_interval']
        assert comparison['old_full_integral_id']==old_full['integral_id'] and comparison['old_full_integral_path']==old_full['integral_path']
        assert comparison['old_information_source_sha256']==sha(ROOT/INPUT_FILES[0])
        assert comparison['old_full_results_sha256']==sha(ROOT/INPUT_FILES[1])
        assert comparison['old_margin']==old_geometry_comparison
        for label,k in [('base',F(0)),('margin',kappa)]:
            a,b=F(geometry[label]['H_L_exact']),F(geometry[label]['H_U_exact'])
            old_hv=F(margin[world,k]['optimal_hypervolume_exact'])
            status='same_resolved_exact_value' if a==b==old_hv else 'old_reference_inside_current_enclosure'
            assert old_geometry_comparison[label]==status
        lower=F(row['safe_success_lower_exact'])
        if valid:
            stats['evaluated_rows']+=1
            path=row['integral_path']
            record=read(safe_child(source,path))
            signature=row['integration_signature']
            assert canonical_hash(record['integration_identity'])==record['integration_signature']==signature
            check_identity(record['integration_identity'],n,precisions[n],F(geometry['selected_minimum_scale_exact']),F(quantile['r_exact']),runtime)
            reused=signature in seen_integrals
            assert row['integral_reused']==reused
            if not reused:
                integral_id=f'integral_{len(seen_integrals):03d}'
                assert row['integral_id']==record['integral_id']==integral_id
                assert path==f'integration_records/{integral_id}.json'
                assert record['first_condition_id']==condition_id and record['elapsed_seconds']>=0
                assert integral_id not in integral_ids
                integral_ids[integral_id]=signature
                expected_events.append(('integral_started',{'integral_id':integral_id,'condition_id':condition_id,'integration_signature':signature,'integration_identity':record['integration_identity']}))
                expected_events.append(('integral_saved',{'integral_id':integral_id,'path':path,'sha256':sha(source/path)}))
                checks=check_integration(record['integration'],n,precisions[n],F(geometry['selected_minimum_scale_exact']),F(quantile['r_exact']))
                stats['final_leaves']+=checks['leaves']
                stats['splits']+=checks['splits']
                seen_integrals[signature]=(path,record,checks)
            else:
                stats['reused_rows']+=1
                assert (path,record)==seen_integrals[signature][:2]
                assert row['integral_id']==record['integral_id']
            integral=record['integration']
            assert row['curve_event_probability_interval']==integral['integral_interval']
            lo,hi=pair(row['curve_event_probability_interval'],True)
            assert lower==lo and row['converged']==integral['converged']
            assert row['nonpublication_reason'] is None
            stats['positive_rows']+=lower>0
            stats['converged_rows']+=row['converged']
            status='curve_event_strictly_below_full_event_from_disjoint_bounds' if hi<old_l else 'enclosures_overlap_or_touch; no_strict_numerical_comparison'
        else:
            assert lower==0 and not row['integral_reused']
            assert all(row[field] is None for field in ('integral_id','integral_path','integration_signature','curve_event_probability_interval','converged'))
            reason='no_proved_positive_quality_witness' if geometry['quality_status']!=SAT else 'r_bracket_or_positive_event_not_proved'
            assert row['nonpublication_reason']==reason
            failure_counts[(geometry['quality_status'],reason)]+=1
            status='not_evaluated_no_proved_event'
        assert comparison['curve_vs_full_event_comparison']==status
        assert lower<=old_u and lower<=old_h
        assert comparison['published_lower_not_above_information_upper'] is True
        assert comparison['published_lower_not_above_full_event_upper'] is True
        row_path=f'condition_records/{condition_id}.json'
        assert read(source/row_path)==row
        expected_events.append(('condition_saved',{'condition_id':condition_id,'path':row_path,'sha256':sha(source/row_path),'integral_id':row['integral_id'],'integral_reused':row['integral_reused']}))
    assert len(seen_geometry)==80
    assert set((source/'geometry_records').glob('*.json'))=={source/v[0] for v in seen_geometry.values()}
    assert set((source/'condition_records').glob('*.json'))=={source/f'condition_records/condition_{i:03d}.json' for i in range(240)}
    assert set((source/'integration_records').glob('*.json'))=={source/v[0] for v in seen_integrals.values()}
    summary=read(source/'summary.json')
    expected_summary={'rows':240,'quantile_records':5,'geometry_records':80,
        'integral_evaluated_rows':stats['evaluated_rows'],'integral_not_evaluated_rows':240-stats['evaluated_rows'],
        'actual_integration_calls':len(seen_integrals),'unique_integrals':len(seen_integrals),
        'reused_integral_rows':stats['reused_rows'],'converged_evaluated_rows':stats['converged_rows'],
        'unconverged_evaluated_rows':stats['evaluated_rows']-stats['converged_rows'],
        'converged_unique_integrals':sum(v[2]['converged'] for v in seen_integrals.values()),
        'positive_published_lower_rows':stats['positive_rows'],
        'quality_status_counts':dict(Counter(row['quality_status'] for row in rows)),
        'r_status_counts':dict(Counter(row['r_status'] for row in rows)),
        'total_unique_final_leaves':stats['final_leaves'],
        'preserved_old_quality_information_rows':48,'preserved_old_full_quality_rows':48,'preserved_old_margin_rows':24,
        'results_sha256':sha(source/'results.json'),'quantile_records_sha256':sha(source/'quantile_records.json'),
        'protocol_sha256':sha(source/'protocol.json'),'new_simulation_calls':0,'observed_response_files_read':[],
        'replayed_response_calls':0,'external_evaluation_calls':0,'independent_confirmation_samples':0}
    for key,value in expected_summary.items():
        assert summary[key]==value,(key,summary[key],value)
    expected_events.append(('all_results_saved',{'rows':240,'results_sha256':sha(source/'results.json'),'summary_sha256':sha(source/'summary.json')}))
    events=[json.loads(line) for line in (source/'execution_events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert len(events)==len(expected_events)
    elapsed=-1
    for sequence,(actual,(kind,details)) in enumerate(zip(events,expected_events),1):
        assert actual['sequence']==sequence and actual['event']==kind
        assert actual['elapsed_seconds']>=elapsed
        elapsed=actual['elapsed_seconds']
        assert {k:v for k,v in actual.items() if k not in ('sequence','event','elapsed_seconds')}==details
    assert read(source/'progress.json')=={'status':'complete','completed_rows':240,'unique_integrals':len(seen_integrals),'actual_integration_calls':len(seen_integrals)}
    return {'status':'passed','source':str(source),'checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'results_sha256':sha(source/'results.json'),
        'source_provenance':source_report,'quantile_checks':quantile_report,
        'condition_rows':240,'unique_geometry_records':80,'events':len(events),
        'integral_summary':{**stats,'unique_integrals':len(seen_integrals)},
        'failure_states':[{'quality_status':k[0],'reason':k[1],'rows':v} for k,v in failure_counts.items()],
        'exact_geometry_method':'all 5489 subsets, independent rectangle inclusion/exclusion; complete public scale threshold enumeration',
        'partition_method':'exact rational heap replay, complete leaf tiling, saved midpoint/range algebra and sum reconstruction',
        'old_quality_information_rows':48,'old_full_quality_rows':48,'old_margin_rows':24,
        'source_hashes':{name:sha(source/name) for name in ('protocol.json','source_manifest.json','quantile_records.json','constants.json','results.json','summary.json','execution_events.jsonl')},
        'audit_source_sha256':sha(Path(__file__)),
        'input_audit_source_sha256':sha(Path(__file__).with_name('audit_curved_margin_panel.py')),
        'new_simulation_calls':0,'observed_response_reads':0,'CDF_evaluations':0,
        'old_integrals_recomputed':0,'new_integrals_recomputed':0,
        'limits':['Saved CDF, density and calculus enclosures require the separate mathematical audit.',
                  'Program event order and hashes verify the recorded execution; they are not an external timestamp or crash-durability proof.',
                  'The 240 analytical condition rows share worlds, budgets and cached events; they are not independent trials.',
                  'No application success-probability requirement eta is asserted.']}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'outputs/curved_margin_fixed_panel')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    source=args.source.resolve()
    output=args.output.resolve()
    if output.exists() or output.is_relative_to(source):
        raise ValueError('Use a new audit output outside the read-only source directory')
    result=audit(source)
    write_new(output,result)
    print(json.dumps({'status':result['status'],'condition_rows':result['condition_rows'],
                      'integral_summary':result['integral_summary'],'output':str(output)},ensure_ascii=False))
