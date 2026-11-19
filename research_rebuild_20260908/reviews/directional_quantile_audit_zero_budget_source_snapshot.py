"""Independent exact geometry and numerical checks; no observations or RNG.

The public test model has nine controls and rank one or two.  Formal output
adaptation is added only after its producer schema is fixed.  This module does
not import the production numerical, inference, or distribution routines.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
from itertools import combinations
import json
from math import isqrt
from pathlib import Path
import time

import mpmath as mp

ROOT = Path(__file__).resolve().parents[1]
Z = F(1281551565545, 10**12)
REFERENCE_RADIUS = 8
REFERENCE_PRECISION = 50
REFERENCE_ORDERS = (32, 48)
REFERENCE_BUDGET_SECONDS = 180


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def m(value):
    q = F(value)
    return mp.mpf(q.numerator) / q.denominator


def inverse(matrix):
    n = len(matrix)
    a = [[F(v) for v in row] + [F(i == j) for j in range(n)]
         for i, row in enumerate(matrix)]
    for col in range(n):
        row = next(i for i in range(col, n) if a[i][col])
        a[col], a[row] = a[row], a[col]
        pivot = a[col][col]
        a[col] = [v / pivot for v in a[col]]
        for i in range(n):
            if i != col:
                v = a[i][col]
                a[i] = [x - v*y for x, y in zip(a[i], a[col])]
    return [row[n:] for row in a]


def quadratic(vector, matrix):
    return sum((vector[i]*matrix[i][j]*vector[j]
                for i in range(len(vector)) for j in range(len(vector))), F(0))


def public_geometry(rank):
    if type(rank) is not int or rank not in (1, 2):
        raise ValueError('Only the two public numerical models are supported')
    t = [F(i, 4) for i in range(-4, 5)]
    features = [[F(1)] + ([x] if rank == 2 else []) for x in t]
    scales = [F(1, 2) + x*x/4 for x in t]
    matrix = [[sum((f[i]*f[j]/(s*s) for f, s in zip(features, scales)), F(0))
               for j in range(rank)] for i in range(rank)]
    covariance = inverse(matrix)
    h = [quadratic(f, covariance) for f in features]
    return {'rank': rank, 'budget': 9, 'degrees': 9-rank, 't': t,
            'features': features, 'scales': scales, 'M': matrix, 'C': covariance,
            'h': h}


def sqrt_bounds(value, digits=100):
    value = F(value)
    if value < 0:
        raise ValueError('Negative radicand')
    scale = 10**digits
    a = isqrt(value.numerator * scale*scale // value.denominator)
    lower = F(a, scale)
    upper = lower if lower*lower == value else F(a+1, scale)
    assert lower*lower <= value <= upper*upper
    return lower, upper


def normal_cdf(x):
    return mp.erfc(-x/mp.sqrt(2))/2


def chi_square_survival(x, degrees):
    if x <= 0:
        return mp.mpf(1)
    return mp.gammainc(mp.mpf(degrees)/2, x/2, mp.inf, regularized=True)


def numeric_directions(geometry):
    rank = geometry['rank']
    C = geometry['C']
    # The declared symmetric model has an exactly diagonal covariance.
    assert all(C[i][j] == 0 for i in range(rank) for j in range(rank) if i != j)
    out = []
    for phi, s, h in zip(geometry['features'], geometry['scales'], geometry['h']):
        a = mp.sqrt(m(h))
        d = [m(phi[j])*mp.sqrt(m(C[j][j]))/a for j in range(rank)]
        k = m(Z*s)/a
        assert abs(sum(v*v for v in d)-1) < mp.mpf('1e-45')
        out.append((d, k))
    return out


def envelope_range(geometry, critical, box):
    """High precision actual affine range on a box, not a second outward proof."""
    c = m(critical)
    lows, highs = [mp.mpf(0)], [mp.mpf(0)]
    for d, k in numeric_directions(geometry):
        lo = hi = k
        for a, pair in zip(d, box):
            x, y = (m(v) for v in pair)
            lo += min(-a*x, -a*y)
            hi += max(-a*x, -a*y)
        lows.append(lo/(c+k))
        highs.append(hi/(c+k))
    # max individual minima is a valid lower bound for the max on the box.
    return max(lows), max(highs)


def interval_pair(record):
    if isinstance(record, (list, tuple)):
        assert len(record) == 2
        out = tuple(F(v) for v in record)
    elif isinstance(record, dict):
        out = F(record['lo']), F(record['hi'])
    else:
        raise TypeError('Unknown interval representation')
    assert out[0] <= out[1]
    return out


def contains_numeric(interval, x, tolerance='1e-65'):
    lo, hi = interval_pair(interval)
    eps = mp.mpf(tolerance)
    assert m(lo)-eps <= x <= m(hi)+eps, (str(x), str(lo), str(hi))


def exact_interval_sum(intervals):
    pairs = [interval_pair(v) for v in intervals]
    return (sum((a for a, b in pairs), F(0)), sum((b for a, b in pairs), F(0)))


def normal_box_mass(box):
    return mp.fprod(normal_cdf(m(b))-normal_cdf(m(a)) for a, b in box)


class ReferenceBudgetExhausted(RuntimeError):
    pass


def _reference_guard(deadline):
    if time.monotonic() >= deadline:
        raise ReferenceBudgetExhausted('The fixed shared reference budget was exhausted')


def _unique_cuts(values, lower, upper):
    values = sorted([lower, upper] + [x for x in values if lower < x < upper])
    out = []
    for x in values:
        if not out or abs(x-out[-1]) > mp.mpf('1e-40'):
            out.append(x)
    return out


def _reference_lines(geometry, critical):
    c = m(critical)
    directions = numeric_directions(geometry)
    # On Z1 >= 0 the member with nonpositive t maximizes the paired slope.
    # All +/-t pairs have exactly the same first direction and k.
    indices = range(9) if geometry['rank'] == 1 else range(4, 9)
    lines = [(mp.mpf(0), mp.mpf(0), mp.mpf(0))]
    for i in indices:
        d, k = directions[i]
        lines.append((-d[0]/(c+k), abs(d[1])/(c+k) if len(d) == 2 else mp.mpf(0), k/(c+k)))
    return lines


def _outer_cuts(lines, radius):
    """Topology changes of pairwise crossings, before any integration values."""
    points = []
    for i, j in combinations(range(len(lines)), 2):
        a, b, d = (lines[i][k]-lines[j][k] for k in range(3))
        if b:
            for x in (-radius, radius):
                points.append(-(a*x+d)/b)
        if a == 0 and b:
            points.append(-d/b)
    for i, j, k in combinations(range(len(lines)), 3):
        a1,b1,d1 = (lines[i][u]-lines[j][u] for u in range(3))
        a2,b2,d2 = (lines[i][u]-lines[k][u] for u in range(3))
        determinant = a1*b2-a2*b1
        if abs(determinant) > mp.mpf('1e-45'):
            points.append((a2*d1-a1*d2)/determinant)
    return _unique_cuts(points, mp.mpf(0), radius)


def _inner_cuts(lines, y, radius):
    points = []
    for i,j in combinations(range(len(lines)),2):
        a = lines[i][0]-lines[j][0]
        if abs(a) > mp.mpf('1e-45'):
            points.append(-((lines[i][1]-lines[j][1])*y+lines[i][2]-lines[j][2])/a)
    return _unique_cuts(points,-radius,radius)


def _sf_reference_fast(x, df):
    """Independent closed finite recurrence for the two declared residual df."""
    if x <= 0:
        return mp.mpf(1)
    u=x/2
    if df == 8:
        return mp.exp(-u)*(1+u+u*u/2+u*u*u/6)
    assert df == 7
    return mp.erfc(mp.sqrt(u))+mp.exp(-u)*mp.sqrt(u/mp.pi)*(2+4*u/3+8*u*u/15)


def _gauss_integral(function, left, right, rule, deadline):
    _reference_guard(deadline)
    half=(right-left)/2
    mid=(right+left)/2
    values=[]
    for x,w in rule:
        _reference_guard(deadline)
        values.append(w*function(mid+half*x))
    return half*mp.fsum(values)


def high_precision_reference(geometry, critical, rule, deadline):
    """Fixed-box GL reference only: quadrature-order difference is not an error bound."""
    radius=mp.mpf(REFERENCE_RADIUS)
    rank=geometry['rank']
    lines=_reference_lines(geometry,critical)
    denominator=mp.sqrt(2*mp.pi)
    normal_density=lambda x: mp.exp(-x*x/2)/denominator
    inner_segments=0
    def inner(y):
        nonlocal inner_segments
        cuts=_inner_cuts(lines,y,radius)
        pieces=[]
        for left,right in zip(cuts,cuts[1:]):
            mid=(left+right)/2
            # Pairwise cuts guarantee this same affine member attains the max
            # throughout the open segment.  This is a numerical reference choice.
            a,b,d=max(lines,key=lambda line:line[0]*mid+line[1]*y+line[2])
            inner_segments+=1
            def integrand(x):
                rr=max(mp.mpf(0),a*x+b*y+d)
                return normal_density(x)*_sf_reference_fast(geometry['degrees']*rr*rr,geometry['degrees'])
            pieces.append(_gauss_integral(integrand,left,right,rule,deadline))
        return mp.fsum(pieces)
    if rank == 1:
        value=inner(mp.mpf(0))
        outer_segments=0
    else:
        cuts=_outer_cuts(lines,radius)
        outer_segments=len(cuts)-1
        value=2*mp.fsum(_gauss_integral(lambda y:normal_density(y)*inner(y),a,b,rule,deadline)
                       for a,b in zip(cuts,cuts[1:]))
    return value,{'outer_segments':outer_segments,'inner_segments_evaluated':inner_segments}


def run_references(geometries_and_criticals):
    """All ten predeclared conditions retained, sharing one fixed 180 s budget."""
    started=time.monotonic()
    deadline=started+REFERENCE_BUDGET_SECONDS
    results=[]
    with mp.workdps(REFERENCE_PRECISION):
        rules={}
        exhausted=False
        for order in REFERENCE_ORDERS:
            try:
                _reference_guard(deadline)
                nodes,weights=mp.gauss_quadrature(order,'legendre')
                _reference_guard(deadline)
            except ReferenceBudgetExhausted:
                exhausted=True
                break
            rules[order]=list(zip(nodes,weights))
        for geometry,criticals in geometries_and_criticals:
            for c in criticals:
                rec={'rank':geometry['rank'],'critical_exact':str(c),'estimates':[],
                     'status':'not_completed','precision_digits':REFERENCE_PRECISION,
                     'reference_box_radius':REFERENCE_RADIUS}
                for order in REFERENCE_ORDERS:
                    if exhausted:
                        break
                    try:
                        value,counts=high_precision_reference(geometry,c,rules[order],deadline)
                    except ReferenceBudgetExhausted:
                        exhausted=True
                        break
                    rec['estimates'].append({'order':order,'value':mp.nstr(value,45),**counts})
                if len(rec['estimates'])==2:
                    rec['status']='both_fixed_orders_completed'
                    rec['absolute_order_difference']=mp.nstr(abs(mp.mpf(rec['estimates'][1]['value'])-mp.mpf(rec['estimates'][0]['value'])),40)
                rec['outside_box_probability_reference']=mp.nstr(1-(normal_cdf(mp.mpf(8))-normal_cdf(mp.mpf(-8)))**geometry['rank'],45)
                rec['quadrature_difference_scope']='Convergence diagnostic only; not a rigorous integration error bound.'
                results.append(rec)
    return {'status':'budget_exhausted' if exhausted else 'all_fixed_orders_completed',
            'rows':results,'elapsed_seconds':time.monotonic()-started,
            'shared_budget_seconds':REFERENCE_BUDGET_SECONDS,'new_scalar_responses':0,
            'rigorous_probability_enclosure':False}


def fixtures():
    start = time.monotonic()
    checks = []
    with mp.workdps(90):
        for rank in (1, 2):
            g = public_geometry(rank)
            for i in range(rank):
                for j in range(rank):
                    assert sum(g['M'][i][k]*g['C'][k][j] for k in range(rank)) == F(i == j)
            assert g['M'][0][0] > 0 and all(v > 0 for v in g['h'])
            if rank == 2:
                assert g['M'][0][1] == g['C'][0][1] == 0
            dirs = numeric_directions(g)
            for index, h in enumerate(g['h']):
                lo, hi = sqrt_bounds(h)
                assert lo*lo <= h <= hi*hi
                assert g['h'][index] == g['h'][-index-1]
            # A deliberately nonuniform synthetic box exercises signs and clipping.
            box = [[F(-3, 2), F(1, 3)]] + ([[F(-1, 5), F(7, 4)]] if rank == 2 else [])
            for critical in (F(0), F(2), F(8)):
                lo, hi = envelope_range(g, critical, box)
                for mask in range(1 << rank):
                    z = [m(box[j][(mask >> j) & 1]) for j in range(rank)]
                    point = max([mp.mpf(0)] + [(k-sum(a*v for a, v in zip(d,z)))/(m(critical)+k)
                                                for d,k in dirs])
                    assert lo-mp.mpf('1e-80') <= point <= hi+mp.mpf('1e-80')
                assert chi_square_survival(g['degrees']*hi*hi,g['degrees']) <= chi_square_survival(g['degrees']*lo*lo,g['degrees'])
            checks.append({'rank': rank, 'exact_inverse': True, 'symmetry': True,
                           'positive_variance': True, 'synthetic_box_corners': 3*(1 << rank)})
        for df in (1, 2, 7, 8):
            assert chi_square_survival(0,df) == 1
            assert chi_square_survival(mp.mpf(2),df) > chi_square_survival(mp.mpf(8),df)
        for df in (7,8):
            for x in (mp.mpf('0.001'),mp.mpf(2),mp.mpf(16)):
                assert abs(_sf_reference_fast(x,df)-chi_square_survival(x,df)) < mp.mpf('1e-80')
        nodes,weights=mp.gauss_quadrature(3,'legendre')
        actual=_gauss_integral(lambda x:x**4,mp.mpf(-2),mp.mpf(3),list(zip(nodes,weights)),time.monotonic()+2)
        assert abs(actual-55) < mp.mpf('1e-80')
        lines=[(mp.mpf(0),mp.mpf(0),mp.mpf(0)),(-mp.mpf(1),mp.mpf(1),mp.mpf(0))]
        assert _inner_cuts(lines,mp.mpf(1),mp.mpf(2)) == [mp.mpf(-2),mp.mpf(1),mp.mpf(2)]
        assert abs(normal_box_mass([[F(-1),F(1)]])-mp.erf(1/mp.sqrt(2))) < mp.mpf('1e-80')
    return {'status': 'passed', 'audit_mode': 'synthetic_fixtures', 'checks': checks,
            'new_scalar_responses': 0, 'rng_calls': 0, 'formal_integrals_run': 0,
            'performance_results_parsed': 0, 'elapsed_seconds': time.monotonic()-start}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['fixtures'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    result = fixtures()
    result['checked_at_utc'] = datetime.now(timezone.utc).isoformat()
    result['audit_source_sha256'] = sha(__file__)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
