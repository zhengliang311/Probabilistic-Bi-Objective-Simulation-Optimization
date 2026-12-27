# FH-HetKG v7.1 Cycle 2 repair

**Numerical repairs passed. The seed-100 non-regression check failed.** The final suite passed 143/143 tests in 28.18 s with zero warnings. The 7-element `FiniteTables.detail` and positional `_paid_gains` API are unchanged.

- **P0-08** — Scaled crossing and objective increments preserve exact stopping after the noiseless first draw. All four nodes stop for Full and every FirstSign branch, including the overflow probe with admission factor `1e-310`.
- **P0-10** — Abel summation and signed reflection avoid subtracting rounded area levels. The paid first gain at variance `.01` is `8.946363362802045e-23`. Independent quadrature confirmed the second-draw area increment of `6.804504374321177e-18` and a paid increment of `5.267221115140054e-18`. The first and second draws differ by almost five orders of magnitude.
- **P0-12** — All three modes select opening 0 at `log_Q = -744.5310997382951`. Exact integer comparisons preserve deletion-loss ties and distinguish a relative loss of `1.42e-14`. A Microgrid trace exposed the same error at ordinary scale, so static ties use the same comparison at both scales.

## Local seed-100 comparison

Single-threaded Full FH-HetKG, B = 800. The runner registers the stochastic ED case as `ED-Staff-24`. Cycle 1 was replayed in memory before edits because its report omitted the complete metric set. Operational results use strict held-out HV and CVR over 1,000 scenarios per recommendation. Het-RZDT2 shows the feasible HV ratio, with raw HV below.

| Problem | HV, Cycle 1 → 2 | CVR, Cycle 1 → 2 | `u_beta`, Cycle 1 → 2 | Cycle 2 solver time |
|---|---:|---:|---:|---:|
| ED-Staff-24 | 0.451055 → 0.602653 | 9.09% → **16.67%** | 0.079898 → 0.259206 | 82.223 s |
| Microgrid-BESS-24 | 0.012415 → 0.014374 | 0% → 0% | 0.008304 → 0.009614 | 59.810 s |
| Het-RZDT2 | 0.992376 → **0.574507** | 0% → 0% | 0.537202 → **0.310998** | 26.505 s |

Mean solver time was **56.179 s** versus 57.080 s in the replay and 54.719 s in the Cycle 1 report. The three runs totaled 168.538 solver seconds. All spent 800 evaluations and passed accounting with zero support failures, unresolved admissions or fit fallbacks.

## Limitations and diagnosis

ED had one strict failure among six recommendations. Its worst observed violation probability was 6.9%. Het-RZDT2 feasible HV fell from 0.966964 to 0.559796. These are single-seed comparisons.

An intermediate run changed the last bit of ordinary area levels by adding the baseline back to the increment. It produced 50% Microgrid CVR. The final implementation preserves direct Gaussian area levels. On the final tables, rounded outside sums and exact sums still chose different jobs at ED draw 81, Microgrid draw 37 and Het-RZDT2 draw 31. Each set of competing static totals tied exactly. The exact comparison selected the larger deletion loss in each case. This identifies a change in the search path. It does not establish how much of the terminal change each decision caused.

## Workspace

`V71_SOURCE_SHA256 = 3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134`

The builder verified 55/55 frozen dependencies. Only the allocation module, test module and this report changed. The tracked diff was empty. The same 39 pre-existing untracked entries remain, including four earlier archives. All nine v7.1 files remain untracked. No bundle, manifest, commit, server submission or confirmation-seed run was made.

## Reproduction records

PowerShell used `PYTHONPATH=s_hetmoo_2026`, `PYTHONDONTWRITEBYTECODE=1`, `PYTEST_ADDOPTS=-p no:cacheprovider`, UTF-8 Python output and one thread each for OpenBLAS, MKL and OpenMP.

<details>
<summary>Verbose pytest output (exit 0)</summary>

```powershell
pytest s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -v
```

```text
============================= test session starts =============================
platform win32 -- Python 3.13.12, pytest-9.0.3, pluggy-1.5.0 -- D:\miniconda3\python.exe
rootdir: E:\从Dell移动到X1\科研同行\谭真\OR投稿
plugins: anyio-4.10.0
collecting ... collected 143 items

s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_frozen_raw_intervals_and_conditioning[0.0] PASSED [  0%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_frozen_raw_intervals_and_conditioning[0.35] PASSED [  1%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_frozen_raw_intervals_and_conditioning[1.0] PASSED [  2%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_orientation_signs_rotations_and_singular_covariance PASSED [  2%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_deterministic_location_under_rotated_nuisance_support PASSED [  3%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_zero_schur_remainder_under_repeated_eigenvalue_rotations PASSED [  4%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_indefinite_joint_covariance_with_psd_nuisance_block PASSED [  4%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_singular_offset_tail_and_paid_martingale[-2.6] PASSED [  5%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_singular_offset_tail_and_paid_martingale[-4.95] PASSED [  6%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_singular_tilt_keeps_finite_log_stratum_beyond_default_grid PASSED [  6%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_point_mass_prescreen_omission_covers_lost_best PASSED [  7%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_point_at_inclusive_admission_boundary[0.0] PASSED [  8%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_point_at_inclusive_admission_boundary[0.35] PASSED [  9%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_point_at_inclusive_admission_boundary[1.0] PASSED [  9%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_location_and_scale_share_the_singular_support[0.3-0.125] PASSED [ 10%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_location_and_scale_share_the_singular_support[0.0-0.125] PASSED [ 11%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_location_and_scale_share_the_singular_support[-2.0--0.25] PASSED [ 11%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_targeted_split_and_zero_diagnostics PASSED [ 12%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_twenty_development_prefixes PASSED [ 13%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_self_deletion_and_first_sign_identity PASSED [ 13%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_area_zero_variance_identity_tiny_strip_and_numerical_integral PASSED [ 14%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_conditional_integral_and_extreme_log_parts PASSED [ 15%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[1] PASSED [ 16%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[2] PASSED [ 16%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[3] PASSED [ 17%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[4] PASSED [ 18%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[5] PASSED [ 18%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[6] PASSED [ 19%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[7] PASSED [ 20%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_ordered_tree_vs_recombination_and_one_probe[8] PASSED [ 20%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_integer_slack_and_independent_lp_certificates PASSED [ 21%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_commit_lp_price_on_a_rounded_static_tie PASSED [ 22%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_filtration_witness_and_branchwise_static_match PASSED [ 23%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_marked_filtration_with_log_only_outside_rival PASSED [ 23%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_microgrid_56_zero_prefixes_and_flat_outside_invariance PASSED [ 24%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_two_job_flat_tie_and_deletion_order[8] PASSED [ 25%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_two_job_flat_tie_and_deletion_order[16] PASSED [ 25%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_stop_on_exact_positive_tie[1.0] PASSED [ 26%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_stop_on_exact_positive_tie[7.888609052210118e-31] PASSED [ 27%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_stop_on_exact_positive_tie[8.691694759794e-311] PASSED [ 27%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_positive_price_hidden_by_large_portfolio[-801.0-True] PASSED [ 28%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_positive_price_hidden_by_large_portfolio[-799.0-False] PASSED [ 29%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_singleton_underflow_and_scaled_first_sign PASSED [ 30%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_positive_constant_subtrees_stop PASSED [ 30%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_shifted_positive_outside_price_and_strict_improvement PASSED [ 31%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_close_roots_resolved_before_deletion_loss PASSED [ 32%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_one_draw_paid_cancellation_and_signed_log_mean[-1.71-0.0-2.0--59.460908676322205] PASSED [ 32%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_one_draw_paid_cancellation_and_signed_log_mean[-1.75-0.0001-5.0--812.2063549968199] PASSED [ 33%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_extreme_strip_gains_and_lp_bound[1] PASSED [ 34%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_extreme_strip_gains_and_lp_bound[8] PASSED [ 34%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_gain_avoids_subtraction_of_equal_values PASSED [ 35%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[1-9e-05-0.35-0] PASSED [ 36%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[2-9e-05-0.35-0] PASSED [ 37%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[8-9e-05-0.35-0] PASSED [ 37%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[1-0.0-0.77-0] PASSED [ 38%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[2-0.0-0.77-0] PASSED [ 39%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[8-0.0-0.77-0] PASSED [ 39%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[1-0.01-0.35-1] PASSED [ 40%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_objective_tail_and_screen[2-0.01-0.35-1] PASSED [ 41%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_log_only_step_compares_with_log_only_price[9e-05] PASSED [ 41%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_log_only_step_compares_with_log_only_price[0.0013539686483436408] PASSED [ 42%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_opening_levels_preserve_direct_gaussian_integral PASSED [ 43%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_screen_log_only_feasibility PASSED [ 44%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_log_only_constraint_crossing PASSED [ 44%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_close_sd_positive_part_increment PASSED [ 45%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_abel_increments_against_bivariate_quadrature PASSED [ 46%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_full_tilt_against_nested_quad[False] PASSED [ 46%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_full_tilt_against_nested_quad[True] PASSED [ 47%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_uncertain_offset[0.5-0.6959950470245228] PASSED [ 48%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_uncertain_offset[1.0-0.619604118206913] PASSED [ 48%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_broad_location_near_cutoff PASSED [ 49%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_eligibility[0.75-0.04-0.35--2.292-0.752423426] PASSED [ 50%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_eligibility[0.75-0.04-0.7--2.304-0.750530389] PASSED [ 51%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_eligibility[0.5-0.09-0.35--2.2064-0.749767009] PASSED [ 51%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_eligibility[0.5-0.09-0.7--2.2259-0.749980569] PASSED [ 52%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_fitted_site PASSED [ 53%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_mixed_tilt_narrow_and_fixed_locations PASSED [ 53%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_offset_and_location PASSED [ 54%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_scale_and_location[0.95-0.6284468454602419] PASSED [ 55%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_scale_and_location[-0.95-0.8137219916054571] PASSED [ 55%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_scale_and_location[-1.0-0.8364986637946671] PASSED [ 56%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_rare_tail_log_mass PASSED [ 57%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_steep_tilt_schur_remainder[-2.0-4.0--13.0--1.0-4.0] PASSED [ 58%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_steep_tilt_schur_remainder[-1.0-1.0--11.0--1.0--2.0] PASSED [ 58%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_fixed_location_scale_tilt_labels PASSED [ 59%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_admission_against_quad[-1.65-1e-06-0.5-0.503581] PASSED [ 60%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_admission_against_quad[-2.1-0.01-0.6-0.733464] PASSED [ 60%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_tilt_boundary_both_directions_and_point_masses PASSED [ 61%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_normalized_compressed_likelihood[0.0] PASSED [ 62%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_normalized_compressed_likelihood[0.35] PASSED [ 62%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_normalized_compressed_likelihood[1.0] PASSED [ 63%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_reciprocal_threshold[N--2.0275732-var0-0.750001101] PASSED [ 64%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_reciprocal_threshold[D--2.0238895-var1-0.748138298] PASSED [ 65%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_reciprocal_threshold[P--1.9568244-var2-0.749593253] PASSED [ 65%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_mixed_dense_reference[-2.26874-0.16-0.12--0.13-0.43-0.05-0.749000177] PASSED [ 66%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_mixed_dense_reference[-1.601135--0.34--0.14-0.18-0.81-0.12-0.751000079] PASSED [ 67%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_correlated_rank_one_crossing PASSED [ 67%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_covariance_support_and_point_mass[0] PASSED [ 68%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_covariance_support_and_point_mass[1] PASSED [ 69%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_covariance_support_and_point_mass[2] PASSED [ 69%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_covariance_support_and_point_mass[3] PASSED [ 70%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_covariance_support_and_point_mass[4] PASSED [ 71%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_shrinkage_deployable_ties_clipping_and_raw_ablation PASSED [ 72%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_shadow_null_variance_and_deployed_loss_before_assimilation[box] PASSED [ 72%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_shadow_null_variance_and_deployed_loss_before_assimilation[spectral] PASSED [ 73%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_fixed_cavity_prefix_replacement_against_dense_covariance PASSED [ 74%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_kernel_fixed_pivot_gradients[False] PASSED [ 74%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_kernel_fixed_pivot_gradients[True] PASSED [ 75%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_support_profile_kkt_and_interpolation[affine] PASSED [ 76%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_support_profile_kkt_and_interpolation[off_span] PASSED [ 76%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_support_profile_kkt_and_interpolation[nearly_singular] PASSED [ 77%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_support_profile_kkt_and_interpolation[noisy_linear] PASSED [ 78%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_clean_same_prefix_solver_timing PASSED [ 79%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_strict_development_seed_guard PASSED [ 79%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_retention_independent_of_H_and_omitted_union PASSED [ 80%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_auxiliary_inflated_and_deflated_calendar_mutations PASSED [ 81%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_end_to_end_frozen_masks_and_raw_sign_replay[FH-HetKG] PASSED [ 81%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_end_to_end_frozen_masks_and_raw_sign_replay[FH-HetKG-FirstSign] PASSED [ 82%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_prescreen_audit_matched_pool_and_unchanged_trajectory PASSED [ 83%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_prescreen_audit_missing_best PASSED [ 83%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_tail_rebuild_interrupt_and_atomic_rollback PASSED [ 84%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_separate_fast_exact_survivors_and_matched_horizons PASSED [ 85%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_panel_identity_ranges_and_resources PASSED [ 86%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_merge_missing_duplicate_grid_seed_and_source PASSED [ 86%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_audit_admission_crossings[P0-01-Gaussian] PASSED [ 87%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_audit_admission_crossings[P0-02-full-tilt] PASSED [ 88%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_audit_admission_crossings[P0-03-correlated-mixed] PASSED [ 88%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_audit_admission_crossings[P0-04-rank-one] PASSED [ 89%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_scaled_martingale_constant_area[1.07-0.0001] PASSED [ 90%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_scaled_martingale_constant_area[1.08-0.0001] PASSED [ 90%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_scaled_martingale_constant_area[1.7-0.01] PASSED [ 91%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_scaled_martingale_constant_area[1.7-0.0001] PASSED [ 92%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_scaled_martingale_overflow PASSED [ 93%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[2-1.3822-1.3825-0.0] PASSED [ 93%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[1-1.376-1.377-0.0] PASSED [ 94%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[2-1.376-1.377-0.0] PASSED [ 95%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[3-1.376-1.377-0.0] PASSED [ 95%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[8-1.376-1.377-0.0] PASSED [ 96%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[3-2.0011-2.00111-0.0] PASSED [ 97%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_paid_tail_roots[3-2.0011-2.00111-0.0079912096693637] PASSED [ 97%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_static_deletion_tie_with_rounded_normal_outside PASSED [ 98%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_log_only_strict_static_even_when_log_totals_round_equal PASSED [ 99%]
s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py::test_log_only_strict_continuation_beats_deletion_loss PASSED [100%]

============================ 143 passed in 28.18s =============================
```

</details>

<details>
<summary>Numerical probes in Commit, Full and FirstSign order (exit 0)</summary>

```text
paid v 9e-05 h 8 G1 0.0 log_G1 -263171.2807488532 jobs [0, 0, 0]
paid v 0.0 h 8 G1 0.0 log_G1 -inf jobs [0, 0, 0]
paid v 0.01 h 2 G1 8.946363362802045e-23 log_G1 -50.76821001732849 jobs [1, 1, 1]
step area 1->2 6.804504374321177e-18 paid G2-G1 5.267221115140054e-18
x 1.3822 h 2 paid_sd 0.0 jobs [0, 0, 0] log_Q [-744.5310997382951, -744.5310997382951, -744.5310997382951]
x 1.376 h 3 paid_sd 0.0 jobs [0, 0, 0] log_Q [-721.2468879048818, -721.2468879048818, -721.2468879048818]
x 1.376 h 8 paid_sd 0.0 jobs [0, 0, 0] log_Q [-721.2468879048818, -721.2468879048818, -721.2468879048818]
x 2.0011 h 3 paid_sd 0.0 jobs [0, 0, 0] log_Q [-5026.708100345803, -5026.708100345803, -5026.708100345803]
x 2.0011 h 3 paid_sd 0.0079912096693637 jobs [2, 2, 2] log_Q [-5025.847943828321, -5025.84794382832, -5025.84794382832]
```

</details>

<details>
<summary>Cycle 1 before edits (exit 0)</summary>

```powershell
@'
from s_hetmoo_v7_1 import runner_v7_1 as R
from time import perf_counter
from statistics import mean
print('V71_SOURCE_SHA256',R.V71_SOURCE_SHA256)
times=[]
elapsed=[]
for p in ('ED-Staff-24','Microgrid-BESS-24','Het-RZDT2'):
    start=perf_counter()
    r=R.run_single_experiment(p,800,'FH-HetKG',100)
    elapsed.append(perf_counter()-start)
    R.validate_accounting(r)
    times.append(r['wall_time_sec'])
    print(p,'accounting OK', {k:v for k,v in r.items() if ('hv' in k or 'cvr' in k or k in ('u_beta','wall_time_sec','support_failure_count','admission_unresolved_count','selected_fit_nonconverged_count','fixed_fallback_count','total_evals')) and not isinstance(v,(dict,list))},'elapsed_s',elapsed[-1])
print('mean wall_time_sec',mean(times),'sum wall_time_sec',sum(times),'mean elapsed_s',mean(elapsed))
'@ | python -B -u -
```

```text
V71_SOURCE_SHA256 10b44aa6deeb00d26454abde500f4186a834764be4ea3fa35541ba350150276c
ED-Staff-24 accounting OK {'total_evals': 800, 'wall_time_sec': 88.05878620001022, 'selected_fit_nonconverged_count': 1, 'fixed_fallback_count': 1, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'oos_hv_strict': 0.4510552937752969, 'oos_hv_tol': 0.4510552937752969, 'oos_cvr_strict': 0.09090909090909094, 'oos_cvr_tol': 0.09090909090909094, 'u_beta': 0.07989826232218744} elapsed_s 96.33351550000953
Microgrid-BESS-24 accounting OK {'total_evals': 800, 'wall_time_sec': 43.17405059997691, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'oos_hv_strict': 0.012414863679192038, 'oos_hv_tol': 0.012414863679192038, 'oos_cvr_strict': 0.0, 'oos_cvr_tol': 0.0, 'u_beta': 0.008304256641600024} elapsed_s 43.31243299995549
Het-RZDT2 accounting OK {'total_evals': 800, 'wall_time_sec': 40.0084262000164, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'hv_feas': 0.9669639999999999, 'hv_ratio': 0.9923757662462682, 'cvr': 0.0, 'u_beta': 0.5372022222222222, 'true_hv': 0.974393} elapsed_s 40.046219200012274
mean wall_time_sec 57.080421000001174 sum wall_time_sec 171.24126300000353 mean elapsed_s 59.89738923332576
```

</details>

<details>
<summary>Intermediate Cycle 2 run before restoring direct area levels, same command (exit 0)</summary>

```text
V71_SOURCE_SHA256 674a3bf74829c7ca0c05358d241d102967caa77d07a8b0158d1eb1861c72565f
ED-Staff-24 accounting OK {'total_evals': 800, 'wall_time_sec': 89.18726019997848, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'oos_hv_strict': 0.5997397809299257, 'oos_hv_tol': 0.5997397809299257, 'oos_cvr_strict': 0.07692307692307687, 'oos_cvr_tol': 0.0, 'u_beta': 0.25795259394835524} elapsed_s 98.77353199996287
Microgrid-BESS-24 accounting OK {'total_evals': 800, 'wall_time_sec': 52.95283099997323, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'oos_hv_strict': 0.021020503546137007, 'oos_hv_tol': 0.021020503546137007, 'oos_cvr_strict': 0.5, 'oos_cvr_tol': 0.0, 'u_beta': 0.01406053748905485} elapsed_s 53.317424200009555
Het-RZDT2 accounting OK {'total_evals': 800, 'wall_time_sec': 46.52857850003056, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'hv_feas': 0.5667829999999998, 'hv_ratio': 0.5816780292961873, 'cvr': 0.0, 'u_beta': 0.3148794444444444, 'true_hv': 0.974393} elapsed_s 46.7824756000191
mean wall_time_sec 62.88955656666076 sum wall_time_sec 188.66866969998227 mean elapsed_s 66.2911439333305
```

</details>

<details>
<summary>Final Cycle 2 run (exit 0)</summary>

```powershell
@'
from s_hetmoo_v7_1 import runner_v7_1 as R
from time import perf_counter
from statistics import mean
print('V71_SOURCE_SHA256',R.V71_SOURCE_SHA256)
times=[]
elapsed=[]
for p in ('ED-Staff-24','Microgrid-BESS-24','Het-RZDT2'):
    start=perf_counter()
    r=R.run_single_experiment(p,800,'FH-HetKG',100)
    elapsed.append(perf_counter()-start)
    R.validate_accounting(r)
    times.append(r['wall_time_sec'])
    print(p,'accounting OK', {k:v for k,v in r.items() if ('hv' in k or 'cvr' in k or k in ('u_beta','wall_time_sec','support_failure_count','admission_unresolved_count','selected_fit_nonconverged_count','fixed_fallback_count','total_evals','n_rec','n_feas_strict','n_feas_tol','n_oos','oos_max_viol','oos_mean_viol')) and not isinstance(v,(dict,list))},'elapsed_s',elapsed[-1])
print('mean wall_time_sec',mean(times),'sum wall_time_sec',sum(times),'mean elapsed_s',mean(elapsed))
'@ | python -B -u -
```

```text
V71_SOURCE_SHA256 3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134
ED-Staff-24 accounting OK {'total_evals': 800, 'wall_time_sec': 82.22279470000649, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'n_rec': 6, 'n_feas_strict': 5, 'n_feas_tol': 5, 'oos_hv_strict': 0.6026528022085683, 'oos_hv_tol': 0.6026528022085683, 'oos_cvr_strict': 0.16666666666666663, 'oos_cvr_tol': 0.16666666666666663, 'oos_mean_viol': 0.037333333333333336, 'oos_max_viol': 0.069, 'u_beta': 0.25920550632626593, 'n_oos': 1000} elapsed_s 86.8077014000155
Microgrid-BESS-24 accounting OK {'total_evals': 800, 'wall_time_sec': 59.81041850004112, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'n_rec': 2, 'n_feas_strict': 2, 'n_feas_tol': 2, 'oos_hv_strict': 0.014373668448994943, 'oos_hv_tol': 0.014373668448994943, 'oos_cvr_strict': 0.0, 'oos_cvr_tol': 0.0, 'oos_mean_viol': 0.034, 'oos_max_viol': 0.036, 'u_beta': 0.00961449394581602, 'n_oos': 1000} elapsed_s 60.020451899967156
Het-RZDT2 accounting OK {'total_evals': 800, 'wall_time_sec': 26.50490970001556, 'selected_fit_nonconverged_count': 0, 'fixed_fallback_count': 0, 'admission_unresolved_count': 0, 'support_failure_count': 0, 'n_rec': 11, 'hv_feas': 0.5597958914225837, 'hv_ratio': 0.5745072998498385, 'cvr': 0.0, 'u_beta': 0.3109977174569909, 'true_hv': 0.974393} elapsed_s 26.537084500014316
mean wall_time_sec 56.17937430002106 sum wall_time_sec 168.53812290006317 mean elapsed_s 57.78841259999899
```

</details>

<details>
<summary>First differing static tie on each final search path, evaluated on the same tables (exit 0)</summary>

```text
ED-Staff-24
draw 81 H 4 candidates 4 integer totals equal True rounded choice 4 exact choice 7 deletion losses 0.007551209714758422 0.05945145219164369 Q 0.22493381984091168
Microgrid-BESS-24
draw 37 H 8 candidates 8 integer totals equal True rounded choice 5 exact choice 2 deletion losses 0.001716976571232487 0.0036184398212398827 Q 0.5622722303847071
Het-RZDT2
draw 31 H 8 candidates 8 integer totals equal True rounded choice 5 exact choice 0 deletion losses 0.2076675034906419 0.23469887707028714 Q 1.6795803983707929
```

</details>

<details>
<summary>Identification source check (exit 0)</summary>

```powershell
@'
from cluster.fh_hetkg_v7_1_dev_20261227 import build_v7_1_ident_pilot as ident
tracked, pending = ident.dev._source_manifest()
print("V71_SOURCE_SHA256 =", ident.dev.V71_SOURCE_SHA256)
print("Frozen dependencies matched:",len(tracked))
print("Pending tracking:",len(pending))
print(*pending, sep="\n")
'@ | python -B -
```

```text
V71_SOURCE_SHA256 = 3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134
Frozen dependencies matched: 55
Pending tracking: 9
cluster/fh_hetkg_v7_1_dev_20261227/analyze_v7_1_dev_on_hpc.py
cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_dev_pilot.py
cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py
s_hetmoo_v7_1/__init__.py
s_hetmoo_v7_1/allocation_v7_1.py
s_hetmoo_v7_1/optimizer_v7_1.py
s_hetmoo_v7_1/runner_v7_1.py
s_hetmoo_v7_1/surrogate_v7_1.py
s_hetmoo_v7_1/test_fh_hetkg_v7_1.py
```

</details>

<details>
<summary>Tracked changes (exit 0)</summary>

```powershell
git diff --stat HEAD
```

Empty output (0 bytes).

</details>

<details>
<summary>Working tree (exit 0)</summary>

```powershell
git status --short
```

```text
?? s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/source_bundle_fh_hetkg_v5_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/
?? s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/source_bundle_fh_hetkg_v7_ident.tar.gz
?? s_hetmoo_2026/s_hetmoo_v7_1/
?? workflow/.loop_state_code.lock
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_18_tasks.jsonl
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_2_r4.jsonl
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_2_tasks.jsonl
?? workflow/03_diagnosis/batch_003_fh_hetkg_route_a_v4/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_004_v4_pre_pilot_gate_clear/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_006_fh_hetkg_v5_route_a_and_b/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_audit_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_final_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_reaudit_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_p0afix_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_p0fix_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_patch_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_stdout.md
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/attachments/FH_HetKG_v7_Verification_extracted/
?? workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_Verification_extracted/
?? workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/
?? workflow/PROJECT_STATE.md
?? workflow/loop_active.json
?? workflow/loop_state_code.json
?? workflow/relay_config.json
```

</details>

