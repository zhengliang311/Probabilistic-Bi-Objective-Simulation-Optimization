"""Read-only verification of analytical upper bounds displayed in the paper.

No production mathematics is imported; values already independently audited
are compared with exact rational decimals. This script creates only its own
review record and makes no simulation calls.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/gaussian_information_capacity_diagnostic"
MAIN = ROOT / "manuscript/information_quality_scientific_section.tex"
EC = ROOT / "manuscript/information_quality_ec_section.tex"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def upward_six(value):
    exact = F(value)
    integer = (exact.numerator * 10**6 + exact.denominator - 1) // exact.denominator
    return f"{integer // 10**6}.{integer % 10**6:06d}"


def table_rows(text, label, length):
    section = text.split("\\label{" + label + "}", 1)[1].split("\\end{table}", 1)[0]
    result = []
    for line in section.splitlines():
        if re.match(r"^\$-?1/(?:20|5)\$\s*&", line):
            cells = [cell.strip().strip("$") for cell in line.rstrip().removesuffix(r"\\").split("&")]
            assert len(cells) == length, cells
            result.append(cells)
    return result


def main():
    main_text, ec_text = [p.read_text(encoding="utf-8") for p in (MAIN, EC)]
    common = read_json(OUT / "common_bad_world_bounds.json")
    quality = read_json(OUT / "quality_success_bounds.json")
    common_map = {(tuple(r["source_parameter"]), r["budget"]): r for r in common}
    quality_map = {(tuple(r["source_parameter"]), r["budget"], r["rho"]): r for r in quality}
    assert len(common_map) == len(common) == 12
    assert len(quality_map) == len(quality) == 48
    common_rows = table_rows(ec_text, "tab:ec-common-information", 5)
    quality_rows = table_rows(ec_text, "tab:ec-quality-information", 7)
    assert len(common_rows) == 4 and len(quality_rows) == 12
    seen_common, seen_quality = set(), set()
    for theta, variance, *displayed in common_rows:
        for n, decimal in zip((12, 24, 32), displayed):
            key = ((theta, variance), n)
            assert key not in seen_common
            seen_common.add(key)
            value = common_map[key]["inversion"]["success_probability_upper_exact"]
            assert decimal == upward_six(value)
            assert F(decimal) >= F(value)
    for theta, variance, budget, *displayed in quality_rows:
        for rho, decimal in zip(("1/2", "4/5", "9/10", "1"), displayed):
            key = ((theta, variance), int(budget), rho)
            assert key not in seen_quality
            seen_quality.add(key)
            value = quality_map[key]["inversion"]["success_probability_upper_exact"]
            assert decimal == upward_six(value)
            assert F(decimal) >= F(value)
    assert seen_common == set(common_map) and seen_quality == set(quality_map)

    rational_proof = read_json(ROOT / "reviews/gaussian_information_half_probability_check.json")
    k_upper = F(rational_proof["gaussian_KL_capacity_interval"][1])
    required_lower = F(rational_proof["binary_KL_half_vs_one_twentieth_interval"][0])
    assert k_upper < F("0.818217") < F("0.830365") < required_lower
    assert "K_{32}<0.818217<0.830365<" in main_text
    source = ("1/5", "7/5")
    assert F(common_map[(source, 32)]["inversion"]["success_probability_upper_exact"]) < F("0.495862226")
    assert "$0.495862226$" in main_text
    for rho in ("4/5", "9/10", "1"):
        assert F(quality_map[(source, 32, rho)]["inversion"]["success_probability_upper_exact"]) < F("0.186904798")
    assert "$0.186904798$" in main_text
    report = {
        "status": "passed",
        "common_table_values": 12,
        "quality_table_values": 48,
        "table_rounding": "exact Fraction ceiling to six decimal places",
        "main_strict_half_information_chain": "passed using independent rational proof endpoints",
        "main_probability_upper_endpoints": ["0.495862226", "0.186904798"],
        "source_sha256": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in (MAIN, EC)},
        "production_mathematics_imported": False,
        "new_simulation_calls": 0,
        "scope": "Display verification after separate full mathematical and numerical audits; no PDF rendering or new statistical experiment.",
    }
    target = ROOT / "reviews/information_quality_manuscript_numeric_check.json"
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
