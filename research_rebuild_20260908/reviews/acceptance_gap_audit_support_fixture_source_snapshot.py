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
        source = 'exact_override'
    else:
        first = F.from_float(float.fromhex(record['proposal_variance_hex'][key]))
        source = 'binary64_hex'
    points = [(first, source)] + [(F(value), 'additional_exact') for value in record['additional_variance_points_exact'][key]]
    assert len(points) == record['evaluations_per_design'][key] and len(set(v for v, _ in points)) == len(points)
    assert all(F(1, 2) <= v <= F(8, 5) for v, _ in points)
    return points


def risk_classification(lower, upper):
    assert lower is None or lower <= upper
    if upper <= 0:
        return 'accepted'
    if lower is None:
        return 'missing_lower'
    if lower > 0:
        return 'positive_lower'
    return 'cross_zero'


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


def fixture_checks():
    assert risk_classification(None, F(0)) == 'accepted'
    assert risk_classification(None, F(1)) == 'missing_lower'
    assert risk_classification(F(0), F(1)) == 'cross_zero'
    assert risk_classification(F(1), F(2)) == 'positive_lower'
    objectives = ((F(1, 4), F(3, 4)), (F(1, 2), F(1, 2)), (F(3, 4), F(1, 4)))
    assert exact_hv(objectives, (0, 1, 2)) == F(3, 8)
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
    if not args.fixtures:
        parser.error('The complete output schema is not yet frozen; only independent fixtures are currently available')
    result = fixture_checks()
    result.update(checked_at_utc=datetime.now(timezone.utc).isoformat(), audit_source_sha256=sha(__file__))
    save(args.output, result)
    print(json.dumps({'status': result['status'], 'output': str(args.output)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
