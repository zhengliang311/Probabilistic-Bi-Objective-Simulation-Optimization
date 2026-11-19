"""Analytical structural audit only: no sampler or learning policy calls."""
from pathlib import Path
from fractions import Fraction as F
from itertools import combinations
import hashlib
import json
import math
import sys
import numpy as np
from scipy.special import ndtr

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from research_v3.location_scale_problem import make_location_scale_problem, LocationScaleEvaluator


def rational_union(points, keys):
    total = F(0)
    for size in range(1, len(keys)+1):
        for subset in combinations(keys, size):
            lower_x = max(points[k][0] for k in subset)
            lower_y = max(points[k][1] for k in subset)
            total += (-1)**(size+1)*(1-lower_x)*(1-lower_y)
    return total


def jsonable(value):
    if isinstance(value, F):return str(value)
    if isinstance(value, dict):return {str(k):jsonable(v) for k,v in value.items()}
    if isinstance(value, (tuple,list)):return [jsonable(x) for x in value]
    if isinstance(value, np.generic):return value.item()
    return value


def main():
    folder=BASE/'outputs/location_scale_design_audit'
    output=folder/'candidate_1_analysis.json'
    if output.exists():raise FileExistsError('Preserve existing structural checks')
    specification=folder/'design_specification_before_evaluation.json'
    spec=json.loads(specification.read_text(encoding='utf-8'))
    problem=make_location_scale_problem()
    independent_objectives=tuple((F(1,20)+F(3*i,28)+F(j,20),
                                  F(4,5)-F(3*i,28)+F(j,20))
                                 for i in range(8) for j in range(4))
    assert independent_objectives==problem.objectives
    assert len(set(problem.controls))==32
    assert all(problem.key_from_controls(pair)==key for key,pair in enumerate(problem.controls))
    catalog=[((),F(0))]
    for size in (1,2,3):
        catalog.extend((keys,rational_union(independent_objectives,keys)) for keys in combinations(problem.keys,size))
    witness_theta,witness_v=problem.theta_bounds[1],problem.variance_multiplier_bounds[1]
    z_upper=F(6,5)
    squared_checks=[(problem.threshold-m-witness_theta)**2<=z_upper*z_upper*witness_v*s*s
                    for m,s in zip(problem.means,problem.standard_deviations)]
    assert all(problem.threshold-m-witness_theta>0 for m in problem.means)
    # pi>25/8 implies 1/sqrt(2*pi)<2/5. Taylor's degree-two upper
    # polynomial for exp(-t^2/2) gives this rational normal-CDF bound.
    probability_upper=F(1,2)+F(2,5)*(z_upper-z_upper**3/6+z_upper**5/40)
    assert all(squared_checks) and probability_upper<F(9,10)
    worst=LocationScaleEvaluator(problem,witness_theta,witness_v).truth()['probability']
    worlds=[];maximum_cdf_difference=0.
    for index,(theta,v) in enumerate(problem.anchor_parameters):
        evaluation=LocationScaleEvaluator(problem,theta,v)
        solution=evaluation.all_optimal_portfolios()
        independent_probability=ndtr(np.array([float(problem.threshold-m-theta)/math.sqrt(float(v*s*s))
                                               for m,s in zip(problem.means,problem.standard_deviations)]))
        maximum_cdf_difference=max(maximum_cdf_difference,max(abs(np.array(solution['probabilities'])-independent_probability)))
        eligible=frozenset(int(k) for k in np.flatnonzero(independent_probability>=.9))
        feasible_catalog=[(keys,value) for keys,value in catalog if all(k in eligible for k in keys)]
        best=max(value for keys,value in feasible_catalog)
        all_best=tuple(sorted(keys for keys,value in feasible_catalog if value==best))
        assert eligible==frozenset(solution['eligible_keys'])
        assert best==solution['hypervolume'] and all_best==solution['optimal_portfolios']
        worlds.append({'anchor_id':index,'theta':theta,'variance_multiplier':v,
                       'is_predeclared_corner':(theta,v) in problem.corner_parameters,
                       'probabilities':solution['probabilities'],'feasible_keys':tuple(sorted(eligible)),
                       'feasible_designs':len(eligible),'all_optimal_portfolios':all_best,
                       'representative':all_best[0],'optimal_hypervolume':best,
                       'optimal_hypervolume_float':float(best),'exact_tie_count':len(all_best),
                       'designs_in_probability_band_087_093':int(np.count_nonzero((independent_probability>=.87)&(independent_probability<=.93))),
                       'minimum_distance_to_chance_boundary':float(min(abs(independent_probability-.9)))})
    pairs=[]
    for left,right in combinations(worlds,2):
        a,b=set(left['all_optimal_portfolios']),set(right['all_optimal_portfolios'])
        fa,fb=set(left['feasible_keys']),set(right['feasible_keys'])
        pairs.append({'left_anchor':left['anchor_id'],'right_anchor':right['anchor_id'],
                      'feasibility_label_hamming_distance':len(fa^fb),
                      'representatives_differ':left['representative']!=right['representative'],
                      'complete_optimal_answer_sets_differ':a!=b,
                      'optimal_answer_sets_disjoint':not bool(a&b),
                      'common_optimal_portfolios':tuple(sorted(a&b))})
    conditions={
        'no_prior_recommendable_design_exact_witness':all(squared_checks) and probability_upper<F(9,10),
        'all_nine_anchor_feasible_sets_nonempty':all(w['feasible_designs']>0 for w in worlds),
        'at_least_three_distinct_complete_optimal_answer_sets':len({w['all_optimal_portfolios'] for w in worlds})>=3,
        'at_least_two_pairs_have_disjoint_optimal_answer_sets':sum(p['optimal_answer_sets_disjoint'] for p in pairs)>=2,
        'at_least_five_anchors_have_two_near_boundary_designs':sum(w['designs_in_probability_band_087_093']>=2 for w in worlds)>=5,
        'some_pair_has_at_least_six_feasibility_label_changes':max(p['feasibility_label_hamming_distance'] for p in pairs)>=6}
    result={'candidate_id':'candidate_1','new_simulator_calls':0,'new_random_observations':0,
            'optimization_policies_executed':False,'structural_conditions':conditions,
            'all_predeclared_structural_conditions_passed':all(conditions.values()),
            'specification_sha256':hashlib.sha256(specification.read_bytes()).hexdigest(),
            'source_sha256':hashlib.sha256((BASE/'research_v3/location_scale_problem.py').read_bytes()).hexdigest(),
            'complete_unique_designs':32,'enumerated_subsets_per_anchor':len(catalog),
            'number_of_anchor_worlds':len(worlds),'distinct_complete_optimal_answer_sets':len({w['all_optimal_portfolios'] for w in worlds}),
            'pairs_with_disjoint_optimal_answer_sets':sum(p['optimal_answer_sets_disjoint'] for p in pairs),
            'pairs_with_different_representatives_but_shared_optimum':sum(p['representatives_differ'] and not p['optimal_answer_sets_disjoint'] for p in pairs),
            'anchors_with_two_near_boundary_designs':sum(w['designs_in_probability_band_087_093']>=2 for w in worlds),
            'maximum_feasibility_label_hamming_distance':max(p['feasibility_label_hamming_distance'] for p in pairs),
            'maximum_independent_cdf_difference':maximum_cdf_difference,
            'prior_no_recommendation_witness':{'theta':witness_theta,'variance_multiplier':witness_v,
                'all_standardized_success_margins_at_most':z_upper,
                'common_probability_upper_bound_exact':probability_upper,
                'common_probability_upper_bound_float':float(probability_upper),
                'actual_max_probability_float':max(worst),
                'proof':'Check (tau-m-theta)^2 <= (6/5)^2*v*s^2 with positive tau-m-theta for every exact rational design. Then Phi(z) <= 1/2+(2/5)*(6/5-(6/5)^3/6+(6/5)^5/40) < 9/10, using pi>25/8 and exp(-u)<=1-u+u^2/2. The same admissible parameter witness makes every design infeasible.'},
            'worlds':worlds,'all_anchor_pairs':pairs,
            'scope':'Analytical structural diagnostic of a predeclared compact two-parameter Gaussian mechanism. Exact rational objective ties; ordinary numerical Gaussian probabilities away from the stated finite boundary. Not an algorithm result or confidence guarantee.'}
    with output.open('x',encoding='utf-8') as handle:json.dump(jsonable(result),handle,ensure_ascii=False,indent=2);handle.write('\n')
    with (folder/'public_problem.json').open('x',encoding='utf-8') as handle:
        json.dump(jsonable(problem.__dict__),handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps(jsonable({k:v for k,v in result.items() if k not in ('worlds','all_anchor_pairs')}),indent=2))
    print(json.dumps(jsonable([{k:w[k] for k in ('anchor_id','theta','variance_multiplier','feasible_designs','representative','exact_tie_count','designs_in_probability_band_087_093')} for w in worlds]),indent=2))


if __name__=='__main__':main()
