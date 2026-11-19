"""Read-only design checks; no NumPy, RNG, responses, fits, or recommendations."""
from __future__ import annotations

import ast
from fractions import Fraction as F
import hashlib
import json
from math import comb
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
PROJECT = BASE.parent
OUTPUT = HERE / "sampling_design_performance_statistical_check.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def exact_p(b, c):
    m = b + c
    return min(F(1), F(2 * sum(comb(m, j) for j in range(min(b, c) + 1)), 2**m))


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    source_hashes = {}
    costs = []
    previous = set()
    for n in (60, 240, 960):
        sets = []
        for name in ("existing_fixed_order", "greedy_information_order"):
            path = BASE / "outputs/sampling_design_information/rows" / f"{name}_n{n}.json"
            row = json.loads(path.read_text(encoding="utf-8"))
            source_hashes[str(path.relative_to(BASE))] = digest(path)
            keys = row["sampling_keys"]
            assert len(keys) == n and len(set(keys)) == n
            assert all(type(k) is int and 0 <= k < 3125 for k in keys)
            sets.append(set(keys))
        joint = sets[0] | sets[1]
        assert previous <= joint
        costs.append(dict(budget=n, overlap=len(sets[0] & sets[1]), union=len(joint),
                          cumulative_unique_responses=192*len(joint),
                          incremental_unique_responses=192*len(joint-previous),
                          cumulative_method_views=192*2*n))
        previous = joint
    assert [r["overlap"] for r in costs] == [0, 17, 293]
    assert costs[-1]["cumulative_unique_responses"] == 312384
    assert costs[-1]["cumulative_method_views"] == 368640
    conditional_checks = []
    for m in range(65):
        for family_remainder in range(1, 10):
            alpha = F(1, 20 * family_remainder)
            mass = sum((F(comb(m, b), 2**m) for b in range(m+1)
                        if exact_p(b, m-b) <= alpha), F(0))
            assert mass <= alpha
            conditional_checks.append(dict(discordant=m, alpha=str(alpha),
                                           null_rejection_probability=str(mass)))
    assert exact_p(0, 0) == exact_p(32, 32) == 1
    assert exact_p(64, 0) == F(1, 2**63)

    # This is a source/declared-protocol inventory, not a PRNG-state collision proof.
    globs = ["*.py", "protocol.json", "!**/pytest*/**", "!**/_pytest*/**",
             "!**/tmp*/**", "!**/summary_recheck_*/**", "!**/.git/**"]
    cmd = ["rg", "--files"]
    for glob in globs:
        cmd += ["-g", glob]
    found = subprocess.run(cmd, cwd=PROJECT, capture_output=True, text=True, encoding="utf-8")
    inventory = []
    literal_hits = []
    calls = []
    scan_errors = []
    seen_calls = set()
    needle = "130" + "0913"
    for relative in sorted(found.stdout.splitlines()):
        path = PROJECT / relative
        if path.resolve() == Path(__file__).resolve():
            continue
        try:
            content = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            scan_errors.append(dict(path=relative, error=str(exc)))
            continue
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        inventory.append(dict(path=relative.replace("\\", "/"), sha256=sha))
        if needle in content:
            literal_hits.append(dict(path=relative.replace("\\", "/"), sha256=sha))
        if path.suffix == ".py" and "SeedSequence" in content:
            try:
                tree = ast.parse(content)
            except SyntaxError as exc:
                scan_errors.append(dict(path=relative, error=str(exc)))
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("SeedSequence"):
                    expression = ast.unparse(node)
                    identity = (sha, node.lineno, expression)
                    if identity not in seen_calls:
                        seen_calls.add(identity)
                        calls.append(dict(path=relative.replace("\\", "/"), sha256=sha,
                                          line=node.lineno, expression=expression))
    report = dict(
        status="PASS_FINITE_ARITHMETIC_AND_SOURCE_INVENTORY",
        scope="No random generator instantiated; no response file parsed; no fit or recommendation.",
        raw_response_values_read=0, new_random_draws=0, new_recommendations=0,
        costs=costs, source_hashes=source_hashes,
        conditional_binomial_checks=len(conditional_checks),
        conditional_binomial_results=conditional_checks,
        namespace=dict(proposed_entropy_rule="SeedSequence([20260909,1300913,world,rep])",
                       unique_identity_count=len({(20260909, 1300913, w, r) for w in range(3) for r in range(64)}),
                       command=cmd, inventory=inventory, literal_hits=literal_hits,
                       seedsequence_calls_unique_source_content=calls,
                       rg_returncode=found.returncode, rg_stderr=found.stderr,
                       scan_errors=scan_errors,
                       limitation="Declared namespace inspection only. Dynamic scalar/hash-derived historical entropy and PRNG state collisions are not exhaustively eliminated. Distinct seeds do not prove independence."))
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(dict(path=str(OUTPUT), costs=costs,
                          conditional_binomial_checks=len(conditional_checks),
                          namespace_files=len(inventory), namespace_literal_hits=literal_hits,
                          seedsequence_calls=len(calls), errors=scan_errors,
                          rg_stderr=found.stderr), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
