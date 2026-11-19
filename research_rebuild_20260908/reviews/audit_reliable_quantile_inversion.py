"""Independent single-query common-quantile inversion audit.

Only frozen independent leaf mathematics is reused.  All tree, query, bracket
and budget contracts are specific to a single critical value; no old five-c
full audit or reference quadrature is executed.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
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
HELPER=ROOT/'reviews/audit_moment_switch_quantile.py'
HELPER_SHA='fc26b918790befabf4619e65b21acb95386cf332c8e99e3f4d491ca32c73b48d'
TARGET=F(19,20)
PRIOR_NAME='outputs/moment_switch_quantile_feasibility'
PRIOR_AUDIT_NAME='reviews/moment_switch_quantile_output_independent_audit.json'
PRIOR_AUDIT_SHA='5f4030f1aa52e0663c42759d529b932e2720165833b155644fdcee4a4f26fc9f'
REFERENCE_NAME='reviews/directional_quantile_reference_integrals.json'
REFERENCE_SHA='2a1f23a45981a5883c9c7b187d9ae4072ade9703e5638e4a9d3b5464e45643fa'
ZERO_FIELDS=('new_scalar_responses','old_response_values_parsed','new_statistical_fits',
             'new_recommendations','new_performance_evaluations','real_domain_calibrations','random_generator_calls')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_helper():
    assert sha(HELPER)==HELPER_SHA
    spec=importlib.util.spec_from_file_location('frozen_independent_moment_leaf_helpers',HELPER)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


moment=load_helper();old=moment.old;interval=moment.interval


def reliable_sign(bounds):
    lower,upper=map(F,bounds)
    assert 0<=lower<=upper<=1
    if upper<TARGET:return 'below'
    if lower>=TARGET:return 'at_or_above'
    return 'undetermined'


def update_bracket(bracket,midpoint,bounds):
    left,right=map(F,bracket);point=F(midpoint)
    assert left<right and point==(left+right)/2
    decision=reliable_sign(bounds)
    return ((point,right) if decision=='below' else (left,point) if decision=='at_or_above' else (left,right)),decision


def check_single_node(node,geometry,critical,numeric,families,counts):
    box=[list(map(F,pair)) for pair in node['box']]
    assert len(box)==geometry['rank'] and all(-6<=a<b<=6 for a,b in box)
    if geometry['rank']==2:assert box[1][0]>=0
    mass=interval(node['mass_interval']);assert 0<=mass[0]<=mass[1]<=1
    old.contains_numeric(mass,old.normal_box_mass(box))
    assert len(node['cdf_enclosures'])==len(node['intrinsic_bounds'])==1
    data=moment.check_saved_moments(node['gaussian_moments'],box,mass,counts) if node['gaussian_moments'] is not None else None
    item=node['cdf_enclosures'][0]
    final=moment.check_new_leaf(item,box,geometry,critical,families[0],numeric[0],mass,data,counts)
    assert final==interval(node['intrinsic_bounds'][0])
    assert (data is not None)==(item['old_branch_status']!='verified_zero')
    return box,[final]


def check_single_costs(state,geometry,counts):
    nodes=state['nodes'];n=len(nodes)
    committed=Counter(node['cdf_enclosures'][0]['branch_status'] for node in nodes)
    leaves=Counter(nodes[index]['cdf_enclosures'][0]['branch_status'] for index in state['leaf_ids'])
    assert state['committed_branch_status_counts']==dict(committed) and state['leaf_branch_status_counts']==dict(leaves)
    cost=state['cost_counts'];assert cost['node_enclosure_count']==n and cost['committed_critical_enclosures']==n
    active=counts['old_verified_active'];fallback=counts['old_unresolved_range_fallback'];anchors=counts['moment_anchor_records_checked']
    expected={'node_enclosure_attempts':n,'critical_enclosure_attempts':n,
              'survival_interval_requests':counts['old_survival_interval_requests']+counts['new_survival_interval_requests'],
              'verified_zero_attempts':counts['old_verified_zero'],'activity_verification_attempts':active+fallback,
              'taylor_enclosure_attempts':active,'center_function_attempts':active+counts['new_center_function_requests'],
              'range_fallback_attempts':fallback,'full_gaussian_moment_attempts':counts['gaussian_moment_nodes'],
              'moment_anchor_attempts':anchors,'moment_remainder_attempts':anchors,'switch_correction_attempts':fallback,
              'first_derivative_bound_attempts':fallback,'positive_part_moment_attempts':counts['positive_part_records_checked']}
    assert cost['all_attempts']=={k:v for k,v in expected.items() if v}
    for prefix,total in [('sf_scalar',2*expected['survival_interval_requests']),
                         ('normal_endpoint',2*geometry['rank']*(n+counts['gaussian_moment_nodes'])),
                         ('normal_density',2*geometry['rank']*counts['gaussian_moment_nodes']),
                         ('first_derivative_peak',counts['positive_range_h1_requests'])]:
        assert cost[prefix+'_cache_misses_since_initialization']+cost[prefix+'_cache_hits_since_initialization']==total,prefix
    assert cost['response_calls']==cost['simulation_calls']==0
    return leaves


def check_single_family(state,geometry,critical):
    """Local one-c adaptation; the frozen five-c family checker is not called."""
    rank=geometry['rank'];meta=state['preprocessing']
    assert meta['rank']==rank and meta['root_policy']=='one_root_no_presplits'
    assert 4<critical<8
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
        assert meta['groups']==groups and geometry['C'][0][1]==geometry['C'][1][0]==0
    assert len(state['affine_families'])==1
    family=state['affine_families'][0];assert F(family['critical_exact'])==critical
    directions=old.numeric_directions(geometry);c=old.m(critical)
    keys=(0,4) if rank==1 else range(5)
    true={key:(k/(c+k),[-d[0]/(c+k)] if rank==1 else [-d[0]/(c+k),abs(d[1])/(c+k)])
          for key in keys for d,k in [directions[key]]}
    assert [line['key'] for line in family['lines']]==sorted(true)
    saved={line['key']:line for line in family['lines']}
    for key,line in saved.items():
        assert line['source_keys']==([4] if key==4 else [key,8-key])
        intercept,slopes=true[key];old.contains_numeric(line['intercept_interval'],intercept)
        assert len(line['slope_intervals'])==rank
        for value,enclosure in zip(slopes,line['slope_intervals']):old.contains_numeric(enclosure,value)
        assert line['rational_slope_factors'] is None and line['shared_slope_bases'] is None
    return [true],[saved]


def check_single_partition(state,geometry,critical):
    criticals=[critical]
    assert list(map(F,state['critical_values_exact']))==criticals and F(state['radius_exact'])==6
    factor=1 if geometry['rank']==1 else 2
    assert state['fold_factor']==factor
    numeric,families=check_single_family(state,geometry,critical)
    nodes=state['nodes'];assert [n['id'] for n in nodes]==list(range(len(nodes)))
    boxes,originals,counts={},{},Counter()
    for node in nodes:
        boxes[node['id']],originals[node['id']]=check_single_node(node,geometry,critical,numeric,families,counts)
        if node['id']==0:initial_counts=Counter(counts)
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
    leaf_counts=check_single_costs(state,geometry,counts)
    volume=sum((__import__('functools').reduce(lambda x,y:x*y,(b-a for a,b in boxes[i]),F(1)) for i in leaves),F(0))
    assert volume*factor==F(12)**geometry['rank']
    return {'nodes_checked':len(nodes),'leaf_boxes_checked':len(leaves),'represented_original_domain_regions':len(leaves)*factor,
            'split_steps_replayed_exactly':len(state['split_trace']),'conditional_probability_records_checked':len(nodes),
            'fold_factor':factor,'folded_volume_exact':str(volume),'full_domain_volume_exact':str(volume*factor),
            'internal_width_exact':str(width),'tail_upper_exact':str(tail),'mathematical_record_counts':dict(counts),
            'initial_root_mathematical_record_counts':dict(initial_counts),
            'committed_branch_status_counts':state['committed_branch_status_counts'],'leaf_branch_status_counts':dict(leaf_counts)}






def normalize_bracket(record):
    return {'lower_exact':str(F(record['lower_exact'])),'upper_exact':str(F(record['upper_exact'])),
            'lower_cdf_interval':list(map(str,interval(record['lower_cdf_interval']))),
            'upper_cdf_interval':list(map(str,interval(record['upper_cdf_interval']))),
            'lower_source':record['lower_source'],'upper_source':record['upper_source']}


def check_valid_bracket(bracket):
    assert F(bracket['lower_exact'])<F(bracket['upper_exact'])
    assert reliable_sign(bracket['lower_cdf_interval'])=='below'
    assert reliable_sign(bracket['upper_cdf_interval'])=='at_or_above'


def check_initial_summary(summary,state,geometry,root_counts):
    factor=state['fold_factor'];root=interval(state['nodes'][0]['intrinsic_bounds'][0])
    full=(factor*root[0],factor*root[1]);tail=F(state['tail_mass_upper_exact'])
    assert summary['leaf_count']==1 and summary['step_count']==0 and summary['fold_factor']==factor
    assert list(map(interval,summary['folded_inside_probability_bounds']))==[root]
    assert list(map(interval,summary['inside_probability_bounds']))==[full]
    assert list(map(interval,summary['probability_bounds']))==[(full[0],min(F(1),full[1]+tail))]
    assert F(summary['maximum_inside_width_exact'])==full[1]-full[0]
    assert F(summary['tail_mass_upper_exact'])==tail
    assert summary['target_precision_met']==(full[1]-full[0]<=F(1,10000) and tail<=F(1,10**6))
    status=state['nodes'][0]['cdf_enclosures'][0]['branch_status']
    cost_state={**summary,'nodes':[state['nodes'][0]],'leaf_ids':[0],
                'committed_branch_status_counts':{status:1},'leaf_branch_status_counts':{status:1}}
    check_single_costs(cost_state,geometry,Counter(root_counts))


def check_decision_entry(entry,split_count,time_value,bounds,cumulative,bracket):
    assert entry['after_successful_splits']==split_count
    assert entry['observed_at_seconds']==time_value
    assert interval(entry['cdf_interval'])==bounds
    decision={'below':'below_target','at_or_above':'at_or_above_target','undetermined':'undetermined'}[reliable_sign(bounds)]
    assert entry['decision']==decision and entry['cumulative_leaf_count']==cumulative
    assert normalize_bracket(entry['bracket_before'])==bracket


def check_controller(record,states,geometry,initial_evidence,preparation_seconds=0,*,
                     _partition_checker=None,_initial_summary_checker=None):
    # Injected checkers are used only by deterministic lifecycle/schema fixtures;
    # full_audit always uses the complete mathematical checks below.
    partition_checker=check_single_partition if _partition_checker is None else _partition_checker
    initial_checker=check_initial_summary if _initial_summary_checker is None else _initial_summary_checker
    assert record['status']=='completed' and record['failure'] is None
    assert F(record['target_probability_exact'])==TARGET
    assert F(record['critical_width_target_exact'])==F(1,100)
    assert record['maximum_successful_bisections']==9 and record['shared_seconds_limit']==120
    assert record['cumulative_leaf_limit']==65536
    bracket=normalize_bracket(record['initial_bracket'])
    assert bracket==normalize_bracket(initial_evidence)
    assert (F(bracket['lower_exact']),F(bracket['upper_exact']))==(F(4),F(8))
    check_valid_bracket(bracket)
    queries=record['query_records'];assert len(queries)==len(states)==record['query_count']<=9
    cumulative=successes=splits=0;last_time=preparation_seconds;overshoots=[];checks=[]
    for index,(query,state) in enumerate(zip(queries,states)):
        assert query['query_id']==index and query['root_started'] is True and query['initialized'] is True
        assert query['root_constructor_returned'] is True and query['unvalidated_final_summary'] is None
        assert query['failure'] is None and query['status'] in ('decided','undetermined_resource_exit')
        assert normalize_bracket(query['bracket_before'])==bracket
        assert F(bracket['upper_exact'])-F(bracket['lower_exact'])>F(1,100)
        critical=F(query['critical_exact']);assert critical==(F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
        assert query['cumulative_leaf_count_before_root']==cumulative<65536
        closed=cumulative
        before,after=query['root_before_seconds'],query['root_after_seconds']
        assert 0<=last_time<=before<120 and before<=after
        assert abs(query['atomic_root_seconds']-(after-before))<1e-9
        if before<120<=after:overshoots.append({'query_id':index,'operation':'root_initialization','before_seconds':before,'after_seconds':after})
        cumulative+=1;assert query['cumulative_leaf_count_after_root']==cumulative
        assert state['geometry']['rank']==geometry['rank'] and list(map(F,state['critical_values_exact']))==[critical]
        check=partition_checker(state,geometry,critical)
        initial_checker(query['initial_summary'],state,geometry,check['initial_root_mathematical_record_counts'])
        for key,value in query['final_summary'].items():assert state[key]==value,key
        assert 'frozen at this query' in state['query_summary_scope']
        assert len(query['timed_split_trace'])==len(state['split_trace'])
        assert len(query['decision_trace'])==len(state['split_trace'])+1
        previous=interval(query['initial_summary']['probability_bounds'][0]);last_time=after
        check_decision_entry(query['decision_trace'][0],0,after,previous,cumulative,bracket)
        for step_index,(timed,step) in enumerate(zip(query['timed_split_trace'],state['split_trace']),1):
            assert reliable_sign(previous)=='undetermined'
            assert cumulative<65536 and timed['split']==step
            before,after=timed['before_seconds'],timed['after_seconds']
            assert last_time<=before<120 and before<=after
            assert abs(timed['atomic_step_seconds']-(after-before))<1e-9
            assert step['step_seconds']<=timed['atomic_step_seconds']+1e-9
            assert timed['leaf_count_after']==step_index+1
            cumulative=closed+step_index+1;splits+=1
            assert timed['cumulative_leaf_count_after']==cumulative<=65536
            inside=interval(step['root_unfolded_inside_bounds_after'][0]);tail=F(state['tail_mass_upper_exact'])
            full=(inside[0],min(F(1),inside[1]+tail))
            assert list(map(interval,timed['inside_probability_bounds_after']))==[inside]
            assert list(map(interval,timed['probability_bounds_after']))==[full]
            assert F(timed['maximum_inside_width_exact_after'])==inside[1]-inside[0]
            assert previous[0]<=full[0]<=full[1]<=previous[1]
            if before<120<=after:overshoots.append({'query_id':index,'operation':'atomic_split','before_seconds':before,'after_seconds':after})
            previous=full;last_time=after
            check_decision_entry(query['decision_trace'][step_index],step_index,after,full,cumulative,bracket)
        assert cumulative==closed+state['leaf_count']
        final=interval(state['probability_bounds'][0]);assert final==previous==interval(query['decision_cdf_interval'])
        decision=reliable_sign(final)
        expected_decision={'below':'below_target','at_or_above':'at_or_above_target','undetermined':'undetermined'}[decision]
        assert query['decision']==expected_decision
        assert query['cumulative_leaf_count_at_end']==cumulative
        terminal=query['terminal_seconds'];assert terminal>=last_time
        assert abs(query['query_compute_seconds']-(terminal-query['root_before_seconds']))<1e-9
        if decision=='undetermined':
            assert index==len(queries)-1 and query['status']=='undetermined_resource_exit'
            assert normalize_bracket(query['bracket_after'])==bracket
            assert terminal>=120 or cumulative>=65536
        else:
            assert terminal==last_time
            assert query['status']=='decided';old_width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
            endpoint='lower' if decision=='below' else 'upper'
            bracket[endpoint+'_exact']=str(critical);bracket[endpoint+'_cdf_interval']=list(map(str,final))
            bracket[endpoint+'_source']={'kind':'query','query_id':index};successes+=1
            assert normalize_bracket(query['bracket_after'])==bracket
            assert F(bracket['upper_exact'])-F(bracket['lower_exact'])==old_width/2
            check_valid_bracket(bracket)
        last_time=terminal
        checks.append({'query_id':index,'critical_exact':str(critical),'decision':query['decision'],**check})
    width=F(bracket['upper_exact'])-F(bracket['lower_exact'])
    assert normalize_bracket(record['final_bracket'])==bracket and F(record['critical_bracket_width_exact'])==width
    assert record['critical_precision_met']==(width<=F(1,100)) and record['valid_upper_bound_preserved'] is True
    assert record['successful_bisections']==successes<=9 and width==F(4,2**successes)
    assert record['query_root_attempt_count']==record['initialized_query_count']==len(queries)
    assert record['root_constructor_return_count']==len(queries)
    assert record['successful_atomic_split_count']==splits
    assert record['atomic_split_return_count']==splits
    assert record['failed_root_attempt_count']==record['failed_atomic_split_count']==0
    assert record['cumulative_leaf_count']==cumulative==len(queries)+splits==sum(state['leaf_count'] for state in states)<=65536
    assert record['atomic_operations_finished_after_deadline']==overshoots and len(overshoots)<=1
    assert record['compute_seconds']>=last_time
    assert abs(record['deadline_overrun_seconds']-max(0,record['compute_seconds']-120))<1e-9
    if width<=F(1,100):reason='critical_precision_met'
    elif successes>=9:reason='successful_bisection_limit'
    elif cumulative>=65536:reason='cumulative_leaf_budget_exhausted'
    else:reason='time_budget_exhausted';assert record['compute_seconds']>=120
    assert record['stop_reason']==reason
    for key in ('new_scalar_responses','new_statistical_fits','new_recommendations','random_generator_calls','state_serializations_during_computation'):assert record[key]==0
    return {'query_checks':checks,'queries_checked':len(queries),'successful_bisections':successes,
            'cumulative_leaves_checked':cumulative,'split_steps_checked':splits,'nodes_checked':sum(len(state['nodes']) for state in states),
            'final_bracket':bracket,'critical_width_exact':str(width),'critical_precision_met':width<=F(1,100),
            'stop_reason':reason,'compute_seconds':record['compute_seconds'],'atomic_deadline_overruns':len(overshoots)}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def check_file_map(directory,mapping,*,exclusions=()):
    directory=Path(directory).resolve()
    actual={p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}
    assert set(mapping)==actual-set(exclusions)
    for name,digest in mapping.items():
        path=(directory/name).resolve()
        assert path.is_relative_to(directory) and sha(path)==digest,name


def initial_endpoint_evidence(rank,protocol):
    prior=ROOT/PRIOR_NAME
    prior_complete=read_json(prior/'complete.json');audit=read_json(ROOT/PRIOR_AUDIT_NAME)
    assert sha(ROOT/PRIOR_AUDIT_NAME)==PRIOR_AUDIT_SHA
    assert prior_complete['status']=='completed' and audit['status'].startswith('passed') and audit['audit_mode']=='full'
    assert sha(prior/'complete.json')==audit['source_complete_sha256']
    assert audit['audit_unresolved_count']==0
    hashes={}
    for name in (f'rank{rank}/result.json',f'rank{rank}/geometry.json'):
        digest=sha(prior/name)
        assert digest==prior_complete['files'][name]==audit['output_sha256'][name]
        assert protocol['previous_artifact_hashes'][PRIOR_NAME+'/'+name]==digest
        hashes[name]=digest
    result=read_json(prior/f'rank{rank}/result.json');saved=read_json(prior/f'rank{rank}/geometry.json')
    for key,value in dict(status='completed',rank=rank,design_count=9,sample_count=9,
                          control_variables=1,candidate_levels=9,residual_degrees_of_freedom=9-rank).items():
        assert result[key]==value,key
    criticals=list(map(F,result['critical_values_exact']))
    assert len(criticals)==5 and criticals[:4]==[F(0),F(2),F(4),F(8)]
    bounds=result['final_summary']['probability_bounds'];assert len(bounds)==5
    bracket={'lower_exact':'4','upper_exact':'8','lower_cdf_interval':bounds[2],'upper_cdf_interval':bounds[3],
             'lower_source':{'kind':'initial_endpoint','endpoint':'lower'},
             'upper_source':{'kind':'initial_endpoint','endpoint':'upper'}}
    bracket=normalize_bracket(bracket);check_valid_bracket(bracket)
    identity={'source_directory':str(prior),'source_complete_sha256':sha(prior/'complete.json'),
              'audit_sha256':sha(ROOT/PRIOR_AUDIT_NAME),'endpoint_file_hashes':hashes,
              'old_endpoint_integrals_repeated':0,'old_conservative_constants_recomputed':0}
    return bracket,saved,identity


def retained_references(protocol):
    path=ROOT/REFERENCE_NAME;assert sha(path)==REFERENCE_SHA==protocol['previous_artifact_hashes'][REFERENCE_NAME]
    reference=read_json(path);rows=reference['rows'];assert len(rows)==10 and reference['status']=='budget_exhausted'
    complete=[row for row in rows if row['status']=='both_fixed_orders_completed']
    incomplete=[row for row in rows if row['status']!='both_fixed_orders_completed']
    assert len(complete)==7 and len(incomplete)==3
    assert {(row['rank'],F(row['critical_exact'])) for row in complete}=={
        (1,F(0)),(1,F(2)),(1,F(4)),(1,F(8)),(1,F('2201411032141/250000000000')),(2,F(0)),(2,F(2))}
    assert all(row['rank']==2 for row in incomplete)
    return {'source_sha256':REFERENCE_SHA,'conditions_preserved':10,'previously_completed':7,'previously_unfinished':3,
            'new_reference_integrals':0,'old_reference_integrals_repeated':0,'new_query_reference_comparisons':0,
            'scope':'Identity and seven-complete/three-unfinished statuses retained only. Old fixed-c references are not represented as direct independent integrals of new midpoint queries.'}


def full_audit(source):
    source=Path(source).resolve();started=time.monotonic()
    assert source.is_relative_to(ROOT/'outputs')
    complete=read_json(source/'complete.json')
    assert complete['status']=='completed' and complete['formal_geometry_executions']==2
    check_file_map(source,complete['files'],exclusions=('complete.json',))
    protocol=read_json(source/'protocol.json')
    for key,value in dict(ranks_in_execution_order=[1,2],formal_executions_per_rank=1,
                          seconds_per_geometry_including_preparation=120,cumulative_leaf_limit_per_geometry=65536,
                          maximum_successful_bisections=9,initial_bracket_exact=['4','8'],fold_factors_by_rank={'1':1,'2':2},
                          simulation_evaluation_budget_used=0,previous_integrals_repeated=0,new_reference_integrals=0).items():
        assert protocol[key]==value,key
    assert F(protocol['critical_width_target_exact'])==F(1,100) and F(protocol['target_probability_exact'])==TARGET
    assert F(protocol['radius_exact'])==6
    assert protocol['resource_role']=='internal_numerical_work_and_time_caps_not_simulation_evaluation_budget'
    assert protocol['source_and_pre_evidence_validation_seconds']>=0
    required_sources={
        'research_v3/run_reliable_quantile_inversion.py','research_v3/reliable_quantile_inversion.py',
        'research_v3/directional_quantile_moment_switch.py','research_v3/directional_quantile_second_order.py',
        'research_v3/directional_quantile_numeric.py','research_v3/certified_numeric.py',
        'reviews/reliable_quantile_inversion_protocol.md','reviews/reliable_quantile_inversion_theory_contract.md',
        'reviews/reliable_quantile_inversion_criteria_review.md','reviews/reliable_quantile_inversion_budget_review.md',
        'reviews/reliable_quantile_inversion_audit_design_review.md'}
    assert set(protocol['source_hashes'])==required_sources
    for name,digest in protocol['source_hashes'].items():
        assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==digest,name
    evidence=protocol['pre_execution_evidence_hashes']
    assert set(evidence)=={'audit/reliable_quantile_inversion_preservation_precheck.json',
                          'reviews/reliable_quantile_inversion_theory_contract_check.json',
                          'reviews/reliable_quantile_inversion_pre_execution_review.json',
                          'audit/reliable_quantile_inversion_pytest_result.json'}
    for name,digest in evidence.items():
        assert sha(ROOT/name)==digest and read_json(ROOT/name)['status'].startswith('passed'),name
    pre_review=read_json(ROOT/'reviews/reliable_quantile_inversion_pre_execution_review.json')
    for name,digest in protocol['source_hashes'].items():assert pre_review['source_hashes'][name]==digest
    tests=read_json(ROOT/'audit/reliable_quantile_inversion_pytest_result.json')
    for name,digest in tests['source_hashes'].items():assert sha(ROOT/name)==digest,name
    preservation=read_json(ROOT/'audit/reliable_quantile_inversion_preservation_precheck.json');assert preservation['status']=='passed'
    expected_prior={PRIOR_NAME+'/'+name for name in ('complete.json','summary.json','rank1/result.json','rank2/result.json','rank1/geometry.json','rank2/geometry.json')}
    expected_prior|={PRIOR_AUDIT_NAME,REFERENCE_NAME}
    assert set(protocol['previous_artifact_hashes'])==expected_prior
    for name,digest in protocol['previous_artifact_hashes'].items():
        assert sha(ROOT/name)==digest==preservation['file_sha256'][name],name
    assert protocol['previous_artifact_hashes'][PRIOR_AUDIT_NAME]==PRIOR_AUDIT_SHA
    events=[json.loads(line) for line in (source/'events.jsonl').read_text(encoding='utf-8').splitlines()]
    assert [(event['event'],event['rank']) for event in events]==[
        ('geometry_started',1),('geometry_completed',1),('geometry_started',2),('geometry_completed',2)]
    summary=read_json(source/'summary.json')
    assert summary['status']=='completed' and summary['formal_geometry_executions']==len(summary['geometries'])==2
    assert summary['no_claim_of_high_dimensional_or_performance_success'] is True
    assert summary['simulation_evaluation_budget_used']==0
    checks=[];cost_checks=[]
    with mp.workdps(90):
        for rank in (1,2):
            directory=source/f'rank{rank}'
            bindings=read_json(directory/'complete.json');assert bindings['status']=='completed' and bindings['rank']==rank
            check_file_map(directory,bindings['files'],exclusions=('complete.json',))
            saved=read_json(directory/'geometry.json');geometry=old.check_geometry(saved,rank)
            initial,prior_geometry,identity=initial_endpoint_evidence(rank,protocol);assert saved==prior_geometry
            result=read_json(directory/'result.json')
            for key,value in dict(rank=rank,design_count=9,sample_count=9,control_variables=1,candidate_levels=9,
                                  residual_degrees_of_freedom=9-rank,fold_factor=1 if rank==1 else 2,
                                  resource_role='deterministic_internal_calibration_not_simulation_budget',simulation_evaluation_budget_used=0).items():
                assert result[key]==value,key
            assert F(result['truncation_radius_exact'])==6 and result['initial_evidence']==identity
            states=[];expected_files={'geometry.json','result.json','costs.json'}
            for query in result['query_records']:
                prefix=f"queries/query{query['query_id']:03d}"
                assert read_json(directory/prefix/'record.json')==query
                state=read_json(directory/prefix/'partition.json');assert state['geometry']==saved
                states.append(state);expected_files|={prefix+'/record.json',prefix+'/partition.json'}
            assert set(bindings['files'])==expected_files
            prepared=result['geometry_preparation_seconds'];assert 0<=prepared<=result['compute_seconds']
            check=check_controller(result,states,geometry,initial,prepared)
            assert bindings['stop_reason']==result['stop_reason']
            assert summary['geometries'][rank-1]=={key:value for key,value in result.items() if key!='query_records'}
            for key,value in events[2*rank-1].items():
                if key!='event':assert result[key]==value,key
            event_time=datetime.fromisoformat(events[2*(rank-1)]['utc'])
            result_time=datetime.fromisoformat(result['started_at_utc']);assert event_time<=result_time
            costs=read_json(directory/'costs.json')
            assert costs['compute_seconds']==result['compute_seconds'] and costs['geometry_preparation_seconds']==prepared
            assert costs['old_endpoint_loading_and_identity_check_seconds']>=0
            assert costs['deferred_state_conversion_and_artifact_writes_seconds']>=0
            assert costs['serialization_excludes_this_cost_file_and_hash_binding'] is True
            assert costs['state_serializations_during_computation']==0
            for key in ZERO_FIELDS:assert result[key]==0,key
            check.update(rank=rank,initial_bracket=initial,
                         legacy_internal_width_stops_used_for_inversion=0,
                         mathematical_record_counts_total=dict(sum((Counter(row['mathematical_record_counts']) for row in check['query_checks']),Counter())),
                         numerical_work_counts_total=dict(sum((Counter(state['cost_counts']['all_attempts']) for state in states),Counter())))
            checks.append(check);cost_checks.append({'rank':rank,**costs})
            print(json.dumps({'audit_progress_rank_completed':rank,'queries':check['queries_checked'],
                              'nodes':check['nodes_checked'],'elapsed_seconds':time.monotonic()-started}),flush=True)
    assert summary['wall_seconds_through_two_geometry_serializations']+1e-6>=sum(row['compute_seconds'] for row in checks)
    for obj in (protocol,summary,complete):
        for key in ZERO_FIELDS:assert obj[key]==0,key
    references=retained_references(protocol)
    return {'status':'passed_single_query_numeric_validity_no_new_reference','audit_mode':'full',
            'source_directory':source.relative_to(ROOT).as_posix(),'source_complete_sha256':sha(source/'complete.json'),
            'summary_sha256':sha(source/'summary.json'),'protocol_sha256':sha(source/'protocol.json'),
            'events_sha256':sha(source/'events.jsonl'),'output_sha256':complete['files'],
            'production_source_hashes':protocol['source_hashes'],'pre_execution_evidence_hashes':evidence,
            'audit_source_sha256':sha(__file__),'geometry_checks':checks,'cost_checks':cost_checks,
            'queries_checked':sum(row['queries_checked'] for row in checks),
            'nodes_checked':sum(row['nodes_checked'] for row in checks),
            'leaf_boxes_checked':sum(row['cumulative_leaves_checked'] for row in checks),
            'split_steps_checked':sum(row['split_steps_checked'] for row in checks),
            'decision_records_checked':sum(row['queries_checked']+row['split_steps_checked'] for row in checks),
            'reference_reuse':references,'reference_conditions_unfinished':3,
            'new_reference_integrals':0,'old_reference_integrals_repeated':0,'old_endpoint_integrals_repeated':0,
            'new_scalar_responses':0,'simulation_evaluation_budget_used':0,'raw_response_values_parsed':0,
            'performance_results_parsed':0,'new_statistical_fits':0,'new_recommendations':0,'rng_calls':0,
            'audit_unresolved_count':0,
            'exact_scope':'All saved single-c node interval algebra including signed M/J, quadratic cross terms, H1/H2 candidate maxima, positive-part bounds, switching penalties and stage intersections; all priorities, binary boxes, ancestor intersections, fold/tail accounting, complete-CDF signs, exact midpoint/bracket updates, endpoint identities, frozen per-query summaries, costs, cumulative roots/leaves/splits and source/event binding.',
            'high_precision_scope':'90-digit independent actual directions, Gaussian masses/M/J, bJb, alpha/beta, SF and derivatives/candidate stationary points at every saved node, using 1e-65 numerical containment tolerance. Not a second whole-box outward proof and not new independent reference quadrature.',
            'failure_scope':'This completed-output full audit checks every retained successful or resource-limited query. Aborted numerical runs must retain their failure records and cannot pass this completed-output mode; lifecycle failure behavior is tested separately.',
            'resource_scope':'Real or simulation evaluation budget used is zero. The 120-second and 65536 cumulative-leaf caps are internal deterministic calibration resources; production time, work counts and independent audit time are separate.',
            'elapsed_seconds_total':time.monotonic()-started}


def controller_schema_fixtures():
    initial={'lower_exact':'4','upper_exact':'8','lower_cdf_interval':['9/10','94/100'],
             'upper_cdf_interval':['96/100','99/100'],
             'lower_source':{'kind':'initial_endpoint','endpoint':'lower'},
             'upper_source':{'kind':'initial_endpoint','endpoint':'upper'}}
    initial=normalize_bracket(initial)
    def build(unknown=False):
        bracket=deepcopy(initial);queries=[];states=[]
        for index in range(1 if unknown else 9):
            critical=(F(bracket['lower_exact'])+F(bracket['upper_exact']))/2
            before=index+.1;after=120.01 if unknown else index+.2
            terminal=after+.001 if unknown else after
            bounds=['949/1000','951/1000'] if unknown else ['19/20','97/100']
            summary={'leaf_count':1,'step_count':0,'probability_bounds':[bounds]}
            state={**summary,'geometry':{'rank':1},'critical_values_exact':[str(critical)],'split_trace':[],
                   'query_summary_scope':'Summary frozen at this query termination.','nodes':[{}]}
            decision='undetermined' if unknown else 'at_or_above_target'
            query={'query_id':index,'root_started':True,'root_constructor_returned':True,'initialized':True,
                   'unvalidated_final_summary':None,'failure':None,'status':'undetermined_resource_exit' if unknown else 'decided',
                   'critical_exact':str(critical),'bracket_before':deepcopy(bracket),
                   'cumulative_leaf_count_before_root':index,'cumulative_leaf_count_after_root':index+1,
                   'root_before_seconds':before,'root_after_seconds':after,'atomic_root_seconds':after-before,
                   'initial_summary':deepcopy(summary),'final_summary':deepcopy(summary),'timed_split_trace':[],
                   'decision_trace':[{'after_successful_splits':0,'observed_at_seconds':after,'cdf_interval':bounds,
                                      'decision':decision,'cumulative_leaf_count':index+1,'bracket_before':deepcopy(bracket)}],
                   'decision':decision,'decision_cdf_interval':bounds,'terminal_seconds':terminal,
                   'query_compute_seconds':terminal-before,'cumulative_leaf_count_at_end':index+1}
            if not unknown:
                bracket.update(upper_exact=str(critical),upper_cdf_interval=bounds,upper_source={'kind':'query','query_id':index})
            query['bracket_after']=deepcopy(bracket);queries.append(query);states.append(state)
        compute=120.02 if unknown else 9
        record={'status':'completed','failure':None,'target_probability_exact':'19/20','critical_width_target_exact':'1/100',
                'maximum_successful_bisections':9,'shared_seconds_limit':120,'cumulative_leaf_limit':65536,
                'initial_bracket':deepcopy(initial),'final_bracket':deepcopy(bracket),'query_records':queries,
                'query_count':len(queries),'critical_bracket_width_exact':'4' if unknown else '1/128',
                'critical_precision_met':not unknown,'valid_upper_bound_preserved':True,'successful_bisections':0 if unknown else 9,
                'query_root_attempt_count':len(queries),'initialized_query_count':len(queries),'root_constructor_return_count':len(queries),
                'successful_atomic_split_count':0,'atomic_split_return_count':0,'failed_root_attempt_count':0,'failed_atomic_split_count':0,
                'cumulative_leaf_count':len(queries),'compute_seconds':compute,'deadline_overrun_seconds':max(0,compute-120),
                'stop_reason':'time_budget_exhausted' if unknown else 'critical_precision_met',
                'atomic_operations_finished_after_deadline':([{'query_id':0,'operation':'root_initialization','before_seconds':.1,'after_seconds':120.01}] if unknown else []),
                'new_scalar_responses':0,'new_statistical_fits':0,'new_recommendations':0,'random_generator_calls':0,
                'state_serializations_during_computation':0}
        return record,states
    def fake_partition(state,geometry,critical):
        return {'initial_root_mathematical_record_counts':{},'nodes_checked':1,'leaf_boxes_checked':1,
                'mathematical_record_counts':{}}
    def run(record,states):
        return check_controller(record,states,{'rank':1},initial,.01,
                                _partition_checker=fake_partition,_initial_summary_checker=lambda *args:None)
    normal,states=build();assert run(normal,states)['successful_bisections']==9
    limited,limited_states=build(True);checked=run(limited,limited_states)
    assert checked['critical_precision_met'] is False and checked['final_bracket']==initial
    corruptions=[lambda r:r['query_records'][0]['decision_trace'][0].update(cumulative_leaf_count=2),
                 lambda r:r['query_records'][0].update(terminal_seconds=.3),
                 lambda r:r.update(root_constructor_return_count=10),
                 lambda r:r.update(atomic_split_return_count=1),
                 lambda r:r['query_records'][0]['decision_trace'][0].update(cdf_interval=['94/100','99/100'])]
    for corrupt in corruptions:
        altered=deepcopy(normal);corrupt(altered)
        try:run(altered,states)
        except AssertionError:pass
        else:raise AssertionError('Corrupted lifecycle evidence was accepted')
    return {'synthetic_normal_nine_query_case':1,'synthetic_atomic_root_timeout_case':1,
            'corrupted_trace_terminal_and_return_counts_rejected':len(corruptions),
            'scope':'Only outer lifecycle/schema: mathematical partition checks are replaced with explicit fixtures here. Full audit uses the complete new single-c checks; no real partition or reference integral is generated.'}


def synthetic_fixtures():
    started=time.monotonic()
    assert reliable_sign([F(9,10),F(19,20)])=='undetermined'
    assert reliable_sign([F(19,20),F(19,20)])=='at_or_above'
    assert reliable_sign([F(0),F(949,1000)])=='below'
    before=(F(4),F(8));after,decision=update_bracket(before,F(6),[F(949,1000),F(951,1000)])
    assert decision=='undetermined' and after==before
    # A tail must be part of the upper endpoint used for a below decision.
    assert reliable_sign([F(94,100),F(949,1000)])=='below'
    assert reliable_sign([F(94,100),F(949,1000)+F(2,1000)])=='undetermined'
    bracket=before;root_count=split_count=0
    for j in range(9):
        middle=sum(bracket,F(0))/2;old_width=bracket[1]-bracket[0]
        bracket,decision=update_bracket(bracket,middle,[F(19,20),F(97,100)])
        root_count+=1;split_count+=j
        assert decision=='at_or_above' and bracket[1]-bracket[0]==old_width/2
    assert bracket[1]-bracket[0]==F(1,128)<F(1,100)
    assert root_count+split_count==sum(j+1 for j in range(9))==45
    try:update_bracket((F(4),F(8)),F(5),[F(0),F(1)])
    except AssertionError:pass
    else:raise AssertionError('A non-midpoint query was accepted')
    return {'status':'passed_synthetic_inversion_contract','audit_mode':'fixtures',
            'equality_and_tail_cases':5,'nine_successful_halvings_checked':True,'undetermined_keeps_bracket':True,
            'non_midpoint_rejected':True,'cumulative_root_plus_split_example':45,
            'controller_schema_fixtures':controller_schema_fixtures(),
            'formal_integrals_executed':0,'old_reference_integrals_repeated':0,'new_reference_integrals':0,
            'raw_response_values_parsed':0,'new_scalar_responses':0,'rng_calls':0,'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['fixtures','full'],required=True)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    if args.mode=='full' and args.source is None:parser.error('--source required in full mode')
    if args.source is not None and args.output.resolve().is_relative_to(args.source.resolve()):parser.error('Audit output must be outside the read-only source directory')
    record=synthetic_fixtures() if args.mode=='fixtures' else full_audit(args.source)
    record.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),audit_source_sha256=sha(__file__),pure_helper_sha256=HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(record,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__':main()
