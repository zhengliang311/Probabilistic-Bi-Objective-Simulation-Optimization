"""Check the fixed legacy margin table without reading responses or scanning thresholds."""
from datetime import datetime, timezone
from fractions import Fraction as F
from itertools import combinations
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MARGINS = (F(0), F(1,200), F(1,100), F(1,50), F(3,100), F(1,20))
WORLDS = ((F(-1,20),F(3,5)), (F(-1,20),F(7,5)),
          (F(1,5),F(3,5)), (F(1,5),F(7,5)))


def read(relative):
    return json.loads((ROOT/relative).read_text(encoding="utf-8"))


def sha(relative):
    return hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()


def hv(points, keys):
    """Exact disjoint horizontal strips, independently of the saved solver."""
    bottom, value = F(1), F(0)
    for first, second in sorted(points[key] for key in keys):
        if second < bottom:
            value += (1-first)*(bottom-second)
            bottom = second
    return value


def main():
    source_path = "reviews/location_scale_margin_quality_diagnostic.json"
    check_path = "audit/location_scale_margin_quality_check.json"
    structure_path = "outputs/location_scale_design_audit/candidate_1_analysis.json"
    data, check, structure = map(read, (source_path, check_path, structure_path))
    assert sha(source_path) == check["source_sha256"]
    assert sha("reviews/analyze_location_scale_margin_quality.py") == data["script_sha256"]
    assert sha("audit/check_location_scale_margin_quality.py") == check["script_sha256"]
    assert sha(structure_path) == data["source_structure_audit_sha256"]
    assert data["new_raw_trajectory_calls"] == data["new_random_observations"] == 0
    assert data["not_used_to_select_mixture_or_margin_or_restrict_current_domain"] is True
    assert tuple(map(F, data["predeclared_margin_values"])) == MARGINS
    assert data["fixed_worlds"] == 4 and data["world_margin_rows"] == 24
    assert check["world_design_cdf_enclosures"] == 128
    assert check["threshold_classifications_checked"] == 768
    assert check["exact_optima_and_all_ties_checked"] == 24
    assert F(check["minimum_certified_probability_separation"]) > 0
    points = tuple((F(1,20)+F(3*i,28)+F(j,20), F(4,5)-F(3*i,28)+F(j,20))
                   for i in range(8) for j in range(4))
    catalog = [(keys, hv(points, keys)) for size in range(4) for keys in combinations(range(32), size)]
    assert len(catalog) == data["all_subsets_checked_per_row"] == 5489
    h0, seen, extracted = {}, set(), []
    for index, world in enumerate(data["worlds"]):
        assert world["world_index"] == index
        assert (F(world["theta"]),F(world["variance_multiplier"])) == WORLDS[index]
        assert len(world["probabilities_160_digits"]) == 32
        h0[index] = F(world["original_optimum_exact"])
        assert h0[index] > 0
    for row in data["rows"]:
        world, margin = row["world_index"], F(row["kappa"])
        identity = world, margin
        assert identity not in seen and world in range(4) and margin in MARGINS
        seen.add(identity)
        assert (F(row["theta"]),F(row["variance_multiplier"])) == WORLDS[world]
        target = F(9,10)+margin
        assert F(row["probability_requirement"]) == target
        feasible = row["feasible_keys"]
        assert feasible == sorted(set(feasible)) and len(feasible) == row["feasible_count"]
        assert all(type(key) is int and 0 <= key < 32 for key in feasible)
        probabilities = data["worlds"][world]["probabilities_160_digits"]
        # This checks agreement of the saved decimal values, not a new CDF proof.
        assert feasible == [key for key,p in enumerate(probabilities) if F(p) >= target]
        feasible_set = set(feasible)
        valid = [(keys,value) for keys,value in catalog if set(keys) <= feasible_set]
        best = max(value for _,value in valid)
        ties = {keys for keys,value in valid if value == best}
        recorded_ties = [tuple(keys) for keys in row["all_optimal_portfolios"]]
        assert len(recorded_ties) == len(set(recorded_ties)) == row["exact_optimum_tie_count"]
        assert set(recorded_ties) == ties
        assert best == F(row["optimal_hypervolume_exact"])
        assert best/h0[world] == F(row["relative_to_original_optimum_exact"])
        assert tuple(row["representative_only_for_display"]) == min(ties)
        if margin == 0:
            assert best == h0[world]
            old = [item for item in structure["worlds"] if
                   (F(item["theta"]),F(item["variance_multiplier"])) == WORLDS[world]]
            assert len(old) == 1 and F(old[0]["optimal_hypervolume"]) == best
            assert {tuple(keys) for keys in old[0]["all_optimal_portfolios"]} == ties
        extracted.append({"world":world,"source_parameter":list(map(str,WORLDS[world])),
                          "kappa":str(margin),"probability_requirement":str(target),
                          "h0_exact":str(h0[world]),"h_kappa_exact":str(best),
                          "relative_quality_exact":str(best/h0[world]),
                          "feasible_keys":feasible,"all_optimal_portfolios":[list(keys) for keys in sorted(ties)]})
    assert seen == {(world,margin) for world in range(4) for margin in MARGINS}
    for world in range(4):
        selected = [row for row in extracted if row["world"] == world]
        assert [F(row["kappa"]) for row in selected] == list(MARGINS)
        for left,right in zip(selected, selected[1:]):
            assert set(right["feasible_keys"]) <= set(left["feasible_keys"])
            assert F(right["h_kappa_exact"]) <= F(left["h_kappa_exact"])
    constructive_path = "outputs/constructive_attainment_diagnostic/results.json"
    information_path = "outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json"
    constructive, information = read(constructive_path), read(information_path)
    assert len(constructive) == 60 and len(information) == 48
    for row in constructive:
        assert tuple(map(F,row["source_parameter"])) == WORLDS[row["world"]]
        assert F(row["h0_upper_exact"]) == h0[row["world"]]
    for row in information:
        assert tuple(map(F,row["source_parameter"])) == WORLDS[row["world"]]
        assert F(row["source_optimum_lower_exact"]) == h0[row["world"]]
    output = ROOT/"reviews/margin_existing_sources_check_20260909.json"
    payload = {"status":"passed", "checked_at_utc":datetime.now(timezone.utc).isoformat(),
               "script_sha256":sha(Path(__file__).relative_to(ROOT)),
               "source_hashes":{path:sha(path) for path in (source_path,check_path,structure_path,constructive_path,information_path)},
               "fixed_margin_values":list(map(str,MARGINS)),"fixed_worlds":4,"complete_margin_rows":24,
               "new_exact_portfolio_values_computed":5489,"saved_160_digit_classifications_compared":768,
               "prior_reliable_classification_check_source_hash_matches":True,
               "new_cdf_enclosures_computed":0,"new_simulation_calls":0,"response_files_read":[],
               "rows":extracted,
               "scope":"Read-only recheck of the fixed old table and all exact optima/ties; no new thresholds, response data or parameter search. Existing outward CDF verification is identified separately, not silently re-run or rewritten."}
    with output.open("x", encoding="utf-8") as handle:
        json.dump(payload,handle,ensure_ascii=False,indent=2)
        handle.write("\n")
    print(json.dumps({key:value for key,value in payload.items() if key != "rows"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
