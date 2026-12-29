# Neon Surgical Harness Prompt — Round 24 Experiment B: Frozen Elementary-Cell Ownership Weights in `Plan` & One-Factor Allocation Ablation

## Objective
Execute the exact zero-lease **Elementary-Cell Ownership Risk Weights & One-Factor Allocation Ablation** prescribed by `workflow/03_diagnosis/batch_023_scap_hetkg_r3_gate_a_slurm_falsification/attachments/SCAP_R3_1_Review.md` §4 on all 6 Gate A development cells (`seeds 100..104`), isolating the exact causal effect of each allocation mechanism on `HD-Nonlin-20 B=500`, `HD-Spectral-30 B=500`, `Het-RZDT2 B=300`, `Homo-Null-20 B=800`, `ED-Staff-24 B=300`, and `Microgrid-BESS-24 B=800` (including `Full - NoCrossSiteVar` causal gain and constraint-channel split counts).

## Strict File Whitelist & Hard Constraints
- **ONLY create/edit files inside**:
  `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation/`
  (specifically `run_exp_b.py`, `exp_b_results.json`, `exp_b_report.md`).
- **ZERO edits** to `s_hetmoo_2026/s_hetmoo_scap/` or ANY other repository directory (all 24 protected directories + `s_hetmoo_scap/` must remain `git diff = 0`!). Implement ALL experimental overrides strictly via clean in-memory monkey-patching inside `run_exp_b.py`.
- **Dev seeds `100..104` ONLY**. NEVER touch confirmation seeds `300..319`.
- **ZERO cheating**: NEVER branch on problem name, NEVER hardcode pair quotas, NEVER relax the `0.75` decision threshold, NEVER touch `NoCrossSiteVar` isolation.
- Set `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`. You may use `ProcessPoolExecutor(max_workers=5)` across independent seed/cell runs so the full experiment finishes quickly (~5–8 min).

## Exact Mathematical Specification of Elementary-Cell Ownership Weights
In `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py` lines 75–76, `Plan.__init__` currently uses duplicated full-rectangle areas:
```python
area = (1-f).clip(0).prod(axis=1)
self.w = np.divide(area*np.exp(-.5*z*z), sd, out=np.zeros_like(sd), where=sd>0)
```
Because up to 63 slate sites cluster near the Pareto front, summing `(1-f1)*(1-f2)` over near-duplicate frontier rectangles inflates `w @ sqrt(v)` by 10x–40x relative to the single-union discovery area `mass` (`<= 1.0`).

Implement an exact, fast, vectorized 2D **elementary-cell ownership area** helper `ownership_area(f, p, mask)` (`<= 18` lines of NumPy):
1. Clip coordinates to `[0, 1]`: `x, y = np.minimum(f, 1.0).T`.
2. Build sorted unique grid lines `ux = np.unique(np.r_[x[x < 1.0], 1.0])`, `uy = np.unique(np.r_[y[y < 1.0], 1.0])` (at most `m <= 63` segments per axis -> `<= 63x63` cells). Cell widths `dx = np.diff(ux)`, `dy = np.diff(uy)`, cell areas `A = np.outer(dx, dy)`.
3. For each active site `k` (`mask[k] == True` and `x[k] < 1.0` and `y[k] < 1.0`), its rectangle covers grid cells with `ux[:-1] >= x[k]` and `uy[:-1] >= y[k]`.
4. For each elementary cell `(a, b)` covered by at least one active site, let `p_max(a, b)` be the maximum feasibility probability `p[k]` among active sites covering `(a, b)`. Assign cell area `A[a, b]` **equally** across all covering active sites attaining `p[k] >= p_max(a, b) - 1e-12` (deterministic tie split).
5. Because `area` (and `self.w`) is computed and **frozen inside `Plan.__init__`** before planning begins, `Plan.value(actions)` remains convex in continuous relaxations and `Plan.gradient(actions)` remains exact with `conv_gap >= 0` (Proposition 1 preserved!).

Test **THREE clean ownership variants** of `area` in `Plan.__init__`:
- **`O1_paid_only`**: Ownership over `paid` sites (`mask = paid`); unpaid sites get `area[~paid] = 0.0` (since unpaid sites already enter `Plan` through exact union `discovery()`).
- **`O2_all_slate`**: Ownership over ALL slate sites (`mask = np.ones(m, bool)`), so `sum(area) = Area(union of all slate R_i) <= 1.0`.
- **`O3_paid_plus_unpaid_delta`**: Paid sites get `ownership_area(f, p, paid)`; unpaid sites get `ownership_area(f, p, all)[~paid]` OR their uncovered incremental area `added_hv(f[~paid], f[paid])` (wait: test `O3_paid_plus_unpaid_own` = paid sites from `ownership_area(f, p, paid)` and unpaid sites from `added_hv` relative to paid front, clipped so total remains bounded and duplication-invariant when unpaid duplicates share ties — or simply compare `O1_paid_only` vs `O2_all_slate` vs `O3_paid_front_p_gt_0` where ownership uses `p` with `O1` vs `O2` plus `O4_scaled_4` checking whether the theoretical `1/beta = 4` factor in Theorem 3's $\frac{1}{4\beta} \sum A_i e^{-z_i^2/2} \sqrt{v_i}$ matters! Note: in current `Plan.__init__`, `w` drops the constant `1/(sqrt(2*pi))` vs `1/(4*beta)` because `1/(4*0.25) = 1.0`! Check the exact constant: under $U_{\mathrm{cov}}$ with $\beta = 0.25$, $\frac{\partial W}{\partial p_i} = \frac{1}{\beta} A_i^{\mathrm{own}} = 4 A_i^{\mathrm{own}}$, and the Gaussian normal density is $\phi(z) = \frac{1}{\sqrt{2\pi}} e^{-z^2/2} \approx 0.3989 e^{-z^2/2}$, so the EXACT theoretical risk coefficient matching unit-scale `discovery()` (whose coefficient is `1.0` per unit area!) is:
  $$\frac{1}{\beta} \phi(z_i) \frac{A_i^{\mathrm{own}}}{\sigma_i} = \frac{1}{0.25 \sqrt{2\pi}} A_i^{\mathrm{own}} e^{-z_i^2/2} / \sigma_i \approx 1.5958 \cdot \frac{A_i^{\mathrm{own}} e^{-z_i^2/2}}{\sigma_i}$$
  — OR with the Theorem 3 $\frac{1}{4\beta} = 1.0$ scaling (`area * exp(-0.5*z^2) / sd`, identical formula to line 76 except `area` is `ownership_area` instead of duplicated `(1-f1)*(1-f2)`!). Test BOTH `scale = 1.0` (`O1`, `O2`) AND `scale = 1/(beta*sqrt(2*pi))` (`O1_exact`, `O2_exact`, exact theoretical Danskin derivative matching `discovery`!).

## Exact Experiments Required

### Part 1 — Unit & Matched-State Verification (Zero Simulation Cost)
1. **Exact Duplication-Invariance & Tie-Split Test**: Verify on synthetic 2D slates (including exact ties, equal prediction rows, dominated points, empty paid sets, and duplicating a frontier rectangle 1x, 5x, 20x) that:
   - `sum(ownership_area) == exact union area` within `1e-12`,
   - Duplicating a frontier site splits its ownership weight `1/k` and keeps `w @ sqrt(v)` strictly invariant (`diff < 1e-12`),
   - `Plan.value`, `Plan.gradient`, and `Plan.greedy` preserve `conv_gap >= -1e-10`.
2. **Matched-State Decision Audit (`SCAP_R3_1_Review.md` §4)**: Capture 15 matched decision states (steps `t in {60, 150, 250, 350, 450}` on seed `100` of `HD-Nonlin-20 B=500`, `HD-Spectral-30 B=500`, `Het-RZDT2 B=300`) from pinned R3 Immediate. At each matched state, compare Old Duplicated `area` vs `O1_paid_only` vs `O2_all_slate` vs `O1_exact`:
   - Ratio `sum(old_area) / sum(ownership_area)` (duplication inflation factor!),
   - Best pair vs best 2 singles, separate mean / log-variance / discovery terms,
   - Sensitivity of the chosen action when duplicating the top frontier site 5x!

### Part 2 — Strict One-Factor-at-a-Time Ablation (`seeds 100..104`)
Starting from exact pinned **`042b1ef` (`R3 Immediate`)**, test **ONE factor at a time** on the 3 key allocation cells (`HD-Nonlin-20 B=500` Full + NoCross, `HD-Spectral-30 B=500` Full + NoCross, `Het-RZDT2 B=300` Full):
- **`Base`**: Pinned `042b1ef` R3 Immediate (verify match vs `gate_a_r3_imm_summary.json` within `1e-8`),
- **`+F1_PaidSlate`**: ONLY `p * added_hv` paid slate ranking (`SCAP_R3_1.patch` lines 211–213),
- **`+F2_PairVs2Singles`**: ONLY equal-cost pair-vs-2-singles KG (`SCAP_R3_1.patch` lines 122–165),
- **`+F3_O1_PaidOwn`**: ONLY `O1_paid_only` (`scale=1.0`) ownership weights in `Plan.__init__`,
- **`+F3_O2_AllOwn`**: ONLY `O2_all_slate` (`scale=1.0`) ownership weights in `Plan.__init__`,
- **`+F3_O1_Exact`**: ONLY `O1_paid_only` with exact Danskin scale `1/(0.25*sqrt(2*pi))` in `Plan.__init__`,
- **`+F3_O2_Exact`**: ONLY `O2_all_slate` with exact Danskin scale `1/(0.25*sqrt(2*pi))` in `Plan.__init__`.

### Part 3 — Best Combined Allocation Arm Across ALL 6 Gate A Cells (`seeds 100..104`)
Pick the cleanest, best-performing ownership variant from Part 2 and evaluate **`+F1 + F2 + F3_best`** (with R3.1 Adaptive Event vs R3 Original Event) across ALL 6 Gate A cells:
- `HD-Nonlin-20 B=500` (`Full` + `NoCross`),
- `HD-Spectral-30 B=500` (`Full` + `NoCross`),
- `Het-RZDT2 B=300` (`Full`),
- `Homo-Null-20 B=800` (`Full`),
- `ED-Staff-24 B=300` (`Full`),
- `Microgrid-BESS-24 B=800` (`Full` + `NoCross`).
Report ALL Gate A metrics (`U_cov`, `HV`/`HVr`, `Arch HVr`, `CVR`, `pos_hv`, `dual`, `splits_G`, `pairs`, `unique`, `repeat_calls`, `Full - NoCross`, `min LOSO`, wall time) WITHOUT rounding any near-miss!

## Deliverable Format (`exp_b_report.md` & `exp_b_results.json`)
Write a concise, rigorous English technical report in `exp_b_report.md` with:
1. Unit verification of duplication invariance, tie splitting, and `conv_gap >= 0`.
2. Matched-state duplication inflation factor & action-flip sensitivity table.
3. Complete Part 2 One-Factor Ablation table across `Nonlin-500` (Full/NoCross), `Spectral-500` (Full/NoCross), and `RZDT2-300` (Full) — explaining WHY `NoCross` previously beat Full on `Nonlin-500 Arch` and whether ownership weights resolve it while preserving `Full - NoCross > 0`!
4. Complete Part 3 6-cell Gate A scorecard comparing `Base`, `SCAP_R3_1 (Adaptive)`, and `+F1+F2+F3_best`, explicitly flagging every Gate A PASS/FAIL without rounding.

Reply in English with a concise summary of exact numerical results and verify `git diff --stat s_hetmoo_2026/` is completely empty!
