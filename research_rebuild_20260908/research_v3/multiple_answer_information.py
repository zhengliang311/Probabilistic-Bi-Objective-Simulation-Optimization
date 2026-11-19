"""Exact finite-budget KL relaxation for three overlapping answer sets."""
from fractions import Fraction as F
import gzip
from itertools import combinations
import json
from pathlib import Path
import time

from .budget_hypervolume import optimal_hypervolume
from .continuous_quality_bounds import _hv
from .gaussian_information_capacity import binary_kl_interval

ROOT=Path(__file__).resolve().parents[1]
PANEL=ROOT/'outputs/model_structure_panel'
OUTPUT=ROOT/'outputs/multiple_answer_information'
TARGETS=(F(7,10),F(4,5),F(9,10),F(19,20),F(99,100))


def read(path):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt',encoding='utf-8') as handle:
        return json.load(handle)


def save(path,record):
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'xt',encoding='utf-8') as handle:
        json.dump(record,handle,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def pair_curve(features,scales,first,second):
    """Equal known variance shape and unit global variance, natural-log KL."""
    difference=tuple(F(a)-F(b) for a,b in zip(first,second))
    values=tuple(sum((F(x)*b for x,b in zip(phi,difference)),F(0))**2/(2*F(s)**2)
                 for phi,s in zip(features,scales))
    order=tuple(sorted(range(len(values)),key=lambda key:(-values[key],key)))
    prefix=[F(0)]
    for key in order:
        prefix.append(prefix[-1]+values[key])
    return values,order,tuple(prefix)


def necessary_envelope(pair_prefixes,model_ids):
    """min_i max_j S_ij(B); the same-model alternatives are existential."""
    size=len(next(iter(pair_prefixes.values())))
    references={i:tuple(max(prefix[b] for pair,prefix in pair_prefixes.items() if i in pair)
                        for b in range(size)) for i in model_ids}
    envelope=tuple(min(values[b] for values in references.values()) for b in range(size))
    return references,envelope


def information_threshold(target):
    target=F(target)
    if not F(2,3)<target<1:
        raise ValueError('This three-model event bound applies to 2/3 < joint success < 1')
    return binary_kl_interval(target/2,1-target)


def budget_boundary(curve,required):
    """Only strict separation from the lower threshold proves exclusion."""
    lo,hi=map(F,required)
    first_possible=next((b for b,value in enumerate(curve) if value>=lo),None)
    first_sufficient=next((b for b,value in enumerate(curve) if value>=hi),None)
    lower=len(curve) if first_possible is None else first_possible
    return {'necessary_budget_lower_bound':lower,
            'largest_certified_excluded_budget':lower-1 if lower else None,
            'first_budget_meeting_information_relaxation':first_sufficient,
            'boundary_resolved':first_possible==first_sufficient,
            'all_admissible_budgets_excluded':first_possible is None,
            'interval_unresolved_budgets':[b for b,value in enumerate(curve) if lo<=value<hi]}


def zero_observation_baseline(public,truths,overlap):
    objectives=tuple(tuple(map(F,row)) for row in public['objectives'])
    model_ids=tuple(truths)
    feasible={i:set(truths[i]['feasible_keys']) for i in model_ids}
    thresholds={i:F(9,10)*F(truths[i]['optimum_lower_exact']) for i in model_ids}
    if any(t['uncertain_keys'] or t['optimum_lower_exact']!=t['optimum_upper_exact'] for t in truths.values()):
        raise ValueError('The answer-set argument needs classified truth and exact reference values')
    common_hv,common_keys=optimal_hypervolume(objectives,set.intersection(*feasible.values()),3)
    required=max(thresholds.values())
    if common_hv>=required:
        raise ValueError('The three-model conflict premise does not hold')
    witnesses=[]
    for record in overlap['comparisons']:
        if record['scale_id']!='s1' or len(record['model_ids'])!=2:
            continue
        keys=record['intersection_optimizer_keys']
        area=_hv(objectives,keys)
        membership={i:bool(keys) and len(keys)<=3 and set(keys)<=feasible[i] and area>=thresholds[i]
                    for i in model_ids}
        if {i for i,valid in membership.items() if valid}!=set(record['model_ids']):
            raise ValueError('A saved pair witness does not realize the claimed answer membership')
        witnesses.append({'pair':record['model_ids'],'keys':keys,'hypervolume_exact':str(area),
                          'accepted_by_model':membership,'randomization_probability_exact':'1/3'})
    if len(witnesses)!=3:
        raise ValueError('Require the three pair witnesses')
    success={i:sum((F(1,3) for w in witnesses if w['accepted_by_model'][i]),F(0)) for i in model_ids}
    if set(success.values())!={F(2,3)}:
        raise ValueError('Pair witnesses do not attain the proposed zero-observation value')
    return {'maximum_common_hypervolume_exact':str(common_hv),
            'required_common_hypervolume_exact':str(required),'common_optimizer_keys':list(common_keys),
            'pair_witnesses':witnesses,'success_by_model_exact':{i:str(v) for i,v in success.items()},
            'zero_observation_maximin_success_exact':'2/3',
            'upper_bound_reason':'Every possible output belongs to at most two of the three answer sets; hence the minimum success probability is at most their average, at most 2/3.',
            'scope':'Finite three-model subproblem only. Not a zero-observation algorithm for the full continuous parameter family, and not a 95% safety guarantee.'}


def run():
    OUTPUT.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    definitions=read(PANEL/'model_definitions.json')
    public=read(PANEL/'public/s1.json.gz')
    if definitions['true_variance_multiplier_exact']!='1':
        raise ValueError('The diagnostic uses the prescribed unit-variance subfamily')
    models=[m for m in definitions['models'] if m['scale_id']=='s1']
    model_ids=[m['id'] for m in models]
    coefficients={g['id']:g['coefficients_exact'] for g in definitions['gradients']}
    truths={t['model_id']:t for t in read(PANEL/'evaluation_inputs/truths.json')['worlds'] if t['scale_id']=='s1'}
    overlap=read(PANEL/'acceptable_answer_overlap.json')
    save(OUTPUT/'protocol.json',{'model_ids':model_ids,'scale_id':'s1','candidate_count':3125,
        'budget_range':[0,3125],'targets_exact':list(map(str,TARGETS)),
        'quality_ratio_exact':'9/10','target_scope':'joint nonempty safe high-quality recommendation probability',
        'sampling_constraint':'at most one response per design and at most B total responses, including adaptive strategies',
        'new_simulation_evaluations':0})
    baseline=zero_observation_baseline(public,truths,overlap)
    save(OUTPUT/'zero_observation.json',baseline)
    pairs,prefixes=[],{}
    for first,second in combinations(models,2):
        values,order,prefix=pair_curve(public['features'],public['scales'],
            coefficients[first['gradient_id']],coefficients[second['gradient_id']])
        pair=(first['id'],second['id'])
        prefixes[pair]=prefix
        pairs.append({'pair':list(pair),'information_by_key_exact':list(map(str,values)),
                      'descending_keys':list(order),'top_budget_sums_exact':list(map(str,prefix))})
    references,envelope=necessary_envelope(prefixes,model_ids)
    save(OUTPUT/'curves.json.gz',{'model_ids':model_ids,'pairs':pairs,
        'necessary_envelope_exact':list(map(str,envelope)),
        'envelope_definition':'min over reference model i of max over j != i of S_ij(B)',
        'interpretation':'Failure of this information relaxation excludes B; satisfying it does not establish attainability.'})
    sensitivity=[]
    for target in TARGETS:
        required=information_threshold(target)
        boundary=budget_boundary(envelope,required)
        low=boundary['necessary_budget_lower_bound']
        per_reference={i:budget_boundary(c,required) for i,c in references.items()}
        row={'target_joint_success_exact':str(target),'error_probability_exact':str(1-target),
             'required_information_interval_exact':list(map(str,required)),**boundary,
             'by_reference_model':per_reference,
             'pair_budget_diagnostics':[{'pair':list(pair),**budget_boundary(c,required)} for pair,c in prefixes.items()],
             'envelope_at_previous_budget_exact':str(envelope[low-1]) if low else None,
             'envelope_at_lower_bound_exact':str(envelope[low]) if low<len(envelope) else None,
             'comparison_budget':3125,'comparison_scope':'3125 is the experimental budget; it is not asserted sufficient for this joint success target.'}
        sensitivity.append(row)
    summary={'status':'completed','model_ids':model_ids,'scale_id':'s1',
             'pair_count':3,'information_terms':3*3125,'prefix_entries_including_zero':3*3126,
             'zero_observation_maximin_success_exact':'2/3','sensitivity':sensitivity,
             'all_boundaries_resolved':all(r['boundary_resolved'] for r in sensitivity),
             'full_budget_envelope_exact':str(envelope[-1]),
             'new_simulation_evaluations':0,'saved_response_records_read':0,
             'new_recommendations':0,'seconds':time.perf_counter()-started,
             'scope':'Necessary information bound for a finite three-model subfamily, not a sufficient budget, a sampling algorithm, or a separation from full parameter recovery.'}
    save(OUTPUT/'summary.json',summary)
    print(json.dumps({'status':'completed','sensitivity':[
        {'eta':r['target_joint_success_exact'],'necessary_budget':r['necessary_budget_lower_bound'],
         'boundary_resolved':r['boundary_resolved']} for r in sensitivity],
         'seconds':summary['seconds'],'new_simulation_evaluations':0}),flush=True)


if __name__=='__main__':
    run()
