"""Deterministic 441-design reference and fixed-validation power; stdlib only."""
from itertools import combinations
from pathlib import Path
import json
import math

ROOT = Path(__file__).resolve().parents[1]
REF = (1.2, 1.2)
N_VALIDATION = 512
DELTA = .05 / 8
QUALITY = .9


def tail(z):
    return .5 * math.erfc(z / math.sqrt(2))


def design(i, j, world):
    u, v = i / 20, j / 20
    a = (u - .15)**2 + .25*v + .08*math.sin(3*math.pi*u)**2 + .05*(v-.2)**2
    b = (u - .85)**2 + .25*v + .08*math.cos(3*math.pi*u)**2 + .05*(v-.2)**2
    t = 1 + 1.25*v + .25*math.sin(2*math.pi*u)*math.sin(math.pi*v)
    p = tail(t) if world == "N" else (
        .8*tail((math.sqrt(1.04)*t+.5)/.2)
        + .2*tail((math.sqrt(1.04)*t-2)/.2))
    return {"index": [i, j], "x": [u, v], "means": [a, b], "p": p}


def front(points):
    answer, best_y = [], math.inf
    for point in sorted(points, key=lambda z: (*z["means"], *z["index"])):
        if point["means"][1] < best_y:
            answer.append(point)
            best_y = point["means"][1]
    return answer


def hv(points):
    previous_y, area = REF[1], 0.
    for point in front(points):
        x, y = point["means"]
        area += (REF[0]-x) * (previous_y-y)
        previous_y = y
    return area


def best_k(points, k):
    """Exact cardinality dynamic program on the enumerated 2D front."""
    ordered = front(points)
    if not ordered:
        return 0., []
    k = min(k, len(ordered))
    values = [(REF[0]-z["means"][0])*(REF[1]-z["means"][1]) for z in ordered]
    paths = [[j] for j in range(len(ordered))]
    for count in range(2, k+1):
        new_values = [-math.inf]*len(ordered)
        new_paths = [[] for _ in ordered]
        for j in range(count-1, len(ordered)):
            candidates = [(values[i] + (REF[0]-ordered[j]["means"][0])
                           * (ordered[i]["means"][1]-ordered[j]["means"][1]), i)
                          for i in range(count-2, j)]
            value, prev = max(candidates, key=lambda z: (z[0], -z[1]))
            new_values[j], new_paths[j] = value, paths[prev]+[j]
        values, paths = new_values, new_paths
    end = max(range(len(ordered)), key=lambda j: (values[j], -j))
    chosen = [ordered[j] for j in paths[end]]
    assert math.isclose(values[end], hv(chosen), rel_tol=1e-13, abs_tol=1e-14)
    return values[end], chosen


def binomial_cdf(k, p):
    term = (1-p)**N_VALIDATION
    terms = [term]
    for j in range(k):
        term *= (N_VALIDATION-j)/(j+1)*p/(1-p)
        terms.append(term)
    return math.fsum(terms)


def validation_power(portfolio, denominator, cutoff):
    probs = [binomial_cdf(cutoff, z["p"]) for z in portfolio]
    probability_success, mean_hv, total = 0., 0., 0.
    for mask in range(1 << len(portfolio)):
        probability = math.prod(q if mask >> j & 1 else 1-q for j, q in enumerate(probs))
        area = hv([z for j, z in enumerate(portfolio) if mask >> j & 1])
        total += probability
        mean_hv += probability*area
        if area >= QUALITY*denominator:
            probability_success += probability
    assert abs(total-1) < 1e-12
    return {"single_point_pass_probabilities": probs,
            "all_points_retained_probability": math.prod(probs),
            "empty_probability": math.prod(1-q for q in probs),
            "joint_90pct_quality_probability": probability_success,
            "expected_retained_HV_ratio": mean_hv/denominator,
            "exactly_enumerated_acceptance_patterns": 1 << len(portfolio)}


def critical_quality_margin(points, denominator, k, cutoff):
    """Smallest maximum true risk permitting 90% HV with <=k points."""
    for limit in sorted(set(z["p"] for z in points if z["p"] <= .1)):
        value, chosen = best_k([z for z in points if z["p"] <= limit], k)
        if value >= QUALITY*denominator:
            return {"smallest_risk_threshold_for_90pct": limit,
                    "H_over_H_star": value/denominator, "portfolio": chosen,
                    "validation": validation_power(chosen, denominator, cutoff),
                    "interpretation": "HV-optimal witness in the first risk-threshold domain reaching 90%; its validation probability is not optimized over all portfolios."}
    return None


def main():
    cutoff = max(k for k in range(100) if binomial_cdf(k, .1) <= DELTA)
    assert cutoff == 34
    result = {"design_dimension": 2, "levels_per_dimension": 21, "design_count": 441,
              "reference_point": REF, "simulation_evaluations": 0, "random_draws": 0,
              "optimizer_fits": 0, "third_party_packages": [],
              "numerics": "Closed-form means and Gaussian tails in binary64; full finite-domain enumeration and cardinality DP, no Monte Carlo.",
              "validation": {"n_per_point": N_VALIDATION, "max_candidates": 8,
                             "family_error": .05, "point_error": DELTA,
                             "cutoff": cutoff,
                             "cdf_at_p01_cutoff": binomial_cdf(cutoff, .1),
                             "cdf_at_p01_next": binomial_cdf(cutoff+1, .1)},
              "worlds": {}}
    for world in ("N", "M"):
        points = [design(i, j, world) for i in range(21) for j in range(21)]
        feasible = [z for z in points if z["p"] <= .1]
        full_front = front(feasible)
        hstar = hv(full_front)
        record = {"feasible_count": len(feasible), "front_count": len(full_front),
                  "H_star": hstar, "full_front": full_front,
                  "p_range": [min(z["p"] for z in points), max(z["p"] for z in points)],
                  "margins": {}}
        for limit in (.03, .05, .08, .1):
            eligible = [z for z in points if z["p"] <= limit]
            margin = {"design_count": len(eligible), "front_count": len(front(eligible)),
                      "H": hv(eligible), "H_over_H_star": hv(eligible)/hstar, "K": {}}
            for k in (3, 8):
                hk, chosen = best_k(eligible, k)
                margin["K"][str(k)] = {"H": hk, "H_over_H_star": hk/hstar,
                    "H_over_margin_H": hk/hv(eligible) if eligible else None,
                    "portfolio": chosen, "validation": validation_power(chosen, hstar, cutoff)}
            record["margins"][str(limit)] = margin
        # Independent exhaustive triplet comparison detects a faulty DP recurrence.
        brute_three = max(hv(list(c)) for c in combinations(full_front, min(3, len(full_front))))
        assert math.isclose(brute_three, record["margins"]["0.1"]["K"]["3"]["H"], abs_tol=1e-13)
        record["independent_three_point_enumeration_passed"] = True
        record["critical_quality_margin"] = {
            str(k): critical_quality_margin(points, hstar, k, cutoff) for k in (3, 8)}
        result["worlds"][world] = record
    out = ROOT / "outputs/general_blackbox_reference"
    out.mkdir(parents=True, exist_ok=True)
    with (out / "summary.json").open("w", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({w: {"feasible": z["feasible_count"], "front": z["front_count"],
                         "H_star": z["H_star"],
                         "margins": {m: {"full_ratio": a["H_over_H_star"],
                            **{f"K{k}": {"ratio": b["H_over_H_star"],
                                  "power": b["validation"]["joint_90pct_quality_probability"],
                                  "mean_ratio": b["validation"]["expected_retained_HV_ratio"]}
                               for k,b in a["K"].items()}}
                         for m,a in z["margins"].items()}}
                      for w,z in result["worlds"].items()}, indent=2))


if __name__ == "__main__":
    main()
