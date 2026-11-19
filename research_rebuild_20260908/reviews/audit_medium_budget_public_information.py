"""Independent public-model arithmetic; no producer, CDF, or simulator imports."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import hashlib
import json
import math

import numpy as np


def main():
    root = Path(__file__).resolve().parents[1]
    output = root / "reviews/medium_budget_public_information_check.json"
    if output.exists():
        raise FileExistsError("Preserve the earlier arithmetic review")
    controls = tuple(product(range(5), repeat=5))
    scales, means, objectives = [], [], []
    for row in controls:
        a, r, b, d, h = [F(x, 4) for x in row]
        scales.append(F(52, 100)-F(8, 100)*r-F(6, 100)*b-F(7, 100)*d-F(4, 100)*h+F(4, 100)*a*(1-a))
        means.append(-F(50, 100)+F(6, 100)*a-F(12, 100)*r-F(10, 100)*b-F(8, 100)*d-F(6, 100)*h)
        objectives.append((F(6, 100)+F(55, 100)*a+F(12, 100)*r+F(8, 100)*b+F(8, 100)*d+F(6, 100)*h,
                           F(6, 100)+F(55, 100)*(1-a)+F(8, 100)*r+F(12, 100)*b+F(6, 100)*d+F(8, 100)*h))
    assert len(controls) == len(set(controls)) == 3125
    assert min(scales) == F(27, 100) and max(scales) == F(53, 100)
    assert all(0 < c < 1 for pair in objectives for c in pair)
    order = tuple(int(k) for k in np.random.default_rng(np.random.SeedSequence(
        [20260909, 3125, 5])).permutation(3125))
    assert set(order) == set(range(3125))
    rows = []
    for n in (60, 240, 960):
        precision = sum((1/scales[key]**2 for key in order[:n]), F(0))
        rows.append({"budget": n, "degrees": n-1, "coverage_fraction_exact": str(F(n, 3125)),
                     "precision_exact": str(precision), "precision_approx": float(precision),
                     "all_three_worlds_variance_exact": "1",
                     "location_estimator_variance_exact": str(1/precision),
                     "location_estimator_sd_approx": math.sqrt(float(1/precision)),
                     "variance_estimator_relative_variance_exact": str(F(2, n-1)),
                     "variance_estimator_cv_approx": math.sqrt(2/(n-1)),
                     "fisher_theta_theta_exact": str(precision),
                     "fisher_v_v_exact": str(F(n, 2)), "fisher_theta_v_exact": "0"})
    files = ["research_v3/medium_budget_problem.py", "research_v3/medium_budget_inference.py",
             "research_v3/budget_distributions.py", "reviews/medium_budget_predeclared_design.md"]
    record = {"status": "passed", "scope": "Public-scale range and fixed-order exact information only",
              "controls": 5, "levels_per_control": [5]*5, "designs": 3125,
              "scale_range_exact": [str(min(scales)), str(max(scales))],
              "mean_range_exact": [str(min(means)), str(max(means))],
              "objective_ranges_exact": [[str(min(pair[j] for pair in objectives)),
                                           str(max(pair[j] for pair in objectives))] for j in (0, 1)],
              "sampling_order": list(order), "rows": rows,
              "source_hashes": {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files},
              "audit_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "numpy_version": np.__version__, "producer_modules_imported": False,
              "new_cdf_evaluations": 0, "new_probability_integrals": 0, "new_simulation_calls": 0,
              "interpretation": "Fisher information and estimator variances agree across theta worlds; margins, optimal sets, prior clipping and KL to a fixed alternative need not agree."}
    output.write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "rows": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
