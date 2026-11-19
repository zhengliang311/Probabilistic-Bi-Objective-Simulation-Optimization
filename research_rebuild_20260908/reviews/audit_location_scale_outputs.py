"""Independent output reconstruction; imports neither production core nor numeric backend.

Exact rational arithmetic certifies discarded-box lower bounds and geometry.
mpmath comparisons diagnose values, but are not a replacement for the proof.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import math
import re

import mpmath as mp
import numpy as np


def box_tuple(record):
    return tuple(map(F,record['theta_bounds']+record['variance_multiplier_bounds']))


def mp_fraction(value):
    value=F(value)
    return mp.mpf(value.numerator)/value.denominator


def rational_log_bounds(value, degree=12):
    z=(value-1)/(value+1)
    total=2*sum((z**(2*k+1)/F(2*k+1) for k in range(degree+1)),F(0))
    tail=2*abs(z)**(2*degree+3)/(F(2*degree+3)*(1-z*z))
    return total-tail,total+tail


def profile_parameters(box,stats):
    n,t0,t1,t2,q,error=stats
    theta=min(box[1],max(box[0],t1/t0))
    residual=t2-2*theta*t1+theta*theta*t0
    assert residual>=0
    variance=min(box[3],max(box[2],residual/n))
    return theta,residual,variance


def certify_discard(box,stats,reported):
    n,t0,t1,t2,q,error=stats
    theta,residual,variance=profile_parameters(box,stats)
    diagnostic=F(n,2)*mp.log(mp_fraction(variance))+mp_fraction(residual/(2*variance)-q-error)
    assert mp_fraction(reported)<=diagnostic
    assert reported>3
    for degree in (12,24,48,96,192):
        log_lower,_=rational_log_bounds(variance,degree)
        lower=F(n,2)*log_lower+residual/(2*variance)-q-error
        if lower>3:
            return lower-3,degree
    raise AssertionError('Independent rational log series cannot certify a recorded deletion')


def verify_split(parent,children):
    assert len(children)==2
    first,second=sorted(children)
    horizontal=(first[2:]==second[2:]==parent[2:] and first[0]==parent[0]
                and first[1]==second[0] and second[1]==parent[1] and first[0]<first[1]<second[1])
    vertical=(first[:2]==second[:2]==parent[:2] and first[2]==parent[2]
              and first[3]==second[2] and second[3]==parent[3] and first[2]<first[3]<second[3])
    assert horizontal or vertical


def vertical_strip_hv(objectives,keys):
    if not keys:
        return F(0)
    cuts=sorted(set([objectives[k][0] for k in keys]+[F(1)]))
    return sum(((right-left)*(1-min(objectives[k][1] for k in keys if objectives[k][0]<=left))
                for left,right in zip(cuts,cuts[1:])),F(0))


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    problem=protocol['public_problem']
    means=tuple(map(F,problem['means']))
    scales=tuple(map(F,problem['standard_deviations']))
    objectives=tuple(tuple(map(F,row)) for row in problem['objectives'])
    domain=tuple(map(F,problem['theta_bounds']+problem['variance_multiplier_bounds']))
    threshold,alpha=F(problem['threshold']),F(problem['alpha'])
    resolution=F(protocol['quantization_resolution'])
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest()==digest
    catalog=[((),F(0))]+[(keys,vertical_strip_hv(objectives,keys)) for size in range(1,problem['capacity']+1)
                         for keys in combinations(range(len(means)),size)]
    portfolio_cache={}

    def best_portfolios(candidates):
        candidates=tuple(candidates)
        if candidates not in portfolio_cache:
            allowed=set(candidates)
            winner,value=(),F(0)
            all_winners=[()]
            for keys,hv in catalog:
                if not set(keys)<=allowed:
                    continue
                if hv>value:
                    winner,value,all_winners=keys,hv,[keys]
                elif hv==value and keys not in all_winners:
                    all_winners.append(keys)
            portfolio_cache[candidates]=(winner,value,sorted(all_winners))
        return portfolio_cache[candidates]

    runs,frozen={},{}
    counts={'online_reserved':0,'online_completed':0,'inference_updated':0,'recommendation_frozen':0}
    operations=Counter()
    unique_scenarios=set()
    minimum_discard_margin=None
    largest_log_degree=0
    maximum_cdf_enclosure_gap=mp.mpf(0)
    for line in (directory/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line)
        name=event['run_id']
        if name not in runs:
            match=re.fullmatch(r'world(\d+)_(.+)_seed(\d+)',name)
            world,policy,seed=int(match[1]),match[2],int(match[3])
            theta,variance=map(F,protocol['worlds'][world])
            runs[name]={'world':world,'policy':policy,'seed':seed,'theta':theta,'variance':variance,
                        'stats':(0,F(0),F(0),F(0),F(0),F(0)),'history':[],
                        'cover':Counter({domain:1}),'pending':None,'reserved':set(),'response':None}
        run=runs[name]
        kind=event['state']
        if kind in counts:
            counts[kind]+=1
        if kind=='online_reserved':
            key=event['key']
            assert run['pending'] is None and key not in run['reserved']
            n,t0,t1,*_=run['stats']
            predictor=t1/t0 if n else F(0)
            prediction=event['pre_response_prediction']
            assert F(prediction['prediction_location'])==predictor
            assert F(prediction['prediction_variance_multiplier'])==1
            assert F(prediction['known_offset'])==means[key] and F(prediction['known_relative_sd'])==scales[key]
            run['reserved'].add(key)
            run['pending']=(key,predictor)
        elif kind=='online_completed':
            key,predictor=run['pending']
            assert key==event['key']
            raw=float.fromhex(event['returned_response_hex'])
            exact=F.from_float(raw)
            assert exact==F(event['returned_response_exact'])
            midpoint,radius=F(event['midpoint']),F(event['radius'])
            assert midpoint==round(exact/resolution)*resolution and radius==resolution/2
            assert abs(exact-midpoint)<=radius
            # Replay only the documented approximate RNG computation, without a simulator call.
            rng=np.random.default_rng(np.random.SeedSequence([731093,run['world']*10000+run['seed'],key]))
            recreated=(float(means[key]+run['theta'])+math.sqrt(float(run['variance']))*float(scales[key])
                       *float(rng.standard_normal()))
            assert recreated.hex()==event['returned_response_hex']
            run['response']=event
            unique_scenarios.add((run['world'],run['seed'],key))
        elif kind=='inference_updated':
            key,predictor=run['pending']
            assert key==event['key']
            assert all(value==run['response'][field] for field,value in event['response'].items())
            center=F(event['response']['midpoint'])-means[key]
            radius=F(event['response']['radius'])
            s2=scales[key]**2
            n,t0,t1,t2,q,error=run['stats']
            error+=radius*(max(abs(center-domain[0]),abs(center-domain[1]))/domain[2]+abs(center-predictor))/s2
            error+=radius**2*max(abs(1/domain[2]-1),abs(1/domain[3]-1))/(2*s2)
            stats=(n+1,t0+1/s2,t1+center/s2,t2+center*center/s2,q+(center-predictor)**2/(2*s2),error)
            run['stats']=stats
            reported=event['inference_state']
            assert tuple([reported['statistics']['count']]+[F(reported['statistics'][field]) for field in
                ('precision','weighted_location','weighted_square','predictive_square_loss','rounding_error_bound')])==stats
            run['history'].append({'stats':stats,'event':event})
            for operation in reported['last_cover_operations']:
                kind_of_operation=operation['operation']
                operations[kind_of_operation]+=1
                if kind_of_operation=='split':
                    parent=box_tuple(operation['parent'])
                    children=tuple(box_tuple(child) for child in operation['children'])
                    assert run['cover'][parent]==1
                    del run['cover'][parent]
                    verify_split(parent,children)
                    run['cover'].update(children)
                elif kind_of_operation=='discard':
                    box=box_tuple(operation['box'])
                    assert run['cover'][box]==1
                    index=operation['historical_time_index']
                    assert 1<=index<=len(run['history'])
                    margin,degree=certify_discard(box,run['history'][index-1]['stats'],F(operation['lower_bound']))
                    minimum_discard_margin=margin if minimum_discard_margin is None else min(minimum_discard_margin,margin)
                    largest_log_degree=max(largest_log_degree,degree)
                    del run['cover'][box]
                else:
                    raise AssertionError('Unknown cover operation')
            assert Counter(box_tuple(box) for box in reported['outer_boxes'])==run['cover']
            assert len(run['cover'])<=protocol['learner_parameters']['max_boxes']
            assert reported['last_update_work']['profile_evaluations']<=protocol['learner_parameters']['max_profile_evaluations']
            recommendation=event['recommendation']
            bounds=tuple(map(F,recommendation['lower_probabilities']))
            for key,bound in enumerate(bounds):
                if not run['cover']:
                    assert bound==0
                    continue
                # Independently minimize standardized margin, without the signed-square shortcut.
                z=min(mp_fraction(threshold-means[key]-box[1])/
                      (mp.sqrt(mp_fraction(box[3] if threshold-means[key]-box[1]>=0 else box[2]))*mp_fraction(scales[key]))
                      for box in run['cover'])
                reference=mp.erfc(-z/mp.sqrt(2))/2
                gap=reference-mp_fraction(bound)
                assert gap>=0
                maximum_cdf_enclosure_gap=max(maximum_cdf_enclosure_gap,gap)
                if abs(z)<10:
                    assert gap<mp.mpf('1e-43')
            candidates=tuple(key for key,bound in enumerate(bounds) if bound>=1-alpha)
            assert list(candidates)==recommendation['candidate_keys']
            winner,value,_=best_portfolios(candidates)
            assert list(winner)==recommendation['keys'] and value==F(recommendation['exact_hypervolume'])
            run['pending']=None
        elif kind=='recommendation_frozen':
            path=directory/event['relative_path']
            assert hashlib.sha256(path.read_bytes()).hexdigest()==event['sha256']
            item=json.loads(path.read_text(encoding='utf8'))
            assert item['recommendation']==run['history'][event['budget']-1]['event']['recommendation']
            frozen[name,event['budget']]=item
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    rows=json.loads((directory/'run_results.json').read_text(encoding='utf8'))
    maximum_truth_error=mp.mpf(0)
    for row in rows:
        run=runs[row['run_id']]
        assert run['pending'] is None
        history=run['history'][:row['budget']]
        probabilities=[mp.erfc(-mp_fraction(threshold-mean-run['theta'])/
                       (mp.sqrt(2*mp_fraction(run['variance']))*mp_fraction(sd)))/2 for mean,sd in zip(means,scales)]
        maximum_truth_error=max(maximum_truth_error,max(abs(probability-mp.mpf(str(recorded)))
                              for probability,recorded in zip(probabilities,row['true_probabilities'])))
        feasible=tuple(key for key,p in enumerate(probabilities) if p>=mp_fraction(1-alpha))
        assert list(feasible)==row['true_feasible_keys']
        _,oracle,all_oracles=best_portfolios(feasible)
        assert [list(keys) for keys in all_oracles]==row['all_oracle_portfolios']
        assert oracle==F(row['oracle_hypervolume_exact'])
        selected=tuple(row['recommendation']['keys'])
        assert row['recommendation']==frozen[row['run_id'],row['budget']]['recommendation']
        feasible_hv=vertical_strip_hv(objectives,tuple(key for key in selected if key in feasible))
        assert feasible_hv==F(row['feasible_hypervolume_exact'])
        assert float(oracle-feasible_hv)==row['regret']
        assert any(key not in feasible for key in selected)==row['unsafe_terminal']
        assert any(key not in feasible for record in history for key in record['event']['recommendation']['keys'])==row['unsafe_anytime']
        excluded=any(not any(box[0]<=run['theta']<=box[1] and box[2]<=run['variance']<=box[3]
                            for box in map(box_tuple,record['event']['inference_state']['outer_boxes'])) for record in history)
        assert excluded==row['true_parameter_excluded_anytime']
        max_excess=max(mp_fraction(bound)-probabilities[key] for record in history
                       for key,bound in enumerate(record['event']['recommendation']['lower_probabilities']))
        assert (max_excess>mp.mpf('1e-12'))==row['probability_band_failure_with_1e_12_diagnostic_tolerance']
        assert row['terminal_candidate_count']==len(row['recommendation']['candidate_keys'])
        assert row['initial_candidate_count']==len(frozen[row['run_id'],row['budget']]['initial']['recommendation']['candidate_keys'])
    assert summary['counts']['online_reserved']==counts['online_reserved']==counts['online_completed']==counts['inference_updated']
    assert summary['counts']['online_completed']==counts['online_completed']
    assert summary['unique_generated_online_scenarios']==len(unique_scenarios)
    assert summary['counts']['independent_evaluation_calls']==0
    assert summary['nested_terminal_rows']==len(rows)==counts['recommendation_frozen']
    return {'runs':len(runs),'nested_terminal_rows':len(rows),'event_counts':counts,
            'unique_scenarios':len(unique_scenarios),'cover_operations':dict(operations),
            'all_raw_responses_and_predictors_reconstructed':True,'all_sufficient_statistics_exact':True,
            'all_box_partition_changes_exact':True,'all_discarded_boxes_certified_by_independent_rational_log_series':True,
            'maximum_independent_log_series_degree':largest_log_degree,
            'minimum_independent_discard_margin_above_3':float(minimum_discard_margin) if minimum_discard_margin is not None else None,
            'all_probability_bounds_candidates_portfolios_and_costs_checked':True,
            'maximum_probability_numeric_gap':float(maximum_cdf_enclosure_gap),
            'maximum_float_truth_probability_difference':float(maximum_truth_error),
            'production_inference_imported':False,'new_simulator_calls':0,
            'rng_replay_role':'diagnostic reconstruction of recorded machine responses, no new evidence'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with mp.workdps(160):
        result=json.dumps(audit(args.directory),indent=2)
    if args.output:
        args.output.write_text(result+'\n',encoding='utf8')
    print(result)
