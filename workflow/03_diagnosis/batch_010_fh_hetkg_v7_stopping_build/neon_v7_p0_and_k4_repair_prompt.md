# Neon Surgical Harness Repair Contract (Cycle 1) — Fix 4 Independent Audit P0s (`P0-A/B/C/D`), `P1-B/C`, and `K=4` Observation Partition (`s_hetmoo_v7/`)

Read `workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/02_codex_audit.md` in full before editing. An independent read-only audit found 4 blocking P0s (`P0-A`, `P0-B`, `P0-C`, `P0-D`) and 2 fixable P1s (`P1-B`, `P1-C`), and our local 6-problem `B=300` sanity probe revealed a severe over-replication bottleneck in `K=3` partitioning (`allocation_v7.py:797`: collapsing `y_3 <= tau` to a single binary bit whenever `use_obj=True`, causing `nrep=206` on `HD-Skewed-20` and `nrep=240` on `Het-RZDT2`).

## 1. Hard File Whitelist (ZERO Exceptions)
- **EDIT ONLY** existing files inside:
  - `s_hetmoo_2026/s_hetmoo_v7/` (`surrogate_v7.py`, `allocation_v7.py`, `optimizer_v7.py`, `runner_v7.py`, `test_fh_hetkg_v7.py`)
  - `s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/` (`analyze_v7_dev_on_hpc.py` and if needed `build_v7_dev_pilot.py`)
- **ZERO MODIFICATIONS** to ALL 14 protected directories.
- Reply strictly in English.

---

## 2. Exact Required Fixes

### Fix 1 — Upgrade Common Finite Experiment to `K = 4` Joint Partition + Close `P0-A` (Bit-for-Bit Planning/Execution Match!)
1. **Why `K = 3` failed empirically**: When `use_obj == True`, `cb = [event, safe, safe]` discarded continuous `y_3` magnitude completely, giving fresh openings only binary `1{y_3 <= tau}` (~`1.08x` Bayes factor) and forcing 6–8 wasted repeats on clearly feasible sites (`bins=[1,1,1,1,1,1,1]` on `HD-Skewed-20` & `Het-RZDT2`).
2. **Clean Exact `K = 4` Partition (`S = comb(h + 4, 4) = 495` states at `h = 8`)**:
   - Update `COUNT_GRIDS` to $K = 4$ (`counts = [(i, j, k, t-i-j-k) ...]`, `CHILD` shape `(S, 4)`), and update Path A stopping (`stopping_values`), Path B (`conditional_curves`, `_branches`, `4^r` branches), `optimizer_v7.py`, and `runner_v7.py` (`z in (0, 1, 2, 3)`) cleanly.
   - Define the **frozen 4-outcome partition** per job BEFORE draw 1:
     - **Case 1 (`use_obj == True` — uncertain stochastic objectives with positive improvement split)**:
       - Bin 0: `y_3 > tau` (Exceedance)
       - Bin 1: `m_safe < y_3 <= tau` (Marginal safe — near threshold)
       - Bin 2: `y_3 <= m_safe` AND `improve_exec(y_1, y_2) > split_obj` (Deep safe AND good objective)
       - Bin 3: `y_3 <= m_safe` AND `improve_exec(y_1, y_2) <= split_obj` (Deep safe AND poor objective)
       - Notice exact product structure given latent atoms: constraint log-bins = `[log_event, log_safe + right, log_safe + left, log_safe + left]`, objective log-bins = `[0, 0, log_good_obj, log_poor_obj]`! So **BOTH** continuous `y_3` safe-median resolution AND objective improvement learning stay active simultaneously on every uncertain opening!
     - **Case 2 (`use_obj == False` — deterministic objective / zero variance / degenerate split)**:
       - Bin 0: `y_3 > tau` (Exceedance)
       - Bins 1, 2, 3: Safe half `y_3 <= tau` split at conditional safe terciles `(q_{1/3}, q_{2/3})`:
         - Bin 1: `q_{2/3} < y_3 <= tau`
         - Bin 2: `q_{1/3} < y_3 <= q_{2/3}`
         - Bin 3: `y_3 <= q_{1/3}`
       - This preserves 3-level safe constraint resolution (capturing BOTH location AND far-left variance-inflation scale news!).
     - **Case 3 (Rare-entry refinement `_refine` when coarse bins produce zero admission utility)**:
       - Bin 0: `y_3 > tau`
       - Bin 1: `threshold < y_3 <= tau` (if `threshold < tau`, else impossible `-inf`)
       - Bin 2: `y_3 <= threshold` AND `y[:2] / ref < corner` (admissible entry hit)
       - Bin 3: `y_3 <= threshold` AND NOT (`y[:2] / ref < corner`)
   - **Close Audit `P0-A` Completely**:
     - During planning (`_objective_split`), compute objective improvement for every job `i` using the **EXACT same explicitly deleted front** `outside_i = np.delete(front, pos[i], axis=0) if pos[i] >= 0 else front` AND convert quadrature objective nodes through the **EXACT same raw-unit round-trip `(raw_y / ref)` and `>` cutoff** used by `PartitionSpec.bin(y)`!
     - Guarantee **0.0** discrepancy (within `1e-15`) between planned bin probabilities `P_{j,k}(0)` and replaying the quadrature nodes through `PartitionSpec.bin(y)` across ALL 3 partition kinds (`objective`, `constraint`, `entry`), including the `P0-A` singleton incumbent witness (`f=(0.7,0.7), ref=(1.2,1.5)`) AND actual `Het-RZDT2` selected jobs!
   - **Performance**: Vectorize `K = 4` (`495` states) cleanly (note `_posterior` and `stopping_values` are pure matrix ops; for `two_site_plan` `r=2` has `16` branches per pair — keep pool size clean so BOTH Path A and Path B stay **strictly `< 100 s`** pooled at `B=800`, targeting `<= 70 s`!).

### Fix 2 — Close Audit `P0-B` (Exact Tilted & Correlated Gaussian Admission Integration `< 1e-6`, ZERO `.75` Crossings!)
- Fix `_admission` in `surrogate_v7.py` so ALL of the following match independent nested `scipy.integrate.quad` to **`< 1e-6`** (and ZERO `.75` crossings!):
  1. **Pure Gaussian ($\lambda = 0$)**:
     - For `|rho| > 0.85` (including `rho = +/-0.95` and rank-deficient `rho = -1`!), use higher-order quadrature (e.g., 64-node GH) OR exact closed-form 1D integration when `sh == 0` / `s == 0` (`|rho| == 1` reduces the joint `(mu, h)` to a 1D curve `(m + sm*t, h + sign*sh*t)` — solve the exact monotone root(s) in `t` analytically/bisection so `|rho| == 1` is exact to `1e-12`!). Also improve rare-tail log accuracy (`mu=4, v=0.01, vh=0.5` matching scaled `quad` within `0.05` log units!).
  2. **Full Tilt ($\lambda = 1$)**:
     - **Exploit the exact analytical Gaussian reduction!** Conditional on $(h, \kappa)$, $g = z_\alpha + a + r(\frac{\mu - \tau}{\sigma(h)} - z_\alpha) \le z_\alpha \iff a + \frac{r}{\sigma(h)}\mu \le r(\frac{\tau}{\sigma(h)} + z_\alpha)$. Since $(\mu, a) \mid (h, \kappa)$ is bivariate Gaussian, $L = a + \frac{r}{\sigma(h)}\mu \mid (h, \kappa)$ is **EXACT univariate Gaussian**! Integrate $(\mu, a)$ **EXACTLY IN CLOSED FORM** via `log_ndtr`, leaving ONLY a **2D integral over $(h, \kappa)$**! Use 16-node GH in $h$ and 12-node GH in $\kappa$ (192 nodes, fully vectorized — fast!) — and if any row is within `[0.65, 0.85]` or fails convergence check between coarse/fine order, refine automatically with 24×16 GH so accuracy is `< 1e-8`!
  3. **Intermediate Tilt ($0 < \lambda < 1$)**:
     - Conditional on $(h, \kappa)$ and $\mu$ (i.e. $z = (\mu - \tau)/\sigma(h)$), $p_\lambda = (1-\lambda)\Phi(z) + \lambda\Phi(z_\alpha + a + r(z - z_\alpha)) \le \alpha$ is **strictly monotone in $a$** with exact closed-form boundary:
       $$a_{\max}(\mu, h, \kappa) = \Phi^{-1}\!\left(\frac{\alpha - (1-\lambda)\Phi(z)}{\lambda}\right) - z_\alpha - r(z - z_\alpha)$$
       (exact `0` when $\frac{\alpha - (1-\lambda)\Phi(z)}{\lambda} \le 0$, exact `1` when $\ge 1$). Integrate $a \mid (\mu, h, \kappa)$ **EXACTLY IN CLOSED FORM** via `log_ndtr` (handling `var(a | mu, h, kappa) == 0` via `conditional_boundary`), over a vectorized `(h, kappa, mu)` quadrature grid (`9 x 7 x 14` baseline, automatically refining near `0.65..0.85` to `12 x 10 x 20` if coarse/fine differ by `> 1e-4`)!
  4. **Mandatory Regression Tests for `P0-B`** (ALL exact tolerances `< 1e-5` and exact eligibility match!):
     - `(-1.8, h=a=k=tau=0, lam=1, V=diag(0.01,0.01,0.25,0.04))` -> **`0.61969969`** (NOT `0.7540`!)
     - The actual fitted `AlwaysTilt` Het-RZDT2 state from `02_codex_audit.md` (`mu=-4.23062333, h=1.19656312, a=0.48236091, k=-0.46793455, tau=0.6521308740`) -> **`0.74072856 < 0.75`** (NOT `0.7517`!)
     - All 6 additional adversarial cases from `02_codex_audit.md`: uncertain offset `lam=0.5` (`0.695995`), `lam=1` (`0.619604`), correlated offset-location `lam=1` (`0.702749`), Gaussian `rho=0.95` (`0.628447`), `rho=-0.95` (`0.813722`), rank-deficient Gaussian `rho=-1` (`0.836499`), PLUS original `v7_proj` & `Site_Checks` witnesses!

### Fix 3 — Close Audit `P0-C` (Strict Interrupted-Episode & Budget Reconciliation in `runner_v7.py` & `analyze_v7_dev_on_hpc.py`)
- In `validate_accounting` / `validate_v7_record` (`runner_v7.py`) and `_validate_row` (`analyze_v7_dev_on_hpc.py`):
  - For `mode == "two_site"`:
    - If `not interrupted`: `len(suffix) == p` and `p + sum(suffix) == b`.
    - If `interrupted` AND `b <= p`: `suffix == []` (interrupted during probe phase before continuation resolved!).
    - If `interrupted` AND `b > p`: `len(suffix) == p`, `all(0 <= k < h for k in suffix)`, and `b <= p + sum(suffix) <= r` (interrupted mid-suffix; impossible empty/short suffix rejected!).
  - Validate ALL budget/count conservation invariants strictly:
    - `0 <= n_replications <= budget`, `1 <= n_unique_designs <= budget`, `n_replications + n_unique_designs == budget`
    - `0 <= n_audit_repeats <= n_audits`
    - `0 <= n_seq_rep <= budget - n_init` and exact identity `n_seq_rep == n_replications - (n_init - n_init_unique)` (store `n_init_unique` in `extra` or verify `n_seq_rep == (budget - n_init) - n_seq_explore` AND `n_seq_explore == n_unique_designs - n_init_unique`!)
    - `total_physical_evals == budget + (row["oos_evals"] if ops else 0)` (with `oos_evals >= 0`).
  - Add direct adversarial mutation tests verifying every single mutation from `02_codex_audit.md` §P0-C is **REJECTED**!

### Fix 4 — Close Audit `P0-D` (Reject `np.timedelta64` in Seed Guard)
- In BOTH `optimizer_v7.py` and `runner_v7.py`:
  ```python
  def check_seed(seed):
      ok = ((type(seed) is int) or (isinstance(seed, int) and not isinstance(seed, bool))
            or (isinstance(seed, np.integer) and seed.dtype.kind in ("i", "u")))
      if not ok or int(seed) not in DEV_SEEDS:
          raise ValueError("Only development seeds 100 through 104 are allowed")
  ```
- Test explicitly that `np.timedelta64(100, "ns")` is REJECTED at `FHHetKGOptimizer.run`, `run_single_experiment`, and `shard_binding`!

### Fix 5 — Close Audit `P1-B` & `P1-C`
- **`P1-B` (Guaranteed Positive Schur Remainder `1 - v * I_{\mu\mu} > 0` in `marginal_fisher`)**:
  - In `marginal_fisher`, for any $\lambda > 0$ (and steep tilts), note that by Louis's exact missing-information identity for $Y \mid \ell$ with $\ell \sim \mathcal{N}(m, v)$, $I_{\mu\mu} = \frac{1}{v} - \frac{1}{v^2}\mathbb{E}_Y[\mathrm{Var}(\ell \mid Y)] < \frac{1}{v}$ strictly! Compute `info[0, 0]` cleanly (or refine quadrature / verify `info[0, 0] < 1/v` via exact missing-information variance $\mathrm{Var}(\ell \mid Y)$ from the same inner GH weights!) so `remain = 1 - v * info[0, 0]` is **strictly positive by construction** even on `(-2, 4, -13, -1, 4)` and `(-1, 1, -11, -1, -2)`!
- **`P1-C` (Degenerate Tilted Constraint Atoms in `allocation_v7.py`)**:
  - In `constraint_atoms`, do NOT invoke scale truncation (`sh = sqrt(V[:,1,1])`) when `vh == 0` (e.g. `V = diag(0, 0, 0.05, 0.04)`). When location AND scale variances are zero (`s == 0` and `sh == 0`) while tilt parameters `(a, kappa)` vary, classify each atom's actual feasibility label directly from its true event probability `log_event <= np.log(alpha)` (and stratify over `(a, kappa)` cleanly so no atom has a mismatched feasibility label!). Add the exact `P1-C` witness test!

---

## 3. Mandatory Verification Before Returning
Run and report EXACT outputs:
1. `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` — ALL existing + ALL new regression tests (`P0-A`, `P0-B` including fitted state + 6 adversarial cases, `P0-C` mutations, `P0-D` `timedelta64`, `P1-B` steep tilts, `P1-C` degenerate atoms, `K=4` 495-state stopping vs exhaustive tree & Path B exhaustive branches) MUST pass with **0 warnings**!
2. Run the exact 6-problem `B=300 s=100` sanity check (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2`, `HD-Spectral-30`, `HD-Skewed-20`, `Homo-Null-20`) for BOTH `FH-HetKG` and `FH-HetKG-TwoSite`, printing `HV` (`oos_hv_strict` / `hv_ratio`), `CVR` (`oos_cvr_strict` / `cvr`), `U_beta`, `n_seq_rep`, `n_unique`, `fe`, `lam`, `det`, `rmse`, and `wall` — confirm `HD-Skewed-20` & `Het-RZDT2` over-replication is RESOLVED!
3. Run the `B=800 s=100` pooled timing check (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2`, single-threaded BLAS) for BOTH `FH-HetKG` and `FH-HetKG-TwoSite` — confirm pooled `B=800` wall time stays **STRICTLY `< 100 s`**!
4. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_ident_pilot.py` and `build_v7_dev_pilot.py` and confirm `git diff --name-only HEAD -- <14 protected dirs>` is empty!
