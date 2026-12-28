# Pass 2 audit report

## Overall Verdict: **FAIL (P0 > 0)**

**Audit protocol failure:** I accidentally read content under the prohibited `blueprint/` directory during a recursive search. I stopped using that material, but the audit no longer qualifies as the requested zero-context, permitted-evidence-only audit. I also cannot confirm the requested clean-diff condition: Git reports the manuscript directory as untracked, and the repository has unrelated status noise. No files were edited.

## Checklist

| Item | Result | Evidence / limitation |
|---|---|---|
| P0-1 Integration domains | **Pass** | Main text permits negative coordinates; the EC lifting uses \((-\infty,1]^2\), and its positive-part argument covers negative densities. |
| P0-2–3 Numerical tolerances | **Pass** | Ledger values agree with EC: \(3.33\times10^{-16}\), \(4.44\times10^{-16}\), and clone error \(0.0\). |
| P0-4 Table D.1 | **Pass** | In-memory regeneration matched all eight table fragments byte for byte. D.1 shows 765 + 771 + 765 = 2,301 fits and 0 nonconvergences. |
| P0-5 \(n_{\mathrm{eval}}\) | **Pass** | The stated 227 calls equal \(36+0.25(800-36)\); the reported \(25\%\) post-initialization fraction is consistent. |
| P0-6 Problem counts | **Pass** | The manuscript distinguishes 2 operational + 5 synthetic among 2,899 saved reports, and 10 synthetic in the 8,020-record inventory; \(2,899+5,120+1=8,020\). |
| P0-7 MG legacy values | **Pass** | Rational verification passed and reported reconciliation of 10.20%, 50.79%, 89.87%, and the legacy rank-1 action. |
| P0-8 Empty pivot / abstention | **Pass** | Algorithm 1 guards an empty pivot set, leaves the initialized value and pivot at zero, and the EC proof explicitly handles \(S^*=\emptyset\). |
| P0-9 Verification scope | **Partial** | EC’s stated counts and quadrature wording align with the inspected sources; the requested citation and scope audit was not fully established. |
| P0-10 NP-hardness | **Pass** | Sec. 7 attributes 3D cardinality-constrained anchored-box subset selection hardness to Bringmann et al. (2018). |
| P0-11 Residual disclosure | **Pass** | Sec. 6.5 states 2,024 reports under the threshold and discloses the \(-1.27\times10^{-11}\) extreme-\(\beta\) residual. |
| Citation fixes / cross-references | **Unverified** | The attempted static parser had an invalid regex and returned no meaningful counts. I cannot certify zero uncited references, undefined citations, or undefined cross-references. |
| Symbol / acronym / equation / repro hygiene | **Partial / fail** | Several requested symbol distinctions and algorithm details were inspected, but the full checklist was not completed. Git reports `?? s_hetmoo_2026/paper/or_option1_structural_20261228/`, so I cannot confirm zero modified files in the protected directories. Blind-anonymization and repeated-display checks are not certified. |

## Remaining findings

- **P0 — Audit validity:** prohibited blueprint content was read accidentally; this audit cannot support a clean PASS.
- **P1 — Diff verification unavailable:** the manuscript directory is untracked in Git, and the broader repository status is noisy. The requested zero-modification confirmation is not established.
- **P1 — Citation and cross-reference totals unverified:** the static check failed; no claim of zero undefined or uncited entries is made.

## Verification command log

```text
python -B -W error s_hetmoo_2026/paper/or_option1_structural_20261228/scripts/verify_first_discount_rational.py
PASS: exact first-discount arithmetic for k=2..8; MG reconciliation (10.20%, 50.79%, 89.87%, #1 actions).
exit 0
```

```text
In-memory table regeneration using generate_figures_and_tables.py functions:
tab3_mg_intervention.tex       MATCH
tab4_dual_utility_prod.tex     MATCH
tab5_terminal_selectors.tex    MATCH
ec_tab_prod_full.tex           MATCH
ec_tab_selectors_full.tex      MATCH
ec_tab_contrasts.tex           MATCH
ec_tab_scaling.tex             MATCH
ec_tab_prequential.tex         MATCH
```

```text
git status --short -- s_hetmoo_2026/paper/or_option1_structural_20261228 s_hetmoo_2026/paper/review_revision_30f27f0_20261201 s_hetmoo_2026/s_hetmoo_cov
?? s_hetmoo_2026/paper/or_option1_structural_20261228/
```

The report is returned here; no report file was written in the repository.

