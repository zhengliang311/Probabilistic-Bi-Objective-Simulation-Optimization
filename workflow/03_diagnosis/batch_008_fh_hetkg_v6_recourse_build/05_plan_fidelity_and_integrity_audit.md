# Tier-L Pre-Pilot Plan-Fidelity & Anti-Cheating Audit — `FH-HetKG` v6 (`ef34573`)

## 1. Provenance & Frozen Anchors
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` (`codex/shetmoo-stage3-20261124` / `main`)
- **Build SHA / Source Digest**: `ef34573` (`V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`, `65/65` manifest hashes matched, `56/56` frozen dependencies verified, `0` modifications across all 12 protected directories).
- **Seed Isolation**: Fail-closed `DEV_SEEDS = range(100, 105)` enforced at BOTH public `FHHetKGOptimizer.run(seed)` (before `SeedSequence`) AND `runner_v6.py`. Blind confirmation split **`300..319` remains 100% sealed (0 runs)**.

## 2. Roadmap Alignment (`EXACT` / `MODIFIED_OR_COMPROMISED` / `DROPPED_OR_DEFERRED`)
- **`EXACT`**:
  - Single-Probe Adaptive Integer Portfolio $Q_j(h) = \mathbb{E}_Z \max_{1 \le b \le h}\{g_{jb}(Z) + F_{-j}(h - b)\}$ across openings and repeats with analytic static control variate, fast $O(Jh \log(Jh))$ hull LP dual, conditional branchwise LP certificate on $h-1$, and exact log-domain empty-front continuation (`P0-A`).
  - Symmetric physical-reference `(1, 1)` empty-front entry (ZERO padded-HV rewards!), removing both v5's fresh-only prohibition and opening-preempts-repeat priority.
  - Independently conditioned Gaussian (`gauss_states`) vs joint-tilt (`tilt_state`) competitors with predictable single-law switch $D_t^{T-N}$, coherent full-observation conditional quadratic site (`P1-02`), atomic scratch-commit/rollback, exact `V[0,0,0]` marginal variance for ALL pure Gaussian states, exact log-domain `ndtri_exp` extreme admission margins (`P0-B`), and preserved `P0-02` attenuation.
  - Standard weak log-normal amplitude prior in `fit_kernel()` (matching `SHetKG` `woodbury_reml.py:565`), eliminating `sf = sl = exp(-12)` collapse on noisy 24D `Microgrid-BESS-24`.
  - Shared `fit_kernel` pivot IDs & jitter + projected KKT selective warm restart (`P1-03`), tail-neutral first-visit extended basis lock $L = \min(\lfloor B/3\rfloor, t_0 + 2 m_0)$, response-free Sobol uniform-lattice residual orthogonalization, and exact returned-path Fréchet gap (`P1-06`).
  - Clean 9-arm dev panel (`FH-HetKG`, `FH-HetKG-Commit`, `FH-HetKG-AlwaysTilt`, `FH-HetKG-OptAnchor`, `Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`) = 705 runs in 45 Slurm-lease shards (`slurm_node001..006`) + 510 frozen comparators = 1,215 runs.
- **`MODIFIED_OR_COMPROMISED`**:
  - Residual singleton-nonempty-front subnormal rival (`10^-345` vs `10^-406` at exact `pi == 0.7500000000000000`) downgraded to P2 in `04_triage_decision.md`.
  - Diagnostic `Cut` infeasible-row conditional mismatch (`P1-A`) retained as P1 since `Cut` is outside all 9 dev pilot arms.
- **`DROPPED_OR_DEFERRED`**: None from Round-7 v6 blueprint.

## 3. Verification & Active Mechanism Proof
- **Independent Read-Only Codex Audits**: `02_codex_audit.md` -> `02_codex_audit_verify.md` -> `02_codex_audit_final.md` + `04_triage_decision.md` (`53/53` pytest passed in `23.70 s`, 0 warnings, effective `P0 = 0`).
- **Pre-Pilot Mechanism Activations Verified Locally (`seeds 100..104`)**:
  - `B=800` pooled mean time: **`43.92 s`** (`ED 46.42 s`, `Microgrid 49.50 s`, `Het-RZDT2 35.83 s` — `16.25×` faster than `SHetKG`), `0` inference exceptions.
  - `Microgrid B=800` starvation cured: `s=100` (`fe=36, nel=229, nadm=6`), `s=101` (`fe=460, nel=14, nadm=1`), `s=103` (`fe=36, nel=137, nadm=2`), `0` exceptions.
  - `HD-Spectral-30 B=500` (`seeds 100..104`): **`0.16844`** mean physical `logvar3_rmse` (`5/5` `spectral`, `5/5` `ntrend=3`, `3/5` pure Gaussian auto-switch!).
- **Gate Authorization**: Tier-L CLEAR for **Dev Pilot (`seeds 100..104`, 705 runs via Slurm lease) ONLY**; blind confirmation `300..319` stays 100% locked.
