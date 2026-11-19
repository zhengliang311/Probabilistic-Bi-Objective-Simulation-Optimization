"""One fixed-design calibration using the halfspace projection distribution."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import time

from .hemisphere_calibration import HemisphereCDFEngine
from .radial_quantile_control import invert_radial

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT/'outputs/radial_quantile_calibration'
OUTPUT = ROOT/'outputs/hemisphere_calibration'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)


def initial_bracket(old, preparation):
    initial = deepcopy(preparation['initial_bracket'])
    initial.update(upper_exact=old['final_upper_exact'],
        upper_cdf_interval=[old['final_bracket']['upper_cdf_interval'][0], '1'],
        upper_source={'kind': 'stochastic_dominance_from_verified_chi6_radial_bound'})
    if F(initial['lower_exact']) != 0 or F(initial['lower_cdf_interval'][1]) >= F(19,20):
        raise ValueError('Require the proved zero lower endpoint, not the old radial lower endpoint')
    return initial


def run():
    check = read(ROOT/'reviews/radial_quantile_output_independent_audit.json')
    if not check['valid_for_fixed_design_simultaneous_upper_bound']:
        raise ValueError('Previous radial upper endpoint is not valid')
    old = read(PREVIOUS/'result.json')
    geometry = read(PREVIOUS/'geometry.json')
    preparation = read(PREVIOUS/'preparation.json')
    initial = initial_bracket(old, preparation)
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT/'protocol.json', {'distribution': '0.5 chi5 + 0.5 chi6',
        'geometry_source': PREVIOUS.relative_to(ROOT).as_posix()+'/geometry.json',
        'sample_count': 3125, 'rank': 6, 'degrees': 3119,
        'initial_bracket': initial, 'scalar_point_limit': 8192, 'cumulative_leaf_limit': 65536,
        'compute_seconds_limit': 600, 'critical_width_target_exact': '1/100',
        'new_simulation_evaluations': 0})
    started = time.perf_counter()
    engine = HemisphereCDFEngine(started=started, seconds=600., point_limit=8192)
    inversion, partitions = invert_radial(geometry, engine, initial, started=started)
    compute_seconds = time.perf_counter()-started
    final = inversion['final_bracket']
    result = {'status': inversion['status'], 'stop_reason': inversion['stop_reason'],
        'distribution': 'halfspace_projection_chi5_chi6_mixture',
        'valid_upper_bound_preserved': inversion['valid_upper_bound_preserved'],
        'final_upper_exact': final['upper_exact'], 'final_bracket': final,
        'critical_bracket_width_exact': inversion['critical_bracket_width_exact'],
        'radial_critical_precision_met': inversion['radial_critical_precision_met'],
        'previous_radial_upper_exact': old['final_upper_exact'],
        'query_count': inversion['query_count'], 'cumulative_leaf_count': inversion['cumulative_leaf_count'],
        'compute_seconds': compute_seconds, 'final_engine_counts': engine.counts(),
        'failure': inversion['failure'], 'new_simulation_evaluations': 0,
        'geometry_source': PREVIOUS.relative_to(ROOT).as_posix()+'/geometry.json'}
    write_start = time.perf_counter()
    for query, partition in zip(inversion['query_records'], partitions):
        if partition is not None:
            state = partition.state()
            state.update(deepcopy(query['final_summary']))
            state['distribution'] = result['distribution']
            save(OUTPUT/'queries'/f"query{query['query_id']:03d}.json", state)
    save(OUTPUT/'engine.json', engine.state())
    save(OUTPUT/'inversion.json', inversion)
    save(OUTPUT/'result.json', result)
    save(OUTPUT/'costs.json', {'compute_seconds': compute_seconds,
        'deferred_output_seconds': time.perf_counter()-write_start,
        'geometry_reused_without_reconstruction': True})
    print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    run()
