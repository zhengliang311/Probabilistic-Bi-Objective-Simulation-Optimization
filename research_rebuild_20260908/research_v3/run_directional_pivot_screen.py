"""Fixed-size Monte Carlo feasibility screen for the full public direction set."""
from datetime import datetime, timezone
from fractions import Fraction as F
import json
from pathlib import Path
import time

import numpy as np
from threadpoolctl import threadpool_limits

from .certified_numeric import Interval
from .directional_pivot_numeric import prepare_geometry, score_bounds

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'outputs/directional_pivot_screen'
SAMPLES = 131072
BATCH = 128
ALPHA = F(1,1000)
SEED_ENTROPY = [20260921, 3125, 131072, 1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, data):
    with path.open('x', encoding='utf-8') as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2, allow_nan=False)


def select_criticals(diagnostic):
    rows = diagnostic['rows']
    expected = {(w,r) for w in range(3) for r in range(64)}
    if len(rows) != 192 or {(x['world_index'],x['replication']) for x in rows} != expected:
        raise ValueError('Require all 192 distinct saved quality-threshold records')
    values = []
    for world in range(3):
        chosen = sorted((F(x['critical_interval'][1]),x['replication']) for x in rows if x['world_index']==world)
        critical, source_replication = chosen[32]
        values.append({'world_index': world, 'critical_exact': str(critical),
            'source_replication': source_replication, 'ascending_order_statistic': 33,
            'threshold_upper_values_at_least_critical': sum(v>=critical for v,_ in chosen),
            'threshold_upper_values_strictly_above_critical': sum(v>critical for v,_ in chosen)})
    return values


def cdf_upper_limit(possible, n, family_size=3, alpha=ALPHA):
    if not 0 <= possible <= n or n <= 0:
        raise ValueError('Invalid Monte Carlo counts')
    epsilon = (Interval.point(F(family_size)/alpha).log()/(2*n)).sqrt()
    upper = min(F(1),F((Interval.point(F(possible,n))+epsilon).hi))
    return {'cdf_upper_exact': str(upper), 'hoeffding_error_upper_exact': str(F(epsilon.hi)),
            'excluded_at_joint_95_coverage': upper<F(19,20)}


def run():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    start = time.perf_counter()
    public = read(ROOT/'outputs/full_domain_budget_performance/public_model.json')
    geometry = read(ROOT/'outputs/radial_quantile_calibration/geometry.json')
    diagnostic = read(ROOT/'outputs/hemisphere_performance/quality_critical_diagnostic.json')
    thresholds = select_criticals(diagnostic)
    criticals = [F(x['critical_exact']) for x in thresholds]
    prepared = prepare_geometry(geometry['inverse_precision_exact'], public['features'],
                                geometry['h_exact'], public['scales'], geometry['z_plus_exact'])
    preparation_seconds = time.perf_counter()-start
    OUTPUT.mkdir(parents=True, exist_ok=False)
    save(OUTPUT/'protocol.json', {'started_at_utc': datetime.now(timezone.utc).isoformat(),
        'samples': SAMPLES, 'batch_size': BATCH, 'seed_entropy': SEED_ENTROPY,
        'bit_generator': 'PCG64', 'stream_allocation': 'SeedSequence.spawn(2): Gaussian and chi-square',
        'numpy_version': np.__version__, 'blas_threads': 1,
        'rank': 6, 'degrees': 3119, 'candidate_count': 3125, 'underlying_observation_budget': 3125,
        'thresholds': thresholds, 'monte_carlo_family_error_exact': str(ALPHA),
        'upper_limit': 'possible_event_count/n + sqrt(log(3/alpha)/(2*n)), clipped at one; outward arithmetic',
        'source_geometry': 'outputs/radial_quantile_calibration/geometry.json',
        'source_diagnostic': 'outputs/hemisphere_performance/quality_critical_diagnostic.json',
        'new_simulation_evaluations': 0, 'new_recommendations': 0})
    save(OUTPUT/'geometry_summary.json', prepared.diagnostics)
    completed = 0
    gaussian_coordinates_drawn = 0
    chi_square_variates_drawn = 0
    definite = np.zeros(3,dtype=np.int64)
    possible = np.zeros(3,dtype=np.int64)
    max_enclosure_width = np.zeros(3)
    maximum_abs_gaussian = 0.
    q_min, q_max = float('inf'), 0.
    compute_start = time.perf_counter()
    try:
        streams = np.random.SeedSequence(SEED_ENTROPY).spawn(2)
        normal = np.random.Generator(np.random.PCG64(streams[0]))
        chi_square = np.random.Generator(np.random.PCG64(streams[1]))
        with threadpool_limits(limits=1,user_api='blas'), (OUTPUT/'batches.jsonl').open('x',encoding='utf-8') as log:
            for batch_id, first in enumerate(range(0,SAMPLES,BATCH)):
                size = min(BATCH,SAMPLES-first)
                z = normal.standard_normal((size,6))
                gaussian_coordinates_drawn += 6*size
                q = chi_square.chisquare(3119,size=size)
                chi_square_variates_drawn += size
                lower, upper = score_bounds(z,q,criticals,prepared)
                if not np.all(lower<=upper):
                    raise ArithmeticError('Inverted pivotal-score enclosure')
                certain = (upper<=0).sum(axis=0)
                maybe = (lower<=0).sum(axis=0)
                definite += certain
                possible += maybe
                completed += size
                max_enclosure_width = np.maximum(max_enclosure_width,(upper-lower).max(axis=0))
                maximum_abs_gaussian = max(maximum_abs_gaussian,float(np.abs(z).max()))
                q_min, q_max = min(q_min,float(q.min())),max(q_max,float(q.max()))
                log.write(json.dumps({'batch_id': batch_id, 'size': size,
                    'definite_counts': certain.tolist(), 'possible_counts': maybe.tolist()})+'\n')
                if completed % 4096 == 0:
                    log.flush()
                    print(json.dumps({'pivotal_samples_completed': completed,
                        'compute_seconds': time.perf_counter()-compute_start}),flush=True)
        compute_seconds = time.perf_counter()-compute_start
        rows = [threshold | {'definite_count': int(definite[i]), 'possible_count': int(possible[i]),
            'numerically_ambiguous_count': int(possible[i]-definite[i]),
            'empirical_cdf_lower_count_ratio_exact': str(F(int(definite[i]),SAMPLES)),
            'empirical_cdf_upper_count_ratio_exact': str(F(int(possible[i]),SAMPLES)),
            'maximum_score_enclosure_width': float(max_enclosure_width[i])} |
            cdf_upper_limit(int(possible[i]),SAMPLES) for i,threshold in enumerate(thresholds)]
        result = {'status': 'completed', 'samples': completed, 'rows': rows,
            'monte_carlo_family_error_exact': str(ALPHA),
            'gaussian_coordinates_drawn': gaussian_coordinates_drawn, 'chi_square_variates_drawn': chi_square_variates_drawn,
            'direction_projections_computed': completed*3125,
            'sample_threshold_classifications': completed*3,
            'maximum_absolute_gaussian': maximum_abs_gaussian, 'chi_square_range': [q_min,q_max],
            'preparation_seconds': preparation_seconds, 'compute_seconds': compute_seconds,
            'total_seconds': time.perf_counter()-start,
            'new_simulation_evaluations': 0, 'raw_response_records_read': 0,
            'new_statistical_fits': 0, 'new_recommendations': 0,
            'conclusion_scope': 'Conditional on the fixed development thresholds, a one-sided statistical feasibility screen of this confidence-band family. Non-exclusion does not establish valid calibration.',
            'limitations': 'Monte Carlo coverage assumes ideal independent Gaussian and chi-square draws. Numerical enclosures cover the generated machine inputs; pseudorandom distributional error is not quantified. The 32/64 reference concerns safe-portfolio existence in this panel, not a population performance requirement.'}
        save(OUTPUT/'result.json',result)
        print(json.dumps(result,ensure_ascii=False),flush=True)
    except Exception as error:
        save(OUTPUT/'failure.json',{'exception': type(error).__name__, 'message': str(error),
            'samples_completed': completed, 'definite_counts': definite.tolist(), 'possible_counts': possible.tolist(),
            'gaussian_coordinates_drawn': gaussian_coordinates_drawn, 'chi_square_variates_drawn': chi_square_variates_drawn,
            'seconds': time.perf_counter()-start})
        raise


if __name__ == '__main__':
    run()
