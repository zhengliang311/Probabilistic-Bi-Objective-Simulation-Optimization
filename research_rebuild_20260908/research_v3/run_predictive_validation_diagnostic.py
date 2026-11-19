"""Nine saved selection fits; predict validation outcomes without reading V."""
from functools import lru_cache
from fractions import Fraction as F
from pathlib import Path
import gzip
import json
import time

import numpy as np

from .predictive_validation_selection import (
    draw_validation_predictive, acceptance, greedy_expected_hv, sample_hv,
)

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / 'outputs/model_structure_panel/public'
GEOMETRY = ROOT / 'outputs/split_validation_geometry'
SOURCE = ROOT / 'outputs/split_validation_development/models'
OUTPUT = ROOT / 'outputs/predictive_validation_diagnostic'
MODELS = tuple(f'g{g}_s{s}' for g in range(3) for s in range(3))
TRAIN_DRAWS = 2048
EVALUATION_DRAWS = 16384


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8') as handle:
        return json.load(handle)


def save(path, record):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(record, handle, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def midpoint(pair):
    return float((F(pair[0]) + F(pair[1])) / 2)


@lru_cache(maxsize=3)
def context(scale):
    public = read(PANEL / (scale + '.json.gz'))
    geometry = read(GEOMETRY / (scale + '_geometry.json.gz'))
    factors = read(GEOMETRY / (scale + '_factors.json.gz'))['rows']
    if [row['key'] for row in factors] != list(range(3125)):
        raise ValueError('Validation factors are not aligned with the fixed public domain')
    cov = [[float(F(a) + F(b)) for a, b in zip(s, v)] for s, v in zip(
        geometry['selection_inverse_exact'], geometry['validation_inverse_exact'])]
    return {
        'features': np.array([[float(F(v)) for v in phi] for phi in public['features']]),
        'offsets': np.array([float(F(v)) for v in public['offsets']]),
        'objectives': tuple(tuple(F(v) for v in row) for row in public['objectives']),
        'margins': np.array([float(F(row['validation_factor_interval'][1])) for row in factors]),
        'cov_sum': np.array(cov),
    }


def sample_summary(numerators, denominator):
    """Exact empirical mean and squared standard error of an IID MC mean."""
    values = np.asarray(numerators, dtype=np.int64)
    n = len(values)
    if n < 2:
        raise ValueError('A Monte Carlo standard error needs at least two draws')
    total = int(values.sum())
    squares = int(values @ values)
    mean = F(total, n * denominator)
    se2 = F(n * squares - total * total, n * n * (n - 1) * denominator * denominator)
    return {'mean_exact': str(mean), 'mean': float(mean),
            'standard_error_squared_exact': str(se2), 'standard_error': float(se2) ** .5}


def portfolio_summary(objectives, accepted, local_keys):
    areas, denominator = sample_hv(objectives, accepted, local_keys)
    sizes = accepted[:, list(local_keys)].sum(axis=1, dtype=np.int64)
    n = len(areas)
    return {
        'hypervolume': sample_summary(areas, denominator),
        'empty_count': int(np.count_nonzero(sizes == 0)),
        'empty_probability_exact': str(F(int(np.count_nonzero(sizes == 0)), n)),
        'retained_size_counts': [int(np.count_nonzero(sizes == k)) for k in range(4)],
        'mean_retained_size_exact': str(F(int(sizes.sum()), n)),
    }, areas, denominator, sizes


def run_pair(index, directory):
    model = MODELS[index]
    directory.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    counts = {'saved_selection_snapshots_read': 0, 'selection_predictive_draws': 0,
              'evaluation_predictive_draws': 0, 'selection_risk_calculations': 0,
              'evaluation_risk_calculations': 0, 'saved_predictive_portfolios': 0,
              'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
              'new_statistical_fits': 0, 'new_validated_recommendations': 0}
    try:
        source = SOURCE / model / 'rep00/selection.json'
        old = read(source)
        counts['saved_selection_snapshots_read'] += 1
        if (old['model_id'], old['model_index'], old['replication'], old['degrees']) != (model, index, 0, 776):
            raise ValueError('Saved selection fit has the wrong model or residual degrees')
        public = context(model.split('_')[1])
        stats = old['statistics']
        beta = np.array([midpoint(pair) for pair in stats['coefficient_estimate_intervals']])
        sse = midpoint(stats['sse_interval'])
        seed_train = [20260923, 30, index, 0]
        counts['selection_predictive_draws'] = TRAIN_DRAWS
        beta_v, scale_v = draw_validation_predictive(beta, sse, public['cov_sum'], TRAIN_DRAWS, seed_train)
        passed = acceptance(public['features'], public['offsets'], public['margins'], beta_v, scale_v)
        counts['selection_risk_calculations'] = int(passed.size)
        selected, training_hv, gains = greedy_expected_hv(public['objectives'], passed, capacity=3)
        old_keys = tuple(old['selected_keys'])
        old_areas, old_denominator = sample_hv(public['objectives'], passed, old_keys)
        record = {'model_id': model, 'model_index': index, 'replication': 0,
                  'selected_keys': list(selected), 'old_selected_keys': list(old_keys),
                  'selection_seed_entropy': seed_train, 'selection_draws': TRAIN_DRAWS,
                  'sample_objective_hypervolume_exact': str(training_hv),
                  'old_sample_objective_hypervolume_exact': str(F(int(old_areas.sum()), TRAIN_DRAWS * old_denominator)),
                  'greedy_step_gains_exact': list(map(str, gains)),
                  'source_selection_path': source.relative_to(ROOT).as_posix(),
                  'scope': 'Working-predictive portfolio only; no actual validation data or truth used.'}
        save(directory / 'selection.json', record)
        counts['saved_predictive_portfolios'] = 1
        del passed, beta_v, scale_v, old_areas

        # The new P is saved before creating the independent evaluation stream.
        seed_evaluate = [20260923, 30, index, 1]
        union = tuple(sorted(set(selected) | set(old_keys)))
        local = {key: j for j, key in enumerate(union)}
        objectives = tuple(public['objectives'][key] for key in union)
        counts['evaluation_predictive_draws'] = EVALUATION_DRAWS
        beta_v, scale_v = draw_validation_predictive(beta, sse, public['cov_sum'], EVALUATION_DRAWS, seed_evaluate)
        columns = list(union)
        passed = acceptance(public['features'][columns], public['offsets'][columns],
                            public['margins'][columns], beta_v, scale_v)
        counts['evaluation_risk_calculations'] = int(passed.size)
        new, a, da, sa = portfolio_summary(objectives, passed, tuple(local[k] for k in selected))
        old_result, b, db, sb = portfolio_summary(objectives, passed, tuple(local[k] for k in old_keys))
        if da != db:
            raise ArithmeticError('Paired hypervolumes must use the same public lattice')
        counts['seconds'] = time.perf_counter() - started
        result = {'model_id': model, 'model_index': index, 'replication': 0,
                  'status': 'completed', 'evaluation_seed_entropy': seed_evaluate,
                  'evaluation_draws': EVALUATION_DRAWS, 'union_keys': list(union),
                  'selected_keys': list(selected), 'old_selected_keys': list(old_keys),
                  'new': new, 'old': old_result, 'paired_hypervolume_difference': sample_summary(a - b, da),
                  'paired_empty_difference': sample_summary((sa == 0).astype(np.int64) - (sb == 0), 1),
                  'counts': counts,
                  'scope': 'Independent Monte Carlo assessment conditional on S and the working model; not scientific confirmation.'}
        save(directory / 'evaluation.json', result)
        return result
    except BaseException as error:
        save(directory / 'failure.json', {'model_id': model, 'exception': type(error).__name__,
                                         'message': str(error), 'counts': counts})
        raise


def run():
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT / 'protocol.json', {
        'model_ids': list(MODELS), 'replication': 0, 'design_count': 3125, 'capacity': 3,
        'selection_degrees': 776, 'validation_degrees': 2337,
        'selection_draws_per_model': TRAIN_DRAWS, 'evaluation_draws_per_model': EVALUATION_DRAWS,
        'seed_rule': '[20260923,30,model_index,stage], stage=0 for selection, 1 for evaluation',
        'rng': 'numpy Generator(PCG64(SeedSequence(entropy)))',
        'draw_order': 'Q_S chi-square; Q_V chi-square; six-dimensional Gaussian Z',
        'working_model': 'Untruncated p(beta,sigma^2) proportional to 1/sigma^2; saved S fit only',
        'validation_margin': 'Existing fixed m_V upper endpoint, converted to binary64 for working prediction',
        'selection_optimization': 'At most three exact integer-lattice marginal-gain steps on the fixed MC sample',
        'numeric_scope': 'Binary64 predictive draws and signs; exact HV and empirical moments conditional on those signs',
        'source_snapshots': 'outputs/split_validation_development/models/*/rep00/selection.json',
        'new_simulation_evaluations': 0, 'raw_response_records_read': 0, 'statistical_fits': 0,
        'validated_recommendations': 0,
    })
    rows = []
    for index, model in enumerate(MODELS):
        row = run_pair(index, OUTPUT / 'models' / model)
        rows.append(row)
        print(json.dumps({'model_id': model, 'paired_HV_difference': row['paired_hypervolume_difference'],
                          'new_empty': row['new']['empty_count'], 'old_empty': row['old']['empty_count']},
                         ensure_ascii=False), flush=True)
    counts = {key: sum(row['counts'][key] for row in rows) for key in rows[0]['counts']}
    save(OUTPUT / 'summary.json', {'status': 'completed', 'models': rows, 'counts': counts,
         'scope': 'Nine S snapshots, working-predictive diagnosis; no actual V evaluation, no quality-success claim.'})


if __name__ == '__main__':
    run()
