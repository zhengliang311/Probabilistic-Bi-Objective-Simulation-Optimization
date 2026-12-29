"""Deterministic audit fixtures for the SCAP-HetKG Stage 0 review.

Run with Python 3 and SciPy. No solver imports, simulator calls, data or seeds.
The RZDT2 formula is evaluated analytically on 101 x 101 coordinate levels.
The last two checks test the coverage inequality in a small fixed decision
problem and the Gaussian upper bound by deterministic quadrature.
"""
from itertools import product
from math import acos, cos, exp, isclose, pi, sqrt
from scipy.integrate import quad
from scipy.stats import binom, f, norm


def close(x, y, tol=1e-9):
    assert isclose(x, y, abs_tol=tol, rel_tol=0), (x, y)


def variance():
    a = 1 / sqrt(2)
    clamp = 2 * norm.sf(a) + 4 * a * norm.pdf(a)
    close(clamp, 1.3582827011223984)
    stop = 1 + norm.pdf(1)
    close(stop, 1.2419707245191435)
    print(f"Clamped residual / target {clamp:.8f}, stopped S^2 {stop:.8f}")
    for tests, expected in [(1, (0.564875, 0.860955)),
                            (50, (0.063338, 0.262606))]:
        c = f.ppf(1 - .025 / tests, 6, 6)
        powers = []
        for slope, want in zip((1.9, 2.7), expected):
            R = exp(slope)
            power = f.sf(c / R, 6, 6) + f.cdf(1 / (c * R), 6, 6)
            close(power, want, 1e-6)
            powers.append(round(float(power), 6))
        print(f"{tests} tests, F critical {c:.6f}, power {powers}")


def rzdt2():
    z = norm.ppf(.95)

    def feasible(i, j):
        u, w = i / 100, j / 100
        return -(u - .5)**2 + .04 + z * .015 * exp(2 * (1 - u) + .5 * w) <= 0

    def edge_area(ids):
        return sum(((b - a) / 100) * (.5 + (a / 100)**2)
                   for a, b in zip(ids, ids[1:] + [120]))

    ids = [i for i in range(101) if feasible(i, 0)]
    left, right = list(range(5)), list(range(78, 101))
    assert ids == left + right
    mass = [sum(int(feasible(i, j)) for i in ix for j in range(101))
            for ix in (range(50), range(50, 101))]
    assert mass == [84, 2104]
    area = edge_area(ids)
    close(area, .974393)
    ratio = [edge_area(subset) / area for subset in (left, right, [0, 100])]
    for got, want in zip(ratio, (.617687, .598521, .821024)):
        close(got, want, 1e-6)
    print("RZDT2 edge", ids, "feasible pairs", mass, "area", area)
    print("Left, right, endpoints HV ratios", [round(x, 6) for x in ratio])
    print(f"30 uniform calls, left feasible hit {1-(1-84/10201)**30:.6f}")


def tail_and_budget():
    assert 1 - .05**(1/58) > .05 >= 1 - .05**(1/59)
    close(binom.cdf(50, 1000, .055), .27042094943892353)
    print("Binomial acceptance at .055", binom.cdf(50, 1000, .055))
    assert 2/2**5 == .0625
    for arms, runs, calls in [(8, 720, 384000), (6, 540, 288000)]:
        assert 6 * 3 * 5 * arms == runs
        assert 6 * 5 * arms * (300 + 500 + 800) == calls


def fixed_menu_check():
    # All potential decisions are listed explicitly. In the first case
    # site 1's rectangle is contained in site 0's rectangle.
    beta = .25
    c = 1 - beta
    q0, q1 = (.8 - c) / beta, (1 - c) / beta
    close(max(q0, .25*q1), .25)
    close(.75*q0 + .25*max(q0, q1), .40)
    # Second case has two incomparable rectangles of area .4 each with
    # intersection .25. Vary the JOINT conditional distribution on a grid.
    states = [(0, 0), (1, 0), (0, 1), (1, 1)]
    trials = 0
    for a, b, d in product(range(11), repeat=3):
        if a + b + d > 10:
            continue
        law = [a/10, b/10, d/10, (10-a-b-d)/10]
        p = [sum(w*state[i] for w, state in zip(law, states))
             for i in range(2)]
        q = [(v - c) / beta for v in p]
        oracle = sum(w*(.4*i + .4*j - .25*i*j)
                     for w, (i, j) in zip(law, states))
        for opened in [1, 2]:
            choices = [(0., 0.)]
            for i in range(opened):
                if p[i] >= c:
                    choices.append((.4*q[i], .4*q[i]))
            if opened == 2 and min(p) >= c:
                choices.append((.15*sum(q) + .25*max(q), (oracle-c*.55)/beta))
            worst_case, realized_mean = max(choices, key=lambda row: row[0])
            assert realized_mean + 1e-12 >= worst_case
            missing = oracle - .4*p[0] if opened == 1 else 0.
            bound = missing + .4/beta*sum(r*(1-r) for r in p[:opened])
            assert oracle - realized_mean <= bound + 1e-12
            trials += 1
    print(f"Checked {trials} two-site posterior and availability cases")


def gaussian_bound():
    # The angular integral and an independent posterior-mean integral.
    for z, rho in product((0., .25, 1., 2., 4.), (0., .2, .5, .95, .999, 1.)):
        risk = quad(lambda a: exp(-z*z/(1+cos(a))) / (2*pi),
                    0., acos(rho), epsabs=1e-12)[0]
        bound = .25 * exp(-z*z/2) * sqrt(1-rho)
        assert 0 <= risk <= bound + 1e-12
        if rho < 1:
            def integrand(u):
                x = (z + sqrt(rho)*u) / sqrt(1-rho)
                return norm.cdf(x)*norm.sf(x)*norm.pdf(u)
            ref = quad(integrand, -12., 12., epsabs=1e-12,
                       points=[-z/sqrt(rho)] if rho else None)[0]
            close(risk, ref, 1e-9)
    print("Gaussian preposterior integral and convex envelope agree with checks")


if __name__ == "__main__":
    variance()
    rzdt2()
    tail_and_budget()
    fixed_menu_check()
    gaussian_bound()
    print("All deterministic Stage 0 checks passed.")

