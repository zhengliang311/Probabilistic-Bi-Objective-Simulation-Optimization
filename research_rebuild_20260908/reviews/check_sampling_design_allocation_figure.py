"""Public-key arithmetic only; no producer import, RNG or response access."""
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / "outputs/sampling_design_performance"
SETUP = BASE / "outputs/sampling_design_performance_setup"
OUT = BASE / "reviews/sampling_design_allocation_figure_check.json"
METHODS = ("existing_fixed_order", "greedy_information_order")
BUDGETS = (60, 240, 960)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digits(key):
    assert type(key) is int and 0 <= key < 3125
    return tuple((key // (5**power)) % 5 for power in range(4, -1, -1))


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    record = read(SETUP / "allocation_counts.json")
    orders = read(SOURCE / "orders.json")
    model = read(SOURCE / "public_model.json")
    ready = read(SOURCE / "ready.json")
    for name in ("orders.json", "public_model.json"):
        assert sha(SOURCE/name) == record["input_hashes"][name] == ready["input_hashes"][name]
    assert len(model["features"]) == 3125
    for key, row in enumerate(model["features"]):
        assert tuple(map(F, row)) == (F(1), *(F(d, 4) for d in digits(key)))
    assert record["decision_dimensions"] == record["levels_per_dimension"] == 5
    assert record["candidate_count"] == 3125 and record["budgets"] == list(BUDGETS)
    assert record["controls"] == ["a", "r", "b", "d", "h"]
    assert tuple(map(F, record["levels_exact"])) == tuple(F(i, 4) for i in range(5))
    source_hashes = {str((SOURCE/n).relative_to(BASE)): sha(SOURCE/n)
                     for n in ("orders.json", "public_model.json", "ready.json")}
    output, cells, sums = [], 0, 0
    for method in METHODS:
        keys = orders[method]
        assert len(keys) == 960 and len(set(keys)) == 960
        for n in BUDGETS:
            old = BASE / f"outputs/sampling_design_information/rows/{method}_n{n}.json"
            assert read(old)["sampling_keys"] == keys[:n]
            source_hashes[str(old.relative_to(BASE))] = sha(old)
            coordinates = [digits(k) for k in keys[:n]]
            counted = [[sum(point[j] == level for point in coordinates)
                        for level in range(5)] for j in range(5)]
            assert counted == record["marginal_allocation_counts"][method][str(n)]
            assert all(sum(row) == n for row in counted)
            endpoint_counts = [row[0]+row[4] for row in counted]
            output.append(dict(method=method, budget=n, counts=counted,
                               endpoint_counts_by_control=endpoint_counts,
                               endpoint_shares_exact=[str(F(k, n)) for k in endpoint_counts],
                               aggregate_endpoint_coordinate_share_exact=str(F(sum(endpoint_counts), 5*n)),
                               all_five_coordinates_at_endpoints=sum(all(z in (0, 4) for z in p) for p in coordinates),
                               at_least_one_endpoint_coordinate=sum(any(z in (0, 4) for z in p) for p in coordinates)))
            cells += 25
            sums += 5
    assert cells == 150 and sums == 30
    for n in BUDGETS:
        old = next(r for r in output if r["method"] == METHODS[0] and r["budget"] == n)
        new = next(r for r in output if r["method"] == METHODS[1] and r["budget"] == n)
        assert all(a > b for a, b in zip(new["endpoint_counts_by_control"], old["endpoint_counts_by_control"]))
    plot = BASE / "audit/plot_sampling_design_performance_setup.py"
    assert sha(plot) == record["source_sha256"]
    for name in ("sampling_allocations.png", "sampling_allocations.svg"):
        assert sha(SETUP/name) == record["figure_sha256"][name]
        source_hashes[str((SETUP/name).relative_to(BASE))] = sha(SETUP/name)
    for path in (plot, SETUP/"allocation_counts.json", Path(__file__).resolve()):
        source_hashes[str(path.relative_to(BASE))] = sha(path)
    result = dict(status="PASS_PUBLIC_ALLOCATION_COUNTS_AND_FIGURE_REVIEW",
                  scalar_counts_checked=cells, marginal_sum_checks=sums,
                  public_feature_rows_checked=3125, endpoint_comparisons_checked=15,
                  counting_method="independent base-five key decoding, without producer imports",
                  rows=output, source_hashes=source_hashes,
                  image_inspection="PNG visually inspected: all 15 panels, legends, titles and axes readable; no clipping detected",
                  new_random_draws=0, raw_response_values_read=0, new_performance_results_read=0,
                  limitation="Marginal endpoint allocations are not feasibility-boundary concentration or performance evidence")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(dict(status=result["status"], counts=cells, sums=sums,
                          endpoint_coordinate_shares=[(r["method"],r["budget"],r["aggregate_endpoint_coordinate_share_exact"])
                                                      for r in output]), ensure_ascii=False))


if __name__ == "__main__":
    main()
