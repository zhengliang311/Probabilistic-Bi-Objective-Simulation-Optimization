"""Independent high-precision diagnostic of the proved midpoint error bounds.

This imports no production code and draws no random observations. The finite
checks diagnose transcription errors; validity rests on the analytic proof in
constructive_success_integral_review.md, not on these diagnostic samples.
"""
from fractions import Fraction as F
import json
from pathlib import Path
import mpmath as mp

mp.mp.dps = 65


def number(value):
    f = F(value)
    return mp.mpf(f.numerator) / f.denominator


def phi(z):
    return mp.exp(-z*z/2) / mp.sqrt(2*mp.pi)


def Phi(z):
    return mp.erfc(-z/mp.sqrt(2))/2


def verify():
    cases = derivative_checks = 0
    largest_derivative_ratio = largest_error_ratio = mp.mpf(0)
    for nu in (11, 23, 31):
        r = F(nu, 2)-1
        shape = mp.mpf(nu)/2
        pdf = lambda q: q**(shape-1)*mp.exp(-q/2)/(2**shape*mp.gamma(shape))
        for left in (F(1, 2), F(3), F(17)):
            for width in (F(1, 100), F(1, 2), F(5)):
                right = left+width
                l, u, h = number(left), number(right), number(width)
                midpoint = (l+u)/2
                k1 = max(abs(r/left-F(1, 2)), abs(r/right-F(1, 2)))
                test_q = [left, right]
                if left <= 2*(r-1) <= right:
                    test_q.append(2*(r-1))
                k2 = max(abs(r*(r-1)/q**2-r/q+F(1, 4)) for q in test_q)
                fmax = pdf(number(min(max(F(nu-2), left), right)))
                for a in (F(-2), F(2)):
                    for b in (F(3, 10), F(11, 10)):
                        A, B, D = number(a), number(b), number(F(3, 5))
                        p = lambda q: (Phi(A-B*mp.sqrt(q))-Phi(-D*mp.sqrt(q)))*pdf(q)
                        pmax, rmax = 1/mp.sqrt(2*mp.pi), 1/mp.sqrt(2*mp.pi*mp.e)
                        g1 = (abs(B)+D)*pmax/(2*mp.sqrt(l))
                        g2 = (abs(B)+D)*pmax/(4*l**mp.mpf('1.5'))+(B*B+D*D)*rmax/(4*l)
                        M = fmax*(g2+2*number(k1)*g1+number(k2))
                        for q in (l, midpoint, u):
                            second = abs(mp.diff(p, q, 2))
                            assert second <= M*(1+mp.mpf('1e-55'))
                            largest_derivative_ratio = max(largest_derivative_ratio, second/M)
                            derivative_checks += 1
                        actual = mp.quad(p, [l, midpoint, u])
                        error = abs(actual-h*p(midpoint))
                        allowance = M*h**3/24
                        assert error <= allowance*(1+mp.mpf('1e-55'))
                        largest_error_ratio = max(largest_error_ratio, error/allowance)
                        cases += 1
    report = {
        'status': 'passed',
        'smooth_function_cases': cases,
        'second_derivative_diagnostic_points': derivative_checks,
        'midpoint_integral_diagnostics': cases,
        'mpmath_decimal_digits': mp.mp.dps,
        'maximum_second_derivative_over_bound': mp.nstr(largest_derivative_ratio, 18),
        'maximum_midpoint_error_over_bound': mp.nstr(largest_error_ratio, 18),
        'production_code_imported': False,
        'new_simulation_calls': 0,
        'scope': 'Deterministic high-precision diagnostic only; analytic derivative and Taylor remainder proof establishes validity.',
    }
    target = Path(__file__).with_name('midpoint_second_derivative_diagnostic.json')
    target.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    verify()
