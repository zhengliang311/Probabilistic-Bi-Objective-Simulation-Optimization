"""Independent exact geometry and high-precision quadrature audit helpers.

No production inference, geometry, interval, or distribution module is used.
Numerical special-function comparisons are diagnostics; the independent
analytic proofs are recorded in constructive_success_integral_review.md.
"""
from fractions import Fraction as F
from itertools import combinations
from math import factorial
import mpmath as mp

mp.mp.dps = 100


def M(value):
    value = F(value)
    return mp.mpf(value.numerator)/value.denominator


def Phi(z):
    return mp.erfc(-z/mp.sqrt(2))/2


def phi(z):
    return mp.exp(-z*z/2)/mp.sqrt(2*mp.pi)


def inside(value, enclosure):
    lo, hi = map(M, enclosure)
    assert lo-mp.mpf('1e-90') <= value <= hi+mp.mpf('1e-90'), (mp.nstr(value, 40), enclosure)


def public_model():
    means, scales, objectives = [], [], []
    for i in range(8):
        for j in range(4):
            u, r = F(i, 7), F(j, 3)
            means.append(-F(31, 50)-F(13, 100)*r+F(3, 50)*u)
            scales.append(F(53, 100)-F(9, 50)*u-F(2, 25)*r)
            objectives.append((F(1, 20)+F(3, 4)*u+F(3, 20)*r,
                               F(1, 20)+F(3, 4)*(1-u)+F(3, 20)*r))
    return means, scales, objectives


def hypervolume(points, keys):
    result = F(0)
    for size in range(1, len(keys)+1):
        sign = 1 if size % 2 else -1
        for subset in combinations(keys, size):
            result += sign*(1-max(points[k][0] for k in subset))*(1-max(points[k][1] for k in subset))
    return result


def all_portfolios(objectives):
    return [(keys, hypervolume(objectives, keys)) for size in range(4)
            for keys in combinations(range(len(objectives)), size)]


def curve_line(curve, r):
    for line in curve['segments']:
        if F(line['left']) <= r <= F(line['right']):
            return line
    raise AssertionError('Saved curve has a gap')


def check_geometry(geometry):
    means, scales, objectives = public_model()
    z = F(geometry['z_plus'])
    portfolios = all_portfolios(objectives)
    curves = geometry['quality_curves']+[geometry['nonempty_curve']]
    rlo, rhi = map(F, geometry['r_bounds'])
    assert (rlo, rhi) == (F(0), F(2))
    assert len(portfolios) == geometry['portfolio_count_including_empty'] == 5489
    assert max(hv for _, hv in portfolios) == F(geometry['maximum_capacity_hypervolume'])
    intercepts, slopes = [-m for m in means], [-z*s for s in scales]
    cuts = {rlo, rhi}
    for i, j in combinations(range(32), 2):
        if slopes[i] != slopes[j]:
            cross = (intercepts[j]-intercepts[i])/(slopes[i]-slopes[j])
            if rlo < cross < rhi:
                cuts.add(cross)
    cuts = sorted(cuts)
    assert list(map(F, geometry['arrangement_breakpoints'])) == cuts
    assert geometry['arrangement_cells'] == len(cuts)-1
    by_threshold = {F(c['threshold']): c for c in geometry['quality_curves']}
    thresholds = sorted(by_threshold)
    for curve in curves:
        assert curve['attainable']
        assert F(curve['segments'][0]['left']) == rlo
        assert F(curve['segments'][-1]['right']) == rhi
        previous = None
        for segment in curve['segments']:
            key = segment['design_key']
            assert F(segment['intercept']) == intercepts[key]
            assert F(segment['slope']) == slopes[key]
            if previous is not None:
                cross = F(segment['left'])
                assert F(previous['right']) == cross
                assert F(previous['intercept'])+F(previous['slope'])*cross == F(segment['intercept'])+F(segment['slope'])*cross
            previous = segment
    checked = 0
    for left, right in zip(cuts, cuts[1:]):
        r = (left+right)/2
        values = [intercepts[k]+slopes[k]*r for k in range(32)]
        best = {h: None for h in thresholds}
        for keys, hv in portfolios:
            if not keys or hv < thresholds[0]:
                continue
            bottleneck = min(values[k] for k in keys)
            for h in thresholds:
                if h > hv:
                    break
                if best[h] is None or bottleneck > best[h]:
                    best[h] = bottleneck
        for h, curve in by_threshold.items():
            line = curve_line(curve, r)
            assert F(line['intercept'])+F(line['slope'])*r == best[h]
            checked += 1
        line = curve_line(geometry['nonempty_curve'], r)
        assert F(line['intercept'])+F(line['slope'])*r == max(values)
        checked += 1
    return {'complete_arrangement_cells': len(cuts)-1, 'curve_cell_comparisons': checked,
            'portfolios_including_empty': len(portfolios), 'quality_curves': len(by_threshold)}


def independent_coefficients(segment, theta, variance, precision, t, c, degrees):
    line = segment['active_line']
    intercept, slope = M(line['intercept']), M(line['slope'])
    theta, variance, precision, t, c = map(M, (theta, variance, precision, t, c))
    D = t/mp.sqrt(degrees)
    if segment['variance_capped']:
        A = (intercept+slope*mp.sqrt(mp.mpf(8)/5)-theta)*mp.sqrt(precision/variance)
        B = D
    else:
        A = (intercept-theta)*mp.sqrt(precision/variance)
        B = D-slope*mp.sqrt(precision/c)
    return A, B, D


def density(q, degrees):
    half = mp.mpf(degrees)/2
    return mp.exp(-q/2)*q**(half-1)/(2**half*mp.gamma(half))


def conditional(q, branch, A, B, D):
    if branch == 'zero_success':
        return mp.mpf(0)
    lower = Phi(-D*mp.sqrt(q))
    upper = mp.mpf(1) if branch == 'unbounded_location' else Phi(A-B*mp.sqrt(q))
    return max(mp.mpf(0), upper-lower)


def normal_derivative_bounds(A, B, left, right):
    # Actual coefficients are fixed; these bounds can be tighter than the
    # production interval-coefficient bounds and must not exceed them.
    zl, zu = sorted((A-B*mp.sqrt(left), A-B*mp.sqrt(right)))
    closest = mp.mpf(0) if zl <= 0 <= zu else min(abs(zl), abs(zu))
    P = phi(closest)
    candidates = [abs(zl), abs(zu)]
    if zl <= -1 <= zu or zl <= 1 <= zu:
        candidates.append(mp.mpf(1))
    R = max(z*phi(z) for z in candidates)
    first = abs(B)*P/(2*mp.sqrt(left))
    second = abs(B)*P/(4*left**mp.mpf('1.5'))+B*B*R/(4*left)
    return first, second


def check_leaf(leaf, segment, coefficients, degrees):
    left, right = map(F, (leaf['left'], leaf['right']))
    assert F(segment['left']) <= left < right <= F(segment['right'])
    assert leaf['branch'] == segment['branch']
    low, high = map(F, leaf['integral_interval'])
    assert 0 <= low <= high
    if leaf['branch'] == 'zero_success':
        assert low == high == F(leaf['second_derivative_bound_exact']) == 0
        return
    l, u, midpoint = M(left), M(right), M((left+right)/2)
    A, B, D = coefficients
    value = conditional(midpoint, leaf['branch'], A, B, D)*density(midpoint, degrees)
    inside(value, leaf['midpoint_integrand_interval'])
    comp = {k: F(v) for k, v in leaf['derivative_bound_components'].items()}
    r = F(degrees, 2)-1
    k1 = max(abs(r/left-F(1, 2)), abs(r/right-F(1, 2)))
    critical = 2*(r-1)
    points = [left, right]+([critical] if left <= critical <= right else [])
    k2 = max(abs(r*(r-1)/q**2-r/q+F(1, 4)) for q in points)
    assert comp['K1'] == k1 and comp['K2'] == k2
    mode = min(max(F(degrees-2), left), right)
    assert density(M(mode), degrees) <= M(comp['fmax'])+mp.mpf('1e-90')
    g1, g2 = normal_derivative_bounds(mp.mpf(0), D, l, u)
    if leaf['branch'] != 'unbounded_location':
        a1, a2 = normal_derivative_bounds(A, B, l, u)
        g1, g2 = g1+a1, g2+a2
    assert g1 <= M(comp['G1'])+mp.mpf('1e-90')
    assert g2 <= M(comp['G2'])+mp.mpf('1e-90')
    for q in (l, midpoint, u):
        inside(conditional(q, leaf['branch'], A, B, D), leaf['conditional_probability_range'])
    second = F(leaf['second_derivative_bound_exact'])
    assert second >= comp['fmax']*(comp['G2']+2*k1*comp['G1']+k2*comp['G0'])
    ml, mu = map(F, leaf['midpoint_integrand_interval'])
    gl, gu = map(F, leaf['conditional_probability_range'])
    ell_low, ell_high = Phi(-D*mp.sqrt(u)), Phi(-D*mp.sqrt(l))
    if leaf['branch'] == 'unbounded_location':
        range_low, range_high = 1-ell_high, 1-ell_low
    else:
        range_low = max(mp.mpf(0), Phi(A-B*mp.sqrt(u))-ell_high)
        range_high = min(mp.mpf(1), max(mp.mpf(0), Phi(A-B*mp.sqrt(l))-ell_low))
    assert M(gl) <= range_low+mp.mpf('1e-90')
    assert range_high <= M(gu)+mp.mpf('1e-90')
    assert comp['G0'] == gu
    cl, cu = map(F, leaf['chi_square_mass_interval'])
    mass = mp.gammainc(mp.mpf(degrees)/2, l/2, u/2)/mp.gamma(mp.mpf(degrees)/2)
    inside(mass, leaf['chi_square_mass_interval'])
    width = right-left
    error = second*width**3/24
    independent_lower = max(F(0), width*ml-error, gl*cl)
    independent_upper = min(width*mu+error, gu*cu, cu)
    assert low <= independent_lower <= independent_upper <= high


def integrate_reference(initial_segments, coefficients, degrees):
    # Fifty digits are ample for an independent diagnostic of the declared
    # 1e-6 integral enclosures; coefficients and interval endpoint checks use
    # the surrounding 100-digit precision.
    with mp.workdps(50):
        total = mp.mpf(0)
        for segment, (A, B, D) in zip(initial_segments, coefficients):
            if segment['branch'] == 'zero_success':
                continue
            l, u = M(segment['left']), M(segment['right'])
            function = lambda q: conditional(q, segment['branch'], A, B, D)*density(q, degrees)
            total += mp.quad(function, [l, (l+u)/2, u])
    return total
