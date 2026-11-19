"""Fresh shared-key Gaussian observations and a prespecified paired summary.

The sampler alone contains the three true coefficient vectors. A learner gets
only an immutable (key, binary64 response) view, never the sampler or cache.
Different SeedSequence inputs separate stream identifiers; they do not prove
independence of a finite pseudorandom generator. Ideal independent Gaussian
variables remain a statistical assumption. Tests must inject a fake source.
"""
from __future__ import annotations

from fractions import Fraction as F
import hashlib
import json
import math
import statistics

import numpy as np
from scipy.stats import beta as beta_distribution

METHODS = ('existing_fixed_order', 'greedy_information_order', 'full_domain')
VIEWS = ((METHODS[0],960), (METHODS[1],960), (METHODS[2],3125))
BUDGETS = (960,3125)
RHOS = ('1/2', '4/5', '9/10', '1')
NAMESPACE = (20260910, 1500910)
CP_KEY = 'pointwise_95_clopper_pearson_interval'
PRIMARY_RHO = '9/10'
PRIMARY_FAMILY_ERROR = F(1, 20)


def _exact(value):
    if isinstance(value, F):
        return value
    if type(value) in (int, str):
        return F(value)
    raise TypeError('Public inputs must be exact Fraction, integer or rational strings')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


class SharedResponseCache:
    """One fresh world/replication cache; draw once in sorted union-key order.

    ``normal_source`` is a test-only callable. Its use is recorded and the
    formal runner must require ``numpy_generator_standard_normal``. Merely
    constructing the default generator does not draw any observations.

    A failed scalar draw is consumed and permanently disables this cache;
    there is no automatic retry. The caller must persist a reservation before
    calling draw_next, then persist its returned record before the next call.
    """

    def __init__(self, features, scales, orders, world_index, replication, *,
                 normal_source=None):
        self._features = tuple(tuple(_exact(x) for x in row) for row in features)
        self._scales = tuple(_exact(x) for x in scales)
        _require(self._features and len(self._features) == len(self._scales)
                 and all(len(row) == 6 and row[0] == 1 for row in self._features),
                 'Require six public features and one known scale for every design')
        _require(all(s > 0 for s in self._scales), 'Known relative scales must be strictly positive')
        _require(type(world_index) is int and 0 <= world_index < 3
                 and type(replication) is int and 0 <= replication < 64,
                 'Use a prescribed world and new replication identity')
        _require(len(self._features) == 3125, 'Require the full 3125-design domain')
        _require(set(orders) == set(METHODS), 'Supply exactly the three authenticated views')
        order_copy = {m: tuple(orders[m]) for m in METHODS}
        for method, n in VIEWS:
            keys = order_copy[method]
            _require(len(keys) == n and len(set(keys)) == n
                     and all(type(k) is int and 0 <= k < 3125 for k in keys),
                     'Each fixed view must contain its declared distinct design keys')
        _require(order_copy['full_domain'] == tuple(range(3125)),
                 'Full-domain accumulation must follow ascending design keys')
        self._orders = order_copy
        self._used_views = set()
        self.world_index, self.replication = world_index, replication
        self.union_keys = tuple(sorted(set().union(*map(set, order_copy.values()))))
        self._authorized_keys = frozenset(self.union_keys)
        self.seed_entropy = (*NAMESPACE, world_index, replication)
        self.stream_id = hashlib.sha256(json.dumps(list(self.seed_entropy), separators=(',', ':')).encode()).hexdigest()
        self._responses = {}
        self._used_keys = set()
        self._method_reads = set()
        self._global_reads = set()
        self._prefix_views = 0
        self._view_response_reads = 0
        self._scalar_calls = 0
        self._successful_draws = 0
        self._failed = False
        self._failed_key = None
        if normal_source is None:
            self._generator = np.random.Generator(np.random.PCG64(np.random.SeedSequence(self.seed_entropy)))
            self._normal = self._generator.standard_normal
            self.normal_source = 'numpy_generator_standard_normal'
        else:
            if not callable(normal_source):
                raise TypeError('A test-only normal source must be callable')
            self._generator = None
            self._normal = normal_source
            self.normal_source = 'injected_test_source'

    @property
    def next_key(self):
        if self._failed:
            raise RuntimeError('A scalar draw failed; preserve this cache and do not retry')
        if self._successful_draws == len(self.union_keys):
            raise StopIteration('Every authorized union key has already been generated')
        return self.union_keys[self._successful_draws]

    @property
    def complete(self):
        return not self._failed and self._successful_draws == len(self.union_keys)

    def counts(self):
        return {'scalar_calls_attempted': self._scalar_calls, 'scalar_draws_completed': self._successful_draws,
                'authorized_union_key_count': len(self.union_keys),
                'prefix_views_created': self._prefix_views,
                'view_response_reads': self._view_response_reads,
                'unique_method_key_reads': len(self._method_reads),
                'repeated_budget_view_reads': self._view_response_reads - len(self._method_reads),
                'distinct_cached_keys_returned': len(self._global_reads),
                'failed': self._failed, 'failed_key': self._failed_key,
                'new_scalar_responses': self._successful_draws}

    def draw_next(self):
        return self.draw(self.next_key)

    def draw(self, key):
        if self._failed:
            raise RuntimeError('A scalar draw failed; no retry or reuse is permitted')
        _require(type(key) is int and key in self._authorized_keys, 'Unauthorized candidate key')
        _require(key not in self._used_keys, 'A response for this candidate key was already generated or attempted')
        _require(key == self.next_key, 'Responses must be generated in the prescribed ascending union-key order')
        self._used_keys.add(key)
        self._scalar_calls += 1
        try:
            z = float(self._normal())
            _require(math.isfinite(z), 'The scalar normal source returned a nonfinite value')
            # True model values occur only inside this sampling operation.
            intercept = (F(-11, 20), F(-2, 5), F(-3, 10))[self.world_index]
            coefficients = (intercept, F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50))
            mean = sum((x * b for x, b in zip(self._features[key], coefficients)), F(0))
            # All three prespecified worlds have true variance multiplier one.
            response = float(mean) + float(self._scales[key]) * z
            _require(math.isfinite(response), 'The machine Gaussian response is nonfinite')
        except BaseException:
            self._failed, self._failed_key = True, key
            raise
        self._responses[key] = response
        self._successful_draws += 1
        return {'world_index': self.world_index, 'replication': self.replication, 'key': key,
                'scalar_call_index': self._scalar_calls, 'seed_entropy': list(self.seed_entropy),
                'stream_id': self.stream_id,
                'bit_generator': 'PCG64' if self.normal_source == 'numpy_generator_standard_normal' else None,
                'normal_source': self.normal_source,
                'standard_normal_hex': z.hex(), 'response_hex': response.hex(),
                'new_scalar_calls': 1, 'cumulative_scalar_calls': self._scalar_calls,
                'generation_order': 'ascending_authorized_union_key',
                'machine_response_rule': 'float(exact_dot_product_mean)+float(exact_known_scale)*binary64_standard_normal',
                'randomness_scope': 'ideal independence is an assumption; separate pseudorandom stream identifiers are not its proof'}

    def prefix_view(self, method, budget):
        _require(type(budget) is int and (method,budget) in VIEWS and (method,budget) not in self._used_views,
                 'Only an authorized method and prespecified prefix budget may be read')
        if not self.complete:
            raise RuntimeError('Generate and persist the complete authorized union before exposing method prefixes')
        self._used_views.add((method,budget))
        keys = self._orders[method]
        # This tuple has no cache reference, truth, other method keys or future keys.
        view = tuple((key, self._responses[key]) for key in keys)
        self._prefix_views += 1
        self._view_response_reads += len(view)
        self._method_reads.update((method, key) for key in keys)
        self._global_reads.update(keys)
        return view


def exact_conditional_pvalue(greedy_only, existing_only):
    """Two-sided exact McNemar/binomial test, conditional on discordance."""
    if any(type(k) is not int or k < 0 for k in (greedy_only, existing_only)):
        raise ValueError('Discordant counts must be nonnegative integers')
    total = greedy_only + existing_only
    if total == 0:
        return F(1)
    tail = sum(math.comb(total, k) for k in range(min(greedy_only, existing_only) + 1))
    return min(F(1), F(2 * tail, 2**total))


def holm_adjust(pvalues, alpha=PRIMARY_FAMILY_ERROR):
    """Exact Holm adjusted p values, returned in the original order."""
    values = tuple(_exact(p) for p in pvalues)
    alpha = _exact(alpha)
    _require(values and all(0 <= p <= 1 for p in values) and 0 < alpha < 1,
             'Use a nonempty probability family and a valid exact familywise level')
    result = [None] * len(values)
    previous = F(0)
    for rank, index in enumerate(sorted(range(len(values)), key=lambda i: (values[i], i))):
        previous = max(previous, min(F(1), (len(values) - rank) * values[index]))
        result[index] = {'adjusted_p_exact': str(previous), 'reject': previous <= alpha,
                         'sorted_rank': rank + 1}
    return result


def _binomial_entry(count, n=64):
    return {'count': count, 'replications': n, 'proportion': count / n,
            CP_KEY: [0.0 if count == 0 else float(beta_distribution.ppf(.025, count, n-count+1)),
                     1.0 if count == n else float(beta_distribution.ppf(.975, count+1, n-count))]}


def _moments(values):
    values = tuple(float(v) for v in values)
    _require(values and all(math.isfinite(v) for v in values), 'Invalid descriptive numeric values')
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return {'mean': statistics.fmean(values), 'sample_standard_deviation': sd,
            'pointwise_monte_carlo_standard_error': sd / math.sqrt(len(values)),
            'minimum': min(values), 'maximum': max(values)}


def _mean_exact(values):
    values = tuple(F(v) for v in values)
    return str(sum(values, F(0)) / len(values))


def summarize_results(rows):
    """Complete 576-row fresh panel; six exact paired tests fixed before draws."""
    rows = tuple(rows)
    _require(len(rows) == 576, 'The complete prespecified panel must contain 576 rows')
    expected = {(w, r, n, method) for w in range(3) for r in range(64) for method,n in VIEWS}
    index = {}; world_references = {}
    for row in rows:
        key = row['world_index'], row['replication'], row['budget'], row['method']
        _require(all(type(x) is int for x in key[:3]) and key in expected and key not in index,
                 'Duplicate or unauthorized world/replication/budget/method identity')
        for flag in ('unsafe', 'empty', 'empty_parameter_intersection', 'numerical_abstention'):
            _require(type(row[flag]) is bool, 'Outcome and abstention flags must be Boolean')
        _require(type(row['accepted_count']) is int and 0 <= row['accepted_count'] <= 3125,
                 'Invalid complete-domain accepted count')
        _require(type(row['ambiguous_numeric_designs_abstained']) is int
                 and 0 <= row['ambiguous_numeric_designs_abstained'] <= 3125,
                 'Invalid unresolved-design count')
        _require(not row['empty'] or not row['unsafe'], 'An empty recommendation cannot contain an unsafe design')
        _require(not (row['empty_parameter_intersection'] or row['numerical_abstention'])
                 or (row['empty'] and row['accepted_count'] == 0), 'Whole-run abstention contains an acceptance')
        ratio = F(row['relative_hypervolume_exact'])
        hv, loss = F(row['feasible_hypervolume_exact']), F(row['feasible_hypervolume_loss_exact'])
        _require(0 <= ratio <= 1 and hv >= 0 and loss >= 0 and hv + loss > 0
                 and ratio == hv / (hv + loss), 'Exact feasible quality or loss is inconsistent')
        _require(not row['empty'] or hv == 0, 'Empty recommendations have zero feasible hypervolume')
        _require(row['accepted_count'] > 0 or row['empty'], 'A nonempty recommendation requires an accepted design')
        if key[0] in world_references:
            _require(hv + loss == world_references[key[0]], 'All methods and budgets of a world must share one quality reference')
        else:
            world_references[key[0]] = hv + loss
        _require(set(row['safe_quality_success']) == set(RHOS), 'All four quality levels must be retained')
        for rho in RHOS:
            success = row['safe_quality_success'][rho]
            _require(type(success) is bool and success == (not row['empty'] and not row['unsafe'] and ratio >= F(rho)),
                     'Safe quality success must require a nonempty entirely safe recommendation')
        _require(math.isfinite(float(row['inference_seconds'])) and row['inference_seconds'] >= 0,
                 'Inference elapsed time must be finite and nonnegative')
        index[key] = row
    _require(set(index) == expected, 'The complete fixed replication identities were not retained')
    cells, pairs, tests = [], [], []
    for w in range(3):
        for method,n in VIEWS:
            chosen = [index[w, r, n, method] for r in range(64)]
            cell = {'world_index': w, 'budget': n, 'method': method, 'replications': 64}
            for field in ('unsafe', 'empty'):
                cell[field] = _binomial_entry(sum(r[field] for r in chosen))
            unsafe = cell['unsafe']['count']
            cell['unsafe']['pointwise_one_sided_95_upper'] = 1.0 if unsafe == 64 else float(
                beta_distribution.ppf(.95, unsafe+1, 64-unsafe))
            cell['success'] = {rho: _binomial_entry(sum(r['safe_quality_success'][rho] for r in chosen)) for rho in RHOS}
            cell['safe_nonempty_count'] = sum(not r['unsafe'] and not r['empty'] for r in chosen)
            for field in ('empty_parameter_intersection', 'numerical_abstention'):
                cell[field + '_count'] = sum(r[field] for r in chosen)
            cell['ambiguous_numeric_designs_abstained'] = sum(r['ambiguous_numeric_designs_abstained'] for r in chosen)
            for field in ('feasible_hypervolume', 'relative_hypervolume', 'feasible_hypervolume_loss'):
                values = [F(r[field + '_exact']) for r in chosen]
                cell[field + '_statistics'] = _moments(values)
                cell['mean_' + field] = cell[field + '_statistics']['mean']
                cell['mean_' + field + '_exact'] = _mean_exact(values)
            cell['mean_accepted_count'] = statistics.fmean(r['accepted_count'] for r in chosen)
            cell['mean_inference_seconds'] = statistics.fmean(r['inference_seconds'] for r in chosen)
            # Optional per-recommendation numerical totals are not imputed.
            for field in ('nonconverged_design_count', 'missing_finite_lower_count',
                          'reliable_point_evaluations', 'complete_risk_grid_design_count'):
                if all(field in r for r in chosen):
                    _require(all(type(r[field]) is int and r[field] >= 0 for r in chosen), 'Invalid numerical resource count')
                    cell[field + '_total'] = sum(r[field] for r in chosen)
            cell['interval_scope'] = 'pointwise 95% Clopper-Pearson; not simultaneous across the complete table'
            cells.append(cell)

        full = [index[w,r,3125,'full_domain'] for r in range(64)]
        for method,n in VIEWS[:2]:
            prefix = [index[w,r,n,method] for r in range(64)]
            differences = {field: [F(b[field+'_exact'])-F(a[field+'_exact'])
                for a,b in zip(prefix,full)] for field in ('feasible_hypervolume','relative_hypervolume')}
            for rho in RHOS:
                a,b = [x['safe_quality_success'][rho] for x in prefix], [x['safe_quality_success'][rho] for x in full]
                first = sum(y and not x for x,y in zip(a,b))
                second = sum(x and not y for x,y in zip(a,b))
                both = sum(x and y for x,y in zip(a,b))
                pair = {'world_index':w,'prefix_method':method,'prefix_budget':n,'full_budget':3125,
                    'rho':rho,'replications':64,'full_only_success':first,'prefix_only_success':second,
                    'both_success':both,'both_failure':64-first-second-both,
                    'paired_difference_exact':str(F(first-second,64)), 'paired_difference':(first-second)/64,
                    'comparison_role':'primary' if rho==PRIMARY_RHO else 'prespecified_secondary_no_new_hypothesis_test'}
                for field,values in differences.items():
                    pair['paired_'+field+'_difference_exact'] = _mean_exact(values)
                    pair['paired_'+field+'_difference_statistics'] = _moments(values)
                    pair[field+'_worsened_count'] = sum(v<0 for v in values)
                    pair[field+'_equal_count'] = sum(v==0 for v in values)
                    pair[field+'_improved_count'] = sum(v>0 for v in values)
                pairs.append(pair)
                if rho == PRIMARY_RHO:
                    tests.append({k:pair[k] for k in ('world_index','prefix_method','prefix_budget','full_budget','rho',
                        'full_only_success','prefix_only_success')} | {'p_exact':str(exact_conditional_pvalue(first,second))})
    adjustments = holm_adjust([F(t['p_exact']) for t in tests])
    for test,adjustment in zip(tests,adjustments):
        test.update(adjustment)
    return {'cells':cells,'budget_pairs':pairs,'primary_tests':tests,
        'primary_analysis':{'rho':PRIMARY_RHO,'test':'two-sided exact conditional McNemar',
            'family_size':6,'multiplicity':'Holm','family_error_exact':str(PRIMARY_FAMILY_ERROR),
            'secondary_rhos':[r for r in RHOS if r != PRIMARY_RHO],'zero_discordance_p_exact':'1'},
        'summary_scope':'fresh noises for three fixed worlds; two N960 views versus one shared N3125 view',
        'pointwise_interval_scope':'ordinary 95% Clopper-Pearson per condition; not simultaneous over all rows',
        'replication_scope':'192 world/replication identities; three views are paired, not independent samples',
        'risk_scope':'single fixed-N ideal-model delta=.05; not simultaneous across three views or an anytime result'}
