# Round 16 Neon Triage & Unanimous Stage-A0 Stop-Loss Decision

**Date**: 2026-12-28  
**Batch**: `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build`  
**Reviewed Commit**: `921a37303ddf5a63961ac968d9984d27ef09ace0` (`codex/shetmoo-stage3-20261124`, synced to `main`)  
**Auditors**: Independent `read-only` Codex `gpt-6.3-astra @ ultra` (`02_codex_audit_signoff.md`: `PASS (P0 = 0)`) + ChatGPT Web `6.3 Astra Pro` max (`03_web_diagnosis.md`, `attachments/RPR_HetKG_R16_Verdict.md`: `FREEZE_V8_ENFORCE_A0_VETO_PIVOT_TO_STRUCTURAL_OR`)

---

## 1. Local Verification of `6.3 Astra Pro` Claims & Offline Causal Attribution Test

Per Neon Triage discipline, every mathematical and empirical claim returned by `6.3 Astra Pro` was independently executed and verified against our local repository and frozen HPC snapshots (zero new simulator calls):

1. **`CoverageDP16.py` (`python -B -W error`)**: **VERIFIED PASS** — `2,187` integer archives, `73,629` legal strict-antichain reports, `13,122` single-site deletion queries, **0 disagreements** between the exact $O(m^3)$ Inside-Outside Interval DP for $U_{\mathrm{cov}}$ and brute-force grid integration.
2. **`R16Witness.py` against pinned `s_hetmoo_v3` & `s_hetmoo_v8` (`python -B -W error`)**: **VERIFIED PASS** —
   - Proposition 1 pathwise identity $U_{\mathrm{excl}} = \frac{H_+ - cH}{\beta} + \lambda B_{\ge 2}$ verified across all `729` assignments against frozen `s_hetmoo_v3/fh_chv_kg.py:realized_utility`.
   - Proposition 2 single-site ranking impossibility verified against pinned `s_hetmoo_v8` (`analytic_switch_score`, `solve_robust_pareto_all_deletions`, `K`, `T`): relative coupled regret reaches **`98.74%`** at $r = 10^{-6}$ (and **`87.40%`** in the vanishing-correlation variant at $r = 10^{-4}$, paid loading $10^{-8}$).
   - Unified origin of `0.075` overlap jump / `-0.0375` weak-signal loss under $U_{\mathrm{excl}}$ vs. continuous Lipschitz ramp under $U_{\mathrm{cov}}$ verified.
3. **`R16Evidence.py` hash verification**: All **11/11** dossier SHA-256 prefixes matched locally; the line-22 Windows digest assertion differed solely because `Path.relative_to()` uses `\` on Windows vs `/` on Linux.
4. **Executed `6.3 Astra Pro`'s Exact Prespecified Offline Causal Attribution Test on `Microgrid-BESS-24_s100_frac1.npz` (`spent=227`, `16` fresh independent scrambles × `256` Sobol draws = `4,096` QMC draws, ZERO simulator calls)**:
   - Pre-state baselines verified to `0.00e+00` (`legacy = 0.00353611`, `neutral = 0.00153138`).
   - **Legacy $L_2$ coupled gains**: `site 226 (b=1) = 0.00074464`, `chosen 1755 (b=2) = 0.00036790`, **`Delta_old = +0.00037674`** (95% LCB `+0.00037372`).
   - **Neutralized overlap pricing (`m -> (m-c)/beta`, exact direct triple recurrence)**: `site 226` drops **51.5%** to `0.00036112`, while `chosen 1755` rises to `0.00042587`, yielding **`Delta_neu = -0.00006475`** (**complete rank reversal back to `1755 > 226`!**).
   - **Fraction of `(226 - 1755)` gap removed by neutral pricing**: **`117.19%`** (**95% Fieller LCB = `116.89%` >> `50%` prespecified threshold!**); signed contrast `0.5 * Delta_old - Delta_neu = +0.00025312` (95% LCB **`+0.00025114 > 0`** — **OVERWHELMING PASS**).
   - **Exact pair-forbidding intervention $V - \max(d_{226}, d_{211})$**: **`0.00039721`** = **`53.34%`** of `site 226`'s total coupled gain (`105.4%` of `Delta_old`, identical to cluster-forbidding $V - \max(d_{226}, V(\mathcal{A}\setminus\{210,211\})) = 0.00039721$ to 8 decimals!).
5. **Accepted Corrections from `6.3 Astra Pro`**:
   - **Later-4-state sensitivity**: Omitting `frac = 0.00` (which carries `79.8%–95.3%` of pooled denominator weight with `0` loss) reveals severe later-state coupled regret across ALL 3 problems: **`28.57%` (`ED`), `50.44%` (`MG`), `68.48%` (`RZ`)** (`ED frac 0.50/0.75/0.95 = 61.2%/55.7%/127.4%`; `RZ frac 0.25/0.50/0.75 = 98.6%/100.0%/95.6%`). This decisively kills any argument for waiving the `10.14%` MG veto as a one-state fluke.
   - **Terminology precision**: `corr = 0.9804` is a latent crossing-margin correlation, not a physical Bernoulli feasibility correlation; `p = 0.5414` means currently ineligible, not physically infeasible.
   - **Runtime discipline**: Do not claim a proven `105–125 s` computational floor from uncalibrated contention scaling; report accurately that `< 100 s` on the final `P0 = 0` build remains **unpassed / undemonstrated** (Pass-5 idle `105.46 s` needed `16.38 s` more saving, and `P0 = 0` idle Slurm was not certified).

---

## 2. Final Unanimous Decision (`direction_refuted` + `--strategic-fork`)

- **Disposition**: **ENFORCE STAGE A0 VETO AND FREEZE `s_hetmoo_v8` AT `P0 = 0`.**
  - **Stage A1 (`130` runs)**: **NOT AUTHORIZED (`0 / 130` executed)**. Reject Path 3 waiver completely.
  - **Blind confirmation (`seeds 300..319`)**: **STRICTLY SEALED (`0` runs)**.
  - **Protected directories (`20/20`)**: **UNMODIFIED (`0` diffs)**.
- **Unanimous Strategic Pivot Recommendation (Neon + `6.3 Astra Pro`)**:
  - Present the 1-page post-mortem & 3-option decision brief (`RPR_HetKG_R16_Decision_Brief.md`) to the user, recommending **Option 1 (Structural & Constructive *Operations Research* Paper)** centered on Propositions 1–4 (exact `U_excl` decomposition & redundancy arbitrage, single-site `100%` regret impossibility, unique redundancy-invariant `U_cov` restoring Lipschitz continuity & nonnegative VoI, and both exact all-deletions DP algorithms $O(m^2\log m)$ & $O(m^3)$, anchored by our causally verified `117.19%` MG attribution, RZ sensor counterexample, and frozen 17-cell parent `SHetKG` baseline).
  - Pause cleanly at `--verdict direction_refuted --strategic-fork` until explicit user sign-off.
