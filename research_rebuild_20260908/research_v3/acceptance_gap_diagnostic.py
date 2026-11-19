"""Read-only diagnostics of fixed witnesses and previously evaluated LR points.

No file access, fitting, random generator, optimizer or recommendation call is
used. Arithmetic at stored variance coordinates is new diagnostic computation,
not a new search. Source authentication is the caller's responsibility.
"""
from __future__ import annotations

from collections import Counter
from decimal import Decimal
from fractions import Fraction as F
from itertools import combinations
import math

from .certified_numeric import Interval
from .regression_lr_information import lr_radius

Z_PLUS = F(1281551565545, 10**12)
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
RHOS = ('1/2', '4/5', '9/10', '1')
CLASSES = ('accepted', 'positive_lower', 'cross_zero', 'missing_lower')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _exact(value):
    if isinstance(value, F) or type(value) is int:
        return F(value)
    if isinstance(value, (str, Decimal)):
        result = F(value)
        return result
    raise TypeError('Use exact Fraction, integer, Decimal or string values')


def _interval(value):
    if isinstance(value, Interval):
        return value
    _require(isinstance(value, (list, tuple)) and len(value) == 2, 'Require two interval endpoints')
    lo, hi = map(_exact, value)
    _require(lo <= hi, 'Reversed interval')
    return Interval(Interval.point(lo).lo, Interval.point(hi).hi)


def _record(value):
    return None if value is None else [str(value.lo), str(value.hi)]


def _keys(keys, size, *, capacity=None):
    keys = tuple(keys)
    _require(len(set(keys)) == len(keys) and all(type(k) is int and 0 <= k < size for k in keys),
             'Invalid or duplicate design keys')
    _require(capacity is None or len(keys) <= capacity, 'Capacity exceeded')
    return keys


def exact_hypervolume(objectives, keys):
    """Exact inclusion-exclusion for a supplied set of at most three points."""
    keys = _keys(keys, len(objectives), capacity=3)
    points = tuple(tuple(map(_exact, objectives[k])) for k in keys)
    _require(all(len(p) == 2 and all(0 <= x <= 1 for x in p) for p in points),
             'Require two minimized objectives in [0,1] and reference (1,1)')
    value = F(0)
    for n in range(1, len(points)+1):
        value += (-1)**(n+1)*sum(((1-max(p[0] for p in subset))*(1-max(p[1] for p in subset))
                                 for subset in combinations(points, n)), F(0))
    return value


def classify_risk(lower_grid, upper_grid, quantum):
    """Classify saved supremum bounds, not point values or probabilities."""
    quantum = _exact(quantum)
    _require(quantum > 0, 'Positive risk quantum required')
    _require(upper_grid is None or type(upper_grid) is int, 'Upper grid must be an integer or missing')
    _require(lower_grid is None or type(lower_grid) is int, 'Lower grid must be an integer or missing')
    _require(upper_grid is not None or lower_grid is None, 'A lower bound without an upper grid is unsupported')
    _require(lower_grid is None or lower_grid <= upper_grid, 'Lower risk exceeds upper risk')
    lower = None if lower_grid is None else lower_grid*quantum
    upper = None if upper_grid is None else upper_grid*quantum
    classification = ('accepted' if upper is not None and upper <= 0 else
                      'positive_lower' if lower is not None and lower > 0 else
                      'cross_zero' if lower is not None else 'missing_lower')
    return {'qL_exact': None if lower is None else str(lower),
            'qU_exact': None if upper is None else str(upper),
            'gap_exact': None if lower is None else str(upper-lower),
            'risk_classification': classification,
            'scope': 'saved outward bounds on the original z_plus joint-LR risk supremum'}


def validate_witness(public_record, geometry_world, witness_keys, *, true_beta_exact,
                     true_variance_exact=None):
    """Validate one predeclared witness from authenticated public geometry.

    The normal quantile bracket is inherited from that geometry's reliable
    classification. This function does not generate a new quantile or CDF.
    The caller supplies and authenticates the old/new parameterization bridge.
    """
    size = len(public_record['features'])
    _require(public_record['capacity'] == 3 and list(map(_exact, public_record['reference'])) == [1, 1],
             'Use the original capacity-three reference')
    keys = _keys(witness_keys, size, capacity=3)
    _require(len(keys) == 3, 'The declared witness has exactly three designs')
    beta = tuple(map(_exact, true_beta_exact))
    _require(len(beta) == 6, 'Require six explicitly supplied true coefficients')
    variance = _exact(geometry_world['variance'] if true_variance_exact is None else true_variance_exact)
    _require(variance == _exact(geometry_world['variance']) and variance > 0, 'True variance mapping mismatch')
    _require(_exact(public_record['intercept_bounds'][0]) <= beta[0] <= _exact(public_record['intercept_bounds'][1]),
             'True intercept outside the public domain')
    _require(_exact(public_record['variance_bounds'][0]) <= variance <= _exact(public_record['variance_bounds'][1]),
             'True variance outside the public domain')
    zlo, zhi = map(_exact, geometry_world['z_interval'])
    _require(0 < zlo <= zhi == Z_PLUS, 'Require the source-bound physical quantile bracket and z_plus endpoint')
    h0 = _exact(geometry_world['optimum_lower_exact'])
    _require(h0 > 0 and h0 == _exact(geometry_world['optimum_upper_exact']), 'Require a positive exact H0')
    _require(not geometry_world['uncertain_keys'] and geometry_world['feasible_keys'] == geometry_world['possibly_feasible_keys'],
             'True feasible set must be fully classified')
    margin = F(1, 20)
    matching = [r for r in geometry_world['margin_restricted_optima'] if _exact(r['additional_quantile_margin']) == margin]
    _require(len(matching) == 1, 'Require the predeclared 1/20 response-quantile-margin witness')
    saved = matching[0]
    _require(tuple(saved['optimizer_keys']) == keys and saved['uncertain_count'] == 0,
             'Witness differs from the predeclared geometry record')
    hv = exact_hypervolume(public_record['objectives'], keys)
    _require(hv == _exact(saved['optimum_lower_exact']) == _exact(saved['optimum_upper_exact']), 'Witness hypervolume mismatch')
    _require(hv > F(9, 10)*h0, 'Witness must strictly exceed 0.9 H0')
    feasible = _keys(geometry_world['feasible_keys'], size)
    _require(set(keys) <= set(feasible), 'Witness contains a truly infeasible design')
    per_design = []
    for key in keys:
        phi = tuple(map(_exact, public_record['features'][key]))
        _require(len(phi) == 6 and phi[0] == 1, 'Require the original rank-six features')
        scale = _exact(public_record['scales'][key]); offset = _exact(public_record['offsets'][key])
        _require(scale > 0, 'Positive known scale required')
        mean = offset+sum((x*b for x, b in zip(phi, beta)), F(0))
        quantile = mean+_interval([zlo, zhi])*scale*Interval.point(variance).sqrt()
        _require(quantile.hi <= -margin, 'Reliable true physical quantile margin not established')
        per_design.append({'design_key': key, 'true_mean_exact': str(mean),
                           'true_quantile_interval': _record(quantile)})
    return {'world_index': geometry_world['world_index'], 'keys': list(keys),
            'true_beta_exact': list(map(str, beta)), 'true_variance_exact': str(variance),
            'z_interval': [str(zlo), str(zhi)], 'h0_exact': str(h0),
            'witness_hv_exact': str(hv), 'witness_relative_hv_exact': str(hv/h0),
            'margin_exact': str(margin), 'feasible_keys': list(feasible), 'per_design': per_design,
            'quantile_scope': 'Inherited authenticated normal-0.9 bracket; margin is in constraint-response units'}


def saved_variance_points(rec, key, variance_bounds):
    """Recover every original coordinate exactly, including nonbinary caps."""
    _require(type(key) is int and 0 <= key < len(rec['proposal_variance_hex']), 'Invalid point-trace key')
    value = float.fromhex(rec['proposal_variance_hex'][key])
    _require(math.isfinite(value), 'Nonfinite saved point proposal')
    overrides = rec['proposal_variance_exact_overrides']
    if str(key) in overrides:
        first = _exact(overrides[str(key)])
        _require(float(first).hex() == value.hex(), 'Exact override and diagnostic hex disagree')
        first_source = 'proposal_variance_exact_override'
    else:
        first = F.from_float(value)
        first_source = 'proposal_variance_hex_exact_binary64'
    points = [(first, first_source)] + [(_exact(v), 'additional_variance_point_exact')
                                        for v in rec['additional_variance_points_exact'][key]]
    lo, hi = map(_exact, variance_bounds)
    _require(type(rec['evaluations_per_design'][key]) is int and 1 <= rec['evaluations_per_design'][key] <= 12,
             'Stored point count exceeds the original resource limit')
    _require(len(points) == rec['evaluations_per_design'][key] and len({v for v, _ in points}) == len(points),
             'Stored point count or uniqueness mismatch')
    _require(all(lo <= v <= hi for v, _ in points), 'A stored point escaped the public variance domain')
    return points


def _point_record(phi, geometry, inverse, estimates, sse, critical, n, scale, offset,
                  bounds, point, source, true_beta, true_variance, z_interval):
    """Evaluate only one stored point. No derivative, maximizer or new point."""
    h, w, _, conditional = geometry
    c = inverse[0][0]
    radius, _ = lr_radius(point, sse, critical, n)
    maximum_distance = max(F(0), bounds[0]-F(estimates[0].lo), F(estimates[0].hi)-bounds[1])
    common = F(radius.lo) >= maximum_distance**2/c
    result = {'variance_exact': str(point), 'variance_source': source,
              'radius_interval': _record(radius), 'common_feasible': common,
              'status': 'common_feasibility_undetermined', 'branch': None,
              'support_interval': None, 'scale_interval': None, 'total_interval': None,
              'signed_components': None, 'total_excess_over_true_quantile_interval': None,
              'feasible_projection_value_interval': None, 'common_feasible_lower_exact': None}
    if not common:
        return result
    mean = sum((x*b for x, b in zip(phi, estimates)), Interval.point(0))
    clamp = lambda x: min(bounds[1], max(bounds[0], F(x)))
    projected_intercept = _interval([clamp(estimates[0].lo), clamp(estimates[0].hi)])
    root_v = Interval.point(point).sqrt()
    noise = Z_PLUS*scale*root_v
    projection_value = offset+mean+(w/c)*(projected_intercept-estimates[0])+noise
    result.update(feasible_projection_value_interval=_record(projection_value),
                  common_feasible_lower_exact=str(F(projection_value.lo)),
                  projection_scope='Value at the nearest-intercept feasible projection, not the slab support supremum')
    optimum = estimates[0]+w*(radius/h).sqrt()
    if optimum.lo >= bounds[0] and optimum.hi <= bounds[1]:
        support = mean+(h*radius).sqrt()
        branch = 'unrestricted_slab_support'
    elif optimum.lo >= bounds[1] or optimum.hi <= bounds[0]:
        face = bounds[1] if optimum.lo >= bounds[1] else bounds[0]
        displacement = face-estimates[0]
        remaining = radius-displacement.square()/c
        if remaining.lo < 0:
            result.update(status='support_branch_undetermined', branch='face_radius_unresolved')
            return result
        support = mean+(w/c)*displacement+(conditional*remaining).sqrt()
        branch = 'upper_slab_face' if face == bounds[1] else 'lower_slab_face'
    else:
        result.update(status='support_branch_undetermined', branch='support_branch_unresolved')
        return result
    root_true_v = Interval.point(true_variance).sqrt()
    total = offset+support+noise
    true_center = sum((x*b for x, b in zip(phi, true_beta)), F(0))
    true_quantile = offset+true_center+z_interval*scale*root_true_v
    result.update(status='support_reconstructed', branch=branch,
                  support_interval=_record(support), scale_interval=_record(noise), total_interval=_record(total),
                  common_feasible_lower_exact=str(max(F(projection_value.lo), F(total.lo))),
                  fitted_direction_interval=_record(mean), true_direction_exact=str(true_center),
                  true_quantile_interval=_record(true_quantile),
                  signed_components={
                      'estimation_error_interval': _record(mean-true_center),
                      'support_expansion_interval': _record(support-mean),
                      'variance_scale_shift_interval': _record(Z_PLUS*scale*(root_v-root_true_v)),
                      'quantile_bracket_correction_interval': _record((Z_PLUS-z_interval)*scale*root_true_v)},
                  total_excess_over_true_quantile_interval=_record(total-true_quantile),
                  component_scope='Same stored variance point; signed algebraic descriptions, not independent nonnegative causal contributions')
    return result


def diagnose_recommendation(public_record, prepared_record, recommendation, evaluation_row,
                            witness_record, *, point_reconstruction=True):
    """Return three fixed-design rows and one unchanged-portfolio comparison."""
    rec, evaluation, witness = recommendation, evaluation_row, witness_record
    identity = {k: rec[k] for k in ('world_index', 'replication', 'method', 'budget')}
    _require(all(evaluation[k] == v for k, v in identity.items()), 'Evaluation identity mismatch')
    _require(identity['world_index'] == witness['world_index'], 'Wrong-world witness')
    _require(type(identity['replication']) is int and 0 <= identity['replication'] < 64 and
             type(identity['world_index']) is int and identity['world_index'] in range(3) and
             identity['method'] in METHODS and identity['budget'] in BUDGETS, 'Unexpected fixed study identity')
    n = identity['budget']; size = len(public_record['features'])
    _require(rec['public_identity'] == public_record['public_identity'] == prepared_record['public_identity'], 'Public identity mismatch')
    _require(rec['prepared_identity'] == prepared_record['prepared_identity'] and prepared_record['sample_size'] == n,
             'Prepared design identity mismatch')
    _require(rec['regression_rank'] == prepared_record['regression_rank'] == 6 and rec['degrees'] == n-6,
             'Wrong regression rank or degrees')
    keys = _keys(witness['keys'], size, capacity=3)
    _require(len(keys) == 3 and public_record['capacity'] == 3, 'Require the fixed three-design witness')
    accepted = _keys(rec['accepted_keys'], size); selected = _keys(rec['recommended_keys'], size, capacity=3)
    _require(set(selected) <= set(accepted), 'Recommendation is not a subset of accepted designs')
    quantum = _exact(rec['risk_quantum_exact']); _require(quantum == F(1, 10**12), 'Wrong fixed risk quantum')
    _require(_exact(rec['optimization_tolerance_exact']) == F(1, 10**8) and rec['max_evaluations_per_design'] == 12,
             'Wrong fixed numerical configuration')
    no_grid = rec['numerical_abstention'] or rec['empty_parameter_intersection']
    if no_grid:
        _require(not accepted and not selected and not rec['upper_risk_grid'] and not rec['lower_risk_grid'],
                 'Whole-record abstention must have no accepted keys or grid')
    else:
        arrays = ('upper_risk_grid', 'lower_risk_grid', 'per_design_gap_grid', 'optimization_converged',
                  'evaluations_per_design', 'proposal_variance_hex', 'additional_variance_points_exact')
        _require(all(len(rec[name]) == size for name in arrays), 'Incomplete saved design arrays')
    estimates = tuple(_interval(x) for x in rec['coefficient_estimate_intervals'])
    sse = _interval(rec['sse_interval'])
    _require(len(estimates) == 6 and sse.lo >= 0, 'Invalid saved sufficient-statistic intervals')
    inverse = tuple(tuple(map(_exact, row)) for row in prepared_record['inverse_precision_exact'])
    _require(len(inverse) == 6 and all(len(row) == 6 for row in inverse) and inverse[0][0] > 0, 'Invalid inverse information')
    bounds = tuple(map(_exact, public_record['intercept_bounds']))
    variance_bounds = tuple(map(_exact, public_record['variance_bounds']))
    true_beta = tuple(map(_exact, witness['true_beta_exact']))
    true_variance = _exact(witness['true_variance_exact'])
    zlo, zhi = map(_exact, witness['z_interval'])
    _require(len(true_beta) == 6 and 0 < zlo <= zhi == Z_PLUS and true_variance > 0, 'Invalid diagnostic truth or quantile bracket')
    z_interval = _interval([zlo, zhi]); design_rows = []
    for key in keys:
        lower = None if no_grid else rec['lower_risk_grid'][key]
        upper = None if no_grid else rec['upper_risk_grid'][key]
        status = classify_risk(lower, upper, quantum)
        _require((key in accepted) == (status['risk_classification'] == 'accepted'), 'Saved witness acceptance disagrees with upper grid')
        phi = tuple(map(_exact, public_record['features'][key])); scale = _exact(public_record['scales'][key])
        offset = _exact(public_record['offsets'][key]); _require(len(phi) == 6 and phi[0] == 1 and scale > 0, 'Invalid public direction')
        h = sum((phi[i]*inverse[i][j]*phi[j] for i in range(6) for j in range(6)), F(0))
        w = sum((inverse[0][j]*phi[j] for j in range(6)), F(0))
        slope_h = sum((phi[i]*inverse[i][j]*phi[j] for i in range(1, 6) for j in range(1, 6)), F(0))
        geometry = (h, w, slope_h, h-w*w/inverse[0][0])
        _require(h > 0 and slope_h >= 0 and geometry[3] >= 0 and
                 geometry == tuple(map(_exact, prepared_record['design_geometry_exact'][key])), 'Direction geometry mismatch')
        correction = (Z_PLUS-zlo)*scale*Interval.point(variance_bounds[1]).sqrt()
        correction_upper = F(correction.hi)
        adjusted_lower = None if lower is None else lower*quantum-correction_upper
        points = []
        if not no_grid:
            _require(rec['per_design_gap_grid'][key] == (None if lower is None else upper-lower), 'Saved grid gap mismatch')
            original_points = saved_variance_points(rec, key, variance_bounds)
            for v, source in original_points:
                if point_reconstruction and sse.lo > 0:
                    point = _point_record(phi, geometry, inverse, estimates, sse, _exact(rec['critical_upper_exact']), n,
                                          scale, offset, bounds, v, source, true_beta, true_variance, z_interval)
                    point['new_fixed_point_arithmetic_evaluations'] = 1
                else:
                    point = {'variance_exact': str(v), 'variance_source': source, 'common_feasible': None,
                             'status': 'reconstruction_not_requested' if not point_reconstruction else 'nonpositive_sse_lower',
                             'branch': None, 'support_interval': None, 'scale_interval': None, 'total_interval': None,
                             'signed_components': None, 'feasible_projection_value_interval': None,
                             'common_feasible_lower_exact': None, 'new_fixed_point_arithmetic_evaluations': 0}
                points.append(point)
        reconstructed = [(i, _exact(p['common_feasible_lower_exact'])) for i, p in enumerate(points)
                         if p['common_feasible_lower_exact'] is not None]
        display_index = max(reconstructed, key=lambda item: (item[1], -item[0]))[0] if reconstructed else None
        reconstructed_lower = max((x for _, x in reconstructed), default=None)
        true_mean = offset+sum((x*b for x, b in zip(phi, true_beta)), F(0))
        true_quantile = true_mean+z_interval*scale*Interval.point(true_variance).sqrt()
        design_rows.append(identity | {'design_key': key, **status, 'accepted': key in accepted, 'recommended': key in selected,
            'missing_reason': ('numerical_abstention' if rec['numerical_abstention'] else 'empty_parameter_intersection' if
                               rec['empty_parameter_intersection'] else 'no_common_feasible_lower' if lower is None else None),
            'optimization_converged': None if no_grid else rec['optimization_converged'][key],
            'evaluations': 0 if no_grid else rec['evaluations_per_design'][key],
            'known_scale_exact': str(scale), 'direction_geometry_exact': list(map(str, geometry)),
            'physical_quantile_correction_upper_exact': str(correction_upper),
            'physical_adjusted_lower_exact': None if adjusted_lower is None else str(adjusted_lower),
            'physical_region_blocked': None if adjusted_lower is None else adjusted_lower > 0,
            'physical_blocking_scope': 'True proves a positive physical normal-0.9 supremum after the global z_plus correction; False only means this lower bound does not prove it',
            'true_mean_exact': str(true_mean), 'true_quantile_interval': _record(true_quantile),
            'point_records': points, 'display_point_index': display_index,
            'maximum_reconstructed_point_lower_exact': None if reconstructed_lower is None else str(reconstructed_lower),
            'saved_lower_minus_reconstructed_point_lower_exact': None if lower is None or reconstructed_lower is None else str(lower*quantum-reconstructed_lower),
            'lower_comparison_scope': 'Saved quantized global lower is retained unchanged; fixed-point reconstruction is a separate bound, and flooring must be accounted for',
            'display_point_rule': 'largest reconstructed common feasible lower among original points (support or projection); earliest tie, no truth-based selection',
            'branch_scope': 'Reconstructed separately at each original point; old aggregate branch counts are not assigned to designs'})
    hv_witness = exact_hypervolume(public_record['objectives'], keys)
    _require(hv_witness == _exact(witness['witness_hv_exact']), 'Witness HV changed')
    full_hv = exact_hypervolume(public_record['objectives'], selected)
    _require(full_hv == _exact(rec['hypervolume_exact']), 'Saved full deterministic HV mismatch')
    feasible = set(_keys(witness['feasible_keys'], size))
    feasible_hv = exact_hypervolume(public_record['objectives'], [k for k in selected if k in feasible])
    unsafe = any(k not in feasible for k in selected)
    h0 = _exact(witness['h0_exact']); _require(h0 > 0 and feasible_hv <= h0, 'Invalid true feasible optimum reference')
    _require(feasible_hv == _exact(evaluation['feasible_hypervolume_exact']) and unsafe == evaluation['unsafe'],
             'Saved feasible-part evaluation disagrees')
    _require(evaluation['empty'] == (not selected) and _exact(evaluation['relative_hypervolume_exact']) == feasible_hv/h0,
             'Saved empty or relative-HV evaluation disagrees')
    _require(all(evaluation['safe_quality_success'][rho] == (bool(selected) and not unsafe and feasible_hv >= _exact(rho)*h0)
                 for rho in RHOS), 'Saved safety-quality success differs')
    all_accepted = all(r['accepted'] for r in design_rows)
    portfolio = identity | {'witness_keys': list(keys), 'witness_hv_exact': str(hv_witness), 'h0_exact': str(h0),
        'all_witness_accepted': all_accepted, 'witness_accepted_count': sum(r['accepted'] for r in design_rows),
        'recommended_keys': list(selected), 'recommended_full_hv_exact': str(full_hv),
        'recommended_feasible_hv_exact': str(feasible_hv), 'recommended_full_hv_ratio_exact': str(full_hv/h0),
        'recommended_feasible_hv_ratio_exact': str(feasible_hv/h0), 'unsafe': unsafe, 'empty': not selected,
        'safe_quality_success': dict(evaluation['safe_quality_success']),
        'full_hv_comparison_applicable': all_accepted,
        'full_hv_dominates_witness': full_hv >= hv_witness if all_accepted else None,
        'optimizer_consistency_violation': all_accepted and full_hv < hv_witness,
        'classification_counts': dict(Counter(r['risk_classification'] for r in design_rows)),
        'new_fixed_point_arithmetic_evaluations': sum(p['new_fixed_point_arithmetic_evaluations'] for r in design_rows for p in r['point_records']),
        'new_response_calls': 0, 'new_recommendations': 0, 'new_optimization_calls': 0}
    return {'design_rows': design_rows, 'portfolio_record': portfolio}


def _statistics(values):
    values = tuple(map(_exact, values))
    return None if not values else {'count': len(values), 'minimum_exact': str(min(values)),
                                   'mean_exact': str(sum(values, F(0))/len(values)), 'maximum_exact': str(max(values))}


def summarize_diagnostics(portfolio_records, design_rows):
    """Strict full-study aggregation; no new tests or performance intervals."""
    identity = lambda r: tuple(r[k] for k in ('world_index', 'replication', 'method', 'budget'))
    expected = {(w, rep, method, n) for w in range(3) for rep in range(64) for method in METHODS for n in BUDGETS}
    index = {identity(r): r for r in portfolio_records}
    _require(len(portfolio_records) == len(index) == 1152 and set(index) == expected, 'Require all 1152 unique original identities')
    direction_index = {(identity(r), r['design_key']): r for r in design_rows}
    _require(len(design_rows) == len(direction_index) == 3456, 'Require all 3456 unique fixed-witness checks')
    _require(set(direction_index) == {(identity(p), k) for p in portfolio_records for k in p['witness_keys']},
             'Direction rows do not match the fixed witnesses')
    _require(all(r['risk_classification'] in CLASSES and
                 r['accepted'] == (r['risk_classification'] == 'accepted') for r in design_rows),
             'Invalid risk classification or acceptance relation')
    for w in range(3):
        _require(len({tuple(p['witness_keys']) for p in portfolio_records if p['world_index'] == w}) == 1,
                 'The same world must use the same predeclared witness throughout')
    for p in portfolio_records:
        directions = [direction_index[identity(p), k] for k in p['witness_keys']]
        _require(p['witness_accepted_count'] == sum(r['accepted'] for r in directions) and
                 p['all_witness_accepted'] == all(r['accepted'] for r in directions), 'Portfolio/direction acceptance mismatch')
    cells = []
    for w in range(3):
        for n in BUDGETS:
            for method in METHODS:
                selected = [index[w, rep, method, n] for rep in range(64)]
                ds = [direction_index[identity(p), key] for p in selected for key in p['witness_keys']]
                counts = Counter(r['risk_classification'] for r in ds)
                points = [p for r in ds for p in r['point_records']]
                all_count = sum(p['all_witness_accepted'] for p in selected)
                cells.append({'world_index': w, 'budget': n, 'method': method, 'records': 64, 'design_checks': 192,
                    'all_witness_accepted_count': all_count, 'all_witness_accepted_rate_exact': str(F(all_count, 64)),
                    'risk_classification_counts': {key: counts[key] for key in CLASSES},
                    'records_with_positive_lower_blocker': sum(any(direction_index[identity(p), k]['risk_classification'] == 'positive_lower' for k in p['witness_keys']) for p in selected),
                    'physical_region_blocked_designs': sum(r['physical_region_blocked'] is True for r in ds),
                    'nonconverged_witness_designs': sum(r['optimization_converged'] is False for r in ds),
                    'qU_statistics': _statistics(r['qU_exact'] for r in ds if r['qU_exact'] is not None),
                    'qL_statistics': _statistics(r['qL_exact'] for r in ds if r['qL_exact'] is not None),
                    'quantized_gap_statistics': _statistics(r['gap_exact'] for r in ds if r['gap_exact'] is not None),
                    'point_status_counts': dict(Counter(p['status'] for p in points)),
                    'reconstructed_branch_counts': dict(Counter(p['branch'] for p in points if p['status'] == 'support_reconstructed')),
                    'new_fixed_point_arithmetic_evaluations': sum(p['new_fixed_point_arithmetic_evaluations'] for p in points),
                    'original_unsafe_count': sum(p['unsafe'] for p in selected), 'original_empty_count': sum(p['empty'] for p in selected),
                    'original_safe_quality_success_counts': {rho: sum(p['safe_quality_success'][rho] for p in selected) for rho in RHOS},
                    'full_hv_comparison_count': all_count,
                    'optimizer_consistency_violations': sum(p['optimizer_consistency_violation'] for p in selected),
                    'full_hv_ratio_statistics': _statistics(p['recommended_full_hv_ratio_exact'] for p in selected),
                    'feasible_hv_ratio_statistics': _statistics(p['recommended_feasible_hv_ratio_exact'] for p in selected)})
    totals = Counter(r['risk_classification'] for r in design_rows)
    return {'cells': cells, 'portfolio_records': 1152, 'design_checks': 3456,
            'risk_classification_counts': {key: totals[key] for key in CLASSES},
            'all_witness_accepted_count': sum(p['all_witness_accepted'] for p in portfolio_records),
            'optimizer_consistency_violations': sum(p['optimizer_consistency_violation'] for p in portfolio_records),
            'new_fixed_point_arithmetic_evaluations': sum(c['new_fixed_point_arithmetic_evaluations'] for c in cells),
            'original_unsafe_count': sum(p['unsafe'] for p in portfolio_records),
            'original_empty_count': sum(p['empty'] for p in portfolio_records),
            'new_response_calls': 0, 'new_recommendations': 0, 'new_optimization_calls': 0,
            'scope': 'Post hoc explanation of three prespecified positive-margin witnesses in the same saved data; not a new method comparison, causal attribution, or impossibility statement for all high-quality sets'}


__all__ = ['classify_risk', 'exact_hypervolume', 'validate_witness', 'saved_variance_points',
           'diagnose_recommendation', 'summarize_diagnostics']
