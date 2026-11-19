"""Fixed-rank one-sided tolerance calibration of the public finite-direction pivot."""
from datetime import datetime, timezone
from fractions import Fraction as F
from math import ceil
from pathlib import Path
import json
import time

import numpy as np
from threadpoolctl import threadpool_limits

from .certified_numeric import Interval
from .directional_pivot_numeric import prepare_geometry, pivot_bounds

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'outputs/directional_tolerance_calibration'
GEOMETRY = 'outputs/radial_quantile_calibration/geometry.json'
SAMPLES = 131072
BATCH = 128
ERROR = F(1,1000)
COVERAGE = F(19,20)
SEED_ENTROPY = [20260921,3125,131072,2]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, data):
    with path.open('x',encoding='utf-8') as handle:
        json.dump(data,handle,ensure_ascii=False,indent=2,allow_nan=False)


def tolerance_parameters():
    content = COVERAGE/(1-ERROR)
    epsilon = F((Interval.point(1/ERROR).log()/(2*SAMPLES)).sqrt().hi)
    rank = ceil(SAMPLES*(content+epsilon))
    if not 1 <= rank <= SAMPLES:
        raise ValueError('Insufficient samples for the prescribed tolerance bound')
    return {'samples': SAMPLES, 'order_statistic': rank,
            'calibration_error_exact': str(ERROR), 'conditional_content_exact': str(content),
            'hoeffding_error_upper_exact': str(epsilon),
            'order_content_lower_exact': str(F(rank,SAMPLES)-epsilon),
            'marginal_coverage_lower_exact': str(content*(1-ERROR))}


def select_order_bound(lower, upper, rank):
    """Enclose the same rank of the exact sample, using each sample's upper end."""
    lower, upper = np.asarray(lower,dtype=np.float64), np.asarray(upper,dtype=np.float64)
    if (lower.ndim != 1 or upper.shape != lower.shape or not 1 <= rank <= len(lower)
            or not np.isfinite(lower).all() or not np.isfinite(upper).all()
            or not np.all(lower<=upper)):
        raise ValueError('Require complete finite sample enclosures and a valid rank')
    lo, hi = float(np.partition(lower,rank-1)[rank-1]), float(np.partition(upper,rank-1)[rank-1])
    return {'critical_upper_exact': str(F(hi)),
            'sample_order_statistic_interval_exact': [str(F(lo)),str(F(hi))],
            'definite_count_at_selected_critical': int(np.count_nonzero(upper<=hi)),
            'possible_count_at_selected_critical': int(np.count_nonzero(lower<=hi)),
            'upper_endpoints_strictly_below_critical': int(np.count_nonzero(upper<hi)),
            'upper_endpoints_equal_to_critical': int(np.count_nonzero(upper==hi))}


def run():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    started = time.perf_counter()
    parameters = tolerance_parameters()
    public = read(ROOT/'outputs/full_domain_budget_performance/public_model.json')
    geometry = read(ROOT/GEOMETRY)
    if (geometry['rank'],geometry['degrees'],len(public['features'])) != (6,3119,3125):
        raise ValueError('This calibration requires the prescribed full rank-six design')
    if geometry['public_identity'] != public['public_identity']:
        raise ValueError('Public model and saved geometry do not match')
    prepared = prepare_geometry(geometry['inverse_precision_exact'],public['features'],
                                geometry['h_exact'],public['scales'],geometry['z_plus_exact'])
    preparation_seconds = time.perf_counter()-started
    OUTPUT.mkdir(parents=True,exist_ok=False)
    save(OUTPUT/'protocol.json',parameters | {
        'started_at_utc': datetime.now(timezone.utc).isoformat(),
        'batch_size': BATCH,'seed_entropy': SEED_ENTROPY,'bit_generator': 'PCG64',
        'stream_allocation': 'SeedSequence.spawn(2): Gaussian and chi-square',
        'numpy_version': np.__version__,'blas_threads': 1,
        'rank': 6,'degrees': 3119,'candidate_count': 3125,'underlying_observation_budget': 3125,
        'geometry_source': GEOMETRY,
        'selection': 'Prespecified order statistic of reliable sample upper endpoints',
        'new_simulation_evaluations': 0,'new_recommendations': 0})
    save(OUTPUT/'geometry_summary.json',prepared.diagnostics)
    lower_samples, upper_samples = np.empty(SAMPLES), np.empty(SAMPLES)
    completed = gaussian_coordinates_drawn = chi_square_variates_drawn = 0
    maximum_width = maximum_abs_gaussian = 0.
    q_min, q_max = float('inf'),0.
    compute_start = time.perf_counter()
    try:
        streams = np.random.SeedSequence(SEED_ENTROPY).spawn(2)
        normal = np.random.Generator(np.random.PCG64(streams[0]))
        chi_square = np.random.Generator(np.random.PCG64(streams[1]))
        with threadpool_limits(limits=1,user_api='blas'), (OUTPUT/'batches.jsonl').open('x',encoding='utf-8') as log:
            for batch_id,first in enumerate(range(0,SAMPLES,BATCH)):
                size = min(BATCH,SAMPLES-first)
                z = normal.standard_normal((size,6))
                gaussian_coordinates_drawn += 6*size
                q = chi_square.chisquare(3119,size=size)
                chi_square_variates_drawn += size
                lower, upper = pivot_bounds(z,q,prepared)
                if not (np.isfinite(lower).all() and np.isfinite(upper).all() and np.all(lower<=upper)):
                    raise ArithmeticError('Invalid pivotal sample enclosure')
                lower_samples[first:first+size], upper_samples[first:first+size] = lower, upper
                completed += size
                width = float(np.max(upper-lower))
                maximum_width = max(maximum_width,width)
                maximum_abs_gaussian = max(maximum_abs_gaussian,float(np.abs(z).max()))
                q_min,q_max = min(q_min,float(q.min())),max(q_max,float(q.max()))
                log.write(json.dumps({'batch_id': batch_id,'size': size,
                    'minimum_lower': float(lower.min()),'maximum_upper': float(upper.max()),
                    'maximum_enclosure_width': width})+'\n')
                if completed % 4096 == 0:
                    log.flush()
                    print(json.dumps({'pivotal_samples_completed': completed,
                        'compute_seconds': time.perf_counter()-compute_start}),flush=True)
        selected = select_order_bound(lower_samples,upper_samples,parameters['order_statistic'])
        if F(selected['critical_upper_exact']) <= 0:
            raise ArithmeticError('Selected critical value does not support the positive-margin rule')
        compute_seconds = time.perf_counter()-compute_start
        result = parameters | selected | {
            'status': 'completed','geometry_source': GEOMETRY,
            'public_identity': geometry['public_identity'],'prepared_identity': geometry['prepared_identity'],
            'gaussian_coordinates_drawn': gaussian_coordinates_drawn,
            'chi_square_variates_drawn': chi_square_variates_drawn,
            'direction_projections_computed': completed*3125,
            'maximum_sample_enclosure_width': maximum_width,
            'maximum_absolute_gaussian': maximum_abs_gaussian,'chi_square_range': [q_min,q_max],
            'preparation_seconds': preparation_seconds,'compute_seconds': compute_seconds,
            'total_seconds': time.perf_counter()-started,
            'new_simulation_evaluations': 0,'raw_response_records_read': 0,
            'new_statistical_fits': 0,'new_recommendations': 0,
            'coverage_scope': 'With calibration probability at least 0.999, the selected constant has pivot CDF at least 950/999. For independent future data, including calibration randomness gives simultaneous coverage at least 0.95.',
            'limitations': 'Ideal independent Gaussian and chi-square draws are assumed. Arithmetic enclosures cover generated binary64 inputs; random-generator distributional error is not quantified. This is a statistical tolerance statement, not a deterministic CDF certificate; reused development observations do not provide independent performance confirmation.'}
        save(OUTPUT/'result.json',result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
    except Exception as error:
        save(OUTPUT/'failure.json',{'exception': type(error).__name__,'message': str(error),
            'samples_completed': completed,'gaussian_coordinates_drawn': gaussian_coordinates_drawn,
            'chi_square_variates_drawn': chi_square_variates_drawn,'seconds': time.perf_counter()-started})
        raise


if __name__ == '__main__':
    run()
