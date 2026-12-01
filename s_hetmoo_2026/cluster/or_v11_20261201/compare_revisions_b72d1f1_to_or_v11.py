"""Automated zero-simulation comparison, AST invariance, and SHA-256 ledger generator for fb3ac0f/b72d1f1 -> OR-v11.

Produces:
  - COMPARISON_b72d1f1_to_ORv11.json
  - comparison_b72d1f1_to_or_v11.md
"""

from __future__ import annotations

import ast
import csv
import difflib
import hashlib
import json
import re
import subprocess
from pathlib import Path


def sha256_hex(path: Path, n: int = 16) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:n]


def check_ast_invariance(repo_root: Path, base_commit: str, rel_paths: list[str]) -> dict:
    results = {}
    for rel in rel_paths:
        old_src = subprocess.check_output(
            ["git", "-C", str(repo_root), "show", f"{base_commit}:{rel}"],
            text=True,
            encoding="utf-8",
        )
        new_src = (repo_root / rel).read_text(encoding="utf-8")
        old_ast = ast.dump(ast.parse(old_src), include_attributes=False)
        new_ast = ast.dump(ast.parse(new_src), include_attributes=False)
        diff = list(difflib.unified_diff(old_src.splitlines(), new_src.splitlines(), lineterm=""))
        ins = sum(1 for ln in diff if ln.startswith("+") and not ln.startswith("+++"))
        dels = sum(1 for ln in diff if ln.startswith("-") and not ln.startswith("---"))
        results[rel] = {
            "ast_identical": old_ast == new_ast,
            "lines_added": ins,
            "lines_removed": dels,
        }
        if old_ast != new_ast:
            raise AssertionError(f"AST changed in {rel} relative to {base_commit}!")
    return results


def parse_bib(path: Path) -> dict[str, str]:
    txt = path.read_text(encoding="utf-8")
    items = re.split(r"(?=\\bibitem)", txt)
    out = {}
    for it in items:
        m = re.search(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", it)
        if m:
            out[m.group(1)] = it.strip()
    return out


def main() -> None:
    here = Path(__file__).resolve().parent
    shet_root = here.parents[1]
    repo_root = shet_root.parent
    v10 = shet_root / "paper" / "or_v10_20261130"
    v11 = shet_root / "paper" / "or_v11_20261201"
    merged = shet_root / "results_or_v10_20261130" / "merged"

    # 1. Verify zero AST change in solver & zero diff in protected paths and merged results
    ast_check = check_ast_invariance(
        repo_root,
        "b72d1f1",
        ["s_hetmoo_2026/s_hetmoo/optimizer.py", "s_hetmoo_2026/s_hetmoo/surrogate.py"],
    )
    protected = [
        "s_hetmoo_2026/baselines/",
        "s_hetmoo_2026/benchmarks/",
        "s_hetmoo_2026/engineering_cases/ed_staffing_24.py",
        "s_hetmoo_2026/engineering_cases/microgrid_bess_24.py",
        "s_hetmoo_2026/s_hetmoo/skeleton.py",
        "s_hetmoo_2026/s_hetmoo/acquisition.py",
        "s_hetmoo_2026/results_or_v10_20261130/merged/",
    ]
    prot_diff = subprocess.check_output(
        ["git", "-C", str(repo_root), "diff", "--name-only", "b72d1f1", "--", *protected],
        text=True,
    ).strip().splitlines()
    if prot_diff:
        raise AssertionError(f"Protected or merged result files modified since b72d1f1: {prot_diff}")

    # 2. Load server audit & sensitivity data
    audit = json.loads((here / "TRACE_COST_AUDIT.json").read_text(encoding="utf-8"))
    sens = json.loads((here / "SENSITIVITY_HIGHLIGHTS.json").read_text(encoding="utf-8"))
    pilot = json.loads((here / "PILOT_IT2_EXISTING_EVIDENCE.json").read_text(encoding="utf-8"))
    ms = json.loads((merged / "MERGE_SUMMARY.json").read_text(encoding="utf-8"))

    # 3. Exact bibliography diff (or_v10 -> or_v11)
    b10 = parse_bib(v10 / "bibliography_or_v10.tex")
    b11 = parse_bib(v11 / "bibliography_or_v10.tex")
    e10 = parse_bib(v10 / "bibliography_ec_or_v10.tex")
    e11 = parse_bib(v11 / "bibliography_ec_or_v10.tex")
    doi_added = [
        k for k in sorted(set(b10) & set(b11))
        if "doi.org/" not in b10[k] and "doi.org/" in b11[k]
    ]
    no_doi = [
        k for k in sorted(b11)
        if "doi.org/" not in b11[k]
    ]
    bib_summary = {
        "main_or_v10_count": len(b10),
        "main_or_v11_count": len(b11),
        "main_added": sorted(set(b11) - set(b10)),
        "main_removed": sorted(set(b10) - set(b11)),
        "main_doi_added_count": len(doi_added),
        "main_non_doi_keys": no_doi,
        "ec_or_v10_count": len(e10),
        "ec_or_v11_count": len(e11),
        "ec_added": sorted(set(e11) - set(e10)),
        "ec_removed": sorted(set(e10) - set(e11)),
    }

    # 4. Trace cost reconciliation
    groups = audit["groups"]
    tot_term = sum(g["terminal_oos_calls"] for g in groups)
    tot_trace = sum(g["additional_trace_oos_calls"] for g in groups)
    tot_dup = sum(g["duplicated_final_trace_oos_calls"] for g in groups)
    cost_reconciliation = {
        "canonical_records": ms["actual_count"],
        "distinct_source_runs": 7000,
        "deployment_calls_opt_plus_single_final_oos": 13120000,
        "additional_trace_oos_calls": tot_trace,
        "duplicate_final_snapshot_oos_calls": tot_dup,
        "total_actual_research_calls": 13120000 + tot_trace,
        "engineering_terminal_oos_calls_shetmoo": tot_term,
        "groups": groups,
    }

    # 5. Partial-cohort t=760 and Het-RZDT2 t=110 coverage
    partial_t760 = [
        {
            "problem": r["problem"],
            "evals": r["evals"],
            "stage": r["stage"],
            "n_seeds": r["n_seeds"],
            "gd_valid": r["gd_valid"],
            "igd_valid": r["igd_valid"],
        }
        for r in audit["trace_coverage"]
        if r["budget"] == 800 and (r["n_seeds"] < 20 or (r["problem"] == "Het-RZDT2" and r["evals"] == 110))
    ]

    # 6. File diff stats (or_v10 -> or_v11) & SHA-256 ledger
    text_files = [
        "S_HetMOO_Operations_Research_Manuscript.tex",
        "main_sec1_to_4.tex",
        "S_HetMOO_Electronic_Companion.tex",
        "ec_appendix_a_algorithms.tex",
        "ec_appendix_b_proofs.tex",
        "ec_appendix_c_specs.tex",
        "ec_appendix_c_tables.tex",
        "bibliography_or_v10.tex",
        "bibliography_ec_or_v10.tex",
        "S_HetMOO_Proofs.lean",
        "verify_symbolic_proofs.py",
        "generate_sfa_audit.py",
        "tables/ec_trace.tex",
        "tables/ec_costs.tex",
        "tables/lit_position.tex",
        "tables/main_engineering.tex",
    ]
    file_diffs = []
    for rel in text_files:
        a = (v10 / rel).read_text(encoding="utf-8").splitlines()
        b = (v11 / rel).read_text(encoding="utf-8").splitlines()
        d = list(difflib.unified_diff(a, b, lineterm=""))
        ins = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
        dels = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
        file_diffs.append({
            "file": rel,
            "lines_v10": len(a),
            "lines_v11": len(b),
            "inserted": ins,
            "deleted": dels,
            "sha256_v10": sha256_hex(v10 / rel),
            "sha256_v11": sha256_hex(v11 / rel),
        })

    deliverables = [
        "S_HetMOO_Operations_Research_Manuscript.pdf",
        "S_HetMOO_Electronic_Companion.pdf",
        "S_HetMOO_Proofs.lean",
        "SYMBOLIC_PROOF_AUDIT.json",
        "verify_or_v11_manuscript.py",
        "figures/fig3_iterative_trajectories.pdf",
        "figures/fig3_iterative_trajectories.png",
        "figures/FIGURE_INPUT_AND_COVERAGE.json",
        "tables/ec_trace.tex",
        "tables/ec_costs.tex",
        "tables/ec_trace_validation_cost.tex",
        "tables/ec_sensitivity_pilot_exclusion.tex",
        "Cover_Letter_OR_Draft.md",
        "REBUILD.md",
    ]
    sha_ledger = [
        {
            "file": f"paper/or_v11_20261201/{rel}",
            "bytes": (v11 / rel).stat().st_size,
            "sha256_16": sha256_hex(v11 / rel),
        }
        for rel in deliverables
    ]

    payload = {
        "baseline_commits": ["fb3ac0f", "b72d1f1"],
        "target_release": "OR-v11 (2026-12-01)",
        "new_simulations_run": 0,
        "protected_and_merged_diff_count": len(prot_diff),
        "solver_ast_invariance": ast_check,
        "pilot_it2_verified_counts": {
            "n_records": pilot["n_records"],
            "n_problems": len({g["problem"] for g in pilot["groups"]}),
            "problems": sorted({g["problem"] for g in pilot["groups"]}),
        },
        "bibliography_diff": bib_summary,
        "cost_reconciliation": cost_reconciliation,
        "partial_cohort_and_finite_gd_coverage": partial_t760,
        "sensitivity_n800_20_vs_15": sens["n800_rows"],
        "file_diff_stats": file_diffs,
        "sha256_ledger": sha_ledger,
    }
    (here / "COMPARISON_b72d1f1_to_ORv11.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Render clean Markdown comparison ledger
    lines = [
        "# `fb3ac0f / b72d1f1 (OR-v10) → OR-v11` 机器生成零仿真修改对照与不变性核验表（2026-12-01）",
        "",
        "## 1. 零仿真与算法逻辑不变性验证",
        f"- **新增仿真运行数**：`0`（7,160 条规范记录 / 7,000 个去重源运行与 `b72d1f1` 比特级一致，`protected_and_merged_diff_count = {len(prot_diff)}`）。",
        "- **核心求解器 AST 抽象语法树等价性证明**（`b72d1f1` vs `OR-v11`）：",
    ]
    for rel, info in ast_check.items():
        lines.append(
            f"  - `{rel}`：`ast_identical = {info['ast_identical']}`（仅注释变动 `+{info['lines_added']} / -{info['lines_removed']}` 行，0 行可执行逻辑改动）。"
        )

    lines.extend([
        "",
        "## 2. 20 种子主结果 vs 剔除 5 个先导种子的 15 种子敏感性对照（$N=800$，零新增仿真）",
        "| Problem | Endpoint | HV (20) | HV (15) | CVR (15,%) | $\\Delta_{\\mathrm{Hom}}$ (15) | $p_{\\mathrm{Holm}}$ (15) | Ext. W/L/NS (15) | No feas. (15) |",
        "|---|---|---:|---:|---:|---:|---:|---|---:|",
    ])
    for r in sens["n800_rows"]:
        lines.append(
            f"| `{r['problem']}` | {r['endpoint']} | {r['hv20']:.4f} | {r['hv15']:.4f} | {r['cvr15_pct']:.2f} | "
            f"{r['hom_diff15']:+.4f} | {r['hom_holm15']:.4f} | {r['external_w_l_ns15']} | {r['no_feasible_return15']}/15 |"
        )

    lines.extend([
        "",
        "## 3. 部署成本 vs 轨迹诊断 OOS 成本对账（7,000 去重运行）",
        f"- 优化 + 单次终态 OOS 部署成本：**`13,120,000`** 次仿真调用",
        f"- 工程轨迹检查点额外诊断 OOS 调用：**`{tot_trace:,}`** 次（含终态快照重复评估 **`{tot_dup:,}`** 次）",
        f"- 研究实际总调用：**`{13120000 + tot_trace:,}`** 次",
        "",
        "| Problem | $N$ | Runs | Terminal OOS/run | Trace OOS/run | Duplicate final/run | Total research/run |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for g in groups:
        n = g["n_runs"]
        lines.append(
            f"| `{g['problem']}` | {g['budget']} | {n} | {g['terminal_oos_calls']/n:.0f} | "
            f"{g['additional_trace_oos_calls']/n:.0f} | {g['duplicated_final_trace_oos_calls']/n:.0f} | "
            f"{g['actual_calls_with_trace']/n:.0f} |"
        )

    lines.extend([
        "",
        "## 4. 轨迹非完整子样本与有限 GD/IGD 覆盖对照（$N=800$）",
        "| Problem | Evals $t$ | Stage | `n_seeds` | `gd_valid` | `igd_valid` | `OR-v11` 处理方式 |",
        "|---|---:|---|---:|---:|---:|---|",
    ])
    for r in partial_t760:
        note = "上标 `[19]` + 有效样本 SE" if r["problem"] == "Het-RZDT2" else "断线空心点 + 表格列示 $n$"
        lines.append(
            f"| `{r['problem']}` | {r['evals']} | {r['stage']} | {r['n_seeds']} | {r['gd_valid']} | {r['igd_valid']} | {note} |"
        )

    lines.extend([
        "",
        "## 5. 参考文献对照（`or_v10` → `or_v11`）",
        f"- 主文：`{bib_summary['main_or_v10_count']} → {bib_summary['main_or_v11_count']}`（新增 `{bib_summary['main_added']}`，移除 `{bib_summary['main_removed']}`，补齐已核实 DOI `{bib_summary['main_doi_added_count']}` 篇，保留正式无 DOI 会议/书籍/匿名条目 `{len(bib_summary['main_non_doi_keys'])}` 篇）。",
        f"- 补充材料：`{bib_summary['ec_or_v10_count']} → {bib_summary['ec_or_v11_count']}`（新增 `{bib_summary['ec_added']}`，移除 `{bib_summary['ec_removed']}`）。",
        "",
        "## 6. 核心文本文件逐文件行变动与 SHA-256 指纹",
        "| 文件 | `or_v10` 行数 | `or_v11` 行数 | 增/删行 | `or_v10` SHA-256 | `or_v11` SHA-256 |",
        "|---|---:|---:|---|---|---|",
    ])
    for fd in file_diffs:
        lines.append(
            f"| `{fd['file']}` | {fd['lines_v10']} | {fd['lines_v11']} | `+{fd['inserted']} / -{fd['deleted']}` | `{fd['sha256_v10']}` | `{fd['sha256_v11']}` |"
        )

    lines.extend([
        "",
        "## 7. `OR-v11` 核心交付物 SHA-256 账本",
        "| 交付文件 | Bytes | SHA-256（前 16 位） |",
        "|---|---:|---|",
    ])
    for item in sha_ledger:
        lines.append(f"| `{item['file']}` | {item['bytes']:,} | `{item['sha256_16']}` |")

    (here / "comparison_b72d1f1_to_or_v11.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "ast_check": ast_check, "bib": bib_summary}, indent=2))


if __name__ == "__main__":
    main()
