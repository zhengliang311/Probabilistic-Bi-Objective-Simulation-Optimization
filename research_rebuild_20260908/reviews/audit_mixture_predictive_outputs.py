"""Independent raw-record audit of the public Gaussian predictive mixture.

No production inference, numeric, or simulator module is imported. Exact rational
statistics and geometry are reconstructed. Scalar exp/log bounds are obtained
directly from the documented Decimal backend, independently of Interval;
160-digit mpmath is a diagnostic cross-check, not the basis of certification.
"""
from collections import Counter
from decimal import Context, Decimal, ROUND_FLOOR, ROUND_CEILING, ROUND_HALF_EVEN
from fractions import Fraction as F
from functools import lru_cache
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import re

import mpmath as mp

from audit_location_scale_outputs import (box_tuple, mp_fraction, rational_log_bounds,
                                          verify_split, vertical_strip_hv)


DOWN=Context(prec=80,rounding=ROUND_FLOOR)
UP=Context(prec=80,rounding=ROUND_CEILING)
NEAR=Context(prec=80,rounding=ROUND_HALF_EVEN)


def decimal_endpoints(value):
    value=F(value)
    a,b=Decimal(value.numerator),Decimal(value.denominator)
    return DOWN.divide(a,b),UP.divide(a,b)


@lru_cache(maxsize=10000)
def log_bounds(value):
    assert value>0
    lower,upper=decimal_endpoints(value)
    return (F(0) if lower==1 else F(NEAR.next_minus(NEAR.ln(lower))),
            F(0) if upper==1 else F(NEAR.next_plus(NEAR.ln(upper))))


def exp_bounds(value):
    lower,upper=decimal_endpoints(value)
    return (F(1) if lower==0 else max(F(0),F(NEAR.next_minus(NEAR.exp(lower)))),
            F(1) if upper==0 else F(NEAR.next_plus(NEAR.exp(upper))))


def exact_masses_and_weights(nodes,losses,count):
    scores=[-F(count,2)*sum(log_bounds(v),F(0))/2-loss
            for (_,v),loss in zip(nodes,losses)]
    maximum=max(scores)
    masses=[]
    for score in scores:
        relative=score-maximum
        if relative==0:
            mass=2**48
        elif relative < -64:
            mass=0
        else:
            low,high=exp_bounds(relative)
            mass=((low+high)*F(2**48,2)).__floor__()
        masses.append(mass)
    total=sum(masses)
    assert total>=2**48 and all(value>=0 for value in masses)
    weights=tuple(F(value,total) for value in masses)
    assert sum(weights,F(0))==1
    return tuple(masses),weights


def independent_log_h(nodes,weights,center,radius,scale_squared):
    """Tighter exact endpoint sums of the same proved componentwise bounds."""
    def one_side(maximum_distance):
        terms=[]
        for (theta,variance),weight in zip(nodes,weights):
            if not weight:
                continue
            wp,wm=log_bounds(weight),log_bounds(variance)
            distance=abs(center-theta)+radius if maximum_distance else max(F(0),abs(center-theta)-radius)
            quadratic=distance*distance/(2*variance*scale_squared)
            terms.append((wp[0]-wm[1]/2-quadratic,wp[1]-wm[0]/2-quadratic))
        shift=max(low for low,_ in terms)
        exponent_bounds=[]
        for low,high in terms:
            if high-shift < -64:
                exponent_bounds.append((F(0),exp_bounds(F(-64))[1]))
            else:
                exponent_bounds.append((exp_bounds(low-shift)[0],exp_bounds(high-shift)[1]))
        lower_sum=sum((value[0] for value in exponent_bounds),F(0))
        upper_sum=sum((value[1] for value in exponent_bounds),F(0))
        assert lower_sum>=1
        return shift+log_bounds(lower_sum)[0],shift+log_bounds(upper_sum)[1]
    lower=one_side(True)[0]
    upper=one_side(False)[1]
    assert lower<=upper
    return lower,upper


def direct_log_h(nodes,weights,center,scale_squared):
    value=sum(mp_fraction(weight)/mp.sqrt(mp_fraction(variance))*
              mp.exp(-mp_fraction((center-theta)**2/(2*variance*scale_squared)))
              for (theta,variance),weight in zip(nodes,weights))
    return mp.log(value)


def witness_interval(nodes,weights,center,radius,scale_squared,theta,variance,h_bounds):
    distance=abs(center-theta)
    lower=log_bounds(variance)[0]/2+max(F(0),distance-radius)**2/(2*variance*scale_squared)+h_bounds[0]
    upper=log_bounds(variance)[1]/2+(distance+radius)**2/(2*variance*scale_squared)+h_bounds[1]
    return lower,upper


def witness_classification(prefixes):
    log20=log_bounds(F(20))
    if all(upper<=log20[0] for lower,upper in prefixes):
        return 'proved_retained_in_original_log20_set'
    if any(lower>3 for lower,upper in prefixes):
        return 'proved_excluded_at_conservative_cutoff_3'
    return 'undetermined_by_these_sufficient_bounds'


def verify_factor(record,nodes,weights,center,radius,s2):
    assert tuple(map(F,record['weights_used']))==weights
    for side,distance_sign in (('component_minima_sum',1),('component_maxima_sum',-1)):
        stored=record[side]
        expected=[]
        for index,((theta,variance),weight) in enumerate(zip(nodes,weights)):
            if not weight:
                continue
            distance=abs(center-theta)+radius if distance_sign==1 else max(F(0),abs(center-theta)-radius)
            quadratic=distance**2/(2*variance*s2)
            wl,wu=log_bounds(weight)
            vl,vu=log_bounds(variance)
            expected.append((index,wl-vu/2-quadratic,wu-vl/2-quadratic))
        shift=max(low for _,low,_ in expected)
        assert F(stored['exact_shift'])==shift
        assert len(stored['node_log_intervals'])==len(expected)
        lower_sum,upper_sum=Decimal(0),Decimal(0)
        for (index,low,high),detail in zip(expected,stored['node_log_intervals']):
            assert (detail['node_index'],F(detail['log_component_lower']),F(detail['log_component_upper']))==(index,low,high)
            small=high-shift < -64
            assert detail['small_term_bound_used']==small
            if small:
                contribution=(F(0),exp_bounds(F(-64))[1])
            else:
                contribution=(exp_bounds(low-shift)[0],exp_bounds(high-shift)[1])
            lower_sum=DOWN.add(lower_sum,decimal_endpoints(contribution[0])[0])
            upper_sum=UP.add(upper_sum,decimal_endpoints(contribution[1])[1])
        assert lower_sum>=1
        assert tuple(map(F,stored['scaled_sum_interval']))==(F(lower_sum),F(upper_sum))
        expected_log=(shift+log_bounds(F(lower_sum))[0],shift+log_bounds(F(upper_sum))[1])
        assert tuple(map(F,stored['log_sum_interval']))==expected_log
    lower=F(record['component_minima_sum']['log_sum_interval'][0])
    upper=F(record['component_maxima_sum']['log_sum_interval'][1])
    assert tuple(map(F,record['log_h_response_interval']))==(lower,upper)
    independent=independent_log_h(nodes,weights,center,radius,s2)
    assert lower<=independent[0]<=independent[1]<=upper
    return lower,upper


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    parameters=protocol['learner_parameters']
    means=tuple(map(F,parameters['means']))
    scales=tuple(map(F,parameters['standard_deviations']))
    objectives=tuple(tuple(map(F,row)) for row in parameters['objectives'])
    domain=tuple(map(F,parameters['theta_bounds']+parameters['variance_multiplier_bounds']))
    threshold,alpha=F(parameters['threshold']),F(parameters['alpha'])
    nodes=tuple((domain[0]+F(i,4)*(domain[1]-domain[0]),domain[2]+F(j,2)*(domain[3]-domain[2]))
                for i in range(5) for j in range(3))
    assert nodes==tuple((F(node['theta']),F(node['variance_multiplier'])) for node in protocol['initial_state']['prediction_nodes'])
    for name,digest in protocol['source_hashes'].items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest()==digest
    assert hashlib.sha256((directory/'study_specification.md').read_bytes()).hexdigest()==protocol['study_specification_sha256']
    originals,original_results={},{}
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
        # Audit-only post hoc truth access: it never feeds the reconstructed learner.
        for row in json.loads((path/'run_results.json').read_text(encoding='utf8')):
            original_results[row['run_id'],row['budget']]=row
    catalog=[((),F(0))]+[(keys,vertical_strip_hv(objectives,keys)) for size in range(1,parameters['capacity']+1)
                         for keys in combinations(range(len(means)),size)]
    @lru_cache(maxsize=None)
    def best_portfolio(candidates):
        allowed=set(candidates)
        winner,value=(),F(0)
        for keys,hv in catalog:
            if hv>value and set(keys)<=allowed:
                winner,value=keys,hv
        return winner,value
    runs,frozen={},{}
    counts=Counter()
    operations=Counter()
    minimum_discard_margin=None
    maximum_log_degree=0
    maximum_probability_gap=mp.mpf(0)
    maximum_logh_width=F(0)
    all_frozen=False
    witness_theta,witness_variance=domain[1],domain[3]
    diagnostics=[]
    for line in (directory/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event=json.loads(line)
        kind=event['state']
        counts[kind]+=1
        if kind=='all_replay_recommendations_frozen':
            assert event['snapshots']==len(frozen) and event['new_trajectory_calls']==0
            assert event['replayed_existing_responses']==counts['inference_updated']
            all_frozen=True
            continue
        if kind=='baseline_evaluation_read':
            assert all_frozen
            assert hashlib.sha256((Path(event['path'])/'run_results.json').read_bytes()).hexdigest()==event['results_sha256']
            continue
        assert not all_frozen
        name=event['run_id']
        if name not in runs:
            initial=json.loads((directory/'initial_states'/f'{name}.json').read_text(encoding='utf8'))
            assert tuple(map(F,initial['state']['next_prediction_weights']))==(F(1,15),)*15
            assert tuple(map(box_tuple,initial['state']['outer_boxes']))==(domain,)
            assert initial['recommendation']['candidate_keys']==initial['recommendation']['keys']==[]
            runs[name]={'n':0,'t0':F(0),'t1':F(0),'t2':F(0),'hlo':F(0),'hup':F(0),'error':F(0),
                        'losses':[F(0)]*15,'cover':Counter({domain:1}),'history':[],
                        'weights':(F(1,15),)*15,'masses':(2**48,)*15,'pending':None,'reserved':set(),
                        'witness_new':(F(0),F(0)),'witness_old':(F(0),F(0)),
                        'delta':(F(0),F(0)),'delta_midpoint':mp.mpf(0)}
        run=runs[name]
        if kind=='replay_prepared':
            key=event['key']
            assert event['new_trajectory_calls']==0 and run['pending'] is None and key not in run['reserved']
            assert event['iteration']==run['n']+1
            prediction=event['pre_response_prediction']
            assert prediction['key']==key and F(prediction['known_offset'])==means[key] and F(prediction['known_relative_sd'])==scales[key]
            assert tuple((F(row['theta']),F(row['variance_multiplier'])) for row in prediction['prediction_nodes'])==nodes
            assert tuple(map(F,prediction['prediction_weights']))==run['weights']
            assert tuple(prediction['prediction_integer_masses'])==run['masses']
            assert F(prediction['weights_sum_exact'])==sum(run['weights'],F(0))==1
            run['pending']=(key,prediction)
            run['reserved'].add(key)
        elif kind=='inference_updated':
            key,prediction=run['pending']
            iteration=run['n']+1
            assert event['key']==key and event['iteration']==iteration and event['prediction']==prediction
            assert event['new_trajectory_calls']==0
            original=originals[name,iteration]
            assert event['response']==original['response'] and event['original_prediction']==original['prediction']
            assert event['original_statistics']==original['inference_state']['statistics']
            raw=event['response']
            midpoint,radius,returned=F(raw['midpoint']),F(raw['radius']),F(raw['returned_response_exact'])
            assert F.from_float(float.fromhex(raw['returned_response_hex']))==returned and abs(returned-midpoint)<=radius
            center=midpoint-means[key]
            s2=scales[key]**2
            old_predictor=run['t1']/run['t0'] if run['n'] else F(0)
            assert F(event['original_prediction']['prediction_location'])==old_predictor
            assert F(event['original_prediction']['prediction_variance_multiplier'])==1
            state=event['inference_state']
            h_bounds=verify_factor(state['last_predictive_factor'],nodes,run['weights'],center,radius,s2)
            maximum_logh_width=max(maximum_logh_width,h_bounds[1]-h_bounds[0])
            midpoint_h=direct_log_h(nodes,run['weights'],center,s2)
            actual_h=direct_log_h(nodes,run['weights'],returned-means[key],s2)
            assert mp_fraction(h_bounds[0])<=midpoint_h<=mp_fraction(h_bounds[1])
            assert mp_fraction(h_bounds[0])<=actual_h<=mp_fraction(h_bounds[1])
            old_h=(-((abs(center-old_predictor)+radius)**2)/(2*s2),
                   -max(F(0),abs(center-old_predictor)-radius)**2/(2*s2))
            delta=(h_bounds[0]-old_h[1],h_bounds[1]-old_h[0])
            run['delta']=tuple(a+b for a,b in zip(run['delta'],delta))
            run['delta_midpoint']+=midpoint_h+mp_fraction((center-old_predictor)**2/(2*s2))
            assert mp_fraction(run['delta'][0])<=run['delta_midpoint']<=mp_fraction(run['delta'][1])
            new_w=witness_interval(nodes,run['weights'],center,radius,s2,witness_theta,witness_variance,h_bounds)
            old_w=witness_interval(nodes,run['weights'],center,radius,s2,witness_theta,witness_variance,old_h)
            run['witness_new']=tuple(a+b for a,b in zip(run['witness_new'],new_w))
            run['witness_old']=tuple(a+b for a,b in zip(run['witness_old'],old_w))
            run['n']=iteration
            run['t0']+=1/s2
            run['t1']+=center/s2
            run['t2']+=center**2/s2
            run['hlo']+=h_bounds[0]
            run['hup']+=h_bounds[1]
            run['error']+=radius*max(abs(center-domain[0]),abs(center-domain[1]))/(domain[2]*s2)
            stats=state['statistics']
            expected=(iteration,run['t0'],run['t1'],run['t2'],run['hlo'],run['hup'],run['error'])
            assert (stats['count'],*[F(stats[field]) for field in ('precision','weighted_location','weighted_square',
                'cumulative_log_h_lower','cumulative_log_h_upper','denominator_rounding_error_bound')])==expected
            for index,(theta,variance) in enumerate(nodes):
                run['losses'][index]+=(center-theta)**2/(2*variance*s2)
            assert tuple(map(F,state['node_cumulative_quadratic_losses']))==tuple(run['losses'])
            next_masses,next_weights=exact_masses_and_weights(nodes,run['losses'],iteration)
            assert tuple(state['next_prediction_integer_masses'])==next_masses
            assert tuple(map(F,state['next_prediction_weights']))==next_weights
            update=state['last_weight_update']
            assert tuple(update['integer_masses'])==next_masses and update['integer_mass_sum']==sum(next_masses)
            assert F(update['exact_weight_sum'])==1 and update['precision_bits']==48 and F(update['relative_score_cutoff'])==-64
            scores=[-F(iteration,2)*sum(log_bounds(v),F(0))/2-loss for (_,v),loss in zip(nodes,run['losses'])]
            assert tuple(map(F,update['relative_log_score_representatives']))==tuple(score-max(scores) for score in scores)
            run['history'].append({'event':event,'stats':expected,'delta':run['delta'],
                'delta_midpoint':float(run['delta_midpoint']),'witness_new':run['witness_new'],'witness_old':run['witness_old']})
            for operation in state['last_cover_operations']:
                op=operation['operation']
                operations[op]+=1
                if op=='split':
                    parent=box_tuple(operation['parent'])
                    children=tuple(box_tuple(child) for child in operation['children'])
                    assert run['cover'][parent]==1
                    verify_split(parent,children)
                    del run['cover'][parent]
                    run['cover'].update(children)
                elif op=='discard':
                    box=box_tuple(operation['box'])
                    assert run['cover'][box]==1
                    index=operation['historical_time_index']
                    assert 1<=index<=iteration
                    n,t0,t1,t2,hl,hu,error=run['history'][index-1]['stats']
                    theta=min(box[1],max(box[0],t1/t0))
                    residual=t2-2*theta*t1+theta**2*t0
                    assert residual>=0
                    variance=min(box[3],max(box[2],residual/n))
                    rest=residual/(2*variance)+hl-error
                    reported=F(operation['lower_bound'])
                    assert reported==F(n,2)*log_bounds(variance)[0]+rest and reported>3
                    for degree in (12,24,48,96,192):
                        independent=F(n,2)*rational_log_bounds(variance,degree)[0]+rest
                        if independent>3:
                            break
                    else:
                        raise AssertionError('Rational log expansion failed to certify deletion')
                    maximum_log_degree=max(maximum_log_degree,degree)
                    margin=independent-3
                    minimum_discard_margin=margin if minimum_discard_margin is None else min(minimum_discard_margin,margin)
                    del run['cover'][box]
                else:
                    raise AssertionError('Unknown cover mutation')
            assert Counter(box_tuple(box) for box in state['outer_boxes'])==run['cover']
            assert len(run['cover'])<=128 and state['last_update_work']['profile_evaluations']<=512
            assert state['outer_box_count']==len(run['cover']) and state['observed_count']==iteration
            rec=event['recommendation']
            bounds=tuple(map(F,rec['lower_probabilities']))
            # Compare signed squared margins exactly before evaluating one CDF.
            # The map sign(z)*z^2 is strictly increasing on the whole real line.
            for design,bound in enumerate(bounds):
                assert 0<=bound<=1
                if not run['cover']:
                    assert bound==0
                    continue
                data=[]
                for box in run['cover']:
                    margin=threshold-means[design]-box[1]
                    variance=box[3] if margin>=0 else box[2]
                    signed=(1 if margin>=0 else -1)*margin**2/variance
                    data.append((signed,margin,variance))
                signed,margin,variance=min(data,key=lambda item:item[0])
                z=mp_fraction(margin)/(mp.sqrt(mp_fraction(variance))*mp_fraction(scales[design]))
                reference=mp.erfc(-z/mp.sqrt(2))/2
                gap=reference-mp_fraction(bound)
                assert gap>=0 and (abs(z)>=10 or gap<mp.mpf('1e-43'))
                maximum_probability_gap=max(maximum_probability_gap,gap)
            candidates=tuple(key for key,bound in enumerate(bounds) if bound>=1-alpha)
            assert list(candidates)==rec['candidate_keys']
            winner,hv=best_portfolio(candidates)
            assert list(winner)==rec['keys'] and hv==F(rec['exact_hypervolume'])
            if not run['cover']:
                assert not rec['keys'] and rec['status']=='empty_confidence_set_abstention'
            run['weights'],run['masses']=next_weights,next_masses
            run['pending']=None
        elif kind=='recommendation_frozen':
            path=directory/event['relative_path']
            assert hashlib.sha256(path.read_bytes()).hexdigest()==event['sha256']
            stored=json.loads(path.read_text(encoding='utf8'))
            assert stored['recommendation']==run['history'][event['budget']-1]['event']['recommendation']
            assert stored['terminal_state']==run['history'][event['budget']-1]['event']['inference_state']
            assert stored['new_trajectory_calls']==0
            copied=directory/'original_recommendations'/f"{name}_n{event['budget']}.json"
            assert hashlib.sha256(copied.read_bytes()).hexdigest()==stored['original_recommendation_sha256']
            frozen[name,event['budget']]=stored
        else:
            raise AssertionError('Unknown replay state')
    assert all_frozen and counts['replay_prepared']==counts['inference_updated']==len(originals)
    rows=json.loads((directory/'run_results.json').read_text(encoding='utf8'))
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    assert len(rows)==len(frozen)==2*len(runs)
    path_statistics=[]
    for name,run in runs.items():
        truth=original_results[name,24]
        theta,variance=F(truth['theta']),F(truth['variance_multiplier'])
        probabilities=tuple(mp.erfc(-mp_fraction(threshold-mean-theta)/(mp.sqrt(2*mp_fraction(variance))*mp_fraction(sd)))/2
                            for mean,sd in zip(means,scales))
        feasible=tuple(key for key,p in enumerate(probabilities) if p>=mp_fraction(1-alpha))
        assert list(feasible)==truth['true_feasible_keys']
        first_nonempty=None
        ever_excluded=ever_unsafe=ever_candidate_unsafe=ever_probability_failure=False
        for index,history in enumerate(run['history'],1):
            event=history['event']
            rec=event['recommendation']
            boxes=tuple(map(box_tuple,event['inference_state']['outer_boxes']))
            excluded=not any(box[0]<=theta<=box[1] and box[2]<=variance<=box[3] for box in boxes)
            unsafe=any(key not in feasible for key in rec['keys'])
            candidate_unsafe=any(key not in feasible for key in rec['candidate_keys'])
            excess=max(mp_fraction(bound)-p for bound,p in zip(rec['lower_probabilities'],probabilities))
            if rec['keys'] and first_nonempty is None:
                first_nonempty=index
            ever_excluded|=excluded
            ever_unsafe|=unsafe
            ever_candidate_unsafe|=candidate_unsafe
            ever_probability_failure|=excess>mp.mpf('1e-12')
            record={'run_id':name,'iteration':index,'mixture_witness_logE_interval':list(map(str,history['witness_new'])),
                    'old_witness_logE_interval':list(map(str,history['witness_old'])),
                    'cumulative_logq_mixture_minus_old_response_interval':list(map(str,history['delta'])),
                    'cumulative_logq_mixture_minus_old_midpoint':history['delta_midpoint'],
                    'true_parameter_excluded':excluded,'unsafe_recommendation':unsafe,'unsafe_candidate':candidate_unsafe,
                    'probability_lower_bound_excess_diagnostic':float(excess),
                    'probability_bound_failure_with_1e_12_tolerance':excess>mp.mpf('1e-12'),
                    'candidate_count':len(rec['candidate_keys']),'abstention':not rec['keys'],
                    'witness_in_numeric_outer_cover':any(box[0]<=witness_theta<=box[1] and box[2]<=witness_variance<=box[3] for box in boxes)}
            diagnostics.append(record)
        path_statistics.append({'run_id':name,'first_nonempty_iteration':first_nonempty,
            'initial_candidate_count':0,'terminal_candidate_count':len(run['history'][-1]['event']['recommendation']['candidate_keys']),
            'anytime_true_parameter_exclusion':ever_excluded,'anytime_unsafe_recommendation':ever_unsafe,
            'anytime_unsafe_candidate':ever_candidate_unsafe,'anytime_probability_bound_failure_with_1e_12_tolerance':ever_probability_failure,
            'all_prefixes_logq_delta_nonnegative_proved':all(h['delta'][0]>=0 for h in run['history']),
            'all_prefixes_logq_delta_nonpositive_proved':all(h['delta'][1]<=0 for h in run['history'])})
    terminal_diagnostics=[]
    prefix_lookup={(record['run_id'],record['iteration']):record for record in diagnostics}
    for row in rows:
        name,budget=row['run_id'],row['budget']
        histories=runs[name]['history'][:budget]
        old=original_results[name,budget]
        rec=frozen[name,budget]['recommendation']
        assert rec==row['mixture_recommendation'] and old['recommendation']==row['original_recommendation']
        true_feasible=set(old['true_feasible_keys'])
        hv=vertical_strip_hv(objectives,tuple(key for key in rec['keys'] if key in true_feasible))
        assert hv==F(row['mixture_feasible_hypervolume_exact'])
        assert hv-F(old['feasible_hypervolume_exact'])==F(row['hypervolume_change_exact'])
        assert (not rec['keys'])==row['mixture_abstention']
        assert any(key not in true_feasible for key in rec['keys'])==row['mixture_unsafe_terminal']
        assert row['mixture_probability_bound_failure_with_1e_12_tolerance']==prefix_lookup[name,budget]['probability_bound_failure_with_1e_12_tolerance']
        oracle=F(old['oracle_hypervolume_exact'])
        assert float(hv/oracle)==row['mixture_relative_hypervolume'] and float(oracle-hv)==row['mixture_regret']
        theta,variance=F(old['theta']),F(old['variance_multiplier'])
        assert row['mixture_outer_cover_excludes_truth']==(not any(box[0]<=theta<=box[1] and box[2]<=variance<=box[3]
             for box in map(box_tuple,histories[-1]['event']['inference_state']['outer_boxes'])))
        new_class=witness_classification([item['witness_new'] for item in histories])
        old_class=witness_classification([item['witness_old'] for item in histories])
        terminal_diagnostics.append({'run_id':name,'budget':budget,'policy':row['policy'],'world_index':row['world_index'],
            'new_witness_status':new_class,'old_witness_status':old_class,
            'old_abstention':row['original_abstention'],'new_abstention':row['mixture_abstention'],
            'cumulative_logq_mixture_minus_old_midpoint':histories[-1]['delta_midpoint'],
            'cumulative_logq_mixture_minus_old_response_interval':list(map(str,histories[-1]['delta'])),
            'all_prefixes_logq_delta_nonnegative_proved':all(item['delta'][0]>=0 for item in histories),
            'all_prefixes_logq_delta_nonpositive_proved':all(item['delta'][1]<=0 for item in histories)})
    assert summary['replayed_existing_responses']==counts['inference_updated']
    assert summary['new_online_trajectory_calls']==summary['new_independent_evaluation_calls']==0
    assert summary['mixture_abstention_count']==sum(row['mixture_abstention'] for row in rows)
    assert summary['mixture_unsafe_terminal_count']==sum(row['mixture_unsafe_terminal'] for row in rows)
    groups=[]
    for budget in (12,24):
        selected=[item for item in terminal_diagnostics if item['budget']==budget]
        groups.append({'budget':budget,'rows':len(selected),
            'old_witness_status_counts':dict(Counter(item['old_witness_status'] for item in selected)),
            'new_witness_status_counts':dict(Counter(item['new_witness_status'] for item in selected)),
            'positive_terminal_logq_delta_proved':sum(F(item['cumulative_logq_mixture_minus_old_response_interval'][0])>0 for item in selected),
            'negative_terminal_logq_delta_proved':sum(F(item['cumulative_logq_mixture_minus_old_response_interval'][1])<0 for item in selected),
            'all_prefixes_logq_delta_nonnegative_proved':sum(item['all_prefixes_logq_delta_nonnegative_proved'] for item in selected),
            'mean_terminal_midpoint_logq_delta':sum(item['cumulative_logq_mixture_minus_old_midpoint'] for item in selected)/len(selected)})
    result={'runs':len(runs),'raw_response_prefixes':counts['inference_updated'],'nested_terminal_rows':len(rows),
            'new_simulator_calls':0,'production_inference_imported':False,'production_numeric_imported':False,
            'exact_weights_node_losses_response_statistics_and_logh_records_reconstructed':True,
            'all_box_partition_changes_exact':True,'cover_operations':dict(operations),
            'all_discarded_boxes_certified_by_independent_rational_log_series_and_recomputed_logh':True,
            'maximum_independent_log_series_degree':maximum_log_degree,
            'minimum_independent_discard_margin_above_3':float(minimum_discard_margin),
            'maximum_probability_numeric_gap':float(maximum_probability_gap),
            'maximum_one_response_logh_interval_width':float(maximum_logh_width),
            'all_probabilities_candidates_portfolios_freezes_and_costs_checked':True,
            'anytime_true_parameter_exclusion_runs':sum(row['anytime_true_parameter_exclusion'] for row in path_statistics),
            'anytime_unsafe_recommendation_runs':sum(row['anytime_unsafe_recommendation'] for row in path_statistics),
            'anytime_unsafe_candidate_runs':sum(row['anytime_unsafe_candidate'] for row in path_statistics),
            'anytime_probability_bound_failure_runs':sum(row['anytime_probability_bound_failure_with_1e_12_tolerance'] for row in path_statistics),
            'first_nonempty_iteration_counts':dict(Counter(str(row['first_nonempty_iteration']) for row in path_statistics)),
            'initial_candidate_count_all_runs':0,
            'witness_and_predictive_score_groups':groups,
            'interval_basis':'documented directed Decimal/log/exp, exact rational identities, componentwise extrema; mpmath only diagnostic',
            'scope':'same-observation development comparison, per-method per-run conditional coverage; no method-wide or table-wide risk claim'}
    return result,{'summary':result,'paths':path_statistics,'terminals':terminal_diagnostics,'prefixes':diagnostics}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--diagnostics',type=Path,required=True)
    args=parser.parse_args()
    with mp.workdps(160):
        summary,diagnostics=audit(args.directory)
    args.output.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
    args.diagnostics.write_text(json.dumps(diagnostics,indent=2)+'\n',encoding='utf8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
