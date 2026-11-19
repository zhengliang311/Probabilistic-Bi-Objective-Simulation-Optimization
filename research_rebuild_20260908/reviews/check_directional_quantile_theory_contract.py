"""Exact finite algebra checks only: no CDF, quantile search, RNG, or inference."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json
import math
import time

BASE = Path(__file__).resolve().parents[1]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run():
    started = time.perf_counter()
    source_paths = [
        "reviews/directional_quantile_theory_contract.md",
        "reviews/full_domain_budget_next_study_candidate.md",
        "OR_ConstrainedBiObjectives_v2.0/Theory_Notes_v2.0.md",
        "OR_ConstrainedBiObjectives_v2.0/References_v2.0.md",
        "research_v3/certified_numeric.py",
        "outputs/medium_budget_development/geometry.json",
    ]
    source = json.loads((BASE / source_paths[-1]).read_text(encoding="utf-8"))
    z = F(256310313109, 200000000000)
    assert F(source["prior"]["z_interval"][1]) == z
    assert all(F(w["z_interval"][1]) == z for w in source["worlds"])
    grid = [F(j, 4) for j in range(-4, 5)]
    scales = [F(1, 2) + t * t / 4 for t in grid]
    assert len(set(grid)) == 9 and min(scales) == F(1, 2)
    assert max(scales) == F(3, 4)
    gram = [[sum((t ** (i + j) / s ** 2
                 for t, s in zip(grid, scales)), F(0))
             for j in range(2)] for i in range(2)]
    assert gram[0][1] == gram[1][0] == 0
    assert gram[0][0] > 0 and gram[1][1] > 0
    inv = [1 / gram[0][0], 1 / gram[1][1]]
    h = [inv[0] + inv[1] * t * t for t in grid]
    assert all(q > 0 for q in h)
    assert all(h[i] == h[-i - 1] for i in range(9))
    assert gram[0][0] * inv[0] == gram[1][1] * inv[1] == 1

    directions = {
        1: [(F(1),), (F(-1),)],
        2: [(F(1), F(0)), (F(3, 5), F(4, 5)),
            (F(3, 5), F(-4, 5)), (F(-1), F(0))],
    }
    pivot_checks = threshold_checks = affine_checks = 0
    # Rational unit directions test the identities without numerical square roots.
    for p, ds in directions.items():
        assert all(sum(v * v for v in d) == 1 for d in ds)
        for zz in product([F(-3), F(0), F(2)], repeat=p):
            for rr, c in product([F(1, 3), F(1), F(3)],
                                 [F(0), F(2), F(4), F(8), F(17, 3)]):
                tx, raw = [], []
                for j, d in enumerate(ds):
                    a, s = F(j + 2, 3), F(j + 1, 4)
                    k = z * s / a
                    dz = sum(di * zi for di, zi in zip(d, zz))
                    error = -a * dz + z * s * (1 - rr) - c * a * rr
                    t = (-dz + k) / rr - k
                    assert error == a * rr * (t - c)
                    tx.append(t)
                    raw.append((-dz + k) / (c + k))
                    pivot_checks += 1
                assert (max(tx) <= c) == (rr >= max(F(0), *raw))
                threshold_checks += 1
        box = [(F(-2), F(3))] * p
        corners = list(product(*box))
        for c in [F(0), F(2), F(4), F(8)]:
            affine_ranges = []
            for j, d in enumerate(ds):
                k = z * F(j + 1, j + 2)
                coefficients = [-di / (c + k) for di in d]
                intercept = k / (c + k)
                lo = intercept + sum(min(v * l, v * u)
                                     for v, (l, u) in zip(coefficients, box))
                hi = intercept + sum(max(v * l, v * u)
                                     for v, (l, u) in zip(coefficients, box))
                values = [intercept + sum(v * x for v, x in zip(coefficients, q))
                          for q in corners]
                assert lo == min(values) and hi == max(values)
                affine_ranges.append((lo, hi, coefficients, intercept))
            rlo = max(F(0), *(v[0] for v in affine_ranges))
            rhi = max(F(0), *(v[1] for v in affine_ranges))
            for q in corners + [(F(1, 2),) * p]:
                r = max(F(0), *(intercept + sum(v * x for v, x in zip(co, q))
                                for _, _, co, intercept in affine_ranges))
                assert rlo <= r <= rhi
                affine_checks += 1

    p1_checks = 0
    ks = [F(1, 3), F(2), F(7, 2)]
    for c, zz in product([F(0), F(2), F(4), F(8)],
                         [F(-10), F(-8), F(-4), F(-2), F(0), F(2), F(7, 2), F(4)]):
        selected = min(ks) if zz < -c else max(ks)
        assert max((-zz + k) / (c + k) for k in ks) == (-zz + selected) / (c + selected)
        assert (max(F(0), *((-zz + k) / (c + k) for k in ks)) == 0) == (zz >= max(ks))
        p1_checks += 1

    tail_term = F(18 ** 12, math.factorial(12))
    assert tail_term > 2 * 10 ** 6
    assert F(2) / tail_term < F(1, 10 ** 6)
    anchor = F(39, 40) ** 2
    width = F(1, 10 ** 4) + F(1, 10 ** 6)
    assert anchor == F(1521, 1600) and anchor - width > F(19, 20)
    # Finite symbolic coefficient recurrence for odd SF positive terms.
    coefficients = [F(2)]
    for j in range(2):
        coefficients.append(coefficients[-1] / (F(j) + F(3, 2)))
    assert coefficients == [F(2), F(4, 3), F(8, 15)]

    return {
        "status": "passed",
        "scope": "independent exact public geometry and finite algebra; mathematical proof is in the contract",
        "checks": {
            "public_designs_per_geometry": 9,
            "public_dimensions": [1, 2],
            "degrees": [8, 7],
            "gram_exact": [[str(v) for v in row] for row in gram],
            "inverse_diagonal_exact": [str(v) for v in inv],
            "p2_prediction_variances_exact": [str(v) for v in h],
            "pivot_error_identities": pivot_checks,
            "threshold_event_equivalences": threshold_checks,
            "affine_box_checks": affine_checks,
            "one_dimensional_envelope_identities": p1_checks,
            "tail_taylor_term_exact": str(tail_term),
            "tail_upper_from_single_taylor_term_exact": str(F(2) / tail_term),
            "c0_independent_event_probability_lower_exact": str(anchor),
            "complete_width_target_exact": str(width),
            "c0_lower_if_converged_exact": str(anchor - width),
            "odd_df7_positive_term_coefficients": [str(v) for v in coefficients],
        },
        "z_plus_source": {"path": source_paths[-1], "field": "prior.z_interval[1]", "exact": str(z)},
        "production_integrals_run": 0,
        "cdf_evaluations": 0,
        "critical_values_generated": 0,
        "raw_responses_read": 0,
        "simulation_calls": 0,
        "recommendations": 0,
        "source_hashes": {p: digest(BASE / p) for p in source_paths},
        "checker_sha256": digest(Path(__file__)),
        "elapsed_seconds": time.perf_counter() - started,
    }


if __name__ == "__main__":
    output = BASE / "reviews/directional_quantile_theory_contract_check.json"
    if output.exists():
        raise FileExistsError(output)
    result = run()
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "output": str(output),
                      "checks": result["checks"], "elapsed_seconds": result["elapsed_seconds"]},
                     ensure_ascii=False))
