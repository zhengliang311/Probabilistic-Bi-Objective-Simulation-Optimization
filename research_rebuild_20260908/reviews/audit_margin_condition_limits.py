"""Independent Fraction/mpmath audit; no production calculation imports.

Reads the three fixed analytical results and their source snapshots. It does
not read observation data, evaluate a simulator, search auxiliary thresholds,
or repeat any previous attainment integration. mpmath values are independent
high-precision cross-checks, not a replacement for interval error proofs.
"""
from __future__ import annotations

import ast
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re

import mpmath as mp


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs/margin_condition_limits_diagnostic"
REVIEWS = ROOT / "reviews"
EXPECTED = {
    12: (11, F(22009851601, 10**10), F(38157482522, 10**10)),
    24: (23, F(20686576105, 10**10), F(116885519224, 10**10)),
    32: (31, F(20395134464, 10**10), F(175387385814, 10**10)),
}
EXPECTED_SOURCES = {
    "research_v3/analyze_margin_condition_limits.py",
    "research_v3/attainment_distributions.py",
    "research_v3/certified_numeric.py",
    "reviews/margin_sufficient_condition_next_task.md",
    "reviews/margin_sufficient_success_theorem.md",
    "reviews/margin_condition_verification_specification.md",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def number(value):
    value = F(value)
    return mp.mpf(value.numerator) / value.denominator


def pair(value):
    lo, hi = map(F, value)
    assert lo <= hi
    return lo, hi


def enclose(value, interval):
    lo, hi = pair(interval)
    assert number(lo) <= value <= number(hi), (mp.nstr(value, 110), interval)


def cdf_normal(value):
    return mp.erfc(-value / mp.sqrt(2)) / 2


def cdf_chi(value, nu):
    return mp.gammainc(mp.mpf(nu) / 2, 0, value / 2, regularized=True)


def cdf_student(value, nu):
    x = nu / (nu + value * value)
    return 1 - mp.betainc(mp.mpf(nu) / 2, mp.mpf(1) / 2, 0, x, regularized=True) / 2


def outward_decimal(value, upper=False):
    scaled = F(value) * 10**9
    integer = -(-scaled.numerator // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    return f"{integer // 10**9}.{integer % 10**9:09d}"


def runner_structure(source):
    tree = ast.parse(source)
    assert not any(isinstance(node, (ast.While, ast.AsyncFor)) for node in ast.walk(tree))
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    assert names.isdisjoint({"q_star", "z_star", "kappa", "sampler", "simulate", "random", "eval", "exec", "__import__"})
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module)
    assert set(imported) == {
        "datetime", "fractions", "argparse", "hashlib", "json", "pathlib",
        "attainment_distributions", "certified_numeric",
    }
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    assert not any(isinstance(node.func, ast.Attribute) and node.func.attr in {"load", "loads", "read_text", "read_csv"} for node in calls)
    sources_node = next(node for node in ast.walk(tree) if isinstance(node, ast.Assign)
                        and any(isinstance(target, ast.Name) and target.id == "sources" for target in node.targets))
    assert set(ast.literal_eval(sources_node.value)) == EXPECTED_SOURCES
    numerical_loop = next(node for node in ast.walk(tree) if isinstance(node, ast.For)
                          and isinstance(node.target, ast.Name) and node.target.id == "n")
    assert ast.unparse(numerical_loop.iter) == "protocol['sample_sizes']"
    assert not any(isinstance(node, (ast.If, ast.Break, ast.Continue)) for node in ast.walk(numerical_loop))
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
    protocol_write_index = next(i for i, node in enumerate(main.body)
                                if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                                and isinstance(node.value.func, ast.Name) and node.value.func.id == "save"
                                and ast.unparse(node.value.args[0]) == "output / 'protocol.json'")
    loop_index = main.body.index(numerical_loop)
    assert protocol_write_index < loop_index
    assert "output.exists()" in source and "not output.is_relative_to(ROOT)" in source
    assert "path.open('x', encoding='utf-8')" in source
    return {
        "numerical_loop": "exactly the protocol list [12,24,32], no row selection branch",
        "threshold_search_or_adaptive_loop": False,
        "imports": imported,
        "read_sources": sorted(EXPECTED_SOURCES),
        "only_source_files_read": True,
        "protocol_saved_before_numerical_loop": True,
        "existing_output_rejected": True,
    }


def main():
    mp.mp.dps = 160
    protocol = read_json(OUTPUT / "protocol.json")
    summary = read_json(OUTPUT / "summary.json")
    rows = read_json(OUTPUT / "results.json")
    assert protocol["sample_sizes"] == [12, 24, 32]
    assert protocol["expected_rows"] == summary["rows"] == len(rows) == 3
    assert [row["N"] for row in rows] == [12, 24, 32]
    assert set(protocol["source_hashes"]) == EXPECTED_SOURCES
    sources = []
    for relative, declared in protocol["source_hashes"].items():
        snapshot_hash = sha(OUTPUT / "source_snapshot" / relative)
        current_hash = sha(ROOT / relative)
        assert snapshot_hash == declared
        assert current_hash == declared
        sources.append({"path": relative, "declared_sha256": declared,
                        "snapshot_matches": True, "current_source_matches": True})
    assert summary["results_sha256"] == sha(OUTPUT / "results.json")
    assert protocol["auxiliary_thresholds_searched"] is False
    assert protocol["observed_response_files_read"] == []
    assert protocol["comparison_probability"] == "19/20"
    assert protocol["comparison_probability_is_application_requirement"] is False
    for document in (protocol, summary):
        for key in ("new_simulation_calls", "independent_confirmation_samples"):
            assert document[key] == 0
        assert "Neither is an upper bound on actual algorithm success" in document["interpretation"]
    for key in ("replayed_response_calls", "external_evaluation_calls"):
        assert summary[key] == 0
    source = (OUTPUT / "source_snapshot/research_v3/analyze_margin_condition_limits.py").read_text(encoding="utf-8")
    structure = runner_structure(source)
    checked_rows = []
    report = (OUTPUT / "REPORT.md").read_text(encoding="utf-8")
    exact_a0_bounds = {12: F(17, 10), 24: F(11, 5), 32: F(12, 5)}
    for row in rows:
        n = row["N"]
        nu, t, c = EXPECTED[n]
        constants = row["constants"]
        assert row["nu"] == nu
        assert F(constants["student_upper_critical"]) == t
        assert F(constants["chi_square_lower_critical"]) == c
        squared = t * t * c / nu
        assert F(row["a0_squared_exact"]) == squared
        assert squared < exact_a0_bounds[n] < F(31, 20)**2
        alo, ahi = pair(row["a0_interval"])
        assert alo >= 0 and alo * alo <= squared <= ahi * ahi
        a0 = mp.sqrt(number(squared))
        student = cdf_student(number(t), nu)
        chi_c, chi_256 = cdf_chi(number(c), nu), cdf_chi(mp.mpf(256), nu)
        normal = cdf_normal(a0)
        zplus = cdf_normal(number(F(1281551565545, 10**12)))
        minfty, m256 = (1 - chi_c) * normal, (chi_256 - chi_c) * normal
        checks = {
            "a0_interval": a0,
            "cdf_c_interval": chi_c,
            "cdf_256_interval": chi_256,
            "normal_factor_interval": normal,
            "rectangular_event_supremum_interval": minfty,
            "finite_q_supremum_interval": m256,
        }
        for name, value in checks.items():
            enclose(value, row[name])
        enclose(student, constants["student_cdf_interval"])
        enclose(chi_c, constants["chi_square_cdf_interval"])
        enclose(zplus, constants["z_plus_cdf_interval"])
        assert student >= number(F(39, 40)) and chi_c <= number(F(1, 40))
        assert zplus >= number(F(9, 10))
        clo, chi = pair(row["cdf_c_interval"])
        flo, fhi = pair(row["cdf_256_interval"])
        plo, phi = pair(row["normal_factor_interval"])
        mlo, mhi = pair(row["rectangular_event_supremum_interval"])
        qlo, qhi = pair(row["finite_q_supremum_interval"])
        assert mlo <= (1 - chi) * plo and mhi >= (1 - clo) * phi
        assert qlo <= (flo - chi) * plo and qhi >= (fhi - clo) * phi
        assert 0 < m256 < minfty < number(F(19, 20))
        assert mhi < F(19, 20)
        low, high = outward_decimal(mlo), outward_decimal(mhi, upper=True)
        assert row["display_lower"] == low and row["display_upper"] == high
        assert F(low) <= mlo and F(high) >= mhi
        assert f"| {n} | {nu} | {low} | {high} | 是 |" in report
        assert row["strictly_below_19_over_20"] is True
        assert row["algorithm_success_upper_bound"] is False
        checked_rows.append({
            "N": n, "nu": nu, "a0_squared_exact": str(squared),
            "a0_exact_enclosure_by_squaring": True,
            "independent_values_110_digits": {name: mp.nstr(value, 110) for name, value in checks.items()},
            "independent_tail_difference_M_infinity_minus_M_256": mp.nstr(minfty - m256, 80),
            "all_saved_intervals_contain_independent_values": True,
            "outward_products_verified_as_rationals": True,
            "display_lower": low, "display_upper": high,
        })
    assert F(11839, 12800)**16 > F(2, 7)
    assert F(620, 1361) * F(7, 18) * F(2, 7) == F(620, 12249)
    assert F(620, 12249) > F(1, 20)
    assert F(11629, 12249) < F(19, 20)
    assert F(7, 44) > F(7, 18)**2
    assert F(31, 20)**2 / 2 == F(961, 800)
    audit = {
        "status": "PASS", "rows": 3, "mpmath_decimal_digits": mp.mp.dps,
        "production_calculation_modules_imported": False,
        "high_precision_scope": "independent numerical comparison, not a replacement for the production interval proofs",
        "source_snapshot_checks": sources, "runner_structure": structure,
        "numeric_checks": checked_rows,
        "results_sha256": sha(OUTPUT / "results.json"),
        "protocol_sha256": sha(OUTPUT / "protocol.json"),
        "new_simulation_calls": 0, "observed_response_files_read": [],
        "old_integrations_recomputed": 0,
        "scope": "only suprema of the rectangular sufficient-event family; no actual-algorithm success upper bound",
    }
    (REVIEWS / "margin_condition_limits_independent_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    main_path = ROOT / "manuscript/margin_sufficient_success_scientific_section.tex"
    ec_path = ROOT / "manuscript/margin_sufficient_success_ec_section.tex"
    main_tex, ec_tex = main_path.read_text(encoding="utf-8"), ec_path.read_text(encoding="utf-8")
    latex_rows = re.findall(r"^\s*(12|24|32)\s*&\s*(11|23|31)\s*&\s*([0-9.]+)\s*&\s*([0-9.]+)\\\\", ec_tex, re.M)
    assert latex_rows == [(str(r["N"]), str(r["nu"]), r["display_lower"], r["display_upper"]) for r in rows]
    refs = set(re.findall(r"\\(?:ref|eqref)\{([^}]+)\}", ec_tex))
    labels = set(re.findall(r"\\label\{([^}]+)\}", ec_tex))
    assert refs <= labels
    assert "H_{J,L}>0" in ec_tex and "H_{J,L}\\geq\\rho H_{0,U}" in ec_tex
    assert "H_{0,L}>0" in ec_tex and "H_{J,U}<\\rho H_{0,L}" in ec_tex
    assert "Only after" in ec_tex and "product lower endpoint" in ec_tex
    assert "U_x\\leq0.9+\\kappa" in ec_tex and "L_x>0.9+\\kappa" in ec_tex
    assert "upper endpoint is strictly below" in ec_tex
    assert "not an upper bound on actual algorithm success" in main_tex
    assert "does not bound the full coverage-and-attainment event" in ec_tex
    assert "parameters satisfying the stated conditions" in main_tex
    numeric = {
        "status": "PASS", "main_sha256": sha(main_path), "ec_sha256": sha(ec_path),
        "table_rows_independently_recomputed": 3,
        "nine_decimal_bounds_mechanically_outward": True,
        "rational_mills_comparison_chain_verified": True,
        "quality_positive_lower_vs_base_upper_release_rule_present": True,
        "condition_failure_vs_algorithm_failure_distinguished": True,
        "strict_CDF_three_state_comparisons_present": True,
        "only_local_EC_labels_referenced": True,
        "no_simulations_or_old_integrations": True,
        "manual_mathematical_read": "event inclusion, uncapped bounds, truncation, same joint portfolio, and CDF equivalence checked independently",
        "independent_data_audit": "margin_condition_limits_independent_audit.json",
    }
    (REVIEWS / "margin_condition_manuscript_numeric_check.json").write_text(json.dumps(numeric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"audit": "PASS", "rows": 3, "snapshot_and_current_hash_pairs": 6,
                      "manuscript_numeric_check": "PASS", "new_simulation_calls": 0}))


if __name__ == "__main__":
    main()
