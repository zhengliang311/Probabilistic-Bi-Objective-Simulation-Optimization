# Pass 3 audit

## Overall verdict: **FAIL — clean sign-off incomplete**

The checks completed found no manuscript or companion defect that I could classify as P0. However, I could not confirm that all 11 prior P0s remain resolved: their issue definitions and acceptance criteria are not in the permitted file set. I’m not treating that missing audit evidence as a manuscript defect, but it prevents a clean sign-off.

## Verification summary

| Check | Result |
|---|---|
| First-discount rational verifier | **PASS** — exit 0; exact arithmetic for \(k=2\ldots8\) and MG reconciliation passed. |
| Generated tables | **PASS** — all 8 fragments matched the generator’s in-memory output byte-for-byte; no absolute paths or `\texttt{}` found. |
| Citations | **PASS** — 51 citation keys and 51 bibliography items; 0 undefined and 0 uncited. The requested citation keys/removal were present as specified. |
| Cross-references | **PASS** — 159 references resolved after checking literal `ec:` labels and Main-to-EC references, including `ec:alg:cht_l2`. |
| Anonymization and hygiene | **PASS** — no searched local paths, personal emails, GitHub usernames, precursor names, or listed workflow tags; no author/email commands found. |
| Symbols, equations, and acronyms | **PASS, with scope limit** — the specified notation appears in the TeX, and first-use expansions were present on review. The permitted files do not provide the prior P0 acceptance list needed to independently confirm all historical criteria. |
| Protected-directory Git state | **PASS** — both requested Git commands returned no modified or untracked paths. The new paper directory was excluded. |
| Prior P0-1 through P0-11 closure | **UNVERIFIED** — their definitions and acceptance criteria were unavailable in the permitted files. |

## Findings

- **P0:** None identified in the checks performed.
- **P1:** Prior P0 closure cannot be independently confirmed without the P0 issue definitions and acceptance criteria.
- **P2:** None identified.

## Exact verification command log

```text
python -B -W error s_hetmoo_2026/paper/or_option1_structural_20261228/scripts/verify_first_discount_rational.py
```

The table check loaded `generate_figures_and_tables.py`, captured the eight table writes in memory, compared their UTF-8 bytes to the eight permitted `.tex` fragments, and scanned those fragments for absolute paths and `\texttt{}`. No table files were written by that check.

The TeX check read only the 14 named TeX files and checked citation keys, bibliography coverage, labels and references, requested citation terms/removal, anonymization patterns, and the listed notation and acronym items.

```text
git diff --name-only HEAD -- s_hetmoo_2026/s_hetmoo_cov s_hetmoo_2026/paper/review_revision_30f27f0_20261201 benchmarks engineering_cases baselines phase0_tan_errata data s_hetmoo_2026/s_hetmoo_v2 s_hetmoo_2026/s_hetmoo_v3 s_hetmoo_2026/s_hetmoo_v4 s_hetmoo_2026/s_hetmoo_v5 s_hetmoo_2026/s_hetmoo_v6 s_hetmoo_2026/s_hetmoo_v7 s_hetmoo_2026/s_hetmoo_v8
git status --short -- s_hetmoo_2026/s_hetmoo_cov s_hetmoo_2026/paper/review_revision_30f27f0_20261201
```