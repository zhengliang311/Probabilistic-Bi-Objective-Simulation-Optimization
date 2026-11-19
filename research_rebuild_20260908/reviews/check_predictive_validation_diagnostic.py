"""Independent S-only replay; integer rectangle strips, no production imports."""
from fractions import Fraction
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'outputs/predictive_validation_diagnostic'


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8') as stream:
        return json.load(stream)


def midpoint(pair):
    return float((Fraction(pair[0]) + Fraction(pair[1])) / 2)


def array(rows):
    return np.array([[float(Fraction(v)) for v in row] for row in rows])


@lru_cache(maxsize=3)
def public_inputs(scale):
    public = read(ROOT / f'outputs/model_structure_panel/public/{scale}.json.gz')
    geometry = read(ROOT / f'outputs/split_validation_geometry/{scale}_geometry.json.gz')
    factors = read(ROOT / f'outputs/split_validation_geometry/{scale}_factors.json.gz')
    objectives = [[Fraction(v) for v in row] for row in public['objectives']]
    unit = math.lcm(*(v.denominator for row in objectives for v in row))
    coords = [[int(v * unit) for v in row] for row in objectives]
    return {
        'features': array(public['features']),
        'offsets': np.array([float(Fraction(v)) for v in public['offsets']]),
        'covariance': np.array([[float(Fraction(a) + Fraction(b)) for a, b in zip(s, v)]
             for s, v in zip(geometry['selection_inverse_exact'], geometry['validation_inverse_exact'])]),
        'margins': np.array([float(Fraction(row['validation_factor_interval'][1])) for row in factors['rows']]),
        'coords': coords, 'unit': unit,
    }


def strip_area(coords, keys, unit):
    """Integer union area of minimization rectangles, independently by strips."""
    height, area = unit, 0
    for x, y in sorted(coords[k] for k in keys):
        if x < unit and y < height:
            area += (unit - x) * (height - y)
            height = y
    return area


def greedy_recount(inputs, accepted):
    """All-candidate exact MC ranking from counts of previous-point patterns."""
    coords, unit = inputs['coords'], inputs['unit']
    sample_count, design_count = accepted.shape
    selected, steps = [], []
    for _ in range(3):
        codes = np.zeros(sample_count, dtype=np.uint8)
        for bit, key in enumerate(selected):
            codes += accepted[:, key].astype(np.uint8) << bit
        scores = np.zeros(design_count, dtype=np.int64)
        for code in range(1 << len(selected)):
            retained = [key for bit, key in enumerate(selected) if code & (1 << bit)]
            original = strip_area(coords, retained, unit)
            gains = np.array([strip_area(coords, retained + [key], unit) - original
                              for key in range(design_count)], dtype=np.int64)
            counts = accepted[codes == code].sum(axis=0, dtype=np.int64)
            scores += counts * gains
        scores[selected] = -1
        key = int(np.argmax(scores))
        if scores[key] <= 0:
            break
        tied = np.flatnonzero(scores == scores[key]).tolist()
        steps.append({'selected_key': key, 'gain_integer_sum': int(scores[key]),
                      'marginal_gain': float(scores[key]) / (sample_count * unit * unit),
                      'equal_maximum_keys': tied})
        selected.append(key)
    return selected, steps


def sample_hv(inputs, accepted, union_keys, portfolio):
    positions = [union_keys.index(key) for key in portfolio]
    code = np.zeros(len(accepted), dtype=np.uint8)
    for bit, position in enumerate(positions):
        code += accepted[:, position].astype(np.uint8) << bit
    table = np.array([strip_area(inputs['coords'],
                      [key for bit, key in enumerate(portfolio) if pattern & (1 << bit)],
                      inputs['unit']) for pattern in range(1 << len(portfolio))], dtype=float)
    hv = table[code] / inputs['unit'] ** 2
    retained = accepted[:, positions].sum(axis=1)
    return hv, retained


def moments(hv, retained):
    return {'mean_hypervolume': float(hv.mean()),
            'hypervolume_mc_standard_error': float(hv.std(ddof=1) / math.sqrt(len(hv))),
            'empty_probability': float(np.mean(retained == 0)),
            'mean_retained_size': float(retained.mean())}


def independent_acceptance(inputs, saved_s, model_index, size, stage, keys):
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence([20260923, 30, model_index, stage])))
    qs = rng.chisquare(776, size)
    qv = rng.chisquare(2337, size)
    normals = rng.standard_normal((size, 6))
    stats = saved_s['statistics']
    estimate = np.array([midpoint(pair) for pair in stats['coefficient_estimate_intervals']])
    sigma = np.sqrt(midpoint(stats['sse_interval']) / qs)
    factor = np.linalg.cholesky(inputs['covariance'])
    coefficients = estimate + sigma[:, None] * (factor @ normals.T).T
    validation_scale = np.sqrt(qv / 2337) * sigma
    risk = coefficients @ inputs['features'][keys].T
    risk += inputs['offsets'][keys]
    risk += validation_scale[:, None] * inputs['margins'][keys]
    return risk <= 0


def close(actual, expected, label):
    if not math.isclose(float(actual), float(expected), rel_tol=2e-12, abs_tol=2e-14):
        raise AssertionError(f'{label}: {actual} != {expected}')


def check_model(index):
    model = f'g{index // 3}_s{index % 3}'
    inputs = public_inputs(f's{index % 3}')
    original = read(ROOT / f'outputs/split_validation_development/models/{model}/rep00/selection.json')
    selected_record = read(OUTPUT / 'models' / model / 'selection.json')
    evaluated = read(OUTPUT / 'models' / model / 'evaluation.json')
    assert selected_record['selection_seed_entropy'] == [20260923, 30, index, 0]
    assert evaluated['evaluation_seed_entropy'] == [20260923, 30, index, 1]
    assert selected_record['selection_draws'] == 2048 and evaluated['evaluation_draws'] == 16384
    accepted = independent_acceptance(inputs, original, index, 2048, 0, list(range(3125)))
    selected, steps = greedy_recount(inputs, accepted)
    assert selected == selected_record['selected_keys'] == evaluated['selected_keys']
    total_gain = sum(step['gain_integer_sum'] for step in steps)
    assert Fraction(selected_record['sample_objective_hypervolume_exact']) == Fraction(total_gain, 2048 * inputs['unit'] ** 2)
    for actual, step in zip(selected_record['greedy_step_gains_exact'], steps):
        assert Fraction(actual) == Fraction(step['gain_integer_sum'], 2048 * inputs['unit'] ** 2)
    old = original['selected_keys']
    assert old == evaluated['old_selected_keys'] == selected_record['old_selected_keys']
    old_hv, _ = sample_hv(inputs, accepted, list(range(3125)), old)
    close(Fraction(selected_record['old_sample_objective_hypervolume_exact']), old_hv.mean(), model + ' training old HV')
    union = sorted(set(selected + old))
    assert union == evaluated['union_keys']
    accepted = independent_acceptance(inputs, original, index, 16384, 1, union)
    new_hv, new_size = sample_hv(inputs, accepted, union, selected)
    old_hv, old_size = sample_hv(inputs, accepted, union, old)
    for name, hv, size in [('new', new_hv, new_size), ('old', old_hv, old_size)]:
        record = evaluated[name]
        close(Fraction(record['hypervolume']['mean_exact']), hv.mean(), model + ' ' + name + ' mean')
        close(record['hypervolume']['standard_error'], hv.std(ddof=1) / math.sqrt(16384), model + ' ' + name + ' SE')
        assert record['empty_count'] == int(np.count_nonzero(size == 0))
        assert Fraction(record['empty_probability_exact']) == Fraction(record['empty_count'], 16384)
        assert record['retained_size_counts'] == [int(np.count_nonzero(size == k)) for k in range(4)]
        assert Fraction(record['mean_retained_size_exact']) == Fraction(int(size.sum()), 16384)
    for field, difference in [('paired_hypervolume_difference', new_hv - old_hv),
             ('paired_empty_difference', (new_size == 0).astype(int) - (old_size == 0))]:
        close(Fraction(evaluated[field]['mean_exact']), difference.mean(), model + ' ' + field + ' mean')
        close(evaluated[field]['standard_error'], difference.std(ddof=1) / math.sqrt(16384), model + ' ' + field + ' SE')
    counts = evaluated['counts']
    for key in ['new_simulation_evaluations', 'raw_response_records_read', 'new_statistical_fits', 'new_validated_recommendations']:
        assert counts[key] == 0
    assert counts['saved_selection_snapshots_read'] == counts['saved_predictive_portfolios'] == 1
    assert counts['selection_predictive_draws'] == 2048
    assert counts['evaluation_predictive_draws'] == 16384
    assert counts['selection_risk_calculations'] == 2048 * 3125
    assert counts['evaluation_risk_calculations'] == 16384 * len(union)
    return {'model_id': model, 'status': 'passed', 'selected_keys': selected,
            'greedy_steps': steps, 'union_size': len(union),
            'paired_hv_mean': float((new_hv - old_hv).mean()),
            'paired_hv_se': float((new_hv - old_hv).std(ddof=1) / math.sqrt(16384)),
            'new_empty_count': int(np.count_nonzero(new_size == 0)),
            'old_empty_count': int(np.count_nonzero(old_size == 0))}, counts


def main():
    rows, counts = [], []
    for index in range(9):
        row, count = check_model(index)
        rows.append(row)
        counts.append(count)
        print(json.dumps({'model_id': row['model_id'], 'status': row['status']}, ensure_ascii=False), flush=True)
    summary = read(OUTPUT / 'summary.json')
    assert len(summary['models']) == 9
    for key, value in summary['counts'].items():
        close(value, sum(count[key] for count in counts), 'total ' + key)
    result = {'status': 'passed', 'models': rows,
        'independently_recreated_working_predictive_draws': 9 * (2048 + 16384),
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
        'validation_statistics_read': 0, 'truth_files_read': 0, 'statistical_fits': 0,
        'code_review': 'Reviewed S/public-only inputs, P persistence before stage 1, fixed independent seeds, shared predictive parameters, exact inclusion-exclusion margins, and paired moments.',
        'independent_method': 'Recreated PCG64 draws; exact integer rectangle strips and acceptance-pattern counts for all greedy candidates; independent subset-HV tables for evaluation.',
        'scope': 'Computational verification conditional on saved S and the working model; not new scientific confirmation.'}
    with (OUTPUT / 'independent_check.json').open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
