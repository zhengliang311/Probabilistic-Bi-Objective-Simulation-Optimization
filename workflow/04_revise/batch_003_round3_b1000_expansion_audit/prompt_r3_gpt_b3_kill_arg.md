You are serving as a hostile Tier-S **Operations Research** (Area of Review: *Simulation*) Senior Referee & Soundness Auditor conducting a **Round-3 Pre-Submission Kill-Argument & Empirical Soundness Gate** on the expanded four-budget ($N \in \{300, 500, 800, 1{,}000\}$) submission.

Attached are three files for independent verification:
1. `paper_full_textonly.txt` — Complete flattened LaTeX source of the Main Manuscript (`main.tex` + all `\input` sections/tables and inline bibliography) and the Electronic Companion (`electronic_companion.tex` + all `\input` appendices/tables).
2. `MERGE_CERTIFICATE_B1000.json` — Raw cluster merge & zero-drift verification ledger covering all 3,700 saved Study 2 reports across $N \in \{300, 500, 800, 1{,}000\}$ (including exact drift checks on all 364 previously published $\{300, 500, 800\}$ cells and all 1,820 stored `u_beta` records).
3. `main.pdf` — Compiled 42-page Main Manuscript PDF (for inspecting Figures 1–5 and rendered tables/layout if needed).

### Scope of This Round-3 Audit
The manuscript now adds a fourth evaluation budget $N = 1{,}000$ across **all** empirical studies (Study 1 full-menu conditional acquisition intervention & single-site coupled loss, Study 2 four-stratum dual-utility contrast audit, Study 3 fixed-archive terminal selectors, and prequential tail-calibration diagnostics) while preserving the theoretical/algorithmic core (Theorems 1–2, Corollaries/Propositions 1–2, Lean 4 mechanization).

Please execute a strict, zero-mercy soundness and adversarial audit covering:

1. **The Single Strongest 200-Word Rejection Paragraph (Hostile Kill-Argument)**:
   Write the sharpest ~200-word rejection argument that a senior *Operations Research* Referee #2 or Area Editor could construct specifically targeting this expanded four-budget manuscript (e.g., theoretical tautology/triviality, assumption loopholes, Study 1 negative-VoI `#6,926 -> #1` or coupled-regret `75.80%`/`96.08%` interpretation risks, Study 2 `4` deterministic `FH-HetKG-Unrep` boundary failures at $N=1{,}000$ on `ED-Staff-24`, zero-crossing stability, Study 3 runtime/wall-clock framing, or scope overclaiming). Then explicitly evaluate whether each attack is **fatal (`P0`)**, **addressable by surgical clarification (`P1`/`P2`)**, or **already neutralized by the manuscript's evidence**.

2. **Cross-Budget Soundness & Internal Consistency Audit ($N \in \{300, 500, 800, 1{,}000\}$)**:
   Use programmatic checks if helpful on `paper_full_textonly.txt` and `MERGE_CERTIFICATE_B1000.json` to verify:
   - Every headline claim in Abstract, Section 1, Section 6, Section 7, and EC.B/EC.D against the LaTeX tables and `MERGE_CERTIFICATE_B1000.json`;
   - Whether any previously resolved issue regressed or any new contradiction, scope leap, sign error, or rounding discrepancy entered with the $N=1{,}000$ expansion;
   - Whether the handling of the 4 `FH-HetKG-Unrep` failures at $N=1{,}000$ (`n=1` vs `n=5` cell denominator, paired contrasts, and narrative caveats) is completely honest and statistically sound;
   - Whether Study 1's $N=1{,}000$ claims (locked-neutral `280.10%` removal, reoptimized $W$ `157.49%`, `act 1308` negative legacy VoI `-46.51e-6` rank `#6,926 -> #1`, single-site `96.08%` / `75.80%` coupled loss) strictly respect the stated finite-archive, fixed-hyperparameter conditional-acquisition assumptions without overgeneralizing.

3. **Theory, Proof, Citation & Blind-Review Hygiene Check**:
   - Verify whether any theoretical statement, proof step, Lean 4 scope claim, or citation attribution has an unclosed gap or overclaim;
   - Verify zero blind-review leaks, zero unpublished precursor references, and zero internal engineering/code-diary artifacts.

### Required Closing Convergence Block
End your report with this exact structured summary:
- `P0` (blocking flaws requiring revision before submission — list each with exact section/table anchor or state `NONE`):
- `P1` (important non-blocking improvements — list each or state `NONE`):
- `P2` (minor polish — list each or state `NONE`):
- `new_direction_proposed`: `yes` or `no`
- `disagreement_status`: `aligned`, `minor`, or `ping_pong`
- `goal_achieved`: `yes` or `no`
- `verdict`: one of `ready_to_submit` | `minor_revision` | `major_revision` | `strategic_fork`

Please write your entire report in crisp English.
