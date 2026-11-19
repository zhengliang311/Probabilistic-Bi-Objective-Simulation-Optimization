"""Independent single-query common-quantile inversion audit.

Only frozen independent leaf mathematics is reused.  All tree, query, bracket
and budget contracts are specific to a single critical value; no old five-c
full audit or reference quadrature is executed.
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
HELPER=ROOT/'reviews/audit_moment_switch_quantile.py'
HELPER_SHA='fc26b918790befabf4619e65b21acb95386cf332c8e99e3f4d491ca32c73b48d'
TARGET=F(19,20)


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
            'formal_integrals_executed':0,'old_reference_integrals_repeated':0,'new_reference_integrals':0,
            'raw_response_values_parsed':0,'new_scalar_responses':0,'rng_calls':0,'elapsed_seconds':time.monotonic()-started}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['fixtures'],required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    record=synthetic_fixtures();record.update(checked_at_utc=datetime.now(timezone.utc).isoformat(),audit_source_sha256=sha(__file__),pure_helper_sha256=HELPER_SHA)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(record,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(record,ensure_ascii=False))


if __name__=='__main__':main()
