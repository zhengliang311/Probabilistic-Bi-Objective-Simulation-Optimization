"""Save all 288 predictive portfolios from S alone, before actual validation."""
from fractions import Fraction as F
import json
import time

import numpy as np

from .predictive_validation_selection import (
    acceptance, draw_validation_predictive, greedy_expected_hv,
)
from .run_predictive_validation_diagnostic import (
    ROOT, MODELS, SOURCE, context, midpoint, read, save,
)

OUTPUT = ROOT / 'outputs/predictive_validation_development'
DIAGNOSTIC = ROOT / 'outputs/predictive_validation_diagnostic/models'
DRAWS = 2048
REQUIRED_PROTOCOL = {
    'model_ids': list(MODELS), 'replications_per_model': 32,
    'budget_per_method': 3125, 'capacity': 3, 'selection_degrees': 776,
    'validation_degrees': 2337, 'selection_size': 782, 'validation_size': 2343,
    'selection_draws_per_path': DRAWS,
    'remaining_selection_seed_rule': '[20260923,30,model_index,0,replication]',
    'rep00': 'Reuse the nine saved diagnostic selections without any new draws',
}


def validate_protocol():
    protocol = read(OUTPUT / 'protocol.json')
    for key, expected in REQUIRED_PROTOCOL.items():
        if protocol.get(key) != expected:
            raise ValueError(f'Prespecified selection protocol differs at {key}')
    return protocol


def run_pair(index, replication):
    """Read only a saved S fit or the already saved rep00 predictive portfolio."""
    if not 0 <= index < len(MODELS) or not 0 <= replication < 32:
        raise ValueError('Require one of the fixed nine models and replications 0 through 31')
    model = MODELS[index]
    destination = OUTPUT / 'models' / model / f'rep{replication:02d}'
    destination.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    counts = {
        'saved_selection_snapshots_read': 0, 'reused_predictive_selections_read': 0,
        'new_selection_predictive_draws': 0, 'new_selection_risk_calculations': 0,
        'new_greedy_selections': 0, 'reused_predictive_selections': 0,
        'saved_predictive_portfolios': 0, 'raw_response_records_read': 0,
        'new_simulation_evaluations': 0, 'new_statistical_fits': 0,
        'actual_validation_statistics_read': 0, 'new_validated_recommendations': 0,
    }
    if replication == 0:
        origin = DIAGNOSTIC / model / 'selection.json'
        record = dict(read(origin))
        counts['reused_predictive_selections_read'] = 1
        if ((record['model_id'], record['model_index'], record['replication']) != (model, index, 0)
                or record['selection_seed_entropy'] != [20260923, 30, index, 0]
                or record['selection_draws'] != DRAWS):
            raise ValueError('The saved rep00 portfolio does not match its original selection stream')
        record.update(selection_origin='reused_rep00_diagnostic',
                      reused_predictive_selection_path=origin.relative_to(ROOT).as_posix())
        counts['reused_predictive_selections'] = 1
    else:
        origin = SOURCE / model / f'rep{replication:02d}' / 'selection.json'
        previous = read(origin)
        counts['saved_selection_snapshots_read'] = 1
        if (previous['model_id'], previous['model_index'], previous['replication'], previous['degrees']) != (model, index, replication, 776):
            raise ValueError('The saved S fit has the wrong identity or residual degrees')
        public = context(model.split('_')[1])
        stats = previous['statistics']
        beta = np.array([midpoint(pair) for pair in stats['coefficient_estimate_intervals']])
        sse = midpoint(stats['sse_interval'])
        seed = [20260923, 30, index, 0, replication]
        beta_v, scale_v = draw_validation_predictive(beta, sse, public['cov_sum'], DRAWS, seed)
        counts['new_selection_predictive_draws'] = DRAWS
        accepted = acceptance(public['features'], public['offsets'], public['margins'], beta_v, scale_v)
        counts['new_selection_risk_calculations'] = int(accepted.size)
        selected, value, gains = greedy_expected_hv(public['objectives'], accepted, capacity=3)
        counts['new_greedy_selections'] = 1
        record = {
            'model_id': model, 'model_index': index, 'replication': replication,
            'selected_keys': list(selected), 'old_selected_keys': list(previous['selected_keys']),
            'selection_seed_entropy': seed, 'selection_draws': DRAWS,
            'sample_objective_hypervolume_exact': str(value),
            'greedy_step_gains_exact': list(map(str, gains)),
            'source_selection_path': origin.relative_to(ROOT).as_posix(),
            'selection_origin': 'new_from_saved_S',
            'scope': 'Working-predictive portfolio from S only; no actual validation or truth used.',
        }
    keys = record['selected_keys']
    if (len(keys) > 3 or len(set(keys)) != len(keys)
            or any(type(k) is not int or not 0 <= k < 3125 for k in keys)
            or sum(map(F, record['greedy_step_gains_exact']), F(0)) != F(record['sample_objective_hypervolume_exact'])):
        raise ValueError('Saved portfolio or exact greedy objective is inconsistent')
    counts['saved_predictive_portfolios'] = 1
    counts['seconds'] = time.perf_counter() - started
    record.update(status='completed', counts=counts)
    save(destination / 'selection.json', record)
    return record


def run():
    validate_protocol()
    rows = []
    for index, model in enumerate(MODELS):
        for replication in range(32):
            rows.append(run_pair(index, replication))
        print(json.dumps({'model_id': model, 'saved_selections': 32,
                          'new_predictive_draws': 31 * DRAWS, 'reused_selections': 1}), flush=True)
    counts = {key: sum(row['counts'][key] for row in rows) for key in rows[0]['counts']}
    expected = {'saved_predictive_portfolios': 288, 'reused_predictive_selections': 9,
                'reused_predictive_selections_read': 9, 'saved_selection_snapshots_read': 279,
                'new_greedy_selections': 279, 'new_selection_predictive_draws': 279 * DRAWS,
                'new_selection_risk_calculations': 279 * DRAWS * 3125}
    if any(counts[key] != value for key, value in expected.items()):
        raise ValueError('Selection-stage resource totals differ from the fixed panel')
    summary = {'status': 'completed', 'model_ids': list(MODELS), 'completed_paths': 288,
               'replications_per_model': 32, 'counts': counts,
               'scope': 'All portfolios saved from S before actual validation. Reused rep00 draws are not counted as new Monte Carlo draws.'}
    save(OUTPUT / 'selection_summary.json', summary)
    return summary


if __name__ == '__main__':
    run()
