"""Check the SCAP integer proofs and every advertised kernel dependency."""
import re
import subprocess
from pathlib import Path

LEAN = Path(r"C:\Users\Liang\.elan\bin\lean.exe")
SOURCE = Path(__file__).with_name("SCAPTheorems.lean")
EXPECTED = set("""
welford_block_sse_identity
compressed_quadratic_decomposition
projection_leakage
orthogonal_projection_zero_leakage
fresh_block_shrinkage_error_bound
section10a_site_blend_error_bound
section10a_mean_blend_error_bound
margin_lipschitz_sqrt_and_floor
section11_site_guard_soundness
architecture1_pointwise_density_change_and_binary_identity
convex_subgradient_optimality_gap
grid_union_sandwich
theorem4_pathwise_dp_frontier_inequality
theorem4_utility_shortfall_identity
theorem4_disjoint_square_igd_bound
theorem4_gd_counterexample
""".split())


def test_lean_scap():
    source = SOURCE.read_text(encoding="utf-8")
    assert re.findall(r"^import (.+)$", source, re.M) == ["Init"]
    assert not re.search(r"\b(?:sorry|admit|axiom)\b", source)
    run = subprocess.run([LEAN, SOURCE], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         encoding="utf-8")
    assert run.returncode == 0, run.stdout
    seen = set()
    for line in run.stdout.splitlines():
        audit = re.fullmatch(r"'SCAP\.(\w+)' (?:depends on axioms: \[(.*)\]|does not depend on any axioms)", line)
        assert audit, line
        assert set((audit[2] or "").replace(",", " ").split()) <= {"propext", "Quot.sound"}, line
        seen.add(audit[1])
    assert seen == EXPECTED
