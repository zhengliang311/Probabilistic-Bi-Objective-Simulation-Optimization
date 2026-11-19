"""Recount saved V validations and development outcomes without raw responses."""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt, sqrt
import json

from check_predictive_validation_diagnostic import ROOT, read, strip_area

OUTPUT = ROOT / 'outputs/predictive_validation_development'
SOURCE = ROOT / 'outputs/split_validation_development/models'
METHOD = 'predictive_validation'
BASELINES = ('split_validation', 'directional_tolerance', 'joint_likelihood')
RHOS = ('1/2', '4/5', '9/10', '1')


def sqrt_enclosure(value):
    scale = 10 ** 90
    lower = isqrt(value.numerator * scale * scale // value.denominator)
    return F(lower, scale), F(lower + 1, scale)


@lru_cache(maxsize=3)
def public_context(scale):
    public = read(ROOT / f'outputs/model_structure_panel/public/{scale}.json.gz')
    factors = read(ROOT / f'outputs/split_validation_geometry/{scale}_factors.json.gz')['rows']
    from math import lcm
    objectives = [[F(v) for v in row] for row in public['objectives']]
    unit = lcm(*(v.denominator for row in objectives for v in row))
    return {'features': [[F(v) for v in row] for row in public['features']],
            'offsets': [F(v) for v in public['offsets']],
            'margins': [[F(v) for v in row['validation_factor_interval']] for row in factors],
            'coords': [[int(v * unit) for v in row] for row in objectives], 'unit': unit}


def interval_risks(context, stats, keys):
    coefficients = [[F(v) for v in pair] for pair in stats['coefficient_estimate_intervals']]
    sse = [F(v) for v in stats['sse_interval']]
    scale_lo = sqrt_enclosure(sse[0] / 2337)[0]
    scale_hi = sqrt_enclosure(sse[1] / 2337)[1]
    result = {}
    for key in keys:
        low = high = context['offsets'][key]
        for feature, (a, b) in zip(context['features'][key], coefficients):
            low += min(feature * a, feature * b)
            high += max(feature * a, feature * b)
        lo_margin, hi_margin = context['margins'][key]
        result[key] = (low + scale_lo * lo_margin, high + scale_hi * hi_margin)
    return result


def outcome(context, keys, truth):
    feasible = set(truth['feasible_keys'])
    assert not truth['uncertain_keys']
    assert truth['optimum_lower_exact'] == truth['optimum_upper_exact']
    optimum = F(truth['optimum_lower_exact'])
    hv = F(strip_area(context['coords'], [key for key in keys if key in feasible], context['unit']), context['unit'] ** 2)
    unsafe = any(key not in feasible for key in keys)
    return {'unsafe': unsafe, 'empty': not keys, 'feasible_hypervolume_exact': str(hv),
            'relative_hypervolume_exact': str(hv / optimum), 'feasible_hypervolume_loss_exact': str(optimum - hv),
            'safe_quality_success': {rho: bool(keys) and not unsafe and hv >= F(rho) * optimum for rho in RHOS}}


def exact_moments(values):
    values = list(map(F, values))
    n = len(values)
    total, squares = sum(values, F(0)), sum((v * v for v in values), F(0))
    return total / n, (n * squares - total * total) / (n * n * (n - 1))


def check_moments(saved, values):
    mean, se2 = exact_moments(values)
    assert F(saved['mean_exact']) == mean
    assert F(saved['standard_error_squared_exact']) == se2
    assert abs(saved['standard_error'] - sqrt(float(se2))) < 1e-15


def compare_aggregate(saved, rows):
    assert saved['paths'] == len(rows)
    for method in (METHOD, *BASELINES):
        outcomes = [row[method] for row in rows]
        target = saved['methods'][method]
        assert target['unsafe'] == sum(o['unsafe'] for o in outcomes)
        assert target['empty'] == sum(o['empty'] for o in outcomes)
        assert target['success_counts'] == {rho: sum(o['safe_quality_success'][rho] for o in outcomes) for rho in RHOS}
        check_moments(target['relative_hypervolume'], [o['relative_hypervolume_exact'] for o in outcomes])
    for baseline in BASELINES:
        target = saved['comparisons'][baseline]
        differences = [F(row[METHOD]['relative_hypervolume_exact']) - F(row[baseline]['relative_hypervolume_exact']) for row in rows]
        check_moments(target['relative_hypervolume_difference'], differences)
        assert target['improved'] == sum(v > 0 for v in differences)
        assert target['worsened'] == sum(v < 0 for v in differences)
        assert target['unchanged'] == sum(v == 0 for v in differences)
        new_only = sum(row[METHOD]['safe_quality_success']['9/10'] and not row[baseline]['safe_quality_success']['9/10'] for row in rows)
        old_only = sum(row[baseline]['safe_quality_success']['9/10'] and not row[METHOD]['safe_quality_success']['9/10'] for row in rows)
        assert target['new_only_success'] == new_only and target['baseline_only_success'] == old_only
    assert saved['selected_points'] == sum(row['selected_points'] for row in rows)
    assert saved['retained_points'] == sum(row['retained_points'] for row in rows)
    assert saved['preselection_quality_success'] == sum(row['preselection']['safe_quality_success']['9/10'] for row in rows)
    assert saved['preselection_unsafe'] == sum(row['preselection']['unsafe'] for row in rows)
    assert saved['qualified_preselection_lost'] == sum(row['preselection']['safe_quality_success']['9/10'] and not row[METHOD]['safe_quality_success']['9/10'] for row in rows)
    assert saved['numerically_ambiguous_points'] == sum(row['ambiguous'] for row in rows)


def main():
    summary = read(OUTPUT / 'summary.json')
    truths = {w['model_id']: w for w in read(ROOT / 'outputs/model_structure_panel/evaluation_inputs/truths.json')['worlds']}
    rows, cells, risk_count = [], [], 0
    for index in range(9):
        model = f'g{index // 3}_s{index % 3}'
        context = public_context(f's{index % 3}')
        group = []
        for replication in range(32):
            directory = OUTPUT / 'models' / model / f'rep{replication:02d}'
            selection = read(directory / 'selection.json')
            rec = read(directory / 'recommendation.json')
            evaluation = read(directory / 'evaluation.json')
            source = SOURCE / model / f'rep{replication:02d}'
            v_saved = read(source / 'recommendation.json')
            old_eval = read(source / 'evaluation.json')
            identity = {'model_id': model, 'model_index': index, 'replication': replication}
            for record in [selection, rec, evaluation, v_saved, old_eval]:
                assert all(record[k] == value for k, value in identity.items())
            keys = selection['selected_keys']
            assert len(keys) <= 3 and len(set(keys)) == len(keys)
            assert keys == rec['selected_keys'] and rec['degrees'] == 2337
            calculated = interval_risks(context, v_saved['statistics'], keys)
            risk_count += len(calculated)
            assert set(rec['risk_intervals_by_key']) == {str(k) for k in keys}
            for key, (lo, hi) in calculated.items():
                stored_lo, stored_hi = map(F, rec['risk_intervals_by_key'][str(key)])
                assert stored_lo <= lo <= hi <= stored_hi, (model, replication, key, 'interval enclosure')
            retained = [key for key in keys if calculated[key][1] <= 0]
            ambiguous = sum(lo <= 0 < hi for lo, hi in calculated.values())
            assert retained == rec['recommended_keys'] == rec['accepted_keys']
            assert rec['deleted_keys'] == [key for key in keys if key not in retained]
            assert rec['risk_evaluations'] == len(keys)
            assert rec['ambiguous_numeric_designs_abstained'] == ambiguous
            new = outcome(context, retained, truths[model])
            pre = outcome(context, keys, truths[model])
            for name, expected in [(METHOD, new), ('preselection', pre)]:
                for field, value in expected.items():
                    assert evaluation[name][field] == value, (model, replication, name, field)
            for baseline in BASELINES:
                assert evaluation[baseline] == old_eval[baseline]
            assert evaluation['selected_points'] == len(keys) and evaluation['retained_points'] == len(retained)
            row = dict(identity, **{METHOD: new, 'preselection': pre},
                       **{method: old_eval[method] for method in BASELINES},
                       selected_points=len(keys), retained_points=len(retained), ambiguous=ambiguous)
            group.append(row)
        target = summary['cells'][index]
        assert target['model_id'] == model
        compare_aggregate(target, group)
        rows.extend(group)
        cells.append({'model_id': model, 'status': 'passed',
                      'success_counts': {method: target['methods'][method]['success_counts']['9/10'] for method in (METHOD, *BASELINES)}})
        print(json.dumps(cells[-1], ensure_ascii=False), flush=True)
    assert summary['completed_paths'] == len(rows) == 288
    compare_aggregate(summary['totals'], rows)
    validation_counts = summary['validation_counts']
    assert validation_counts['saved_validation_snapshots_read'] == 288
    assert validation_counts['new_validated_recommendations'] == 288
    assert validation_counts['validation_risk_calculations'] == risk_count
    for key in ['new_simulation_evaluations', 'raw_response_records_read', 'statistical_fits']:
        assert validation_counts[key] == 0
    result = {'status': 'passed', 'completed_paths': 288, 'cells': cells,
              'independently_checked_validation_risks': risk_count,
              'independent_reference_subset_hv_evaluations': 576,
              'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
              'working_predictive_draws_replayed': 0, 'statistical_fits': 0,
              'method': 'Exact rational risk interval arithmetic with 90-decimal rational square-root enclosure; independent rectangle-strip HV; exact means/SE squared and paired counts.',
              'code_review': 'All selections loaded before V; all recommendations saved before truth; unchanged sparse validation and paired identity checks.',
              'scope': 'Independent computation check of reused development results; not new statistical confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
