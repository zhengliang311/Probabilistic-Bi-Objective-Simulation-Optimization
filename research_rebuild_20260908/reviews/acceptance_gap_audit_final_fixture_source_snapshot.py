"""Standard-library independent audit of the fixed-witness acceptance gap.

Reads only previously saved recommendation/statistic summaries and diagnostic
artifacts. No raw response parser, RNG, fitting routine or production inference
module is imported. Decimal point reconstructions are member checks, not a
second outward interval implementation over all supplied statistics.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
import hashlib
from itertools import combinations, product
import json
import math
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/sampling_design_performance'
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
WITNESSES = ((20, 1630, 2765), (395, 1646, 2920), (521, 1796, 3070))
BETAS = ((F(-11, 20), F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50)),
         (F(-2, 5), F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50)),
         (F(-3, 10), F(3, 50), F(-3, 25), F(-1, 10), F(-2, 25), F(-3, 50)))
H0 = (F(5367, 10000), F(16749, 40000), F(11041, 32000))
WITNESS_HV = (F(9993, 20000), F(3833, 10000), F(6237, 20000))
Z_PLUS = F(1281551565545, 10**12)
Z_INTERVAL = (F(160193945693, 125000000000), F(256310313109, 200000000000))
DECIMAL_PRECISION = 100
MEMBER_TOLERANCE = D('1e-65')
RHOS = ('1/2', '4/5', '9/10', '1')
CLASSES = ('accepted', 'positive_lower', 'cross_zero', 'missing_lower')
VALIDATION = 'audit/sampling_design_performance_delivery_validation.json'
VALIDATION_SHA = 'a2d73a5646c34542b4a185df64ba162fcd2b3ac58919b27264d11d22830dc0d0'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def serial(value):
    if isinstance(value, (F, D)):
        return str(value)
    if isinstance(value, dict):
        return {str(k): serial(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [serial(v) for v in value]
    return value


def save(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as handle:
        json.dump(serial(value), handle, ensure_ascii=False, indent=2, allow_nan=False)


def decimal(value):
    value = F(value)
    return D(value.numerator)/D(value.denominator)


def interval(record):
    low, high = map(F, record)
    assert low <= high
    return low, high


def midpoint(record):
    low, high = interval(record)
    return (low+high)/2


def contains_member(record, value, *, tolerance=MEMBER_TOLERANCE):
    low, high = interval(record)
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        assert decimal(low)-tolerance <= value <= decimal(high)+tolerance, (record, str(value))


def exact_hv(objectives, keys):
    keys = tuple(keys)
    assert len(keys) <= 3 and len(keys) == len(set(keys))
    value = F(0)
    for size in range(1, len(keys)+1):
        for subset in combinations(keys, size):
            value += (-1)**(size+1)*(1-max(objectives[k][0] for k in subset))*(1-max(objectives[k][1] for k in subset))
    return value


def public_formula():
    features, scales, objectives = [], [], []
    for a, r, b, d, h in product(range(5), repeat=5):
        features.append((F(1), F(a, 4), F(r, 4), F(b, 4), F(d, 4), F(h, 4)))
        scales.append(F(208+4*a-a*a-8*r-6*b-7*d-4*h, 400))
        objectives.append((F(24+55*a+12*r+8*b+8*d+6*h, 400),
                           F(244-55*a+8*r+12*b+6*d+8*h, 400)))
    return tuple(features), tuple(scales), tuple(objectives)


def check_public(record):
    features, scales, objectives = public_formula()
    assert tuple(tuple(map(F, row)) for row in record['features']) == features
    assert tuple(map(F, record['scales'])) == scales
    assert tuple(tuple(map(F, row)) for row in record['objectives']) == objectives
    assert tuple(map(F, record['offsets'])) == (F(0),)*3125
    assert tuple(map(F, record['intercept_bounds'])) == (F(-7, 10), F(-1, 5))
    assert tuple(map(F, record['variance_bounds'])) == (F(1, 2), F(8, 5))
    assert record['capacity'] == 3 and record['regression_rank'] == 6
    assert record['public_identity'] == digest({k: v for k, v in record.items() if k != 'public_identity'})
    return features, scales, objectives


def recover_variance_points(record, key):
    override = record['proposal_variance_exact_overrides']
    if str(key) in override:
        first = F(override[str(key)])
        assert float(first).hex() == record['proposal_variance_hex'][key]
        source = 'proposal_variance_exact_override'
    else:
        first = F.from_float(float.fromhex(record['proposal_variance_hex'][key]))
        source = 'proposal_variance_hex_exact_binary64'
    points = [(first, source)] + [(F(value), 'additional_variance_point_exact') for value in record['additional_variance_points_exact'][key]]
    assert len(points) == record['evaluations_per_design'][key] and len(set(v for v, _ in points)) == len(points)
    assert all(F(1, 2) <= v <= F(8, 5) for v, _ in points)
    return points


def risk_classification(lower, upper):
    assert lower is None or (upper is not None and lower <= upper)
    if upper is not None and upper <= 0:
        return 'accepted'
    if lower is None:
        return 'missing_lower'
    if lower > 0:
        return 'positive_lower'
    return 'cross_zero'


def identity(row):
    w, rep, method, n = (row[k] for k in ('world_index', 'replication', 'method', 'budget'))
    assert type(w) is int and w in range(3)
    assert type(rep) is int and rep in range(64)
    assert type(n) is int and n in BUDGETS and method in METHODS
    return w, rep, method, n


def equal_fields(actual, expected):
    for key, value in expected.items():
        assert actual[key] == serial(value), (key, actual[key], serial(value))


def exact_field(actual, key, value):
    assert (actual[key] is None if value is None else F(actual[key]) == value), (key, actual[key], value)


def contains_exact_interval(record, bounds):
    low, high = interval(record)
    assert low <= bounds[0] <= bounds[1] <= high


def rational_statistics(values):
    values = tuple(F(x) for x in values if x is not None)
    if not values:
        return None
    return {'count': len(values), 'minimum_exact': str(min(values)),
            'mean_exact': str(sum(values, F(0))/len(values)), 'maximum_exact': str(max(values))}


def direction_geometry(phi, inverse):
    h = sum((phi[i]*inverse[i][j]*phi[j] for i in range(6) for j in range(6)), F(0))
    w = sum((inverse[0][j]*phi[j] for j in range(6)), F(0))
    sh = sum((phi[i]*inverse[i][j]*phi[j] for i in range(1, 6) for j in range(1, 6)), F(0))
    return h, w, sh, h-w*w/inverse[0][0]


def integer_frontier_optimum(objectives, feasible):
    """Independent integer strip-area DP; no production optimizer import."""
    points = sorted(set((int(400*objectives[k][0]), int(400*objectives[k][1])) for k in feasible))
    frontier, low_y = [], 401
    for x, y in points:
        if y < low_y:
            frontier.append((x, y)); low_y = y
    if not frontier:
        return F(0)
    dp = [(400-x)*(400-y) for x, y in frontier]
    best = max(dp)
    for _ in range(2):
        next_dp = []
        for j, (x, y) in enumerate(frontier):
            next_dp.append(max([dp[j]]+[dp[i]+(400-x)*(frontier[i][1]-y) for i in range(j)]))
        dp = next_dp
        best = max(best, max(dp))
    return F(best, 160000)


def verify_witnesses(records, geometry, features, scales, objectives):
    assert len(records) == len(geometry['worlds']) == 3
    counts = Counter()
    for w, witness in enumerate(records):
        old = geometry['worlds'][w]
        assert old['world_index'] == w and F(old['variance']) == 1
        assert F(old['theta']) == BETAS[w][0]+F(1, 2)
        assert tuple(map(F, old['z_interval'])) == Z_INTERVAL
        assert not old['uncertain_keys']
        feasible, margin_feasible = [], []
        for key, phi in enumerate(features):
            mean = sum((x*b for x, b in zip(phi, BETAS[w])), F(0))
            lo, hi = (mean+z*scales[key] for z in Z_INTERVAL)
            assert hi <= 0 or lo > 0
            if hi <= 0:
                feasible.append(key)
            assert hi <= F(-1, 20) or lo > F(-1, 20)
            if hi <= F(-1, 20):
                margin_feasible.append(key)
            counts['true_design_classifications_checked'] += 1
        assert feasible == old['feasible_keys'] == old['possibly_feasible_keys']
        assert integer_frontier_optimum(objectives, feasible) == H0[w]
        assert integer_frontier_optimum(objectives, margin_feasible) == WITNESS_HV[w]
        assert F(old['optimum_lower_exact']) == F(old['optimum_upper_exact']) == H0[w]
        saved = [r for r in old['margin_restricted_optima'] if F(r['additional_quantile_margin']) == F(1, 20)]
        assert len(saved) == 1 and tuple(saved[0]['optimizer_keys']) == WITNESSES[w]
        assert F(saved[0]['optimum_lower_exact']) == F(saved[0]['optimum_upper_exact']) == WITNESS_HV[w]
        equal_fields(witness, {'world_index': w, 'keys': list(WITNESSES[w]), 'true_variance_exact': '1',
                              'feasible_keys': feasible})
        assert tuple(map(F, witness['true_beta_exact'])) == BETAS[w]
        assert tuple(map(F, witness['z_interval'])) == Z_INTERVAL
        exact_field(witness, 'h0_exact', H0[w]); exact_field(witness, 'margin_exact', F(1, 20))
        exact_field(witness, 'witness_hv_exact', exact_hv(objectives, WITNESSES[w]))
        exact_field(witness, 'witness_relative_hv_exact', WITNESS_HV[w]/H0[w])
        assert WITNESS_HV[w] > F(9, 10)*H0[w]
        assert len(witness['per_design']) == 3
        for row, key in zip(witness['per_design'], WITNESSES[w]):
            assert row['design_key'] == key
            mean = sum((x*b for x, b in zip(features[key], BETAS[w])), F(0))
            exact_field(row, 'true_mean_exact', mean)
            contains_exact_interval(row['true_quantile_interval'], tuple(mean+z*scales[key] for z in Z_INTERVAL))
            assert interval(row['true_quantile_interval'])[1] <= F(-1, 20)
        counts['true_oracle_HV_checked'] += 1
        counts['margin_oracle_HV_checked'] += 1
        counts['witness_portfolios_checked'] += 1
    return counts


def independent_support_member(phi, geometry, covariance00, coefficient_intervals,
                               sse_interval, n, critical, variance, scale):
    """The exact saved midpoint member, evaluated with 100-digit Decimal.

    Concavity is not used as an optimizer here: the variance is an exact
    previously saved evaluation point. No new variance candidate is proposed.
    """
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        coefficients = tuple(decimal(midpoint(x)) for x in coefficient_intervals)
        residual = decimal(midpoint(sse_interval))
        v, cutoff = decimal(variance), decimal(critical)
        h, w, _, conditional = map(decimal, geometry)
        covariance00 = decimal(covariance00)
        mean = sum((decimal(x)*beta for x, beta in zip(phi, coefficients)), D(0))
        mu = coefficients[0]
        radius = v*(cutoff+n-D(n)*(D(n)*v/residual).ln())-residual
        low, high = decimal(F(-7, 10)), decimal(F(-1, 5))
        distance = max(D(0), low-mu, mu-high)
        threshold = distance*distance/covariance00
        if radius < threshold-MEMBER_TOLERANCE:
            return {'slice_nonempty': False, 'radius': radius, 'slice_distance': radius-threshold}
        if radius < threshold:
            return {'slice_nonempty': None, 'radius': radius, 'slice_distance': radius-threshold}
        optimum_intercept = mu+w*(radius/h).sqrt()
        projected_intercept = min(high, max(low, mu))
        projection = mean+w*(projected_intercept-mu)/covariance00
        if low <= optimum_intercept <= high:
            support = mean+(h*radius).sqrt()
            branch = 'unrestricted'
        else:
            face = low if optimum_intercept < low else high
            remaining = radius-(face-mu)**2/covariance00
            if remaining < 0:
                return {'slice_nonempty': None, 'radius': radius, 'slice_distance': remaining}
            support = mean+w*(face-mu)/covariance00+(conditional*remaining).sqrt()
            branch = 'lower_face' if face == low else 'upper_face'
        scale_term = decimal(Z_PLUS)*decimal(scale)*v.sqrt()
        return {'slice_nonempty': True, 'branch': branch, 'radius': radius,
                'support': support, 'scale': scale_term, 'total': support+scale_term,
                'projection': projection, 'projection_total': projection+scale_term,
                'midpoint_mean': mean, 'support_minus_midpoint_mean': support-mean,
                'variance': v, 'intercept_optimum_unrestricted': optimum_intercept}


def sqrt_enclosure(value, digits=110):
    """Independent rational enclosure; integer comparisons prove its direction."""
    value = F(value)
    assert value >= 0
    denominator = 10**digits
    floor = math.isqrt(value.numerator*denominator**2//value.denominator)
    low = F(floor, denominator)
    high = low if low*low == value else F(floor+1, denominator)
    assert low*low <= value <= high*high
    return low, high


def verify_point(point, v_source, rec, phi, g, c00, scale, beta, counts):
    v, source = v_source
    equal_fields(point, {'variance_source': source, 'new_fixed_point_arithmetic_evaluations': 1})
    exact_field(point, 'variance_exact', v)
    assert type(point['common_feasible']) is bool
    counts['saved_variance_points_checked'] += 1
    member = independent_support_member(phi, g, c00, rec['coefficient_estimate_intervals'],
        rec['sse_interval'], rec['budget'], F(rec['critical_upper_exact']), v, scale)
    contains_member(point['radius_interval'], member['radius'])
    lo0, hi0 = interval(rec['coefficient_estimate_intervals'][0])
    distance = max(F(0), F(-7, 10)-lo0, hi0-F(-1, 5))
    common = interval(point['radius_interval'])[0] >= distance**2/c00
    assert point['common_feasible'] == common
    counts['common_feasible_points'] += common
    counts['point_status_'+point['status']] += 1
    if not common:
        assert point['status'] == 'common_feasibility_undetermined'
        for key in ('branch', 'support_interval', 'scale_interval', 'total_interval', 'signed_components',
                    'total_excess_over_true_quantile_interval', 'feasible_projection_value_interval',
                    'common_feasible_lower_exact'):
            assert point[key] is None
        return
    assert member['slice_nonempty'] is True
    contains_member(point['feasible_projection_value_interval'], member['projection_total'])
    projection_lower = interval(point['feasible_projection_value_interval'])[0]
    if point['status'] == 'support_branch_undetermined':
        assert point['branch'] in ('face_radius_unresolved', 'support_branch_unresolved')
        for key in ('support_interval', 'scale_interval', 'total_interval', 'signed_components',
                    'total_excess_over_true_quantile_interval'):
            assert point[key] is None
        exact_field(point, 'common_feasible_lower_exact', projection_lower)
        counts['projection_only_points_checked'] += 1
        return
    assert point['status'] == 'support_reconstructed'
    expected_branch = {'unrestricted': 'unrestricted_slab_support',
                       'lower_face': 'lower_slab_face', 'upper_face': 'upper_slab_face'}[member['branch']]
    if point['branch'] != expected_branch:
        # A certified interval can include a support-branch contact; it must
        # still enclose the independently evaluated member's support value.
        with localcontext() as ctx:
            ctx.prec = DECIMAL_PRECISION
            gap = min(abs(member['intercept_optimum_unrestricted']-decimal(F(-7, 10))),
                      abs(member['intercept_optimum_unrestricted']-decimal(F(-1, 5))))
            assert gap <= MEMBER_TOLERANCE
        counts['member_branch_contacts'] += 1
    for field, value in (('support_interval', member['support']), ('scale_interval', member['scale']),
                         ('total_interval', member['total']), ('fitted_direction_interval', member['midpoint_mean'])):
        contains_member(point[field], value)
    exact_field(point, 'common_feasible_lower_exact', max(projection_lower, interval(point['total_interval'])[0]))
    true_center = sum((x*b for x, b in zip(phi, beta)), F(0))
    exact_field(point, 'true_direction_exact', true_center)
    truth_interval = tuple(true_center+z*scale for z in Z_INTERVAL)
    contains_exact_interval(point['true_quantile_interval'], truth_interval)
    parts = point['signed_components']
    assert set(parts) == {'estimation_error_interval', 'support_expansion_interval',
                          'variance_scale_shift_interval', 'quantile_bracket_correction_interval'}
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        estimation = member['midpoint_mean']-decimal(true_center)
        expansion = member['support']-member['midpoint_mean']
        shift = decimal(Z_PLUS)*decimal(scale)*(decimal(v).sqrt()-1)
        contains_member(parts['estimation_error_interval'], estimation)
        contains_member(parts['support_expansion_interval'], expansion)
        contains_member(parts['variance_scale_shift_interval'], shift)
        for z in Z_INTERVAL:
            correction = decimal((Z_PLUS-z)*scale)
            contains_member(parts['quantile_bracket_correction_interval'], correction)
            excess = member['total']-decimal(true_center+z*scale)
            contains_member(point['total_excess_over_true_quantile_interval'], excess)
            assert abs(estimation+expansion+shift+correction-excess) < D('1e-90')
    counts['support_points_checked'] += 1
    counts['signed_component_intervals_checked'] += 4


def verify_design(row, rec, prepared, features, scales, counts):
    w, rep, method, n = identity(row)
    assert identity(rec) == (w, rep, method, n)
    key = row['design_key']; assert type(key) is int and key in WITNESSES[w]
    phi, scale = features[key], scales[key]
    inverse = tuple(tuple(map(F, x)) for x in prepared['inverse_precision_exact'])
    g = direction_geometry(phi, inverse)
    assert g == tuple(map(F, prepared['design_geometry_exact'][key])) == tuple(map(F, row['direction_geometry_exact']))
    assert g[0] > 0 and g[2] >= 0 and g[3] >= 0
    exact_field(row, 'known_scale_exact', scale)
    no_grid = rec['numerical_abstention'] or rec['empty_parameter_intersection']
    quantum = F(rec['risk_quantum_exact']); assert quantum == F(1, 10**12)
    lgrid = None if no_grid else rec['lower_risk_grid'][key]
    ugrid = None if no_grid else rec['upper_risk_grid'][key]
    assert lgrid is None or type(lgrid) is int
    assert ugrid is None or type(ugrid) is int
    lower, upper = (None if lgrid is None else lgrid*quantum), (None if ugrid is None else ugrid*quantum)
    exact_field(row, 'qL_exact', lower); exact_field(row, 'qU_exact', upper)
    exact_field(row, 'gap_exact', None if lower is None else upper-lower)
    assert row['risk_classification'] == risk_classification(lower, upper)
    assert type(row['accepted']) is type(row['recommended']) is bool
    assert row['accepted'] == (key in rec['accepted_keys']) == (upper is not None and upper <= 0)
    assert row['recommended'] == (key in rec['recommended_keys'])
    equal_fields(row, {'optimization_converged': None if no_grid else rec['optimization_converged'][key],
        'evaluations': 0 if no_grid else rec['evaluations_per_design'][key],
        'missing_reason': 'numerical_abstention' if rec['numerical_abstention'] else
        'empty_parameter_intersection' if rec['empty_parameter_intersection'] else
        'no_common_feasible_lower' if lower is None else None})
    correction_upper = F(row['physical_quantile_correction_upper_exact'])
    # All-Fraction square-root enclosure proves the global correction direction.
    sqrt_lo, sqrt_hi = sqrt_enclosure(F(8, 5))
    multiplier = (Z_PLUS-Z_INTERVAL[0])*scale
    assert multiplier*sqrt_hi <= correction_upper < multiplier*sqrt_hi+F(1, 10**65)
    assert correction_upper < F(689, 10**15)
    adjusted = None if lower is None else lower-correction_upper
    exact_field(row, 'physical_adjusted_lower_exact', adjusted)
    assert row['physical_region_blocked'] == (None if adjusted is None else adjusted > 0)
    if row['risk_classification'] == 'positive_lower':
        assert adjusted > F(311, 10**15)
    true_mean = sum((x*b for x, b in zip(phi, BETAS[w])), F(0))
    exact_field(row, 'true_mean_exact', true_mean)
    contains_exact_interval(row['true_quantile_interval'], tuple(true_mean+z*scale for z in Z_INTERVAL))
    original_points = [] if no_grid else recover_variance_points(rec, key)
    assert len(row['point_records']) == len(original_points)
    for p, old_point in zip(row['point_records'], original_points):
        verify_point(p, old_point, rec, phi, g, inverse[0][0], scale, BETAS[w], counts)
    lower_points = [(i, F(p['common_feasible_lower_exact'])) for i, p in enumerate(row['point_records'])
                    if p['common_feasible_lower_exact'] is not None]
    best = max((v for _, v in lower_points), default=None)
    chosen = next((i for i, v in lower_points if v == best), None)
    assert row['display_point_index'] == chosen
    exact_field(row, 'maximum_reconstructed_point_lower_exact', best)
    exact_field(row, 'saved_lower_minus_reconstructed_point_lower_exact',
                None if lower is None or best is None else lower-best)
    counts['design_rows_checked'] += 1
    counts['risk_class_'+row['risk_classification']] += 1


def verify_portfolio(p, directions, rec, evaluation, witness, objectives, counts):
    w, rep, method, n = identity(p)
    assert identity(rec) == identity(evaluation) == (w, rep, method, n)
    for key in ('unsafe', 'empty', 'all_witness_accepted', 'full_hv_comparison_applicable', 'optimizer_consistency_violation'):
        assert type(p[key]) is bool
    selected = rec['recommended_keys']; accepted = rec['accepted_keys']
    assert len(selected) <= 3 and len(set(selected)) == len(selected)
    assert set(selected) <= set(accepted)
    for key in selected+accepted:
        assert type(key) is int and key in range(3125)
    if not (rec['numerical_abstention'] or rec['empty_parameter_intersection']):
        assert [i for i, value in enumerate(rec['upper_risk_grid']) if value <= 0] == accepted
        counts['saved_grid_acceptance_signs_checked'] += 3125
    hv = exact_hv(objectives, selected)
    feasible = set(witness['feasible_keys'])
    fhv = exact_hv(objectives, [key for key in selected if key in feasible])
    unsafe = any(k not in feasible for k in selected)
    all_accepted = all(d['accepted'] for d in directions)
    assert F(rec['hypervolume_exact']) == hv
    assert F(evaluation['feasible_hypervolume_exact']) == fhv <= H0[w]
    assert evaluation['unsafe'] == unsafe and evaluation['empty'] == (not selected)
    assert F(evaluation['relative_hypervolume_exact']) == fhv/H0[w]
    successes = {rho: bool(selected) and not unsafe and fhv >= F(rho)*H0[w] for rho in RHOS}
    assert set(evaluation['safe_quality_success']) == set(RHOS)
    assert all(type(x) is bool for x in evaluation['safe_quality_success'].values())
    assert evaluation['safe_quality_success'] == successes
    arithmetic_calls = sum(x['new_fixed_point_arithmetic_evaluations'] for d in directions for x in d['point_records'])
    equal_fields(p, {'witness_keys': list(WITNESSES[w]), 'recommended_keys': selected,
        'all_witness_accepted': all_accepted, 'witness_accepted_count': sum(d['accepted'] for d in directions),
        'unsafe': unsafe, 'empty': not selected, 'safe_quality_success': successes,
        'full_hv_comparison_applicable': all_accepted,
        'full_hv_dominates_witness': hv >= WITNESS_HV[w] if all_accepted else None,
        'optimizer_consistency_violation': all_accepted and hv < WITNESS_HV[w],
        'classification_counts': dict(Counter(d['risk_classification'] for d in directions)),
        'new_fixed_point_arithmetic_evaluations': arithmetic_calls,
        'new_response_calls': 0, 'new_recommendations': 0, 'new_optimization_calls': 0})
    for key, value in (('witness_hv_exact', WITNESS_HV[w]), ('h0_exact', H0[w]),
                       ('recommended_full_hv_exact', hv), ('recommended_feasible_hv_exact', fhv),
                       ('recommended_full_hv_ratio_exact', hv/H0[w]), ('recommended_feasible_hv_ratio_exact', fhv/H0[w])):
        exact_field(p, key, value)
    counts['portfolios_checked'] += 1
    counts['exact_portfolio_hypervolumes_checked'] += 3
    counts['original_unsafe_records_checked'] += unsafe
    counts['optimizer_consistency_violations'] += p['optimizer_consistency_violation']


def verify_summary(summary, portfolios, rows, counts):
    assert len(summary['cells']) == 18
    found = set()
    for cell in summary['cells']:
        w, method, n = cell['world_index'], cell['method'], cell['budget']
        ck = w, method, n
        assert ck not in found; found.add(ck)
        ps = [p for p in portfolios if (p['world_index'], p['method'], p['budget']) == ck]
        ds = [d for d in rows if (d['world_index'], d['method'], d['budget']) == ck]
        assert len(ps) == 64 and len(ds) == 192
        by_rep = {rep: [d for d in ds if d['replication'] == rep] for rep in range(64)}
        pts = [p for d in ds for p in d['point_records']]
        classes = Counter(d['risk_classification'] for d in ds)
        all_count = sum(p['all_witness_accepted'] for p in ps)
        expected = {'records': 64, 'design_checks': 192,
            'all_witness_accepted_count': all_count, 'all_witness_accepted_rate_exact': str(F(all_count, 64)),
            'risk_classification_counts': {name: classes[name] for name in CLASSES},
            'records_with_positive_lower_blocker': sum(any(d['risk_classification'] == 'positive_lower' for d in by_rep[rep]) for rep in range(64)),
            'physical_region_blocked_designs': sum(d['physical_region_blocked'] is True for d in ds),
            'nonconverged_witness_designs': sum(d['optimization_converged'] is False for d in ds),
            'qU_statistics': rational_statistics(d['qU_exact'] for d in ds),
            'qL_statistics': rational_statistics(d['qL_exact'] for d in ds),
            'quantized_gap_statistics': rational_statistics(d['gap_exact'] for d in ds),
            'point_status_counts': dict(Counter(p['status'] for p in pts)),
            'reconstructed_branch_counts': dict(Counter(p['branch'] for p in pts if p['status'] == 'support_reconstructed')),
            'new_fixed_point_arithmetic_evaluations': sum(p['new_fixed_point_arithmetic_evaluations'] for p in pts),
            'original_unsafe_count': sum(p['unsafe'] for p in ps), 'original_empty_count': sum(p['empty'] for p in ps),
            'original_safe_quality_success_counts': {rho: sum(p['safe_quality_success'][rho] for p in ps) for rho in RHOS},
            'full_hv_comparison_count': all_count,
            'optimizer_consistency_violations': sum(p['optimizer_consistency_violation'] for p in ps),
            'full_hv_ratio_statistics': rational_statistics(p['recommended_full_hv_ratio_exact'] for p in ps),
            'feasible_hv_ratio_statistics': rational_statistics(p['recommended_feasible_hv_ratio_exact'] for p in ps)}
        equal_fields(cell, expected)
        counts['summary_cells_checked'] += 1
    assert found == set(product(range(3), METHODS, BUDGETS))
    classes = Counter(d['risk_classification'] for d in rows)
    equal_fields(summary, {'portfolio_records': 1152, 'design_checks': 3456,
        'risk_classification_counts': {name: classes[name] for name in CLASSES},
        'all_witness_accepted_count': sum(p['all_witness_accepted'] for p in portfolios),
        'optimizer_consistency_violations': sum(p['optimizer_consistency_violation'] for p in portfolios),
        'new_fixed_point_arithmetic_evaluations': sum(p['new_fixed_point_arithmetic_evaluations'] for p in portfolios),
        'original_unsafe_count': sum(p['unsafe'] for p in portfolios),
        'original_empty_count': sum(p['empty'] for p in portfolios),
        'new_response_calls': 0, 'new_recommendations': 0, 'new_optimization_calls': 0})


def full_audit(source):
    began = time.monotonic()
    source = Path(source).resolve()
    assert source.is_relative_to(ROOT.resolve()) and not (source/'failure.json').exists()
    complete = read(source/'complete.json')
    assert complete['status'] == 'completed'
    outputs = complete['output_sha256']
    assert set(outputs) == {'witnesses.json', 'rows.json', 'portfolios.json', 'summary.json', 'provenance.json'}
    for name, expected in outputs.items():
        assert sha(source/name) == expected
    started = read(source/'started.json')
    provenance = read(source/'provenance.json')
    source_hashes = complete['source_hashes']
    assert source_hashes == started['source_hashes'] == provenance['source_hashes']
    for name, expected in source_hashes.items():
        assert sha(ROOT/name) == sha(source/'source_snapshot'/name) == expected
    assert sha(ROOT/VALIDATION) == VALIDATION_SHA
    validation = read(ROOT/VALIDATION)
    assert validation['status'] == 'passed'
    known = validation['previous_artifacts_preserved'] | validation['file_sha256']
    ledger = provenance['input_files']
    assert provenance['status'] == 'completed' and provenance['source_directory'] == SOURCE.relative_to(ROOT).as_posix()
    assert ledger[VALIDATION]['sha256'] == VALIDATION_SHA
    input_bytes = 0
    # The ledger is exhaustive JSON input provenance. Explicit path rejection
    # prevents this auditor from decoding or even hashing raw sample files.
    for name, binding in ledger.items():
        path = (ROOT/name).resolve()
        assert path.is_relative_to(ROOT.resolve()) and path.suffix == '.json'
        assert 'raw' not in [part.lower() for part in path.parts]
        data = path.read_bytes()
        assert hashlib.sha256(data).hexdigest() == binding['sha256']
        assert len(data) == binding['bytes']
        assert binding['sha256'] == (VALIDATION_SHA if name == VALIDATION else known[name])
        input_bytes += len(data)
    assert input_bytes == provenance['input_bytes_read']
    old_prefix = SOURCE.relative_to(ROOT).as_posix()+'/'
    base_names = ['ready.json', 'complete.json', 'results.json', 'public_model.json', 'prepared_designs.json',
                  'evaluation_inputs/geometry.json', 'calibration.json']
    expected_ledger = {VALIDATION, 'reviews/sampling_design_performance_output_independent_audit.json',
                       'outputs/medium_budget_development/protocol.json'} | {old_prefix+x for x in base_names}
    assert expected_ledger <= set(ledger)
    old_ready, old_complete = read(SOURCE/'ready.json'), read(SOURCE/'complete.json')
    inherited_audit = read(ROOT/'reviews/sampling_design_performance_output_independent_audit.json')
    assert old_complete['status'] == 'completed' and inherited_audit['status'] == 'passed'
    assert inherited_audit['audit_unresolved_count'] == 0
    assert old_complete['results_sha256'] == inherited_audit['results_sha256'] == sha(SOURCE/'results.json')
    for name, expected in old_ready['new_source_hashes'].items():
        assert sha(ROOT/name) == expected
    public = read(SOURCE/'public_model.json')
    features, scales, objectives = check_public(public)
    prepared = read(SOURCE/'prepared_designs.json'); calibration = read(SOURCE/'calibration.json')
    expected_prepared = set(product(METHODS, BUDGETS))
    found_prepared = set()
    for method, budgets in prepared.items():
        for nstr, record in budgets.items():
            n = int(nstr); found_prepared.add((method, n))
            assert record['public_identity'] == public['public_identity']
            assert record['sample_size'] == n and record['regression_rank'] == 6
            assert record['prepared_identity'] == digest({k: v for k, v in record.items() if k != 'prepared_identity'})
    assert found_prepared == expected_prepared
    # Explicitly verify the old two-parameter and current six-coefficient
    # formula bridge, while rejecting inheritance of its old prior-safe set.
    original = read(ROOT/'outputs/medium_budget_development/protocol.json')['public_problem']
    assert tuple(tuple(x) for x in original['controls']) == tuple(product(range(5), repeat=5))
    assert tuple(map(F, original['scales'])) == scales
    assert tuple(tuple(map(F, x)) for x in original['objectives']) == objectives
    for phi, old_mean in zip(features, original['means']):
        assert F(old_mean) == F(-1, 2)+sum((x*b for x, b in zip(phi[1:], BETAS[0][1:])), F(0))
    geometry = read(SOURCE/'evaluation_inputs/geometry.json')
    witnesses = read(source/'witnesses.json')
    counts = verify_witnesses(witnesses, geometry, features, scales, objectives)
    rows, portfolios, summary = read(source/'rows.json'), read(source/'portfolios.json'), read(source/'summary.json')
    old_rows = read(SOURCE/'results.json')
    expected_ids = set(product(range(3), range(64), METHODS, BUDGETS))
    assert len(old_rows) == len(portfolios) == 1152 and len(rows) == 3456
    old_index = {identity(r): r for r in old_rows}
    portfolio_index = {identity(r): r for r in portfolios}
    row_index = {(identity(r), r['design_key']): r for r in rows}
    assert set(old_index) == set(portfolio_index) == expected_ids
    assert len(row_index) == 3456 and set(row_index) == {(i, k) for i in expected_ids for k in WITNESSES[i[0]]}
    rec_hashes, stat_hashes = {}, {}
    for idx, old_row in enumerate(old_rows):
        ident = identity(old_row); w, rep, method, n = ident
        names = {kind: old_prefix+f'worlds/world{w}/'+old_row[kind+'_path'] for kind in ('recommendation', 'statistics')}
        for kind, name in names.items():
            allowed = (SOURCE/f'worlds/world{w}'/('recommendations' if kind == 'recommendation' else 'statistics')).resolve()
            assert (ROOT/name).resolve().is_relative_to(allowed)
            assert ledger[name]['sha256'] == old_row[kind+'_sha256']
            expected_ledger.add(name)
        rec, stats = read(ROOT/names['recommendation']), read(ROOT/names['statistics'])
        assert identity(rec) == identity(stats) == ident
        design = prepared[method][str(n)]
        assert rec['public_identity'] == design['public_identity'] == public['public_identity']
        assert rec['prepared_identity'] == design['prepared_identity']
        assert rec['regression_rank'] == 6 and rec['degrees'] == n-6
        assert F(rec['critical_upper_exact']) == F(calibration[str(n)]['c_upper'])
        assert F(rec['optimization_tolerance_exact']) == F(1, 10**8) and rec['max_evaluations_per_design'] == 12
        for field in ('coefficient_estimate_intervals', 'sse_interval', 'public_identity', 'prepared_identity', 'raw_path', 'raw_sha256'):
            assert rec[field] == stats[field]
        assert rec['statistics_path'] == old_row['statistics_path'] and rec['statistics_sha256'] == old_row['statistics_sha256']
        directions = [row_index[ident, key] for key in WITNESSES[w]]
        pf = portfolio_index[ident]
        for item in directions+[pf]:
            equal_fields(item, {'recommendation_source': names['recommendation'],
                'recommendation_sha256': old_row['recommendation_sha256'], 'statistics_source': names['statistics'],
                'statistics_sha256': old_row['statistics_sha256'], 'prepared_identity': design['prepared_identity']})
        for d in directions:
            verify_design(d, rec, design, features, scales, counts)
        verify_portfolio(pf, directions, rec, old_row, witnesses[w], objectives, counts)
        rec_hashes[names['recommendation']] = old_row['recommendation_sha256']
        stat_hashes[names['statistics']] = old_row['statistics_sha256']
        counts['saved_statistic_views_checked'] += 1
        if (idx+1) % 192 == 0:
            print(json.dumps({'audited_recommendations': idx+1, 'design_rows_checked': counts['design_rows_checked']}), flush=True)
    assert expected_ledger == set(ledger)
    verify_summary(summary, portfolios, rows, counts)
    equal_fields(provenance, {'diagnostic_recommendations_read': 1152, 'statistics_records_read': 1152,
        'design_rows': 3456, 'cells': 18, 'new_scalar_responses': 0, 'raw_response_values_parsed': 0,
        'new_fits': 0, 'new_recommendations': 0, 'new_variance_searches': 0, 'new_independent_confirmation_samples': 0})
    assert complete['new_scalar_responses'] == complete['new_recommendations'] == 0
    assert counts['saved_variance_points_checked'] == summary['new_fixed_point_arithmetic_evaluations']
    positives = [F(r['qL_exact']) for r in rows if r['risk_classification'] == 'positive_lower']
    preserved = ROOT/'audit/acceptance_gap_preservation_precheck.json'
    assert read(preserved)['status'] == 'passed'
    return {'status': 'passed', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'source_directory': source.relative_to(ROOT).as_posix(), 'audit_source_sha256': sha(__file__),
        'diagnostic_output_sha256': outputs, 'diagnostic_complete_sha256': sha(source/'complete.json'),
        'diagnostic_started_sha256': sha(source/'started.json'), 'diagnostic_source_hashes': source_hashes,
        'prior_validation_sha256': VALIDATION_SHA, 'preservation_precheck_sha256': sha(preserved),
        'original_results_sha256': sha(SOURCE/'results.json'),
        'inherited_full_audit_sha256': sha(ROOT/'reviews/sampling_design_performance_output_independent_audit.json'),
        'input_files_checked': len(ledger), 'input_hashes': {name: record['sha256'] for name, record in ledger.items()},
        'recommendation_source_hashes': rec_hashes, 'statistic_source_hashes': stat_hashes,
        'counts': dict(counts), 'audit_unresolved_count': 0,
        'diagnostic_unresolved_fixed_points': sum(p['status'] != 'support_reconstructed' for r in rows for p in r['point_records']),
        'risk_classification_counts': summary['risk_classification_counts'],
        'all_witness_accepted_records': [{k: p[k] for k in ('world_index', 'replication', 'method', 'budget',
            'recommended_full_hv_exact', 'recommended_feasible_hv_exact', 'unsafe')} for p in portfolios if p['all_witness_accepted']],
        'minimum_positive_saved_lower_exact': str(min(positives)) if positives else None,
        'maximum_quantized_gap_exact': str(max(F(r['gap_exact']) for r in rows if r['gap_exact'] is not None)),
        'raw_response_values_parsed': 0, 'raw_response_file_bytes_read_by_this_full_audit': 0,
        'sampler_calls': 0, 'new_recommendations': 0, 'new_fits': 0, 'new_variance_searches': 0,
        'independent_normal_quantile_recomputations': 0,
        'exact_scope': ['All 3456 saved integer-grid risk classifications, acceptance labels and gap endpoints',
            'All original variance coordinates and source order, exact override then binary64 or exact additional points',
            'All 1152 complete and feasible-part portfolio hypervolumes, 18 cells and full identity coverage',
            '9375 inherited-quantile-bracket true classifications; three H0 and three margin H0 integer strip-area checks',
            'Global normal-quantile correction via independent integer-square-root rational enclosure',
            'All recommendation/statistic links and provenance hashes; no raw sample file access'],
        'high_precision_scope': {'decimal_digits': DECIMAL_PRECISION, 'member_comparison_absolute_tolerance': str(MEMBER_TOLERANCE),
            'scope': 'Every saved variance point, exact statistic-midpoint member radius/support/projection/scale and signed components; no independent full input-box outward proof and no new continuous optimization'},
        'elapsed_seconds': time.monotonic()-began}


def fixture_checks():
    assert risk_classification(None, F(0)) == 'accepted'
    assert risk_classification(None, F(1)) == 'missing_lower'
    assert risk_classification(F(0), F(1)) == 'cross_zero'
    assert risk_classification(F(1), F(2)) == 'positive_lower'
    objectives = ((F(1, 4), F(3, 4)), (F(1, 2), F(1, 2)), (F(3, 4), F(1, 4)))
    assert exact_hv(objectives, (0, 1, 2)) == F(3, 8)
    assert integer_frontier_optimum(objectives, range(3)) == F(3, 8)
    assert rational_statistics(['1/10', '3/10']) == {'count': 2, 'minimum_exact': '1/10', 'mean_exact': '1/5', 'maximum_exact': '3/10'}
    assert risk_classification(None, None) == 'missing_lower'
    lower, upper = sqrt_enclosure(F(8, 5))
    assert lower*lower < F(8, 5) < upper*upper
    with localcontext() as ctx:
        ctx.prec = DECIMAL_PRECISION
        assert decimal(lower) <= decimal(F(8, 5)).sqrt() <= decimal(upper)+D('1e-99')
        estimates = [['-9/20', '-9/20']]+[['0', '0']]*5
        phi = (F(1), F(0), F(0), F(0), F(0), F(0))
        interior = independent_support_member(phi, (F(1, 1000), F(1, 1000), F(0), F(0)),
                                              F(1, 1000), estimates, ['10', '10'], 10, F(20), F(1), F(1, 2))
        assert interior['branch'] == 'unrestricted' and interior['radius'] == 20
        assert abs(interior['support']-(decimal(F(-9, 20))+decimal(F(1, 50)).sqrt())) < D('1e-95')
        upper_face = independent_support_member(phi, (F(1, 100), F(1, 100), F(0), F(0)),
                                                F(1, 100), estimates, ['10', '10'], 10, F(20), F(1), F(1, 2))
        assert upper_face['branch'] == 'upper_face' and abs(upper_face['support']-decimal(F(-1, 5))) < D('1e-95')
        lower_face = independent_support_member((F(1), F(1), F(0), F(0), F(0), F(0)),
                                                (F(2), F(-1), F(5), F(1)), F(1), estimates,
                                                ['10', '10'], 10, F(20), F(1), F(1, 2))
        assert lower_face['branch'] == 'lower_face'
        expected = decimal(F(-1, 5))+decimal(F(319, 16)).sqrt()
        assert abs(lower_face['support']-expected) < D('1e-95')
        unavailable = independent_support_member(phi, (F(1), F(1), F(0), F(0)), F(1),
                                                 [['1', '1']]+[['0', '0']]*5, ['10', '10'], 10, F(0), F(1), F(1, 2))
        assert unavailable['slice_nonempty'] is False
    return {'status': 'passed_selected_pure_fixtures', 'raw_response_values_parsed': 0,
            'new_simulator_calls': 0, 'new_recommendations': 0,
            'closed_form_support_branch_fixtures': 4}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixtures', action='store_true')
    parser.add_argument('--source', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    if args.fixtures:
        result = fixture_checks()
    else:
        if args.source is None:
            parser.error('--source is required for the full diagnostic audit')
        result = full_audit(args.source)
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(), audit_source_sha256=sha(__file__))
    save(args.output, result)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
