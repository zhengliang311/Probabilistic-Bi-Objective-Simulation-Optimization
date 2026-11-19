"""Maximize the least predictive pass count subject to an exact HV target."""
from fractions import Fraction as F
from numbers import Integral

from .budget_hypervolume import optimal_hypervolume


def select_by_minimum_pass_count(objectives, pass_counts, draws, h_s, rho=F(9, 10)):
    """Use every design; maximize minimum count, then capacity-three HV.

    The existing optimizer resolves portfolio ties on its nondominated frontier.
    Trace entries correspond one-for-one to actual exact-HV optimizations.
    """
    objectives, counts = tuple(objectives), tuple(pass_counts)
    h_s, rho = F(h_s), F(rho)
    if (not isinstance(draws, Integral) or isinstance(draws, bool) or draws <= 0
            or len(counts) != len(objectives) or h_s < 0 or not 0 < rho <= 1
            or any(not isinstance(c, Integral) or isinstance(c, bool)
                   or not 0 <= c <= draws for c in counts)):
        raise ValueError('Require aligned integer pass counts, positive draws and a valid exact HV target')
    counts, draws = tuple(map(int, counts)), int(draws)
    tau = rho*h_s
    result = {'selected_keys': [], 'k': None, 'tau_exact': str(tau),
              'h_s_exact': str(h_s), 'hypervolume_exact': '0',
              'selected_min_pass_count': None, 'search_trace': [],
              'exact_hv_optimizations': 0, 'next_threshold_infeasible': None}
    if h_s == 0:
        return result
    evaluated = {}

    def evaluate(k):
        if k not in evaluated:
            eligible = [key for key, count in enumerate(counts) if count >= k]
            value, keys = optimal_hypervolume(objectives, eligible, capacity=3)
            evaluated[k] = value, keys
            result['search_trace'].append({'k': k, 'eligible_count': len(eligible),
                'hypervolume_exact': str(value), 'meets_target': value >= tau,
                'optimizer_keys': list(keys)})
        return evaluated[k]

    if evaluate(0)[0] < tau:
        raise ValueError('The S-reference target exceeds the full-domain capacity-three HV')
    # draws+1 is an infeasible sentinel: its candidate set is empty and tau>0.
    lower, upper = 0, draws+1
    while upper-lower > 1:
        middle = (lower+upper)//2
        if evaluate(middle)[0] >= tau:
            lower = middle
        else:
            upper = middle
    value, selected = evaluate(lower)
    minimum = min(counts[key] for key in selected)
    if minimum != lower:
        raise ArithmeticError('The returned portfolio contradicts the maximal feasible threshold')
    next_infeasible = None if lower == draws else evaluate(lower+1)[0] < tau
    result.update(selected_keys=list(selected), k=lower, hypervolume_exact=str(value),
                  selected_min_pass_count=minimum, next_threshold_infeasible=next_infeasible,
                  exact_hv_optimizations=len(evaluated))
    return result
