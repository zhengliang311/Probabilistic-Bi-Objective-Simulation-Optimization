"""Independent raw-record, WLS, critical-value and decision audit of the baseline."""
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import re

import mpmath as mp
import numpy as np

from audit_location_scale_outputs import mp_fraction, vertical_strip_hv


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    parameters=protocol['public_parameters']
    means=tuple(map(F,parameters['means']))
    scales=tuple(map(F,parameters['standard_deviations']))
    objectives=tuple(tuple(map(F,row)) for row in parameters['objectives'])
    domain=tuple(map(F,parameters['theta_bounds']+parameters['variance_multiplier_bounds']))
    threshold,alpha=F(parameters['threshold']),F(parameters['alpha'])
    critical=protocol['critical_value_checks']
    critical_margins={}
    for degrees in (11,23):
        record=critical[str(degrees)]
        student=mp_fraction(record['student_upper_critical'])
        chi=mp_fraction(record['chi_square_lower_critical'])
        p=1-mp.betainc(mp.mpf(degrees)/2,mp.mpf('.5'),0,degrees/(degrees+student*student),regularized=True)/2
        q=mp.gammainc(mp.mpf(degrees)/2,0,chi/2,regularized=True)
        assert mp.mpf(record['student_cdf_interval'][0])<=p<=mp.mpf(record['student_cdf_interval'][1])
        assert mp.mpf(record['chi_square_cdf_interval'][0])<=q<=mp.mpf(record['chi_square_cdf_interval'][1])
        assert F(record['student_cdf_interval'][0])>=F(79,80)
        assert F(record['chi_square_cdf_interval'][1])<=F(1,80)
        critical_margins[str(degrees)]={'student_CDF_above_target':float(p-mp.mpf(79)/80),
                                      'chi_CDF_below_target':float(mp.mpf(1)/80-q)}
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest()==digest
    originals,original_results={},{ }
    for source in protocol['sources']:
        path=Path(source['path'])
        assert hashlib.sha256((path/'protocol.json').read_bytes()).hexdigest()==source['protocol_sha256']
        assert hashlib.sha256((path/'execution_events.jsonl').read_bytes()).hexdigest()==source['events_sha256']
        for line in (path/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
            event=json.loads(line)
            if event['state']=='inference_updated':
                identity=(event['run_id'],event['iteration'])
                assert identity not in originals
                originals[identity]=event
        for row in json.loads((path/'run_results.json').read_text(encoding='utf8')):
            original_results[row['run_id'],row['budget']]=row
    catalog=[((),F(0))]+[(keys,vertical_strip_hv(objectives,keys)) for size in range(1,parameters['capacity']+1)
                         for keys in combinations(range(len(means)),size)]
    runs,frozen={},{}
    processed=0
    final_marker=False
    maximum_mean_limit_gap=mp.mpf(0)
    maximum_probability_gap=mp.mpf(0)
    for line in (directory/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line)
        kind=event['state']
        if kind=='all_replay_recommendations_frozen':
            assert event['snapshots']==len(frozen)==64 and event['new_trajectory_calls']==0
            final_marker=True
            continue
        assert not final_marker
        name=event['run_id']
        if kind=='fixed_order_declared':
            assert name not in runs and event['new_trajectory_calls']==0
            assert event['critical_values']==critical
            match=re.fullmatch(r'world(\d+)_(.+)_seed(\d+)',name)
            policy,seed=match[2],int(match[3])
            if policy=='uniform_without_replacement':
                order=tuple(int(k) for k in np.random.default_rng(np.random.SeedSequence([680217,seed])).permutation(len(means)))
            else:
                assert policy=='known_precision_order'
                order=tuple(sorted(range(len(means)),key=lambda k:(scales[k]**2,k)))
            assert event['sampling_order']==list(order[:24])
            runs[name]={'order':order,'records':[],'states':{}}
        elif kind=='fixed_order_replay_updated':
            run=runs[name]
            index=event['iteration']
            original=originals[name,index]
            assert event['new_trajectory_calls']==0 and index==len(run['records'])+1
            assert event['key']==run['order'][index-1]==original['key']
            assert event['response']==original['response']
            key=event['key']
            exact=F.from_float(float.fromhex(event['response']['returned_response_hex']))
            midpoint,radius=F(event['response']['midpoint']),F(event['response']['radius'])
            assert exact==F(event['response']['returned_response_exact']) and abs(exact-midpoint)<=radius
            run['records'].append((key,midpoint-means[key],radius))
            processed+=1
            state=event['inference_state']
            if index not in (12,24):
                assert state['status']=='not_a_predeclared_inference_time'
                continue
            records=run['records']
            weights=[1/scales[k]**2 for k,_,_ in records]
            precision=sum(weights,F(0))
            mean=sum(w*r for w,(_,r,_) in zip(weights,records))/precision
            mean_upper=mean+sum(w*eps for w,(_,_,eps) in zip(weights,records))/precision
            sse=sum(w*(r-mean)**2 for w,(_,r,_) in zip(weights,records))
            sse_upper=sse+sum(w*(2*abs(r-mean)*eps+eps**2) for w,(_,r,eps) in zip(weights,records))
            expected=(precision,mean,mean_upper,sse,sse_upper)
            fields=('weighted_precision','weighted_midpoint_mean','response_interval_mean_upper',
                    'midpoint_residual_sum_squares','response_interval_residual_sum_squares_upper')
            assert tuple(F(state[field]) for field in fields)==expected
            critical_values=critical[str(index-1)]
            assert state['critical_values']==critical_values
            student=F(critical_values['student_upper_critical'])
            chi=F(critical_values['chi_square_lower_critical'])
            theta_upper=F(state['theta_upper'])
            variance_upper=F(state['variance_multiplier_upper'])
            assert variance_upper==min(domain[3],sse_upper/chi)
            # Independent exact square certificate for the final upper endpoint.
            if theta_upper<domain[1]:
                difference=(theta_upper-mean_upper)/student
                assert difference>=0 and difference*difference>=sse_upper/((index-1)*precision)
            reference=min(mp_fraction(domain[1]),mp_fraction(mean_upper)+mp_fraction(student)*mp.sqrt(mp_fraction(sse_upper/((index-1)*precision))))
            gap=mp_fraction(theta_upper)-reference
            assert gap>=0 and gap<mp.mpf('1e-70')
            maximum_mean_limit_gap=max(maximum_mean_limit_gap,gap)
            empty=theta_upper<domain[0] or variance_upper<domain[2]
            assert (state['outer_rectangle'] is None)==empty
            if not empty:
                rectangle=state['outer_rectangle']
                assert list(map(F,rectangle['theta_bounds']))==[domain[0],theta_upper]
                assert list(map(F,rectangle['variance_multiplier_bounds']))==[domain[2],variance_upper]
            run['states'][index]=state
        elif kind=='recommendation_frozen':
            path=directory/event['relative_path']
            assert hashlib.sha256(path.read_bytes()).hexdigest()==event['sha256']
            record=json.loads(path.read_text(encoding='utf8'))
            index=event['budget']
            state=runs[name]['states'][index]
            assert record['terminal_state']==state
            recommendation=record['recommendation']
            bounds=tuple(map(F,recommendation['lower_probabilities']))
            for key,bound in enumerate(bounds):
                if state['outer_rectangle'] is None:
                    assert bound==0
                    continue
                margin=threshold-means[key]-F(state['theta_upper'])
                variance=F(state['variance_multiplier_upper']) if margin>=0 else domain[2]
                z=mp_fraction(margin)/(mp_fraction(scales[key])*mp.sqrt(mp_fraction(variance)))
                reference=mp.erfc(-z/mp.sqrt(2))/2
                gap=reference-mp_fraction(bound)
                assert gap>=0
                maximum_probability_gap=max(maximum_probability_gap,gap)
                if abs(z)<10:
                    assert gap<mp.mpf('1e-43')
            candidates=tuple(k for k,bound in enumerate(bounds) if bound>=1-alpha)
            assert list(candidates)==recommendation['candidate_keys']
            winner,value=(),F(0)
            for keys,hv in catalog:
                if all(key in candidates for key in keys) and hv>value:
                    winner,value=keys,hv
            assert list(winner)==recommendation['keys'] and value==F(recommendation['exact_hypervolume'])
            frozen[name,index]=record
        else:
            raise AssertionError('Unexpected baseline event or new simulator invocation')
    assert final_marker
    rows=json.loads((directory/'run_results.json').read_text(encoding='utf8'))
    excluded_runs=set()
    unsafe=0
    abstentions=0
    for row in rows:
        identity=(row['run_id'],row['budget'])
        record=frozen[identity]
        original=original_results[identity]
        assert record['recommendation']==row['baseline_recommendation']
        assert row['original_recommendation']==original['recommendation']
        copied=directory/'original_recommendations'/f'{identity[0]}_n{identity[1]}.json'
        assert hashlib.sha256(copied.read_bytes()).hexdigest()==row['original_recommendation_sha256']==original['recommendation_sha256']
        theta,variance=F(row['theta']),F(row['variance_multiplier'])
        probabilities=[mp.erfc(-mp_fraction(threshold-mean-theta)/(mp_fraction(sd)*mp.sqrt(2*mp_fraction(variance))))/2
                       for mean,sd in zip(means,scales)]
        feasible=tuple(key for key,p in enumerate(probabilities) if p>=mp_fraction(1-alpha))
        keys=row['baseline_recommendation']['keys']
        value=vertical_strip_hv(objectives,tuple(key for key in keys if key in feasible))
        assert value==F(row['baseline_feasible_hypervolume_exact'])
        assert float(F(row['oracle_hypervolume_exact'])-value)==row['baseline_regret']
        erroneous=any(key not in feasible for key in keys)
        assert erroneous==row['baseline_unsafe_terminal']
        unsafe+=int(erroneous)
        abstentions+=int(not keys)
        rectangle=row['baseline_terminal_state']['outer_rectangle']
        excluded=rectangle is None or not(F(rectangle['theta_bounds'][0])<=theta<=F(rectangle['theta_bounds'][1])
                     and F(rectangle['variance_multiplier_bounds'][0])<=variance<=F(rectangle['variance_multiplier_bounds'][1]))
        assert excluded==row['baseline_parameter_rectangle_excludes_truth']
        if excluded:
            excluded_runs.add(row['run_id'])
        excess=max(mp_fraction(bound)-p for bound,p in zip(row['baseline_recommendation']['lower_probabilities'],probabilities))
        assert (excess>mp.mpf('1e-12'))==row['baseline_probability_bound_failure_with_1e_12_tolerance']
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    assert summary['replayed_existing_responses']==processed==len(originals)
    assert summary['new_online_trajectory_calls']==summary['new_independent_evaluation_calls']==0
    assert summary['baseline_abstention_count']==abstentions and summary['baseline_unsafe_terminal_count']==unsafe
    assert summary['runs_with_parameter_rectangle_exclusion_at_either_fixed_look']==len(excluded_runs)
    return {'runs':len(runs),'fixed_look_rows':len(rows),'replayed_original_responses':processed,
            'all_sampling_orders_independently_reconstructed':True,'all_original_response_intervals_unchanged':True,
            'all_WLS_statistics_and_rounding_corrections_exact':True,
            'all_uncapped_location_upper_limits_pass_exact_square_certificate':True,
            'critical_value_CDF_margins':critical_margins,
            'maximum_location_limit_rounding_gap':float(maximum_mean_limit_gap),
            'maximum_probability_lower_bound_numeric_gap':float(maximum_probability_gap),
            'all_original_recommendations_preserved_and_baseline_decisions_checked':True,
            'baseline_abstentions':abstentions,'baseline_unsafe_terminal':unsafe,
            'runs_with_truth_rectangle_exclusion':sorted(excluded_runs),
            'production_inference_imported':False,'new_simulator_calls':0}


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
