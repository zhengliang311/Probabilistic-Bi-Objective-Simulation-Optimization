"""Read-only independent reconstruction; imports no production inference."""
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import argparse
import hashlib
import json
import math


def rational_sqrt_enclosure(value, bits=128):
    scale = 2**bits
    root = math.isqrt((value.numerator * scale**2) // value.denominator)
    low = F(root, scale)
    return low, low if low**2 == value else F(root + 1, scale)


def root_enclosure(A, B, C, domain):
    vertex = min(domain[1], max(domain[0], -B / (2 * A)))
    if A * vertex**2 + B * vertex + C > 3:
        return None
    low_sqrt, high_sqrt = rational_sqrt_enclosure(B**2 - 4*A*(C-3))
    return (max(domain[0], (-B-high_sqrt)/(2*A)),
            max(domain[0], (-B-low_sqrt)/(2*A)),
            min(domain[1], (-B+low_sqrt)/(2*A)),
            min(domain[1], (-B+high_sqrt)/(2*A)))


def independent_hv(objectives, keys):
    if not keys:
        return F(0)
    cuts = sorted(set([objectives[key][0] for key in keys] + [F(1)]))
    return sum((right-left) * (1-min(objectives[key][1] for key in keys if objectives[key][0] <= left))
               for left, right in zip(cuts, cuts[1:]))


def audit(directory):
    protocol = json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    problem = protocol['public_problem']
    means = list(map(F, problem['means']))
    sds = list(map(F, problem['standard_deviations']))
    objectives = [tuple(map(F, row)) for row in problem['objectives']]
    domain = tuple(map(F, problem['theta_bounds']))
    threshold, alpha = F(problem['threshold']), F(problem['alpha'])
    for name, digest in protocol['source_hashes'].items():
        assert hashlib.sha256((directory/'source_snapshot'/name).read_bytes()).hexdigest() == digest
    values, frozen = {}, set()
    counts = {'online_reserved': 0, 'online_completed': 0, 'inference_updated': 0,
              'evaluation_reserved': 0, 'evaluation_completed': 0}
    maximum_root_width = F(0)
    for line in (directory/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
        event = json.loads(line)
        name = event['run_id']
        state = values.setdefault(name, {'A':F(0), 'B':F(0), 'C':F(0), 'precision':F(0), 'weighted':F(0),
                                         'left_bounds':(domain[0], domain[0]), 'right_bounds':(domain[1],domain[1]),
                                         'reserved':set(), 'completed':set(), 'pending':None, 'evaluation_pending':set(),
                                         'evaluation_seen':set(), 'histories':[], 'response':None})
        kind = event['state']
        if kind in counts:
            counts[kind] += 1
        if kind == 'online_reserved':
            key = event['key']
            assert key not in state['reserved'] and state['pending'] is None
            a = state['weighted']/state['precision'] if state['precision'] else F(0)
            assert F(event['pre_response_prediction']['prediction_location']) == a
            state['reserved'].add(key)
            state['pending'] = (key, a)
        elif kind == 'online_completed':
            assert state['pending'][0] == event['key']
            value = F.from_float(float.fromhex(event['returned_response_hex']))
            assert value == F(event['returned_response_exact'])
            assert abs(value - F(event['midpoint'])) <= F(event['radius'])
            state['completed'].add(event['key'])
            state['response'] = event
        elif kind == 'inference_updated':
            key, a = state['pending']
            assert key == event['key'] and key in state['completed']
            r, epsilon = F(event['response']['midpoint']), F(event['response']['radius'])
            assert all(event['response'][field] == state['response'][field] for field in event['response'])
            centered, variance = r-means[key], sds[key]**2
            state['A'] += 1/(2*variance)
            state['B'] -= centered/variance
            state['C'] += (a*centered-a*a/2-epsilon*max(abs(domain[0]-a),abs(domain[1]-a)))/variance
            reported = event['inference_state']
            assert all(F(reported['quadratic_lower'][coefficient]) == state[coefficient] for coefficient in ('A','B','C'))
            roots = root_enclosure(state['A'],state['B'],state['C'],domain)
            if roots is not None:
                l0,l1,r0,r1 = roots
                state['left_bounds'] = tuple(max(x,y) for x,y in zip(state['left_bounds'],(l0,l1)))
                state['right_bounds'] = tuple(min(x,y) for x,y in zip(state['right_bounds'],(r0,r1)))
                if reported['outer_interval'] is not None:
                    lo, hi = map(F, reported['outer_interval'])
                    assert lo <= state['left_bounds'][0] and hi >= state['right_bounds'][1]
                    maximum_root_width = max(maximum_root_width, state['left_bounds'][1]-lo, hi-state['right_bounds'][0])
                else:
                    assert state['left_bounds'][0] > state['right_bounds'][1]
            else:
                assert reported['outer_interval'] is None
            bounds=[]
            for mean,sd in zip(means,sds):
                if reported['outer_interval'] is None:
                    bounds.append(F(0)); continue
                z=(threshold-mean-F(reported['outer_interval'][1]))/sd
                series = sum((z*z/2)**k/F(math.factorial(k)) for k in range(33)) if z>=0 else None
                bounds.append(F(0) if z<0 else 1-F(1,2)/series)
            recommendation=event['recommendation']
            assert bounds == list(map(F,recommendation['lower_probabilities']))
            candidates=tuple(k for k,b in enumerate(bounds) if b>=1-alpha)
            assert list(candidates)==recommendation['candidate_keys']
            winner, value=(),F(0)
            for size in range(1,min(problem['capacity'],len(candidates))+1):
                for subset in combinations(candidates,size):
                    hv=independent_hv(objectives,subset)
                    if hv>value:
                        winner,value=subset,hv
            assert list(winner)==recommendation['keys'] and value==F(recommendation['exact_hypervolume'])
            state['precision']+=1/variance
            state['weighted']+=centered/variance
            state['pending']=None
            state['histories'].append(event)
        elif kind=='recommendation_frozen':
            assert hashlib.sha256((directory/event['relative_path']).read_bytes()).hexdigest()==event['sha256']
            frozen.add(name)
        elif kind=='evaluation_reserved':
            assert name in frozen
            assert (event['key'],event['repetition']) not in state['evaluation_seen']
            state['evaluation_seen'].add((event['key'],event['repetition']))
            state['evaluation_pending'].add((event['key'],event['repetition']))
        elif kind=='evaluation_completed':
            assert (event['key'],event['repetition']) in state['evaluation_pending']
            state['evaluation_pending'].remove((event['key'],event['repetition']))
            raw = float.fromhex(event['raw_response_hex'])
            assert raw == event['raw_response'] and (raw <= float(threshold)) == event['success']
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    assert summary['total_online_calls']==counts['online_reserved']==counts['online_completed']==counts['inference_updated']
    assert summary['total_independent_evaluation_calls']==counts['evaluation_reserved']==counts['evaluation_completed']
    maximum_cdf_error = 0.
    violation_maxima = {}
    rows = json.loads((directory/'run_results.json').read_text(encoding='utf8'))
    for row in rows:
        run = values[row['run_id']]
        assert run['pending'] is None and not run['evaluation_pending']
        theta = F(row['true_theta_exact'])
        probabilities = []
        for mean, sd in zip(means, sds):
            z = (float(threshold)-float(mean)-float(theta))/float(sd)
            if row['regime'] == 'correct_gaussian':
                probability = .5*math.erfc(-z/math.sqrt(2))
            else:
                probability = .25*math.erfc(-z/math.sqrt(.4)) + .25*math.erfc(-z/math.sqrt(3.6))
            probabilities.append(probability)
        maximum_cdf_error = max(maximum_cdf_error, max(abs(a-b) for a,b in zip(probabilities,row['true_probabilities'])))
        feasible = tuple(k for k,p in enumerate(probabilities) if p >= 1-float(alpha))
        assert list(feasible) == row['true_feasible_keys']
        winner, value = (),F(0)
        for size in range(1,min(problem['capacity'],len(feasible))+1):
            for subset in combinations(feasible,size):
                hv = independent_hv(objectives,subset)
                if hv>value:
                    winner,value = subset,hv
        assert list(winner) == row['oracle_keys'] and float(value) == row['oracle_hypervolume']
        histories = run['histories']
        excess = max(float(F(b))-probabilities[k] for event in histories
                     for k,b in enumerate(event['recommendation']['lower_probabilities']))
        violation_maxima.setdefault(row['regime'],[]).append(excess)
        assert (excess>1e-12) == row['simultaneous_probability_lower_bound_failure']
        excluded = any(event['inference_state']['outer_interval'] is None or not
                       F(event['inference_state']['outer_interval'][0]) <= theta <= F(event['inference_state']['outer_interval'][1])
                       for event in histories)
        assert excluded == row['nominal_location_excluded_at_any_time']
        terminal = histories[-1]['recommendation']
        assert terminal == row['terminal_recommendation']
        assert len(terminal['candidate_keys']) == row['terminal_candidate_count']
        assert len(row['initial_recommendation']['candidate_keys']) == row['initial_candidate_count'] == 0
        assert row['newly_accepted_design_count'] == row['terminal_candidate_count']
        first_nonempty = next((event['iteration'] for event in histories if event['recommendation']['keys']), None)
        assert first_nonempty == row['first_nonempty_iteration']
        assert (histories[0]['recommendation']['keys']==terminal['keys']) == row['first_round_recommendation_matches_terminal']
        assert any(k not in feasible for k in terminal['keys']) == row['any_unsafe_terminal_recommendation']
        assert any(k not in feasible for event in histories for k in event['recommendation']['keys']) == row['any_unsafe_recommendation_at_any_time']
        assert any(k not in feasible for event in histories for k in event['recommendation']['candidate_keys']) == row['any_unsafe_accepted_design_at_any_time']
        terminal_hv = independent_hv(objectives,tuple(k for k in terminal['keys'] if k in feasible))
        assert float(terminal_hv) == row['terminal_feasible_hypervolume']
        assert float(value-terminal_hv) == row['terminal_feasible_hypervolume_regret']
    return {'runs':len(values),'counts':counts,'all_predictors_and_quadratic_coefficients_exact':True,
            'all_continuous_root_enclosures_outward':True,'all_probability_bounds_and_portfolios_exact':True,
            'maximum_interval_endpoint_slack_against_128bit_sqrt_enclosure':float(maximum_root_width),
            'sources_and_frozen_recommendations_match':True,
            'truth_cdf_feasibility_oracles_and_diagnostics_independently_reproduced':True,
            'maximum_cdf_difference_erfc_vs_recorded_ndtr':maximum_cdf_error,
            'range_of_runwise_largest_probability_lower_bound_excess':{
                regime:[min(excesses),max(excesses)] for regime,excesses in violation_maxima.items()},
            'simulation_calls':0}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(); result=json.dumps(audit(args.directory),indent=2)
    if args.output:
        args.output.write_text(result+'\n',encoding='utf8')
    print(result)
