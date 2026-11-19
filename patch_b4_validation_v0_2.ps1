$ErrorActionPreference = 'Stop'

$path = Join-Path $PSScriptRoot 'Final_Submission\GPR_KG_Code\experiments\b4_phase_b_independent_raw.py'
$original = [IO.File]::ReadAllText($path)
$usesCrlf = $original.Contains("`r`n")
$text = $original.Replace("`r`n", "`n")

function Replace-Once([string]$source, [string]$old, [string]$new) {
    $count = ([regex]::Matches($source, [regex]::Escape($old))).Count
    if ($count -ne 1) {
        throw "Expected one replacement boundary, observed $count"
    }
    return $source.Replace($old, $new)
}

$text = Replace-Once $text @'
RAW_ATOL = 1e-6
NEGATIVE_TOLERANCE = 2e-12
'@ @'
RAW_ATOL = 1e-6
RAW_RTOL = 2e-12
NEGATIVE_TOLERANCE = 2e-12
'@

$text = Replace-Once $text @'
def _by_bin(mapping, bin_count):
    return mapping[str(bin_count)] if str(bin_count) in mapping else mapping[
        int(bin_count)]


def compare_raw_cell(production, reference):
'@ @'
def _by_bin(mapping, bin_count):
    return mapping[str(bin_count)] if str(bin_count) in mapping else mapping[
        int(bin_count)]


def _numerically_equivalent(left, right):
    left = float(left)
    right = float(right)
    return bool(
        math.isfinite(left) and math.isfinite(right)
        and abs(left - right) <= RAW_ATOL + RAW_RTOL * max(
            abs(left), abs(right)))


def _particle_equivalent(production, reference):
    if tuple(sorted(production)) != tuple(sorted(reference)):
        return False, math.inf
    maximum_regret_error = 0.0
    for mask_name in sorted(production):
        left = production[mask_name]
        right = reference[mask_name]
        if any(left.get(key) != right.get(key) for key in (
                "particle_candidate_key", "raw_candidate_key",
                "candidate_agreement", "action_kind_consistent")):
            return False, math.inf
        regret_error = abs(float(left["normalized_raw_regret"])
                           - float(right["normalized_raw_regret"]))
        maximum_regret_error = max(maximum_regret_error, regret_error)
        if not _numerically_equivalent(
                left["normalized_raw_regret"],
                right["normalized_raw_regret"]):
            return False, maximum_regret_error
    return True, maximum_regret_error


def compare_raw_cell(production, reference):
'@

$text = Replace-Once $text @'
    aggregate_checks = {
        "particle": production["particle_comparison_by_mask"]
        == reference["particle_comparison_by_mask"],
        "agreement": production["candidate_agreement_both_masks"]
        == reference["candidate_agreement_both_masks"],
        "regret": abs(float(production["cell_normalized_raw_regret"])
                      - float(reference["cell_normalized_raw_regret"]))
        <= RAW_ATOL,
        "refinement_choice": bool(
            production["raw_refit_refinement"]["coarse_selected_key"]
            == reference["raw_refit_refinement"]["coarse_selected_key"]
            and production["raw_refit_refinement"]["refined_selected_key"]
            == reference["raw_refit_refinement"]["refined_selected_key"]
            and production["raw_refit_refinement"]["choice_stable"]
            == reference["raw_refit_refinement"]["choice_stable"]),
        "refinement_regret": abs(float(
            production["raw_refit_refinement"]["normalized_regret"])
            - float(reference["raw_refit_refinement"]["normalized_regret"]))
        <= RAW_ATOL,
    }
'@ @'
    particle_equivalent, particle_regret_error = _particle_equivalent(
        production["particle_comparison_by_mask"],
        reference["particle_comparison_by_mask"])
    aggregate_errors = {
        "particle_regret": particle_regret_error,
        "cell_regret": abs(float(production["cell_normalized_raw_regret"])
                           - float(reference["cell_normalized_raw_regret"])),
        "refinement_regret": abs(float(
            production["raw_refit_refinement"]["normalized_regret"])
            - float(reference["raw_refit_refinement"]["normalized_regret"])),
    }
    aggregate_checks = {
        "particle": particle_equivalent,
        "agreement": production["candidate_agreement_both_masks"]
        == reference["candidate_agreement_both_masks"],
        "regret": _numerically_equivalent(
            production["cell_normalized_raw_regret"],
            reference["cell_normalized_raw_regret"]),
        "refinement_choice": bool(
            production["raw_refit_refinement"]["coarse_selected_key"]
            == reference["raw_refit_refinement"]["coarse_selected_key"]
            and production["raw_refit_refinement"]["refined_selected_key"]
            == reference["raw_refit_refinement"]["refined_selected_key"]
            and production["raw_refit_refinement"]["choice_stable"]
            == reference["raw_refit_refinement"]["choice_stable"]),
        "refinement_regret": _numerically_equivalent(
            production["raw_refit_refinement"]["normalized_regret"],
            reference["raw_refit_refinement"]["normalized_regret"]),
    }
'@

$text = Replace-Once $text @'
        "aggregate_checks": aggregate_checks,
        "errors": errors,
'@ @'
        "aggregate_checks": aggregate_checks,
        "aggregate_errors": aggregate_errors,
        "errors": errors,
'@

if ($usesCrlf) {
    $text = $text.Replace("`n", "`r`n")
}
[IO.File]::WriteAllText($path, $text, [Text.UTF8Encoding]::new($false))
