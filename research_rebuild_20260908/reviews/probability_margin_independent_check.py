"""Independent analytical reconstruction and exhaustive q<=3 enumeration.

No production mechanism, probability-margin, or dynamic-programming imports.
No simulator observations are generated.
"""
from pathlib import Path
from itertools import combinations
import hashlib
import json
import math
import numpy as np


BASE = Path(__file__).resolve().parents[1]
LEVELS = (.9, .91, .925, .95, .975, .99)
FAMILIES = ('sparse_aligned', 'homoscedastic', 'skew_tail')
OBJECTIVES = [((i/16 + .35*j/16)/1.35,
               ((1-i/16)**2 + .45*j/16)/1.45)
              for i in range(17) for j in range(17)]


def normal_cdf(z):
    return .5 * math.erfc(-z / math.sqrt(2))


def probabilities(family, instance):
    rng = np.random.default_rng(np.random.SeedSequence([190823, instance]))
    amplitude = float(rng.uniform(.32, .58))
    phase = float(rng.uniform(-math.pi, math.pi))
    slope = float(rng.uniform(.05, .18))
    homo_logsd = -.48 + float(rng.uniform(-.05, .05))
    values = []
    for i in range(17):
        for j in range(17):
            u, v = i/16, j/16
            if family == 'homoscedastic':
                mu = -.5 - .5*v + .22*u
                sigma = math.exp(homo_logsd)
            else:
                mu = -.85 + slope*u
                sigma = math.exp(-.1 + amplitude*math.cos(2*math.pi*u+phase) - .9*v)
            z = -mu/sigma
            if family == 'skew_tail':
                p = .8*normal_cdf((z*math.sqrt(1.09)+.5)/.3) + .2*normal_cdf((z*math.sqrt(1.09)-2)/.3)
            else:
                p = normal_cdf(z)
            values.append(p)
    return values


def union_area(indices):
    """Inclusion-exclusion for at most three axis-aligned rectangles."""
    area = 0.0
    for size in range(1, len(indices)+1):
        for subset in combinations(indices, size):
            left = max(OBJECTIVES[k][0] for k in subset)
            bottom = max(OBJECTIVES[k][1] for k in subset)
            area += (-1)**(size+1) * max(0., 1.1-left) * max(0., 1.1-bottom)
    return area


def best_value(eligible):
    # Both objectives increase strictly with v for the same u. The smallest
    # feasible v therefore dominates every other eligible design at that u.
    candidates = []
    eligible = set(eligible)
    for i in range(17):
        column = [17*i+j for j in range(17) if 17*i+j in eligible]
        if column:
            candidates.append(min(column))
    best, selected = 0.0, ()
    for size in range(1, min(3, len(candidates))+1):
        for subset in combinations(candidates, size):
            value = union_area(subset)
            if value > best:
                best, selected = value, subset
    return best, selected, len(candidates)


def main():
    source = BASE/'outputs/probability_margin_planning/margin_cost.json'
    stored = json.loads(source.read_text(encoding='utf-8'))
    keyed = {(r['family'], r['instance'], r['minimum_probability']):r for r in stored['rows']}
    expected = {(f, i, l) for f in FAMILIES for i in range(6) for l in LEVELS}
    assert set(keyed) == expected and len(stored['rows']) == 108
    rows, errors = [], []
    for family in FAMILIES:
        for instance in range(6):
            p = probabilities(family, instance)
            baseline, _, _ = best_value(k for k in range(289) if p[k] >= .9)
            assert baseline > 0
            previous = baseline
            for level in LEVELS:
                record = keyed[(family, instance, level)]
                eligible = [k for k in range(289) if p[k] >= level]
                value, selected, candidate_count = best_value(eligible)
                saved = record['oracle_portfolio_indices']
                assert len(saved) <= 3 and len(saved) == len(set(saved))
                assert all(k in eligible for k in saved)
                diffs = {
                    'optimal_value':abs(value-record['oracle_hypervolume']),
                    'saved_portfolio_value':abs(value-union_area(saved)),
                    'baseline_value':abs(baseline-record['original_oracle_hypervolume']),
                    'ratio':abs(value/baseline-record['oracle_value_ratio']),
                    'loss':abs(baseline-value-record['oracle_value_loss']),
                    'selected_probabilities':max((abs(p[k]-q) for k,q in zip(saved,record['oracle_portfolio_probabilities'])),default=0.)}
                if max(diffs.values()) > 2e-13 or len(eligible) != record['feasible_designs'] or bool(not eligible) != record['oracle_empty']:
                    errors.append({'family':family,'instance':instance,'level':level,'differences':diffs})
                assert value <= previous + 2e-13
                previous = value
                rows.append({'family':family,'instance':instance,'minimum_probability':level,
                             'feasible_designs':len(eligible),'oracle_value':value,'oracle_value_ratio':value/baseline,
                             'candidate_count_after_column_dominance':candidate_count,
                             'max_probability_at_instance':max(p),'differences':diffs})
    summary = []
    for family in FAMILIES:
        for level in LEVELS:
            group = [r for r in rows if r['family']==family and r['minimum_probability']==level]
            matching = next(x for x in stored['summary'] if x['family']==family and x['minimum_probability']==level)
            ratio = sum(r['oracle_value_ratio'] for r in group)/6
            assert abs(ratio-matching['mean_oracle_value_ratio']) < 2e-13
            summary.append({'family':family,'minimum_probability':level,
                            'mean_oracle_value_ratio':ratio,
                            'empty_instances':sum(r['feasible_designs']==0 for r in group)})
    result = {'passed':not errors,'new_simulator_calls':0,'checked_rows':len(rows),
              'method':'Public objective and probability formulas rewritten using math.erfc; seeded instance parameters reconstructed; keep smallest feasible v at each u and exhaustively enumerate every subset of at most three; rectangle union by inclusion-exclusion. No production modules imported.',
              'maximum_candidate_count':max(r['candidate_count_after_column_dominance'] for r in rows),
              'maximum_value_difference':max(r['differences']['optimal_value'] for r in rows),
              'maximum_ratio_difference':max(r['differences']['ratio'] for r in rows),
              'maximum_selected_probability_difference':max(r['differences']['selected_probabilities'] for r in rows),
              'homoscedastic_instance_max_probabilities':[next(r['max_probability_at_instance'] for r in rows if r['family']=='homoscedastic' and r['instance']==i) for i in range(6)],
              'critical_summary':[s for s in summary if (s['family'] in ('sparse_aligned','skew_tail') and s['minimum_probability']==.975) or (s['family']=='homoscedastic' and s['minimum_probability']==.95)],
              'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
              'errors':errors,'summary':summary,
              'scope':'Posthoc analytical description of these six opened instances per family; not an algorithm result, new observations, a confidence claim, or a result for all instances in a mechanism class.'}
    (BASE/'reviews/probability_margin_independent_check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k!='summary'},indent=2))


if __name__ == '__main__':
    main()
