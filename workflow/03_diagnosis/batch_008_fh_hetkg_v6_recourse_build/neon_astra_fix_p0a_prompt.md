# Neon Surgical Harness Fix Prompt — Round 8 Final P0-A Closure (`allocation_v6.py`)

## Context
The independent confirmation re-audit (`workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit_verify.md`) passed `P0-B`, `P0-C`, `P1-B`, `P1-C`, shifted `P0-A`, and all 50/50 tests, leaving ONE tiny 4-line oversight in `P0-A`:
- In `allocation_v6.py:549, 657-662`, log-domain continuation and `log_curves` were only enabled when `plan.log_shift != 0` (`maximum < np.log(1e-12)`).
- When the static portfolio is representable (`0.253`, `log_shift == 0`) on an empty physical front (`L0 == 0`, `len(front_minus_j) == 0`), a bad realized probe (`Z = (0, 0, -2.5)`) can drop conditional log gains to `-811.79` (with rival `-18375.61`), underflowing `exp(-811.79) -> 0.0` so `resolve_probe_continuation()` wrongly picks `b = 1` instead of `b = 8` and emits `-690.775` from the `1e-300` floor!

## Strict File Whitelist & Protected Directory Ban
- **Edit ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py`
  - `s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py`
  - Regenerated outputs of `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py`
  - `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md` (append final P0-A closure note)
- **ZERO edits** to any of the 12 protected directories. Do NOT commit or push git.

## Exact Fix Required
1. In `allocation_v6.py`:
   - In `whole_block_plan()` (`lines 655-663`): whenever `not len(front)`, ALWAYS set `log_curves = G` (before `G = np.exp(G - shift)`) regardless of whether `shift != 0`! That ensures `_select()` computes `residual_logs` whenever `minus[j, h-1] < np.finfo(float).tiny` even for unshifted static portfolios (`shift == 0`).
   - Also check: what if `minus[j, h-1]` is representable (`> tiny`) on `shift == 0`, while some individual rival entries `rivals` underflowed? Even cleaner: whenever `log_curves is not None and make_state and h > 1`, check if `minus[j, h-1] < np.finfo(float).tiny` (reprice full `outside` + `rivals` in log-domain as currently done) AND when `minus[j, h-1] >= np.finfo(float).tiny`, still preserve `log_rivals` from `log_curves` if any positive rival log underflowed to `0` (`(rivals == 0) & np.isfinite(raw_log_rivals)`), so NO positive residual rival is ever lost!
   - In `resolve_probe_continuation(plan, z_obs)`: apply the log-domain comparison whenever `not len(plan.j_state.front_minus_j) and plan.j_state.L0 == 0.` (NOT gated by `if plan.log_shift:`)!
     - Use `_conditional_log(plan.j_state, z[None, :2], z[2:])[0]`.
     - If `plan.residual_logs is None`: `log_outside = _log_unscale(outside, plan.log_shift)`, `log_rivals = _log_unscale(rivals, plan.log_shift)`.
     - Compute `shift = float(_branch_scale(log_gains, log_outside))` (exact finite maximum of `log_gains` and `log_outside`; `0.0` only if ALL are `-inf`).
     - When ALL of `log_gains` and `log_outside` are `-inf` (`W[b-1] == 0`), return `log_value = -np.inf` and `log_upper = -np.inf` (instead of `-690.77` from `1e-300` floor!); when positive, return exact `shift + np.log(W[b-1])` and `shift + np.log(upper)`!
     - When `scale = np.exp(shift) if shift >= -700. else 0.`, verify physical `value`, `upper`, `branch_lp_gap`, `gains` are exact and non-negative.
   - In `probe_value(state, G_j, F_minus_j, shift=0.)`: also apply the log-domain branch scaling whenever `not len(state.front_minus_j) and state.L0 == 0.` so unshifted empty-front probes also never lose rare conditional scenarios!
2. In `test_fh_hetkg_v6.py`:
   - Add an exact regression test reproducing the audit's counterexample (`02_codex_audit_verify.md` §2: Gaussian constraint fixture + opening with physical objectives `(0.2, 0.2)` + rare incumbent `(3, 0.8), v1=0.004, pi=0.6`, static portfolio value `~0.253`, `log_shift == 0`, probe `Z = (0, 0, -2.5)`) and assert `resolve_probe_continuation(plan, z)` returns `block == 8`, `released == 0`, exact `log_value` matching independent integral within `1e-8`, and exact `log_upper`!
   - Also test the all-zero (`-inf`) branch returning `log_value == -np.inf` cleanly.
3. Run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` (MUST pass 100%, 0 warnings!).
4. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` to refresh `V6_SOURCE_SHA256`, `SOURCE_MANIFEST_SHA256.json`, `manifests/dev_panel_705.json`, and task JSONLs!
5. Update `codex_v6_build_report.md` and reply concisely in English with pytest count, confirmed counterexample check, and new `V6_SOURCE_SHA256`.
