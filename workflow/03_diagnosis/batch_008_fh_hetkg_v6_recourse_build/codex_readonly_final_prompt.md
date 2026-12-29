# Final Independent Read-Only Confirmation — Round 8 (`FH-HetKG` v6 Build)

## Scope
You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any repository files. Confirm final closure of the single remaining `P0-A` item from `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit_verify.md` on the updated `FH-HetKG` v6 build (`V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`).

## Mandatory Checks
1. Verify `allocation_v6.py` now applies log-domain continuation and rival-log preservation to EVERY empty-front, zero-baseline continuation independently of `plan.log_shift`, returns exact `log_value = log_upper = -811.787867...` and `block = 8, released = 0` on the `02_codex_audit_verify.md` §2 counterexample (`Z = (0, 0, -2.5)` at static value `0.2532811005`), preserves rivals lost on static scale, returns `-inf` on all-zero branches, and introduces ZERO regressions on shifted or nonempty-front continuations.
2. Confirm ZERO tracked diff in all 12 protected directories against `2ff08e5`.
3. Recompute `V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`, confirm 65/65 manifest hashes + 705 items / 45 Slurm shards (`slurm_node001..006`) + canary `[241, 242)`.
4. Run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` (confirming 53/53 passed, 0 warnings).

## Output Format (English Only)
Return:
- `Verdict: PASS` or `FAIL`
- `P0 Count: <N>`
- `P1 Count: <N>`
- `P2 Count: <N>`
- Concise line-cited verification table, exact pytest output, and confirmed `V6_SOURCE_SHA256`.
