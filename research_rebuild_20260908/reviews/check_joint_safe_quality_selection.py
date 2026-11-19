"""Independent joint parameter/V replay and quadratic integer reference HV."""
from fractions import Fraction as F
from functools import lru_cache
import json
import math

import numpy as np

from check_predictive_validation_diagnostic import ROOT, read, strip_area
from check_quality_constrained_selection import capacity

OUTPUT = ROOT / 'outputs/joint_safe_quality_selection'


@lru_cache(maxsize=3)
def context(scale):
    public = read(ROOT / f'outputs/model_structure_panel/public/{scale}.json.gz')
    geometry = read(ROOT / f'outputs/split_validation_geometry/{scale}_geometry.json.gz')
    factors = read(ROOT / f'outputs/split_validation_geometry/{scale}_factors.json.gz')['rows']
    rational_objectives = [[F(value) for value in row] for row in public['objectives']]
    unit = math.lcm(*(v.denominator for row in rational_objectives for v in row))
    separate_denominator = math.lcm(*(row[0].denominator for row in rational_objectives)) * math.lcm(*(row[1].denominator for row in rational_objectives))
    coords = [[int(v * unit) for v in row] for row in rational_objectives]
    xy = np.array(coords, dtype=np.int64)
    matrix = lambda rows: np.array([[float(F(value)) for value in row] for row in rows])
    assert geometry['selection_degrees'] == 776 and geometry['validation_degrees'] == 2337
    assert [row['key'] for row in factors] == list(range(3125))
    return {'features': matrix(public['features']),
            'offsets': np.array([float(F(value)) for value in public['offsets']]),
            'scales': np.array([float(F(value)) for value in public['scales']]),
            'cs': matrix(geometry['selection_inverse_exact']),
            'cv': matrix(geometry['validation_inverse_exact']),
            'margins': np.array([float(F(row['validation_factor_interval'][1])) for row in factors]),
            'coords': coords, 'xy': xy, 'unit': unit, 'separate_denominator': separate_denominator,
            'order': np.lexsort((np.arange(len(coords)), xy[:, 1], xy[:, 0]))}


def quadratic_area(ctx, feasible):
    """Capacity-three optimum by two explicit O(m^2) DP transitions."""
    ordered = ctx['order'][feasible[ctx['order']]]
    if not len(ordered):
        return 0
    y_all = ctx['xy'][ordered, 1]
    previous_min = np.r_[ctx['unit'] + 1, np.minimum.accumulate(y_all)[:-1]]
    frontier = ordered[y_all < previous_min]
    x, y = ctx['xy'][frontier].T
    width = ctx['unit'] - x
    previous = width * (ctx['unit'] - y)
    best = int(previous.max())
    increments = (y[:, None] - y[None, :]) * width[None, :]
    predecessors = np.triu(np.ones((len(x), len(x)), dtype=bool), 1)
    for _ in (2, 3):
        valid = predecessors & (previous[:, None] >= 0)
        previous = np.where(valid, previous[:, None] + increments, -1).max(axis=0)
        best = max(best, int(previous.max()))
    return best


def exact_summary(values, denominator=1):
    values = np.asarray(values, dtype=np.int64)
    size, total = len(values), int(values.sum())
    squares = sum(int(v) ** 2 for v in values)
    mean = F(total, size * denominator)
    se2 = F(size * squares - total * total, size ** 2 * (size - 1) * denominator ** 2)
    return {'mean_exact': str(mean), 'mean': float(mean),
            'standard_error_squared_exact': str(se2), 'standard_error': math.sqrt(float(se2))}


@lru_cache(maxsize=9)
def source_inputs(index):
    model = f'g{index // 3}_s{index % 3}'
    source = read(ROOT / f'outputs/split_validation_development/models/{model}/rep00/selection.json')
    old = read(ROOT / f'outputs/quality_constrained_selection/models/{model}/selection.json')
    assert (source['model_id'], source['model_index'], source['replication'], source['degrees']) == (model, index, 0, 776)
    middle = lambda pair: (F(pair[0]) + F(pair[1])) / 2
    stats = source['statistics']
    beta_exact = [middle(pair) for pair in stats['coefficient_estimate_intervals']]
    sse_exact = middle(stats['sse_interval'])
    beta = np.array(list(map(float, beta_exact)))
    sse = float(sse_exact)
    candidates = sorted(set(tuple(sorted(row['optimizer_keys'])) for row in old['search_trace']))
    assert tuple(old['selected_keys']) in candidates
    return model, beta, sse, candidates, old['selected_keys'], beta_exact, sse_exact


def replay(index, stage, draws, candidates):
    """One common parameter draw and future-V draw per row for every P."""
    model, beta, sse, _, _, _, _ = source_inputs(index)
    ctx = context(f's{index % 3}')
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20260923, 35, index, stage])))
    qs = rng.chisquare(776, draws)
    qv = rng.chisquare(2337, draws)
    zs = rng.standard_normal((draws, 6))
    zv = rng.standard_normal((draws, 6))
    sigma = np.sqrt(sse / qs)
    theta = beta + sigma[:, None] * (np.linalg.cholesky(ctx['cs']) @ zs.T).T
    beta_v = theta + sigma[:, None] * (np.linalg.cholesky(ctx['cv']) @ zv.T).T
    sigma_v = sigma * np.sqrt(qv / 2337)
    physical_risk = theta @ ctx['features'].T + ctx['offsets']
    physical_risk += sigma[:, None] * (float(F('1.281551565545')) * ctx['scales'])
    feasible = physical_risk <= 0
    reference = np.array([quadratic_area(ctx, row) for row in feasible], dtype=np.int64)
    union = sorted(set(key for keys in candidates for key in keys))
    local = {key: col for col, key in enumerate(union)}
    validation_risk = beta_v @ ctx['features'][union].T + ctx['offsets'][union]
    validation_risk += sigma_v[:, None] * ctx['margins'][union]
    accepted = validation_risk <= 0
    rows, events = [], []
    for keys in candidates:
        positions = [local[key] for key in keys]
        passed = accepted[:, positions]
        codes = np.zeros(draws, dtype=np.int64)
        for bit in range(len(keys)):
            codes += passed[:, bit].astype(np.int64) << bit
        areas = np.array([strip_area(ctx['coords'], [key for bit, key in enumerate(keys) if mask & (1 << bit)], ctx['unit'])
                          for mask in range(1 << len(keys))], dtype=np.int64)[codes]
        empty = ~passed.any(axis=1)
        unsafe = (passed & ~feasible[:, list(keys)]).any(axis=1)
        success = (reference > 0) & ~empty & ~unsafe & (10 * areas >= 9 * reference)
        rows.append({'keys': list(keys), 'success_count': int(success.sum()),
                     'empty_count': int(empty.sum()), 'unsafe_count': int(unsafe.sum()),
                     'acceptance_pattern_counts': np.bincount(codes, minlength=1 << len(keys)).tolist(),
                     'success_probability': exact_summary(success),
                     'mean_retained_HV': exact_summary(areas, ctx['unit'] ** 2)})
        events.append(success)
    return {'model_id': model, 'draws': draws, 'union_keys': union, 'rows': rows, 'events': events,
            'reference_HV_numerators': reference, 'area_denominator': ctx['unit'] ** 2,
            'zero_reference_count': int(np.count_nonzero(reference == 0)),
            'reference_HV': exact_summary(reference, ctx['unit'] ** 2),
            'reference_area_min': int(reference.min()), 'reference_area_max': int(reference.max()),
            'reference_optimizations': draws, 'physical_risk_calculations': draws * 3125,
            'validation_risk_calculations': draws * len(union)}


def assert_summary(saved, derived):
    for key in ('mean_exact', 'standard_error_squared_exact'):
        assert F(saved[key]) == F(derived[key])
    for key in ('mean', 'standard_error'):
        assert math.isclose(saved[key], derived[key], rel_tol=1e-14, abs_tol=1e-15)


def check_stage(index, stage, candidates, saved):
    draws = 1024 if stage == 0 else 4096
    model = f'g{index // 3}_s{index % 3}'
    assert (saved['model_id'], saved['model_index'], saved['replication'], saved['status']) == (model, index, 0, 'completed')
    assert saved['draws'] == draws and saved['seed_entropy'] == [20260923, 35, index, stage]
    derived = replay(index, stage, draws, candidates)
    assert saved['union_keys'] == derived['union_keys']
    assert saved['area_denominator'] == context(f's{index % 3}')['separate_denominator']
    scale = derived['area_denominator'] // saved['area_denominator']
    assert scale * saved['area_denominator'] == derived['area_denominator']
    assert np.array_equal(np.array(saved['reference_HV_numerators'], dtype=np.int64) * scale, derived['reference_HV_numerators'])
    assert saved['reference_zero_count'] == derived['zero_reference_count']
    assert len(saved['portfolio_scores']) == len(candidates)
    for record, expected in zip(saved['portfolio_scores'], derived['rows']):
        assert record['keys'] == expected['keys']
        assert record['success_count'] == expected['success_count']
        assert record['unsafe_retention_count'] == expected['unsafe_count']
        assert record['empty_count'] == expected['empty_count']
        assert_summary(record['working_probability'], expected['success_probability'])
    counts = saved['counts']
    assert counts['joint_parameter_future_draws'] == draws
    assert counts['chi_square_draws'] == 2 * draws
    assert counts['standard_normal_scalar_draws'] == 12 * draws
    assert counts['portfolio_event_evaluations'] == draws * len(candidates)
    assert counts['physical_risk_calculations'] == derived['physical_risk_calculations']
    assert counts['validation_risk_calculations'] == derived['validation_risk_calculations']
    assert counts['reference_HV_optimizations'] == derived['reference_optimizations']
    assert counts['new_preselections'] == int(stage == 0)
    for key in ('new_simulation_evaluations', 'raw_response_records_read', 'V_statistics_read', 'new_statistical_fits', 'new_P_calibrations', 'new_validated_recommendations'):
        assert counts[key] == 0
    return derived


def main():
    inputs = read(OUTPUT / 'inputs.json')
    selections = read(OUTPUT / 'selection_summary.json')
    assessments = read(OUTPUT / 'assessment_summary.json')
    assert inputs['status'] == 'all_nine_candidate_families_saved'
    assert len(inputs['models']) == 9
    assert inputs['counts'] == {'saved_S_snapshots_read': 9, 'saved_search_records_read': 9, 'candidate_portfolios': 58}
    for stage in (selections, assessments):
        assert stage['status'] == 'completed' and stage['completed_models'] == 9
    checked, independent = [], {'selection_joint_draws': 0, 'assessment_joint_draws': 0,
        'physical_risk_calculations': 0, 'validation_risk_calculations': 0,
        'reference_HV_optimizations': 0, 'portfolio_event_evaluations': 0}
    all_selections = []
    for index, row in enumerate(inputs['models']):
        model, _, _, candidates, old_keys, beta_exact, sse_exact = source_inputs(index)
        assert (row['model_id'], row['model_index'], row['replication']) == (model, index, 0)
        assert row['candidate_portfolios'] == list(map(list, candidates))
        assert row['old_selected_keys'] == old_keys
        assert list(map(F, row['beta_S_exact'])) == beta_exact and F(row['SSE_S_exact']) == sse_exact
        selection = read(OUTPUT / 'models' / model / 'selection.json')
        assert {k: v for k, v in selection.items() if k != 'reference_HV_numerators'} == selections['models'][index]
        train = check_stage(index, 0, candidates, selection)
        chosen = min(range(len(candidates)), key=lambda j: (-train['rows'][j]['success_count'], candidates[j]))
        assert selection['selected_candidate_index'] == chosen
        assert selection['selected_keys'] == list(candidates[chosen])
        assert selection['old_selected_keys'] == old_keys
        all_selections.append(selection)
        assessment = read(OUTPUT / 'models' / model / 'assessment.json')
        assert {k: v for k, v in assessment.items() if k != 'reference_HV_numerators'} == assessments['models'][index]
        pair = [selection['selected_keys'], old_keys]
        assert assessment['selected_keys'] == pair[0] and assessment['old_selected_keys'] == pair[1]
        test = check_stage(index, 1, pair, assessment)
        new, old = test['events']
        paired = exact_summary(new.astype(np.int64) - old.astype(np.int64))
        assert_summary(assessment['paired_probability_difference'], paired)
        events = {'both_success': int(np.count_nonzero(new & old)),
                  'new_only': int(np.count_nonzero(new & ~old)),
                  'old_only': int(np.count_nonzero(~new & old)),
                  'neither_success': int(np.count_nonzero(~new & ~old))}
        assert assessment['paired_event_counts'] == events
        independent['selection_joint_draws'] += 1024
        independent['assessment_joint_draws'] += 4096
        for reconstructed in (train, test):
            independent['physical_risk_calculations'] += reconstructed['physical_risk_calculations']
            independent['validation_risk_calculations'] += reconstructed['validation_risk_calculations']
            independent['reference_HV_optimizations'] += reconstructed['reference_optimizations']
            independent['portfolio_event_evaluations'] += reconstructed['draws'] * len(reconstructed['rows'])
        checked.append({'model_id': model, 'status': 'passed', 'selected_keys': selection['selected_keys'],
            'selection_success_counts': [r['success_count'] for r in train['rows']],
            'assessment_success_counts': [r['success_count'] for r in test['rows']],
            'paired_probability_difference': paired, 'paired_event_counts': events,
            'selection_reference_zero_count': train['zero_reference_count'],
            'assessment_reference_zero_count': test['zero_reference_count']})
        print(json.dumps(checked[-1], ensure_ascii=False), flush=True)
    for stage in (selections, assessments):
        for key, value in stage['counts'].items():
            assert sum(row['counts'][key] for row in stage['models']) == value
    # The numerical replay and fixed-choice comparisons finish before truth is read.
    truths = {r['model_id']: r for r in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    summary = read(OUTPUT / 'summary.json')
    assert summary['status'] == 'completed'
    capacity_rows = []
    for index, selection in enumerate(all_selections):
        model = selection['model_id']
        saved = read(OUTPUT / 'models' / model / 'capacity_evaluation.json')
        assert saved == summary['models'][index]
        expected = {'model_id': model, 'model_index': index,
            'new': capacity(context(f's{index % 3}'), selection['selected_keys'], truths[model]),
            'old': capacity(context(f's{index % 3}'), selection['old_selected_keys'], truths[model])}
        assert saved == expected
        capacity_rows.append(expected)
        checked[index]['quality_capacity_ratio_exact'] = expected['new']['quality_capacity_ratio_exact']
        checked[index]['all_safe'] = expected['new']['all_safe']
        checked[index]['has_90_percent_quality_capacity'] = expected['new']['has_90_percent_quality_capacity']
    for method in ('new', 'old'):
        expected = {'quality_capacity_90': sum(row[method]['has_90_percent_quality_capacity'] for row in capacity_rows),
                    'already_safe_quality_90': sum(row[method]['already_safe_90_percent_quality'] for row in capacity_rows),
                    'unsafe_preselections': sum(not row[method]['all_safe'] for row in capacity_rows)}
        assert summary['totals'][method] == expected
    for key, value in summary['formal_counts'].items():
        assert value == selections['counts'][key] + assessments['counts'][key]
    assert summary['selection_draws'] == independent['selection_joint_draws'] == 9216
    assert summary['assessment_draws'] == independent['assessment_joint_draws'] == 36864
    assert summary['capacity_evaluation_counts'] == {'portfolios_evaluated': 18, 'truth_references_read': 9}
    independent['chi_square_draws'] = 2 * 46080
    independent['standard_normal_scalar_draws'] = 12 * 46080
    independent['truth_capacity_portfolios'] = 18
    result = {'status': 'passed', 'models': checked, 'independent_recomputation_counts': independent,
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'V_statistics_read': 0,
        'statistical_fits': 0, 'new_P_calibrations': 0, 'new_preselections': 0, 'new_validated_recommendations': 0,
        'method': 'Independent QS/QV/ZS/ZV reconstruction; integer quadratic DP for every parameter-reference HV; rectangle-strip retained-set HV and joint safe-quality events; exact paired means and squared Monte Carlo errors.',
        'scope': 'Numerical verification of fixed development working-distribution comparisons and true quality capacity; no actual validation or scientific confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
