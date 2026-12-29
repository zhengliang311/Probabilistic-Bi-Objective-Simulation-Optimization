# Round 16 cycle 2 — PASS (P0 = 0)

Both winner reversals reproduced before the edits. The two P0 cases and the remaining P1-2 case in the [re-audit](02_codex_audit_reaudit.md) now pass.

- **P0-A.** The switch score separates the incumbent baseline from the reflected jump and hinge tails. The paid repeat wins with and without pruning at `1.0776742626553695e-19`, ahead of `2.86102521e-26` and `2.38788150e-23`. The test uses the full quadrature reference `1.077674262655363e-19` because rounding to nine significant digits exceeds the requested `1e-10` relative tolerance. The threshold loss approaches `-0.0375`. Changed means and nonzero SDs agree with direct integration.
- **P0-B.** Mills-ratio pricing gives identical opening scores across 2, 512 and 1,600 rows under both pruning settings. Opening 2 wins at `7.6461701719656e-25`, including the live 256-row A00 polish screen with fixed predictions. EI agrees with 60-digit quadrature within `1e-13` relative error at all four requested distances.
- **P1-2.** Replay compares the masked EFI vector used for repeat selection. Adding `1e-6` to ED site 18 at step 25 preserved rankings and decisions. Both `numerically_equivalent` and `identical` became false. Unmodified ED, MG and RZ replays passed at B=80, seed 100.

## Local verification

`python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` passed **103/103** in 135.82 s with zero warnings and exit 0.

**0/20 protected directories changed.** Scoped `git diff --stat HEAD` was empty before and after testing, exit 0. The suite also confirmed unchanged file sizes and modification times, including five existing untracked bundles. The v8 source directory remains untracked. Edits were confined to the three permitted Python files and this report. Native DP and snapshots were untouched.
