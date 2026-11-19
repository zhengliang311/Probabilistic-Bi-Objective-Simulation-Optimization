"""Record observed validation after the completed mixture study and visual QA.

The test result is the actual output of root session 52163; this script does
not claim to rerun pytest. Historical experiment and validation files remain.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader

BASE = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads((BASE / path).read_text(encoding="utf-8"))


def write(path, data):
    (BASE / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    return hashlib.sha256((BASE / path).read_bytes()).hexdigest()


def main():
    now = datetime.now(timezone.utc).isoformat()
    old = BASE / "audit/previous_delivery_validation_location_scale.json"
    if not old.exists():
        old.write_bytes((BASE / "audit/delivery_validation.json").read_bytes())
    pages = {stem: len(PdfReader(BASE / "outputs/pdf_core" / (stem + ".pdf")).pages)
             for stem in ("main_scientific_core", "electronic_companion_scientific_core")}
    assert pages == {"main_scientific_core": 12, "electronic_companion_scientific_core": 9}
    build = read("audit/manuscript_build_results.json")
    assert len(build) == 8 and all(row["returncode"] == 0 for row in build)
    render = read("audit/pdf_visual_qa/render_results.json")
    assert sum(row["rendered_pages"] for row in render) == 21 and all(not row["empty_text_pages"] for row in render)
    for stem in pages:
        log = (BASE / "outputs/pdf_core" / (stem + ".log")).read_text(encoding="utf-8", errors="replace")
        assert not any(value in log for value in ("Overfull", "undefined", "LaTeX Warning", "natbib Warning"))
    for path in (BASE / "manuscript").glob("*.tex"):
        assert re.search(r"\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock)\b", path.read_text(encoding="utf-8"), re.I) is None
    tracked = subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=no"], cwd=BASE.parent / "Final_Submission", text=True)
    assert not tracked.strip()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=BASE.parent / "Final_Submission", text=True).strip()
    study = read("outputs/location_scale_mixture_predictive_replay/summary.json")
    independent = read("reviews/mixture_predictive_output_independent_audit.json")
    assert study["runs"] == independent["runs"] == 32
    assert study["replayed_existing_responses"] == independent["raw_response_prefixes"] == 768
    assert study["mixture_abstention_count"] == 45
    assert study["rows_with_hypervolume_improvement"] == 16 and study["rows_with_hypervolume_decrease"] == 3
    assert study["new_online_trajectory_calls"] == study["new_independent_evaluation_calls"] == independent["new_simulator_calls"] == 0
    for name, expected in study["source_hashes"].items():
        assert digest("research_v3/" + name) == expected
        assert digest("outputs/location_scale_mixture_predictive_replay/source_snapshot/" + name) == expected
    status = read("audit/manuscript_core_status.json")
    status["updated_at_utc"] = now
    status["files"] = sorted(set(status["files"] + ["manuscript/predictive_mixture_scientific_section.tex"]))
    status["implemented_sources"] = sorted(set(status["implemented_sources"] + ["research_v3/mixture_predictive_reference.py"]))
    status["review_sources"] = sorted(set(status["review_sources"] + ["reviews/mixture_predictive_theory_review.md", "reviews/mixture_predictive_output_independent_audit.json"]))
    status["journal_arrangement"]["mixture_extension"] = "Main text gives normalized predictable mixtures and the continuous denominator lower envelope; EC gives exact rational weight definition, distinct response-interval log-density extrema, stable arithmetic, and complete lower-bound proof. No performance or novelty claim."
    status["validation"]["previous_compiled_pages"] = {"main": 11, "electronic_companion": 7, "scope": "previous location-scale archive; older 9/5-page history also remains in its archive"}
    status["validation"]["current_compiled_pages"] = {"main": 12, "electronic_companion": 9, "electronic_companion_not_longer_than_main": True}
    status["validation"]["rendered_pages"] = 21
    status["validation"]["render_visual_qa"] = "Root inspected all 21 latest rendered pages in six contact sheets, after the final rational-input assumption was included; no clipping, overlap or unresolved references."
    write("audit/manuscript_core_status.json", status)
    artifacts = ["Research_Plan_v3.2.md", "Unified_Pipeline_v3.2.md", "Progress_20260908_Mixture.md",
                 "outputs/pdf_core/main_scientific_core.pdf", "outputs/pdf_core/electronic_companion_scientific_core.pdf",
                 "reviews/feasibility_margin_hypervolume_condition.md", "reviews/mixture_predictive_output_independent_audit.json",
                 "audit/location_scale_margin_quality_check.json", "outputs/location_scale_mixture_predictive_summary/summary.json"]
    validation = {
        "recorded_at_utc": now, "scope": "One publicly specified Gaussian predictive mixture on the unchanged full continuous parameter domain; paired existing development observations.",
        "tests": {"command": "python -m pytest -q tests research_v3/tests -p no:cacheprovider", "passed": 104, "exit_code": 0,
                  "pytest_reported_seconds": 10.79, "evidence": "Root tool session 52163 completed: 104 passed in 10.79s; not rerun by this metadata writer."},
        "initial_test_discovery_note": "A root test command preceded creation of the agent test file and collected no tests. The subsequent complete suite includes both six-case mixture test groups and passed.",
        "original_project_tracked_changes": "none", "original_project_commit": head,
        "same_data_reprocessing": {"existing_responses": 768, "runs": 32, "nested_rows": 64, "unique_original_scenarios": 492, "two_order_shared_scenarios": 276,
                                   "new_online_trajectory_calls": 0, "new_independent_evaluation_calls": 0, "elapsed_seconds": study["elapsed_seconds"]},
        "independent_recomputation": independent,
        "preserved_negative_results": {"mixture_abstentions": 45, "hypervolume_decreases": 3, "n24_abstentions": 18, "n24_proved_retained_all_infeasible_parameter": 10,
                                       "traditional_baseline_protection": "two fixed looks under a response-independent order; its previous parameter-exclusion failure is retained"},
        "margin_quality": read("audit/location_scale_margin_quality_check.json"),
        "conditional_quality_lemma": "proved with two-sided bounds inf_C p - eta <= p_L <= inf_C p; exact HV optimization; no contraction rate or fixed-budget quality guarantee",
        "scientific_core": {"main_pages": 12, "electronic_companion_pages": 9, "compile_steps_succeeded": 8, "all_21_pages_visually_inspected": True,
                            "undefined_citations_or_references": False, "overfull_boxes_reported": False, "internal_project_word_scan": "no matches", "complete_submission_manuscript": False},
        "file_sha256": {path: digest(path) for path in artifacts},
        "previous_validation_record": "audit/previous_delivery_validation_location_scale.json",
        "archive_integrity": "build_delivery.py separately verifies every archived content digest; current and old delivery archives are excluded from the new archive",
        "overall_research_goal_achieved": False}
    write("audit/mixture_delivery_validation.json", validation)
    write("audit/delivery_validation.json", validation)
    print(json.dumps({"tests_passed": 104, "main_pages": 12, "EC_pages": 9, "new_raw_calls": 0,
                      "all_study_source_files_unchanged_since_execution": True, "original_tracked_changes": bool(tracked.strip())}))


if __name__ == "__main__":
    main()
