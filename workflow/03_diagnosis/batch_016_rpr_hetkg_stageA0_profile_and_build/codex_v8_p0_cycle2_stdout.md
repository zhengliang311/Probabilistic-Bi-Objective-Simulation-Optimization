**PASS (P0 = 0).** Both numerical blockers and the remaining P1-2 gap are resolved.

| Finding | Verified result |
|---|---|
| P0-A | Paid repeat wins at `1.07767426265537e-19` with both pruning settings. Forced-deletion limit preserved. |
| P0-B | Opening 2 wins at `7.6461701719656e-25` across all requested batch sizes and the live A00 screen. |
| P1-2 | The injected `1e-6` shift fails both equivalence checks. Unmodified ED, MG and RZ replays pass. |

**Mandatory verification:** 103/103 tests passed, zero warnings, exit 0, 135.82 seconds. **0/20 protected directories modified.** Native DP and snapshots remain untouched.

The paid-score regression uses the full quadrature reference to satisfy the requested relative tolerance.

[Cycle 2 verification report](workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_cycle2_report.md)

