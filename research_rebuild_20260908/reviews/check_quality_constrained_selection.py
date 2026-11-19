"""Independent quadratic DP and S-only sample-count reconstruction."""
from fractions import Fraction as F
from functools import lru_cache
from math import lcm
import json
import numpy as np

from check_predictive_validation_diagnostic import ROOT, read, strip_area
from check_predictive_validation_development import sqrt_enclosure

OUTPUT = ROOT / 'outputs/quality_constrained_selection'


@lru_cache(maxsize=3)
def context(scale):
    public = read(ROOT / f'outputs/model_structure_panel/public/{scale}.json.gz')
    geometry = read(ROOT / f'outputs/split_validation_geometry/{scale}_geometry.json.gz')
    factors = read(ROOT / f'outputs/split_validation_geometry/{scale}_factors.json.gz')['rows']
    objectives = [[F(v) for v in row] for row in public['objectives']]
    unit = lcm(*(v.denominator for row in objectives for v in row))
    covariance = [[F(a) + F(b) for a, b in zip(s, v)] for s, v in
                 zip(geometry['selection_inverse_exact'], geometry['validation_inverse_exact'])]
    return {'features': [[F(v) for v in row] for row in public['features']],
            'offsets': list(map(F, public['offsets'])), 'scales': list(map(F, public['scales'])),
            'coords': [[int(v * unit) for v in row] for row in objectives], 'unit': unit,
            'covariance': np.array(covariance, dtype=float),
            'margins': np.array([float(F(row['validation_factor_interval'][1])) for row in factors])}


def quadratic_optimum(coords, keys, unit):
    """Exact O(3m^2) DP on the canonical skyline; no hull implementation."""
    frontier, best_second = [], unit + 1
    for key in sorted(keys, key=lambda k: (*coords[k], k)):
        if coords[key][1] < best_second:
            frontier.append(key)
            best_second = coords[key][1]
    best, previous = (0, ()), [None] * len(frontier)
    for size in range(1, 4):
        current = [None] * len(frontier)
        for j, key in enumerate(frontier):
            x, y = coords[key]
            if size == 1:
                candidate = ((unit - x) * (unit - y), (key,))
            else:
                alternatives = [(state[0] + (unit - x) * (coords[frontier[i]][1] - y),
                                 tuple(sorted(state[1] + (key,))))
                                for i, state in enumerate(previous[:j]) if state is not None]
                if not alternatives:
                    continue
                candidate = min(alternatives, key=lambda a: (-a[0], a[1]))
            current[j] = candidate
            if candidate[0] > best[0] or candidate[0] == best[0] and candidate[1] < best[1]:
                best = candidate
        previous = current
    return F(best[0], unit * unit), best[1]


def reconstruct_S(context, source):
    stats = source['statistics']
    middle = lambda pair: (F(pair[0]) + F(pair[1])) / 2
    beta = [middle(pair) for pair in stats['coefficient_estimate_intervals']]
    sse = middle(stats['sse_interval'])
    sigma_lo, sigma_hi = sqrt_enclosure(sse / 776)
    eligible, ambiguous = [], []
    z_plus = F('1.281551565545')
    for key, (phi, offset, scale) in enumerate(zip(context['features'], context['offsets'], context['scales'])):
        mu = offset + sum((b * p for b, p in zip(beta, phi)), F(0))
        lo, hi = mu + z_plus * scale * sigma_lo, mu + z_plus * scale * sigma_hi
        if hi <= 0:
            eligible.append(key)
        elif lo <= 0:
            ambiguous.append(key)
    return beta, sse, eligible, ambiguous


def counts_from_S(context, beta, sse, index):
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20260923, 34, index, 0])))
    qs = rng.chisquare(776, 2048)
    qv = rng.chisquare(2337, 2048)
    z = rng.standard_normal((2048, 6))
    sigma = np.sqrt(float(sse) / qs)
    errors = (np.linalg.cholesky(context['covariance']) @ z.T).T
    coefficients = np.array(beta, dtype=float) + sigma[:, None] * errors
    validation_scale = sigma * np.sqrt(qv / 2337)
    risk = coefficients @ np.array(context['features'], dtype=float).T
    risk += np.array(context['offsets'], dtype=float)
    risk += validation_scale[:, None] * context['margins']
    return np.count_nonzero(risk <= 0, axis=0)


def check_selection(index, record):
    model = f'g{index // 3}_s{index % 3}'
    ctx = context(f's{index % 3}')
    source = read(ROOT / f'outputs/split_validation_development/models/{model}/rep00/selection.json')
    assert record['model_id'] == source['model_id'] == model
    assert record['model_index'] == source['model_index'] == index
    assert record['replication'] == source['replication'] == 0 and source['degrees'] == 776
    assert record['seed_entropy'] == [20260923, 34, index, 0]
    beta, sse, eligible, ambiguous = reconstruct_S(ctx, source)
    reference = record['reference']
    assert list(map(F, reference['beta_midpoint_exact'])) == beta
    assert F(reference['sse_midpoint_exact']) == sse
    assert reference['estimated_feasible_count'] == len(eligible)
    assert reference['numerically_ambiguous_keys_excluded'] == ambiguous
    lo, hi = sqrt_enclosure(sse / 776)
    saved_lo, saved_hi = map(F, reference['sigma_interval'])
    assert saved_lo <= lo <= hi <= saved_hi
    h_s, h_s_keys = quadratic_optimum(ctx['coords'], eligible, ctx['unit'])
    assert F(reference['h_s_exact']) == F(record['h_s_exact']) == h_s
    assert reference['estimated_optimal_keys'] == list(h_s_keys)
    tau = F(9, 10) * h_s
    assert F(record['tau_exact']) == tau
    checks = 1
    if h_s == 0:
        assert record['selected_keys'] == [] and record['k'] is None
        assert record['counts']['working_predictive_draws'] == record['counts']['predictive_risk_calculations'] == 0
        assert record['exact_hv_optimizations'] == 0
        threshold = None
    else:
        pass_counts = counts_from_S(ctx, beta, sse, index)
        threshold = record['k']
        assert isinstance(threshold, int) and 0 <= threshold <= 2048
        active = np.flatnonzero(pass_counts >= threshold).tolist()
        value, keys = quadratic_optimum(ctx['coords'], active, ctx['unit'])
        checks += 1
        assert value >= tau
        assert value == F(record['hypervolume_exact'])
        assert list(keys) == record['selected_keys']
        assert record['selected_pass_counts'] == [int(pass_counts[k]) for k in keys]
        assert record['selected_min_pass_count'] == min(pass_counts[k] for k in keys) == threshold
        if threshold < 2048:
            above, _ = quadratic_optimum(ctx['coords'], np.flatnonzero(pass_counts >= threshold + 1).tolist(), ctx['unit'])
            checks += 1
            assert above < tau and record['next_threshold_infeasible'] is True
        else:
            assert record['next_threshold_infeasible'] is None
        trace = record['search_trace']
        assert len(trace) == len({row['k'] for row in trace}) == record['exact_hv_optimizations']
        for row in trace:
            assert row['eligible_count'] == int(np.count_nonzero(pass_counts >= row['k']))
            assert all(pass_counts[k] >= row['k'] for k in row['optimizer_keys'])
            hv = F(strip_area(ctx['coords'], row['optimizer_keys'], ctx['unit']), ctx['unit'] ** 2)
            assert hv == F(row['hypervolume_exact'])
            assert row['meets_target'] == (hv >= tau)
        assert record['counts']['working_predictive_draws'] == 2048
        assert record['counts']['predictive_risk_calculations'] == 2048 * 3125
    counts = record['counts']
    assert counts['saved_S_snapshots_read'] == counts['reference_HV_optimizations'] == counts['new_preselections'] == 1
    assert counts['point_estimated_risk_calculations'] == 3125
    assert counts['selection_HV_optimizations'] == record['exact_hv_optimizations']
    for key in ['new_simulation_evaluations', 'raw_response_records_read', 'new_statistical_fits', 'V_statistics_read', 'new_P_calibrations', 'new_validated_recommendations']:
        assert counts[key] == 0
    return {'model_id': model, 'status': 'passed', 'h_s_exact': str(h_s), 'k': threshold,
            'selected_keys': record['selected_keys'], 'independent_quadratic_optimizations': checks,
            'recreated_predictive_draws': 0 if h_s == 0 else 2048}, counts


def capacity(ctx, keys, truth):
    feasible = set(truth['feasible_keys'])
    assert not truth['uncertain_keys'] and truth['optimum_lower_exact'] == truth['optimum_upper_exact']
    optimum = F(truth['optimum_lower_exact'])
    keep = [key for key in keys if key in feasible]
    area = lambda selected: F(strip_area(ctx['coords'], selected, ctx['unit']), ctx['unit'] ** 2)
    value, full = area(keep), area(keys)
    safe = set(keys) <= feasible
    return {'keys': keys, 'feasible_keys': keep, 'all_safe': safe, 'empty': not keys,
            'hypervolume_exact': str(full), 'feasible_hypervolume_exact': str(value),
            'true_optimum_exact': str(optimum), 'quality_capacity_ratio_exact': str(value / optimum),
            'has_90_percent_quality_capacity': bool(keys) and value >= F(9, 10) * optimum,
            'already_safe_90_percent_quality': bool(keys) and safe and value >= F(9, 10) * optimum}


def main():
    saved_selections = read(OUTPUT / 'selection_summary.json')
    assert saved_selections['status'] == 'completed' and saved_selections['completed_models'] == 9
    checked, counts, records = [], [], []
    for index in range(9):
        model = f'g{index // 3}_s{index % 3}'
        record = read(OUTPUT / 'models' / model / 'selection.json')
        assert record == saved_selections['models'][index]
        result, count = check_selection(index, record)
        checked.append(result)
        counts.append(count)
        records.append(record)
        print(json.dumps({k: result[k] for k in ['model_id', 'status', 'k', 'selected_keys']}, ensure_ascii=False), flush=True)
    truths = {row['model_id']: row for row in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    summary = read(OUTPUT / 'summary.json')
    saved_trace = read(OUTPUT / 'saved_search_capacity_diagnosis.json')
    assert saved_trace['status'] == 'completed'
    methods = ('quality_constrained', 'old_split', 'old_predictive_HV')
    evaluations = []
    traced_portfolios, traced_entries, trace_good, trace_failed_good = 0, 0, 0, 0
    for index, record in enumerate(records):
        model = record['model_id']
        old_split = read(ROOT / f'outputs/split_validation_development/models/{model}/rep00/selection.json')['selected_keys']
        old_predictive = read(ROOT / f'outputs/predictive_validation_development/models/{model}/rep00/selection.json')['selected_keys']
        saved = read(OUTPUT / 'models' / model / 'capacity_evaluation.json')
        assert saved == summary['models'][index]
        derived = {}
        for method, keys in zip(methods, [record['selected_keys'], old_split, old_predictive]):
            derived[method] = capacity(context(f's{index % 3}'), keys, truths[model])
            assert saved[method] == derived[method]
        optimum = F(truths[model]['optimum_lower_exact'])
        assert F(saved['h_s_to_true_optimum_ratio_exact']) == F(record['h_s_exact']) / optimum
        assert F(saved['tau_to_true_optimum_ratio_exact']) == F(record['tau_exact']) / optimum
        evaluations.append(derived)
        checked[index]['quality_capacity_ratio_exact'] = derived['quality_constrained']['quality_capacity_ratio_exact']
        checked[index]['has_90_percent_quality_capacity'] = derived['quality_constrained']['has_90_percent_quality_capacity']
        checked[index]['all_safe'] = derived['quality_constrained']['all_safe']
        checked[index]['h_s_to_true_optimum_ratio_exact'] = saved['h_s_to_true_optimum_ratio_exact']
        trace_row = saved_trace['models'][index]
        assert trace_row['model_id'] == model
        grouped = {}
        for entry in record['search_trace']:
            grouped.setdefault(tuple(entry['optimizer_keys']), []).append(entry['k'])
        assert trace_row['unique_saved_portfolios'] == len(grouped)
        assert len(trace_row['saved_portfolios']) == len(grouped)
        best = F(0)
        for entry in trace_row['saved_portfolios']:
            keys = entry['keys']
            assert entry['saved_search_thresholds'] == grouped.pop(tuple(keys))
            traced = capacity(context(f's{index % 3}'), keys, truths[model])
            for key in ('all_safe', 'feasible_keys', 'quality_capacity_ratio_exact', 'has_90_percent_quality_capacity'):
                assert entry[key] == traced[key]
            best = max(best, F(traced['quality_capacity_ratio_exact']))
        assert not grouped
        has_alternative = best >= F(9, 10)
        current_good = derived['quality_constrained']['has_90_percent_quality_capacity']
        assert trace_row['current_has_90_percent_quality_capacity'] == current_good
        assert F(trace_row['best_saved_quality_capacity_ratio_exact']) == best
        assert trace_row['has_90_percent_capacity_alternative'] == has_alternative
        traced_portfolios += trace_row['unique_saved_portfolios']
        traced_entries += len(record['search_trace'])
        trace_good += has_alternative
        trace_failed_good += has_alternative and not current_good
    for method in methods:
        expected = {'quality_capacity_90': sum(row[method]['has_90_percent_quality_capacity'] for row in evaluations),
                    'already_safe_quality_90': sum(row[method]['already_safe_90_percent_quality'] for row in evaluations),
                    'unsafe_preselections': sum(not row[method]['all_safe'] for row in evaluations)}
        assert summary['totals'][method] == expected
    assert summary['selection_counts'] == saved_selections['counts']
    for key, value in summary['selection_counts'].items():
        assert sum(count[key] for count in counts) == value
    assert saved_trace['models_with_saved_90_percent_capacity'] == trace_good
    assert saved_trace['currently_failing_models_with_saved_90_percent_capacity'] == trace_failed_good
    assert saved_trace['counts']['saved_search_entries'] == traced_entries
    assert saved_trace['counts']['unique_saved_portfolios_evaluated'] == traced_portfolios
    assert all(saved_trace['counts'][key] == 0 for key in ('new_simulation_evaluations', 'new_predictive_draws', 'V_statistics_read', 'new_preselections', 'new_validated_recommendations'))
    result = {'status': 'passed', 'models': checked,
        'independently_recreated_point_estimated_risks': 28125,
        'independently_recreated_working_predictive_draws': sum(row['recreated_predictive_draws'] for row in checked),
        'independently_recreated_predictive_risk_calculations': 3125 * sum(row['recreated_predictive_draws'] for row in checked),
        'independent_quadratic_HV_optimizations': sum(row['independent_quadratic_optimizations'] for row in checked),
        'independently_evaluated_portfolios': 27,
        'independently_evaluated_saved_trace_portfolios': traced_portfolios,
        'checked_saved_search_entries': traced_entries,
        'models_with_saved_90_percent_capacity': trace_good,
        'currently_failing_models_with_saved_90_percent_capacity': trace_failed_good,
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'V_statistics_read': 0,
        'statistical_fits': 0, 'new_P_calibrations': 0, 'new_validated_recommendations': 0,
        'method': 'Rational S midpoint risk and square-root enclosure; independently recreated shared QS/QV/Z; exact quadratic skyline DP for H_S, k and k+1, then rectangle-strip feasible-subset HV.',
        'scope': 'Independent numerical check of a development selection proxy and perfect-safe-deletion capacity; not actual validation or algorithm confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
