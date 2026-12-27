# Neon Triage Decision — Round 1 Post-Build Audit (`batch_001_fh_hetkg_lean_core`)

- **Audited Commit**: `b476b95`
- **Auditor**: Independent `read-only` Codex `gpt-6.3-astra @ ultra` (`02_codex_audit.md`)
- **Zero-Cheating / Leakage Check**: **PASS** (zero solver leakage, zero edits to protected benchmarks/simulators/baselines/`v2`, exact `100..104` dev split, strict `slurm_node001..006` restriction).

## Issue-by-Issue Neon Disposition

| ID | Summary | Disposition | Rationale & Action |
| :--- | :--- | :--- | :--- |
| **P0-1** | Frozen LOO diagonal approximation leaves non-zero exact penalized REML gradient (`0.154`) | **ACCEPT -> FIX (P0)** | Upgrading `laplace_variance` to optimize the **exact penalized joint REML objective** using exact REML gradients and exact PSD expected REML Fisher information $I_{ij}=\frac12(n_i-1)\delta_{ij}+\frac12\lambda_i\lambda_j P_{ij}^2$ closes the gap between Theorem 1 and code cleanly with minimal runtime cost. |
| **P0-2** | Basis selection compared raw `ell_reml` omitting latent-variance prior/Laplace determinant | **ACCEPT -> FIX (P0)** | Compare the exact unified joint Laplace marginal evidence across `box` vs `spectral` (keeping `d >= 8` domain guard documented in `ROADMAP.md`). |
| **P0-3** | `min(demand, budget // 4)` cap vs un-capped formula in `ROADMAP.md` | **DOWNGRADE -> P2 (Spec Sync)** | The $\gamma_{\max} = 0.25$ anti-starvation ceiling is an intentional safeguard so noisy operational fronts at $N=300$ never lock out exploration prematurely. Documented explicitly in `workflow/ROADMAP.md`. |
| **P0-4** | Exploration used Boolean `capped` instead of actual remaining horizon $H = B - t$ | **ACCEPT -> FIX (P0)** | Genuine horizon-consistency bug (reverses action at $H=1$ when `demand=0`). Pass actual `remaining` horizon $H$ into `_best_exploration`, evaluating `projected_rho(..., b=min(b_max, H), observed=False)` whenever $H \le b_{\max}$ and exact limit `None` when $H > b_{\max}$. |
| **P0-5** | Binding certification (`remaining <= demand`) still allowed exploration to override replication | **ACCEPT -> FIX (P0)** | Critical bug directly weakening Theorem 3 deferral on `ED-Staff-24` and `Microgrid-BESS-24`. When `remaining <= demand` and `rep[best] > 0`, directly select `X[best]` without letting an uncertified new point override certification. |
| **P0-6** | Non-empty safest-design fallback `q.argmax()` scored when `n_admitted == 0` | **RECONCILE -> SPEC + DIAGNOSTIC** | All 5 untouched external comparators and parent `SHetKG` always return a non-empty safest-design fallback when zero designs pass their internal threshold. Removing it for `FH-HetKG` alone would break symmetric cross-method evaluation. Resolution: preserve symmetric fallback for primary comparative metrics AND log strict `u_beta_certified` (zero when `n_admitted == 0`) in `runner_v3.py`, documented in `ROADMAP.md`. |
| **P0-7** | `analyze_dev_on_hpc.py` did not require `.done.json` completion receipts | **ACCEPT -> FIX (P0)** | Genuine certification-integrity gap. Require every expected `shard_*.done.json` with matching `start`, `end`, and `completed == total == end - start` before setting `complete=True`. |

## Next Action
Dispatch `neon_astra_p0_fix_prompt.md` to Codex `gpt-6.3-astra @ ultra` (`workspace-write`) to fix `P0-1, P0-2, P0-4, P0-5, P0-7` + `P0-6` diagnostic logging, re-verify pytest & 800-eval runtime (`< 200 s`), re-pack `source_bundle_fh_hetkg_dev.tar.gz`, commit & push, and run a clean `read-only` confirmation pass (`P0 == 0`) before launching the Slurm-lease canary & Stage-2 dev pilot (`100..104`).
