"""Read-only mathematical-source addendum; no production imports or new data."""
from fractions import Fraction
from pathlib import Path
import difflib
import hashlib
import json
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / "reviews"
OUT = REVIEWS / "full_recommendation_law_manuscript_budget_addendum.json"
SNAP = REVIEWS / "full_recommendation_law_manuscript_budget_addendum_sources"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if OUT.exists() or SNAP.exists():
        raise FileExistsError("Preserve prior addendum evidence; choose a fresh destination.")
    previous_path = REVIEWS / "full_recommendation_law_manuscript_numeric_check.json"
    previous = json.loads(previous_path.read_text(encoding="utf-8"))
    assert previous["status"] == "passed"
    old_snap = REVIEWS / "full_recommendation_law_manuscript_audit_sources"
    hashes = previous["scientific_source_hashes"]
    changed = "full_recommendation_law_scientific_section.tex"
    current_hashes = {}
    for name, digest in hashes.items():
        assert sha(old_snap / name) == digest
        current_hashes[name] = sha(ROOT / "manuscript" / name)
        if name != changed:
            assert current_hashes[name] == digest, (name, "Unexpected modification")
    old = (old_snap / changed).read_text(encoding="utf-8")
    new = (ROOT / "manuscript" / changed).read_text(encoding="utf-8")
    matches = list(re.finditer(
        r"The computational example uses two decision variables[^\n]+\n\n", new))
    assert len(matches) == 1
    match = matches[0]
    paragraph = match.group(0)
    assert new[:match.start()] + new[match.end():] == old
    assert "eight and four admissible levels" in paragraph
    assert "32 distinct designs" in paragraph
    assert "analytically evaluated budgets" in paragraph
    for fragment in [r"N=12,24,32", r"37.5\%", r"75\%", r"100\%",
                     "one noisy constraint response per observed design",
                     "only two unknown distributional parameters",
                     "do not assess search efficiency"]:
        assert fragment in paragraph, fragment
    forbidden = r"\b(version|gate|pipeline|fingerprint|approval|lock|certificate|audit)\b"
    assert re.search(forbidden, paragraph, flags=re.I) is None
    percentages = [100 * Fraction(n, 32) for n in (12, 24, 32)]
    assert percentages == [Fraction(75, 2), Fraction(75), Fraction(100)]
    result_path = ROOT / "outputs/full_success_enclosure_derivation/results.json"
    assert sha(result_path) == previous["source_results_sha256"]
    proof_path = REVIEWS / "full_success_enclosure_derivation_independent_audit.json"
    assert sha(proof_path) == previous["derived_result_audit_sha256"]
    record = {
        "status": "passed",
        "scope": "One new scale-and-budget paragraph; original numerical approval retained.",
        "previous_numeric_review_sha256": sha(previous_path),
        "previous_scientific_source_hashes": hashes,
        "current_scientific_source_hashes": current_hashes,
        "changed_scientific_sources": [changed],
        "unchanged_scientific_sources": [name for name in hashes if name != changed],
        "change_is_exactly_one_paragraph_insertion": True,
        "new_paragraph": paragraph.strip(),
        "diff": "".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                             fromfile="previously reviewed", tofile="current")),
        "design_dimension": 2,
        "levels_per_coordinate": [8, 4],
        "complete_design_count": 32,
        "analytic_budgets": [12, 24, 32],
        "coverage_percentages_exact": [str(x) for x in percentages],
        "only_two_unknown_distributional_parameters": True,
        "known_offsets_scales_objectives_not_unknown_response_surfaces": True,
        "remaining_noise_not_evidence_of_large_space_search_performance": True,
        "earlier_48_intervals_and_four_main_rows_unchanged": True,
        "source_results_sha256": sha(result_path),
        "budget_review_sha256": sha(REVIEWS / "budget_scale_theory_review.md"),
        "audit_source_sha256": sha(Path(__file__)),
        "new_cdf_evaluations": 0,
        "new_probability_integrals": 0,
        "new_simulation_calls": 0,
        "old_numeric_audit_rerun": False,
        "compilation_or_visual_qa_by_this_auditor": False,
    }
    SNAP.mkdir()
    for name in hashes:
        shutil.copyfile(ROOT / "manuscript" / name, SNAP / name)
    shutil.copyfile(Path(__file__), SNAP / Path(__file__).name)
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "output": str(OUT),
                      "new_main_section_sha256": current_hashes[changed]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
