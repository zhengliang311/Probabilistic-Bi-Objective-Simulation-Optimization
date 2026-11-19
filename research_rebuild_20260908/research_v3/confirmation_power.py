"""Finite-sum power planning for the prescribed paired exact McNemar tests.

Rejection boundaries use exact integer arithmetic. Power is the binomial
mixture evaluated in binary64 by SciPy; no observations or Monte Carlo draws
are generated. The planning alternatives are assumptions, not success targets.
"""
from fractions import Fraction as F
from functools import lru_cache
import json
from math import fsum
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import binom


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'outputs/directional_confirmation_design'
CANDIDATE_REPLICATIONS = (64,128,192,256,384,512,640,768,1024)
DISCORDANCES = (F(1,5),F(3,10),F(2,5),F(1,2))
IMPROVEMENTS = (F(1,20),F(1,10),F(3,20))
PLANNING_ALPHA = F(1,60)


@lru_cache(maxsize=None)
def rejection_boundary(discordant, alpha=PLANNING_ALPHA):
    """Largest k for which the two-sided exact p(k, m-k) is <= alpha.

    Return -1 when no count rejects. Otherwise reject X<=k or X>=m-k.
    """
    alpha = F(alpha)
    if type(discordant) is not int or discordant < 0 or not 0 < alpha < 1:
        raise ValueError('Require a nonnegative count and a level strictly between zero and one')
    term, cumulative, boundary = 1,0,-1
    right = alpha.numerator*(1<<discordant)
    for k in range(discordant//2+1):
        cumulative += term
        if 2*cumulative*alpha.denominator > right:
            break
        boundary = k
        term = term*(discordant-k)//(k+1)
    return boundary


def paired_power(replications, discordance, improvement, alpha=PLANNING_ALPHA):
    """Unconditional exact-test power under a paired trinomial alternative."""
    q, delta, alpha = F(discordance),F(improvement),F(alpha)
    if type(replications) is not int or replications < 1 or not 0 < q <= 1 or abs(delta) > q:
        raise ValueError('Require n>=1, 0<q<=1, and |delta|<=q')
    m = np.arange(replications+1)
    boundaries = np.array([rejection_boundary(int(v),alpha) for v in m])
    theta = (q+delta)/(2*q)
    weights = binom.pmf(m,replications,float(q))
    lower_tail = np.zeros(replications+1)
    upper_tail = np.zeros(replications+1)
    eligible = boundaries >= 0
    lower_tail[eligible] = binom.cdf(boundaries[eligible],m[eligible],float(theta))
    upper_tail[eligible] = binom.sf(m[eligible]-boundaries[eligible]-1,m[eligible],float(theta))
    opposite = fsum(map(float,weights*lower_tail))
    positive = fsum(map(float,weights*upper_tail))
    return {'replications_per_world': replications,'discordance_exact': str(q),
            'net_success_improvement_exact': str(delta),
            'new_only_probability_exact': str((q+delta)/2),
            'baseline_only_probability_exact': str((q-delta)/2),
            'conditional_new_only_probability_exact': str(theta),
            'single_test_alpha_exact': str(alpha),
            'two_sided_rejection_power': positive+opposite,
            'positive_improvement_rejection_power': positive,
            'negative_improvement_rejection_power': opposite}


def design():
    rows = [paired_power(n,q,delta) for n in CANDIDATE_REPLICATIONS
            for q in DISCORDANCES for delta in IMPROVEMENTS]
    target = [row for row in rows if row['discordance_exact']=='2/5'
              and row['net_success_improvement_exact']=='1/10']
    eligible = [row for row in target if row['positive_improvement_rejection_power'] >= .9]
    selected = eligible[0] if eligible else None
    n = selected['replications_per_world'] if selected else None
    return {'status': 'completed','method': 'Exact integer rejection regions with a finite binomial mixture',
            'numerical_evaluation': 'SciPy binary64 binomial PMF/CDF/SF; planning power, not an interval certificate',
            'scipy_version': scipy.__version__,'primary_comparisons': 3,
            'confirmation_family_error_exact': '1/20','confirmation_multiplicity': 'Holm',
            'planning_single_test_alpha_exact': str(PLANNING_ALPHA),
            'selection_rule': 'Smallest prescribed candidate n with positive-improvement rejection power >= 0.90 at delta=0.10 and q=0.40, using the two-sided exact test',
            'candidate_replications': list(CANDIDATE_REPLICATIONS),
            'recommended_replications_per_world': n,'selected_planning_case': selected,
            'paired_worlds': 3,'observations_per_replication_per_method': 3125,
            'planned_unique_simulation_evaluations': None if n is None else 3*n*3125,
            'paired_observation_sharing': 'Both methods use the same new observations within each replication',
            'rows': rows,'new_simulation_evaluations': 0,'random_draws': 0,
            'scope': 'Planning assumptions do not introduce a new performance success criterion. Single-test power is a conservative planning value for Holm, not joint power for all three comparisons. Development discordances 13/0, 16/1, 10/0 are background only; no observed zero is assumed to be a zero probability.'}


def run():
    result = design()
    OUTPUT.mkdir(parents=True,exist_ok=False)
    with (OUTPUT/'power.json').open('x',encoding='utf-8') as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({key:result[key] for key in
        ('status','recommended_replications_per_world','selected_planning_case','planned_unique_simulation_evaluations')},ensure_ascii=False))


if __name__ == '__main__':
    run()
